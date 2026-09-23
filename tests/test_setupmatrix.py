# -*- Mode: Python; coding: utf-8; indent-tabs-mode: nil; tab-width: 4 -*-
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

_ = lambda x:x

from emulica.core import emulation
from emulica.core.properties import Registry, SetupMatrix


@pytest.fixture
def setUp():
    model = emulation.Model()
    model.clear()
    p = emulation.Product(model)
    yield model, p


    
def compare(instance, init, final, expRes):
    t = instance.get(init, final)
    assert t ==  expRes



def test_AddValues(setUp):
    model, p = setUp
    instance = SetupMatrix(Registry(p, model.rng), 3)
    instance.add('p1', 'p2', 1)
    compare(instance, 'p1', 'p2', 1)
    instance.add('p1', 'p3', 2)
    compare(instance, 'p1', 'p3', 2)
    compare(instance, 'p0', 'p0', 0)
    compare(instance, 'p0', 'p1', 3)
    instance.add('p2', 'p3', 4)
    compare(instance, 'p2', 'p3', 4)
    compare(instance, 'p1', 'p2', 1)
    compare(instance, 'p1', 'p3', 2)
    instance.add('p3', 'p1', 5)
    compare(instance, 'p3', 'p1', 5)


def test_ModValue(setUp):
    model, p = setUp
    instance = SetupMatrix(Registry(p, model.rng), 3)
    instance.add('p3', 'p1', 5)
    instance.modify('p3', 'p1', new_final = 'p12')
    compare(instance, 'p3', 'p12', 5)
    instance.add('p2', 'p3', 4)
    instance.modify('p2', 'p3', new_initial = 'p12')
    compare(instance, 'p12', 'p3', 4)
    instance.add('p1', 'p2', 1)
    instance.modify('p1', 'p2', new_time = 2)
    compare(instance, 'p1', 'p2', 2)
        
        
        
