# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The language readers of the test graph, and the one lookup that names a path's reader.

Each reader is a module (``python/reader.py``, ``matlab/reader.py``, ``markdown/reader.py``) that turns a file into the
facts ``core/facts.py`` describes. It sets ``ROLE`` to ``'code'`` for source files or ``'document'`` for prose files
that carry declarations. The core asks ``reader_for(path)`` and never tests a file suffix itself. A reader that is
configured per project (MATLAB, JavaScript, Julia, Rust, R, C, C++, Fortran, Java) also sets ``PLUGIN`` to its plugin name; ``reader_for`` stays
configuration-free and the core skips such a reader unless ``config['plugins']`` holds that name, so a ``.m``, ``.js``,
``.jl``, ``.rs``, ``.R``, ``.c``, ``.cpp``, ``.f90`` or ``.java`` file in a project without the plugin stays data. The native readers share the scanner in ``core/scan.py``. The command shares reader facts through ``fact_cache.py``.

A language that runs tests also has a runner, ``languages/<name>/runner.py``. The core asks ``runner_for(backend)`` when
it runs a batch, never when the core is imported, so a runner may import from ``core/`` and the core never imports a
runner at load time. The core starts, folds and checks a run through the names below and never names a test framework
itself.

What a runner gives the core. ``identity(root, *, config)`` returns the evidence identity of the runtime (a dict the
core binds into the environment fingerprint), or ``None`` when the runtime adds none. ``run(root, paths, *, config,
**options)`` runs the named test files in the private checkout and returns ``(status, raw)``: an exit status (0 or 1
for a finished run) and the runner's evidence. The core passes ``workers`` and ``mark`` and, for a release run,
``release`` and a release spot check's ``shuffle_seed``; a runner ignores an option it has no use for. A runner with
``reports_runtime`` true also puts its measured runtime in ``raw['runtime']``; after the call the core marks the launch in its
run totals and compares that runtime with the identity the fingerprint approved. ``fold(root, paths, status, raw, *,
config, **options)`` returns the per-file rows ``{path: {'outcome', 'skipped', 'seconds'}}`` and ``''``, or
``(None, why)`` to record nothing. A row may add ``skips``: each skipped case's outcome, phase, reason and observed
source, saved with the result so a release can check its skips. Every runner gives them: Python from its plug-in,
the others from the ``skip`` line of their report (``launch.py``); a file whose skips are not all named stays
unpassed in a no-skip tier at release.

An optional ``observation_stamp(root, *, config)`` reads installed inputs without running tests or loading project code
and returns their SHA-256. A runner that offers it supplies a per-file ``observation`` from ``fold`` and from its progress
lines, as ``v1:<installed inputs SHA-256>:<observed inputs SHA-256>``. The ordinary graph records this with
the file's source key and checks the installed inputs again before saving or reusing the result. ``live_progress`` says
whether the run reports files as they finish: it appends one header line and then one line per finished file to
``progress.jsonl`` in a folder it passes to the core's ``progress(folder)`` callback (``core/formats.py`` reads it, and checks every
line the same way for every language). A runner may also offer ``progress_evidence(folder, header, *, workers,
package_mode)``, which returns the evidence the header stands for (None until it is whole; ``ValueError`` if it is
unusable), ``admit_evidence(root, evidence, workers, markExpr, *, config)``, which returns a reason to stop saving
per file or ``''``, and ``progress_check(line, result, evidence, workers)``, which returns the file's result (skips
added) or None; without them the evidence is the header. ``reports_runtime`` says the runner's files carry
their runtime in the evidence; Python does not.

Optional hooks and flags the core calls on a runner, each only when the runner has it. Python implements all of them; the
other languages implement only some (for example ``progress_check`` and ``project_inputs``), and a language that wants the rest (Julia's manifest, R's installed packages) adds its own.

- ``keeps_identity`` (flag) and ``recheck_identity(root, record, *, config)``. With the flag the core stores the identity's
  ``stamp`` whole beside a hash of the rest (the 4,096-byte cap stays on the whole ``programs`` field, across every runner), and a
  command that starts no program (``preview``, ``status``, the release check) asks the runner to recheck a saved record.
  It returns the identity the record still stands for, or None; ``record`` is None when nothing is saved. The core hands
  the result back as ``config['identities']`` so ``identity`` replays it instead of observing again.
- ``launch_refusal(root, *, config, workers)`` returns ``''`` or one reason this runner refuses the launch (settings that could
  redirect it, a missing worker package). An ordinary run asks before it converts or reads the graph's store; a preview,
  which changes nothing, asks after reading the saved identities; a resumed run asks again with its saved worker count.
- ``applies_marks`` (flag): the runner honors ``mark``, so the core may split its canaries by program marker.
- ``uses_guard_globs`` (flag): the runner receives ``guard_globs`` with the graph's admitted matches by pattern,
  including an empty tuple for a pattern that matches no file.
- ``clerical_keys`` (set), ``program_keys``, ``moved_keys``, ``requires_settings``, ``validate_settings(entry)``: which keys of the
  language's table entry change no result (``settings_hash`` leaves them out), which it accepts, which an older table kept at
  the top level, and the check of them. ``root_file_keys`` (set) names the entry keys whose value is a settings file in
  the checkout root; the core checks that the file exists, and keeps it apart from ``root_files`` and plugin setup files.
  ``marker_keys`` (set) names the entry keys whose value is a mark name; the table's skip and program markers must
  differ from it.
- ``project_inputs(entry)`` names the tracked checkout-relative programs and files the entry points to. Each joins the
  result key of the language's tests as an ``input:`` entry, so a saved pass goes stale when it changes, and an edit to
  one selects those tests, in every language alike.
- ``init_defaults(root, parsed, *, tests, required)`` gives ``init`` the language's defaults: ``{'tests', 'roots',
  'pythonpath', 'entry', 'canary'}`` (the tests folder, ``(path, kind)`` roots, ``pythonpath`` folders, the entry's keys
  and a ``(relative path, text)`` canary test to write, or None), or None when the language has no tests there. With
  ``required`` it refuses in its own words instead of returning None. It writes nothing; ``tests`` is the folder to
  use, or None to let the language find its own.

Each test language's reader offers ``file_marks(path, raw, *, config)``, which says from the source alone whether this host
leaves the file out (``left_out``), whether it carries the guard mark (``guarded``) and the host of each marked case or
whole file (``marks``: ``nt`` or ``posix``, with named variants, keyed ``path::case`` or by the path alone); and
``declared_skip(raw, node, reason, phase, observed, *, config)``, which returns the conditions under which the source
declares that skip, or None. Python reads its marks (``python/marks.py``); every other language reads one
``Test host: nt`` or ``Test host: posix`` comment, in the file's opening comments for the whole file or directly above
a case for that case, and returns a skip form's own source text as its one condition (``core.scan.Reader``).
``plugin_module(config)`` (Python only) returns the dotted name of the pytest plug-in and refuses a tool folder that is
no module path.

Promises:
- ``reader_for`` returns the reader that handles a path, or None for a path no reader reads.
- ``test_files`` returns the file-naming rules a backend's reader declares, and None for a name no backend registers.
- ``runner_for`` returns the runner of a registered test backend and refuses a backend with none.
- ``reuse_source_analysis`` makes the readers' memoized facts live for one command and drops them after it.
- ``interpreter_version`` returns the running Python version identifier for persistent cache keys.
- ``FACTS_FORMAT`` is raised when a graph adapter, ``core/facts.py`` or ``core/scan.py`` changes what it stores for an unchanged file, or when the cache file's format changes. A shared reader's change raises the shared package's own ``FACTS_FORMAT``, which the cache also records. Saved facts are keyed on file bytes and not on reader code.
- ``attach_fact_cache`` binds a persistent ``FactCache`` to the active ``reuse_source_analysis`` scope.
- ``FactCache`` keys persisted reader facts by interpreter, frozen settings, call, reader, path, bytes hash, and args, discarding the saved facts only on a format, shared readers' version, checksum, or shape mismatch (never on an edit to graph code) and pruning foreign/oldest entries under the size cap.
- ``summarize``, ``definition_digests``, ``block_digests``, ``file_digest``, ``guard_declaration``, ``test_hash``, and ``owner_hash`` reuse command-wide memo and any attached ``FactCache`` before calling the underlying reader.
"""

from .registry import (
    BACKENDS, FORMAT_13_NAMES, RUNNER_FILE_KEYS, TestFiles, reader_for,
    runner_for, source_package, test_files,
)
from .fact_cache import (
    FACTS_FORMAT, FACTS_LIMIT, FACTS_MAX_ENTRIES, FactCache, attach_fact_cache,
    block_digests, definition_digests, file_digest, guard_declaration,
    interpreter_version, owner_hash, reuse_source_analysis, source_fact,
    summarize, test_hash,
)
