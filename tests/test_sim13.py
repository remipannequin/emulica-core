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

"""
In this model, we test if the same report socket can be created and attached to several modules.
"""

import logging

import pytest

from emulica.core import set_up_logging

set_up_logging(logging.ERROR)

import emulica.core.emulation as emu

EXP_REPORT_LIST = [emu.Report("create1", "create-done", date = d*10) for d in range(10)]
EXP_REPORT_LIST.insert(1, emu.Report("observer1", "ev1", location = "holder1", date = 0))
report_list = []

EMULATE_UNTIL = 100


class ControlCreate:
    def run(self, model):
        n = 0
        createModule = model.modules["create1"]
        while n < 10:
            m = emu.Request("create1", "create")
            yield createModule.request_socket.put(m)
            yield model.get_sim().timeout(10)

class ReportMonitor:
    def run(self, model):
        """PEM : create a Store, and attach it to every module in the model"""
        queue = model.create_report_socket()
        for module in model.modules.values():
            module.attach_report_socket(queue)
        while True:
            report = yield queue.get()
            report_list.append(report)

@pytest.fixture
def model():
    model = emu.Model()
    h = emu.Holder(model, "holder1")
    emu.PushObserver(model, "observer1", "ev1", observe_type = False, holder = h)
    emu.CreateAct(model, "create1", h)
    #control processes
    model.register_control(ControlCreate)
    model.register_control(ReportMonitor)
    return model

def test_RunResults(model):
    assert report_list == []
    model.emulate(until = EMULATE_UNTIL)
    assert report_list ==  EXP_REPORT_LIST

