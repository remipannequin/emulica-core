"""Test for the product physical charateristics. 
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

import pytest

from emulica.core import set_up_logging

set_up_logging(logging.ERROR)

from emulica.core.emulation import *
from emulica.core.properties import SetupMatrix

ProductTrace = list[tuple[int, list, list, dict, float, float]]
ResourceTrace = list[list[tuple[float, float, str]]]

@dataclass
class SimTest:
    model: Model
    emulate_until: float
    exp_result_product: ProductTrace | None = None
    exp_result_resource: ResourceTrace | None = None

def extract_prod_trace(model: Model) -> ProductTrace:
    return [(pid,
             p.shape_history,
             p.space_history,
             p.create_time,
             p.dispose_time) for (pid, p) in model.products.items()]



class ControlCreate:
    def run(self, model):
        n = 0
        i = 0
        pType = ['type1', 'type2', 'type3', 'type2']
        createModule = model.modules["create"]
        while n < 4:
            m = Request("create", "create",params={'productType':pType[i], 'physical-properties': {'mass':n, 'length': 5}})
            yield createModule.request_socket.put(m)
            i = (i+1)%4
            n += 1


class ControlMachine:
    def run(self, model):
        prog = {'type1':'p1','type2':'p3','type3':'p2'}
        sp = model.modules["transporter"]
        machine = model.modules["machine"]
        rp_machine = machine.create_report_socket()
        obs1 = model.modules["obsSource"]
        rp_obs1 = obs1.create_report_socket()
        obs2 = model.modules["obsMachine"]
        rp_obs2 = obs2.create_report_socket()
        while True:
            ##attente de l'arrivée d'un pièce
            ev = yield rp_obs1.get()
            rq = Request("transporter","move",params={'program':'load'})
            yield sp.request_socket.put(rq)
            ##pièce prête
            ev = yield rp_obs2.get()
            p = prog[ev.how['productType']]
            yield machine.request_socket.put(Request("machine","setup", params={"program":p}))
            ##début process
            yield machine.request_socket.put(Request("machine","make"))
            ##attente fin process
            fin = False
            while not fin:
                ev = yield rp_machine.get()
                fin = ev.what=="idle"
            ##déchargement
            yield sp.request_socket.put(Request("transporter", "move", params={"program":'unload'}))


@pytest.fixture
def sim1() -> SimTest:
    """
    In this very simple example, we create the mot simple model possible:
    a create actuator put some product in a holder. These product trigger 
    a dispose actuator thanks to a product observer on the holder.
    """
    EXP_RESULT = [(1, [], [(0, 'holder1')], 0, 4),
                (2, [], [(10, 'holder1')], 10, 14), 
                (3, [], [(20, 'holder1')], 20, 24), 
                (4, [], [(30, 'holder1')], 30, 34), 
                (5, [], [(40, 'holder1')], 40, 44), 
                (6, [], [(50, 'holder1')], 50, 54), 
                (7, [], [(60, 'holder1')], 60, 64), 
                (8, [], [(70, 'holder1')], 70, 74), 
                (9, [], [(80, 'holder1')], 80, 84), 
                (10, [], [(90, 'holder1')], 90, 94)]

    EMULATE_UNTIL = 100

    class ControlCreate:
        def run(self, model):
            n = 0
            createModule = model.modules["create1"]
            report = createModule.create_report_socket()
            while n < 10:
                m = Request("create1", "create")
                yield createModule.request_socket.put(m)
                #print "send request to create actuator"
                rp = yield report.get()
                #print(rp)
                #print "got report from create actuator"
                yield model.get_sim().timeout(10)

    class ControlDispose:
        def run(self, model):
            disposeModule = model.modules["dispose1"]
            observerModule = model.modules["observer1"]
            report = observerModule.create_report_socket()
            act_report = disposeModule.create_report_socket()
            while True:
                rp = yield report.get()
                #print("got report from observer1", rp)
                #print("sending request to dispose")
                r = Request(actor="dispose1",action="dispose",date=model.current_time()+4)
                #print(r)
                yield disposeModule.request_socket.put(r)
                r2 = yield act_report.get()
                #print("got report from dispose act", r2)

    model = Model()
    h = Holder(model, "holder1")
    PushObserver(model, "observer1", "ev1", observe_type = False, holder = h)
    CreateAct(model, "create1", h)
    DisposeAct(model, "dispose1", h)
    model.register_control(ControlCreate)
    model.register_control(ControlDispose)
    return SimTest(model, EMULATE_UNTIL, EXP_RESULT)


@pytest.fixture
def sim14():
    EXP_RESULT_PRODUCT_14 = [(1, [(3, 7, 'machine', 'p1')], 
                          [(0, 'source'), 
                           (0, 'transporter'), 
                           (2, 'espaceMachine'), 
                           (7, 'transporter'), 
                           (9, 'sink')],
                          {'mass': 0, 'length': 1}, 0., 50.), 
                      (2, [(13, 14, 'machine', 'p3')], 
                          [(0, 'source'),
                           (9, 'transporter'), 
                           (11, 'espaceMachine'), 
                           (14, 'transporter'), 
                           (16, 'sink')],
                          {'mass': 1, 'length': 4}, 0., 50.), 
                      (3, [(19, 24, 'machine', 'p2')],
                          [(0, 'source'),
                           (16, 'transporter'), 
                           (18, 'espaceMachine'), 
                           (24, 'transporter'), 
                           (26, 'sink')],
                          {'mass': 2, 'length': 3}, 0., 50.), 
                      (4, [(29, 32, 'machine', 'p3')],
                          [(0, 'source'),
                           (26, 'transporter'), 
                           (28, 'espaceMachine'), 
                           (32, 'transporter'), 
                           (34, 'sink')],
                          {'mass': 3, 'length': 4}, 0., 50.)] 
                                            
                      
    EXP_RESULT_RESOURCE_14 = [[(0, 0, 'setup'), 
                        (0, 2, 'load'), 
                        (7, 7, 'setup'), 
                        (7, 9, 'unload'), 
                        (9, 9, 'setup'), 
                        (9, 11, 'load'), 
                        (14, 14, 'setup'), 
                        (14, 16, 'unload'), 
                        (16, 16, 'setup'), 
                        (16, 18, 'load'), 
                        (24, 24, 'setup'), 
                        (24, 26, 'unload'), 
                        (26, 26, 'setup'), 
                        (26, 28, 'load'), 
                        (32, 32, 'setup'), 
                        (32, 34, 'unload')], 
                       [(2, 3, 'setup'), 
                        (3, 7, 'p1'), 
                        (11, 13, 'setup'), 
                        (13, 14, 'p3'), 
                        (18, 19, 'setup'), 
                        (19, 24, 'p2'), 
                        (28, 29, 'setup'), 
                        (29, 32, 'p3')]]

    EMULATE_UNTIL_14 = 50
    model = Model()
    source = Holder(model, "source")
    sink = Holder(model, "sink")
    espaceMachine = Holder(model, "espaceMachine")

    obsSource = PushObserver(model, "obsSource", "source-ready", observe_type = False, holder = source)
    obsMachine = PushObserver(model, "obsMachine", "machine-ready", holder = espaceMachine)
    obsSink = PushObserver(model, "obsSink", "sink-ready", holder = sink)
    
    c = CreateAct(model, "create", source)
    sp = SpaceAct(model, "transporter")
    sp.add_program('load', 2, {'source':source, 'destination':espaceMachine})
    sp.add_program('unload', 2, {'source':espaceMachine, 'destination':sink})
    machine = ShapeAct(model, "machine", espaceMachine)
    machine.add_program('p1', 4, {'change': {'length': 1}})
    machine.add_program('p2', 5, {'change': {'length': "mass + 1"}})
    machine.add_program('p3', "product['mass']", {'change': {'length': "length - 1"}})
    m = SetupMatrix(machine.properties, 1)
    m.add('p1','p3',2)
    m.add('p3','p1',3)
    machine['setup'] = m
    model.register_control(ControlCreate)
    model.register_control(ControlMachine)

    return SimTest(model, EMULATE_UNTIL_14, EXP_RESULT_PRODUCT_14, EXP_RESULT_RESOURCE_14)


@pytest.fixture
def sim12() -> SimTest:
    EMULATE_UNTIL = 30.1

    EXP_RESULT: ProductTrace = [(1, [], [(5, 'holder1')], {}, 5, 30.1),
              (2, [], [(15, 'holder1')], {}, 15, 30.1),
              (3, [], [(30, 'holder1')], {}, 30, 30.1)]

    model = Model()
    h = Holder(model, "holder1")
    c = CreateAct(model, "create1", h)
    o = PushObserver(model, "obs", "ev1", observe_type = False, holder = h)
    return SimTest(model, EMULATE_UNTIL, EXP_RESULT)