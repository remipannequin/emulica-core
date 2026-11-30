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


import logging

import pytest
from helpers import extract_prod_trace
from simpy.events import AnyOf

from emulica.core import emulation as emu
from emulica.core import set_up_logging

set_up_logging(logging.INFO)

"""
Test Resource.

A Space actuator move product from an input buffer to an output. Every 10 unit of time, a Resource is
seized and stop the transfer process.
"""

EXP_RESULT_PRODUCT_1 = [
    (1, [], [(0, "input-buffer"), (0, "transfer"), (1.1, "output-buffer")], {}, 0, 25),
    (
        2,
        [],
        [(0, "input-buffer"), (1.1, "transfer"), (2.2, "output-buffer")],
        {},
        0,
        25,
    ),
    (
        3,
        [],
        [(0, "input-buffer"), (2.2, "transfer"), (3.3, "output-buffer")],
        {},
        0,
        25,
    ),
    (
        4,
        [],
        [(0, "input-buffer"), (3.3, "transfer"), (4.4, "output-buffer")],
        {},
        0,
        25,
    ),
    (
        5,
        [],
        [(0, "input-buffer"), (4.4, "transfer"), (5.5, "output-buffer")],
        {},
        0,
        25,
    ),
    (
        6,
        [],
        [(0, "input-buffer"), (5.5, "transfer"), (6.6, "output-buffer")],
        {},
        0,
        25,
    ),
]


def control_create(model: emu.Model):
    """Create 10 products"""
    cr = model.get_module("create")
    assert cr
    assert cr.request_socket
    for i in range(10):
        rq = emu.Request("create", "create")
        yield cr.request_socket.put(rq)


def control_transfer(model: emu.Model):
    """Transfer products as soon as an presence event arrives"""
    tr = model.get_module("transfer")
    obs = model.get_module("input_observer")
    assert obs
    obs_rp = obs.create_report_socket()
    assert tr
    assert obs_rp
    while True:
        ev = yield obs_rp.get()
        yield from emu.execute(
            model,
            "transfer",
            "move",
            "do_transfer",
        )


def seize_resource(model: emu.Model):
    """Seize the resource at 5, release it 3 uot later"""
    res = model.get_module("res")
    assert res
    assert type(res) == emu.Resource
    yield model.get_sim().timeout(5)
    
    lock = res.request()
    assert model.current_time() == 5.0
    yield lock
    assert model.current_time() == 5.5
    yield model.get_sim().timeout(4)
    res.release(lock)


@pytest.fixture
def model():
    model = emu.Model()
    in_buff = emu.Holder(model, "input-buffer")
    out_buff = emu.Holder(model, "output-buffer")
    res = emu.Resource(model, "res")
    emu.CreateAct(model, "create", in_buff)
    tr = emu.SpaceAct(model, "transfer")
    tr.add_program(
        "do_transfer",
        delay=1.1,
        prog_transform={"source": in_buff, "destination": out_buff},
        prog_resources=[res],
    )
    emu.PushObserver(model, name="input_observer", event_name="in_ev", holder=in_buff)
    model.register_control_function(control_create)
    model.register_control_function(control_transfer)
    return model


def test_normal_bh(model: emu.Model):
    """Test model behaviour without resource seizing"""
    model.emulate(until=25)
    trace = extract_prod_trace(model)
    # Check that a product is tranfered every 1.1 unit of time
    for i in range(10):
        assert trace[i][2][1][0] - (i * 1.1) < 1e-6
        assert trace[i][2][2][0] - ((i+1) * 1.1) < 1e-6


def test_with_res(model: emu.Model):
    """Test with a control process that seize the resource"""
    model.register_control_function(seize_resource)
    model.emulate(until=25)
    trace = extract_prod_trace(model)
    # normal for 5 first prod, even if the resource is seized at 5 and 5th ope ends at 5.5
    for i in range(5):
        assert trace[i][2][1][0] - (i * 1.1) < 1e-6
        assert trace[i][2][2][0] - ((i+1) * 1.1) < 1e-6
    # next are delayed (start after the release)
    for i in range(5):
        assert trace[i+5][2][1][0] - (9.5 + i * 1.1) < 1e-6, trace[i][2]
        assert trace[i+5][2][2][0] - (9.5 + (i+1) * 1.1) < 1e-6, trace[i][2]