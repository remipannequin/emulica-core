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

"""Test for the product physical charateristics. 
"""

import logging

from emulica.core import set_up_logging

set_up_logging(logging.ERROR)



from emulica.core.emulation import *


class TestSim14:
    
    def test_Start(self, sim14):
        sim14.model.emulate(until = sim14.emulate_until)

    def test_RunResults(self, sim14):
        sim14.model.emulate(until = sim14.emulate_until)
        result_product = [(pid, 
                       p.shape_history, 
                       p.space_history,
                       {key: p[key] for key in p.properties},
                       p.create_time, 
                       p.dispose_time) for (pid, p) in sim14.model.products.items()]
        result_resource = [sim14.model.modules["transporter"].trace, sim14.model.modules["machine"].trace]
        assert result_product ==  sim14.exp_result_product
        assert result_resource ==  sim14.exp_result_resource

    
