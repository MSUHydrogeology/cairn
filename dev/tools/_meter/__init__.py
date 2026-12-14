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

from . import providers
from .core import (
    aggregation, cli, config, delegation, facts, ledger, linereader,
    pricing, report, scan, stages, summary, validation,
)
from .providers.antigravity import attribution, settings, reader as _conversation_reader  # vendor-ok: fixed imports
from .providers.claude import reader as _nested_reader  # vendor-ok: fixed imports
from .providers.codex import forks, history, reader as _turn_reader  # vendor-ok: fixed imports

for _module in (config, linereader, stages, pricing, aggregation, validation,
                ledger, delegation, summary, facts, scan, report, cli):
    globals().update({k: v for k, v in vars(_module).items() if not k.startswith("__")})
