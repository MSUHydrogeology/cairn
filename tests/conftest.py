"""Pytest conftest for Cairn's bootstrap test suite.

Carries several mechanisms, all stdlib-only and all inert unless explicitly
activated: the **order-independence shuffle hook**, the **release-mode outcome
rule** and the **broad-run guard** (documented at
the section that implements it, near the end of this file).

Release mode (``CAIRN_RELEASE_GATE_ACTIVE``)
--------------------------------------------

An explicit release-mode run returns nonzero when pytest reports a skip,
xfail or xpass. The graph uses its own collector to verify exact outcomes.
The shared native marker gives graph runs a stable opposite-platform skip.

Three boundaries, each deliberate:

* **Without the token -- including at any other value -- contributor
  behaviour is unchanged.**  A local skip is a feature for someone
  without dev-deps installed; only a release run refuses it.
* It is an **outcome rule, not a marker census**.  An *inactive*
  ``skipif`` marker (condition false, test ran normally) does not fail
  a release for existing.  Counting markers would refuse a release for
  a skip that never happened.
* An **already-failing or interrupted session stays at its own exit
  code**.  Overwriting a ``2`` (interrupted) with a ``1`` would hide
  the more serious outcome behind the less serious one.

When pytest is invoked without ``--quality-gate-shuffle-seed``
(the normal case), the hook is a no-op and tests run in the
default collection order.  When the flag is passed, the hook
deterministically reorders ``items`` using a fresh ``random.Random``
seeded with the int value, so the same seed always produces the
same order.

Repeat-call protection: an invocation can pass multiple
``--quality-gate-shuffle-seed`` values; pytest keeps only the last
one.  That is sufficient for the quality-gate sub-gate's "run once
per seed" contract (the sub-gate spawns a subprocess per seed).

Promises:
- The shuffle hook is deterministic for a supplied seed and inert without one.
- Explicit release mode refuses incomplete execution. The graph verifies its own evidence.
- Cases the source `native` mark names skip on the opposite platform.
- Routine test runs above ten files need explicit approval for their scope before test module collection.
- A pytest run the test graph did not start is refused before any test runs, except a collect-only run and the quality gate's shuffle run.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest

try:                                        # POSIX only; Windows is unclaimed.
    import fcntl
except ImportError:                         # pragma: no cover
    fcntl = None                            # type: ignore[assignment]

RELEASE_GATE_ENV = "CAIRN_RELEASE_GATE_ACTIVE"
RELEASE_GATE_VALUE = "1"

#: The broad-run override and its **one** recognized value.  Same
#: equality-not-truthiness rule as the release token above, and for the same
#: reason: a guard that switches off on any non-empty string switches off on a
#: stale ``=0`` left in a shell, which is the one case where the operator
#: believes it is on.
FULL_SUITE_ENV = "CAIRN_FULL_SUITE"
FULL_SUITE_VALUE = "1"

_PARALLEL_CONTROLLER_CONFIG = None
_PARALLEL_COLLECTED_FILES: set[str] = set()
_PARALLEL_COLLECTION_FAILED = False
#: A run spanning more than this many distinct test *files* is refused.
#:
#: Files, not test items, because file span is what separates a scoped run from
#: a broad one.  Measured on this repository: a full collection spans ~115 files
#: and ~4,400 items, while the six-file mapping used for scoped work spans 6
#: files and over a thousand items.  File span discriminates by roughly 20x
#: where item count barely discriminates at all -- a single parametrized module
#: can carry more items than an entire scoped mapping.
def _table_limits():
    """Read the run-file limits from the graph table (``pyproject.toml``), the one place they live."""
    import tomllib  # noqa: PLC0415
    here = Path(__file__).resolve()
    found = next((folder / "pyproject.toml" for folder in here.parents if (folder / "pyproject.toml").is_file()), None)
    try:
        table = tomllib.loads(found.read_text(encoding="utf-8")) if found is not None else {}
    except (OSError, ValueError):
        return 10, 10
    table = table.get("tool", {}).get("test_graph", {})
    return table.get("broad_run_file_threshold", 10), table.get("routine_run_file_threshold", 10)


BROAD_RUN_FILE_THRESHOLD, ROUTINE_RUN_FILE_THRESHOLD = _table_limits()
APPROVED_TEST_FILES_ENV = "CAIRN_APPROVED_TEST_FILES"
GRAPH_LAUNCH_REQUEST_ENV = "CAIRN_GRAPH_LAUNCH_REQUEST"

#: Every hook this module implements, captured at definition time.
#:
#: **Appending a same-named ``def`` to this file rebinds the module attribute
#: and silently REMOVES the original.** That is ordinary Python, and it is a
#: live hazard here because this conftest is a shared surface several plans add
#: hooks to. Measured 2026-08-21 against the shipped file: appending a benign
#: ``pytest_sessionfinish`` took the **release-mode outcome rule** with it, so a
#: release run that skipped a security gate went from refusing (exit 1) to
#: reporting itself clean (exit 0). The same append deleted the broad-run guard,
#: and an equivalent one in a test file made that test pass against code a
#: Security Review had already found defective.
#:
#: Every deletion of that kind is silent by construction: nothing is missing, a
#: function of the right name is present, and it does something reasonable.
_OWNED_HOOKS: dict[str, object] = {}


def _own(fn):
    """Record a hook implementation so that shadowing it becomes detectable.

    **Refuses a second registration of a name already held**, and that refusal
    is the load-bearing half. Without it the decorator disarms the guard it
    exists to arm: a shadowing ``def`` carrying ``@_own`` -- which is exactly
    what an agent copying this file's own convention writes, since ``@_own``
    sits above every hook here -- overwrites the record of the function it just
    deleted, leaving the identity check comparing the shadow against itself.
    Measured: that restores the complete pre-fix hazard, silently, and stays
    silent under the order-independence seed.

    The collision is visible at the second decoration, which is why this needs
    no ordering trick: import order is definition order.
    """
    name = fn.__name__
    if name in _OWNED_HOOKS:
        raise RuntimeError(
            "bootstrap/tests/conftest.py defines " + name + " twice. The "
            "second definition replaces the first and would delete it "
            "silently -- including, depending on the name, the release-mode "
            "outcome rule or the broad-run guard. Extend the existing hook "
            "instead of adding another."
        )
    _OWNED_HOOKS[name] = fn
    return fn


def _refuse_if_a_hook_was_shadowed() -> None:
    """Refuse the session if any hook this module owns has been replaced.

    Checked from inside a hook rather than at module scope on purpose: module
    scope executes top-to-bottom, so a check placed in the file body runs
    *before* an append further down and sees the state it is meant to catch as
    still correct. A hook body runs after the import has completed, which is the
    only moment the final bindings are visible.

    Runs from ``pytest_addhooks``, which is call #1 for a conftest plugin --
    ahead of ``pytest_addoption``. An earlier version ran from ``addoption`` and
    claimed no earlier hook existed; that was false, and it left an append
    shadowing both hooks silent.

    **A known limit, stated rather than left to be rediscovered.** The
    comparison is by object identity (``globals().get(name) is not fn``), so
    it catches every *rebinding* of the module attribute -- a second ``def``,
    a ``functools.wraps`` wrap, a bare reassignment -- because all of those
    make ``globals()[name]`` a different object from the one ``_own`` recorded.
    It does **not** catch a mutation of that *same* object's internals:
    ``pytest_sessionfinish.__code__ = other.__code__`` leaves the name bound
    to the identical object ``_OWNED_HOOKS`` already holds, so the comparison
    finds nothing to report. Measured: this silences the release-mode outcome
    rule as completely as the pre-fix hazard -- exit 0, no ``RELEASE MODE``
    report, no diagnostic anywhere -- on a tree with a real skip present.  An
    explicit ``_OWNED_HOOKS.pop(name)`` ahead of a shadowing ``def`` reaches
    the same result by a different route (the shadow's own identity check
    then compares the registry against itself). Both require code written
    specifically to defeat this check; neither is the accidental shadowing --
    a future contributor copying this file's own ``def``/``@_own`` idiom --
    this guard was built to catch, and neither is closed here.
    """
    shadowed = sorted(
        name for name, fn in _OWNED_HOOKS.items()
        if globals().get(name) is not fn
    )
    if shadowed:
        raise pytest.UsageError(
            "Refusing to run: this conftest's hook(s) "
            + ", ".join(shadowed)
            + " have been replaced by a later definition in the same "
            "module. A same-named `def` -- or any other rebinding, including "
            "a `functools.wraps` wrapper -- appended to this file changes "
            "what pluggy will call, and this check cannot tell a wrap from a "
            "deletion: either way the binding recorded at import time, which "
            "may be the release-mode outcome rule or the broad-run guard, is "
            "no longer what runs. Extend the existing hook -- an "
            "unrecognised `pytest_*` name is refused by pytest itself."
        )


#: ``{outcome: {nodeid, ...}}`` for the current session.  A set, so a node
#: reporting the same refused outcome in more than one phase is one offender.
_REFUSED: dict[str, set[str]] = {}


def _release_mode() -> bool:
    """True only for the exact recognized pair.

    Equality, not truthiness: ``CAIRN_RELEASE_GATE_ACTIVE=0`` must **not**
    activate release mode, and neither must a stray non-empty value left in a
    shell.  A release posture that switches on by accident is one a
    contributor learns to work around.
    """
    return os.environ.get(RELEASE_GATE_ENV) == RELEASE_GATE_VALUE


@_own
def pytest_addhooks(pluginmanager):
    """Earliest hook a plugin receives -- call #1, ahead of ``pytest_addoption``.

    The shadow check runs here rather than in ``pytest_addoption`` so that an
    append shadowing *both* is still caught. Measured hook order for a conftest
    plugin: ``pytest_addhooks`` then ``pytest_addoption``. An earlier review
    recorded that no earlier hook existed; that was false, and the residual it
    described was therefore avoidable rather than necessary.
    """
    _refuse_if_a_hook_was_shadowed()


@_own
def pytest_addoption(parser):
    """Register the ``--quality-gate-shuffle-seed`` flag, and verify this
    module's own hooks have not been shadowed.

    Default ``None`` means "do not shuffle" (the normal pytest
    invocation path).  Any int activates the shuffle.
    """
    parser.addoption(
        "--quality-gate-shuffle-seed",
        action="store",
        default=None,
        type=int,
        help=(
            "If set, shuffle test collection order deterministically "
            "using this integer as the seed.  Stdlib `random.Random`; "
            "no pytest plugin dependency.  Used by "
            "scripts/quality_gate.py --sub order-independence."
        ),
    )


@_own
@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_collection_modifyitems(config, items):
    """Apply native host markers and shuffle items under the requested seed.

    A deterministic shuffle: the same seed always produces the same
    permutation, so a failing seed is reproducible.
    """
    seed = config.getoption("--quality-gate-shuffle-seed")
    _apply_native_marks(items)
    if seed is None:
        result = yield
        return result
    rng = random.Random(seed)
    rng.shuffle(items)
    result = yield
    return result


_NATIVE_READER = "dev/release/check_release_test_members.py"


def _native_reader():
    """The checker's native-mark reader, loaded by path; ``None`` where it is absent.

    Absent means a scratch fixture tree that copies conftest.py alone. Such a
    tree has no marks, so nothing is skipped there -- the safe direction.
    """
    import importlib.util

    path = _suite_root().parent / _NATIVE_READER
    if not path.is_file():
        return None
    spec = importlib.util.spec_from_file_location("_cairn_native_marks", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _apply_native_marks(items) -> None:
    """Skip, in this run, each collected test whose ``native`` mark names the other host.

    The reader is the one source of the marks. Pytest applies the same marks
    itself, so before any skip the two must agree for every collected function:
    a mark pytest applied that the reader does not read, a reader entry pytest
    did not apply, or a different host or variant set all fail collection.
    Unnamed variants of a variant-marked function correctly read as no mark.
    """
    root = _suite_root().parent
    reader = _native_reader()
    if os.name not in ("nt", "posix"):
        raise RuntimeError(f"unsupported os.name for native test policy: {os.name}")
    host = "nt" if os.name == "nt" else "posix"
    marks = {}
    if reader is not None:
        files = set()
        for item in items:
            try:
                files.add(Path(str(item.path)).resolve().relative_to(root).as_posix())
            except ValueError:
                continue
        files = sorted(name for name in files
                       if "native" in (root / name).read_text(encoding="utf-8"))
        try:
            marks = reader.native_marks(root, files)
        except reader.CheckError as exc:
            raise pytest.UsageError(f"native marks: {exc} [{exc.code}]") from exc
    disagreed = set()
    for item in items:
        function = item.nodeid.partition("[")[0]
        applied = item.get_closest_marker("native")
        seen = None if applied is None else (
            applied.args[0] if applied.args else None,
            frozenset(applied.kwargs["variants"]) if "variants" in applied.kwargs else None)
        entry = marks.get(function)
        expected = None if entry is None else (entry.host, entry.variants)
        if seen != expected:
            disagreed.add(function)
    if disagreed:
        raise pytest.UsageError(
            "native marks disagree with the reader's source reading for: "
            + ", ".join(sorted(disagreed)))
    for item in items:
        marked = None if reader is None else reader.native_host(marks, item.nodeid)
        if marked is not None and marked != host:
            item.add_marker(pytest.mark.skipif(
                True, reason=f"requires native {marked} test host"), append=False)


def _full_suite_override() -> bool:
    """True when the operator has explicitly allowed a broad run.

    Equality, not truthiness, matching ``_release_mode`` -- see
    ``FULL_SUITE_ENV``.
    """
    return os.environ.get(FULL_SUITE_ENV) == FULL_SUITE_VALUE


def _release_launch(config) -> bool:
    return (bool(os.environ.get(GRAPH_LAUNCH_REQUEST_ENV))
            and bool(config.getoption("graph_release_launch", default=False))
            and bool(config.getoption("graph_results", default=None)))


def _scope_limit(config) -> int:
    return BROAD_RUN_FILE_THRESHOLD if _release_launch(config) else ROUTINE_RUN_FILE_THRESHOLD


def _selection_path(config, arg: str) -> Path:
    return (config.invocation_params.dir / arg.partition("::")[0]).resolve()


def _approved_partial_files(config):
    raw = os.environ.get(APPROVED_TEST_FILES_ENV)
    if raw is None:
        return None
    try:
        paths = {_selection_path(config, arg) for arg in config.args}
        if config.getoption("pyargs", default=False) or any(not path.is_file() for path in paths):
            raise ValueError("approval requires named files")
        scope = sorted(path.relative_to(config.rootpath.resolve()).as_posix() for path in paths)
        if not scope or json.loads(raw) != [sys.platform, scope]:
            raise ValueError("approval and named scope differ")
    except (OSError, RuntimeError, ValueError):
        raise pytest.UsageError("Refusing a broad run: approval must match this host and exact named files.") from None
    return paths


def _possible_test_files(config, limit: int) -> set[Path]:
    from _pytest.pathlib import fnmatch_ex

    if config.getoption("pyargs", default=False) or not config.args:
        raise ValueError("selection does not name filesystem paths")
    files = set()
    patterns = config.getini("python_files")
    doctest_plugin = config.pluginmanager.hasplugin("doctest")
    doctests = doctest_plugin and config.getoption("doctestmodules", default=False)
    doctest_patterns = ()
    if doctest_plugin:
        doctest_patterns = config.getoption("doctestglob") or ("test*.txt",)
    for arg in config.args:
        path = _selection_path(config, arg)
        if path.is_file() or not path.exists():
            # Missing literal paths keep pytest's own argument diagnostics.
            files.add(path)
        elif path.is_dir() and "::" not in arg:
            for root, directories, names in os.walk(path, onerror=_raise_walk_error):
                directory = Path(root)
                for name in directories:
                    child = directory / name
                    if child.is_symlink() or getattr(child, "is_junction", lambda: False)():
                        raise ValueError("directory selection contains a redirected entry")
                for name in names:
                    child = directory / name
                    if ((child.suffix == ".py" and
                         (doctests or any(fnmatch_ex(pattern, child) for pattern in patterns)))
                            or (child.suffix != ".py" and
                                any(fnmatch_ex(pattern, child) for pattern in doctest_patterns))):
                        if child.is_symlink():
                            raise ValueError("directory selection contains a redirected test")
                        files.add(child.resolve())
                        if len(files) > limit:
                            return files
        else:
            raise ValueError("selection contains an unsupported path")
        if len(files) > limit:
            break
    return files


def _raise_walk_error(error):
    raise error


def _approved_whole_suite(config) -> bool:
    if not _full_suite_override():
        return False
    if _release_launch(config):
        return True
    if len(config.args) != 1 or config.getoption("pyargs", default=False):
        return False
    try:
        return _selection_path(config, config.args[0]) in {
            Path(__file__).resolve().parent, config.rootpath.resolve()}
    except (OSError, RuntimeError):
        return False


def _refuse_unapproved_scope(config) -> None:
    """Bound ordinary scope before pytest imports its selected test modules."""
    if config.getoption("collectonly", default=False):
        return
    approved = _approved_partial_files(config)
    if approved is not None:
        return
    if _approved_whole_suite(config):
        return
    limit = _scope_limit(config)
    try:
        files = _possible_test_files(config, limit)
    except (OSError, RuntimeError, ValueError):
        raise pytest.UsageError(
            "Refusing a broad run: the test file scope is unknown. Name the test files or use the approved whole-suite route."
        ) from None
    if len(files) > limit:
        raise pytest.UsageError(
            f"Refusing a broad run: selection spans more than {limit} test files before collection. "
            "Name fewer files or obtain approval for the exact host and file list."
        )


def _collected_file_paths(session) -> set[Path]:
    """Find the distinct test files the collected items came from.

    Reads ``item.path`` and falls back to ``item.fspath`` and then to the
    nodeid's pre-``::`` prefix.  An item that yields none of the three is
    counted as its own file rather than dropped: undercounting the span is the
    direction that lets a broad run through, so an unrecognized item shape
    fails toward refusal.
    """
    files = set()
    for i, item in enumerate(session.items):
        path = getattr(item, "path", None) or getattr(item, "fspath", None)
        if path is None:
            nodeid = getattr(item, "nodeid", "") or ""
            path = nodeid.split("::", 1)[0] or f"<unresolved-{i}>"
        files.add((session.config.rootpath / str(path)).resolve())
    return files


@_own
@pytest.hookimpl(wrapper=True)
def pytest_collection_finish(session):
    """Refuse a broad run nobody asked for.

    Runs at collection-finish, not in ``pytest_collection_modifyitems``:
    ``trylast`` there is a priority among equal-priority implementations, not a
    guarantee of last place, so a competing plugin can leave the guard reading
    a pre-filter item list.

    **A wrapper, and that is the load-bearing part.** The ``yield`` lets every
    ordinary ``pytest_collection_finish`` implementation run to completion
    first, and the guard is evaluated only on the path where all of them
    returned normally.  A plain hook cannot do this: it competes for ordering,
    so a competing implementation that aborts the session -- ``pytest.exit(...,
    returncode=7)``, say -- either runs after this one and never executes, or
    runs before it and is then overwritten.  Measured before this wrapper
    existed: a competing aborting hook at ``trylast`` never ran at all and its
    diagnostic vanished behind exit 4.

    **A known limit, stated because the wrapper does not close it.** Pluggy
    unwinds nested wrappers in the opposite order from entry, so an *outer*
    wrapper does its post-``yield`` work after this one returns.  Measured: a
    competing ``wrapper=True`` at default priority and at ``trylast`` both keep
    their exit code and diagnostic, but a competing ``wrapper=True,
    tryfirst=True`` loses to this guard's exit 4 and its diagnostic never
    appears.  That last shape is an open finding (FSI-SR1), not a closed one,
    and ``test_the_guard_loses_to_an_outer_tryfirst_wrapper``
    pins it as it actually behaves.  An earlier version of this docstring
    claimed the ``yield`` waits for *every* other implementation; it does not,
    and a docstring asserting a property the code lacks is worse than the gap
    it conceals.

    A cost prompt must never overwrite stronger evidence.  The run is over
    either way, so the prompt buys nothing -- and the exit code is the part a
    machine reads.
    """
    result = yield
    _refuse_broad_run_if_warranted(session)
    return result


def _refuse_broad_run_if_warranted(session) -> None:
    """The guard proper, called from ``pytest_collection_finish``'s wrapper
    after its own ``yield`` returns -- not after every competing hook has
    succeeded.  An outer ``wrapper=True, tryfirst=True`` implementation is
    still suspended at its own ``yield`` when this runs and has not succeeded
    yet (FSI-SR1, open); every other competing shape has.

    ``testsfailed`` alone is **not** sufficient evidence that collection went
    cleanly, which is the defect this function exists to close.  pytest carries
    a pending stop or fail disposition on the session that leaves
    ``testsfailed`` at zero: measured, a collection modifier setting
    ``session.shouldstop`` produced exit 2 at forty files and had it replaced
    by the guard's exit 4 at forty-one.  All three are consulted, and any of
    them means real evidence already exists and this guard stays silent.
    """
    if hasattr(session.config, "workerinput"):
        return
    if session.testsfailed:
        return
    if getattr(session, "shouldstop", False):
        return
    if getattr(session, "shouldfail", False):
        return
    reason = _collection_scope_error(session.config, _collected_file_paths(session))
    if reason:
        raise pytest.UsageError(reason)


def _collection_scope_error(config, paths) -> str:
    if config.getoption("collectonly", default=False) or _approved_whole_suite(config):
        return ""
    approved = _approved_partial_files(config)
    if approved is not None:
        if not paths <= approved:
            return "Refusing a broad run: collected files exceed the approved named scope."
    elif len(paths) > (limit := _scope_limit(config)):
        return f"Refusing a broad run: collected {len(paths)} test files (limit {limit})."
    return ""


@_own
@pytest.hookimpl(optionalhook=True)
def pytest_xdist_node_collection_finished(node, ids):
    """Refuse broad xdist selections on the controller before scheduling."""
    config = _PARALLEL_CONTROLLER_CONFIG
    if config is None:
        return
    _PARALLEL_COLLECTED_FILES.update(nodeid.split("::", 1)[0] for nodeid in ids)
    paths = {(config.rootpath / path).resolve() for path in _PARALLEL_COLLECTED_FILES}
    if reason := _collection_scope_error(config, paths):
        if _PARALLEL_COLLECTION_FAILED:
            pytest.exit("xdist worker collection failed", returncode=pytest.ExitCode.INTERRUPTED)
        pytest.exit(reason, returncode=pytest.ExitCode.USAGE_ERROR)


def _record_refused_report(report) -> None:
    """Record one runtime or collection report when release mode is active."""
    if not _release_mode():
        return
    if hasattr(report, "wasxfail"):
        outcome = "xpassed" if report.passed else "xfailed"
    elif report.skipped:
        outcome = "skipped"
    else:
        return
    _REFUSED.setdefault(outcome, set()).add(report.nodeid)


@_own
@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_cmdline_main(config):
    """Refuse xdist's early looponfail process before it starts a strict run."""
    if _release_mode() and getattr(config.option, "looponfail", False):
        raise pytest.UsageError(
            "strict release/native evidence does not support xdist workers")
    return (yield)


def _refuse_parallel_strict_run(config) -> None:
    """Keep strict release/native evidence on pytest's serial route."""
    worker = hasattr(config, "workerinput")
    options = config.option
    count = getattr(options, "numprocesses", None)
    requested = worker or (count not in (None, 0, "0", False)) or (
        getattr(options, "dist", "no") != "no" and bool(getattr(options, "tx", None)))
    if requested and _release_mode():
        raise pytest.UsageError(
            "strict release/native evidence does not support xdist workers")


@_own
def pytest_runtest_logreport(report):
    """Record release-refused test outcomes as they actually happen.

    Reading the report rather than the marker is the whole point: ``skipped``
    with a ``wasxfail`` attribute is an *xfail*, ``passed`` with one is an
    *xpass*, and ``skipped`` without one is a real skip -- in any phase
    (a ``skipif`` fires in setup, a ``pytest.skip()`` call in the test body).
    An inactive marker produces none of these and is invisible here, which is
    what makes this an outcome rule.

    """
    _record_refused_report(report)
@_own
def pytest_collectreport(report):
    """Record collection-time skips, which never reach runtest_logreport.

    Module-level ``pytest.importorskip`` and ``pytest.skip(...,
    allow_module_level=True)`` produce collection reports. They are incomplete
    release evidence for the same reason as a runtime skip.
    """
    global _PARALLEL_COLLECTION_FAILED
    if report.failed:
        _PARALLEL_COLLECTION_FAILED = True
    _record_refused_report(report)
def _refuse_plain_run(config) -> None:
    """Refuse a pytest run of these tests that the test graph did not start.

    The graph passes ``--graph-results``; a plain run records nothing, so the
    graph would run every file again. ``--collect-only`` runs no test, and the
    quality gate's order-independence run passes its own shuffle seed.
    """
    if (config.getoption("graph_results", default=None)
            or config.getoption("collectonly", default=False)
            or config.getoption("--quality-gate-shuffle-seed", default=None) is not None):
        return
    raise pytest.UsageError(
        "Refusing a plain pytest run: run these tests through the graph, "
        "python -B dev/tools/test_graph.py run --files <paths>")


@_own
def pytest_configure(config):
    """Register the per-change and host markers the collector applies."""
    global _PARALLEL_CONTROLLER_CONFIG, _PARALLEL_COLLECTION_FAILED
    _refuse_plain_run(config)
    if not hasattr(config, "workerinput"):
        _PARALLEL_CONTROLLER_CONFIG = config
        _PARALLEL_COLLECTED_FILES.clear()
        _PARALLEL_COLLECTION_FAILED = False
    config.addinivalue_line(
        "markers",
        "native(host, variants=None): this test runs only on its own host, 'posix' "
        "or 'nt'. Write it as pytest.mark.native(\"posix\") on a def test_* or on a "
        "method of a top-level class; variants= names the bracket contents it covers.",
    )
    _refuse_parallel_strict_run(config)
    _refuse_unapproved_scope(config)




@_own
def pytest_sessionfinish(session, exitstatus):
    """Run the release-mode outcome rule.

    It can change the session's exit status, which is why it owns this hook
    alone: anything sharing it would be running after a decision it cannot see.
    """
    _release_mode_outcome_rule(session, exitstatus)


def _release_mode_outcome_rule(session, exitstatus):
    """Refuse a release session that produced incomplete evidence.

    The report is printed whenever there is one -- an operator repairing a
    failing release run needs to see the skips too, not discover them on the
    next pass. Only the *exit code* is conditional: a session that already
    ended non-zero keeps its own code (see the module docstring).
    """
    if not _release_mode():
        return
    refused = {k: sorted(v) for k, v in _REFUSED.items() if v}
    if not refused:
        return
    total = sum(len(v) for v in refused.values())
    lines = [
        f"RELEASE MODE ({RELEASE_GATE_ENV}={RELEASE_GATE_VALUE}): "
        f"{total} outcome(s) are incomplete release evidence. A suite that "
        f"exits 0 after a skip says nothing about the code that did not run.",
    ]
    for outcome in sorted(refused):
        lines.append(f"  {outcome}:")
        lines.extend(f"    {nodeid}" for nodeid in refused[outcome])
    lines.append(
        "  Install the missing dev dependency, or make the guarded condition "
        "hold, and re-run. Outside release mode these are ordinary skips.")
    print("\n".join(lines), file=sys.stderr)
    if exitstatus == 0:
        session.exitstatus = 1


# --- Paths --------------------------------------------------------------------


def _suite_root() -> Path:
    """The directory containing this collector.

    This is the definition of "the suite root" the ``full`` classification is
    stated against: a session is ``full`` when it covered *its own* suite root
    completely.  Deriving it from ``__file__`` rather than from a constant is
    what lets a throwaway tree carrying a copy of this file exhibit the property
    without any recursion into the real suite.
    """
    return Path(__file__).resolve().parent













# --- Guards -------------------------------------------------------------------








# --- Accumulation -------------------------------------------------------------










# --- Sanitizing, capping, encoding --------------------------------------------












# --- head resolution ----------------------------------------------------------






# --- Scope classification -----------------------------------------------------






# --- Row construction ---------------------------------------------------------








# --- Durability ---------------------------------------------------------------




