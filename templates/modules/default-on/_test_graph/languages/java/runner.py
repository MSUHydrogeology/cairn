# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Launch Java's native tests: compile them offline from the committed checkout and run them on the Mac.

This binds the ``java`` row of ``languages/build.py`` to the interface ``languages/__init__.py`` describes; the compile
lines, the compile-input check and the report checks are in ``build.py`` and ``launch.py``. It needs a JDK 11 (``CAIRN_JAVA`` names its ``bin/java``; ``javac`` comes from the same ``bin``) and the JUnit jar (``CAIRN_JUNIT``), found from
host settings only. Gson (``CAIRN_GSON``) joins the class path only when a setting or the plugin table names it; it has no
default.

Like pytest and MATLAB, this runs the branch's tracked code with your rights; the compile refuses an include from
outside the checkout.

Promises:
- Offer ``identity``, ``run`` and ``fold`` for the ``java`` backend through the shared
  build step.
"""

from .. import build

globals().update(build.interface('java'))
