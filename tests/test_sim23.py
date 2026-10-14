### BEGIN LICENSE
# Copyright (C) 2026 Rémi Pannequin, Centre de Recherche en Automatique de Nancy remi.pannequin@univ-lorraine.fr
# This program is free software: you can redistribute it and/or modify it
# under the terms of the GNU General Public License version 3, as published
# by the Free Software Foundation.
#
# This program is distributed in the hope that it will be useful, but
# WITHOUT ANY WARRANTY; without even the implied warranties of
# MERCHANTABILITY, SATISFACTORY QUALITY, or FITNESS FOR A PARTICULAR
# PURPOSE.  See the GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License along
# with this program.  If not, see <http://www.gnu.org/licenses/>.
### END LICENSE


from __future__ import annotations

import logging

import pytest
from helpers import extract_prod_trace
from simpy.events import AnyOf

from emulica.core import emulation as emu
from emulica.core import set_up_logging
from emulica.models import Cartridge, ObserveInside

set_up_logging(logging.DEBUG)

"""In this model we consider a product holder that is also a product: a cartridge.
cartridges are initialized (with 4 products) in the input buffer. Then they are moved
(one by one) to a machine where parts inside the cartridge are taken out (and disposed).
The empty cartridges are unloaded to an output buffer

         ┌──┐ ┌──┐                      
         │##│ │##│                      
         │##│ │##│                      
         │##│ │##│   ┌──┐               
 ┌───────┼##┼─┼##┼─┐ │  │               
 │       └──┘ └──┘─┼┐│  │               
 └─────────────────┘││  │               
     input buffer   ││##│       ┌──────┐
                  ┌─∨│##───────>│ ## ##│
   ┌──┐           │  └──┘ │     └──────┘
   │  │           └───┼───┘       product output      
   │  │               │                 
   │  │               │                 
  ┌┼──┼────────────┐  │                 
  │└──┘           <┼──┘                 
  └────────────────┘                    
     output buffer                             

"""

class MyCell(emu.Model):
    def __init__(self):
        super().__init__()
        # 4 holders
        self.input_buf = emu.Holder(self, "input")
        self.output_buf = emu.Holder(self, "output")
        self.process_holder = emu.Holder(self, "process_holder")
        self.product_holder = emu.Holder(self, "product_output")
        # create cartridges
        self.create = emu.CreateAct(self, name="creater", destination=self.input_buf)
        # one space actuator to move cartridges from input to process, and out
        self.loader = emu.SpaceAct(self, "loader")
        self.loader.add_program(
            delay=2,
            name="load_cartridge",
            prog_transform={
                "source": self.input_buf,
                "destination": self.process_holder,
            },
        )
        self.loader.add_program(
            delay=3,
            name="unload_cartridge",
            prog_transform={
                "source": self.process_holder,
                "destination": self.output_buf,
            },
        )
        # one machine to process cartridges
        self.process = emu.DisassembleAct(
            self, "process", unassy_holder=self.process_holder
        )
        self.process.add_program(
            delay=1,
            name="take_part",
            prog_transform={"destination": self.product_holder, "key": "0"},
        )
        # Observers
        self.in_obs = emu.PushObserver(
            self,
            "in_obs",
            event_name="ev_in",
            holder=self.input_buf,
            observe_type=False,
            observe_absence=False,
            identify=False,
        )
        self.proc_obs = emu.PushObserver(
            self,
            "proc_obs",
            event_name="ev_proc",
            holder=self.process_holder,
            observe_type=False,
            observe_absence=False,
            identify=False,
            logic=ObserveInside(),
        )

    def control_create(self, crtdg_num, part_num):
        assert self.create.request_socket
        for i in range(crtdg_num):
            crtdg = Cartridge(self, product_id=(i + 1)*10, product_type="cartridge", name=f"Cartridge_{i+1}")
            crtdg.init_content(part_num, base_pid=(i + 1) * 10, product_type="part")
            rq = emu.Request("creater", "create", params={"productInstance": crtdg})
            yield self.create.request_socket.put(rq)

    def control_cell(self, model):
        """Controle the loader to move cartridges from input to process, and out"""
        env = model.get_sim()
        assert env
        obs_rp = self.in_obs.create_report_socket()
        assert obs_rp
        proc_obs_rp = self.proc_obs.create_report_socket(multiple_observation=True)
        assert proc_obs_rp
        while True:
            # wait for a presence event
            ev = yield obs_rp.get()
            # load
            yield from emu.execute(self, "loader", "move", "load_cartridge")
            # wait for part presence event
            empty = False
            while not empty:
                timeout_ev = env.timeout(0.1)
                ev_get_report = proc_obs_rp.get()
                ev = yield AnyOf(env, [ev_get_report, timeout_ev])
                print(ev)
                if timeout_ev in ev:
                    # timeout
                    print("empty cartridge")
                    empty = True
                    ev_get_report.cancel()
                else:    
                    yield from emu.execute(self, "process", "unassy", "take_part")
                
            yield from emu.execute(self, "loader", "move", "unload_cartridge")


NB_CARTRIDGE = 2
NB_PART = 5

@pytest.fixture
def model():
    model = MyCell()
    model.register_control_function(model.control_cell)
    model.register_control_function(model.control_create, pem_args=(NB_CARTRIDGE, NB_PART))
    return model


def test_run(model):
    model.emulate(until=100)
    trace = extract_prod_trace(model)
    print(trace)
    assert len(trace) == 12
    for c in range(NB_CARTRIDGE):
        index = c*(NB_PART+1)
        pid =  (c+1) * 10
        assert trace[index][0] == pid
        assert len(trace[index][2]) == 5, f"Cartridge {pid}: {trace[index][2]}"  # input, loader, process_holder, loader, output
        assert trace[index][2][-1][1] == "output", f"Cartridge {pid}: {trace[index][2]}" 
        for p in range(NB_PART):
            p_index = index + 1 + p
            p_pid = pid + p + 1
            assert trace[p_index][0] == p_pid
            assert len(trace[p_index][2]) == 4, f"Part {p_pid} (in cartridge {pid})" # input, loader, process_holder, product_output
            assert trace[p_index][2][-1][1] == "product_output"
