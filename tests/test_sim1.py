#!/usr/bin/python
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

from emulica.core import set_up_logging

set_up_logging(logging.ERROR)


"""
In this very simple example, we create the mot simple model possible:
a create actuator put some product in a holder. These product trigger 
a dispose actuator thanks to a product observer on the holder.
"""


def test_RunResults(sim1):
    model = sim1.model
    
    model.emulate(until = sim1.emulate_until)
    result = [(pid, 
                p.shape_history, 
                p.space_history, 
                p.create_time, 
                p.dispose_time) for (pid, p) in model.products.items()]
    assert result == sim1.exp_result_product


def test_MultipleRun(sim1):
    model = sim1.model
    model.emulate(until = sim1.emulate_until)
    model.emulate(until = sim1.emulate_until)
    result = [(pid, 
                p.shape_history, 
                p.space_history, 
                p.create_time, 
                p.dispose_time) for (pid, p) in model.products.items()]
    assert result == sim1.exp_result_product



