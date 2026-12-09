# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Launch Java's native tests: compile them offline from the committed checkout and run them on the Mac.

This binds the ``java`` row of ``languages/build.py`` to the interface ``core/runner.py`` describes; the compile
lines, the compile-input check and the report checks are in ``build.py`` and ``native.py``. It needs a JDK 11 (``CAIRN_JAVA`` names its ``bin/java``; ``javac`` comes from the same ``bin``) and the JUnit and Gson jars (``CAIRN_JUNIT``, ``CAIRN_GSON``), found from
host settings only.

Like pytest and MATLAB, this runs the branch's tracked code with your rights; the compile refuses an include from
outside the checkout.

Promises:
- Offer ``identity``, ``run``, ``fold``, ``collect`` and ``receipts`` for the ``java`` backend through the shared
  build step; release collection is refused.
"""

from .. import build

globals().update(build.interface('java'))
