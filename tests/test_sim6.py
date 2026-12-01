### BEGIN LICENSE
# Copyright (C) 2013 Rémi Pannequin, Centre de Recherche en Automatique de Nancy remi.pannequin@univ-lorraine.fr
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


"""This model tests the random number generation features.
"""

import logging

from emulica.core import set_up_logging

set_up_logging(logging.ERROR)

import pytest

from emulica.core import emulation as emu
from emulica.core.emulation import Request
from emulica.core.properties import SetupMatrix

EMULATE_UNTIL = 250

class ControlCreate:

    def run(self, model, a):
        n = 0
        createModule = model.modules["create1"]
        while True:
            m = Request("create1", "create")
            yield createModule.request_socket.put(m)
            yield model.get_sim().timeout(model.rng.expovariate(a))
            n += 1


class ControlSpace:
    def run(self, model):
        sp = model.modules["space1"]
        obs1 = model.modules["observer1"]
        rp_obs1 = obs1.create_report_socket()
        while True:
            yield rp_obs1.get()
            rq = Request("space1","move",params={'program':'p1'})
            yield sp.request_socket.put(rq)


def get_model(a, b):
    model = emu.Model()
    h1 = emu.Holder(model, "h1")
    h2 = emu.Holder(model, "h2")
    emu.PushObserver(model, "observer1", "ev1", holder = h1)
    emu.PushObserver(model, "observer2", "ev2", holder = h2)
    emu.CreateAct(model, "create1", h1)
    sp = emu.SpaceAct(model, "space1")
    assert isinstance(sp, emu.SpaceAct)
    setup_mat = sp["setup"]
    assert setup_mat is not None
    assert type(setup_mat) is SetupMatrix
    setup_mat.default_time = 1 
    sp.add_program('p1', "rng.expovariate("+str(b)+")", {'source':h1, 'destination':h2})
    model.register_control(ControlCreate, 'run', (model, a))
    model.register_control(ControlSpace)
    return model


def run(a, b, seed, until = 250):
    model = get_model(a, b)   
    model.emulate(until, seed = seed)
    l = [(pid, p.create_time, p.dispose_time, 
          p.shape_history, p.space_history) for (pid, p) in model.products.items()]
    t = model.modules["space1"].trace
    m = model.modules["h1"].monitor.time_average()
    return (l, t, m)

        
def test_ModelCreate():
    get_model(0.7, 1)

def test_Start():
    run(0.7, 1, 1)

def test_Seed1():
    (l1, t1, _m) = run(1, 1, 123456)
    (l2, t2, _m) = run(1, 1, 123456)
    assert t1 ==  t2
    assert l1 ==  l2

def test_Seed2():
    (l1, t1, _m) = run(1.2, 1, 8750)
    (l2, t2, _m) = run(1.2, 1, 8750)
    assert t1 ==  t2
    assert l1 ==  l2
    (l3, t3, _m) = run(1.2, 1, 480972)
    assert t1 != t3
    assert l1 != l3

# this test take several minutes, beware !
@pytest.mark.slow
def nottest_RunResults():
    e = [(0.7, 976), (0.1, 6532109)]
    s = []
    replication = 10
    for i in range(replication):
        s.append([run(a, 1, seed+i*375, until = 20000)[2] for (a, seed) in e])

    
    result = [sum([s[i][j] for i in range(replication)])/replication for j in range(len(e))]
    exp_result = [a*a/(1-a) for (a, seed) in e]
    #print result
    #print exp_result
    for i in range(len(result)):
        assert abs(result[i] - exp_result[i]) < exp_result[i]*0.05


