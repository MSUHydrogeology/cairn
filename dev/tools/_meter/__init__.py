# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Meter components -- the private ``_meter`` package.

``meter.py`` loads this package by path from its own folder and re-exports its
namespace, so ``python dev/tools/meter.py``, ``archive.py``'s load of the Meter and
the tests that name private functions all keep working. This file defines nothing
of its own; it gathers the names each component file holds.

Promises:
- Present one namespace made of the components' names.
"""
from __future__ import annotations

from . import config as _config
from . import linereader as _linereader
from . import stages as _stages
from . import pricing as _pricing
from . import ledger as _ledger
from . import delegation as _delegation
from . import summary as _summary
from . import scan as _scan
from . import readers as _readers
from . import report as _report

for _module in (_config, _linereader, _stages, _pricing, _ledger, _delegation,
                _summary, _scan, _readers, _report):
    globals().update({k: v for k, v in vars(_module).items() if not k.startswith("__")})
