# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Launch Fortran's native tests: compile them offline from the committed checkout and run them on the Mac.

This binds the ``fortran`` row of ``languages/build.py`` to the interface ``core/runner.py`` describes; the compile
lines, the compile-input check and the report checks are in ``build.py`` and ``native.py``. It needs GNU Fortran (``CAIRN_FC``, else Homebrew's) and the C compiler for the harness and the case reader, found from
host settings only.

Like pytest and MATLAB, this runs the branch's tracked code with your rights; the compile refuses an include from
outside the checkout.

Promises:
- Offer ``identity``, ``run``, ``fold``, ``collect`` and ``receipts`` for the ``fortran`` backend through the shared
  build step; release collection is refused.
"""

from .. import build

globals().update(build.interface('fortran'))
