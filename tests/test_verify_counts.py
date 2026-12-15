"""Unit coverage for the ``verify_counts`` registry verifier (Arm 3 of the
numeric-claim-verification fold-up).

Loads the shipped ``scripts/verify_counts.py`` + ``scripts/measurements.py``
by file path (the house ``spec_from_file_location`` pattern) so the tests
exercise the real files, not a re-implementation.

Guards:
- tests.verify_counts.main
- tests.verify_counts.parse_annotations
- tests.verify_counts.verify_text
- tests.measurements.MEASURE_FNS
- tests.measurements.REGISTRY
- tests.measurements.count_defs
- tests.measurements.count_files
- tests.measurements.count_lines
- tests.measurements.git_commits_in_range
- tests.measurements.measure
- templates/modules/default-on/verify_counts.py::main
- templates/modules/default-on/verify_counts.py::parse_annotations
- templates/modules/default-on/verify_counts.py::verify_text
- templates/modules/default-on/measurements.py::Invariant
- templates/modules/default-on/measurements.py::Snapshot
- templates/modules/default-on/measurements.py::count_defs
- templates/modules/default-on/measurements.py::count_files
- templates/modules/default-on/measurements.py::count_lines
- templates/modules/default-on/measurements.py::git_commits_in_range
- templates/modules/default-on/measurements.py::measure
- tests.token_budget.main
- templates/modules/default-on/measurements.py
- dev.tools._git_read.reads.run_git
- templates/modules/default-on/measurements.py::load_registry
- templates/modules/default-on/token_budget.py::main

Whole-file guard reasons:
templates/modules/default-on/measurements.py — copy


Checks:

* A verify annotation checks the number immediately before it on its own line, and no other number on that line.
* A measured count that differs from the annotated number is drift; a missing measured target is a measurement error. Both exit 1.
* An absent sibling root is a visible skip with exit 3, and drift outranks it.
* A snapshot passes only on its frozen value and ISO date, and is never re-measured.
* An annotation whose key is not registered is refused, with exit 1.
* Path measurements refuse targets that escape their root through symlinks or "..", and refuse unsafe git rev-ranges.
* A failed git history read is reported as an error, never as zero commits.
* The measurement helper runs from its own installed copy; a cached module or a decoy in the working directory is not used.

Pins the proposal/plan provisions:

* same-line annotation window; registry-authoritative ``as_of``;
  a ``Snapshot`` is never re-measured.
* an absent ``Invariant`` root degrades to a *visible* skip (exit 3),
  never a silent pass or a hard failure.
* Refusal -- an unregistered verify key is refused (exit 1), no silent pass.
* (Security) the ``count_*`` functions cannot escape their code-given
  ``root`` via a symlink, and ``git_commits_in_range`` rejects an unsafe
  rev-range and runs git ``shell=False``.
"""
from __future__ import annotations

import importlib.util
import ast
import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

from tests._repo_root import repository_root
from tests._windows_programs import make_symlink

CAIRN_ROOT = repository_root(Path(__file__))
VERIFY_COUNTS_SRC = CAIRN_ROOT / "tests" / "verify_counts.py"
MEASUREMENTS_SRC = CAIRN_ROOT / "tests" / "measurements.py"

pytestmark = pytest.mark.skipif(
    not (VERIFY_COUNTS_SRC.exists() and MEASUREMENTS_SRC.exists()),
    reason="verify_counts / measurements scripts not available",
)


_BINDING_MUTATIONS = ("missing", "cached-module")


def _seed_binding_repo(root: Path) -> None:
    env = {key: value for key, value in os.environ.items()
           if not key.startswith("GIT_")}
    env.update({
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "Cairn binding test",
        "GIT_AUTHOR_EMAIL": "binding-test@example.invalid",
        "GIT_COMMITTER_NAME": "Cairn binding test",
        "GIT_COMMITTER_EMAIL": "binding-test@example.invalid",
    })
    subprocess.run(["git", "-C", str(root), "init", "-q"], env=env,
                   check=True, capture_output=True)
    sample = root / "binding-seed.txt"
    sample.write_text("first\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "binding-seed.txt"],
                   env=env, check=True, capture_output=True)
    subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "first"],
                   env=env, check=True, capture_output=True)
    sample.write_text("second\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "binding-seed.txt"],
                   env=env, check=True, capture_output=True)
    subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "second"],
                   env=env, check=True, capture_output=True)


def _run_public_git_route(
    base: Path, rel: str, function: str, selected_args: tuple[str, ...],
    driver: str, *, mutation: bool, hostile: bool = True, seed=None,
):
    """Run a physical caller copy with a target-local hostile Git route."""
    real_git = shutil.which("git")
    assert real_git and Path(real_git).is_absolute()
    real_git = str(Path(real_git).resolve())

    base.mkdir(parents=True, exist_ok=True)
    delivery = base / "delivery"
    if seed is None:
        delivery.mkdir()
        _seed_binding_repo(delivery)
    else:
        seed(delivery)

    caller = delivery / rel
    caller.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(CAIRN_ROOT / rel, caller)
    tools = delivery / "tools"
    tools.mkdir(exist_ok=True)
    shutil.copy(CAIRN_ROOT / "dev/tools/tool_startup.py", tools / "tool_startup.py")
    shutil.copytree(CAIRN_ROOT / "dev/tools/_bounded", tools / "_bounded",
                    ignore=shutil.ignore_patterns("__pycache__"), dirs_exist_ok=True)
    shutil.copytree(CAIRN_ROOT / "dev/tools/_git_read", tools / "_git_read",
                    ignore=shutil.ignore_patterns("__pycache__"), dirs_exist_ok=True)
    helper = tools / "_git_read" / "__init__.py"
    helper_bytes = helper.read_bytes() + (
        b"\nimport os as _route_os\n"
        b"from pathlib import Path as _route_Path\n"
        b"if 'CAIRN_TEST_HELPER_MARKER' in _route_os.environ:\n"
        b"    with _route_Path(_route_os.environ['CAIRN_TEST_HELPER_MARKER'])"
        b".open('a', encoding='utf-8') as _route_marker:\n"
        b"        _route_marker.write('helper-ran\\n')\n"
    )
    helper.write_bytes(helper_bytes)
    source = caller.read_text(encoding="utf-8")

    tree = ast.parse(source)
    owners = [node for node in ast.walk(tree)
              if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
              and node.name == function]
    assert len(owners) == 1, f"{rel} lacks unique function {function}"
    calls = [node for node in ast.walk(owners[0])
             if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Attribute)
             and node.func.attr == "run_git"
             and isinstance(node.func.value, ast.Name)
             and node.func.value.id == "_GIT_READ"]
    assert len(calls) == 1, f"{rel}:{function} has {len(calls)} run_git calls"
    call = calls[0]
    assert len(call.args) >= 2
    target_arg = ast.get_source_segment(source, call.args[0])
    args_arg = ast.get_source_segment(source, call.args[1])
    original_call = ast.get_source_segment(source, call)
    assert target_arg and args_arg and original_call
    if mutation:
        original_call, replacements = original_call.replace(
            "_GIT_READ.run_git(", "_cairn_test_route_adapter(", 1), 1
        assert replacements == 1
    wrapped_call = (
        f"_cairn_test_route_call({target_arg}, {args_arg}, "
        f"lambda: {original_call})"
    )
    lines = source.splitlines(keepends=True)
    starts = [0]
    for line in lines:
        starts.append(starts[-1] + len(line))
    start_line, end_line = call.lineno - 1, call.end_lineno - 1
    source_bytes = source.encode("utf-8")
    start = len(source[:starts[start_line]].encode("utf-8")) + call.col_offset
    end = len(source[:starts[end_line]].encode("utf-8")) + call.end_col_offset
    source = (source_bytes[:start] + wrapped_call.encode("utf-8")
              + source_bytes[end:]).decode("utf-8")
    source += '''

def _cairn_test_route_call(target, args, invoke):
    import json as _route_json
    import os as _route_os
    selected = tuple(args) == tuple(_route_json.loads(
        _route_os.environ["CAIRN_TEST_ROUTE_ARGS"]))
    old_path = _route_os.environ.get("PATH", "")
    if selected:
        from pathlib import Path as _route_Path
        _route_Path(_route_os.environ["CAIRN_TEST_ROUTE_TRIGGER"]).write_text(
            "triggered", encoding="utf-8")
        with _route_Path(_route_os.environ["CAIRN_TEST_ROUTE_TRACE"]).open(
                "a", encoding="utf-8") as _route_trace:
            _route_trace.write("trigger\\n")
        _route_os.environ["PATH"] = _route_os.environ["CAIRN_TEST_ROUTE_PATH"]
    try:
        return invoke()
    finally:
        if selected:
            _route_os.environ["PATH"] = old_path

def _cairn_test_route_adapter(target, args, **kwargs):
    import json as _route_json
    import os as _route_os
    import subprocess as _route_subprocess
    import types as _route_types
    selected = tuple(args) == tuple(_route_json.loads(
        _route_os.environ["CAIRN_TEST_ROUTE_ARGS"]))
    if not selected:
        return _GIT_READ.run_git(target, args, **kwargs)
    completed = _route_subprocess.run(
        ["git", *args], cwd=target, env=_route_os.environ.copy(),
        stdout=_route_subprocess.PIPE, stderr=_route_subprocess.PIPE,
        check=False)
    return _route_types.SimpleNamespace(
        state="completed", returncode=completed.returncode,
        stdout=completed.stdout)
'''
    caller.write_text(source, encoding="utf-8")

    route_bin = delivery / "route-bin"
    route_bin.mkdir()
    git_marker = base / "hostile-git-marker"
    wrapper = route_bin / "git"
    wrapper.write_text(
        "#!/bin/sh\n"
        f"printf 'git\\n' >> {shlex.quote(str(base / 'route-events'))}\n"
        f"printf x > {shlex.quote(str(git_marker))}\n"
        f"exec {shlex.quote(real_git)} \"$@\"\n",
        encoding="utf-8",
    )
    wrapper.chmod(0o755)
    trigger = base / "route-trigger"
    trace = base / "route-events"
    helper_marker = base / "helper-marker"
    outside = base / "outside"
    outside.mkdir()
    env = {key: value for key, value in os.environ.items()
           if not key.startswith("GIT_") and key != "PYTHONPATH"}
    route_path = (str(route_bin) + os.pathsep + os.environ.get("PATH", "")
                  if hostile else os.environ.get("PATH", ""))
    env.update({
        "CAIRN_TEST_ROUTE_ARGS": json.dumps(list(selected_args)),
        "CAIRN_TEST_ROUTE_PATH": route_path,
        "CAIRN_TEST_ROUTE_TRIGGER": str(trigger),
        "CAIRN_TEST_ROUTE_TRACE": str(trace),
        "CAIRN_TEST_HELPER_MARKER": str(helper_marker),
        "CAIRN_TEST_TARGET_ROOT": str(delivery),
        "CAIRN_TEST_CALLER": str(caller),
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
    })
    result = subprocess.run(
        [sys.executable, "-c", driver], cwd=outside, env=env,
        text=True, capture_output=True, timeout=30,
    )
    return result, trigger, git_marker, helper_marker, trace


def _assert_public_route_triplet(
    base: Path, rel: str, function: str, selected_args: tuple[str, ...],
    success_driver: str, refusal_driver: str, *, seed=None,
):
    clean = _run_public_git_route(
        base / "clean", rel, function, selected_args, success_driver,
        mutation=False, hostile=False, seed=seed)
    safe = _run_public_git_route(
        base / "safe", rel, function, selected_args, refusal_driver,
        mutation=False, hostile=True, seed=seed)
    unsafe = _run_public_git_route(
        base / "unsafe", rel, function, selected_args, success_driver,
        mutation=True, hostile=True, seed=seed)
    assert clean[0].returncode == 0, clean[0].stderr
    assert unsafe[0].returncode == 0, unsafe[0].stderr
    assert clean[0].stdout == unsafe[0].stdout
    assert safe[0].returncode == 0, safe[0].stderr
    assert safe[0].stdout.strip() == "route-refused"
    for result, trigger, _git_marker, helper_marker, trace in (clean, safe, unsafe):
        assert trigger.read_text(encoding="utf-8") == "triggered"
        expected_events = ["trigger", "git"] if _git_marker.exists() else ["trigger"]
        assert trace.read_text(encoding="utf-8").splitlines() == expected_events
        assert helper_marker.read_text(encoding="utf-8").splitlines() == [
            "helper-ran",
        ]
    assert not clean[2].exists(), "clean PATH unexpectedly selected hostile Git"
    assert not safe[2].exists(), "safe reader executed target-local Git"
    assert unsafe[2].exists(), "PATH mutant did not execute target-local Git"
    return clean[0], safe[0], unsafe[0]


def _bound_member_run(base: Path, rel: str, mutation: str | None = None):
    """Run one copied first-importer in its shipped layout and hostile CWD."""
    delivery = base / "delivery"
    caller = delivery / rel
    caller.parent.mkdir(parents=True)
    shutil.copyfile(CAIRN_ROOT / rel, caller)
    tools = delivery / "tools"
    tools.mkdir(exist_ok=True)
    shutil.copy(CAIRN_ROOT / "dev/tools/tool_startup.py", tools / "tool_startup.py")
    shutil.copytree(CAIRN_ROOT / "dev/tools/_bounded", tools / "_bounded",
                    ignore=shutil.ignore_patterns("__pycache__"), dirs_exist_ok=True)
    shutil.copytree(CAIRN_ROOT / "dev/tools/_git_read", tools / "_git_read",
                    ignore=shutil.ignore_patterns("__pycache__"), dirs_exist_ok=True)
    helper = tools / "_git_read" / "__init__.py"
    helper_bytes = helper.read_bytes() + (
        b"\nimport os as _binding_os\n"
        b"from pathlib import Path as _binding_Path\n"
        b"if 'CAIRN_TEST_HELPER_MARKER' in _binding_os.environ:\n"
        b"    with _binding_Path(_binding_os.environ['CAIRN_TEST_HELPER_MARKER'])"
        b".open('a', encoding='utf-8') as _binding_marker:\n"
        b"        _binding_marker.write('helper-ran\\n')\n"
    )
    helper.write_bytes(helper_bytes)
    _seed_binding_repo(delivery)

    outside = base / "outside"
    outside.mkdir()
    helper_marker = base / "helper-marker"
    cwd_marker = base / "cwd-marker"
    cache_marker = base / "cache-marker"
    if mutation == "missing":
        helper.unlink()
    elif mutation not in (None, "cached-module"):
        raise AssertionError(f"unknown binding mutation {mutation}")

    cwd = outside / "cwd"
    decoy_tools = cwd / "tools"
    decoy_tools.mkdir(parents=True)
    decoy = decoy_tools / "_git_read" / "__init__.py"
    decoy.parent.mkdir()
    decoy.write_text(
        "from pathlib import Path\n"
        f"Path({str(cwd_marker)!r}).write_text('decoy')\n",
        encoding="utf-8",
    )
    (decoy_tools / "_git_read" / "__init__.py.sha256").write_text(
        hashlib.sha256(decoy.read_bytes()).hexdigest() + "\n", encoding="ascii",
    )
    env = {key: value for key, value in os.environ.items()
           if not key.startswith("GIT_") and key != "PYTHONPATH"}
    env.update({
        "CAIRN_TEST_HELPER_MARKER": str(helper_marker),
        "CAIRN_TEST_CACHE_MARKER": str(cache_marker),
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
    })
    if rel == "tests/measurements.py":
        action = (
            "import sys,importlib.util; from pathlib import Path; "
            f"spec=importlib.util.spec_from_file_location('binding_measurements',{str(caller)!r}); "
            "module=importlib.util.module_from_spec(spec); "
            "sys.modules[spec.name]=module; spec.loader.exec_module(module); "
            f"print(module.git_commits_in_range(Path({str(delivery)!r}), 'HEAD~1..HEAD'))"
        )
    else:
        action = (
            f"import runpy,sys; sys.argv=[{str(caller)!r},'--help']; "
            f"runpy.run_path({str(caller)!r},run_name='__main__')"
        )
    if mutation == "cached-module":
        action = (
            "import sys,types; poisoned=types.ModuleType('_cairn_verified_git_read'); "
            "exec(\"def __getattr__(name):\\n"
            f" from pathlib import Path; Path({cache_marker.as_posix()!r}).write_text('cache')\\n"
            " raise AssertionError('cached helper used')\", poisoned.__dict__); "
            "sys.modules['_cairn_verified_git_read']=poisoned; " + action
        )
    result = subprocess.run(
        [sys.executable, "-c", action], cwd=cwd, env=env,
        text=True, capture_output=True, timeout=30,
    )
    return result, helper_marker, cwd_marker, cache_marker


def _assert_bound_member_positive(base: Path, rel: str) -> None:
    result, helper_marker, cwd_marker, cache_marker = _bound_member_run(base, rel)
    assert result.returncode == 0, result.stderr
    if rel == "tests/measurements.py":
        assert result.stdout.strip() == "1", result.stdout
    assert helper_marker.read_text(encoding="utf-8").splitlines() == [
        "helper-ran",
    ]
    assert not cwd_marker.exists()
    assert not cache_marker.exists()


def _assert_bound_member_mutation(base: Path, rel: str, mutation: str) -> None:
    result, helper_marker, cwd_marker, cache_marker = _bound_member_run(
        base, rel, mutation,
    )
    if mutation == "cached-module":
        assert result.returncode == 0, result.stderr
        if rel == "scripts/measurements.py":
            assert result.stdout.strip() == "1", result.stdout
        assert helper_marker.read_text(encoding="utf-8").splitlines() == [
            "helper-ran",
        ]
        assert not cache_marker.exists()
    else:
        assert result.returncode != 0, result.stdout
        assert "git-read-binding-failed" in result.stderr, result.stderr
        assert not helper_marker.exists(), "refused binding executed helper bytes"
    assert not cwd_marker.exists(), "external CWD helper became authoritative"
    assert not cache_marker.exists(), "cached helper became authoritative"


def _load(name: str, src: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, src)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def m() -> ModuleType:
    return _load("_cairn_measurements_under_test", MEASUREMENTS_SRC)


@pytest.fixture(scope="module")
def vc() -> ModuleType:
    return _load("_cairn_verify_counts_under_test", VERIFY_COUNTS_SRC)


def _file_of_n_lines(root: Path, name: str, n: int) -> Path:
    path = root / name
    path.write_text("\n".join(f"line {i}" for i in range(n)) + "\n")
    return path


# ---------------------------------------------------------------------------
# Annotation parsing (the same-line, immediately-preceding window).
# ---------------------------------------------------------------------------


class TestAnnotationParsing:
    def test_immediately_preceding_number_is_the_one(self, vc):
        out = vc.parse_annotations(
            "the file is 786 lines `<!-- verify: k -->`."
        )
        assert out == [(1, 786, "k")]

    def test_thousands_grouped_number(self, vc):
        out = vc.parse_annotations("size 1,294 `<!-- verify: k -->`")
        assert out == [(1, 1294, "k")]

    def test_last_number_before_annotation_wins(self, vc):
        # Two numbers on the line: the one immediately preceding the
        # annotation (10) is verified, not an earlier one (3).
        out = vc.parse_annotations(
            "3 modules, 10 files `<!-- verify: k -->`"
        )
        assert out == [(1, 10, "k")]

    def test_number_on_a_different_line_is_not_picked_up(self, vc):
        out = vc.parse_annotations("786\nplain `<!-- verify: k -->`")
        assert out == [(2, None, "k")]

    def test_no_preceding_number_yields_none(self, vc):
        out = vc.parse_annotations("plain prose `<!-- verify: k -->`")
        assert out == [(1, None, "k")]


# ---------------------------------------------------------------------------
# Exit status through ``main``: 0 clean, 1 on drift / refusal / error, 3 on a
# visible skip, and a failure outranks a skip.
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "doc_text, expected_exit",
    [
        pytest.param("42 `<!-- verify: lines -->`", 0, id="matches-exits-0"),
        pytest.param("99 `<!-- verify: lines -->`", 1, id="drift-exits-1"),
        pytest.param("5 `<!-- verify: nope -->`", 1, id="unregistered-key-exits-1"),
        pytest.param(
            "42 `<!-- verify: missing_target -->`", 1, id="missing-target-exits-1"),
        pytest.param(
            "42 `<!-- verify: absent_root -->`", 3, id="absent-root-exits-3"),
        pytest.param(
            "99 `<!-- verify: lines -->`\n42 `<!-- verify: absent_root -->`",
            1, id="failure-outranks-skip"),
    ],
)
def test_main_exit_status_separates_failure_from_visible_skip(
    tmp_path, doc_text, expected_exit
):
    """Run ``main`` of a copy of the verifier (with the git helper it pins) whose
    registry is a test registry: a 42-line file, a file that is not there, a
    root that is not there."""
    _file_of_n_lines(tmp_path, "watch.py", 42)
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    (tmp_path / "tools").mkdir()
    shutil.copy(VERIFY_COUNTS_SRC, scripts / "verify_counts.py")
    shutil.copytree(CAIRN_ROOT / "dev" / "tools" / "_bounded", tmp_path / "tools" / "_bounded",
                    ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(CAIRN_ROOT / "dev" / "tools" / "_git_read", tmp_path / "tools" / "_git_read",
                    ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(CAIRN_ROOT / "dev" / "tools" / "tool_startup.py", tmp_path / "tools" / "tool_startup.py")
    root = f"Path({str(tmp_path)!r})"
    (scripts / "measurements.py").write_text(
        MEASUREMENTS_SRC.read_text(encoding="utf-8")
        + "\nREGISTRY = {\n"
        f"    'lines': Invariant({root}, 'count_lines', 'watch.py'),\n"
        f"    'missing_target': Invariant({root}, 'count_lines', 'gone.py'),\n"
        f"    'absent_root': Invariant("
        f"Path({str(tmp_path / 'no-such-sibling')!r}), 'count_lines', 'x.py'),\n"
        "}\n",
        encoding="utf-8",
    )
    verifier = _load("_cairn_verify_counts_registry_swap", scripts / "verify_counts.py")
    doc = tmp_path / "doc.md"
    doc.write_text(doc_text, encoding="utf-8")

    assert verifier.main([str(doc)]) == expected_exit


# ---------------------------------------------------------------------------
# Refusal -- unregistered key, no silent pass.
# ---------------------------------------------------------------------------


class TestRefusal:
    def test_annotation_without_number_is_error(self, vc, m, tmp_path):
        registry = {"k": m.Snapshot(5, "2026-01-01")}
        results = vc.verify_text(
            "prose only `<!-- verify: k -->`", tmp_path / "doc.md",
            registry, m,
        )
        assert [r.status for r in results] == ["error"]


# ---------------------------------------------------------------------------
# A Snapshot is never re-measured.
# ---------------------------------------------------------------------------


class TestSnapshot:
    def test_snapshot_passes_on_value_and_iso_date(self, vc, m, tmp_path):
        # The annotation sits immediately after the number; the ISO
        # as_of date appears elsewhere on the line (here, after it).
        registry = {"k": m.Snapshot(728, "2026-05-11")}
        results = vc.verify_text(
            "the suite had 728 tests `<!-- verify: k -->` (as_of 2026-05-11)",
            tmp_path / "doc.md", registry, m,
        )
        assert [r.status for r in results] == ["pass"]

    def test_snapshot_missing_iso_date_drifts(self, vc, m, tmp_path):
        registry = {"k": m.Snapshot(728, "2026-05-11")}
        results = vc.verify_text(
            "the suite had 728 tests `<!-- verify: k -->`",
            tmp_path / "doc.md", registry, m,
        )
        assert [r.status for r in results] == ["drift"]
        assert "as_of" in results[0].message

    def test_snapshot_wrong_value_drifts(self, vc, m, tmp_path):
        registry = {"k": m.Snapshot(728, "2026-05-11")}
        results = vc.verify_text(
            "the count was 999 `<!-- verify: k -->` (as_of 2026-05-11)",
            tmp_path / "doc.md", registry, m,
        )
        assert [r.status for r in results] == ["drift"]

    def test_snapshot_is_not_remeasured(self, vc, m, tmp_path, monkeypatch):
        # A Snapshot must never call measure() -- re-running erases the
        # evidence the snapshot is.
        called = []
        monkeypatch.setattr(m, "measure", lambda inv: called.append(inv))
        registry = {"k": m.Snapshot(728, "2026-05-11")}
        vc.verify_text(
            "728 tests `<!-- verify: k -->` as_of 2026-05-11",
            tmp_path / "doc.md", registry, m,
        )
        assert called == []


# ---------------------------------------------------------------------------
# Security: root containment + no shell.
# ---------------------------------------------------------------------------


class TestContainment:
    def test_count_lines_refuses_symlink_escaping_root(self, m, tmp_path):
        root = tmp_path / "root"
        root.mkdir()
        outside = tmp_path / "outside.txt"
        outside.write_text("secret\n")
        link = root / "escape.txt"
        try:
            make_symlink(link, outside)
        except (OSError, NotImplementedError):
            pytest.skip("symlinks unsupported on this platform")
        with pytest.raises(ValueError, match=r"escape\.txt") as exc:
            m.count_lines(root, "escape.txt")
        assert str(outside.resolve()) in str(exc.value)

    def test_count_files_refuses_symlinked_dir_escaping_root(
        self, m, tmp_path
    ):
        root = tmp_path / "root"
        root.mkdir()
        outside = tmp_path / "outside"
        outside.mkdir()
        (outside / "f.txt").write_text("x\n")
        link = root / "escape"
        try:
            make_symlink(link, outside, target_is_directory=True)
        except (OSError, NotImplementedError):
            pytest.skip("symlinks unsupported on this platform")
        with pytest.raises(ValueError, match="escape") as exc:
            m.count_files(root, "escape")
        assert str(outside.resolve()) in str(exc.value)

    def test_dotdot_target_refused(self, m, tmp_path):
        root = tmp_path / "root"
        root.mkdir()
        (tmp_path / "secret.txt").write_text("x\n")
        with pytest.raises(ValueError, match=r"\.\./secret\.txt"):
            m.count_lines(root, "../secret.txt")

    def test_git_range_rejects_unsafe_chars(self, m, tmp_path, monkeypatch):
        # A rev-range carrying anything outside ref chars + `..` is refused
        # before git ever runs (defence in depth; git is shell=False anyway).
        monkeypatch.setattr(m._GIT_READ, "read_version",
                            lambda *_: pytest.fail("invalid range reached Git"))
        for target in ("HEAD; rm -rf /", "$(touch pwned)..HEAD"):
            with pytest.raises(ValueError) as exc:
                m.git_commits_in_range(tmp_path, target)
            assert repr(target) in str(exc.value)


# ---------------------------------------------------------------------------
# The measurement primitives (the four allowlisted fns).
# ---------------------------------------------------------------------------


class TestMeasurePrimitives:
    def test_count_lines(self, m, tmp_path):
        _file_of_n_lines(tmp_path, "f.txt", 7)
        assert m.count_lines(tmp_path, "f.txt") == 7

    def test_count_files_excludes_dot_entries(self, m, tmp_path):
        target = tmp_path / "pkg"
        (target / "sub").mkdir(parents=True)
        (target / "a.py").write_text("x\n")
        (target / "sub" / "b.py").write_text("y\n")
        (target / ".hidden").mkdir()
        (target / ".hidden" / "c.py").write_text("z\n")
        assert m.count_files(tmp_path, "pkg") == 2  # .hidden/c.py excluded

    def test_count_defs(self, m, tmp_path):
        (tmp_path / "mod.py").write_text(
            "def a():\n    pass\n"
            "async def b():\n    pass\n"
            "class C:\n    def d(self):\n        pass\n"
        )
        # a, b, C, d = 4
        assert m.count_defs(tmp_path, "mod.py") == 4

    def test_count_defs_via_measure_allowlist(self, m, tmp_path):
        (tmp_path / "mod.py").write_text("def a():\n    pass\n")
        inv = m.Invariant(tmp_path, "count_defs", "mod.py")
        assert m.measure(inv) == 1

    def test_measure_refuses_fn_not_in_allowlist(self, m, tmp_path):
        inv = m.Invariant(tmp_path, "count_everything", "x")
        with pytest.raises(KeyError, match="allowlist"):
            m.measure(inv)


@pytest.mark.skipif(os.name == "nt", reason="PATH wrapper route control is POSIX-only")
@pytest.mark.native("posix")
def test_git_commits_in_range_refuses_target_local_path_git_route(tmp_path):
    caller = CAIRN_ROOT / "tests/measurements.py"
    success_driver = f'''\
import os
import runpy
from pathlib import Path
module = runpy.run_path(os.environ["CAIRN_TEST_CALLER"], run_name="_route_measurements")
root = Path(os.environ["CAIRN_TEST_TARGET_ROOT"])
assert module["git_commits_in_range"](root, "HEAD~1..HEAD") == 1
assert module["git_commits_in_range"](root, "HEAD..HEAD") == 0
try:
    module["git_commits_in_range"](root, "HEAD;touch pwned")
except ValueError as exc:
    assert "unsafe rev-range" in str(exc)
else:
    raise AssertionError("unsafe range returned a count")
other = root.parent / "not-a-repository"
other.mkdir()
try:
    module["git_commits_in_range"](other, "HEAD..HEAD")
except RuntimeError as exc:
    assert str(exc) == "git_commits_in_range: Git history unavailable"
else:
    raise AssertionError("missing history returned a count")
print("route-positive")
'''
    refusal_driver = f'''\
import os
import runpy
from pathlib import Path
module = runpy.run_path(os.environ["CAIRN_TEST_CALLER"], run_name="_route_measurements")
root = Path(os.environ["CAIRN_TEST_TARGET_ROOT"])
try:
    module["git_commits_in_range"](root, "HEAD~1..HEAD")
except RuntimeError as exc:
    assert str(exc) == "git_commits_in_range: Git history unavailable"
    print("route-refused")
else:
    raise AssertionError("hostile PATH was treated as a measurement")
'''
    clean, _safe, _unsafe = _assert_public_route_triplet(
        tmp_path / "routes", "tests/measurements.py", "git_commits_in_range",
        ("log", "--oneline", "HEAD~1..HEAD"), success_driver,
        refusal_driver)
    assert clean.stdout == "route-positive\n"


# ---------------------------------------------------------------------------
# The seed registry + end-to-end main() over a real annotation.
# ---------------------------------------------------------------------------


class TestSeedRegistryAndMain:
    def test_seed_registry_keys_are_small_and_valid(self, m):
        # Soft cap; every entry is an Invariant or Snapshot with an
        # allowlisted fn.
        assert len(m.REGISTRY) <= 10
        for entry in m.REGISTRY.values():
            if isinstance(entry, m.Invariant):
                assert entry.fn in m.MEASURE_FNS

    def test_main_passes_on_a_correct_annotation(
        self, vc, m, tmp_path, capsys
    ):
        # Use the live seed invariant against its real current measurement.
        key = "claim_check_watch_file_lines"
        if key not in m.REGISTRY or not isinstance(
            m.REGISTRY[key], m.Invariant
        ):
            pytest.skip("seed invariant not present")
        measured = m.measure(m.REGISTRY[key])
        doc = tmp_path / "doc.md"
        doc.write_text(f"the watch file is {measured} `<!-- verify: {key} -->`")
        rc = vc.main([str(doc)])
        assert rc == 0
        assert "matches" in capsys.readouterr().out

    def test_main_usage_error_on_missing_file(self, vc, tmp_path):
        assert vc.main([str(tmp_path / "nope.md")]) == 2


class TestMeasurementsPhysicalBinding:
    def test_public_api_executes_its_helper(self, tmp_path: Path) -> None:
        _assert_bound_member_positive(tmp_path, "tests/measurements.py")

    @pytest.mark.parametrize("mutation", _BINDING_MUTATIONS)
    def test_public_api_refuses_a_missing_helper_and_ignores_the_cache(
            self, mutation: str, tmp_path: Path) -> None:
        _assert_bound_member_mutation(
            tmp_path, "tests/measurements.py", mutation,
        )


def test_self_hosted_token_budget_detects_entry_pages(tmp_path: Path) -> None:
    entry_pages = {"AGENTS.md", "OPERATOR.md", "VENDOR.md"}
    for name in entry_pages | {"RULES.md"}:
        (tmp_path / name).write_bytes(f"Instructions in {name}.\n".encode())

    command = [sys.executable, str(CAIRN_ROOT / "tests/token_budget.py"), "--json", "--cap", "0"]
    detected = subprocess.run(command, cwd=tmp_path, text=True, capture_output=True)
    assert detected.returncode == 0, detected.stderr
    report = json.loads(detected.stdout)
    assert {Path(row["file"]).name for row in report["files"]} == entry_pages
    assert report["total_bytes"] == sum((tmp_path / name).stat().st_size for name in entry_pages)
    assert report["total_tokens"] == sum(row["tokens"] for row in report["files"])
    assert report["over_cap"]

    explicit = subprocess.run([*command, "--strict", "OPERATOR.md"], cwd=tmp_path,
                              text=True, capture_output=True)
    assert explicit.returncode == 1, explicit.stderr
    assert [row["file"] for row in json.loads(explicit.stdout)["files"]] == ["OPERATOR.md"]


def test_installed_measurement_commands(tmp_path: Path):
    """Installed commands enforce the registry and measurement promises."""
    from install.scaffold import main as scaffold_main

    project = tmp_path / "project"
    project.mkdir()
    profile = tmp_path / "profile.yml"
    profile.write_text("project_name: Measurements\ntest_command: pytest\nmodules:\n  - claim-check\n  - documentation-plan\n")
    assert scaffold_main(["--config", str(profile), "--target", str(project),
                          "--cairn-root", str(CAIRN_ROOT), "--allow-dev"]) == 0
    registry = project / "dev/.cairn/measurements.json"
    document = project / "claims.md"
    verifier = project / "dev/tools/verify_counts.py"
    token = project / "dev/tools/token_budget.py"

    def run(*args):
        return subprocess.run([sys.executable, *map(str, args)], cwd=tmp_path,
                              text=True, capture_output=True)

    document.write_text("No claims.\n")
    assert "0 ok" in run(verifier, document).stdout
    registry.write_text(json.dumps({"lines": {"kind": "invariant", "fn": "count_lines", "target": "claims.md"}}))
    document.write_text("1 <!-- verify: lines -->\n")
    assert run(verifier, document).returncode == 0
    document.write_text("2 <!-- verify: lines -->\n")
    assert run(verifier, document).returncode == 1
    for marker in ("2 <!-- verify: docs.files -->", "<!-- verify: lines", "<!-- verify: lines -->", "1 <!--\nverify: lines -->"):
        document.write_text(marker)
        assert run(verifier, document).returncode == 1
    document.write_text("1 <!-- verify: lines -->\n")
    registry.write_text(json.dumps({"bad.key": {"kind": "snapshot", "value": 1, "as_of": "2026-01-01"}}))
    assert run(verifier, document).returncode == 1
    registry.write_text(json.dumps({"lines": {"kind": "invariant", "fn": "count_lines", "target": "x", "root": "absent"}}))
    assert run(verifier, document).returncode == 3
    registry.write_text(json.dumps({"lines": {"kind": "invariant", "fn": "count_lines", "target": "../outside"}}))
    assert run(verifier, document).returncode == 1
    document.write_text("1 <!-- verify: unknown -->\n")
    assert run(verifier, document).returncode == 1
    registry.write_text('{"item":{},"item":{}}')
    assert run(verifier, document).returncode == 1
    document.write_text("No markers.\n")
    registry.unlink()
    assert run(verifier, document).returncode == 1
    outside = tmp_path / "outside.json"
    outside.write_text("{}")
    make_symlink(registry, outside)
    assert run(verifier, document).returncode == 1
    registry.unlink()
    registry.write_text("{")
    assert run(verifier, document).returncode == 1
    registry.unlink()
    registry.mkdir()
    assert run(verifier, document).returncode == 1
    registry.rmdir()
    registry.write_text("{}")
    registry.chmod(0)
    try:
        if not os.access(registry, os.R_OK):
            assert run(verifier, document).returncode == 1
    finally:
        registry.chmod(0o600)
    report = run(token, "--json")
    assert report.returncode == 0, report.stderr
    manifest = json.loads(report.stdout)
    assert "estimate" in manifest["estimator"]
    assert {Path(entry["file"]).name for entry in manifest["files"]} == {
        "AGENTS.md", "OPERATOR.md", "VENDOR.md",
    }
    assert run(token, project / "AGENTS.md", "--cap", "0").returncode == 0
    assert run(token, project / "AGENTS.md", "--cap", "0", "--strict").returncode == 1


def test_installed_measurement_security_and_history(tmp_path: Path):
    from install.scaffold import main as scaffold_main

    project = tmp_path / "project"
    project.mkdir()
    profile = tmp_path / "profile.yml"
    profile.write_text("project_name: Measurements\ntest_command: pytest\nmodules:\n  - claim-check\n")
    assert scaffold_main(["--config", str(profile), "--target", str(project),
                          "--cairn-root", str(CAIRN_ROOT), "--allow-dev"]) == 0
    _seed_binding_repo(project)
    registry = project / "dev/.cairn/measurements.json"
    document = project / "claims.md"
    verifier = project / "dev/tools/verify_counts.py"

    def check(entry, claim="1 <!-- verify: item -->\n"):
        registry.write_text(json.dumps({"item": entry}))
        document.write_text(claim)
        return subprocess.run([sys.executable, str(verifier), str(document)],
                              cwd=tmp_path, text=True, capture_output=True)

    def invariant(fn, target, **extra):
        return {"kind": "invariant", "fn": fn, "target": target, **extra}

    assert check({"kind": "snapshot", "value": 5, "as_of": "2026-01-01"},
                 "as of 2026-01-01: 5 <!-- verify: item -->\n").returncode == 0
    source = project / "sample.py"
    source.write_text("def f():\n    pass\n")
    assert check(invariant("count_defs", "sample.py")).returncode == 0
    folder = project / "folder"
    folder.mkdir()
    (folder / "one").write_text("x")
    assert check(invariant("count_files", "folder")).returncode == 0
    make_symlink(folder / "escape", tmp_path / "outside")
    assert check(invariant("count_files", "folder")).returncode == 1
    make_symlink(project / "outside-link", tmp_path / "outside")
    assert check(invariant("count_lines", "outside-link")).returncode == 1
    assert check(invariant("count_lines", "x", root="../absent")).returncode == 1
    assert check(invariant("git_commits_in_range", "HEAD~1..HEAD")).returncode == 0
    (project / "missing-left..missing-right").write_text("x")
    assert check(invariant("git_commits_in_range", "missing-left..missing-right")).returncode == 1
    assert check(invariant("git_commits_in_range", "HEAD~1..HEAD", root="folder")).returncode == 1
