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


# if gettext has not been installed, install a fallback in builtins
# import builtins
# if '_' not in dir(builtins):
#    builtins._ = lambda x: x
from __future__ import annotations

import gettext
from typing import Any

gettext.bindtextdomain("emulica", "/path/to/my/language/directory")

import logging
from gettext import gettext as _


class NullHandler(logging.Handler):
    def emit(self, record):
        pass


def set_up_logging(level):
    # add a handler to prevent basicConfig
    root = logging.getLogger()
    null_handler = NullHandler()
    root.addHandler(null_handler)

    formatter = logging.Formatter(
        "%(levelname)s:%(name)s: %(funcName)s() '%(message)s'"
    )
    logger_sh = logging.StreamHandler()
    logger_sh.setFormatter(formatter)
    for lg in [
        "emulica.emulation",
        "emulica.plot",
        "emulica.controller",
        "emulica.emuML",
    ]:
        logger = logging.getLogger(lg)
        logger.addHandler(logger_sh)
        logger.setLevel(level)


class EmulicaError(Exception):
    """Exception in the Emulica module

    Attributes:
        module -- the module where the exception has been raised
        time -- the time when the error was raised (default = None, then the
            value of now() is used)
        exception -- the error message
    """

    def __init__(
        self,
        module: Any,
        exception: str | None = None,
        err_time: float | None = None,
    ) -> None:
        if exception:
            self.module = module
            self.err_time = err_time or module.model.current_time()
            self.exception = exception
            Exception.__init__(
                self,
                _("""(module {name}, t={time}): {message}""").format(
                    name=self.module.name, time=self.err_time, message=self.exception
                ),
            )
        else:
            # in this case, module is a string
            Exception.__init__(self, module)
