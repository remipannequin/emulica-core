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


class Cartridge(emu.Product, emu.Holder):
    """A cartridge is a product that contains other products (parts)"""

    def __init__(self, model, crtdg_id):
        emu.Product.__init__(self, model, pid=crtdg_id * 10, product_type="cartridge")
        emu.Holder.__init__(
            self, model, "cartridge_" + str(crtdg_id), capacity=9, speed=0
        )
        self.crtdg_id = crtdg_id

    def init_content(self, n):
        """Initialize the content of the cartridge with 4 products"""
        emu.Holder.initialize(self)
        p = [
            emu.Product(self.model, pid=self.crtdg_id * 10 + i + 1, product_type="part")
            for i in range(n)
        ]
        self.set_content(p)

    @property
    def components(self):
        """the components of the cartridge are the parts inside"""
        return {str(i): p for i, p in enumerate(self.get_products())}

    @components.setter
    def components(self, value):
        """Silently ignore components setting"""

    def disassemble(self, key=""):
        """Always return the first product in the holder, regardless of the key"""
        return self.fetch_product()


class ObserveInside(emu.FirstProductLogic):
    """Observe presence of the first product inside a cartridge"""

    current_crtdg: Cartridge | None = None
    internal_state: emu.HolderState | None = None

    def trigger(self, product_list: emu.HolderState) -> bool:
        """First check if there is a cartridge in the holder. If so call the
        FirstProductLogic on it.
        """
        assert self.observer
        # This can be called from observation of the holder of the cartridge,
        # or from the cartridge itself
        if self.internal_state and self.internal_state is product_list:
            return super().trigger(product_list)
        if product_list.is_first_ready():
            crtdg = product_list.get_first()
            # assert that crtdg is a Cartridge
            assert type(crtdg) == Cartridge
            # when we see it the first time, add self as observer
            if self.observer not in crtdg.observers:
                crtdg.observers.append(self.observer)
                self.current_crtdg = crtdg
                self.internal_state = crtdg.internal
            return super().trigger(crtdg.internal)
        else:
            # remove self as observer of the gone cartridge
            if self.current_crtdg and self.observer in self.current_crtdg.observers:
                self.current_crtdg.observers.remove(self.observer)
                self.current_crtdg = None
                self.internal_state = None
            return False

    def is_gone(self, product_list: emu.HolderState) -> bool:
        """True if product is done, or cartridge is gone"""
        if product_list.is_first_ready():
            crtdg = product_list.get_first()
            # assert that crtdg is a Cartridge
            assert type(crtdg) == Cartridge
            return super().trigger(crtdg.internal)
        else:
            # remove self as observer of the gone cartridge
            if self.current_crtdg and self.observer in self.current_crtdg.observers:
                self.current_crtdg.observers.remove(self.observer)
                self.current_crtdg = None
            return True

    def response(self, product_list: emu.HolderState) -> emu.Report:
        # This can be called from observation of the holder of the cartridge,
        # or from the cartridge itself
        if self.internal_state and self.internal_state is product_list:
            return super().response(product_list)
        if product_list.is_first_ready():
            crtdg = product_list.get_first()
            # assert that crtdg is a Cartridge
            assert type(crtdg) == Cartridge
            return super().response(crtdg.internal)
        else:
            return super().response(product_list)

    def next_observation_delay(
        self, product_list: emu.HolderState, speed: float, capacity: float, auto=False
    ) -> float:
        # This can be called from observation of the holder of the cartridge,
        # or from the cartridge itself
        if self.internal_state and self.internal_state is product_list:
            return super().next_observation_delay(product_list, speed, capacity, auto)
        if product_list.is_first_ready():
            crtdg = product_list.get_first()
            # assert that crtdg is a Cartridge
            assert type(crtdg) == Cartridge
            return super().next_observation_delay(
                crtdg.internal,
                crtdg.properties.get("speed", 0),
                crtdg.properties.get("capacity", 0),
                auto,
            )
        return super().next_observation_delay(product_list, speed, capacity, auto)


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
            crtdg = Cartridge(self, i + 1)
            crtdg.init_content(part_num)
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
