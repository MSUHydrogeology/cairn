# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""What a language's test runner gives the core. This module holds the description only, no logic.

A runner is the module ``languages/<name>/runner.py``. The core finds it with ``languages.runner_for(backend)``,
called when a batch runs and never when the core is imported, so a runner may import from ``core/`` and the core
never imports a runner at load time. The core starts, folds and checks a run through these names and does not
test which framework is behind them.

Promises:
- ``identity(root, *, config)`` returns the evidence identity of the runtime (a dict the core binds into the
  environment fingerprint), or ``None`` when the runtime adds none. Python returns ``None``, which is why Python
  evidence carries no runner identity.
- ``run(root, paths, *, config, collect_only=False, **options)`` runs the named test files in the private checkout
  and returns ``(status, raw)``: an exit status (0 or 1 for a finished run) and the runner's evidence. The core
  passes ``workers`` and ``mark`` and, for a release collection, ``certificate``; a runner ignores an option it has
  no use for. A runner with ``native`` true also puts its measured runtime in ``raw['runtime']``; after the call the
  core marks the launch in its run totals and compares that runtime with the identity the fingerprint approved.
- ``fold(root, paths, status, raw, *, config, **options)`` returns the per-file rows
  ``{path: {'outcome', 'skipped', 'seconds'}}`` and ``''``, or ``(None, why)`` to record nothing.
- An optional ``observation_stamp(root, *, config)`` reads installed inputs without running tests or loading project
  code and returns their SHA-256. A runner that offers it supplies a per-file ``observation`` from both ``fold`` and
  ``progress_pass``, as ``v1:<installed inputs SHA-256>:<observed inputs SHA-256>``. The ordinary graph records this
  with the file's source key and checks the installed inputs again before saving or reusing the result.
- ``collect(release, candidate, raw, paths, *, config)`` and ``receipts(release, candidate, raw, paths, expected,
  origin, *, config)`` are the release acquisition for the language. They call the readers in ``graph_release.py``,
  which stay there because that module reads the candidate tree; the runner only names which readers apply.
- ``live_progress`` says whether the run reports files as they finish. A runner where it is true also offers
  ``ProgressReader``, ``admit_evidence`` and ``progress_pass``, which the core's per-file saver calls.
- ``native`` says the runner's files carry their backend name in the release origin and their runtime in the
  evidence. Python is not native.
- ``plugin_module(config)`` (Python only) returns the dotted name of the pytest plug-in and refuses a tool folder
  that is no module path.
"""
