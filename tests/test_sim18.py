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

"""Submodel: model properties: linking model properties and module parameters."""

import logging
import math

import pytest

from emulica.core import set_up_logging
from emulica.core.emulation import HolderState, PushObserver, Report

set_up_logging(logging.ERROR)

from emulica.core.emulation import *


class MyLogic(ObservationLogic):
    def __init__(self, obs_pos):
        self.obs_pos = obs_pos
        self.__prod = None
        self.observer = None

    def set_observer(self, observer: PushObserver):
        self.observer = observer

    def trigger(self, product_list: HolderState) -> bool:
        """check if a new Report should be sent.
        If the product that is at the first position has already been
        reported, return False.
        """
        product_list.update_positions()
        pos = {math.floor(p): x for p, x in product_list.positions()}
        if self.obs_pos in pos:
            observed = pos[self.obs_pos]
            if self.__prod is None or (self.__prod != None and observed != self.__prod):
                self.__prod = observed
                return True
            else:
                return False
        else:
            self.__prod = None
            return False

    def is_gone(self, product_list: HolderState) -> bool:
        """Check if the product that triggered the observer is gone (and
        thus that we need to report a product absence)"""

        if self.__prod is None:
            return True
        pos = {math.floor(p): x for p, x in product_list.positions()}
        if self.obs_pos not in pos:
            return True
        else:
            return pos[self.obs_pos] != self.__prod

    def response(self, product_list: HolderState) -> Report:
        """Return a list of reports to send"""
        assert self.__prod
        assert self.observer
        report = Report(
            self.observer.fullname(),
            self.observer.properties["event_name"],
            location=self.observer.properties["holder"].fullname(),
            date=self.observer.get_sim().now,
        )
        if self.observer.properties["observe_type"]:
            report.how["productType"] = self.__prod.product_type
        if self.observer["identify"]:
            report.how["productID"] = self.__prod.pid
        if self.observer["observe_absence"]:
            report.how["present"] = True
        return report

    def next_observation_delay(
        self, product_list: HolderState, speed: float, capacity: float, auto=False
    ) -> float:
        if not auto:
            return capacity - 1 - self.obs_pos
        else:
            return 1


def control_create(model: Model):
    """Create 10 products, with a 2 sec delay."""
    cr = model.get_module("create")
    assert cr
    assert cr.request_socket
    report = cr.create_report_socket()
    assert report
    for i in range(8):
        cr.request_socket.put(Request("create", "create", params={"pid": i}))
        _rp = yield report.get()
        yield model.get_sim().timeout(2)


def collect_reports(model: Model, result: list):
    obs = model.get_module("obs")
    assert obs
    reports = obs.create_report_socket()
    assert reports
    while True:
        rp = yield reports.get()
        result.append(rp)


@pytest.fixture
def observation_report():
    yield []


@pytest.fixture
def sim18(observation_report):
    """Create a model with a custom observation logic

    create -> holder
                |
            observer: observe type of 5th product
    """
    model = Model(name="sim18")
    dest = Holder(model, name="holder", speed=1, capacity=10)
    _create = CreateAct(model, name="create", destination=dest)
    logic = MyLogic(5)
    PushObserver(
        model,
        holder=dest,
        name="obs",
        event_name="ev",
        observe_absence=True,
        observe_type=True,
        identify=True,
        logic=logic,
    )
    model.register_control_function(control_create)
    model.register_control_function(collect_reports, (model, observation_report))

    return model, observation_report


def test_run(sim18):
    model, observation_report = sim18
    model.emulate(until=20)
    _result_product = [
        (pid, p.shape_history, p.space_history, p.create_time, p.dispose_time)
        for (pid, p) in model.products.items()
    ]
    assert len(observation_report) == 11  # 6 presence, 5 absence
    for i, (presence, pid, t) in enumerate(
        [
            (True, 1, 4),
            (False, 1, 5),
            (True, 2, 6),
            (False, 2, 7),
            (True, 3, 8),
            (False, 3, 9),
            (True, 4, 10),
            (False, 4, 11),
            (True, 5, 12),
            (False, 5, 13),
            (True, 6, 14),
        ]
    ):
        r1: Report = observation_report[i]
        assert r1.when == t
        assert r1.how["present"] == presence
        assert r1.how["productID"] == pid
