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

import pytest

from emulica.core import emulation as emu


@pytest.fixture
def holder():
    # from . import test_sim14 as sim
    # model = sim.get_model()
    return emu.Holder(emu.Model(), "h", speed=0)


def test_Creation(holder):
    instance = emu.HolderState(holder)
    _r = 0, len(instance)
    assert not instance.is_first_ready()
    assert len(instance.product_list()) == 0

def test_Append1(holder: emu.Holder):
    instance = holder.internal
    p = emu.Product(holder.model, pid=1)
    instance.append(p)
    assert len(instance) == 1
    assert instance.is_first_ready()
    assert instance.product_list() == [p]

def test_append_many(holder: emu.Holder):
    instance = holder.internal
    for i in range(1, 11):
        p = emu.Product(holder.model)
        instance.append(p)
    assert len(instance) == 10
    assert instance.is_first_ready()
    assert [p.pid for p in instance.product_list()] == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]

def test_Pop(holder: emu.Holder):
    instance = holder.internal
    for i in range(10):
        instance.append(product=emu.Product(holder.model, pid=i+1))
    assert [p.pid for p in instance.product_list()] == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    instance.pop()
    assert [p.pid for p in instance.product_list()] == [2, 3, 4, 5, 6, 7, 8, 9, 10]
    instance.append(emu.Product(holder.model, pid = 20))
    for i in range(5):
        instance.pop()
    assert [p.pid for p in instance.product_list()] == [7, 8, 9, 10, 20]

def test_UpdatePos(holder: emu.Holder):
    # test update_pos
    instance = holder.internal
    for i in range(10):
        instance.append(emu.Product(holder.model, pid = i+1))
    instance.update_positions()
    assert len(instance) == 10
    assert instance.is_first_ready()
    assert [p.pid for p in instance.product_list()] == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
