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


import logging

import pytest

from emulica.core import set_up_logging

set_up_logging(logging.ERROR)

"""Test PullObserver, i.e. an observer that execute an observation when requested
by a control, and returns the result to the control.

A very simple model is created with a holder, a create act, a dispose act and two observers.
the PullObserver is triggered every 0.5 unit of time. Its results are matched against a 
reference list of expected results.
"""


# logger = logging.getLogger('emulica.emulation')
# logger.setLevel(logging.DEBUG)
# create console handler and set level to debug
# ch = logging.StreamHandler()
# ch.setLevel(logging.DEBUG)
# create formatter
# formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
# add formatter to ch
# ch.setFormatter(formatter)
# add ch to logger
# logger.addHandler(ch)


from helpers import extract_prod_trace

import emulica.core.emulation as emu
from emulica.core import set_up_logging

set_up_logging(logging.DEBUG)

EXP_RESULT = [
    (1, [], [(0.0, "holder1")], {"prop": 2}, 0.0, 4.1),
    (2, [], [(2.0, "holder1")], {"prop": 3}, 2.0, 6.7),
    (3, [], [(4.0, "holder1")], {"prop": 4}, 4.0, 9.3),
    (4, [], [(5.0, "holder1")], {"prop": 5}, 5.0, 11.9),
    (5, [], [(6.0, "holder1")], {"prop": 6}, 6.0, 14.5),
    (6, [], [(7.0, "holder1")], {"prop": 7}, 7.0, 17.1),
    (7, [], [(7.5, "holder1")], {"prop": 8}, 7.5, 19.7),
    (8, [], [(9.5, "holder1")], {"prop": 9}, 8.0, 22.3),
]


EXP_RESULT_POSITION = [
    (0.5, {3.0: 1}),
    (1.0, {2.0: 1}),
    (1.5, {1.0: 1}),
    (2.0, {0.0: 1}),
    (2.5, {0.0: 1, 3.0: 2}),
    (3.0, {0.0: 1, 2.0: 2}),
    (3.5, {0.0: 1, 1.0: 2}),
    (4.0, {0.0: 1, 1.0: 2}),
    (4.5, {0.2: 2, 3.0: 3}),
    (5.0, {0.0: 2, 2.0: 3}),
    (5.5, {0.0: 2, 1.0: 3, 3.0: 4}),
    (6.0, {0.0: 2, 1.0: 3, 2.0: 4}),
    (6.5, {0.0: 2, 1.0: 3, 2.0: 4, 3.0: 5}),
    (7.0, {0.4: 3, 1.4: 4, 2.4: 5}),
    (7.5, {0.0: 3, 1.0: 4, 2.0: 5, 3.0: 6}),
    (8.0, {0.0: 3, 1.0: 4, 2.0: 5, 3.0: 6, 4.0: 7}),
    (8.5, {0.0: 3, 1.0: 4, 2.0: 5, 3.0: 6, 4.0: 7}),
    (9.0, {0.0: 3, 1.0: 4, 2.0: 5, 3.0: 6, 4.0: 7}),
    (9.5, {0.6: 4, 1.6: 5, 2.6: 6, 3.6: 7}),
    (10.0, {0: 4, 1.0: 5, 2.0: 6, 3.0: 7, 4.0: 8}),
    (10.5, {0: 4, 1.0: 5, 2.0: 6, 3.0: 7, 4.0: 8}),
    (11.0, {0: 4, 1.0: 5, 2.0: 6, 3.0: 7, 4.0: 8}),
    (11.5, {0: 4, 1.0: 5, 2.0: 6, 3.0: 7, 4.0: 8}),
    (12.0, {0.8: 5, 1.8: 6, 2.8: 7, 3.8: 8}),
    (12.5, {0.0: 5, 1.0: 6, 2.0: 7, 3.0: 8}),
    (13.0, {0.0: 5, 1.0: 6, 2.0: 7, 3.0: 8}),
    (13.5, {0.0: 5, 1.0: 6, 2.0: 7, 3.0: 8}),
    (14.0, {0.0: 5, 1.0: 6, 2.0: 7, 3.0: 8}),
    (14.5, {1.0: 6, 2.0: 7, 3.0: 8}),
    (15.0, {0.0: 6, 1.0: 7, 2.0: 8}),
    (15.5, {0.0: 6, 1.0: 7, 2.0: 8}),
    (16.0, {0.0: 6, 1.0: 7, 2.0: 8}),
    (16.5, {0.0: 6, 1.0: 7, 2.0: 8}),
    (17.0, {0.0: 6, 1.0: 7, 2.0: 8}),
    (17.5, {0.2: 7, 1.2: 8}),
    (18.0, {0.0: 7, 1.0: 8}),
    (18.5, {0.0: 7, 1.0: 8}),
    (19.0, {0.0: 7, 1.0: 8}),
    (19.5, {0.0: 7, 1.0: 8}),
    (20.0, {0.4: 8}),
    (20.5, {0.0: 8}),
    (21.0, {0.0: 8}),
    (21.5, {0.0: 8}),
    (22.0, {0.0: 8}),
    (22.5, {}),
]

EXP_RESULT_MEASURE = [
    (3.1, 2),
    (5.7, 3),
    (8.3, 4),
    (10.9, 5),
    (13.5, 6),
    (16.1, 7),
    (18.7, 8),
    (21.3, 9),
]


EMULATE_UNTIL = 22.51

@pytest.fixture
def pos_list():
    yield []


@pytest.fixture
def meas_list():
    yield []


class ControlCreate:
    def run(self, model):
        createModule = model.modules["create1"]
        requests = [
            emu.Request(
                "create1",
                "create",
                date=t,
                params={"physical-properties": {"prop": prop}},
            )
            for t, prop in zip([0.0, 2.0, 4.0, 5.0, 6.0, 7.0, 7.5, 8.0], range(2, 10))
        ]
        for r in requests:
            yield createModule.request_socket.put(r)


class ControlDispose:
    def run(self, model, meas_list):
        disposeModule = model.modules["dispose1"]
        observerModule = model.modules["observer1"]
        report = observerModule.create_report_socket()
        meas = model.modules["observer3"]
        meas_rp = meas.create_report_socket()
        while True:
            yield report.get()
            # measure property
            yield meas.request_socket.put(
                emu.Request(
                    "observer3",
                    "measure",
                    params={"program": "measure_prop"},
                    date=model.current_time() + 0.1,
                )
            )
            m = yield meas_rp.get()
            meas_list.append((m.when, m.how["prop"]))
            yield disposeModule.request_socket.put(
                emu.Request("dispose1", "dispose", date=model.current_time() + 1)
            )


class ObsMonitor:
    def run(self, model, pos_list):
        obs = model.modules["observer2"]
        report = obs.create_report_socket()
        while True:
            yield obs.request_socket.put(
                emu.Request("observer2", "observe", date=model.current_time() + 0.5)
            )
            r = yield report.get()
            pos_list.append((r.when, r.how["ID_by_position"]))


@pytest.fixture
def model(pos_list, meas_list):
    model = emu.Model()
    h = emu.Holder(model, "holder1")
    h["capacity"] = 5
    h["speed"] = 2  # go forward 1 unit every 0.5 unit of time
    _obs1 = emu.PushObserver(model, "observer1", "ev1", observe_type=False, holder=h)
    _obs2 = emu.PullObserver(model, "observer2", "position", holder=h)
    obs3 = emu.MeasurementObserver(model, "observer3", holder=h)
    obs3.add_program("measure_prop", 1, {"property": "prop"})
    _c = emu.CreateAct(model, "create1", h)
    _d = emu.DisposeAct(model, "dispose1", h)
    model.register_control(ControlDispose, pem_args=(model, meas_list))
    model.register_control(ControlCreate)
    model.register_control(ObsMonitor, pem_args=(model, pos_list))
    return model


def test_RunResults(model, pos_list, meas_list):
    model.emulate(until=EMULATE_UNTIL)
    result = extract_prod_trace(model)
    for i, r in enumerate(result):
        for j in range(len(r)):
            assert r[j] == pytest.approx(EXP_RESULT[i][j])
    for i, r in enumerate(pos_list):
        assert r[0] == pytest.approx(EXP_RESULT_POSITION[i][0])
        for a, e in zip(r[1].keys(), EXP_RESULT_POSITION[i][1].keys()):
            assert a == pytest.approx(e), i
        for a, e in zip(r[1].values(), EXP_RESULT_POSITION[i][1].values()):
            assert a == pytest.approx(e), i
    for i, r in enumerate(meas_list):
        assert r[0] == pytest.approx(EXP_RESULT_MEASURE[i][0]), i
        assert r[1] == pytest.approx(EXP_RESULT_MEASURE[i][1]), i
    
