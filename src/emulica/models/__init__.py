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

from __future__ import annotations

import gettext
from typing import Any

import emulica.core
from emulica.core import emulation as emu

gettext.textdomain("emulica")
_ = gettext.gettext

"""This package contains modelling constructs that may be reused."""


class Cartridge(emu.Product, emu.Holder):
    """A cartridge is a product that is also a Holder. It can contains other products"""

    def __init__(
        self,
        model,
        product_id=0,
        product_type="cartridge",
        name=None,
        capacity=0,
        speed=0,
    ):
        emu.Product.__init__(self, model, pid=product_id, product_type=product_type)
        if not name:
            name = f"Cartridge{product_id}"
        emu.Holder.__init__(self, model, name, capacity=capacity, speed=speed)
        self.crtdg_id = product_id

    def init_content(
        self,
        n,
        base_pid=0,
        product_type="default_type",
        init_properties: list[dict[str, Any]] | dict[str, Any] | None = None,
    ):
        """Initialize the content of the cartridge with new products."""
        if init_properties is None:
            properties = [{}] * n
            
        else:
            if isinstance(init_properties, dict):
                properties = [init_properties] * n
            elif len(init_properties) != n:
                raise ValueError("Length of properties list must match n")
            else:
                properties = init_properties
        assert properties is not None
        emu.Holder.initialize(self)
        prod = []
        for i in range(n):
            if base_pid == 0:
                p = emu.Product(self.model, product_type=product_type)
            else:
                p = emu.Product(self.model, pid=base_pid + i + 1, product_type=product_type)
            p.properties.update(properties[i])
            prod.append(p)
        self.set_content(prod)

    @property
    def components(self):
        """the components of the cartridge are the parts inside"""
        return {str(i): p for i, p in enumerate(self.get_products())}

    @components.setter
    def components(self, value):
        """Silently ignore components setting"""

    def disassemble(self, key: str="") -> emu.Product:
        """Always return the first product in the holder, regardless of the key"""
        result = self.fetch_product()
        if result is None:
            raise emulica.core.EmulicaError(
                self.model,
                _(
                    "no component inside cartridge {crtdg_id}."
                ).format(crtdg_id=self.crtdg_id),
            )
        return result


class ObserveInside(emu.FirstProductLogic):
    """Observe presence of the first product inside a cartridge"""

    current_crtdg: Cartridge | None = None
    internal_state: emu.HolderState | None = None

    def trigger(self, product_list: emu.HolderState) -> bool:
        """First check if there is a cartridge in the holder. If so call the
        FirstProductLogic on it.
        """
        assert self.observer
        # This can be called from observation of the holder of the cartridge,
        # or from the cartridge itself
        if self.internal_state and self.internal_state is product_list:
            return super().trigger(product_list)
        if product_list.is_first_ready():
            crtdg = product_list.get_first()
            # assert that crtdg is a Cartridge
            assert type(crtdg) == Cartridge
            # when we see it the first time, add self as observer
            if self.observer not in crtdg.observers:
                crtdg.observers.append(self.observer)
                self.current_crtdg = crtdg
                self.internal_state = crtdg.internal
            return super().trigger(crtdg.internal)
        else:
            # remove self as observer of the gone cartridge
            if self.current_crtdg and self.observer in self.current_crtdg.observers:
                self.current_crtdg.observers.remove(self.observer)
                self.current_crtdg = None
                self.internal_state = None
            return False

    def is_gone(self, product_list: emu.HolderState) -> bool:
        """True if product is done, or cartridge is gone"""
        if product_list.is_first_ready():
            crtdg = product_list.get_first()
            # assert that crtdg is a Cartridge
            assert type(crtdg) == Cartridge
            return super().trigger(crtdg.internal)
        else:
            # remove self as observer of the gone cartridge
            if self.current_crtdg and self.observer in self.current_crtdg.observers:
                self.current_crtdg.observers.remove(self.observer)
                self.current_crtdg = None
            return True

    def response(self, product_list: emu.HolderState) -> emu.Report:
        # This can be called from observation of the holder of the cartridge,
        # or from the cartridge itself
        if self.internal_state and self.internal_state is product_list:
            return super().response(product_list)
        if product_list.is_first_ready():
            crtdg = product_list.get_first()
            # assert that crtdg is a Cartridge
            assert type(crtdg) == Cartridge
            return super().response(crtdg.internal)
        else:
            return super().response(product_list)

    def next_observation_delay(
        self, product_list: emu.HolderState, speed: float, capacity: float, auto=False
    ) -> float:
        # This can be called from observation of the holder of the cartridge,
        # or from the cartridge itself
        if self.internal_state and self.internal_state is product_list:
            return super().next_observation_delay(product_list, speed, capacity, auto)
        if product_list.is_first_ready():
            crtdg = product_list.get_first()
            # assert that crtdg is a Cartridge
            assert type(crtdg) == Cartridge
            return super().next_observation_delay(
                crtdg.internal,
                crtdg.properties.get("speed", 0),
                crtdg.properties.get("capacity", 0),
                auto,
            )
        return super().next_observation_delay(product_list, speed, capacity, auto)
