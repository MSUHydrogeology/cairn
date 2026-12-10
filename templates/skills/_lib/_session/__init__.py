# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Session kernel components -- the private ``_session`` package.

``session.py`` loads this package by path from its own folder and re-exports
its namespace, so ``python dev/tools/session.py``, ``board.py``'s load of the
status vocabulary and the terminal encoder, and the tests that name private
functions all keep working. This file defines nothing of its own; it gathers
the names each component file holds.

Promises:
- Present one namespace made of the components' names.
"""
from __future__ import annotations

from . import contained as _contained
from . import encoder as _encoder
from . import environment as _environment
from . import end as _end
from . import git_state as _git_state
from . import handoff as _handoff
from . import interpreter as _interpreter
from . import lock as _lock
from . import shared as _shared
from . import skill_copies as _skill_copies
from . import start as _start

for _module in (_contained, _encoder, _environment, _end, _git_state, _handoff, _interpreter, _lock, _shared, _skill_copies, _start):
    globals().update({k: v for k, v in vars(_module).items() if not k.startswith("__")})
