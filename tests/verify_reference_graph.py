#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Verify plugin evidence using a committed translation of the groundwater model.

Promises:
- Exercise named execution, selection and saved-result reuse through a fresh
  installed graph in an independent Git repository.
- Show a changed committed case affects its own test file and that reverting
  it restores applicability without rerunning that file.
- Build and run the compiled copies through the reference CLI and compare their
  tables with the Python copy's within the SPEC.md agreement limits.
- Show each copy's driver saves a planted skip with its case, kind, reason and source, and that a whole-file
  platform mark for the other platform leaves the file out of a run.
"""

import argparse
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib

if __package__:
    from ._repo_root import repository_root
else:
    from _repo_root import repository_root


# The one command file and run-repository export that the READMEs use (reference-model/reference_cli.py).
_SPEC = importlib.util.spec_from_file_location(
    "reference_cli", repository_root(Path(__file__)) / "reference-model/reference_cli.py")
cli = importlib.util.module_from_spec(_SPEC)
sys.modules["reference_cli"] = cli
_SPEC.loader.exec_module(cli)
_run, _git = cli.run, cli.git


def _test_graph(project, tool, *args):
    script = project / "dev/tools" / f"{tool}.py"
    return _run(project, sys.executable, "-B", str(script), *args).decode()


# Two deliberate faults per copy (halved cell width, reversed recharge sign): its affected test file must fail on each.
_BREAKS = {
    "python": ("src/groundwater/__init__.py", [("width = length / count\n", "width = length / count / 2\n"),
                                                ("source = np.full(count, recharge * width)", "source = np.full(count, -recharge * width)")]),
    "matlab": ("src/groundwater_solve.m", [("d = model.length_m / n;", "d = model.length_m / n / 2;"),
                                            ("source = repmat(model.recharge_m_day * d, n, 1);",
                                             "source = repmat(-model.recharge_m_day * d, n, 1);")]),
    "javascript": ("src/groundwater.js", [("const width = length / count;", "const width = length / count / 2;"),
                                            ("fill(recharge * width)", "fill(-recharge * width)")]),
    "julia": ("src/Groundwater.jl", [("width = length_m / count\n", "width = length_m / count / 2\n"),
                                      ("fill(recharge * width, count)", "fill(-recharge * width, count)")]),
    "r": ("R/groundwater_solve.R", [("  width <- length_m / count\n", "  width <- length_m / count / 2\n"),
                                     ("rep(recharge * width, count)", "rep(-recharge * width, count)")]),
    "rust": ("src/lib.rs", [("let width = length_m / count as f64;", "let width = length_m / count as f64 / 2.0;"),
                            ("vec![recharge * width; count]", "vec![-recharge * width; count]")]),
    "c": ("src/groundwater.c", [("const double width = model->length_m / (double)count, dt", "const double width = model->length_m / (double)count / 2.0, dt"),
                                ("source[i] = model->recharge_m_day * width;", "source[i] = -model->recharge_m_day * width;")]),
    "cpp": ("src/groundwater.cpp", [("const double width = m.length_m / static_cast<double>(n), dt", "const double width = m.length_m / static_cast<double>(n) / 2.0, dt"),
                                    ("source(n, m.recharge_m_day * width)", "source(n, -m.recharge_m_day * width)")]),
    "fortran": ("src/groundwater.f90", [("    width = m%length_m / real(n, dp)\n", "    width = m%length_m / real(n, dp) / 2.0_dp\n"),
                                        ("    source = m%recharge_m_day * width\n", "    source = -m%recharge_m_day * width\n")]),
    "java": ("src/Groundwater.java", [("final double width = m.lengthM / n, dt", "final double width = m.lengthM / n / 2.0, dt"),
                                      ("source[i] = m.rechargeMDay * width;", "source[i] = -m.rechargeMDay * width;")]),
}

# One planted skip per copy, in its unaffected file: the edit, the case it skips, the kind and where it is declared
# (``mark`` or ``call``). The reason is always ``planted skip``.
_SKIPS = {
    "python": (("def test_demo_tables(pytestconfig, monkeypatch, case_dir, load_case, tmp_path):\n",
                "def test_demo_tables(pytestconfig, monkeypatch, case_dir, load_case, tmp_path):\n"
                "    pytest.skip(\"planted skip\")\n"),
               "test_demo_tables", "skipped", "call"),
    "matlab": (("function testDemoTables(testCase)\n", "function testDemoTables(testCase)\ntestCase.assumeFail('planted skip');\n"),
               "testPublic/testDemoTables", "skipped", "call"),
    "javascript": (("test('demo tables', () => {\n", "test('demo tables', (t) => {\n  t.skip('planted skip');\n"),
                   "demo tables", "skipped", "call"),
    "julia": (("@testset \"demo tables\" begin\n", "@testset \"demo tables\" begin\n    @test_skip \"planted skip\"\n"),
              "demo tables", "skipped", "call"),
    "r": (("test_that(\"demo tables\", {\n", "test_that(\"demo tables\", {\n  skip(\"planted skip\")\n"),
          "demo tables", "skipped", "call"),
    "rust": (("#[test]\nfn demo_tables() {", "#[test]\n#[ignore = \"planted skip\"]\nfn demo_tables() {"),
             "demo_tables", "skipped", "mark"),
    "c": (("CAIRN_CASE(demo_tables) {\n", "CAIRN_CASE(demo_tables) {\n    CAIRN_SKIP(\"planted skip\");\n"),
          "demo_tables", "skipped", "call"),
    "cpp": (("CAIRN_CASE(demo_tables) {\n", "CAIRN_CASE(demo_tables) {\n    CAIRN_SKIP(\"planted skip\");\n"),
            "demo_tables", "skipped", "call"),
    "fortran": (("    call cairn_begin('demo_tables')\n", "    call cairn_begin('demo_tables')\n    call cairn_skip('planted skip')\n"),
                "demo_tables", "skipped", "call"),
    "java": (("    @Test\n    void demoTables()", "    @Test\n    @org.junit.jupiter.api.Disabled(\"planted skip\")\n    void demoTables()"),
             "demoTables", "skipped", "mark"),
}

# The only packages the Julia copy's manifest may list: JSON.jl, the LinearAlgebra standard library and what they need
# (names only; versions are pinned there).
_JULIA_PACKAGES = {"Artifacts", "CompilerSupportLibraries_jll", "Dates", "Groundwater", "JSON", "Libdl", "LinearAlgebra",
                   "Logging", "OpenBLAS_jll", "Parsers", "PrecompileTools", "Preferences", "Printf", "Random", "SHA",
                   "StructUtils", "TOML", "UUIDs", "Unicode", "libblastrampoline_jll"}

# The only packages the R copy's packages.csv may list: jsonlite, Matrix, testthat and what a green or red run of them loads.
_R_PACKAGES = {"Matrix", "R6", "base", "brio", "cli", "compiler", "crayon", "datasets", "desc", "diffobj", "glue", "grDevices",
               "graphics", "grid", "jsonlite", "lattice", "magrittr", "methods", "pkgload", "rlang", "rprojroot", "stats", "testthat",
               "tools", "utils", "waldo", "withr", "callr", "digest", "evaluate", "fs", "lifecycle", "pkgbuild", "praise", "processx",
               "ps"}


# The only crates the Rust copy's Cargo.lock may list: serde_json, serde with its derive feature and the crates they
# resolve to (names only; versions and checksums are pinned there). serde_derive and its tree are built.
_RUST_CRATES = {"groundwater", "itoa", "memchr", "proc-macro2", "quote", "serde", "serde_core", "serde_derive",
                "serde_json", "syn", "unicode-ident", "zmij"}


def _check_breaks(project, language, probe):
    """Break the solver two ways and require the affected test file to fail each time."""
    name, edits = _BREAKS[language]
    path = project / name
    original = path.read_text(encoding="utf-8")
    try:
        for old, new in edits:
            if original.count(old) != 1:
                raise AssertionError(f"the fault site {old!r} is not unique in {name}")
            path.write_text(original.replace(old, new), encoding="utf-8")
            _git(project, "add", "--", name)
            _git(project, "commit", "-qm", f"Break the solver: {new.strip()[:40]}")
            try:
                _test_graph(project, "test_graph", "run", "--files", probe["affected"])
            except RuntimeError:
                pass
            else:
                raise AssertionError(f"{probe['affected']} still passed with the fault {new!r}")
            _git(project, "revert", "--no-edit", "HEAD")
    finally:
        if path.read_text(encoding="utf-8") != original:
            raise AssertionError(f"{name} was not restored")


def _commit_edit(project, name, old, new, message):
    path = project / name
    text = path.read_text(encoding="utf-8")
    if text.count(old) != 1:
        raise AssertionError(f"the edit site {old!r} is not unique in {name}")
    path.write_text(text.replace(old, new), encoding="utf-8")
    _git(project, "add", "--", name)
    _git(project, "commit", "-qm", message)


def _check_skips(project, language, probe):
    """Plant a skip and require its saved record; then a whole-file mark for the other platform must leave the file out."""
    name = probe["unaffected"]
    (old, new), case, kind, where = _SKIPS[language]
    _commit_edit(project, name, old, new, "Plant a skip")
    _test_graph(project, "test_graph", "run", "--files", name)
    source = f"""\
import json
from pathlib import Path
from dev.tools._test_graph.core import config as graph_config, store
root = Path.cwd()
board = store.read_board(store.find_store(root), config=graph_config.load_config(root / "dev/tools"))
records = [record for records in board["files"][{name!r}].values() for record in records]
print(json.dumps(max(records, key=lambda record: record["seq"]).get("skips")))
"""
    skips = json.loads(_run(project, sys.executable, "-B", "-c", source))
    saved = (skips or {}).get(f"{name}::{case}")
    if (saved is None or saved["outcome"] != kind or saved["reason"] != "planted skip"
            or (saved["source"] or {}).get("kind") != where):
        raise AssertionError(f"{language}: the planted skip was saved as {skips}")
    _git(project, "revert", "--no-edit", "HEAD")

    # A whole-file mark: this platform's keeps the file among the applicable files; the other platform's leaves it out.
    def applicable():
        first = _test_graph(project, "test_graph", "run", "--preview").splitlines()[0]
        return int(first.split(" of ")[1].split()[0])  # "preview: N initial test file(s) of M applicable"

    every = applicable()
    for host, listed in ((os.name, True), ("nt" if os.name == "posix" else "posix", False)):
        if language == "python":
            # Python's own whole-file form: a skipif after plain imports only; true here leaves the file out.
            test = "!=" if host == os.name else "=="
            block = "import csv\nimport json\nfrom math import exp, isfinite, pi, sin\nimport re\nimport subprocess\nimport sys\n\nimport pytest\n"
            edit = (block, "import csv\nimport json\nimport re\nimport subprocess\nimport sys\n\nimport pytest\n\n"
                    f"pytestmark = pytest.mark.skipif(sys.platform {test} {sys.platform!r}, "
                    f"reason=\"requires native {host} test host\")\n\nfrom math import exp, isfinite, pi, sin\n")
        else:
            marker = {"julia": "#", "r": "#", "fortran": "!", "matlab": "%"}.get(language, "//")
            edit = (f"{marker} Guards:\n", f"{marker} Test host: {host}\n\n{marker} Guards:\n")  # its own block
        _commit_edit(project, name, *edit, f"Mark the file for {host}")
        shown = applicable() == every
        _git(project, "revert", "--no-edit", "HEAD")
        if shown != listed:
            raise AssertionError(f"{language}: a {host} file mark {'left out' if listed else 'kept'} {name}")


def _check_julia_manifest(project):
    manifest = tomllib.loads((project / "Manifest.toml").read_text(encoding="utf-8"))
    found = {name for name in manifest.get("deps", {})}
    if not found <= _JULIA_PACKAGES or "JSON" not in found:
        raise AssertionError(f"the Julia manifest lists packages beyond JSON.jl, LinearAlgebra and their needs: {sorted(found - _JULIA_PACKAGES)}")


def _check_rust_crates(project):
    lock = tomllib.loads((project / "Cargo.lock").read_text(encoding="utf-8"))
    found = {entry["name"] for entry in lock["package"]}
    if not found <= _RUST_CRATES or "serde_json" not in found:
        raise AssertionError(f"Cargo.lock lists crates beyond serde_json, serde and what they resolve to: {sorted(found - _RUST_CRATES)}")
    if any(entry.get("source") and not entry.get("checksum") for entry in lock["package"]):
        raise AssertionError("Cargo.lock lists a registry crate with no checksum")


def _check_r_packages(project):
    rows = (project / "packages.csv").read_text(encoding="utf-8").splitlines()
    if rows[:1] != ["package,version,sha256,place"]:
        raise AssertionError("packages.csv has no header package,version,sha256,place")
    found = {row.split(",")[0] for row in rows[1:]}
    if not found <= _R_PACKAGES or not {"jsonlite", "testthat"} <= found:
        raise AssertionError(f"packages.csv lists packages beyond jsonlite, testthat and what they load: {sorted(found - _R_PACKAGES)}")


def _rows(path):
    return [line.split(",") for line in path.read_text(encoding="utf-8").splitlines()]


def _check_tables(source, folder, project, language):
    """Run the copy on cases through the reference CLI and compare its tables with the Python copy's within the SPEC.md limits."""
    commands = cli.load_commands()
    with tempfile.TemporaryDirectory(prefix=f"cairn-tables-{language}-") as directory:
        env = {**os.environ, "PYTHONPATH": str(source / "reference-model/python/src")}
        for name in ("demo.json", "verification/mixed-pump.json"):
            out = project / f"out-{Path(name).stem}"
            mine, theirs = out, Path(directory) / f"python-{Path(name).stem}"
            cli.run_action(commands, language, "run", folder=folder, source=source, out=str(out), case=name,
                           log=io.StringIO(), stream=io.BytesIO())
            subprocess.run([sys.executable, "-B", "-m", "groundwater", "run", str(source / "reference-model/cases" / name), str(theirs)],
                           check=True, env=env, capture_output=True)
            for table, limits in (("heads.csv", (0, 1e-12, 1e-12, 1e-9)), ("budget.csv", (0, 1e-12, *([1e-8] * 6)))):
                a, b = _rows(mine / table), _rows(theirs / table)
                if a[0] != b[0] or len(a) != len(b):
                    raise AssertionError(f"{language} {name} {table}: the header or the row count differs from the Python copy")
                for row_a, row_b in zip(a[1:], b[1:]):
                    for index, limit in enumerate(limits):
                        if abs(float(row_a[index]) - float(row_b[index])) > limit:
                            raise AssertionError(f"{language} {name} {table}: {row_a} differs from the Python copy {row_b}")


def _check_states(project, expected):
    """Read the exported project's installed graph and check exact file states."""
    source = """\
import json
import os
from pathlib import Path
from dev.tools._test_graph.core import config as graph_config, status, store as runner, trees

root = Path.cwd()
config = graph_config.load_config(root / "dev/tools")
store = runner.find_store(root)
board = runner.read_board(store, config=config)
tree, ids = trees.read_worktree(root, config)
report = status.board_report(board, tree, ids, config=config)
print(json.dumps({path: info["state"] for path, info in report["files"].items()}))
"""
    states = json.loads(_run(project, sys.executable, "-B", "-c", source))
    for path, required in expected.items():
        actual = states.get(path, "missing from the report")
        if actual != required:
            raise AssertionError(f"expected {path} to be {required}, got {actual}")


def verify(source, language, *, r_library=None):
    """Check both recorded evidence and change selection for one translation."""
    source = source.resolve()
    _git(source, "diff", "--quiet", "HEAD", "--", "install", "templates")
    revision = _git(source, "rev-parse", "HEAD").decode().strip()
    with tempfile.TemporaryDirectory(prefix=f"cairn-reference-{language}-") as directory:
        project = cli.prepare(source, revision, language, Path(directory))
        if language == "r":
            if r_library is None:
                row = cli.r_runner.ROW
                launch = importlib.import_module("dev.tools._test_graph.languages.launch")
                program = launch.toolchain(row.env, row.default, row.probe, root=project)
                _, _, r_library = program["output"].splitlines()
            cli.configure_r_test_library(project, r_library, temp_parent=directory)
        config = tomllib.loads((project / "pyproject.toml").read_text(encoding="utf-8"))
        probe = config["tool"]["cairn_reference"]
        affected, unaffected = probe["affected"], probe["unaffected"]
        named = list(dict.fromkeys([probe["canary"], affected, unaffected]))
        _test_graph(project, "test_graph", "run", "--files", *named)
        current = {affected: "green", unaffected: "green"}
        _check_states(project, current)

        case = project / probe["case"]
        original = case.read_bytes()
        data = json.loads(original)
        data["initial_head_m"] += 0.125
        case.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        _git(project, "add", "--", probe["case"])
        _git(project, "commit", "-qm", "Change one tracked groundwater input")
        selected = _test_graph(project, "test_graph", "select", "HEAD^", "HEAD").splitlines()
        if selected != [affected]:
            raise AssertionError(f"expected just {affected}, got {selected}")
        _check_states(project, {**current, affected: "stale"})

        _git(project, "revert", "--no-edit", "HEAD")
        if case.read_bytes() != original:
            raise AssertionError("the fixture revert did not restore the case")
        _check_states(project, current)
        if language == "julia":
            _check_julia_manifest(project)
        if language == "r":
            _check_r_packages(project)
        if language == "rust":
            _check_rust_crates(project)
        if language in cli.SHARED_READER or language == "java":
            _check_tables(source, Path(directory), project, language)
        if language in _BREAKS:
            _check_breaks(project, language, probe)
        _check_skips(project, language, probe)
        print(f"{language}: {len(named)} recorded files, case selection and reuse passed at {revision}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("languages", nargs="+")
    parser.add_argument("--r-library", type=Path, help="prebuilt R package folder if R's own library lacks the pins")
    arguments = parser.parse_args()
    source = repository_root(Path(__file__))
    for language in arguments.languages:
        if not language.isidentifier() or not (source / "reference-model" / language / "pyproject.toml").is_file():
            parser.error(f"unknown reference translation {language!r}")
        verify(source, language, r_library=arguments.r_library)


if __name__ == "__main__":
    main()
