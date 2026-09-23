# -*- Mode: Python; coding: utf-8; indent-tabs-mode: nil; tab-width: 4 -*-
### BEGIN LICENSE
# Copyright (C) 2022 Centre de Recherche en Automatique de Nancy 
#
# Authors:
# Rémi Pannequin (remi.pannequin@univ-lorraine.fr)
#
### END LICENSE


"""Try to reproduce a bug that arise when two products are added in a holder 
with presence observation.

"""

import logging

import pytest

from emulica.core import set_up_logging

set_up_logging(logging.WARNING)

import logging

from emulica.core.emulation import (
    CreateAct,
    Holder,
    Model,
    PushObserver,
    Report,
    Request,
)

logger = logging.getLogger('bug1')

EMULATE_UNTIL = 100
EXP_RESULT_LEN = 1
EXP_RESULT = [Report(source="C1_obs", event="ev_C1", date=15, params={"productType": "S", "productID": 1, "present": True}, location="C1")]

result = []

class ObserveProduct:
    def run(self, model):
        """Get the reports from the observer and put it in the result variable"""
        mod = model.modules['C1_obs']
        report = mod.create_report_socket(multiple_observation=True)
        while True:
            ev = yield report.get()
            result.append(ev)


class ControlCreate:
    def run(self, model, prod_ids):
        """This create product with the given prod_ids, with 15s interval."""
        createModule = model.modules["create"]
        report = createModule.create_report_socket(multiple_observation=True)

        for pid in prod_ids:
            m = Request("create_support",
                        "create",
                        params={'productID': pid, 'productType': 'S'})
            yield model.get_sim().timeout(5)
            yield createModule.request_socket.put(m)
            yield report.get()
            yield model.get_sim().timeout(15)

@pytest.fixture
def model():
    model = Model()

    c1 = Holder(model, 'C1')
    c1['capacity'] = 6
    c1['speed'] = 0.5
    obs = PushObserver(model, "C1_obs", "ev_C1", holder=c1)
    obs['identify'] = True
    obs['observe_absence'] = True

    CreateAct(model, 'create', c1)
    model.register_control(ControlCreate, pem_args=(model, [1, 2]))
    model.register_control(ObserveProduct)
    return model


def test_RunResults(model):
    assert result == []
    model.emulate(until = EMULATE_UNTIL)
    assert len(result) == EXP_RESULT_LEN
    assert result ==  EXP_RESULT


