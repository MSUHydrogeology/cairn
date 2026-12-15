"""Real-entry checks for the bounded, filesystem-only architecture map.

Guards:
- dev.tools.architecture.main
- dev.tools._architecture.code_map.analysis.neighbors
- dev.tools._architecture.code_map.analysis.parse_file
- dev.tools._architecture.code_map.analysis.parse_source_worker
- dev.tools._architecture.code_map.cli._supervise_scan
- dev.tools._architecture.code_map.cli.main
- dev.tools._bounded.files.windows.WindowsAPI.admit_root
- dev.tools._bounded.process.jobs.WindowsJob.launch
- dev.tools._bounded.process.run
- dev.tools._bounded.files.windows.WindowsAPI.open_child
- dev.tools._bounded.files.windows._decode_windows_entries
- dev.tools._architecture.code_map.scan._walk
- dev.tools._architecture.code_map.scan._escape_field
- dev.tools._architecture.code_map.scan.scan_worker
- dev/tools/architecture.py
- templates/modules/team-gated/architecture.py
- templates/modules/team-gated/architecture_review_template.md
- dev.tools._bounded.files.windows.WindowsAPI.enumerate
- dev/tools/_session/contained.py::read_regular_bytes
- dev/tools/_bounded/files/__init__.py::read_regular_bytes
- dev.tools._bounded.files.windows.WindowsAPI.read
- dev.tools._bounded.files.windows.WindowsAPI.info
- dev.tools._bounded.files.windows.WindowsAPI.open
- install._scaffold.config._MODULE_MAPPINGS
- install._scaffold.install.install_modules

Whole-file guard reasons:
dev/tools/architecture.py — program
templates/modules/team-gated/architecture.py — copy
templates/modules/team-gated/architecture_review_template.md — copy
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root

ROOT = repository_root(Path(__file__))
SCRIPT = ROOT / "dev" / "tools" / "architecture.py"
TEMPLATE_SCRIPT = ROOT / "templates" / "modules" / "team-gated" / "architecture.py"
sys.path.insert(0, str(ROOT))


def _run(root: Path, *args: str, script: Path = SCRIPT,
         timeout: float = 65.0) -> tuple[subprocess.CompletedProcess[bytes], dict]:
    completed = subprocess.run(
        [sys.executable, "-I", str(script), "map", "--root", str(root), *args],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout,
        check=False,
    )
    return completed, json.loads(completed.stdout.decode("ascii"))


def _install_kernel(root: Path) -> None:
    """Give a synthetic adopter tree the session kernel the collector loads, as an install does."""
    tools = root / "dev" / "tools"
    tools.mkdir(parents=True, exist_ok=True)
    (root / "AGENTS.md").write_text("# fixture\n", encoding="utf-8")
    shutil.copyfile(SCRIPT.parent / "tool_startup.py", tools / "tool_startup.py")
    for package in ("_bounded", "_session", "_source_analysis"):
        shutil.copytree(SCRIPT.parent / package, tools / package,
                        ignore=shutil.ignore_patterns("__pycache__"), dirs_exist_ok=True)


def _collector_with_test_limits(
    directory: Path, *, parser_subprocess_delay: float = 0.0,
    **limits: float,
) -> Path:
    """Copy trusted collector bytes and scale only fixed budgets for CLI tests."""
    source = SCRIPT.read_text(encoding="utf-8")
    defaults = {
        "PER_FILE_SECONDS": "5.0",
        "PARSER_SECONDS": "30.0",
        "COMMAND_SECONDS": "60.0",
        "MAX_COMPARISONS": "1_000_000",
    }
    for name, value in limits.items():
        assert name in defaults
        old = f"{name} = {defaults[name]}"
        assert source.count(old) == 1
        source = source.replace(old, f"{name} = {value!r}")
    if parser_subprocess_delay:
        entrypoint = 'if __name__ == "__main__":'
        assert source.count(entrypoint) == 1
        delay_wrapper = (
            "import subprocess\nimport time\n"
            "_test_subprocess_run = subprocess.run\n"
            "def _subprocess_run_with_test_delay(*args, **kwargs):\n"
            "    result = _test_subprocess_run(*args, **kwargs)\n"
            f"    time.sleep({parser_subprocess_delay!r})\n"
            "    return result\n"
            "subprocess.run = _subprocess_run_with_test_delay\n\n"
        )
        source = source.replace(entrypoint, delay_wrapper + entrypoint)
    _install_kernel(directory)
    tools = directory / "dev" / "tools"
    shutil.copytree(SCRIPT.parent / "_architecture", tools / "_architecture",
                    ignore=shutil.ignore_patterns("__pycache__"), dirs_exist_ok=True)
    copied = tools / "architecture.py"
    copied.write_text(source, encoding="utf-8")
    return copied


def _internal(script: Path, body: str, *args: str,
              timeout: float = 65.0) -> subprocess.CompletedProcess[bytes]:
    runner = (
        "import importlib.util, os, sys, time\n"
        "spec = importlib.util.spec_from_file_location('code_map_test', sys.argv[1])\n"
        "launcher = importlib.util.module_from_spec(spec)\n"
        "sys.modules[spec.name] = launcher\n"
        "spec.loader.exec_module(launcher)\n"
        "package = launcher._load().code_map\n"
        "kernel = package.session\n"
        "filesystem = package.filesystem\n"
        "scan = package.scan\n"
        "analysis = package.analysis\n"
        "cli = package.cli\n"
        "limits = vars(launcher)\n"
        "def walk_root(root, args):\n"
        "    if os.name == 'nt':\n"
        "        api = filesystem.WindowsAPI()\n"
        "        handles, _ = api.admit_root(root)\n"
        "        try:\n"
        "            return scan._walk(handles[-1], root, args, filesystem.WindowsFilesystem(api))\n"
        "        finally:\n"
        "            for handle in reversed(handles):\n"
        "                api.close(handle)\n"
        "    with kernel.open_directory(root) as fd:\n"
        "        return scan._walk(fd, root, args)\n"
        + body
    )
    return subprocess.run(
        [sys.executable, "-I", "-B", "-c", runner, str(script), *args],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout,
        check=False,
    )


def test_real_cli_maps_files_symbols_and_unsupported_languages(tmp_path: Path) -> None:
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "main.py").write_text(
        '"""Module summary."""\n'
        'def public_call(value):\n    """Returns a value."""\n    return value\n'
        'class PublicType:\n    """A public type."""\n    def method(self):\n        return 1\n'
        'def _private():\n    return 0\n', encoding="utf-8")
    (tmp_path / "pkg" / "model.rs").write_text("fn main() {}\n", encoding="utf-8")
    completed, result = _run(tmp_path)
    assert completed.returncode == 0
    assert result["status"] == "complete"
    assert result["revision"] is None
    assert "no Git inspection" in result["revision_note"]
    assert "pkg" in result["components"]
    assert {row["path"]: row["analysis"] for row in result["files"]} == {
        "pkg/main.py": "parsed", "pkg/model.rs": "unsupported",
    }
    public = result["files"][0]["public"]
    assert [(row["qualified_name"], row["summary"]) for row in public] == [
        ("public_call", "Returns a value."),
        ("PublicType", "A public type."),
        ("PublicType.method", ""),
    ]
    assert "_private" not in json.dumps(result)


def test_real_cli_does_not_execute_inspected_python_and_escapes_controls(
    tmp_path: Path,
) -> None:
    marker = tmp_path / "executed"
    payload = f"import pathlib\npathlib.Path({str(marker)!r}).touch()\n"
    (tmp_path / "\x7fhostile.py").write_text(payload, encoding="utf-8")
    completed, result = _run(tmp_path)
    assert completed.returncode == 0
    assert not marker.exists()
    assert b"\x7f" not in completed.stdout
    assert "\\\\x7f" in completed.stdout.decode("ascii")
    assert result["status"] == "complete"


def test_cli_requires_isolated_python_mode(tmp_path: Path) -> None:
    completed = subprocess.run(
        [sys.executable, str(SCRIPT), "map", "--root", str(tmp_path)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    assert completed.returncode == 2
    assert b"run with the trusted Python runtime in -I mode" in completed.stderr


def test_isolated_cli_ignores_planted_project_and_adjacent_modules(
    tmp_path: Path,
) -> None:
    from install.scaffold import create_dev_tree, install_modules

    create_dev_tree(tmp_path)
    install_modules(ROOT / "templates", tmp_path, {}, ["architecture-review"])
    _install_kernel(tmp_path)
    tools = tmp_path / "dev" / "tools"
    tools.mkdir(parents=True, exist_ok=True)
    sentinels = [tmp_path / f"{name}.sentinel" for name in
                 ("ast", "json", "sitecustomize", "adjacent_ast",
                  "adjacent_json", "adjacent_sitecustomize")]
    for name, sentinel in zip(
        ("ast", "json", "sitecustomize"), sentinels[:3], strict=True
    ):
        (tmp_path / f"{name}.py").write_text(
            f"import pathlib\npathlib.Path({str(sentinel)!r}).touch()\n")
    for name, sentinel in zip(
        ("ast", "json", "sitecustomize"), sentinels[3:], strict=True
    ):
        (tools / f"{name}.py").write_text(
            f"import pathlib\npathlib.Path({str(sentinel)!r}).touch()\n")
    (tmp_path / "api.py").write_text("def answer(): return 42\n")
    installed = tools / "architecture.py"
    completed, result = _run(tmp_path, script=installed)
    assert completed.returncode == 0
    assert result["status"] == "complete"
    assert not any(sentinel.exists() for sentinel in sentinels)


def test_cli_refuses_by_name_without_a_usable_session_kernel(tmp_path: Path) -> None:
    from install.scaffold import create_dev_tree, install_modules

    create_dev_tree(tmp_path)
    install_modules(ROOT / "templates", tmp_path, {}, ["architecture-review"])
    _install_kernel(tmp_path)
    kernel = tmp_path / "dev" / "tools" / "_session"
    elsewhere = tmp_path / "kernel-elsewhere"
    kernel.rename(elsewhere)
    (tmp_path / "api.py").write_text("def answer(): return 42\n")
    completed, result = _run(tmp_path, script=tmp_path / "dev" / "tools" / "architecture.py")
    assert completed.returncode == 1 and b"Traceback" not in completed.stderr
    assert result["status"] == "incomplete"
    assert result["diagnostics"][0]["code"] == "secure-traversal-unavailable"
    assert not result.get("files")


def test_real_cli_changed_and_release_neighbors_report_sampling(tmp_path: Path) -> None:
    (tmp_path / "changed.py").write_text(
        "def route_data(source):\n    return source.value\n", encoding="utf-8")
    (tmp_path / "old.py").write_text(
        "def route_value(source):\n    return source.value\n", encoding="utf-8")
    completed, changed = _run(tmp_path, "--changed", "changed.py")
    assert completed.returncode == 0
    assert changed["sampling"]["population"] == 1
    assert changed["sampling"]["compared"] == 1
    assert changed["budgets"]["comparisons"] == 1
    assert changed["neighbors"][0]["neighbors"][0]["path"] == "old.py"
    completed, release = _run(tmp_path, "--release")
    assert completed.returncode == 0
    assert release["sampling"]["population"] == 1
    assert release["sampling"]["unsampled"] == 0
    assert release["budgets"]["comparisons"] == release["sampling"]["compared"]


def test_real_cli_maps_nested_classes_and_compares_private_local_functions(
    tmp_path: Path,
) -> None:
    (tmp_path / "a.py").write_text(
        "class Outer:\n    class Inner:\n        def flow_rate(self): return 1\n"
        "def _private_flow():\n    def local_helper(): return 1\n    return local_helper()\n")
    (tmp_path / "b.py").write_text("def _private_pump(): return 1\n")
    completed, result = _run(tmp_path, "--changed", "a.py")
    assert completed.returncode == 0
    assert result["status"] == "complete"
    public = {s["qualified_name"] for s in result["files"][0]["public"]}
    assert public == {"Outer", "Outer.Inner", "Outer.Inner.flow_rate"}
    functions = {row["function"]["qualified_name"] for row in result["neighbors"]}
    assert {"Outer.Inner.flow_rate", "_private_flow",
            "_private_flow.<locals>.local_helper"} <= functions
    matches = {n["qualified_name"] for row in result["neighbors"]
               for n in row["neighbors"]}
    assert "_private_pump" in matches
    assert result["sampling"]["compared"] == result["budgets"]["comparisons"]


def test_real_cli_declares_metadata_omissions_and_allows_explicit_root(
    tmp_path: Path,
) -> None:
    for name in (".git", "__pycache__", ".pytest_cache", ".agents", ".claude", ".cairn",
                 ".hidden", "venv"):
        directory = tmp_path / name
        directory.mkdir()
        (directory / "source.py").write_text("def visible(): pass\n")
    # A folder holding a .git entry (any type) or pyvenv.cfg is its own tree.
    (tmp_path / ".hidden" / ".git").write_text("ordinary file\n")
    (tmp_path / "venv" / "pyvenv.cfg").write_text("home = /usr/bin\n")
    completed, result = _run(tmp_path)
    assert completed.returncode == 0
    assert result["status"] == "complete"
    assert result["scope"]["separate_trees"] == "skipped"
    assert set(result["scope"]["excluded_directory_names"]) == {
        ".git", "__pycache__", ".pytest_cache"}
    assert {item["path"] for item in result["omissions"]} == {
        ".git", "__pycache__", ".pytest_cache", ".hidden", "venv"}
    assert all(item["reason"] for item in result["omissions"])
    assert {row["path"] for row in result["files"]} == {
        ".agents/source.py", ".claude/source.py", ".cairn/source.py"}
    assert result["budgets"]["entries_seen"] == 11
    completed, explicit = _run(tmp_path / ".git")
    assert completed.returncode == 0
    assert [row["path"] for row in explicit["files"]] == ["source.py"]
    assert explicit["omissions"] == []
    completed, nested = _run(tmp_path / ".hidden")
    assert completed.returncode == 0
    assert {row["path"] for row in nested["files"]} == {"source.py", ".git"}
    assert nested["omissions"] == []


def test_real_cli_refuses_links(tmp_path: Path) -> None:
    (tmp_path / "real").mkdir()
    (tmp_path / "real" / "source.py").write_text("def kept(): pass\n")
    (tmp_path / "linked-dir").symlink_to(tmp_path / "real", target_is_directory=True)
    (tmp_path / "linked.py").symlink_to(tmp_path / "real" / "source.py")
    completed, result = _run(tmp_path)
    assert completed.returncode == 1
    assert result["status"] == "incomplete"
    codes = {item["code"] for item in result["diagnostics"]}
    assert "linked-entry" in codes
    assert "source.py" not in [row["path"] for row in result["files"]]


@pytest.mark.skipif(os.name != "posix", reason="POSIX FIFO")
@pytest.mark.native("posix")
def test_real_cli_refuses_fifo(tmp_path: Path) -> None:
    (tmp_path / "real").mkdir()
    (tmp_path / "real" / "source.py").write_text("def kept(): pass\n")
    assert hasattr(os, "mkfifo"), "the POSIX FIFO fixture requires os.mkfifo"
    os.mkfifo(tmp_path / "pipe.py")
    completed, result = _run(tmp_path)
    assert completed.returncode == 1
    assert result["status"] == "incomplete"
    codes = {item["code"] for item in result["diagnostics"]}
    assert "special-file" in codes
    assert "source.py" not in [row["path"] for row in result["files"]]
    completed, result = _run(tmp_path / "real", "--planned", str(tmp_path / "pipe.py"))
    assert completed.returncode == 1
    assert "plan-read" in {item["code"] for item in result["diagnostics"]}


@pytest.mark.skipif(os.name != "posix", reason="POSIX no-follow root walk")
@pytest.mark.native("posix")
def test_real_cli_refuses_a_linked_root(tmp_path: Path) -> None:
    root = tmp_path / "real"
    root.mkdir()
    linked = tmp_path / "linked-root"
    linked.symlink_to(root, target_is_directory=True)
    completed = subprocess.run(
        [sys.executable, "-I", str(SCRIPT), "map", "--root", str(linked)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    assert completed.returncode == 2
    assert json.loads(completed.stdout.decode("ascii"))["status"] == "incomplete"


def test_real_cli_reports_malformed_deep_and_oversized_sources(tmp_path: Path) -> None:
    (tmp_path / "bad.py").write_text("def unfinished(:\n pass\n")
    (tmp_path / "deep.py").write_text("x = " + "(" * 2_000 + "1" + ")" * 2_000)
    (tmp_path / "large.py").write_bytes(b"#" + b"x" * 1_048_576)
    completed, result = _run(tmp_path)
    assert completed.returncode == 1
    assert result["status"] == "incomplete"
    assert {item["code"] for item in result["diagnostics"]} >= {
        "parse-error", "source-limit",
    }


def test_real_cli_enforces_fixed_entry_budget(tmp_path: Path) -> None:
    for index in range(10_001):
        (tmp_path / f"f{index:05}.txt").touch()
    completed, result = _run(tmp_path)
    assert completed.returncode == 1
    assert result["budgets"]["entries_limit"] == 10_000
    assert result["budgets"]["entries_seen"] == 10_000
    assert result["diagnostics"][0]["code"] == "entry-limit"


def test_real_cli_enforces_fixed_total_read_budget(tmp_path: Path) -> None:
    block = b"#" + b"x" * (1024 * 1024 - 1)
    for index in range(129):
        (tmp_path / f"f{index:03}.py").write_bytes(block)
    # Only the time budgets are scaled up: a busy machine reads 129 MiB too
    # slowly for the fixed time limits, and the byte budget must stop the run.
    collector_dir = tmp_path.with_name(tmp_path.name + "-collector")
    collector_dir.mkdir()
    collector = _collector_with_test_limits(
        collector_dir, PARSER_SECONDS=240.0, COMMAND_SECONDS=300.0)
    completed, result = _run(tmp_path, script=collector, timeout=320)
    assert completed.returncode == 1
    assert result["budgets"]["bytes_limit"] == 128 * 1024 * 1024
    assert result["budgets"]["bytes_read"] == 128 * 1024 * 1024
    assert "total-read-limit" in {item["code"] for item in result["diagnostics"]}


def test_real_cli_enforces_fixed_ast_node_budget(tmp_path: Path) -> None:
    values = ",".join(["0"] * 450_000)
    source = f"x=({values})\n"
    tree = tmp_path / "tree"
    tree.mkdir()
    for index in range(5):
        (tree / f"f{index}.py").write_text(source)
    # The node budget, not a time limit, must stop this run. A slow or busy
    # machine parses a 450,000-element file slowly enough to trip the fixed
    # per-file time limit first (ast_nodes then reads 0), so only the time
    # budgets are scaled up here; the node budget stays the fixed one.
    collector = _collector_with_test_limits(
        tmp_path, PER_FILE_SECONDS=60.0, PARSER_SECONDS=240.0, COMMAND_SECONDS=300.0)
    completed, result = _run(tree, script=collector, timeout=320)
    assert completed.returncode == 1
    assert result["budgets"]["ast_nodes_limit"] == 2_000_000
    assert result["budgets"]["ast_nodes"] > 2_000_000
    assert "ast-node-limit" in {item["code"] for item in result["diagnostics"]}


def test_real_cli_enforces_fixed_definition_budget(tmp_path: Path) -> None:
    source = "".join(f"def f{index}(): return {index}\n"
                     for index in range(20_001))
    (tmp_path / "functions.py").write_text(source)
    completed, result = _run(tmp_path)
    assert completed.returncode == 1
    assert result["budgets"]["symbols_limit"] == 20_000
    assert "symbol-limit" in {item["code"] for item in result["diagnostics"]}


def test_real_cli_enforces_fixed_neighbor_comparison_budget(tmp_path: Path) -> None:
    source = "".join(f"def f{index}(): return {index}\n"
                     for index in range(1_415))
    (tmp_path / "functions.py").write_text(source)
    completed, result = _run(tmp_path, "--release", timeout=65)
    assert completed.returncode == 0
    assert result["status"] == "complete"
    assert result["budgets"]["comparisons_limit"] == 1_000_000
    assert result["sampling"]["population"] == 1_000_405
    assert result["sampling"]["compared"] == 1_000_000
    assert result["sampling"]["unsampled"] == 405


def test_real_cli_rejects_changed_path_escape(tmp_path: Path) -> None:
    completed, result = _run(tmp_path, "--changed", "../outside.py")
    assert completed.returncode == 2
    assert result["status"] == "incomplete"
    assert result["diagnostics"][0]["code"] == "invalid-changed-path"


def test_installed_copy_is_identical_and_runs(tmp_path: Path) -> None:
    from install.scaffold import _MODULE_MAPPINGS, create_dev_tree, install_modules

    mapping = {spec.dst: spec for spec in _MODULE_MAPPINGS["architecture-review"]}
    assert mapping["dev/tools/architecture.py"].src == "team-gated/architecture.py"
    assert mapping["dev/tools/architecture.py"].verbatim is True
    create_dev_tree(tmp_path)
    install_modules(ROOT / "templates", tmp_path, {}, ["architecture-review"])
    _install_kernel(tmp_path)
    installed = tmp_path / "dev" / "tools" / "architecture.py"
    assert installed.read_bytes() == TEMPLATE_SCRIPT.read_bytes()
    rubric = tmp_path / "dev" / "measurement" / "architecture_review.md"
    frame = rubric.read_bytes()
    template_rubric = (
        ROOT / "templates" / "modules" / "team-gated"
        / "architecture_review_template.md"
    )
    assert frame == template_rubric.read_bytes()
    rubric_edit = frame + b"\nProject-specific normalization boundary.\n"
    rubric.write_bytes(rubric_edit)
    edited = installed.read_bytes() + b"\n# adopter edit\n"
    installed.write_bytes(edited)
    install_modules(ROOT / "templates", tmp_path, {}, ["architecture-review"])
    assert installed.read_bytes() == edited
    assert rubric.read_bytes() == rubric_edit
    target = tmp_path / "fixture"
    target.mkdir()
    (target / "api.py").write_text("def answer(): return 42\n")
    completed, result = _run(target, script=installed)
    assert completed.returncode == 0
    assert result["files"][0]["public"][0]["name"] == "answer"


def test_public_map_keeps_critical_helpers_in_their_declared_homes(
    tmp_path: Path,
) -> None:
    inspection = tmp_path / "inspection"
    inspection.mkdir()
    for relative_root in ("dev/tools", "templates/skills/_lib", "install/_scaffold"):
        source_root = ROOT / relative_root
        for current, directories, filenames in os.walk(source_root, followlinks=False):
            current_path = Path(current)
            assert all(not (current_path / name).is_symlink()
                       for name in directories)
            for filename in filenames:
                if not filename.endswith(".py"):
                    continue
                source = current_path / filename
                assert not source.is_symlink()
                assert source.is_file()
                relative = source.relative_to(ROOT)
                destination = inspection / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(source.read_bytes())

    collector = _collector_with_test_limits(
        tmp_path, MAX_COMPARISONS=0, PARSER_SECONDS=240.0, COMMAND_SECONDS=300.0)
    completed, result = _run(inspection, "--release", script=collector, timeout=320)
    assert completed.returncode == 0
    assert result["status"] == "complete"
    assert result["diagnostics"] == []
    assert result["budgets"]["comparisons_limit"] == 0
    assert result["budgets"]["comparisons"] == 0
    assert result["sampling"]["compared"] == 0
    assert result["sampling"]["unsampled"] == result["sampling"]["population"]

    expected = {
        "encode_display": {
            "dev/tools/_session/encoder.py": 1,
            "templates/skills/_lib/_session/encoder.py": 1,
        },
        "read_regular_bytes": {
            "dev/tools/_bounded/files/__init__.py": 1,
            "templates/skills/_lib/_bounded/files/__init__.py": 1,
            "dev/tools/_session/contained.py": 1,
            "templates/skills/_lib/_session/contained.py": 1,
        },
        "_read_regular_bytes": {
            "install/_scaffold/security.py": 1,
        },
    }
    locations = {name: {} for name in expected}
    for row in result["neighbors"]:
        function = row["function"]
        name = function["qualified_name"].rsplit(".", 1)[-1]
        if name in expected:
            path = function["path"]
            locations[name][path] = locations[name].get(path, 0) + 1
    assert locations == expected


# Declared exception (internal hook): Hook: child calls internal _read_at after the test swaps a file for a link; the race cannot be timed through the public CLI.
@pytest.mark.skipif(os.name != "posix", reason="POSIX descriptor-relative walk")
@pytest.mark.native("posix")
def test_race_substituting_a_file_for_a_link_is_refused(tmp_path: Path) -> None:
    body = """
import os,sys
from pathlib import Path
root=Path(sys.argv[2]); (root/'source.py').write_text('def safe(): pass\\n')
with kernel.open_directory(root) as fd:
    (root/'source.py').unlink(); (root/'source.py').symlink_to(root/'elsewhere.py')
    try:
        kernel.read_regular_bytes('source.py',4096,dir_fd=fd)
    except (OSError, RuntimeError):
        print('refused')
    else:
        print('followed')
"""
    completed = _internal(SCRIPT, body, str(tmp_path))
    assert completed.returncode == 0
    assert completed.stdout.strip() == b"refused"


# Declared exception (internal hook): Hook: child makes every second read of a source file fail through the _internal runner; interruption needs an internal hook.
@pytest.mark.skipif(os.name != "posix", reason="POSIX descriptor-relative walk")
@pytest.mark.native("posix")
def test_interrupted_reads_count_against_total_budget(tmp_path: Path) -> None:
    for name in ("a.py", "b.py", "c.py"):
        (tmp_path / name).write_bytes(b"x" * 100)
    body = """
import json,os,sys
root=sys.argv[2]; original=package.files.read_regular_bytes; calls=0; actual=0
def interrupted(*args, **kwargs):
    global calls, actual
    calls+=1
    if calls % 2 == 1: raise OSError('interrupted read')
    data=original(*args, **kwargs); actual+=len(data); return data
package.files.read_regular_bytes=interrupted; limits['MAX_TOTAL_READ']=150
result=walk_root(root,{'changed':[],'release':False})
print(json.dumps({'actual':actual,'result':result}))
"""
    completed = _internal(SCRIPT, body, str(tmp_path))
    assert completed.returncode == 0, completed.stderr
    observed = json.loads(completed.stdout)
    assert observed["actual"] == 0  # the first file's read was interrupted, and still spent its 100 bytes
    assert observed["result"]["budgets"]["bytes_read"] == 100
    assert "total-read-limit" in {d["code"] for d in observed["result"]["diagnostics"]}


# Declared exception (internal hook): Hook: child process calls internal walk and read helpers (_walk, _read_at, _parse_file or similar) via the _internal runner; no public route to this s.
def test_symbol_limit_reports_already_counted_ast_nodes(tmp_path: Path) -> None:
    (tmp_path / "a.py").write_text("def first(): pass\ndef second(): pass\n")
    body = """
import json,os,sys
root=sys.argv[2]; limits['MAX_SYMBOLS']=1
result=walk_root(root,{'changed':[],'release':False})
print(json.dumps(result))
"""
    completed = _internal(SCRIPT, body, str(tmp_path))
    assert completed.returncode == 0, completed.stderr
    result = json.loads(completed.stdout)
    assert "symbol-limit" in {d["code"] for d in result["diagnostics"]}
    assert result["budgets"]["ast_nodes"] > 0


# Declared exception (internal hook): Hook: child process calls internal walk and read helpers (_walk, _read_at, _parse_file or similar) via the _internal runner; no public route to this s.
def test_unsupported_platform_branch_is_explicit_not_a_fallback(
    tmp_path: Path,
) -> None:
    body = """
import json,sys
kernel.DIR_FD_WALK=False
os.name='posix'
sys.argv=['code_map','--_scan-worker',json.dumps({'root':sys.argv[2],'changed':[],'release':False})]
raise SystemExit(scan.scan_worker())
"""
    completed = _internal(SCRIPT, body, str(tmp_path))
    assert completed.returncode == 1
    result = json.loads(completed.stdout.decode("ascii"))
    assert result["status"] == "incomplete"
    assert result["diagnostics"][0]["code"] == "secure-traversal-unavailable"
    assert "no weaker fallback" in result["diagnostics"][0]["remedy"]


# Declared exception (internal hook): Hook: internal Windows directory decoder called with malformed buffers through the _internal runner; no public route.
def test_windows_directory_decoder_rejects_malformed_buffers_portably(
    tmp_path: Path,
) -> None:
    body = r"""
import json,struct,sys
def row(name, *, next_offset=0, length=None, attributes=0):
    encoded=name.encode('utf-16-le')
    header=struct.pack('<II6qIIIbx24s2xq', next_offset,0,0,0,0,0,0,0,
                       attributes,len(encoded) if length is None else length,
                       0,0,b'\0'*24,7)
    return header+encoded
decode=package.files.windows._decode_windows_entries
valid=row('part.py')
assert decode(valid)[0]['name']=='part.py'
bad=[b'',valid[:100],row('part.py',length=3),row('part.py',length=512),
     row('part.py',next_offset=8),row('part.py',next_offset=113),
     row('part.py',next_offset=65536),row('..\\escape'),row('x:stream'),
     row('x\0y'),row('')]
refused=0
for raw in bad:
    try: decode(raw)
    except filesystem.WindowsUnavailable: refused+=1
    else: raise AssertionError('malformed-buffer-accepted')
print(json.dumps({'valid':'part.py','malformed_refused':refused}))
"""
    completed = _internal(SCRIPT, body, str(tmp_path))
    assert completed.returncode == 0, completed.stderr
    assert json.loads(completed.stdout) == {
        "valid": "part.py", "malformed_refused": 11,
    }


@pytest.mark.skipif(os.name != "nt", reason="native Windows NTFS traversal")
@pytest.mark.native("nt")
def test_windows_native_cli_modes_succeed_with_job_and_do_not_execute_targets(
    tmp_path: Path,
) -> None:
    marker = tmp_path / "target-executed"
    (tmp_path / "changed.py").write_text(
        f"import pathlib\npathlib.Path({str(marker)!r}).touch()\n"
        "def route_data(source):\n    return source.value\n", encoding="utf-8")
    (tmp_path / "neighbor.py").write_text(
        "def route_value(source):\n    return source.value\n", encoding="utf-8")
    (tmp_path / "readme.md").write_text("Synthetic fixture only.\n", encoding="utf-8")
    completed, mapped = _run(tmp_path)
    assert completed.returncode == 0, completed.stderr
    assert mapped["status"] == "complete"
    assert mapped["budgets"]["entries_seen"] == 3
    assert {row["analysis"] for row in mapped["files"]} == {"parsed", "unsupported"}
    completed, changed = _run(tmp_path, "--changed", "changed.py")
    assert completed.returncode == 0, completed.stderr
    assert changed["status"] == "complete"
    assert changed["sampling"]["population"] == 1
    assert changed["neighbors"][0]["neighbors"][0]["path"] == "neighbor.py"
    assert not marker.exists()


@pytest.mark.skipif(os.name != "nt", reason="native Windows NTFS source budget")
@pytest.mark.native("nt")
def test_windows_native_cli_enforces_per_source_budget(tmp_path: Path) -> None:
    (tmp_path / "large.py").write_bytes(b"#" + b"x" * (1024 * 1024))
    completed, result = _run(tmp_path)
    assert completed.returncode == 1
    assert result["status"] == "incomplete"
    assert result["budgets"]["source_limit"] == 1024 * 1024
    assert result["budgets"]["bytes_read"] == 0
    assert "source-limit" in {item["code"] for item in result["diagnostics"]}


@pytest.mark.skipif(os.name != "nt", reason="native Windows Job object")
@pytest.mark.native("nt")
def test_windows_native_worker_job_kills_child_on_forced_timeout(
    tmp_path: Path,
) -> None:
    import ctypes as C
    from ctypes import wintypes as W

    handshake = tmp_path / "child-pid"
    runner = (
        "import importlib.util,subprocess,sys,time\n"
        "from pathlib import Path\n"
        "spec=importlib.util.spec_from_file_location('code_map_job_test',sys.argv[1])\n"
        "launcher=importlib.util.module_from_spec(spec)\n"
        "sys.modules[spec.name]=launcher;spec.loader.exec_module(launcher)\n"
        "package=launcher._load().code_map; filesystem=package.filesystem; scan=package.scan\n"
        "job=package.session.bounded_service('process').WindowsJob()\n"
        "child=job.launch([sys.executable,'-I','-c','import time;time.sleep(60)'],"
        "stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)\n"
        "Path(sys.argv[2]).write_text(str(child.pid)+'\\n',encoding='ascii');time.sleep(60)\n"
    )
    worker = subprocess.Popen(
        [sys.executable, "-I", "-B", "-c", runner, str(SCRIPT), str(handshake)],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    kernel = C.WinDLL("kernel32.dll", winmode=0x800, use_last_error=True)
    kernel.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
    kernel.OpenProcess.restype = C.c_void_p
    kernel.WaitForSingleObject.argtypes = [C.c_void_p, W.DWORD]
    kernel.WaitForSingleObject.restype = W.DWORD
    kernel.TerminateProcess.argtypes = [C.c_void_p, W.UINT]
    kernel.TerminateProcess.restype = W.BOOL
    kernel.CloseHandle.argtypes = [C.c_void_p]
    kernel.CloseHandle.restype = W.BOOL
    child_handle = None
    try:
        import time
        deadline = time.monotonic() + 5
        child_pid = None
        while child_pid is None:
            # The file exists as soon as the worker creates it, before the PID is in it.
            # Only a line that ends in a newline is a whole PID (an empty or cut-off read
            # is "not yet"); a file still held by the worker's open is "not yet" too.
            try:
                text = handshake.read_text(encoding="ascii")
            except (FileNotFoundError, PermissionError):
                text = ""
            if text.endswith("\n"):
                child_pid = int(text)
                break
            if worker.poll() is not None or time.monotonic() >= deadline:
                raise AssertionError("job worker did not publish child PID")
            time.sleep(0.01)
        child_handle = kernel.OpenProcess(0x00100000, False, child_pid)
        assert child_handle
        assert kernel.WaitForSingleObject(child_handle, 0) == 258
        worker.kill()  # Forced supervisor termination must close its job.
        worker.communicate(timeout=5)
        assert kernel.WaitForSingleObject(child_handle, 5000) == 0
    finally:
        if worker.poll() is None:
            worker.kill()
            worker.communicate(timeout=5)
        if child_handle:
            if kernel.WaitForSingleObject(child_handle, 0) == 258:
                kernel.TerminateProcess(child_handle, 1)
                kernel.WaitForSingleObject(child_handle, 5000)
            kernel.CloseHandle(child_handle)


# Declared exception (internal hook): Hook: child calls internal _WindowsAPI and _walk to hold a reparse parent; reparse points cannot be created portably.
@pytest.mark.skipif(os.name != "nt", reason="native Windows NTFS reparse controls")
@pytest.mark.native("nt")
def test_windows_native_cli_refuses_reparse_entries_and_held_reparse_parent(
    tmp_path: Path,
) -> None:
    import ctypes as C
    from ctypes import wintypes as W
    import struct

    kernel = C.WinDLL("kernel32.dll", winmode=0x800, use_last_error=True)
    kernel.CreateFileW.argtypes = [W.LPCWSTR, W.DWORD, W.DWORD, C.c_void_p,
                                  W.DWORD, W.DWORD, C.c_void_p]
    kernel.CreateFileW.restype = C.c_void_p
    kernel.DeviceIoControl.argtypes = [C.c_void_p, W.DWORD, C.c_void_p, W.DWORD,
                                       C.c_void_p, W.DWORD, C.POINTER(W.DWORD), C.c_void_p]
    kernel.DeviceIoControl.restype = W.BOOL
    kernel.CloseHandle.argtypes = [C.c_void_p]
    kernel.CloseHandle.restype = W.BOOL
    invalid = C.c_void_p(-1).value

    completed, unsupported = _run(Path("\\\\?\\C:\\"))
    assert completed.returncode == 2
    assert unsupported["status"] == "incomplete"
    assert unsupported["diagnostics"][0]["message"] == "unsupported-root-form"

    def reparse_control(path: Path, target: Path | None) -> None:
        handle = kernel.CreateFileW(
            str(path), 0x100, 7, None, 3, 0x02000000 | 0x00200000, None)
        assert handle and handle != invalid, C.get_last_error()
        try:
            tag = 0xA0000003
            if target is None:
                data = struct.pack("<IHH", tag, 0, 0)
                control = 0x900AC
            else:
                substitute = ("\\??\\" + str(target)).encode("utf-16-le")
                printable = str(target).encode("utf-16-le")
                names = substitute + b"\0\0" + printable + b"\0\0"
                body = struct.pack("<HHHH", 0, len(substitute),
                                   len(substitute) + 2, len(printable)) + names
                data = struct.pack("<IHH", tag, len(body), 0) + body
                control = 0x900A4
            buffer = C.create_string_buffer(data)
            returned = W.DWORD()
            assert kernel.DeviceIoControl(handle, control, buffer, len(data),
                                          None, 0, C.byref(returned), None), C.get_last_error()
        finally:
            kernel.CloseHandle(handle)

    root = tmp_path / "scan"
    outside = tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    (root / "inside.py").write_text("def inside(): return 1\n", encoding="utf-8")
    (outside / "outside.py").write_text("def outside(): return 2\n", encoding="utf-8")
    junction = root / "jump"
    junction.mkdir()
    reparse_control(junction, outside)
    try:
        completed, root_result = _run(junction)
        assert completed.returncode == 2
        assert root_result["status"] == "incomplete"
        assert root_result["diagnostics"][0]["code"] == "root-open"
        completed, result = _run(root)
        assert completed.returncode == 1
        assert result["status"] == "incomplete"
        assert "linked-entry" in {item["code"] for item in result["diagnostics"]}
        assert "outside.py" not in {item["path"] for item in result["files"]}
    finally:
        reparse_control(junction, None)
        junction.rmdir()

    held = tmp_path / "held-parent"
    held.mkdir()
    (held / "identity.py").write_text("def present(): return 1\n", encoding="utf-8")
    body = r"""
import ctypes as C,json,os,sys,struct
from ctypes import wintypes as W
kernel=C.WinDLL('kernel32.dll',winmode=0x800,use_last_error=True)
kernel.CreateFileW.argtypes=[W.LPCWSTR,W.DWORD,W.DWORD,C.c_void_p,W.DWORD,W.DWORD,C.c_void_p]
kernel.CreateFileW.restype=C.c_void_p
kernel.DeviceIoControl.argtypes=[C.c_void_p,W.DWORD,C.c_void_p,W.DWORD,C.c_void_p,W.DWORD,C.POINTER(W.DWORD),C.c_void_p]
kernel.DeviceIoControl.restype=W.BOOL
kernel.CloseHandle.argtypes=[C.c_void_p]
def set_link(path,target):
    h=kernel.CreateFileW(path,0x100,7,None,3,0x02000000|0x00200000,None)
    assert h and h!=C.c_void_p(-1).value,C.get_last_error()
    try:
        tag=0xA0000003
        if target is None: raw=struct.pack('<IHH',tag,0,0); code=0x900AC
        else:
            sub=('\\??\\'+target).encode('utf-16-le'); printable=target.encode('utf-16-le')
            names=sub+b'\0\0'+printable+b'\0\0'
            body=struct.pack('<HHHH',0,len(sub),len(sub)+2,len(printable))+names
            raw=struct.pack('<IHH',tag,len(body),0)+body; code=0x900A4
        buf=C.create_string_buffer(raw); out=W.DWORD()
        assert kernel.DeviceIoControl(h,code,buf,len(raw),None,0,C.byref(out),None),C.get_last_error()
    finally: kernel.CloseHandle(h)
api=filesystem.WindowsAPI(); handles,_=api.admit_root(sys.argv[2])
rows=api.enumerate(handles[-1],10)
entry=next(row for row in rows if row['name']=='identity.py')
wrong=dict(entry,file_id=entry['file_id']^1)
try: api.open_child(handles[-1],wrong)
except filesystem.WindowsUnavailable as exc:
    assert 'enumerated-identity-or-type-changed' in str(exc)
else: raise AssertionError('enumerated-identity-mismatch-accepted')
for handle in reversed(handles): api.close(handle)
handles=[]
os.unlink(os.path.join(sys.argv[2],'identity.py'))
handles,_=api.admit_root(sys.argv[2])
set_link(sys.argv[2],sys.argv[3])
try:
    try: api.enumerate(handles[-1],10)
    except filesystem.WindowsUnavailable as exc:
        assert 'reparse-or-device' in str(exc)
        print(json.dumps({'identity_mismatch_refused':True,'held_parent_refused':True}))
    else: raise AssertionError('converted-parent-followed')
finally:
    try: set_link(sys.argv[2],None)
    finally:
        for handle in reversed(handles): api.close(handle)
"""
    completed = _internal(SCRIPT, body, str(held), str(outside))
    assert completed.returncode == 0, completed.stderr
    assert json.loads(completed.stdout) == {
        "identity_mismatch_refused": True, "held_parent_refused": True,
    }


# Declared exception (internal hook): Hook: child process calls internal walk and read helpers (_walk, _read_at, _parse_file or similar) via the _internal runner; no public route to this s.
@pytest.mark.parametrize("limit_name,fixture_kind,expected", [
    ("MAX_ENTRIES", "entries", "entry-limit"),
    ("MAX_TOTAL_READ", "total-read", "total-read-limit"),
    ("MAX_AST_NODES", "ast-nodes", "ast-node-limit"),
    ("MAX_SYMBOLS", "symbols", "symbol-limit"),
    ("MAX_COMPARISONS", "comparisons", "truncated"),
])
def test_fixed_budget_paths_with_small_test_controls(
    tmp_path: Path,
    limit_name: str, fixture_kind: str, expected: str,
) -> None:
    """Exercise each budget's real scan/compare logic with reduced test limits."""
    limits = {"MAX_ENTRIES": 100, "MAX_TOTAL_READ": 4096,
              "MAX_SOURCE": 4096, "MAX_AST_NODES": 1000,
              "MAX_SYMBOLS": 100, "MAX_COMPARISONS": 100,
              "PARSER_SECONDS": 2.0}
    if fixture_kind == "entries":
        limits["MAX_ENTRIES"] = 3
    elif fixture_kind == "total-read":
        limits["MAX_TOTAL_READ"] = 16
    elif fixture_kind == "ast-nodes":
        limits["MAX_AST_NODES"] = 8
    elif fixture_kind == "symbols":
        limits["MAX_SYMBOLS"] = 1
    elif fixture_kind == "comparisons":
        limits["MAX_COMPARISONS"] = 1
    if fixture_kind == "entries":
        for name in ("a", "b", "c", "d"):
            (tmp_path / name).write_text("")
    elif fixture_kind == "total-read":
        (tmp_path / "a.py").write_text("#123456789\n")
        (tmp_path / "b.py").write_text("#123456789\n")
    elif fixture_kind == "ast-nodes":
        (tmp_path / "a.py").write_text("x = 1 + 2 + 3 + 4\n")
    elif fixture_kind == "symbols":
        (tmp_path / "a.py").write_text("def first(): pass\ndef second(): pass\n")
    else:
        (tmp_path / "a.py").write_text(
            "".join(f"def f{i}(): return {i}\n" for i in range(4)))
    body = """
import json,os,sys
cfg=json.loads(sys.argv[3])
for name,value in cfg['limits'].items(): limits[name]=value
root=sys.argv[2]; result=walk_root(root,cfg['args'])
print(json.dumps(result))
"""
    config = {"limits": limits, "args": {
        "root": str(tmp_path), "changed": [],
        "release": fixture_kind == "comparisons",
    }}
    completed = _internal(SCRIPT, body, str(tmp_path),
                          json.dumps(config))
    assert completed.returncode == 0, completed.stderr.decode("ascii", "replace")
    result = json.loads(completed.stdout.decode("ascii"))
    if fixture_kind == "comparisons":
        assert result["sampling"]["truncated"] is True
        assert result["sampling"]["unsampled"] > 0
    else:
        assert expected in {item["code"] for item in result["diagnostics"]}


# Declared exception (internal hook): Hook: child replaces internal _parse_file and time.monotonic to expire the parser deadline; not reachable in test time publicly.
@pytest.mark.parametrize("file_count", [1, 3])
def test_parser_deadline_marks_only_remaining_files_incomplete(
    tmp_path: Path, file_count: int,
) -> None:
    for index in range(file_count):
        (tmp_path / f"{index}.py").write_text("def example(): pass\n")
    body = """
import json,os,sys
root=sys.argv[2]; parse=analysis.parse_file; clock=time.monotonic
def expire_after_parse(*args):
    result=parse(*args)
    time.monotonic=lambda: clock()+100
    return result
analysis.parse_file=expire_after_parse
result=walk_root(root,{'changed':[],'release':False})
print(json.dumps(result))
"""
    completed = _internal(SCRIPT, body, str(tmp_path))
    assert completed.returncode == 0, completed.stderr
    result = json.loads(completed.stdout)
    assert result["files"][0]["analysis"] == "parsed"
    if file_count == 1:
        assert result["status"] == "complete"
        assert result["diagnostics"] == []
    else:
        assert result["status"] == "incomplete"
        assert [row["analysis"] for row in result["files"]] == [
            "parsed", "incomplete", "incomplete"]
        assert {item["path"] for item in result["diagnostics"]} == {"1.py", "2.py"}
        assert result["diagnostics"][0]["code"] == "parser-total-time-limit"


# Declared exception (internal hook): Hook: child process calls internal walk and read helpers (_walk, _read_at, _parse_file or similar) via the _internal runner; no public route to this s.
def test_parser_and_command_deadlines_are_interruptible(
    tmp_path: Path,
) -> None:
    body = """
import json,subprocess,sys
limits['COMMAND_SECONDS']=0.001
data=b'x = '+b'('*20000+b'1'+b')'*20000
try: analysis.parse_file(data,2000000,20000,0.001)
except subprocess.TimeoutExpired: print('parser-terminated')
sys.stdout.flush()
cli._supervise_scan({'root':sys.argv[2],'changed':[],'release':False})
"""
    completed = _internal(SCRIPT, body, str(tmp_path), timeout=10)
    assert completed.returncode == 0
    output = completed.stdout.decode("ascii").splitlines()
    assert output[0] == "parser-terminated"
    result = json.loads(output[-1])
    assert result["diagnostics"][0]["code"] == "command-time-limit"


# Declared exception (internal hook): Hook: _collector_with_test_limits copies the trusted script with scaled budget constants; production budgets cannot be reached in test time.
def test_public_cli_enforces_per_file_parser_deadline(tmp_path: Path) -> None:
    fixture = tmp_path / "fixture"
    fixture.mkdir()
    marker = fixture / "executed"
    body = (f"import pathlib\npathlib.Path({str(marker)!r}).touch()\n"
            + "".join(f"value_{index} = {index}\n" for index in range(30_000)))
    (fixture / "large.py").write_text(body, encoding="utf-8")
    collector_dir = tmp_path / "collector"
    collector_dir.mkdir()
    fast_timeout = _collector_with_test_limits(
        collector_dir, PER_FILE_SECONDS=0.001, COMMAND_SECONDS=10.0)
    completed, result = _run(fixture, script=fast_timeout, timeout=15)
    assert completed.returncode == 1
    assert result["status"] == "incomplete"
    assert result["files"][0]["analysis"] == "incomplete"
    assert "parser-file-time-limit" in {
        item["code"] for item in result["diagnostics"]}
    assert not marker.exists()

    positive = _collector_with_test_limits(
        collector_dir, PER_FILE_SECONDS=10.0, COMMAND_SECONDS=30.0)
    completed, result = _run(fixture, script=positive, timeout=35)
    assert completed.returncode == 0
    assert result["status"] == "complete"
    assert result["files"][0]["analysis"] == "parsed"
    assert not marker.exists()


# Declared exception (internal hook): Hook: _collector_with_test_limits copies the trusted script with scaled budget constants; production budgets cannot be reached in test time.
def test_public_cli_enforces_total_parser_deadline(tmp_path: Path) -> None:
    fixture = tmp_path / "fixture"
    fixture.mkdir()
    for index in range(2):
        (fixture / f"{index:02}.py").write_text(
            "def sample():\n    return 1\n", encoding="utf-8")
    collector_dir = tmp_path / "collector"
    collector_dir.mkdir()
    bounded = _collector_with_test_limits(
        collector_dir, PER_FILE_SECONDS=20.0, PARSER_SECONDS=3.0,
        COMMAND_SECONDS=30.0, parser_subprocess_delay=4.0)
    completed, result = _run(fixture, script=bounded, timeout=40)
    assert completed.returncode == 1
    assert result["status"] == "incomplete"
    assert any(row["analysis"] == "parsed" for row in result["files"])
    assert "parser-total-time-limit" in {
        item["code"] for item in result["diagnostics"]}
    assert "parser-file-time-limit" not in {
        item["code"] for item in result["diagnostics"]}

    positive = _collector_with_test_limits(
        collector_dir, PER_FILE_SECONDS=5.0, PARSER_SECONDS=5.0,
        COMMAND_SECONDS=30.0)
    completed, result = _run(fixture, script=positive, timeout=35)
    assert completed.returncode == 0
    assert result["status"] == "complete"
    assert all(row["analysis"] == "parsed" for row in result["files"])


# Declared exception (internal hook): Hook: _collector_with_test_limits copies the trusted script with scaled budget constants; production budgets cannot be reached in test time.
def test_outer_timeout_releases_nested_parser_lock(tmp_path: Path) -> None:
    fixture = tmp_path / "fixture"
    fixture.mkdir()
    (fixture / "source.py").write_text("value = 1", encoding="utf-8")
    collector = _collector_with_test_limits(
        tmp_path, PER_FILE_SECONDS=10.0, COMMAND_SECONDS=3.0)
    lock = tmp_path / "parser.lock"
    ready = tmp_path / "ready"
    source = collector.read_text(encoding="utf-8")
    entry = 'if __name__ == "__main__":'
    assert source.count(entry) == 1
    delay = f"""
if sys.argv[1:2] == [_WORKER_PARSE]:
    import time
    stream = open({str(lock)!r}, "wb")
    if os.name == "nt":
        import msvcrt
        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(stream, fcntl.LOCK_EX)
    Path({str(ready)!r}).touch()
    time.sleep(12)
"""
    collector.write_text(source.replace(entry, delay + entry), encoding="utf-8")
    completed, result = _run(fixture, script=collector, timeout=10)
    assert ready.exists() and completed.returncode == 1
    assert "command-time-limit" in {row["code"] for row in result["diagnostics"]}
    with lock.open("r+b") as stream:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)


# Declared exception (internal hook): Hook: scaled command limit in a trusted collector copy.
def test_public_cli_enforces_whole_command_deadline(tmp_path: Path) -> None:
    fixture = tmp_path / "fixture"
    fixture.mkdir()
    marker = fixture / "executed"
    body = (f"import pathlib\npathlib.Path({str(marker)!r}).touch()\n"
            + "value = 1\n" * 80_000)
    (fixture / "large.py").write_text(body, encoding="utf-8")
    collector_dir = tmp_path / "collector"
    collector_dir.mkdir()
    bounded = _collector_with_test_limits(
        collector_dir, PER_FILE_SECONDS=10.0, PARSER_SECONDS=20.0,
        COMMAND_SECONDS=0.2)
    completed, result = _run(fixture, script=bounded, timeout=10)
    assert completed.returncode == 1
    assert result["status"] == "incomplete"
    assert "command-time-limit" in {
        item["code"] for item in result["diagnostics"]}
    assert result["files"] == []
    assert not marker.exists()

    positive = _collector_with_test_limits(
        collector_dir, PER_FILE_SECONDS=10.0, PARSER_SECONDS=20.0,
        COMMAND_SECONDS=30.0)
    completed, result = _run(fixture, script=positive, timeout=35)
    assert completed.returncode == 0
    assert result["status"] == "complete"
    assert result["files"][0]["analysis"] == "parsed"
    assert not marker.exists()
