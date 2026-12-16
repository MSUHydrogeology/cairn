#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Build, run, plot, test and benchmark reference copies, or verify committed translations in temporary repositories.

``commands.json`` (beside this file) holds each copy's run, plot, test and benchmark steps once; ``<language>/build.json``
holds its environment setup and compile for the one engine in ``build_engine.py``. Those actions work in
``<modeling folder>/<language>``, a run repository this CLI exports from committed inputs or updates in place. The
modeling folder is ``reference-runs`` inside the run folder recorded with ``session.py environment set folders run``;
it has no default. Like pytest,
a step runs the branch's code with your rights: review ``commands.json`` as code.

Promises:
- Work in ``<modeling folder>/<language>`` for ordinary actions; refuse an ``--out`` outside it, a host other than the Mac and a modeling
  folder that is missing or inside the Cairn checkout.
- Export a missing run repository from committed inputs, and update an existing one in place with the committed inputs
  and the graph files of the same Cairn revision (its Git history is kept and nothing is deleted from disk); refuse a
  run repository with uncommitted changes, and any action while the copy or its inputs have uncommitted changes in the
  Cairn tree.
- Write a copy's ``build.json`` ``link`` libraries into the run repository's graph plugin table, so the graph links
  its tests with the libraries the program links.
- Run each step as a plain argument list with the child environment of the graph; the first word is a host tool the
  graph's own settings find, or the build's own program; refuse any other placeholder or extra ``PATH``.
- Stop an action at its first failing step, and run the build (the engine: fetch, setup when its stamp differs, compile)
  first for every other action, its compile once per output folder; ``build`` runs on its own and is the only action that
  touches the network.
- Run ``test`` through the graph (``dev/tools/test_graph.py run --files``) and pass ``--maintainer-approved`` and
  ``--new-environment`` only when the user typed them; refuse both with ``--all``.
- Run ``verify`` for named translations or all ten, using clean temporary exports of one committed source revision.
  Check saved graph results and scientific controls there without opening a persistent run repository.
- Under ``--all``, run every language, report each and exit non-zero if any failed.
- Label a benchmark with the short Cairn ``HEAD``, or with ``--revision`` outside the Cairn tree.
- ``benchmark --profile`` runs the language's ``profile`` steps, which run the benchmark under its built-in profiler and
  save the report in the output folder; a language with no ``profile`` entry runs its plain benchmark, whose phase
  timings are its report.
"""

import argparse
import fnmatch
import hashlib
import importlib
import importlib.util
import io
import json
from math import isfinite
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import tomllib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
COMMANDS = HERE / "commands.json"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
engine = sys.modules.get("build_engine")
if engine is None:
    _spec = importlib.util.spec_from_file_location("build_engine", HERE / "build_engine.py")
    engine = importlib.util.module_from_spec(_spec)
    sys.modules["build_engine"] = engine
    _spec.loader.exec_module(engine)
launch = importlib.import_module("dev.tools._test_graph.languages.launch")
process = importlib.import_module("dev.tools._test_graph.core.process")
build = importlib.import_module("dev.tools._test_graph.languages.build")
interpreted = importlib.import_module("dev.tools._test_graph.languages.interpreted")
r_runner = importlib.import_module("dev.tools._test_graph.languages.r.runner")
rust = importlib.import_module("dev.tools._test_graph.languages.rust.runner")
graph_paths = importlib.import_module("dev.tools._test_graph.core.paths")

LANGUAGES = ("python", "matlab", "javascript", "julia", "r", "rust", "c", "cpp", "fortran", "java")
ACTIONS = ("build", "run", "plot", "test", "benchmark")
PROFILE = "profile"  # a commands.json entry, run by ``benchmark --profile``; not an action of its own
SHARED_READER = ("c", "cpp", "fortran")  # the copies that read cases through the one shared C reader
RUN_ENV = "CAIRN_FOLDER_RUN"  # the recorded run folder, as the graph passes it to a test it runs
FOLDER_NAME = "reference-runs"  # the modeling folder inside the run folder
# Each language's host package folder is ``<modeling folder>/packages/<language>`` (the engine fixes it), outside every run
# repository: the graph's ``host_folder`` refuses a folder inside the checkout it runs in.
PROVIDES = ("python", "gson")  # the placeholders a spec's ``provides`` may set
# The graph files a run repository carries, written from the same Cairn revision as its inputs.
GRAPH = ("dev/tools/test_graph.py", "dev/tools/tool_startup.py", "dev/tools/_git_read", "dev/tools/_test_graph",
         "dev/tools/_source_analysis", "dev/tools/_session", "dev/tools/_bounded")
LIMITS = {"seconds": 3600, "output": 64 << 20}
RECORD = "cairn.referenceRevision"  # git config key in a run repository: the Cairn revision its inputs came from

TOOLS = ("cc", "cxx", "fc", "javac", "java", "node", "julia", "rscript", "cargo", "rustc", "matlab", "python")
LISTS = ("cflags", "cxxflags", "fflags", "link", "files")  # expand to several arguments, so they stand alone
VALUES = ("sdk", "gson", "app", "cases", "case_reader", "out", "case", "revision", "hardware", "os", "store")
# The tools the interpreted runners find: each resolves through its row's host setting, default and probe
# (interpreted.py); the compiled four are in build.py.
_ROW_TOOLS = {"node": "javascript", "julia": "julia", "rscript": "r", "cargo": "rust", "matlab": "matlab"}
_PLACEHOLDER = re.compile(r"\{([a-z_]+)(?::([^{}]*))?\}")
_ENV_KEY = re.compile(r"[A-Z_][A-Z0-9_]*")
_REVISION = re.compile(r"[A-Za-z0-9._+-]+")
_CASE = re.compile(r"[A-Za-z0-9_.-]+(/[A-Za-z0-9_.-]+)*")
_R_PACKAGE = re.compile(r"[A-Za-z][A-Za-z0-9.]{0,99}")


# ---------------------------------------------------------------------------
# Git and the host
# ---------------------------------------------------------------------------


def run(root, *args, expected=0, extra_env=None, include_stderr=False):
    """Run a child from the given root and collect its output.

    Promises:
    - Pass the argument list directly, with the requested environment values and inherited Git settings removed.
    - Return stdout bytes, with stderr appended when requested, or raise on any exit status other than the expected one.
    """
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    result = subprocess.run(args, cwd=root, env={**env, **(extra_env or {})}, capture_output=True, check=False)
    if result.returncode != expected:
        output = (result.stdout + result.stderr).decode(errors="replace").strip()
        raise RuntimeError(f"{args[0]} exited {result.returncode} (expected {expected}): {output[-4000:]}")
    return result.stdout + result.stderr if include_stderr else result.stdout


def git(root, *args):
    """Run Git in ``root`` with no hooks, no signing and a fixed author; return its output bytes."""
    return run(root, "git", "-c", f"core.hooksPath={os.devnull}", "-c", "core.fsmonitor=false",
                "-c", "user.name=Cairn reference run", "-c", "user.email=reference-run@cairn.invalid",
                "-c", "commit.gpgsign=false", *args)


def _query(*argv):
    """Run a short host query with the graph's child environment and return its text."""
    code, output, _ = process.run_child(list(argv), process.child_env(), Path("/"), {"seconds": 60, "output": 1 << 20})
    if code:
        raise ValueError(f"{argv[0]} failed")
    return output.decode("utf-8", "replace").strip()


def refuse_host():
    """Refuse a host other than the Mac, the one host with the reference model's language environments set up."""
    if sys.platform != "darwin":
        raise ValueError("the reference model runs on the Mac only: no other host has its languages set up")


def modeling_folder(root=ROOT):
    """Resolve the modeling folder used by all reference runs.

    Promises:
    - Use ``reference-runs`` inside the recorded run folder (``folders.run``): from ``CAIRN_FOLDER_RUN`` when the
      graph runs a test, else from the checkout's environment record. There is no default; refuse when neither names it.
    - Require an existing local folder outside the Cairn checkout.
    """
    run = os.environ.get(RUN_ENV)
    if not run:
        entry = graph_paths.session_kernel().read_environment(Path(root)).get(
            "folders", {}).get("run")
        run = entry["value"] if entry and entry["state"] == "settled" else None
    if not run:
        raise ValueError("the run folder is unset: record it with python dev/tools/session.py environment set "
                         "folders run '\"<folder>\"'")
    return launch.host_folder(RUN_ENV, root, str(Path(run) / FOLDER_NAME))


def cairn_revision(source, language, *, full=False):
    """Return the Cairn ``HEAD`` of ``source``, short unless ``full``; refuse a source that is not the Cairn tree."""
    source = Path(source).resolve()
    try:
        top = Path(git(source, "rev-parse", "--show-toplevel").decode().strip()).resolve()
    except (RuntimeError, OSError):
        top = None
    if top != source:
        raise ValueError("this is not the Cairn tree: pass --revision")
    if full:
        return git(source, "rev-parse", "HEAD").decode().strip()
    return git(source, "rev-parse", "--short", "HEAD").decode().strip()


def refuse_uncommitted(source, language):
    """Refuse while the copy or the inputs exported with it have uncommitted changes in the Cairn tree, naming them."""
    changed = git(source, "status", "--porcelain", "--", f"reference-model/{language}", "reference-model/cases",
                  "reference-model/case-reader", "reference-model/SPEC.md").decode().splitlines()
    if changed:
        raise ValueError("the CLI runs committed inputs; commit or discard these changes first: "
                         + ", ".join(line[3:] for line in changed))


# ---------------------------------------------------------------------------
# The run repository
# ---------------------------------------------------------------------------


def _tree(source, revision, language, destination):
    """Write the committed inputs of ``language`` at ``revision`` into ``destination`` in a run repository's layout."""
    shared = ["reference-model/case-reader"] if language in SHARED_READER else []
    archive = git(source, "archive", "--format=tar", revision, "--", f"reference-model/{language}",
                  "reference-model/cases", "reference-model/SPEC.md", *shared)
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as contents:
        contents.extractall(destination, filter="data")
    reference = Path(destination) / "reference-model"
    tree = Path(destination) / "tree"
    shutil.move(reference / language, tree)
    for name in ("cases", "SPEC.md", *(["case-reader"] if shared else [])):
        shutil.move(reference / name, tree / name)
    spec = tree / engine.SPEC
    link = json.loads(spec.read_text(encoding="utf-8")).get("link") if spec.is_file() else None
    if link:
        config = tree / "pyproject.toml"
        config.write_text(_with_setting(config.read_text(encoding="utf-8"), language, "link", link), encoding="utf-8")
    return tree


def _graph_tree(source, revision, destination):
    """Write the graph files of ``revision`` into ``destination`` in a run repository's layout."""
    archive = git(source, "archive", "--format=tar", revision, "--", *GRAPH)
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as contents:
        contents.extractall(destination, filter="data")
    return Path(destination)


def _files(tree):
    return sorted(path.relative_to(tree).as_posix() for path in Path(tree).rglob("*") if path.is_file())


def _exclude(project, *names):
    """List ``names`` (paths below the run repository) in its ``.git/info/exclude``, once each."""
    path = Path(git(project, "rev-parse", "--path-format=absolute", "--git-path", "info/exclude").decode().strip())
    path.parent.mkdir(parents=True, exist_ok=True)
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    have = set(text.splitlines())
    add = [f"/{name.strip('/')}/" for name in names if f"/{name.strip('/')}/" not in have]
    if add:
        path.write_text(text + ("" if not text or text.endswith("\n") else "\n") + "\n".join(add) + "\n", encoding="utf-8")


def _table_value(raw, language, key):
    return tomllib.loads(raw).get("tool", {}).get("test_graph", {}).get("plugins", {}).get(language, {}).get(key)


def _with_setting(raw, language, key, value):
    """Return ``raw`` with ``key = value`` first in its one ``[tool.test_graph.plugins.<language>]`` table."""
    table = f"[tool.test_graph.plugins.{language}]\n"
    before, header, after = raw.partition(table)
    if not header or table in after:
        raise ValueError(f"the reference {language} graph needs one {table.strip()} table")
    if after.startswith(f"{key} = "):
        _, _, after = after.partition("\n")
    elif _table_value(raw, language, key) is not None:
        raise ValueError(f"the reference {language} graph {key} setting was moved")
    return before + header + f"{key} = {json.dumps(value, ensure_ascii=False)}\n" + after


def prepare(source, revision, language, folder):
    """Return ``<folder>/<language>``: export it from committed inputs, or update an existing run repository in place.

    An existing repository keeps its Git history. Its inputs are written from ``revision`` and committed there; it is
    refused only when it holds uncommitted changes. Nothing is deleted from disk.
    """
    source, folder = Path(source).resolve(), Path(folder)
    project = folder / language
    if project.exists():
        return _update(source, revision, language, project)
    work = Path(tempfile.mkdtemp(prefix=f".{language}-new-", dir=folder))
    tree = _tree(source, revision, language, work)
    (work / "profile.yml").write_text("project_name: Groundwater graph verification\nmodules:\n  - test-graph\n",
                                      encoding="utf-8")
    new = work / language
    shutil.move(tree, new)
    git(new, "init", "-q")
    run(source, sys.executable, "-B", "install/scaffold.py", "--allow-dev", "--config", str(work / "profile.yml"),
         "--target", str(new), "--cairn-root", str(source))
    _exclude(new, "out")
    git(new, "add", "--all")
    git(new, "commit", "-qm", f"Install the graph and commit the reference translation from Cairn {revision[:12]}")
    git(new, "config", RECORD, revision)
    os.rename(new, project)
    shutil.rmtree(work)  # the empty working folder this call made
    return project


def _update(source, revision, language, project):
    """Write the committed inputs of ``revision`` into the existing run repository and commit them there."""
    if not (project / ".git").exists():
        raise ValueError(f"{project} exists but is not a Git run repository: move it away")
    _exclude(project, "out")
    old = git(project, "config", "--get", RECORD).decode().strip() if _has_record(project) else ""
    if old == revision:
        return project
    if git(project, "status", "--porcelain").strip():
        raise ValueError(f"{project} has uncommitted changes: commit or discard them, then run again")
    with tempfile.TemporaryDirectory(prefix=f"cairn-{language}-") as work:
        tree = _tree(source, revision, language, work)
        existing_config = project / "pyproject.toml"
        if language == "r" and existing_config.is_file():
            library = _table_value(existing_config.read_text(encoding="utf-8"), "r", "library")
            if library is not None:
                target = tree / "pyproject.toml"
                target.write_text(_with_setting(target.read_text(encoding="utf-8"), "r", "library", library),
                                  encoding="utf-8")
        new = _files(tree)
        tops = {name.split("/")[0] for name in new}
        if old:
            try:
                listing = git(source, "ls-tree", "-r", "--name-only", old, "--", f"reference-model/{language}").decode()
                tops |= {line.split("/")[2] for line in listing.splitlines() if line.count("/") >= 2}
            except RuntimeError:
                pass  # the old revision is not in this checkout: only the new names are managed
        graph = _graph_tree(source, revision, Path(work) / "graph")
        graph_files = _files(graph)
        tracked = git(project, "ls-files", "-z").decode().split("\0")
        for name in tracked:
            if not name:
                continue
            ours = name.split("/")[0] in tops and name not in new
            stale = (name.startswith(("dev/tools/_test_graph/", "dev/tools/_source_analysis/", "dev/tools/_session/"))
                     or re.fullmatch(r"dev/tools/test_graph_[a-z_]+\.py", name)) and name not in graph_files
            if ours or stale:
                git(project, "rm", "-q", "--", name)
        for base, names in ((tree, new), (graph, graph_files)):
            for name in names:
                target = project / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(base / name, target)
        if not (project / "AGENTS.md").exists():
            (project / "AGENTS.md").write_text(f"# Reference run repository for {language}\n", encoding="utf-8")
    git(project, "add", "--all", "--", *sorted(tops), "AGENTS.md", "dev/tools")
    if git(project, "diff", "--cached", "--name-only").strip():
        git(project, "commit", "-qm", f"Reference model inputs from Cairn {revision[:12]}")
    git(project, "config", RECORD, revision)
    return project


def _has_record(project):
    try:
        git(project, "config", "--get", RECORD)
    except RuntimeError:
        return False
    return True


# ---------------------------------------------------------------------------
# The command file
# ---------------------------------------------------------------------------


def _strings(step):
    yield from step["argv"]
    yield from step.get("env", {}).values()
    if "cwd" in step:
        yield step["cwd"]


def _names(text):
    """Return the placeholders in ``text`` as ``(name, argument)`` pairs; refuse a stray brace."""
    if re.search(r"[{}]", _PLACEHOLDER.sub("", text)):
        raise ValueError(f"unbalanced brace in {text!r}")
    return [(match[1], match[2]) for match in _PLACEHOLDER.finditer(text)]


def _step(language, action, step, has_build, phase=None):
    """Check one step; ``phase`` is ``setup`` for a spec's setup step, which may use the network and a program it made."""
    where = f"{language} {action}"
    if isinstance(step, list):
        step = {"argv": step}
    if not isinstance(step, dict) or set(step) - {"argv", "env", "cwd"} or not isinstance(step.get("argv"), list):
        raise ValueError(f"{where}: a step is an argument list or an object with argv, env and cwd")
    argv, env = step["argv"], step.get("env", {})
    if not argv or not all(isinstance(word, str) and word for word in argv) or not isinstance(env, dict):
        raise ValueError(f"{where}: a step needs a non-empty list of argument strings")
    first = re.fullmatch(r"\{([a-z_]+)\}", argv[0])
    made = phase == "setup" and re.fullmatch(r"\{store\}/[A-Za-z0-9._+-]+(/[A-Za-z0-9._+-]+)*", argv[0]) \
        and ".." not in argv[0].split("/")
    if not made and (not first or first[1] not in (*TOOLS, "app") or (first[1] == "app" and phase == "setup")):
        raise ValueError(f"{where}: the first word must be a tool placeholder or {{app}}, not {argv[0]!r}")
    for key, value in env.items():
        if not _ENV_KEY.fullmatch(key) or not isinstance(value, str):
            raise ValueError(f"{where}: {key!r} is not an environment setting")
        if key == "PATH" or key in process.HOST_ENV:
            raise ValueError(f"{where}: the step may not set {key}; the graph's child environment owns it")
    cwd = step.get("cwd")
    if cwd is not None and (not isinstance(cwd, str) or Path(cwd).is_absolute() or ".." in Path(cwd).parts):
        raise ValueError(f"{where}: cwd must stay inside the run repository")
    for word in argv:
        for name, argument in _names(word):
            if name not in (*TOOLS, *LISTS, *VALUES) or (name == "files") != (argument is not None):
                raise ValueError(f"{where}: unknown placeholder {{{name}}} in {word!r}")
            if name in LISTS and word != "{%s%s}" % (name, f":{argument}" if argument is not None else ""):
                raise ValueError(f"{where}: {{{name}}} expands to several arguments and must stand alone")
            if name == "files" and (argument.count(":") != 1 or "/" in argument.split(":")[1]
                                    or ".." in Path(argument.split(":")[0]).parts
                                    or Path(argument.split(":")[0]).is_absolute()):
                raise ValueError(f"{where}: {word!r} is not {{files:<folder>:<pattern>}}")
            if name == "app" and (not has_build or phase == "setup"):
                raise ValueError(f"{where}: {{app}} needs a language with a compile list and is not a setup word")
    for word in (*env.values(), *([cwd] if cwd else [])):
        for name, argument in _names(word):
            if name not in (*TOOLS, *VALUES) or (name == "app" and not has_build):
                raise ValueError(f"{where}: unknown placeholder {{{name}}} in {word!r}")
    if phase != "setup" and language == "rust" and (env.get("CARGO_NET_OFFLINE") != "true" or env.get("RUSTC") != "{rustc}"):
        raise ValueError(f"{where}: every Rust step sets RUSTC={{rustc}} and CARGO_NET_OFFLINE=true")
    if phase != "setup" and argv[0] == "{julia}" and env.get("JULIA_PKG_OFFLINE") != "true":
        raise ValueError(f"{where}: every Julia step outside setup sets JULIA_PKG_OFFLINE=true")
    return {"argv": argv, "env": env, **({"cwd": cwd} if cwd else {})}


def check_commands(commands, compiled=()):
    """Check the command file's form: known languages and actions, steps, first words, placeholders; return it.

    ``compiled`` names the languages whose ``build.json`` has a compile list, the only ones that may use ``{app}``.
    """
    if not isinstance(commands, dict) or set(commands) - set(LANGUAGES):
        raise ValueError("commands.json holds one object per known language")
    for language, actions in commands.items():
        if not isinstance(actions, dict) or set(actions) - {*ACTIONS, PROFILE}:
            raise ValueError(f"{language}: the actions are {', '.join(ACTIONS)}, and {PROFILE} for benchmark --profile")
        if "build" in actions:
            raise ValueError(f"{language}: the build is in {language}/build.json, not in commands.json")
        for action, steps in actions.items():
            if not isinstance(steps, list) or not steps:
                raise ValueError(f"{language} {action}: needs a non-empty list of steps")
            actions[action] = [_step(language, action, step, language in compiled) for step in steps]
    return commands


def _compiled(reference=HERE):
    """Return the languages whose ``build.json`` holds a compile list (read before the spec is checked in full)."""
    found = []
    for language in LANGUAGES:
        try:
            if json.loads((reference / language / engine.SPEC).read_text(encoding="utf-8")).get("compile"):
                found.append(language)
        except (OSError, ValueError, AttributeError):
            pass
    return tuple(found)


def load_commands(path=COMMANDS):
    """Read and check the command file.

    Promises:
    - Use the adjacent build specs to validate the actions and return their checked command steps.
    """
    path = Path(path)
    return check_commands(json.loads(path.read_text(encoding="utf-8")), _compiled(path.parent))


def load_spec(language, tree):
    """Read and check ``<tree>/build.json`` for ``language``: its setup and compile steps use the same step rules."""
    return engine.load_spec(tree, provides=PROVIDES, check_step=lambda step, phase: _step(
        language, "build" if phase == "compile" else "setup", step, True, "setup" if phase == "setup" else None))


def _private_r_directory(folder):
    info = folder.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700:
        raise ValueError("the R test library must be a plain owner-only folder")


def _r_test_library(project, store, temp_parent):
    parent = r_runner.library_folder(project, str(temp_parent))
    parent_info = parent.stat()
    if (parent_info.st_uid not in (0, os.getuid())
            or parent_info.st_mode & 0o022 and not parent_info.st_mode & stat.S_ISVTX):
        raise ValueError("the temporary parent for the R test library is not private or sticky")
    project_id = hashlib.sha256(os.fsencode(project)).hexdigest()[:24]
    cache = parent / f"cairn-reference-r-{os.getuid()}-{project_id}"
    cache.mkdir(mode=0o700, exist_ok=True)
    _private_r_directory(cache)
    spec = load_spec("r", project)
    library = cache / engine.stamp_value(spec)
    if not library.exists() and not library.is_symlink():
        pins = launch.read_places((project / "packages.csv").read_bytes())
        with tempfile.TemporaryDirectory(prefix="staging-", dir=cache) as scratch:
            staged = Path(scratch) / "packages"
            staged.mkdir(mode=0o700)
            for name, place in pins.items():
                if place != "host":
                    continue
                if not _R_PACKAGE.fullmatch(name):
                    raise ValueError("packages.csv has an invalid R package name")
                package = store / name
                if package.is_symlink() or not package.is_dir():
                    raise ValueError(f"the built R library has no plain package directory for {name}")
                for path in package.rglob("*"):
                    if not (stat.S_ISDIR(mode := path.lstat().st_mode) or stat.S_ISREG(mode)):
                        raise ValueError(f"the built R package {name} contains a linked or non-regular file")
                shutil.copytree(package, staged / name)
            try:
                staged.rename(library)
            except OSError:
                if not library.exists():
                    raise
    _private_r_directory(library)
    return r_runner.library_folder(project, str(library))


def configure_r_test_library(project, store, *, temp_parent=None):
    """Set the generated R graph's library from the installed packages in ``store``.

    Promises:
    - Copy the host packages named in ``packages.csv`` to a private temporary library outside home.
    - Reuse the library for the same generated project and build inputs.
    - Commit the library setting only in the generated repository's ``pyproject.toml``.
    """
    if store is None:
        raise ValueError("the reference R test needs the package folder from its build")
    project = Path(project).resolve(strict=True)
    store = Path(store)
    if store.is_symlink() or not store.is_dir():
        raise ValueError("the reference R test needs a plain package folder")
    tracked = launch.head_tracked(project)
    config, raw = launch.committed_file(project, tracked, "pyproject.toml")
    library = _r_test_library(project, store, Path(temp_parent or tempfile.gettempdir()))
    configured = _with_setting(raw.decode("utf-8"), "r", "library", str(library)).encode("utf-8")
    if configured != raw:
        graph_paths.file_service().write_replacing(
            config, configured, before_replace=lambda: launch.committed_file(project, tracked, "pyproject.toml"))
        git(project, "commit", "-qm", "Configure the reference R test library", "--", "pyproject.toml")


# ---------------------------------------------------------------------------
# Placeholders
# ---------------------------------------------------------------------------


class Values:
    """The values of the placeholders for one run repository, found only when a step names them."""

    def __init__(self, project, language, *, folder, source, root, out, case, revision, hardware, spec=None):
        self.project, self.language, self.folder = Path(project), language, Path(folder)
        self.spec, self.setting_up = spec, False  # ``{python}`` is the host's own while a setup step runs
        self.source, self.root = Path(source), Path(root)
        self.out, self.case_name, self._revision, self._hardware = Path(out), case, revision, hardware
        self._cache = {}

    def get(self, name, argument=None):
        """Return the string (or, for the flag and file lists, the list of strings) for placeholder ``name``."""
        key = (name, argument, self.setting_up)
        if key not in self._cache:
            self._cache[key] = self._find(name, argument)
        return self._cache[key]

    def _find(self, name, argument):
        root, project = self.root, self.project
        if name == "python":
            return self._python()
        if name in ("cc", "cxx", "fc"):
            env, default, _ = build._TOOL_HOSTS[name]
            return launch.toolchain(env, default or build._clang, ["--version"], root=root)["path"]
        if name in ("java", "javac"):
            return build._jdk(root)[name]["path"]
        if name in _ROW_TOOLS:
            row = interpreted.rows()[_ROW_TOOLS[name]]
            return launch.toolchain(row.env, row.default, row.probe, root=root, plain=row.plain, check=row.check)["path"]
        if name == "rustc":
            return launch.toolchain(*rust.RUSTC, root=root)["path"]
        if name == "sdk":
            return build._sdk()["path"]
        if name in ("cflags", "cxxflags", "fflags"):
            role = {"cflags": "cc", "cxxflags": "cxx", "fflags": "fc"}[name]
            return [*build._driver_flags(role, self.get(role)), *build._FLAGS[role]]  # clang's C++ mode, as the graph adds it
        if name == "link":
            if self.spec is None:
                raise ValueError(f"{self.language} has no build.json to provide {{link}}")
            return list(self.spec.link)
        if name == "gson":
            if self.spec is None:
                raise ValueError(f"{self.language} has no build.json to provide {{gson}}")
            return engine.provide(self.spec, self.language, self.folder, "gson")
        if name == "out":
            return str(self.out)
        if name == "app":
            return str(self.out / "groundwater")
        if name == "cases":
            return str(project / "cases")
        if name == "case_reader":
            return str(project / "case-reader")
        if name == "case":
            return str(project / "cases" / self.case_name)
        if name == "store":
            store = engine.store_if_present(self.folder, self.language)
            if store is None:
                raise ValueError(f"the {self.language} package folder does not exist yet: run the {self.language} build first")
            return str(store)
        if name == "revision":
            return self._revision or cairn_revision(self.source, self.language)
        if name == "hardware":
            return self._hardware or _query("/usr/sbin/sysctl", "-n", "machdep.cpu.brand_string")
        if name == "os":
            return f"{_query('/usr/bin/sw_vers', '-productName')} {_query('/usr/bin/sw_vers', '-productVersion')}"
        if name == "files":
            folder, pattern = argument.split(":")
            tracked = git(project, "ls-files", "-z", "--", folder).decode().split("\0")
            found = sorted(name for name in tracked if name and fnmatch.fnmatchcase(Path(name).name, pattern))
            if not found:
                raise ValueError(f"{{files:{argument}}} matches no tracked file in {project}")
            return found
        raise ValueError(f"unknown placeholder {{{name}}}")

    def _python(self):
        """Return the host's own Python while a setup step runs, else the interpreter the Python build provides."""
        if self.setting_up:
            return launch.toolchain("CAIRN_PYTHON", lambda: getattr(sys, "_base_executable", sys.executable),
                                    ["--version"], root=self.root)["path"]
        return engine.provide(load_spec("python", HERE / "python"), "python", self.folder, "python")

    def expand(self, word):
        """Return the arguments ``word`` stands for: one string, or the list a flag or file placeholder gives."""
        names = _names(word)
        if len(names) == 1 and word == _PLACEHOLDER.search(word)[0] and names[0][0] in LISTS:
            return list(self.get(*names[0]))
        return [_PLACEHOLDER.sub(lambda match: self.get(match[1], match[2]), word)]


# ---------------------------------------------------------------------------
# Actions
# ---------------------------------------------------------------------------


def _out_folder(project, out):
    project = project.resolve()
    folder = Path(out).resolve() if out else project / "out"
    if folder == project or not folder.is_relative_to(project) or ".git" in folder.relative_to(project).parts:
        raise ValueError(f"--out must be a folder inside the run repository {project}")
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _execute(steps, values, project, log, stream, extra=(), passthrough=None):
    for step in steps:
        argv = [word for item in step["argv"] for word in values.expand(item)] + list(extra)
        env = {key: "".join(values.expand(value)) for key, value in step.get("env", {}).items()}
        env = process.child_env({**(passthrough or {}), **env})
        cwd = project / values.expand(step["cwd"])[0] if step.get("cwd") else project
        print("+ " + " ".join(argv), file=log, flush=True)
        try:
            code, _, _ = process.run_child(argv, env, cwd, LIMITS, echo=stream)
        except ValueError as error:
            raise ValueError(f"{Path(argv[0]).name}: {error}") from error
        if code:
            raise ValueError(f"{Path(argv[0]).name} exited {code}: the action stops here")


def run_action(commands, language, action, *, folder, source=ROOT, root=ROOT, revision=None, hardware=None,
               out=None, case="demo.json", approved=None, new_environment=False, profile=False, log=None, stream=None,
               fetch=None, prepared=False):
    """Run an ordinary action for a language in its run repository below ``folder``.

    Promises:
    - Use the committed inputs from the supplied source checkout when exporting or refreshing a run repository.
    - With ``prepared``, use the existing copy as supplied and leave its tracked inputs alone.
    - Keep output inside the run repository and stop at the first failing step.
    """
    log = log or sys.stderr
    stream = stream or sys.stdout.buffer
    refuse_host()
    if language not in LANGUAGES or action not in ACTIONS:
        raise ValueError(f"unknown language or action: {language} {action}")
    if (approved is not None or new_environment) and action != "test":
        raise ValueError("--maintainer-approved and --new-environment apply to test only")
    if profile and action != "benchmark":
        raise ValueError("--profile applies to benchmark only")
    if not _CASE.fullmatch(case) or ".." in Path(case).parts:
        raise ValueError(f"{case!r} is not a case file name below cases/")
    if revision is not None and not _REVISION.fullmatch(revision):
        raise ValueError(f"{revision!r} is not a revision label")
    steps = commands.get(language, {}).get(action)
    if profile and commands.get(language, {}).get(PROFILE):
        steps = commands[language][PROFILE]
    elif profile:
        print(f"{language}: no built-in profiler; the benchmark's phase timings are its report", file=log)
    if action != "build" and not steps:
        raise ValueError(f"{language} has no {action} entry in commands.json")
    folder = Path(folder)
    project = folder / language
    if not prepared:
        try:
            head = cairn_revision(source, language, full=True)
        except ValueError:
            head = ""
        if head:
            refuse_uncommitted(source, language)
            project = prepare(source, head, language, folder)
    if not project.is_dir():
        raise ValueError(f"{project} is missing and this is not the Cairn tree: export it from Cairn first")
    folder_out = _out_folder(project, out)
    _exclude(project, "out", *([folder_out.relative_to(project.resolve()).as_posix()] if out else []))
    if case != "demo.json" and not (project / "cases" / case).is_file():
        raise ValueError(f"cases/{case} is not in {project}")
    spec = load_spec(language, project)
    values = Values(project, language, folder=folder, source=source, root=root, out=folder_out, case=case,
                    revision=revision, hardware=hardware, spec=spec)

    def run_steps(listed, phase):
        values.setting_up = phase == "setup"
        try:
            _execute(listed, values, project, log, stream)
        finally:
            values.setting_up = False

    mark = folder_out / ".built"
    built = git(project, "rev-parse", "HEAD").decode().strip()
    fresh = action != "build" and mark.is_file() and mark.read_text(encoding="utf-8") == built
    if action == "build" and not spec.data:
        print(f"{language}: nothing to build", file=log)
    package_store = engine.build(spec, language, folder, run_steps, compile=not fresh, fetch=fetch)
    if spec.compile and not fresh:
        mark.write_text(built, encoding="utf-8")
    if action == "build":
        return
    if language == "r" and action == "test":
        configure_r_test_library(project, package_store)
    extra = (["--maintainer-approved", str(approved)] if approved is not None else []) + \
        (["--new-environment"] if new_environment else [])
    passthrough = {key: value for key, value in os.environ.items() if key.startswith("CAIRN_")} if action == "test" else None
    _execute(steps, values, project, log, stream, extra=extra if action == "test" else (), passthrough=passthrough)


# ---------------------------------------------------------------------------
# Disposable verification
# ---------------------------------------------------------------------------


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


def _test_graph(project, *args, expected=0):
    script = project / "dev/tools/test_graph.py"
    return run(project, sys.executable, "-B", str(script), *args, expected=expected, include_stderr=expected != 0,
               extra_env={"PY_COLORS": "0"}).decode()


def _check_states(project, expected):
    source = """\
import json
from pathlib import Path
from dev.tools._test_graph.core import config as graph_config, status, store, trees

root = Path.cwd()
config = graph_config.load_config(root / "dev/tools")
board = store.read_board(store.find_store(root), config=config)
tree, ids = trees.read_worktree(root, config)
report = status.board_report(board, tree, ids, config=config)
print(json.dumps({path: {"state": info["state"], "record": info["record"]}
                  for path, info in report["files"].items()}))
"""
    states = json.loads(run(project, sys.executable, "-B", "-c", source))
    for path, required in expected.items():
        actual = states.get(path, {}).get("state", "missing from the report")
        if actual != required:
            raise AssertionError(f"expected {path} to be {required}, got {actual}")
    return {path: states[path]["record"] for path in expected}


def _commit_edit(project, name, old, new, message):
    path = project / name
    text = path.read_text(encoding="utf-8")
    if text.count(old) != 1:
        raise AssertionError(f"the edit site {old!r} is not unique in {name}")
    path.write_text(text.replace(old, new), encoding="utf-8")
    git(project, "add", "--", name)
    git(project, "commit", "-qm", message)
    return git(project, "rev-parse", "HEAD").decode().strip()


def _check_native_fault(project, language, name, case, commit):
    # Read the accepted report before it loses the distinction between reported and missing outcomes.
    source = """\
from pathlib import Path
import runpy
import sys

tools = Path.cwd() / "dev/tools"
sys.path.insert(0, str(tools))
from _test_graph.languages.launch import validate_report

language, name, case, commit = sys.argv[1:]
validator = validate_report.__code__
reported = False

def observe(frame, event, evidence):
    global reported
    if event != "return" or frame.f_code is not validator or not evidence or evidence["backend"] != language:
        return
    report = frame.f_locals["report"]
    if report["commit"] == commit and any(row["file"] == name and row["case"] == case and row["outcome"] == "failed"
                                          for row in report["rows"]):
        reported = True

script = str(tools / "test_graph.py")
sys.argv = [script, "run", "--files", name]
sys.setprofile(observe)
try:
    runpy.run_path(script, run_name="__main__")
finally:
    sys.setprofile(None)
    if reported:
        print(f"reference fault evidence: {commit} {name}::{case}")
"""
    output = run(project, sys.executable, "-B", "-c", source, language, name, case, commit, expected=1).decode()
    if f"reference fault evidence: {commit} {name}::{case}" not in output.splitlines():
        raise AssertionError(f"{name}::{case} reported no native test failure at fault commit {commit}")


def _check_breaks(project, language, probe):
    name, edits = _BREAKS[language]
    affected = probe["affected"]
    original = (project / name).read_bytes()
    for case, (old, new) in zip(("series", "recharge"), edits, strict=True):
        commit = _commit_edit(project, name, old, new, f"Break the solver: {new.strip()[:40]}")
        try:
            if language in SHARED_READER or language == "java":
                _check_native_fault(project, language, affected, case, commit)
            else:
                output = _test_graph(project, "run", "--files", affected, expected=1)
                if language == "python" and not any(line.startswith(f"FAILED {affected}::") for line in output.splitlines()):
                    # Pytest reports fixture setup, teardown and collection errors separately from test failures.
                    raise AssertionError(f"{affected} reported no failed Python test at fault commit {commit}")
            record = _check_states(project, {affected: "failed"})[affected]
            if record["commit"] != commit:
                raise AssertionError(f"{affected} has no failing result at fault commit {commit}")
        finally:
            git(project, "revert", "--no-edit", commit)
            if (project / name).read_bytes() != original:
                raise AssertionError(f"the fault revert did not restore {name}")


def _check_skips(project, language, probe):
    name = probe["unaffected"]
    (old, new), case, kind, where = _SKIPS[language]
    skip_commit = _commit_edit(project, name, old, new, "Plant a skip")
    _check_states(project, {name: "stale"})

    def check_selected(count):
        output = _test_graph(project, "run", "--preview", "--files", name)
        lines = output.splitlines()
        planned = any(line.startswith(f"preview: {count} initial test file(s) of ") for line in lines)
        named = any(line.startswith(f"    {name}  ") for line in lines)
        if not planned or named != bool(count):
            raise AssertionError(f"{language}: expected {count} launches of {name}, got {output!r}")

    # Keep the file stale for every preview so result reuse cannot hide host selection.
    check_selected(1)  # A plain case skip leaves its file in the graph.
    for host, count in ((os.name, 1), ("nt" if os.name == "posix" else "posix", 0)):
        if language == "python":
            line = "# SPDX-License-Identifier: MIT\n"
            edit = (line, f"{line}# Test host: {host}\n")
        else:
            marker = {"julia": "#", "r": "#", "fortran": "!", "matlab": "%"}.get(language, "//")
            line = f"{marker} Guards:\n"
            edit = (line, f"{marker} Test host: {host}\n\n{line}")
        commit = _commit_edit(project, name, *edit, f"Mark the file for {host}")
        check_selected(count)
        git(project, "revert", "--no-edit", commit)

    commit = git(project, "rev-parse", "HEAD").decode().strip()
    _test_graph(project, "run", "--files", name)
    record = _check_states(project, {name: "green"})[name]
    skips = record.get("skips", {})
    saved = skips.get(f"{name}::{case}")
    if (record["commit"] != commit or saved is None or saved["outcome"] != kind or saved["reason"] != "planted skip"
            or (saved["source"] or {}).get("kind") != where):
        raise AssertionError(f"{language}: the planted skip was saved as {skips}")
    git(project, "revert", "--no-edit", skip_commit)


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




_TABLES = {
    "heads.csv": ("step,time_day,x_m,head_m", (0, 1e-12, 1e-12, 1e-9)),
    "budget.csv": ("step,time_day,left_in_m2_day,right_in_m2_day,recharge_m2_day,well_out_m2_day,storage_m2_day,residual_m2_day",
                   (0, 1e-12, *([1e-8] * 6))),
}


def _rows(path, header, width):
    first, _, body = path.read_text(encoding="utf-8").partition("\n")
    if first != header or not body:
        raise AssertionError(f"{path}: the expected header or data rows are missing")
    rows = []
    for number, line in enumerate(body.splitlines(), 2):
        cells = line.split(",")
        if len(cells) != width:
            raise AssertionError(f"{path}:{number}: wanted {width} cells, got {len(cells)}")
        values = tuple(float(cell) for cell in cells)
        if not all(map(isfinite, values)) or not values[0].is_integer():
            raise AssertionError(f"{path}:{number}: output needs finite numbers and an integer step")
        rows.append(values)
    return rows


def _check_tables(source, folder, project, language):
    reference = source / "reference-model"
    commands = load_commands(reference / "commands.json")
    fetch = None
    if language == "java":
        setting = os.environ.get("CAIRN_GSON")
        if not setting:
            raise ValueError("Java verification needs the pinned Gson file in CAIRN_GSON")

        def fetch(_url):
            return Path(setting).read_bytes()  # The build engine checks the bytes against the committed hash.

    for name in ("demo.json", "verification/mixed-pump.json"):
        mine = project / f"out-{Path(name).stem}"
        theirs = folder / f"python-{Path(name).stem}"
        run_action(commands, language, "run", folder=folder, source=source, root=source, out=mine, case=name,
                   log=io.StringIO(), stream=io.BytesIO(), prepared=True, fetch=fetch)
        run(source, sys.executable, "-B", "-m", "groundwater", "run", str(reference / "cases" / name), str(theirs),
            extra_env={"PYTHONPATH": str(reference / "python/src")})
        for table, (header, limits) in _TABLES.items():
            a = _rows(mine / table, header, len(limits))
            b = _rows(theirs / table, header, len(limits))
            if len(a) != len(b):
                raise AssertionError(f"{language} {name} {table}: the row count differs from the Python copy")
            for row_a, row_b in zip(a, b):
                if any(abs(value - ref) > limit for value, ref, limit in zip(row_a, row_b, limits)):
                    raise AssertionError(f"{language} {name} {table}: {row_a} differs from the Python copy {row_b}")


def verify(source, language, *, revision, r_library=None):
    """Verify a translation from the supplied checkout and captured Git commit.

    Promises:
    - Install and run in a fresh temporary repository using the committed source, installer and templates.
    - Require recorded passes, exact case selection and reuse, saved skip evidence, host selection and detection of
      both planted faults. For compiled translations require reported failures of the series and recharge cases.
    - Check R, Julia and Rust package evidence and compare compiled outputs with Python.
    - Leave existing run repositories alone, including when a check fails.
    """
    with tempfile.TemporaryDirectory(prefix=f"cairn-reference-{language}-") as directory:
        folder = Path(directory).resolve()
        snapshot = folder / "source"
        snapshot.mkdir()
        git(snapshot, "init", "-q")
        git(snapshot, "fetch", "--quiet", "--no-tags", "--depth=1", str(source), revision)
        git(snapshot, "checkout", "--quiet", "--detach", revision)
        project = prepare(snapshot, revision, language, folder)
        if language == "r":
            if r_library is None:
                row = r_runner.ROW
                program = launch.toolchain(row.env, row.default, row.probe, root=project)
                _, _, r_library = program["output"].splitlines()
            configure_r_test_library(project, r_library, temp_parent=folder)
        config = tomllib.loads((project / "pyproject.toml").read_text(encoding="utf-8"))
        probe = config["tool"]["cairn_reference"]
        affected = probe["affected"]
        current = dict.fromkeys((probe["canary"], affected, probe["unaffected"]), "green")
        _test_graph(project, "run", "--files", *current)
        baseline = _check_states(project, current)
        commit = git(project, "rev-parse", "HEAD").decode().strip()
        if any(record["commit"] != commit for record in baseline.values()):
            raise AssertionError(f"{language}: the named passes were not all recorded at {commit}")

        case = project / probe["case"]
        original = case.read_bytes()
        data = json.loads(original)
        data["initial_head_m"] += 0.125
        case.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        git(project, "add", "--", probe["case"])
        git(project, "commit", "-qm", "Change one tracked groundwater input")
        selected = _test_graph(project, "select", "HEAD^", "HEAD").splitlines()
        if selected != [affected]:
            raise AssertionError(f"expected just {affected}, got {selected}")
        _check_states(project, {**current, affected: "stale"})

        git(project, "revert", "--no-edit", "HEAD")
        if case.read_bytes() != original or _check_states(project, current) != baseline:
            raise AssertionError("the case revert did not restore the fixture and its saved passes")
        if language == "julia":
            _check_julia_manifest(project)
        if language == "r":
            _check_r_packages(project)
        if language == "rust":
            _check_rust_crates(project)
        if language in SHARED_READER or language == "java":
            _check_tables(snapshot, folder, project, language)
        _check_breaks(project, language, probe)
        _check_skips(project, language, probe)
        print(f"{language}: {len(current)} recorded files, case selection and reuse passed at {revision}")


def main(argv=None, *, commands=None, folder=None, source=ROOT, log=None, stream=None):
    """Dispatch one ordinary action or verify the requested committed translations.

    Promises:
    - Verify one or more named translations, or all languages, without resolving a persistent modeling folder.
    - Refuse unknown translations and uncommitted verification inputs before exporting any copy.
    - Return a nonzero exit status if an action fails.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("words", nargs="+", metavar="LANGUAGE_OR_ACTION",
                        help=f"language ({', '.join(LANGUAGES)}) and action ({', '.join((*ACTIONS, 'verify'))}); "
                             "verify accepts multiple languages; --all takes the action only")
    parser.add_argument("--all", action="store_true", help="run the action for every language; report each; exit 1 if any failed")
    parser.add_argument("--revision", help="label for a benchmark; required outside the Cairn tree")
    parser.add_argument("--hardware", help="label for a benchmark (default: this Mac's CPU name)")
    parser.add_argument("--out", help="output folder inside the run repository (default: <run repository>/out)")
    parser.add_argument("--case", default="demo.json", help="case file below cases/ for run and plot")
    parser.add_argument("--maintainer-approved", type=int, metavar="N", help="pass the approved test-file count to the graph (test only)")
    parser.add_argument("--new-environment", action="store_true", help="tell the graph the changed environment is intended (test only)")
    parser.add_argument("--profile", action="store_true",
                        help="run the benchmark under the language's built-in profiler; save the report in the output folder")
    parser.add_argument("--r-library", type=Path, help="prebuilt R package folder when R's own library lacks the pins (verify only)")
    arguments = parser.parse_args(argv)
    log, stream = log or sys.stderr, stream or sys.stdout.buffer
    words = arguments.words
    action = words[-1]
    verifying = action == "verify"
    count_ok = len(words) == 1 if arguments.all else (len(words) >= 2 if verifying else len(words) == 2)
    if not count_ok:
        parser.error("give LANGUAGE ACTION, LANGUAGE [LANGUAGE ...] verify, or --all ACTION")
    if arguments.all and (arguments.out or arguments.maintainer_approved is not None or arguments.new_environment):
        parser.error("--all takes no --out, --maintainer-approved or --new-environment: each language has its own")
    languages = LANGUAGES if arguments.all else tuple(dict.fromkeys(words[:-1]))
    if verifying:
        for language in languages:
            if language not in LANGUAGES:
                parser.error(f"unknown reference translation {language!r}")
        if (arguments.revision or arguments.hardware or arguments.out or arguments.case != "demo.json"
                or arguments.maintainer_approved is not None or arguments.new_environment or arguments.profile):
            parser.error("verify accepts only languages, --all and --r-library")
    elif arguments.r_library is not None:
        parser.error("--r-library applies to verify only")
    try:
        refuse_host()
        if verifying:
            source = Path(source).resolve()
            revision = cairn_revision(source, languages[0], full=True)
            inputs = dict.fromkeys(("install", "templates", "CITATION.cff", "reference-model/reference_cli.py",
                                    "reference-model/commands.json", "reference-model/build_engine.py",
                                    "reference-model/cases", "reference-model/SPEC.md", "reference-model/case-reader",
                                    "reference-model/python", *(f"reference-model/{name}" for name in languages), *GRAPH))
            changed = git(source, "status", "--porcelain", "--untracked-files=all", "--", *inputs).decode().splitlines()
            if changed:
                raise ValueError("verify runs committed inputs; commit or discard these changes first: "
                                 + ", ".join(line[3:] for line in changed))
        else:
            commands = commands if commands is not None else load_commands()
            folder = Path(folder) if folder else modeling_folder()
    except (ValueError, RuntimeError, OSError) as error:
        print(f"refused: {error}", file=log)
        return 2
    results = {}
    for language in languages:
        try:
            if verifying:
                verify(source, language, revision=revision, r_library=arguments.r_library)
            else:
                run_action(commands, language, action, folder=folder, source=source, revision=arguments.revision,
                           hardware=arguments.hardware, out=arguments.out, case=arguments.case,
                           approved=arguments.maintainer_approved, new_environment=arguments.new_environment,
                           profile=arguments.profile, log=log, stream=stream)
            results[language] = "ok"
        except (ValueError, RuntimeError, OSError, AssertionError, KeyError) as error:
            results[language] = f"FAILED: {error}"
            print(f"{language} {action}: {error}", file=log)
    if arguments.all:
        for language, result in results.items():
            print(f"{language:11s} {action}: {result}", file=log)
    return 0 if all(result == "ok" for result in results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
