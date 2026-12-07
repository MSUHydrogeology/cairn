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
    archive = _git(source, "archive", "--format=tar", revision, "--",
                   source_path, "reference-model/cases", "reference-model/SPEC.md")
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as contents:
        contents.extractall(work, filter="data")
    reference = work / "reference-model"
    project = reference / language
    shutil.move(reference / "cases", project / "cases")
    shutil.move(reference / "SPEC.md", project / "SPEC.md")
    profile = work / "profile.yml"
    profile.write_text("project_name: Groundwater graph verification\nmodules:\n  - test-graph\n",
                       encoding="utf-8")
    _git(project, "init", "-q")
    _run(source, sys.executable, "-B", "install/scaffold.py", "--allow-dev",
         "--config", str(profile), "--target", str(project), "--cairn-root", str(source))
    _git(project, "add", "--all")
    _git(project, "commit", "-qm", "Install the graph and commit the reference translation")
    return project


def _status(project, path, *, stale):
    output = _graph(project, "test_graph_run", "status")
    filename = Path(path).name
    reports = [line.strip() for line in output.splitlines() if line.startswith(f"  {filename}:")]
    if stale and any(line.startswith(f"{filename}: stale") for line in reports):
        return
    graph = project / ".git/test-graph" / f"graph-{sys.platform}.json"
    data = json.loads(graph.read_text(encoding="utf-8"))
    if not stale and data["files"].get(path, {}).get("pass") and all(
            line.startswith(f"{filename}: green") for line in reports):
        return
    expected = "stale" if stale else "current and passing"
    raise AssertionError(f"expected {path} to be {expected}\n{output}")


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
        _graph(project, "test_graph_run", "run", "--files", *named)
        _status(project, affected, stale=False)
        _status(project, unaffected, stale=False)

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
        _status(project, affected, stale=True)
        _status(project, unaffected, stale=False)

        _git(project, "revert", "--no-edit", "HEAD")
        if case.read_bytes() != original:
            raise AssertionError("the fixture revert did not restore the case")
        _status(project, affected, stale=False)
        _status(project, unaffected, stale=False)
        print(f"{language}: {len(named)} recorded files, case selection and reuse passed at {revision}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("languages", nargs="+")
    arguments = parser.parse_args()
    source = Path(__file__).resolve().parent.parent
    for language in arguments.languages:
        if not language.isidentifier() or not (source / "reference-model" / language / "pyproject.toml").is_file():
            parser.error(f"unknown reference translation {language!r}")
        verify(source, language)


if __name__ == "__main__":
    main()
