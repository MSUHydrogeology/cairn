#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Verify plugin evidence using a committed translation of the groundwater model.

Promises:
- Exercise named execution, selection and saved-result reuse through a fresh
  installed graph in an independent Git repository.
- Show a changed committed case affects its own test file and that reverting
  it restores applicability without rerunning that file.
"""

import argparse
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib

if __package__:
    from ._repo_root import repository_root
else:
    from _repo_root import repository_root


def _run(root, *args):
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    result = subprocess.run(args, cwd=root, env=env, capture_output=True, check=False)
    if result.returncode:
        output = (result.stdout + result.stderr).decode(errors="replace").strip()
        raise RuntimeError(f"{args[0]} exited {result.returncode}: {output[-4000:]}")
    return result.stdout


def _git(root, *args):
    return _run(root, "git", "-c", f"core.hooksPath={os.devnull}", "-c", "core.fsmonitor=false",
                "-c", "user.name=Cairn reference verifier",
                "-c", "user.email=reference-verifier@cairn.invalid",
                "-c", "commit.gpgsign=false", *args)


def _graph(project, tool, *args):
    script = project / "dev/tools" / f"{tool}.py"
    return _run(project, sys.executable, "-B", str(script), *args).decode()


def _prepare(source, revision, language, work):
    source_path = f"reference-model/{language}"
    shared = ["reference-model/case-reader"] if language in _SHARED_READER else []
    archive = _git(source, "archive", "--format=tar", revision, "--",
                   source_path, "reference-model/cases", "reference-model/SPEC.md", *shared)
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as contents:
        contents.extractall(work, filter="data")
    reference = work / "reference-model"
    project = reference / language
    shutil.move(reference / "cases", project / "cases")
    shutil.move(reference / "SPEC.md", project / "SPEC.md")
    if shared:
        shutil.move(reference / "case-reader", project / "case-reader")
    profile = work / "profile.yml"
    profile.write_text("project_name: Groundwater graph verification\nmodules:\n  - test-graph\n",
                       encoding="utf-8")
    _git(project, "init", "-q")
    _run(source, sys.executable, "-B", "install/scaffold.py", "--allow-dev",
         "--config", str(profile), "--target", str(project), "--cairn-root", str(source))
    _git(project, "add", "--all")
    _git(project, "commit", "-qm", "Install the graph and commit the reference translation")
    return project


# The copies that read cases through the one shared C reader, which a run repository carries as case-reader/.
_SHARED_READER = ("c", "cpp", "fortran")

# Two deliberate faults per copy (halved cell width, reversed recharge sign): its affected test file must fail on each.
_BREAKS = {
    "python": ("src/groundwater/__init__.py", [("width = length / count\n", "width = length / count / 2\n"),
                                                ("source = [recharge * width] * count", "source = [-recharge * width] * count")]),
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

# The only packages the Julia copy's manifest may list: JSON.jl and what it needs (names only; versions are pinned there).
_JULIA_PACKAGES = {"Dates", "Groundwater", "JSON", "Logging", "Parsers", "PrecompileTools", "Preferences", "Printf",
                   "Random", "SHA", "StructUtils", "TOML", "UUIDs", "Unicode"}

# The only packages the R copy's packages.csv may list: jsonlite, testthat and what a green or red run of them loads.
_R_PACKAGES = {"R6", "base", "brio", "cli", "compiler", "crayon", "datasets", "desc", "diffobj", "glue", "grDevices",
               "graphics", "jsonlite", "magrittr", "methods", "pkgload", "rlang", "rprojroot", "stats", "testthat",
               "tools", "utils", "waldo", "withr"}


# The only crates the Rust copy's Cargo.lock may list: serde_json and the crates it resolves to (names only; versions
# and checksums are pinned there). serde_derive and its tree are in the lock but are not built.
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
                _graph(project, "test_graph", "run", "--files", probe["affected"])
            except RuntimeError:
                pass
            else:
                raise AssertionError(f"{probe['affected']} still passed with the fault {new!r}")
            _git(project, "revert", "--no-edit", "HEAD")
    finally:
        if path.read_text(encoding="utf-8") != original:
            raise AssertionError(f"{name} was not restored")


def _check_julia_manifest(project):
    manifest = tomllib.loads((project / "Manifest.toml").read_text(encoding="utf-8"))
    found = {name for name in manifest.get("deps", {})}
    if not found <= _JULIA_PACKAGES or "JSON" not in found:
        raise AssertionError(f"the Julia manifest lists packages beyond JSON.jl and its needs: {sorted(found - _JULIA_PACKAGES)}")


def _check_rust_crates(project):
    lock = tomllib.loads((project / "Cargo.lock").read_text(encoding="utf-8"))
    found = {entry["name"] for entry in lock["package"]}
    if not found <= _RUST_CRATES or "serde_json" not in found:
        raise AssertionError(f"Cargo.lock lists crates beyond serde_json and what it resolves to: {sorted(found - _RUST_CRATES)}")
    if any(entry.get("source") and not entry.get("checksum") for entry in lock["package"]):
        raise AssertionError("Cargo.lock lists a registry crate with no checksum")


def _check_r_packages(project):
    rows = (project / "packages.csv").read_text(encoding="utf-8").splitlines()
    if rows[:1] != ["package,version,sha256"]:
        raise AssertionError("packages.csv has no header package,version,sha256")
    found = {row.split(",")[0] for row in rows[1:]}
    if not found <= _R_PACKAGES or not {"jsonlite", "testthat"} <= found:
        raise AssertionError(f"packages.csv lists packages beyond jsonlite, testthat and what they load: {sorted(found - _R_PACKAGES)}")


def _tool(name, *fallbacks):
    found = shutil.which(name) or next((path for path in fallbacks if os.access(path, os.X_OK)), None)
    if not found:
        raise AssertionError(f"{name} was not found on this host")
    return found


def _build_app(project, language, out):
    """Build the copy's command line program in a run repository, by the commands in its README; return the argv."""
    sdk = _run(project, "xcrun", "--show-sdk-path").decode().strip()
    cc = [_tool("cc"), "-isysroot", sdk, "-std=c11", "-O2", "-ffp-contract=off", "-Isrc", "-Icase-reader", "-Ibenchmarks"]
    exe = str(out / "groundwater")
    if language == "c":
        _run(project, *cc, "-o", exe, "app/main.c", "src/groundwater.c", "case-reader/case_json.c", "benchmarks/benchmark.c", "-lm")
    elif language == "cpp":
        _run(project, *cc, "-c", "-o", str(out / "case_json.o"), "case-reader/case_json.c")
        _run(project, _tool("c++"), "-isysroot", sdk, "-std=c++17", "-O2", "-ffp-contract=off", "-Isrc", "-Icase-reader",
             "-Ibenchmarks", "-o", exe, "app/main.cpp", "src/groundwater.cpp", "benchmarks/benchmark.cpp", str(out / "case_json.o"), "-lm")
    elif language == "fortran":
        gfortran = _tool("gfortran", "/opt/homebrew/bin/gfortran")
        _run(project, *cc, "-c", "-o", str(out / "case_json_c.o"), "case-reader/case_json.c")
        names = ["case-reader/case_json.f90", "src/groundwater.f90", "src/groundwater_output.f90", "benchmarks/benchmark.f90", "app/main.f90"]
        for name in names:
            _run(project, gfortran, "-cpp", "-ffree-line-length-none", "-O2", "-ffp-contract=off", "-J", str(out), "-I", str(out),
                 "-c", "-o", str(out / (Path(name).stem + ".o")), name)
        _run(project, gfortran, "-o", exe, str(out / "case_json_c.o"), *(str(out / (Path(n).stem + ".o")) for n in names), "-lm")
    else:
        gson = os.environ.get("CAIRN_GSON") or str(Path.home() / ".local/share/gson/gson-2.15.0.jar")
        classes = out / "classes"
        classes.mkdir()
        sources = [str(path) for folder in ("src", "benchmarks", "app") for path in sorted((project / folder).glob("*.java"))]
        _run(project, _tool("javac"), "--release", "11", "-proc:none", "-d", str(classes), "-cp", gson, *sources)
        return [_tool("java"), "-cp", f"{classes}:{gson}", "Main"]
    return [exe]


def _rows(path):
    return [line.split(",") for line in path.read_text(encoding="utf-8").splitlines()]


def _check_tables(source, project, language):
    """Run the copy on cases and compare its tables with the Python copy's within the SPEC.md agreement limits."""
    with tempfile.TemporaryDirectory(prefix=f"cairn-tables-{language}-") as directory:
        out = Path(directory)
        argv = _build_app(project, language, out)
        env = {**os.environ, "PYTHONPATH": str(source / "reference-model/python/src")}
        for name in ("demo.json", "verification/mixed-pump.json"):
            mine, theirs = out / f"mine-{Path(name).stem}", out / f"python-{Path(name).stem}"
            _run(project, *argv, "run", f"cases/{name}", str(mine))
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
from pathlib import Path
from dev.tools._graph.core import select, store as runner

root = Path.cwd()
config = select.load_config(root)
store = runner.find_store(root)
board = runner.read_board(store, runner.pytest_hash(root, config=config), config=config)
tree, ids = select.read_worktree(root, config)
report = runner.board_report(board, tree, ids, config=config)
print(json.dumps({path: info["state"] for path, info in report["files"].items()}))
"""
    states = json.loads(_run(project, sys.executable, "-B", "-c", source))
    for path, required in expected.items():
        actual = states.get(path, "missing from the report")
        if actual != required:
            raise AssertionError(f"expected {path} to be {required}, got {actual}")


def verify(source, language):
    """Check both recorded evidence and change selection for one translation."""
    source = source.resolve()
    _git(source, "diff", "--quiet", "HEAD", "--", "install", "templates")
    revision = _git(source, "rev-parse", "HEAD").decode().strip()
    with tempfile.TemporaryDirectory(prefix=f"cairn-reference-{language}-") as directory:
        project = _prepare(source, revision, language, Path(directory))
        config = tomllib.loads((project / "pyproject.toml").read_text(encoding="utf-8"))
        probe = config["tool"]["cairn_reference"]
        affected, unaffected = probe["affected"], probe["unaffected"]
        named = list(dict.fromkeys([probe["canary"], affected, unaffected]))
        _graph(project, "test_graph", "run", "--files", *named)
        current = {affected: "green", unaffected: "green"}
        _check_states(project, current)

        case = project / probe["case"]
        original = case.read_bytes()
        data = json.loads(original)
        data["initial_head_m"] += 0.125
        case.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        _git(project, "add", "--", probe["case"])
        _git(project, "commit", "-qm", "Change one tracked groundwater input")
        selected = _graph(project, "test_graph", "select", "HEAD^", "HEAD").splitlines()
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
        if language in _SHARED_READER or language == "java":
            _check_tables(source, project, language)
        if language in _BREAKS:
            _check_breaks(project, language, probe)
        print(f"{language}: {len(named)} recorded files, case selection and reuse passed at {revision}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("languages", nargs="+")
    arguments = parser.parse_args()
    source = repository_root(Path(__file__))
    for language in arguments.languages:
        if not language.isidentifier() or not (source / "reference-model" / language / "pyproject.toml").is_file():
            parser.error(f"unknown reference translation {language!r}")
        verify(source, language)


if __name__ == "__main__":
    main()
