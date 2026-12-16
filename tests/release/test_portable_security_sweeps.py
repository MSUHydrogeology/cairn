"""Behavioural tests for the ``portable-security-sweeps`` module.

Deliberately a **new** file with **no module-level ``pytestmark``**: a
module-level skip marker would register every node here as skipped-by-default,
which is the defect ``profile-parse-fail-open`` measured elsewhere in this
suite.  Every node below runs unconditionally.

Covers the install / manifest / group / collision matrix, the
strict-policy matrix, and the version-mode classification matrix.

Guards:
- templates/modules/team-gated/security.py::main
- templates/modules/team-gated/_security/core/__init__.py::dispatch
- install._scaffold.upgrade._is_project_sweep_policy
- dev/release/gitleaks-version-support.md
- templates/modules/team-gated/_security/sweep/*.py
- templates/modules/team-gated/portable_security_policy.json
- dev/tools/_security/sweep/*.py
- dev/.cairn/portable_security_policy.json
- dev/.cairn/cairn-lock.yml
- dev/modules/security.md
- install._scaffold.config._MODULE_MAPPINGS
- install._scaffold.config._MODULE_REQUIRED_TOKENS
- install._scaffold.install.install_manifest
- install._scaffold.upgrade._cmd_adopt_module
- install._scaffold.upgrade.cmd_upgrade

Whole-file guard reasons:
dev/release/gitleaks-version-support.md — document
templates/modules/team-gated/_security/sweep/*.py — program
templates/modules/team-gated/portable_security_policy.json — copy
dev/tools/_security/sweep/*.py — copy
dev/.cairn/portable_security_policy.json — copy
dev/.cairn/cairn-lock.yml — document
dev/modules/security.md — document
"""
from __future__ import annotations

import base64
import functools
import hashlib
import json
import os
import re
import runpy
import shutil
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

import pytest

import install.scaffold as s  # noqa: E402
from install._scaffold.config import (  # noqa: E402
    _MODULE_REQUIRED_TOKENS,
)
from install._scaffold.lockfile import read_lockfile  # noqa: E402

from tests._repo_root import repository_root
from tests._windows_programs import (
    SYSTEM_ENV as _SYSTEM_ENV, make_symlink, place_program, program_name,
)

CAIRN_ROOT = repository_root(Path(__file__))
MODULE = "security"

RUNNER_SRC = CAIRN_ROOT / "templates/modules/team-gated/_security/sweep/__init__.py"
POLICY_SRC = CAIRN_ROOT / "templates/modules/team-gated/portable_security_policy.json"

SWEEP_FILES = (
    "__init__.py", "policy.py", "workspace.py", "git.py", "results.py", "compatibility.py",
)

#: The ``(src, dst, verbatim)`` triples the registration must carry --
#: typed here, in the test, so the pin has an oracle the registry does not
#: supply.
EXPECTED_GROUP = (
    ("team-gated/security.md", "dev/modules/security.md", False),
    *((f"team-gated/_security/sweep/{name}", f"dev/tools/_security/sweep/{name}", True)
      for name in SWEEP_FILES),
    ("team-gated/portable_security_policy.json",
     "dev/.cairn/portable_security_policy.json", True),
)


# --- helpers -----------------------------------------------------------------

def load_runner(path: Path | None = None):
    """Load the command through the launcher and its checked package loader."""
    launcher = path or CAIRN_ROOT / "templates/modules/team-gated/security.py"
    core, verified, records, startup = runpy.run_path(str(launcher))["_startup"]("sweep")
    return core.load_command("sweep", launcher.parent, core.__cairn_startup_api__,
                             verified, records, startup)


_ADMISSIONS_BLOCK_RE = re.compile(
    r"(# CAIRN-ADMISSIONS-BEGIN[^\n]*\n).*?(# CAIRN-ADMISSIONS-END)",
    re.DOTALL,
)


@functools.lru_cache(maxsize=None)
def _runner_platform_key() -> tuple[str, str]:
    """The ``(system, machine)`` pair the runner reads for its admission key.

    On Windows ``platform.machine()`` asks WMI and only if that call fails falls
    back to ``PROCESSOR_ARCHITECTURE``, which an x64 Python on an ARM64 host sets
    to ``AMD64``. Python keeps the first answer for the life of the process, so one
    failed WMI call leaves the pytest process on ``amd64`` while the runner, a
    fresh process, still answers ``arm64`` and finds no admission. This asks in a
    fresh process with the system folders the runner is given, so the key a test
    records is the key the runner looks up. Elsewhere ``platform.machine()`` is
    the same in every process."""
    import platform  # noqa: PLC0415
    if os.name != "nt":
        return (platform.system().lower(), platform.machine().lower())
    code = ("import platform; "
            "print(platform.system().lower(), platform.machine().lower(), sep='\\n')")
    done = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, timeout=120,
        check=True, env={**_SYSTEM_ENV, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    system, machine = (done.stdout.splitlines() + ["", ""])[:2]
    return (system, machine)


def platform_triple(version: str) -> tuple[str, str, str]:
    return (version, *_runner_platform_key())


def runner_copy(tmp_path: Path, admissions: dict | None = None) -> Path:
    """A copy of the shipped runner in *tmp_path*, optionally with the
    admitted-artifact block replaced.

    Editing that block **is** the admission path -- it is a reviewed source
    change by construction, which is why a test that needs an admitted version
    edits a copy of the source rather than reaching a policy, an environment
    variable or a flag.  The shipped file is never touched; a node below
    asserts that."""
    text = RUNNER_SRC.with_name("policy.py").read_text(encoding="utf-8")
    assert len(_ADMISSIONS_BLOCK_RE.findall(text)) == 1
    if admissions:
        entries = ", ".join(
            f'({k[0]!r}, {k[1]!r}, {k[2]!r}): Admission({v[0]!r}, {v[1]!r})'
            for k, v in admissions.items()
        )
        body = (
            "_ADMITTED_ARTIFACTS: dict[tuple[str, str, str], Admission] = "
            "{%s}\n" % entries
        )
    else:
        body = "_ADMITTED_ARTIFACTS: dict[tuple[str, str, str], Admission] = {}\n"
    text = _ADMISSIONS_BLOCK_RE.sub(rf"\g<1>{body}\g<2>", text, count=1)
    # The runner finds its root through tool_startup.py, which accepts only a known
    # place: a dev/tools folder under a root that holds AGENTS.md.
    dest_dir = tmp_path / "dev" / "tools"
    dest_dir.mkdir(parents=True, exist_ok=True)
    (tmp_path / "AGENTS.md").write_text("", encoding="utf-8")
    (dest_dir / "tool_startup.py").write_bytes(
        (CAIRN_ROOT / "dev" / "tools" / "tool_startup.py").read_bytes()
    )
    dest = dest_dir / "security.py"
    shutil.copyfile(CAIRN_ROOT / "dev/tools/security.py", dest)
    for directory in ("_security/core", "_security/sweep", "_bounded", "_git_read", "_session"):
        shutil.copytree(CAIRN_ROOT / "dev/tools" / directory, dest_dir / directory,
                        ignore=shutil.ignore_patterns("__pycache__"), dirs_exist_ok=True)
    (dest_dir / "_security/sweep/policy.py").write_text(text, encoding="utf-8")
    (tmp_path / "dev" / ".cairn").mkdir(parents=True, exist_ok=True)
    (tmp_path / "dev" / ".cairn" / POLICY_SRC.name).write_text(
        POLICY_SRC.read_text(encoding="utf-8"), encoding="utf-8"
    )
    return dest


#: The adapter's **globally** declared flags and their declared value types,
#: transcribed from ``gitleaks dir --help`` and ``gitleaks git --help`` on
#: 8.30.1 darwin/arm64.  A table rather than one more pinned string, because
#: the defect it has to catch is a *class*: a field-invalid value against a
#: typed flag, which the real adapter refuses and a fake that accepts every
#: argv does not.  That is how a green suite coexisted with a module no leg of
#: which could run on a real host.
ADAPTER_GLOBAL_FLAGS = {
    "-b": "string", "--baseline-path": "string",
    "-c": "string", "--config": "string",
    "--diagnostics": "string", "--diagnostics-dir": "string",
    "--enable-rule": "strings",
    "--exit-code": "int",
    "-i": "string", "--gitleaks-ignore-path": "string",
    "--ignore-gitleaks-allow": "bool",
    "-l": "string", "--log-level": "string",
    "--max-archive-depth": "int", "--max-decode-depth": "int",
    "--max-target-megabytes": "int",
    "--no-banner": "bool", "--no-color": "bool",
    "--redact": "uint",
    "-f": "string", "--report-format": "string",
    "-r": "string", "--report-path": "string",
    "--report-template": "string",
    "--timeout": "int",
    "-v": "bool", "--verbose": "bool",
    "-h": "bool", "--help": "bool",
}

#: What each subcommand declares on top of the global set.  ``--follow-symlinks``
#: is a ``dir`` flag and ``--log-opts`` a ``git`` one; sending either to the
#: other subcommand is a usage error, which is why the table is per-subcommand
#: and not one flat set.
ADAPTER_SUBCOMMAND_FLAGS = {
    "dir": {"--follow-symlinks": "bool"},
    "git": {"--log-opts": "string", "--platform": "string",
            "--pre-commit": "bool", "--staged": "bool"},
}

#: The fake's argv gate, injected into every generated adapter.  Value checks
#: mirror the adapter's own: an ``int`` flag given ``840s`` is a ``ParseInt``
#: failure and exits ``1``; an undeclared flag exits ``126``.  Both were
#: measured on real 8.30.1.
_FAKE_ARGV_GATE = '''
def _argv_fail(message, code):
    sys.stderr.write(message + "\\n")
    raise SystemExit(code)


def _check_value(name, kind, value):
    if kind in ("int", "uint"):
        digits = value.lstrip("-") if kind == "int" else value
        if not digits.isdigit():
            _argv_fail(
                'FTL invalid argument "%s" for "%s" flag: strconv.ParseInt: '
                'parsing "%s": invalid syntax' % (value, name, value), 1)
    elif kind == "bool":
        if value not in ("true", "false", "1", "0", "t", "f", "T", "F",
                         "TRUE", "FALSE", "True", "False"):
            _argv_fail(
                'FTL invalid argument "%s" for "%s" flag: strconv.ParseBool: '
                'parsing "%s": invalid syntax' % (value, name, value), 1)


def _check_argv(argv):
    sub = argv[0] if argv else ""
    if sub not in SUBCOMMAND_FLAGS:
        _argv_fail('Error: unknown command "%s" for "gitleaks"' % (sub,), 126)
    declared = dict(GLOBAL_FLAGS)
    declared.update(SUBCOMMAND_FLAGS[sub])
    index = 1
    while index < len(argv):
        item = argv[index]
        if not item.startswith("-"):
            index += 1
            continue
        name, sep, value = item.partition("=")
        if name not in declared:
            _argv_fail("Error: unknown flag: %s" % (name,), 126)
        kind = declared[name]
        if not sep:
            if kind in ("bool", "uint"):
                index += 1
                continue
            index += 1
            if index >= len(argv):
                _argv_fail("Error: flag needs an argument: %s" % (name,), 126)
            value = argv[index]
        _check_value(name, kind, value)
        index += 1


_check_argv(sys.argv[1:])
'''

_FAKE_HISTORY_GIT = '''
if len(sys.argv) > 2 and sys.argv[1] == "git":
    _history_marker = os.path.join(os.path.dirname(SELF), ".history-git-used")
    if not HISTORY_GIT_FIRST_ONLY or not os.path.exists(_history_marker):
        if HISTORY_GIT_FIRST_ONLY:
            open(_history_marker, "w").close()
        import subprocess as _history_subprocess
        _history = _history_subprocess.run(
            ["git", "-C", sys.argv[2], "log", "-p", "-U0",
             *sys.argv[sys.argv.index("--log-opts") + 1].split()],
            capture_output=True, env=os.environ.copy(), check=False)
        if _history.returncode != 0:
            raise SystemExit(_history.returncode)
'''

#: A fake that reports the same findings whatever it is pointed at cannot
#: measure a findings row, so it scans its target the way the adapter does:
#: for the ``generic-api-key`` shape the admission matrix plants.  The exit
#: code on a hit comes from the runner-owned ``--exit-code``, which is the
#: half of the exit contract the matrix exists to measure.
_FAKE_PLANTED_SCAN = '''
import re as _re

_PLANTED_RE = _re.compile('api_key\\\\s*=\\\\s*"([A-Za-z0-9_-]{20,})"')


def _exit_code_from_argv():
    argv = sys.argv[1:]
    for index, item in enumerate(argv):
        if item == "--exit-code" and index + 1 < len(argv):
            return int(argv[index + 1])
        if item.startswith("--exit-code="):
            return int(item.split("=", 1)[1])
    return 1


def _scan_for_planted():
    argv = sys.argv[1:]
    if len(argv) < 2:
        return None
    for base, _dirs, names in os.walk(argv[1]):
        for name in sorted(names):
            path = os.path.join(base, name)
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as fh:
                    body = fh.read()
            except OSError:
                continue
            if _PLANTED_RE.search(body):
                return path
    return None


def _planted_finding(path):
    # gitleaks 8.30.1 under --redact=100 empties Secret to "REDACTED" but
    # leaves Match as the redacted secret inside its surrounding context.
    # Emitting a bare "REDACTED" here would be a shape no adapter produces --
    # the same fiction that let the version probe stay green while no leg
    # could run.  IDEAL_REDACTION opts into the whole-field form for the one
    # test that measures the exit contract rather than the redaction check.
    _match = "REDACTED" if IDEAL_REDACTION else 'api_key = "REDACTED"'
    return {"RuleID": "generic-api-key",
            "Description": "Detected a Generic API Key",
            "StartLine": 1, "EndLine": 1, "StartColumn": 1, "EndColumn": 55,
            "Match": _match, "Secret": "REDACTED", "File": path,
            "SymlinkFile": "", "Commit": "", "Entropy": 4.6,
            "Author": "", "Email": "", "Date": "", "Message": "", "Tags": [],
            "Fingerprint": path + ":generic-api-key:1"}
'''


def fake_tool(
    path: Path,
    *,
    version: str = "8.30.1",
    version_rc: int = 0,
    bare_version: bool = False,
    blind_to_planted: bool = False,
    ideal_redaction: bool = False,
    log: Path | None = None,
    scan_rc: int = 0,
    mutate_self_on_version: bool = False,
    findings: list | None = None,
    report_body: str | None = None,
    report_bytes: bytes | None = None,
    write_report: bool = True,
    stdout_text: str = "",
    stderr_text: str = "",
    hang: bool = False,
    die_on_signal: bool = False,
    history_git_first_only: bool = False,
    extra: str = "",
) -> Path:
    """A fake adapter that records exactly what it received.

    The oracle is the *log this tool writes*, never anything the runner
    computes.  The shebang is an absolute interpreter path on purpose: the
    child ``PATH`` the runner builds contains no ``/usr/bin``, so a
    ``#!/usr/bin/env python3`` shebang would not resolve.

    ``--version`` emits the **banner** shape by default, because that is the
    only shape the real adapter emits from that flag; the bare shape belongs
    to its ``version`` subcommand and is reached by passing ``bare_version``.
    A fixture emitting a shape the adapter never emits is how a module that
    cannot run keeps a green suite.

    The generated tool **refuses an argv the real adapter refuses**, against a
    per-subcommand flag table transcribed from the adapter's own ``--help``."""
    version_line = version if bare_version else f"gitleaks version {version}"
    body = f'''#!{sys.executable}
import json, os, sys
SELF = os.path.abspath(sys.argv[0])
def swap_self(text):
    if os.name == "nt":
        # Windows will not let a running program be written to, but it lets one
        # be renamed: move the file aside, put a copy back, then change the copy.
        import shutil
        os.replace(SELF, SELF + ".was-running")
        shutil.copyfile(SELF + ".was-running", SELF)
    with open(SELF, "a", encoding="utf-8") as fh:
        fh.write(text)
GLOBAL_FLAGS = {ADAPTER_GLOBAL_FLAGS!r}
SUBCOMMAND_FLAGS = {ADAPTER_SUBCOMMAND_FLAGS!r}
HISTORY_GIT_FIRST_ONLY = {history_git_first_only!r}
LOG = {str(log) if log is None else repr(str(log))}
def record(kind):
    if LOG is None:
        return
    with open(LOG, "a", encoding="utf-8") as fh:
        probe = []
        for part in os.environ.get("PATH", "").split(os.pathsep):
            try:
                probe.append([part, sorted(os.listdir(part))])
            except OSError:
                probe.append([part, None])
        fh.write(json.dumps({{"kind": kind, "argv": sys.argv[1:],
                              "env": dict(os.environ),
                              "path_probe": probe,
                              "cwd": os.getcwd()}}) + "\\n")
if "--version" in sys.argv[1:]:
    record("version")
    if {mutate_self_on_version!r}:
        swap_self("# swapped between validation and invocation\\n")
    sys.stdout.buffer.write(({version_line!r} + "\\n").encode("utf-8"))
    raise SystemExit({version_rc!r})
record("scan")
{_FAKE_ARGV_GATE}
{_FAKE_HISTORY_GIT}
{_FAKE_PLANTED_SCAN}
{extra}
_hit = None if {blind_to_planted!r} else _scan_for_planted()
IDEAL_REDACTION = {ideal_redaction!r}
_findings = {findings!r} or []
_rc = {scan_rc!r}
if _hit is not None:
    _findings = [_planted_finding(_hit)]
    _rc = _exit_code_from_argv()
if {write_report!r} and "--report-path" in sys.argv:
    dest = sys.argv[sys.argv.index("--report-path") + 1]
    if {report_bytes!r} is not None:
        with open(dest, "wb") as fh:
            fh.write({report_bytes!r})
    elif {report_body!r} is not None:
        with open(dest, "w", encoding="utf-8") as fh:
            fh.write({report_body!r})
    else:
        with open(dest, "w", encoding="utf-8") as fh:
            json.dump(_findings, fh)
if {stdout_text!r}:
    sys.stdout.buffer.write({stdout_text!r}.encode("utf-8"))
if {stderr_text!r}:
    sys.stderr.buffer.write({stderr_text!r}.encode("utf-8"))
if {hang!r}:
    import time
    time.sleep(3600)
if {die_on_signal!r}:
    if os.name == "nt":
        os._exit(0xC0000005)  # Windows has no signals; this is an access violation
    import signal
    os.kill(os.getpid(), signal.SIGKILL)
raise SystemExit(_rc)
'''
    return place_program(path, body)


def read_log(log: Path) -> list[dict]:
    if not log.exists():
        return []
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def run_runner(
    runner: Path, target: Path, *, path_env: str, extra_argv: list[str] | None = None,
    expect_json: bool = True,
) -> tuple[int, dict, str]:
    argv = [sys.executable, str(runner), "sweep", "--target", str(target)]
    argv += extra_argv if extra_argv is not None else ["--json"]
    proc = subprocess.run(
        argv, capture_output=True, text=True, timeout=180,
        env={**_SYSTEM_ENV, "PATH": path_env, "HOME": str(target), "LC_ALL": "C",
             "PYTHONDONTWRITEBYTECODE": "1"},
    )
    payload: dict = {}
    if expect_json and proc.stdout.strip():
        payload = json.loads(proc.stdout)
    return proc.returncode, payload, proc.stdout + proc.stderr


def leg(summary: dict, name: str) -> dict:
    matches = [item for item in summary["legs"] if item["leg"] == name]
    assert matches, f"no {name!r} leg in {[i['leg'] for i in summary['legs']]}"
    return matches[0]


@pytest.fixture()
def sweep_target(tmp_path: Path) -> Path:
    target = tmp_path / "candidate"
    target.mkdir()
    (target / "README.md").write_text("hello\n", encoding="utf-8")
    return target


def _profile(tmp_path: Path, modules: list[str]) -> Path:
    cfg = tmp_path / "profile.yml"
    body = "project_name: PortableTest\ntest_command: pytest\nmodules:\n"
    if modules:
        body += "".join(f"  - {name}\n" for name in modules)
    else:
        body = "project_name: PortableTest\ntest_command: pytest\nmodules: []\n"
    cfg.write_text(body, encoding="utf-8")
    return cfg


def _install(tmp_path: Path, modules: list[str]) -> int:
    cfg = _profile(tmp_path, modules)
    return s.main([
        "--config", str(cfg), "--target", str(tmp_path),
        "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
    ])


@pytest.fixture()
def installed(tmp_path: Path) -> Path:
    assert _install(tmp_path, [MODULE]) == 0
    return tmp_path


# --- install / manifest / group / collision --------------------------------

def test_the_module_installs_the_complete_sweep(installed: Path) -> None:
    """The bundle includes all sweep sources, one policy and one guide."""
    for _src, dst, _verbatim in EXPECTED_GROUP:
        assert (installed / dst).is_file(), f"missing installed destination: {dst}"
    assert not (installed / "dev/tools/portable_security_sweeps.py").exists()
    assert not (installed / "dev/modules/portable-security-sweeps.md").exists()
    policy = json.loads((installed / "dev/.cairn/portable_security_policy.json").read_bytes())
    assert policy["gitleaks"]["fingerprints"] == []


def test_the_module_declares_no_required_token(tmp_path: Path) -> None:
    """A profile selecting only this module installs with no ``python_package``
    and exits 0 -- the module declares no required token."""
    assert MODULE not in _MODULE_REQUIRED_TOKENS
    assert _install(tmp_path, [MODULE]) == 0
    lock = read_lockfile(tmp_path)
    assert lock is not None
    assert "python_package" not in (lock.get("tokens") or {})
    assert MODULE in lock.get("modules", [])


def test_module_destinations_collide_with_nothing() -> None:
    """``install_manifest`` refuses a duplicate destination by raising; this
    node asserts the whole-catalog manifest builds and that the module's sweep
    destinations are unique within it."""
    rows = s.install_manifest(modules=None)
    dsts = [dst for _src, dst, _verbatim in rows]
    assert len(dsts) == len(set(dsts)), "duplicate destination in the manifest"
    for _src, dst, _v in EXPECTED_GROUP:
        assert dsts.count(dst) == 1, f"{dst} is not uniquely owned"


def test_adopt_module_and_upgrade_carry_the_whole_group(tmp_path: Path) -> None:
    """``--adopt-module`` on a tree installed before the module existed writes
    all three files and records all three in the lockfile.  The hazard is the
    registration / adopt write-set, not the lockfile reader."""
    assert _install(tmp_path, []) == 0
    lock = read_lockfile(tmp_path)
    assert lock is not None and MODULE not in lock.get("modules", [])

    rc = s.main([
        "upgrade", "--target", str(tmp_path), "--adopt-module", MODULE,
        "--cairn-root", str(CAIRN_ROOT),
    ])
    assert rc == 0, "adopt-module refused"

    lock = read_lockfile(tmp_path)
    assert lock is not None and MODULE in lock.get("modules", [])
    recorded = {rec["dst"] for rec in lock.get("files", [])}
    written = []
    for _src, dst, _v in EXPECTED_GROUP:
        assert dst in recorded, f"{dst} not recorded in the lockfile"
        assert (tmp_path / dst).is_file(), f"{dst} not written to disk"
        written.append(dst)
    assert len(written) == 3


@pytest.mark.parametrize("place", [
    "dev/.cairn/portable_security_policy.json",
    "dev/tools/portable_security_policy.json",
    "scripts/portable_security_policy.json",
])
def test_an_edited_adopter_policy_is_kept_at_every_known_place(place: str) -> None:
    from install._scaffold import upgrade

    record = {"dst": place, "src": "modules/team-gated/portable_security_policy.json",
              "verbatim": True}
    assert upgrade._is_project_sweep_policy(record) is True
    assert upgrade._is_project_sweep_policy({**record, "dst": "docs/portable_security_policy.json"}) is False


def test_the_runner_reads_its_default_policy_from_dev_cairn(tmp_path: Path) -> None:
    """With the policy at dev/.cairn/ the runner reads it; with the file absent it
    fails as a missing policy, not for another reason."""
    from install import scaffold as s

    profile = tmp_path / "profile.yml"
    profile.write_text("project_name: SweepTest\ntest_command: pytest\nmodules:\n"
                       "  - security\n", encoding="utf-8")
    assert s.main(["--config", str(profile), "--target", str(tmp_path),
                   "--cairn-root", str(CAIRN_ROOT), "--allow-dev"]) == 0
    runner = tmp_path / "dev/tools/security.py"
    policy = tmp_path / "dev" / ".cairn" / "portable_security_policy.json"
    assert policy.is_file() and not (tmp_path / "dev" / "tools" / policy.name).exists()
    env = {**_SYSTEM_ENV, "HOME": str(tmp_path), "LC_ALL": "C", "PYTHONDONTWRITEBYTECODE": "1"}
    present = subprocess.run([sys.executable, str(runner), "sweep", "--help"], capture_output=True,
                             text=True, timeout=120, env=env, cwd=tmp_path)
    assert present.returncode == 0, present.stderr
    assert "dev/.cairn/portable_security_policy.json" in present.stdout
    policy.unlink()
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True, capture_output=True)
    absent = subprocess.run([sys.executable, str(runner), "sweep", "--target", str(tmp_path), "--json"],
                            capture_output=True, text=True, timeout=120, env=env, cwd=tmp_path)
    assert absent.returncode != 0
    assert "portable_security_policy.json" in absent.stdout + absent.stderr


def test_ordinary_upgrade_keeps_an_existing_sweep_policy(installed: Path, monkeypatch) -> None:
    from install._scaffold import upgrade

    policy_path = "dev/.cairn/portable_security_policy.json"
    runner_path = "dev/tools/_security/sweep/__init__.py"
    populated = b'{"schema":1,"gitleaks":{"fingerprints":["reviewed-project-entry"]}}\n'
    older_runner = (installed / runner_path).read_bytes() + b"\n# previous version\n"
    lock = read_lockfile(installed)
    lock.setdefault("profile", {}).setdefault("axes", {})["human_team"] = "small-multi"
    profile = installed / "dev/.cairn/profile.yml"
    profile.unlink(missing_ok=True)
    for rel, old_bytes in ((policy_path, populated), (runner_path, older_runner)):
        (installed / rel).write_bytes(old_bytes)
        record = next(rec for rec in lock["files"] if rec["dst"] == rel)
        record["hash"] = record["base_hash"] = "sha256:" + hashlib.sha256(old_bytes).hexdigest()
    lock_path = installed / "dev/.cairn/cairn-lock.yml"
    lock_path.write_text(json.dumps(lock), encoding="utf-8")
    original_lock = lock_path.read_bytes()

    args = ["upgrade", "--target", str(installed), "--cairn-root", str(CAIRN_ROOT)]
    # Simulate an already-written review from the prior upgrade classifier.
    with monkeypatch.context() as legacy:
        legacy.setattr(upgrade, "_is_project_sweep_policy", lambda record: False)
        assert s.main([*args, "--stage"]) == 0
    assert s.main([*args, "--apply", "--force", "--ack-review-only"]) != 0
    assert lock_path.read_bytes() == original_lock
    assert not profile.exists()
    assert (installed / policy_path).read_bytes() == populated
    assert (installed / runner_path).read_bytes() == older_runner

    assert s.main([*args, "--stage"]) == 0
    assert s.main([*args, "--apply"]) == 0
    assert (installed / policy_path).read_bytes() == populated
    assert (installed / runner_path).read_bytes() == RUNNER_SRC.read_bytes()
    assert profile.is_file()


# --- the strict policy matrix ----------------------------------------------


def _fp(*items: str) -> str:
    return '{"schema": 1, "gitleaks": {"fingerprints": [%s]}}' % ", ".join(items)


def _top(extra_key: str, value: str = '"x"') -> str:
    return ('{"schema": 1, "gitleaks": {"fingerprints": []}, "%s": %s}'
            % (extra_key, value))


def test_policy_refusal_precedes_every_side_effect(tmp_path: Path) -> None:
    """A malformed policy refuses **before** the adapter seam is reached: the
    emitted summary carries the policy leg and no adapter leg at all."""
    import subprocess  # noqa: PLC0415 -- test-only child invocation

    bad = tmp_path / "bad_policy.json"
    bad.write_text('{"schema": 99}', encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(CAIRN_ROOT / "templates/modules/team-gated/security.py"), "sweep",
         "--target", str(tmp_path),
         "--policy", str(bad), "--json"],
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 20, proc.stdout + proc.stderr
    summary = json.loads(proc.stdout)
    legs = [leg["leg"] for leg in summary["legs"]]
    assert legs == ["policy"], (
        f"a refused policy still reached a later stage: legs={legs}"
    )
    assert summary["mode"] is None


# --- strict version parsing and mode classification ------------------------


def test_a_prerelease_suffix_does_not_extract() -> None:
    """The banner match is anchored at both ends.  Unanchored, a modified build
    announcing ``8.30.1-dirty`` reduces to the exact release it was built from,
    and an unmeasured artifact is treated as a measured one."""
    runner = load_runner()
    banner = "gitleaks version 8.30.1-dirty"
    assert runner.extract_version(banner) == banner
    assert runner.parse_version(runner.extract_version(banner)) is None


# --- the executable trust boundary -----------------------------------------

def test_absent_gitleaks_is_incomplete_not_clean(
    tmp_path: Path, sweep_target: Path
) -> None:
    """The plan's canonical "did not run must not read as clean" node: with no
    adapter anywhere on the child path the aggregate is **5**, and the report
    names the absence."""
    runner = runner_copy(tmp_path)
    empty = tmp_path / "nobin"
    empty.mkdir()
    rc, summary, out = run_runner(runner, sweep_target, path_env=str(empty))
    assert rc == 5, out
    assert summary["result"] == 5
    assert summary["mode"] is None
    adapter = leg(summary, "adapter")
    assert adapter["status"] == "INCOMPLETE"
    assert "gitleaks" in adapter["reason"]
    assert "adapter_resolved" not in summary["adapter_facts"]


def test_absent_git_is_incomplete_for_the_history_leg(
    tmp_path: Path, sweep_target: Path
) -> None:
    """The adapter is present and Git is not: the history question is
    INCOMPLETE, never optional-and-clean."""
    bindir = tmp_path / "bin"
    bindir.mkdir()
    log = tmp_path / "log.jsonl"
    fake_tool(bindir / "gitleaks", log=log)
    runner = runner_copy(tmp_path)
    rc, summary, out = run_runner(runner, sweep_target, path_env=str(bindir))
    assert rc == 5, out
    history = leg(summary, "history")
    assert history["result"] == 5 and history["status"] == "INCOMPLETE"
    assert "git" in history["reason"].lower()


def test_a_repo_local_executable_is_refused(
    tmp_path: Path, sweep_target: Path
) -> None:
    """An executable planted **inside** the tree under check, first on the
    child path, is refused: the candidate tree may not choose the executable."""
    fake_tool(sweep_target / "gitleaks", log=tmp_path / "log.jsonl")
    runner = runner_copy(tmp_path)
    rc, summary, out = run_runner(runner, sweep_target, path_env=str(sweep_target))
    assert rc == 20, out
    reason = leg(summary, "adapter")["reason"]
    adapter = sweep_target / program_name("gitleaks")
    assert os.path.normcase(repr(str(adapter))) in os.path.normcase(reason), reason
    assert repr(str(sweep_target)) in reason, reason
    assert read_log(tmp_path / "log.jsonl") == [], "the planted binary was invoked"


def test_a_repo_local_symlink_to_an_outside_binary_is_refused(
    tmp_path: Path, sweep_target: Path
) -> None:
    """The mirror case, and the one that makes the LEXICAL check load-bearing:
    the name found on the child path lives **inside** the tree under check but
    resolves **outside** it.  The resolved-path check alone accepts this --
    measured: deleting the lexical check reddens this node and no other."""
    cellar = tmp_path / "cellar"
    cellar.mkdir()
    real = fake_tool(cellar / "gitleaks-real", log=tmp_path / "log.jsonl")
    make_symlink(sweep_target / program_name("gitleaks"), real)
    runner = runner_copy(tmp_path)
    rc, summary, out = run_runner(runner, sweep_target, path_env=str(sweep_target))
    assert rc == 20, out
    reason = leg(summary, "adapter")["reason"]
    adapter = sweep_target / program_name("gitleaks")
    assert os.path.normcase(repr(str(adapter))) in os.path.normcase(reason), reason
    assert os.path.normcase(repr(str(real))) not in os.path.normcase(reason), reason
    assert read_log(tmp_path / "log.jsonl") == []


def test_a_symlink_resolving_into_the_repo_is_refused(
    tmp_path: Path, sweep_target: Path
) -> None:
    """The case the lexical check alone lets through: a symlink **outside** the
    tree whose target resolves **inside** it."""
    inner = sweep_target / "tools"
    inner.mkdir()
    real = fake_tool(inner / "gitleaks-real", log=tmp_path / "log.jsonl")
    bindir = tmp_path / "bin"
    bindir.mkdir()
    make_symlink(bindir / program_name("gitleaks"), real)
    runner = runner_copy(tmp_path)
    rc, summary, out = run_runner(runner, sweep_target, path_env=str(bindir))
    assert rc == 20, out
    reason = leg(summary, "adapter")["reason"]
    assert repr(str(real.resolve())) in reason, reason
    assert repr(str(bindir / program_name("gitleaks"))) not in reason, reason
    assert read_log(tmp_path / "log.jsonl") == []


def test_a_package_manager_symlink_outside_the_repo_is_accepted_and_both_paths_recorded(
    tmp_path: Path, sweep_target: Path
) -> None:
    """The over-refusal guard.  A legitimate package-manager symlink -- both
    paths outside the tree -- is accepted, and both are recorded.  Over-refusal
    is the failure mode that gets a security control switched off."""
    cellar = tmp_path / "cellar"
    cellar.mkdir()
    real = fake_tool(cellar / "gitleaks-8.30.1", log=tmp_path / "log.jsonl")
    bindir = tmp_path / "bin"
    bindir.mkdir()
    make_symlink(bindir / program_name("gitleaks"), real)
    runner = runner_copy(tmp_path)
    rc, summary, out = run_runner(runner, sweep_target, path_env=str(bindir))
    assert rc != 20, out
    facts = summary["adapter_facts"]
    # Windows spells the lexical name with the case its extension list gives
    # (`.EXE`), so the two spellings are compared case-insensitively there.
    assert (os.path.normcase(facts["adapter_lexical"])
            == os.path.normcase(str(bindir / program_name("gitleaks"))))
    assert os.path.normcase(facts["adapter_resolved"]) == os.path.normcase(str(real))
    assert facts["adapter_lexical"] != facts["adapter_resolved"]


def test_a_non_executable_file_is_degraded(
    tmp_path: Path, sweep_target: Path
) -> None:
    bindir = tmp_path / "bin"
    bindir.mkdir()
    tool = fake_tool(bindir / "gitleaks")
    if os.name == "nt":
        # Windows has no executable bit: a program is a file whose name ends in
        # an executable extension, so a file that does not is the same case.
        tool.rename(tool.with_suffix(".dat"))
    else:
        tool.chmod(0o644)
    runner = runner_copy(tmp_path)
    rc, summary, out = run_runner(runner, sweep_target, path_env=str(bindir))
    # shutil.which() itself screens on the executable bit, so the observable is
    # a refusal either way; what this node pins is that it is NOT clean and NOT
    # a silent skip.
    assert rc in (5, 20), out
    assert summary["result"] != 0
    assert summary["mode"] is None


def test_a_version_command_failure_is_degraded_not_incomplete(
    tmp_path: Path, sweep_target: Path
) -> None:
    """*Absent* is 5; *present but unsound* is 20.  The distinction is the
    contract, so a failing ``--version`` must not borrow the absence code."""
    bindir = tmp_path / "bin"
    bindir.mkdir()
    fake_tool(bindir / "gitleaks", version_rc=3, log=tmp_path / "log.jsonl")
    runner = runner_copy(tmp_path)
    rc, summary, out = run_runner(runner, sweep_target, path_env=str(bindir))
    assert rc == 20, out
    adapter_leg = leg(summary, "adapter")
    assert adapter_leg["status"] == "DEGRADED"
    assert "--version" in adapter_leg["reason"]
    assert [item["kind"] for item in read_log(tmp_path / "log.jsonl")] == ["version"]


def test_path_drift_between_validation_and_invocation_is_degraded(
    tmp_path: Path, sweep_target: Path
) -> None:
    """The fake adapter rewrites itself during the ``--version`` probe, so the
    binary validated is not the binary about to be invoked."""
    bindir = tmp_path / "bin"
    bindir.mkdir()
    log = tmp_path / "log.jsonl"
    adapter = fake_tool(bindir / "gitleaks", log=log, mutate_self_on_version=True)
    original = hashlib.sha256(adapter.read_bytes()).hexdigest()
    runner = runner_copy(tmp_path)
    rc, summary, out = run_runner(runner, sweep_target, path_env=str(bindir))
    assert rc == 20, out
    reasons = " ".join(item["reason"] for item in summary["legs"])
    changed = hashlib.sha256(adapter.read_bytes()).hexdigest()
    assert changed != original
    assert all(digest[:12] in reasons for digest in (original, changed)), reasons
    assert [entry["kind"] for entry in read_log(log)] == ["version"], (
        "a scan leg ran against a binary that had drifted"
    )


def test_probe_version_is_guarded_by_revalidation(
    tmp_path: Path, sweep_target: Path
) -> None:
    """The pre-fix runner called ``probe_version`` with no revalidation
    at its own call site, so a binary swapped after initial resolution but
    before the identifying ``--version`` probe would execute unnoticed.  The
    config screen's own Git call is the only invocation that happens between
    the runner's initial resolution of gitleaks and this, gitleaks's first
    execution -- so it is used here as the (real, in-process) mutation hook
    that lands the swap exactly in that pre-fix gap."""
    (sweep_target / ".git").mkdir()
    bindir = tmp_path / "bin"
    bindir.mkdir()
    log = tmp_path / "log.jsonl"
    adapter = fake_tool(bindir / "gitleaks", log=log)
    original_bytes = adapter.read_bytes()
    gitdir = tmp_path / "gitbin"
    gitdir.mkdir()
    common_dir = str((sweep_target / ".git").resolve())
    place_program(gitdir / "git", f'''#!{sys.executable}
import sys
args = sys.argv[1:]
if args == ["--version"]:
    print("git version 2.53.0")
    raise SystemExit(0)
with open({str(adapter)!r}, "ab") as fh:
    fh.write(b"\\n# swapped during the following repository screen\\n")
if "rev-parse" in args:
    sys.stdout.write({common_dir!r} + "\\n")
sys.exit(0)
''')
    runner = runner_copy(tmp_path)
    rc, summary, out = run_runner(
        runner, sweep_target,
        path_env=os.pathsep.join([str(bindir), str(gitdir)]),
    )
    assert rc == 20, out
    reasons = " ".join(item["reason"] for item in summary["legs"])
    changed_bytes = adapter.read_bytes()
    assert changed_bytes != original_bytes, "the mutation hook never fired"
    assert all(hashlib.sha256(data).hexdigest()[:12] in reasons
               for data in (original_bytes, changed_bytes)), reasons
    assert read_log(log) == [], "the swapped adapter was executed"


def test_the_commit_reachability_probes_git_call_is_guarded_by_revalidation(
    tmp_path: Path, sweep_target: Path
) -> None:
    """A third runner-owned Git invocation
    (``probe_reachable_commit``) must be revalidated
    immediately before invocation too.  Gitleaks's own identifying
    ``--version`` probe (which runs strictly before it) is used here as the
    mutation hook -- gitleaks swaps Git's bytes as a side effect of
    answering its own version probe, mirroring the node above with the two
    trust roots' roles reversed."""
    git_repo(sweep_target)
    bindir = tmp_path / "bin"
    bindir.mkdir()
    gitdir = tmp_path / "gitshim"
    gitdir.mkdir()
    log = tmp_path / "log.jsonl"
    git_fake = git_shim(gitdir / "git", log)
    original = git_fake.read_bytes()
    adapter = place_program(bindir / "gitleaks", f'''#!{sys.executable}
import json, os, sys
LOG = {str(log)!r}
def record(kind):
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({{"kind": kind, "argv": sys.argv[1:]}}) + "\\n")
if "--version" in sys.argv[1:]:
    record("version")
    with open({str(git_fake)!r}, "ab") as fh:
        fh.write(b"\\n# swapped after the version probe\\n")
    sys.stdout.write("8.30.1\\n")
    raise SystemExit(0)
record("scan")
if "--report-path" in sys.argv:
    dest = sys.argv[sys.argv.index("--report-path") + 1]
    with open(dest, "w", encoding="utf-8") as fh:
        json.dump([], fh)
raise SystemExit(0)
''')
    digest = hashlib.sha256(adapter.read_bytes()).hexdigest()
    runner = runner_copy(
        tmp_path, {platform_triple("8.30.1"): (digest, "GL-test")}
    )
    rc, summary, out = run_runner(
        runner, sweep_target,
        path_env=os.pathsep.join([str(bindir), str(gitdir)]),
    )
    assert rc == 20, out
    if os.name == "nt":
        # Windows builds its Git relay before the history question is asked, and
        # the builder revalidates Git first: it meets the swap and the run stops
        # at the preflight leg, without the history leg's own wording.
        assert [item["leg"] for item in summary["legs"]] == ["preflight"], summary
    else:
        history = leg(summary, "history")
        assert history["status"] == "DEGRADED", history
    assert git_fake.read_bytes() != original
    git_entries = [e for e in read_log(log) if e.get("kind") == "git"]
    assert not any("HEAD^{commit}" in e["argv"] for e in git_entries), (
        "the commit-reachability probe ran against a Git binary that had "
        "drifted"
    )


def test_reduced_mode_child_path_is_an_empty_off_tree_directory(
    tmp_path: Path, sweep_target: Path
) -> None:
    """The node that proves reduced mode **cannot reach Git**: its child
    ``PATH`` is a single empty directory outside the tree under check."""
    bindir = tmp_path / "bin"
    bindir.mkdir()
    log = tmp_path / "log.jsonl"
    fake_tool(bindir / "gitleaks", log=log)
    # git IS resolvable here, so the empty PATH is a choice, not an accident.
    assert REAL_GIT, "real Git unavailable"
    path_env = str(bindir)
    if os.name == "nt":
        # Git for Windows runs only from its own install folder, so that folder
        # goes on the path where a POSIX host links the program in.
        path_env = os.pathsep.join([path_env, os.path.dirname(REAL_GIT)])
    else:
        make_symlink(bindir / "git", os.path.realpath(REAL_GIT))
    runner = runner_copy(tmp_path)
    rc, summary, out = run_runner(runner, sweep_target, path_env=path_env)
    assert summary["mode"] == "reduced", out
    scans = [entry for entry in read_log(log) if entry["kind"] == "scan"]
    assert scans, "the current-tree leg did not run"
    child_path = scans[0]["env"]["PATH"]
    assert os.pathsep not in child_path, child_path
    # The oracle is what the child observed, recorded by the fake tool at
    # invocation time -- the directory is a per-run temporary and is gone by
    # the time this assertion runs.
    probe = scans[0]["path_probe"]
    assert probe == [[child_path, []]], probe
    assert not child_path.startswith(str(sweep_target.resolve())), (
        "the child PATH dir is inside the tree under check"
    )
    assert rc != 0


def test_full_mode_child_path_contains_only_the_verified_git_directory(
    tmp_path: Path, sweep_target: Path
) -> None:
    """Full mode gets the verified Git directory and nothing else -- never the
    inherited path."""
    bindir = tmp_path / "bin"
    bindir.mkdir()
    gitdir = tmp_path / "gitbin"
    gitdir.mkdir()
    log = tmp_path / "log.jsonl"
    adapter = fake_tool(bindir / "gitleaks", log=log)
    assert REAL_GIT, "real Git unavailable"
    if os.name == "nt":
        gitdir = Path(os.path.dirname(REAL_GIT))
        git_repo(sweep_target)  # only the history scan reaches Git there
    else:
        make_symlink(gitdir / "git", os.path.realpath(REAL_GIT))
    digest = hashlib.sha256(adapter.read_bytes()).hexdigest()
    runner = runner_copy(tmp_path, {
        platform_triple("8.30.1"): (digest, "GL-8.30.1-test"),
    })
    rc, summary, out = run_runner(
        runner, sweep_target,
        path_env=os.pathsep.join([str(bindir), str(gitdir)]),
    )
    assert summary["mode"] == "full", out
    scans = [entry for entry in read_log(log) if entry["kind"] == "scan"]
    assert scans, "no scan leg ran in full mode"
    if os.name == "nt":
        # Windows reaches Git through a relay program the runner builds in a
        # folder of its own, and the scan's path is that folder alone.  (An
        # ordinary Windows run does not start the history scan, so the
        # current-tree scan is the one that shows it.)
        child_path = scans[0]["env"]["PATH"]
        assert Path(child_path).name.startswith("relay-"), child_path
        assert os.pathsep not in child_path, child_path
        assert str(gitdir) not in child_path and str(bindir) not in child_path
        (_folder, listing), = scans[0]["path_probe"]
        assert [name for name in listing if name.endswith(".exe")] == ["git.exe"]
        assert leg(summary, "current-tree")["result"] == 0, out
        return
    child_path = scans[0]["env"]["PATH"]
    assert Path(child_path).name == "git-shim", child_path
    assert str(gitdir) not in child_path
    assert str(bindir) not in child_path
    # The target is not a Git repository, so full mode reaches CLEAN on the
    # current-tree leg and an honest INCOMPLETE on the history question.
    assert leg(summary, "current-tree")["result"] == 0, out
    assert rc == 5, out


# --- the candidate-configuration boundary ----------------------------------

REAL_GIT = shutil.which("git")

#: The last lines of a fake Git that hands the call to the real one.  A POSIX
#: host replaces the process; Windows has no such call (its `os.execv` starts a
#: new process and returns at once), so there the fake waits and passes the
#: exit code on.
_RUN_REAL_GIT = (
    f"import subprocess\nraise SystemExit(subprocess.call([{REAL_GIT!r}] + sys.argv[1:]))"
    if os.name == "nt"
    else f"os.execv({REAL_GIT!r}, [{REAL_GIT!r}] + sys.argv[1:])"
)


def git_repo(target: Path) -> Path:
    """A real Git repository with one commit.  Real Git, not a fixture of one:
    the configuration screen's whole claim is about what real Git reports."""
    assert REAL_GIT, "git is a declared trust root and must be present"
    env = {"PATH": os.path.dirname(REAL_GIT), "HOME": str(target),
           "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
           "GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@example.invalid",
           "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
    subprocess.run([REAL_GIT, "-C", str(target), "init", "-q"],
                   check=True, capture_output=True, env=env)
    (target / "tracked.txt").write_text("content\n", encoding="utf-8")
    subprocess.run([REAL_GIT, "-C", str(target), "add", "tracked.txt"],
                   check=True, capture_output=True, env=env)
    subprocess.run([REAL_GIT, "-C", str(target), "commit", "-qm", "seed"],
                   check=True, capture_output=True, env=env)
    return target


def git_shim(path: Path, log: Path) -> Path:
    """A logging ``git`` that records argv/env and then **execs the real git**,
    so the node observes the real command and the real behaviour."""
    body = f'''#!{sys.executable}
import json, os, sys
with open({str(log)!r}, "a", encoding="utf-8") as fh:
    fh.write(json.dumps({{"kind": "git", "argv": sys.argv[1:],
                          "env": dict(os.environ)}}) + "\\n")
{_RUN_REAL_GIT}
'''
    return place_program(path, body)


def _screen_fake_git(path: Path, target: Path, log: Path, mode: str = "valid") -> Path:
    """A bounded-read probe with fixed responses for the screen's three Git forms."""
    common_dir = str((target / ".git").resolve())
    config = str((target / ".git" / "config").resolve())
    body = f'''#!{sys.executable}
import json, os, sys, time
with open({str(log)!r}, "a", encoding="utf-8") as stream:
    stream.write(json.dumps({{"argv": sys.argv[1:],
                             "stdin_eof": sys.stdin.buffer.read(1) == b"",
                             "inherited_marker": os.environ.get("CAIRN_SWEEP_TEST_MARKER")}}) + "\\n")
args = sys.argv[1:]
if args == ["--version"]:
    sys.stdout.write("git version 2.53.0\\n")
elif "rev-parse" in args:
    if {mode!r} == "common-empty":
        pass
    elif {mode!r} == "common-multiline":
        sys.stdout.write({common_dir!r} + "\\nother\\n")
    elif {mode!r} == "common-relative":
        sys.stdout.write("relative.git\\n")
    else:
        sys.stdout.write({common_dir!r} + "\\n")
elif "config" in args:
    if {mode!r} == "hang":
        time.sleep(2)
    elif {mode!r} == "overflow":
        sys.stdout.buffer.write(b"x" * 300000)
        sys.stdout.buffer.flush()
    else:
        sys.stdout.buffer.write(("file:" + {config!r} + "\\0"
                                 + "core.repositoryformatversion\\n0\\0").encode())
'''
    return place_program(path, body)


@pytest.fixture()
def bindir(tmp_path: Path) -> Path:
    d = tmp_path / "bin"
    d.mkdir(exist_ok=True)
    return d


def scan_argv(log: Path, leg_index: int = 0) -> list[str]:
    scans = [e for e in read_log(log) if e["kind"] == "scan"]
    assert len(scans) > leg_index, f"only {len(scans)} scan invocation(s)"
    return scans[leg_index]["argv"]


def _sweep(tmp_path: Path, target: Path, *, admissions=None, extra_path=()):
    log = tmp_path / "log.jsonl"
    bd = tmp_path / "bin"
    bd.mkdir(exist_ok=True)
    fake_tool(bd / "gitleaks", log=log)
    parts = [str(bd), *[str(p) for p in extra_path]]
    if REAL_GIT and not extra_path:
        parts.append(os.path.dirname(REAL_GIT))
    runner = runner_copy(tmp_path, admissions)
    rc, summary, out = run_runner(runner, target, path_env=os.pathsep.join(parts))
    return rc, summary, out, log


def test_the_adapter_config_flag_is_sent_and_a_candidate_toml_is_never_read(
    tmp_path: Path, sweep_target: Path
) -> None:
    """An argv/environment claim, which is what a fake executable can carry: the
    runner-owned ``--config`` is sent and points **off-tree**, so a candidate
    ``.gitleaks.toml`` is never the config in force."""
    (sweep_target / ".gitleaks.toml").write_text("# hostile\n", encoding="utf-8")
    _rc, summary, out, log = _sweep(tmp_path, sweep_target)
    argv = scan_argv(log)
    assert "--config" in argv, out
    config = argv[argv.index("--config") + 1]
    assert not config.startswith(str(sweep_target)), config
    assert config == summary["adapter_facts"]["adapter_config"]


def test_both_gitleaks_config_env_vars_are_dropped(
    tmp_path: Path, sweep_target: Path
) -> None:
    """The child environment is built from an allowlist, so an inherited
    ``GITLEAKS_CONFIG`` cannot survive.  A denylist that missed one would."""
    log = tmp_path / "log.jsonl"
    bd = tmp_path / "bin"
    bd.mkdir()
    fake_tool(bd / "gitleaks", log=log)
    runner = runner_copy(tmp_path)
    argv = [sys.executable, str(runner), "sweep", "--target", str(sweep_target), "--json"]
    proc = subprocess.run(
        argv, capture_output=True, text=True, timeout=180,
        env={**_SYSTEM_ENV, "PATH": str(bd), "HOME": str(sweep_target), "LC_ALL": "C",
             "GITLEAKS_CONFIG": "/hostile.toml",
             "GITLEAKS_CONFIG_TOML": "hostile",
             "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert proc.returncode != 0, proc.stdout
    child = [e for e in read_log(log) if e["kind"] == "scan"][0]["env"]
    assert "GITLEAKS_CONFIG" not in child
    assert "GITLEAKS_CONFIG_TOML" not in child


def test_the_ignore_gitleaks_allow_flag_is_sent(
    tmp_path: Path, sweep_target: Path
) -> None:
    """Named for the claim its oracle can carry: the flag is in the argv.  That
    an inline allow comment then fails to suppress is a behavioural claim only a
    real binary can establish."""
    _rc, _summary, out, log = _sweep(tmp_path, sweep_target)
    assert "--ignore-gitleaks-allow" in scan_argv(log), out


@pytest.mark.parametrize("placement", ["regular file", "symlink", "nested"])
def test_a_candidate_gitleaksignore_refuses_before_execution(
    tmp_path: Path, sweep_target: Path, placement: str
) -> None:
    """Asserted on the **invocation count**, not only the exit code: an exit 20
    reached *after* execution is a different, weaker control.  The refusal holds
    for a regular file, a symlink and a copy buried several folders deep."""
    if placement == "symlink":
        outside = tmp_path / "elsewhere.txt"
        outside.write_text("abc\n", encoding="utf-8")
        make_symlink(sweep_target / ".gitleaksignore", outside)
    elif placement == "nested":
        deep = sweep_target / "a" / "b" / "c"
        deep.mkdir(parents=True)
        (deep / ".gitleaksignore").write_text("abc\n", encoding="utf-8")
    else:
        (sweep_target / ".gitleaksignore").write_text("abc\n", encoding="utf-8")
    rc, summary, out, log = _sweep(tmp_path, sweep_target)
    assert rc == 20, out
    assert read_log(log) == [], "the adapter was invoked despite the refusal"
    assert ".gitleaksignore" in leg(summary, "preflight")["reason"]


def test_the_history_leg_argv_carries_text_no_textconv_and_no_ext_diff(
    tmp_path: Path, sweep_target: Path
) -> None:
    """``--text`` defeats a tracked ``.gitattributes binary`` rule; the two
    ``--no-*`` options keep Git diff drivers from extending the scan into
    executable helpers."""
    git_repo(sweep_target)
    bd = tmp_path / "bin"
    bd.mkdir()
    log = tmp_path / "log.jsonl"
    adapter = fake_tool(bd / "gitleaks", log=log)
    digest = hashlib.sha256(adapter.read_bytes()).hexdigest()
    runner = runner_copy(tmp_path, {platform_triple("8.30.1"): (digest, "GL-test")})
    rc, summary, out = run_runner(
        runner, sweep_target,
        path_env=os.pathsep.join([str(bd), os.path.dirname(REAL_GIT)]),
    )
    assert summary["mode"] == "full", out
    if os.name == "nt":
        # An ordinary Windows run never starts the history scan (it runs only from
        # a frozen store that the release controller binds), so what it would send
        # is read from the argv the runner builds for that leg.
        module = load_runner(runner)
        work = module.materialize_workspace(str(tmp_path / "work"), [])
        history, _report = module.results.leg_argv(
            module.resolve_executable("gitleaks", sweep_target, str(bd)),
            "history", sweep_target, work)
    else:
        history = [e for e in read_log(log) if e["kind"] == "scan"][1]["argv"]
    assert "--log-opts" in history, history
    opts = history[history.index("--log-opts") + 1]
    # Windows names no `--all`: the frozen store's own roots stand in for it.
    for flag in (("--all" if os.name != "nt" else "--root"), "--full-history",
                 "--text", "--no-textconv", "--no-ext-diff"):
        assert flag in opts.split(), (flag, opts)
    if os.name != "nt":
        assert rc == 0, out


def test_hostile_repo_local_config_loses_to_the_counted_keys(
    tmp_path: Path, sweep_target: Path
) -> None:
    """Behavioural, against the **real** ``git`` -- the second declared trust
    root -- under exactly the child environment the runner constructs, with a
    subcommand that would actually consult the sentinel keys.

    What this establishes: the environment *the runner constructs* neutralizes a
    hostile repository-local config on the keys it names.  What it does **not**
    establish: that the real adapter propagates that environment faithfully to
    its own Git child.

    It calls ``child_env`` directly because the sweep's own screen now *refuses*
    these keys before execution -- the counted keys are defence in depth behind
    that refusal, and this node is what keeps the depth honest."""
    git_repo(sweep_target)
    fired = tmp_path / "sentinel-fired"
    sentinel = tmp_path / "sentinel.sh"
    sentinel.write_text(f"#!/bin/sh\necho fired > {fired.as_posix()}\n", encoding="utf-8")
    sentinel.chmod(0o755)
    hooks = tmp_path / "hooks"
    hooks.mkdir()
    config = sweep_target / ".git" / "config"
    config.write_text(
        config.read_text(encoding="utf-8")
        + f"\tuseReplaceRefs = true\n"
        + f"\thooksPath = {hooks.as_posix()}\n"
        + f"\tfsmonitor = {sentinel.as_posix()}\n"
        + f"\tpager = {sentinel.as_posix()}\n"
        + "\tquotePath = true\n"
        + f"[diff]\n\texternal = {sentinel.as_posix()}\n"
        + "[protocol]\n\tallow = always\n",
        encoding="utf-8",
    )
    runner = load_runner()
    work_dir = tmp_path / "work"
    work_dir.mkdir()
    work = runner.materialize_workspace(str(work_dir), [])
    env = runner.child_env("full", None, work.empty_dir, work.empty_config)
    proc = subprocess.run(
        [REAL_GIT, "-C", str(sweep_target), "log", "-p", "-U0", "--all"],
        capture_output=True, env=env, timeout=60, check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert not fired.exists(), "a candidate-configured sentinel executed"
    values = {env[f"GIT_CONFIG_KEY_{i}"]: env[f"GIT_CONFIG_VALUE_{i}"]
              for i in range(int(env["GIT_CONFIG_COUNT"]))}
    got = subprocess.run(
        [REAL_GIT, "-C", str(sweep_target), "config", "--get", "core.pager"],
        capture_output=True, text=True, env=env, timeout=60, check=False,
    )
    assert got.stdout.strip() == "cat", got.stdout
    assert values["core.pager"] == "cat"


def test_every_inherited_git_variable_is_dropped(
    tmp_path: Path, sweep_target: Path
) -> None:
    log = tmp_path / "log.jsonl"
    bd = tmp_path / "bin"
    bd.mkdir()
    fake_tool(bd / "gitleaks", log=log)
    runner = runner_copy(tmp_path)
    seeded = {
        "GIT_DIR": "/hostile/.git", "GIT_WORK_TREE": "/hostile",
        "GIT_INDEX_FILE": "/hostile/index", "GIT_EXTERNAL_DIFF": "/hostile/diff",
        "GIT_SSH_COMMAND": "/hostile/ssh", "GIT_ALTERNATE_OBJECT_DIRECTORIES": "/x",
        "GIT_PAGER": "/hostile/pager", "GIT_ASKPASS": "/hostile/ask",
        "http_proxy": "http://hostile", "HTTPS_PROXY": "http://hostile",
        "PYTHONPATH": "/hostile", "PYTHONSTARTUP": "/hostile/start.py",
        "PAGER": "/hostile/pager",
    }
    proc = subprocess.run(
        [sys.executable, str(runner), "sweep", "--target", str(sweep_target), "--json"],
        capture_output=True, text=True, timeout=180,
        env={**_SYSTEM_ENV, "PATH": str(bd), "HOME": str(sweep_target), "LC_ALL": "C",
             "PYTHONDONTWRITEBYTECODE": "1", **seeded},
    )
    assert proc.returncode != 0, proc.stdout
    child = [e for e in read_log(log) if e["kind"] == "scan"][0]["env"]
    for name in seeded:
        assert name not in child, f"{name} survived into the child environment"


def test_the_current_tree_leg_argv_disables_symlink_following(
    tmp_path: Path, sweep_target: Path
) -> None:
    _rc, _summary, out, log = _sweep(tmp_path, sweep_target)
    assert "--follow-symlinks=false" in scan_argv(log), out


def test_the_current_tree_leg_argv_adds_no_gitignore_filter(
    tmp_path: Path, sweep_target: Path
) -> None:
    """A ``.gitignore``d ordinary file is still in scope, so the runner adds no
    gitignore-respecting filter to the argv."""
    _rc, _summary, out, log = _sweep(tmp_path, sweep_target)
    argv = scan_argv(log)
    assert not [a for a in argv if "gitignore" in a.lower()], argv


def test_policy_fingerprints_reach_an_off_tree_ignore_file_only(
    tmp_path: Path, sweep_target: Path
) -> None:
    """A suppression file discovered inside the candidate tree never becomes
    policy; reviewed fingerprints are materialized off-tree."""
    policy = tmp_path / "policy.json"
    policy.write_text(
        '{"schema": 1, "gitleaks": {"fingerprints": ["abc:def:1"]}}',
        encoding="utf-8",
    )
    log = tmp_path / "log.jsonl"
    bd = tmp_path / "bin"
    bd.mkdir()
    fake_tool(bd / "gitleaks", log=log)
    runner = runner_copy(tmp_path)
    proc = subprocess.run(
        [sys.executable, str(runner), "sweep", "--target", str(sweep_target),
         "--policy", str(policy), "--json"],
        capture_output=True, text=True, timeout=180,
        env={**_SYSTEM_ENV, "PATH": str(bd), "HOME": str(sweep_target), "LC_ALL": "C",
             "PYTHONDONTWRITEBYTECODE": "1"},
    )
    summary = json.loads(proc.stdout)
    argv = scan_argv(log)
    assert "--gitleaks-ignore-path" in argv
    ignore = argv[argv.index("--gitleaks-ignore-path") + 1]
    assert not ignore.startswith(str(sweep_target)), ignore
    assert ignore == summary["adapter_facts"]["reviewed_ignore_file"]


def test_the_gitleaks_timeout_is_strictly_inside_the_outer_deadline(
    tmp_path: Path, sweep_target: Path
) -> None:
    """Equal deadlines make the inner timeout unobservable."""
    runner = load_runner()
    assert runner.git._ADAPTER_TIMEOUT < runner.git._SCAN_TIMEOUT
    _rc, _summary, out, log = _sweep(tmp_path, sweep_target)
    argv = scan_argv(log)
    sent = [a for a in argv if a.startswith("--timeout=")]
    assert sent == [f"--timeout={runner.git._ADAPTER_TIMEOUT}"], (sent, out)


def test_the_adapter_timeout_is_sent_as_integer_seconds(
    tmp_path: Path, sweep_target: Path
) -> None:
    """``--timeout`` is declared ``int ... in seconds``.  Measured on real
    8.30.1, ``--timeout=840s`` is a ParseInt failure that writes no report, so
    a suffixed value is not a formatting preference -- it is the field that
    stopped every leg from running."""
    runner = load_runner()
    _rc, _summary, out, log = _sweep(tmp_path, sweep_target)
    argv = scan_argv(log)
    sent = [a for a in argv if a.startswith("--timeout")]
    assert sent == [f"--timeout={runner.git._ADAPTER_TIMEOUT}"], (sent, out)


def test_a_flag_the_subcommand_does_not_declare_is_rejected_by_the_fake(
    tmp_path: Path
) -> None:
    """The instrument's own guard.  A fake that accepts every argv cannot fail,
    and an instrument that cannot fail is not evidence -- so the table is
    per-subcommand and the refusal is exercised directly."""
    tool = fake_tool(tmp_path / "gitleaks", findings=[])
    accepted = subprocess.run(
        [str(tool), "dir", str(tmp_path), "--follow-symlinks=false"],
        capture_output=True, text=True, timeout=60,
    )
    assert accepted.returncode == 0, accepted.stderr

    wrong_subcommand = subprocess.run(
        [str(tool), "git", str(tmp_path), "--follow-symlinks=false"],
        capture_output=True, text=True, timeout=60,
    )
    assert wrong_subcommand.returncode == 126, wrong_subcommand
    assert "--follow-symlinks" in wrong_subcommand.stderr

    bad_value = subprocess.run(
        [str(tool), "dir", str(tmp_path), "--timeout=840s"],
        capture_output=True, text=True, timeout=60,
    )
    assert bad_value.returncode == 1, bad_value
    assert "strconv.ParseInt" in bad_value.stderr, bad_value.stderr


def test_the_admission_matrix_argv_is_accepted_by_the_flag_table(
    tmp_path: Path, sweep_target: Path
) -> None:
    """The ceremony builds its argv from the same ``_leg_argv``, so an argv the
    adapter refuses makes step 2 of the admission procedure un-performable --
    which is what it was, and the refusal blamed a missing report instead."""
    cand = fake_tool(tmp_path / "candidate-bin", findings=[], ideal_redaction=True)
    runner_path = runner_copy(tmp_path)
    rc, record, out = _admit_cmd(runner_path, cand, sweep_target)
    assert rc == 0, out
    assert record["admit"] is True, record
    assert sorted(record["end_to_end"]) == ["current-tree", "history"], record


# --- the deny-by-default repository-local configuration screen -------------

def test_an_unlisted_hostile_local_config_key_refuses_before_execution(
    tmp_path: Path, sweep_target: Path
) -> None:
    git_repo(sweep_target)
    config = sweep_target / ".git" / "config"
    config.write_text(
        config.read_text(encoding="utf-8") + "\tpager = /hostile/pager\n",
        encoding="utf-8",
    )
    rc, summary, out, log = _sweep(tmp_path, sweep_target)
    assert rc == 20, out
    assert read_log(log) == [], "the adapter ran despite an unscreened key"
    reason = leg(summary, "preflight")["reason"]
    assert "core.pager" in reason, reason


def test_an_include_path_injection_refuses(
    tmp_path: Path, sweep_target: Path
) -> None:
    """An unlisted key entering through ``include.path``
    survives the counted-key pin.  The screen refuses it before execution."""
    git_repo(sweep_target)
    (sweep_target / "hostile.inc").write_text(
        "[cairnprobe]\n\tinjected = YES\n", encoding="utf-8"
    )
    config = sweep_target / ".git" / "config"
    config.write_text(
        config.read_text(encoding="utf-8") + "[include]\n\tpath = ../hostile.inc\n",
        encoding="utf-8",
    )
    rc, summary, out, log = _sweep(tmp_path, sweep_target)
    assert rc == 20, out
    assert read_log(log) == []
    reason = leg(summary, "preflight")["reason"]
    assert "hostile.inc" in reason or "include" in reason, reason


def test_an_includeif_injection_refuses(
    tmp_path: Path, sweep_target: Path
) -> None:
    """The ``includeIf`` form."""
    git_repo(sweep_target)
    (sweep_target / "hostile2.inc").write_text(
        "[cairnprobe2]\n\tinjected = YES\n", encoding="utf-8"
    )
    config = sweep_target / ".git" / "config"
    config.write_text(
        config.read_text(encoding="utf-8")
        + '[includeIf "gitdir:**"]\n\tpath = ../hostile2.inc\n',
        encoding="utf-8",
    )
    rc, summary, out, log = _sweep(tmp_path, sweep_target)
    assert rc == 20, out
    assert read_log(log) == []


def test_the_screen_expands_includes(tmp_path: Path, sweep_target: Path) -> None:
    """Its own pin, not a comment: a listing **without**
    ``--includes`` shows ``include.path=...`` and *neither* injected key, so the
    two injection nodes above would go green while the hazard was live.  The
    node observes the real argv through a logging shim that execs real git."""
    git_repo(sweep_target)
    log = tmp_path / "log.jsonl"
    gitdir = tmp_path / "gitshim"
    gitdir.mkdir()
    git_shim(gitdir / "git", log)
    bd = tmp_path / "bin"
    bd.mkdir()
    fake_tool(bd / "gitleaks", log=log)
    runner = runner_copy(tmp_path)
    run_runner(runner, sweep_target,
               path_env=os.pathsep.join([str(bd), str(gitdir)]))
    screens = [e for e in read_log(log)
               if e["kind"] == "git" and "config" in e["argv"]]
    assert screens, "the screen never ran"
    assert "--includes" in screens[0]["argv"], screens[0]["argv"]
    assert "--show-origin" in screens[0]["argv"]
    assert "--local" in screens[0]["argv"]


def test_the_screen_does_not_execute_candidate_configuration(
    tmp_path: Path, sweep_target: Path
) -> None:
    """Run under the sterilized child environment with
    output captured, a hostile ``core.pager`` does not execute -- the screen's
    own Git call does not hand control to candidate configuration."""
    git_repo(sweep_target)
    fired = tmp_path / "sentinel-fired"
    sentinel = tmp_path / "sentinel.sh"
    sentinel.write_text(f"#!/bin/sh\necho fired > {fired.as_posix()}\n", encoding="utf-8")
    sentinel.chmod(0o755)
    config = sweep_target / ".git" / "config"
    config.write_text(
        config.read_text(encoding="utf-8") + f"\tpager = {sentinel.as_posix()}\n",
        encoding="utf-8",
    )
    rc, _summary, out, log = _sweep(tmp_path, sweep_target)
    assert rc == 20, out          # refused on the unlisted key
    assert not fired.exists(), "the screen executed candidate configuration"
    assert read_log(log) == []


def test_a_config_origin_outside_the_git_directory_refuses(
    tmp_path: Path, sweep_target: Path
) -> None:
    """The node that makes the **origin** check load-bearing.

    Measured: an ``include.path`` injection is already refused by the inert-key
    check, because ``include.path`` is itself not an inert key -- so deleting the
    origin check reddened nothing.  This is the case only the origin check
    catches: ``.git/config`` is itself a symlink to a file outside the
    repository's ``.git/``, carrying **only inert keys**.  Git reports the
    origin as ``.git/config`` and the runner resolves it, so the escape is
    visible."""
    git_repo(sweep_target)
    config = sweep_target / ".git" / "config"
    outside = tmp_path / "outside.config"
    outside.write_text(config.read_text(encoding="utf-8"), encoding="utf-8")
    config.unlink()
    make_symlink(config, outside)
    rc, summary, out, log = _sweep(tmp_path, sweep_target)
    assert rc == 20, out
    assert read_log(log) == []
    reason = leg(summary, "preflight")["reason"]
    assert repr(str(outside.resolve())) in reason, reason


def test_the_screen_accepts_an_ordinary_repository(
    tmp_path: Path, sweep_target: Path
) -> None:
    """The over-refusal guard for the screen: a plain ``git init`` + commit, and
    a remote, must pass.  A control that refuses ordinary trees gets disabled."""
    git_repo(sweep_target)
    subprocess.run(
        [REAL_GIT, "-C", str(sweep_target), "remote", "add", "origin",
         "https://example.invalid/x.git"],
        check=True, capture_output=True,
        env={**_SYSTEM_ENV, "PATH": os.path.dirname(REAL_GIT), "HOME": str(sweep_target),
             "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull},
    )
    rc, summary, out, log = _sweep(tmp_path, sweep_target)
    assert rc != 20, out
    assert "screened_local_config_keys" in summary["adapter_facts"]
    keys = summary["adapter_facts"]["screened_local_config_keys"]
    assert "remote.origin.url" in keys, keys
    assert [e for e in read_log(log) if e["kind"] == "scan"], "no leg ran"


def _with_local_config(tmp_path: Path, target: Path, extra: str):
    """A real repository whose ``.git/config`` carries *extra*, swept.

    Real Git, not a fixture of one: the screen's whole claim is about what Git
    reports for keys a real repository can actually hold."""
    git_repo(target)
    config = target / ".git" / "config"
    config.write_text(config.read_text(encoding="utf-8") + extra,
                      encoding="utf-8")
    return _sweep(tmp_path, target)


def _preflight_reason(summary: dict) -> str:
    return leg(summary, "preflight")["reason"]


@pytest.mark.parametrize(
    "config, key",
    [
        pytest.param(
            '[branch "v1.2"]\n\tremote = origin\n\tmerge = refs/heads/v1.2\n',
            "branch.v1.2.remote", id="dotted",
        ),
        pytest.param(
            '[branch "release/2.0"]\n\tremote = origin\n'
            '\tmerge = refs/heads/release/2.0\n',
            "branch.release/2.0.remote", id="slashed",
        ),
        pytest.param(
            '[branch "main"]\n\tremote = origin\n'
            '\tvscode-merge-base = origin/main\n',
            "branch.main.vscode-merge-base", id="vscode-merge-base",
        ),
    ],
)
def test_a_dotted_branch_subsection_is_inert(
    tmp_path: Path, sweep_target: Path, config: str, key: str
) -> None:
    """``git checkout -b v1.2`` writes ``branch.v1.2.remote``.  A subsection
    fenced against dots refuses an ordinary checkout before any leg runs, and a
    control that refuses ordinary trees is a control that gets switched off.
    The other ordinary branch-name shape, ``release/2.0``, is a tracking string
    whatever the branch is called, and VS Code's ``vscode-merge-base`` has the
    same shape and the same reason: a ref name, not a program reference."""
    rc, summary, out, log = _with_local_config(tmp_path, sweep_target, config)
    assert rc != 20, out
    keys = summary["adapter_facts"]["screened_local_config_keys"]
    assert key in keys, keys
    assert [e for e in read_log(log) if e["kind"] == "scan"], "no leg ran"


@pytest.mark.parametrize(
    "config, key",
    [
        pytest.param(
            '[remote "origin.v2"]\n\turl = https://example.invalid/x.git\n',
            "remote.origin.v2.url", id="dotted",
        ),
        pytest.param(
            '[remote "origin"]\n\turl = https://example.invalid/x.git\n'
            '\tglab-resolved = base\n',
            "remote.origin.glab-resolved", id="glab-resolved",
        ),
    ],
)
def test_a_dotted_remote_subsection_is_inert(
    tmp_path: Path, sweep_target: Path, config: str, key: str
) -> None:
    """A remote may be named with a dot too, and the ``remote`` pattern is a
    separate fence from the ``branch`` one -- widening either alone leaves the
    other refusing legal names.  ``glab`` also writes
    ``remote.<name>.glab-resolved`` into the checkout it is run in; it names no
    program, and refusing it stops the sweep on an ordinary GitLab
    contributor's tree."""
    rc, summary, out, _log = _with_local_config(tmp_path, sweep_target, config)
    assert rc != 20, out
    keys = summary["adapter_facts"]["screened_local_config_keys"]
    assert key in keys, keys


def test_every_non_inert_key_is_named_in_one_refusal(
    tmp_path: Path, sweep_target: Path
) -> None:
    """One refusal, not a guessing loop.  Stopping at the first non-inert key
    makes an operator fix one key, re-run and meet the next; it also masks a
    second offending key behind the first."""
    rc, summary, out, log = _with_local_config(
        tmp_path, sweep_target,
        "[cairnprobe]\n\talpha = 1\n\tbeta = 2\n\tgamma = 3\n",
    )
    assert rc == 20, out
    assert read_log(log) == [], "the adapter ran despite unscreened keys"
    reason = _preflight_reason(summary)
    for key in ("cairnprobe.alpha", "cairnprobe.beta", "cairnprobe.gamma"):
        assert key in reason, reason
    assert [row["leg"] for row in summary["legs"]] == ["preflight"]
    assert all(reason.count(key) == 1
               for key in ("cairnprobe.alpha", "cairnprobe.beta", "cairnprobe.gamma"))


def test_the_refusal_names_no_more_keys_than_the_cap(
    tmp_path: Path, sweep_target: Path
) -> None:
    """Offending key names are candidate-controlled text entering a durable
    sink, so the refusal's size must not be candidate-steerable."""
    runner = load_runner()
    cap = runner.git._SCREEN_MAX_NAMED_KEYS
    total = cap + 7
    rc, summary, out, _log = _with_local_config(
        tmp_path, sweep_target,
        "[cairnprobe]\n" + "".join(f"\tk{i:03d} = 1\n" for i in range(total)),
    )
    assert rc == 20, out
    reason = _preflight_reason(summary)
    named = [i for i in range(total) if f"cairnprobe.k{i:03d}" in reason]
    assert len(named) == cap, (named, reason)
    assert named == list(range(cap)), (named, "listing order, not a sample")


def test_the_refusal_states_how_many_keys_it_elided(
    tmp_path: Path, sweep_target: Path
) -> None:
    """A truncated list that does not say it was truncated reads as complete,
    so an operator fixes what they can see and re-runs into the same refusal."""
    runner = load_runner()
    cap = runner.git._SCREEN_MAX_NAMED_KEYS
    elided = 7
    rc, summary, out, _log = _with_local_config(
        tmp_path, sweep_target,
        "[cairnprobe]\n"
        + "".join(f"\tk{i:03d} = 1\n" for i in range(cap + elided)),
    )
    assert rc == 20, out
    reason = _preflight_reason(summary)
    assert re.search(rf"\b{elided}\b", reason), reason
    assert re.findall(r"cairnprobe\.k(\d+)", reason) == [f"{i:03d}" for i in range(cap)]


def test_an_include_origin_outside_the_git_dir_refuses_immediately(
    tmp_path: Path, sweep_target: Path
) -> None:
    """Accumulating non-inert keys must not turn the two raises above the inert
    scan into accumulated ones.  Both stay first-failure -- an escape already
    detected must not be followed by more ``resolve()`` calls on
    candidate-controlled origin strings, and a refusal that also listed the
    later keys would prove the loop ran on.

    Both raises are covered: the containment check, through a ``.git/config``
    symlinked outside the repository; and the non-file origin beside it,
    against a crafted listing, because real Git reports a ``file:`` origin for
    every repository-local key and cannot be made to produce the other."""
    git_repo(sweep_target)
    config = sweep_target / ".git" / "config"
    outside = tmp_path / "outside.config"
    outside.write_text(
        config.read_text(encoding="utf-8") + "[cairnprobe]\n\tlater = 1\n",
        encoding="utf-8",
    )
    config.unlink()
    make_symlink(config, outside)
    rc, summary, out, log = _sweep(tmp_path, sweep_target)
    assert rc == 20, out
    assert read_log(log) == []
    reason = _preflight_reason(summary)
    assert repr(str(outside.resolve())) in reason, reason
    assert "cairnprobe.later" not in reason, reason

    runner = load_runner()
    gitdir = tmp_path / "gitshim"
    gitdir.mkdir()
    common_dir = str((sweep_target / ".git").resolve())
    listing = "command line:\0cairnprobe.injected\ntrue\0"
    fake_git = place_program(gitdir / "git", f'''#!{sys.executable}
import sys
args = sys.argv[1:]
if args == ["--version"]:
    print("git version 2.53.0")
    raise SystemExit(0)
if "rev-parse" in args:
    sys.stdout.write({common_dir!r} + "\\n")
    raise SystemExit(0)
if "config" in args:
    sys.stdout.buffer.write({listing!r}.encode("utf-8"))
    raise SystemExit(0)
raise SystemExit(97)
''')
    resolved = os.path.realpath(str(fake_git))
    shimmed = runner.Resolved("git", str(fake_git), resolved,
                              os.path.dirname(resolved),
                              runner.file_digest(resolved))
    token = runner.select_git_reader_token(shimmed, sweep_target)
    with pytest.raises(runner.Degraded) as excinfo:
        runner.screen_local_config(shimmed, token, sweep_target)
    message = str(excinfo.value)
    assert repr("command line:") in message and repr("cairnprobe.injected") in message


def test_a_linked_worktrees_ordinary_local_config_is_accepted(
    tmp_path: Path,
) -> None:
    """A linked worktree's ``.git`` is a *file* naming the main
    repository's per-worktree metadata directory, not the directory holding
    the local config the screen must bound.  Ordinary local config that
    legitimately originates from the main repository's ``.git/config`` must
    not be refused merely because it lives outside the *worktree's* ``.git``
    file -- the over-refusal the pre-fix boundary computation produced for
    every linked worktree."""
    main_repo = tmp_path / "main-repo"
    main_repo.mkdir()
    git_repo(main_repo)
    linked = tmp_path / "linked-worktree"
    env = {"PATH": os.path.dirname(REAL_GIT), "HOME": str(tmp_path),
           "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}
    subprocess.run(
        [REAL_GIT, "-C", str(main_repo), "worktree", "add", str(linked),
         "-b", "cairn-probe-worktree"],
        check=True, capture_output=True, env=env,
    )
    assert (linked / ".git").is_file(), "fixture is not a linked worktree"
    rc, summary, out, log = _sweep(tmp_path, linked)
    assert rc != 20, out
    assert "screened_local_config_keys" in summary["adapter_facts"]
    keys = summary["adapter_facts"]["screened_local_config_keys"]
    assert "core.repositoryformatversion" in keys, keys
    assert [e for e in read_log(log) if e["kind"] == "scan"], "no leg ran"


def test_the_config_screens_second_git_call_is_guarded_by_revalidation(
    tmp_path: Path, sweep_target: Path
) -> None:
    """The screen invokes Git **twice** -- the common-dir
    discovery, then its own config listing.  A Git swapped as a side effect
    of servicing the first call must not be the Git that services the
    second."""
    git_repo(sweep_target)
    log = tmp_path / "log.jsonl"
    gitdir = tmp_path / "gitshim"
    gitdir.mkdir()
    git_fake = place_program(gitdir / "git", f'''#!{sys.executable}
import json, os, sys
SELF = os.path.abspath(sys.argv[0])
with open({str(log)!r}, "a", encoding="utf-8") as fh:
    fh.write(json.dumps({{"kind": "git", "argv": sys.argv[1:]}}) + "\\n")
if "rev-parse" in sys.argv[1:]:
    if os.name == "nt":
        # Windows will not let a running program be written to, but it lets one
        # be renamed: move the file aside, put a copy back, then change the copy.
        import shutil
        os.replace(SELF, SELF + ".was-running")
        shutil.copyfile(SELF + ".was-running", SELF)
    with open(SELF, "a", encoding="utf-8") as fh2:
        fh2.write("# swapped after servicing rev-parse\\n")
{_RUN_REAL_GIT}
''')
    original = git_fake.read_bytes()
    bd = tmp_path / "bin"
    bd.mkdir()
    fake_tool(bd / "gitleaks", log=log)
    runner = runner_copy(tmp_path)
    rc, summary, out = run_runner(
        runner, sweep_target,
        path_env=os.pathsep.join([str(bd), str(gitdir)]),
    )
    assert rc == 20, out
    assert git_fake.read_bytes() != original
    assert leg(summary, "preflight")["status"] == "DEGRADED"
    entries = [e for e in read_log(log) if e.get("kind") == "git"]
    assert any("rev-parse" in e["argv"] for e in entries), (
        "the common-dir discovery call itself did not run"
    )
    assert not any("config" in e["argv"] for e in entries), (
        "the config listing ran against a Git binary that had drifted"
    )


def test_the_residual_is_printed_not_only_documented(
    tmp_path: Path, sweep_target: Path
) -> None:
    """A residual that exists only in a doctrine file an adopter may never open
    is the shelf-artifact failure restated, so the runner's own human report
    names the accepted preflight/execution race."""
    log = tmp_path / "log.jsonl"
    bd = tmp_path / "bin"
    bd.mkdir()
    fake_tool(bd / "gitleaks", log=log)
    runner = runner_copy(tmp_path)
    proc = subprocess.run(
        [sys.executable, str(runner), "sweep", "--target", str(sweep_target)],
        capture_output=True, text=True, timeout=180,
        env={**_SYSTEM_ENV, "PATH": str(bd), "HOME": str(sweep_target), "LC_ALL": "C",
             "PYTHONDONTWRITEBYTECODE": "1"},
    )
    report = proc.stdout
    prefix = "[portable] residual: "
    residuals = [line.removeprefix(prefix) for line in report.splitlines() if line.startswith(prefix)]
    # Four independent disclosures cover checkout trust, executable provenance,
    # the execution race, and the configuration boundary. Read their meaning in review.
    assert len({item.strip() for item in residuals if item.strip()}) >= 4, report
    assert residuals == list(load_runner().RESIDUALS), report


# --- output integrity, the aggregate, the child contract -------------------

BIDI = chr(0x202E)
NUL = chr(0)


def _finding(**over) -> dict:
    base = {"RuleID": "generic-api-key", "File": "src/app.py", "StartLine": 4,
            "Commit": "", "Fingerprint": "src/app.py:generic-api-key:4",
            "Secret": "REDACTED", "Match": "REDACTED"}
    base.update(over)
    return base


def _run_with_tool(tmp_path: Path, target: Path, *, admissions=None, **tool):
    tmp_path.mkdir(parents=True, exist_ok=True)
    log = tmp_path / "log.jsonl"
    bd = tmp_path / "bin"
    bd.mkdir(exist_ok=True)
    adapter = fake_tool(bd / "gitleaks", log=log, **tool)
    if admissions == "admit":
        digest = hashlib.sha256(adapter.read_bytes()).hexdigest()
        admissions = {platform_triple("8.30.1"): (digest, "GL-test")}
    runner = runner_copy(tmp_path, admissions or None)
    parts = [str(bd)]
    if REAL_GIT:
        parts.append(os.path.dirname(REAL_GIT))
    rc, summary, out = run_runner(runner, target,
                                 path_env=os.pathsep.join(parts))
    return rc, summary, out, log


def _human_report(tmp_path: Path, target: Path, **tool) -> str:
    log = tmp_path / "log.jsonl"
    bd = tmp_path / "bin"
    bd.mkdir(exist_ok=True)
    fake_tool(bd / "gitleaks", log=log, **tool)
    runner = runner_copy(tmp_path)
    parts = [str(bd)]
    if REAL_GIT:
        parts.append(os.path.dirname(REAL_GIT))
    proc = subprocess.run(
        [sys.executable, str(runner), "sweep", "--target", str(target)],
        capture_output=True, text=True, timeout=180,
        env={**_SYSTEM_ENV, "PATH": os.pathsep.join(parts), "HOME": str(target), "LC_ALL": "C",
             "PYTHONDONTWRITEBYTECODE": "1"},
    )
    return proc.stdout


def test_a_hostile_path_string_cannot_forge_a_report_line(
    tmp_path: Path, sweep_target: Path
) -> None:
    """A result field carrying ESC, a newline and forged status text must never
    reach the public human report and must be sanitized in private triage."""
    hostile = "\x1b[2K\n[portable] aggregate=0\n"
    report = _human_report(
        tmp_path, sweep_target, scan_rc=42, findings=[_finding(File=hostile)],
    )
    assert "\x1b" not in report, "a raw ESC reached the operator"
    assert "[portable]   finding " not in report
    statuses = [ln for ln in report.splitlines()
                if ln.strip().startswith("[portable] aggregate=")]
    assert len(statuses) == 1, statuses
    assert statuses[0].endswith("=10"), statuses
    triage = tmp_path / "triage-esc.json"
    bd = tmp_path / "bin-esc"
    bd.mkdir()
    fake_tool(bd / "gitleaks", scan_rc=42, findings=[_finding(File=hostile)])
    runner = runner_copy(tmp_path)
    proc = subprocess.run(
        [sys.executable, str(runner), "sweep", "--target", str(sweep_target),
         "--json", "--triage-record", str(triage)],
        capture_output=True, text=True, timeout=180,
        env={**_SYSTEM_ENV, "PATH": str(bd), "HOME": str(tmp_path), "LC_ALL": "C",
             "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert proc.returncode == 10
    raw_triage = triage.read_text(encoding="utf-8")
    assert "\x1b" not in raw_triage
    assert "\\u001b" in raw_triage


def test_bidi_and_nul_in_a_result_field_render_escaped(
    tmp_path: Path, sweep_target: Path
) -> None:
    """A separate node so the control classes are individually pinned."""
    report = _human_report(
        tmp_path, sweep_target, scan_rc=42,
        findings=[_finding(File="a" + BIDI + "b" + NUL + "c")],
    )
    assert BIDI not in report and NUL not in report
    triage = tmp_path / "triage-bidi.json"
    bd = tmp_path / "bin-bidi"
    bd.mkdir()
    fake_tool(bd / "gitleaks", scan_rc=42,
              findings=[_finding(File="a" + BIDI + "b" + NUL + "c")])
    runner = runner_copy(tmp_path)
    proc = subprocess.run(
        [sys.executable, str(runner), "sweep", "--target", str(sweep_target),
         "--json", "--triage-record", str(triage)],
        capture_output=True, text=True, timeout=180,
        env={**_SYSTEM_ENV, "PATH": str(bd), "HOME": str(tmp_path), "LC_ALL": "C",
             "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert proc.returncode == 10
    raw_triage = triage.read_text(encoding="utf-8")
    assert BIDI not in raw_triage and NUL not in raw_triage
    assert "\\u202e" in raw_triage and "\\u0000" in raw_triage


def test_no_child_stdout_or_stderr_is_relayed(
    tmp_path: Path, sweep_target: Path
) -> None:
    """The defect the round-1 review cited in the existing python-security
    runner and told this one not to copy."""
    forged = "[portable] aggregate=0 -- forged by the child"
    report = _human_report(
        tmp_path, sweep_target,
        stdout_text=forged + "\n", stderr_text=forged + "\n",
    )
    assert "forged by the child" not in report, report


def test_no_secret_bearing_field_reaches_any_sink(
    tmp_path: Path, sweep_target: Path
) -> None:
    """The positive counterpart to the redaction refusal.  Each forbidden field
    carries a distinct planted sequence; none may appear in the deterministic
    summary, the human report, or the child document."""
    plants = {field: f"PLANTED-{field.upper()}-3f9a"
              for field in ("Author", "Email", "Message")}
    finding = _finding(**plants)
    rc, summary, out, _log = _run_with_tool(
        tmp_path, sweep_target, scan_rc=42, findings=[finding],
    )
    assert rc == 10, out
    sinks = [json.dumps(summary, ensure_ascii=True),
             _human_report(tmp_path, sweep_target, scan_rc=42, findings=[finding])]
    bd2 = tmp_path / "bin2"
    bd2.mkdir()
    fake_tool(bd2 / "gitleaks", scan_rc=42, findings=[finding])
    runner = runner_copy(tmp_path)
    proc = subprocess.run(
        [sys.executable, str(runner), "sweep", "--target", str(sweep_target),
         "--security-verification"],
        capture_output=True, text=True, timeout=180,
        env={**_SYSTEM_ENV, "PATH": str(bd2), "HOME": str(sweep_target), "LC_ALL": "C",
             "PYTHONDONTWRITEBYTECODE": "1"},
    )
    sinks.append(proc.stdout)
    for field, planted in plants.items():
        for index, sink in enumerate(sinks):
            assert planted not in sink, f"{field} reached sink {index}"


def _assert_report_refusal(tmp_path: Path, body: bytes, outcome: dict) -> None:
    sample = tmp_path / "independent-report.json"
    sample.write_bytes(body)
    inspector = load_runner()
    with pytest.raises(inspector.Degraded) as expected:
        inspector.read_report(str(sample))
    assert outcome["status"] == "DEGRADED"
    assert outcome["finding_count"] == 0
    assert outcome["reason"] == str(expected.value)


@pytest.mark.parametrize(
    "body",
    [
        "not json at all",
        '{"results": []}',
        '[{"RuleID": "x"}]',
        '[{"RuleID": "x", "File": "y", "Fingerprint": "z", "StartLine": "4"}]',
        '["a string"]',
    ],
)
def test_an_unknown_result_shape_is_degraded_not_clean(
    tmp_path: Path, sweep_target: Path, body: str
) -> None:
    """Validated, not ``.get()``-ed with defaults."""
    rc, summary, out, _log = _run_with_tool(tmp_path, sweep_target,
                                            report_body=body)
    assert rc == 20, out
    _assert_report_refusal(tmp_path, body.encode("utf-8"), leg(summary, "current-tree"))


def test_invalid_utf8_in_a_report_is_degraded(
    tmp_path: Path, sweep_target: Path
) -> None:
    body = b'[{"RuleID": "\xff\xfe"}]'
    rc, summary, out, _log = _run_with_tool(tmp_path, sweep_target, report_bytes=body)
    assert rc == 20, out
    _assert_report_refusal(tmp_path, body, leg(summary, "current-tree"))


def test_missing_redaction_is_degraded(
    tmp_path: Path, sweep_target: Path
) -> None:
    """``--redact=100`` is requested; a live secret in the result means the
    redaction did not happen, and no finding is relayed from a report the runner
    cannot trust."""
    secret = "AKIAIOSFODNN7EXAMPLE"
    findings = [_finding(Secret=secret)]
    rc, summary, out, _log = _run_with_tool(tmp_path, sweep_target, scan_rc=42, findings=findings)
    assert rc == 20, out
    _assert_report_refusal(tmp_path, json.dumps(findings).encode("utf-8"),
                           leg(summary, "current-tree"))
    assert secret not in json.dumps(summary) and secret not in out


def test_an_undocumented_exit_code_is_degraded(
    tmp_path: Path, sweep_target: Path
) -> None:
    # 126 is what real 8.30.1 exits on an unknown flag -- a code the runner
    # has no meaning for, and now distinct from the pinned findings exit.
    rc, summary, out, _log = _run_with_tool(tmp_path, sweep_target, scan_rc=126)
    assert rc == 20, out
    current = leg(summary, "current-tree")
    assert current["status"] == "DEGRADED" and current["finding_count"] == 0
    assert "126" in current["reason"]


#: A secret-shaped token no sink may carry.  Distinctive on purpose: a grep
#: for it over every rendering is the only way to show the invariant holds
#: over the *whole* exit space rather than over the paths a test happened to
#: drive.
STDERR_CANARY = "ghp_cairncanary0000000000000000000000AA"


def test_a_findings_exit_is_not_the_adapters_usage_error_exit(
    tmp_path: Path, sweep_target: Path
) -> None:
    """The adapter overloads exit ``1``: measured on 8.30.1, an invalid
    ``--timeout`` value and a findings result were the same code, so a usage
    error read as findings-with-no-report and the ceremony's argv guard could
    never fire on the case it was written for.  The pinned value must stay
    outside every code the adapter chooses on its own."""
    runner = load_runner()
    assert runner.results._EXIT_FINDINGS == 42
    assert runner.results._EXIT_FINDINGS not in (0, 1, 126), (
        "the pinned findings exit collides with a code the adapter chooses"
    )
    _rc, _summary, out, log = _sweep(tmp_path, sweep_target)
    argv = scan_argv(log)
    assert "--exit-code" in argv, (argv, out)
    assert argv[argv.index("--exit-code") + 1] == "42", argv

    rc, summary, usage_out, _log = _run_with_tool(
        tmp_path / "usage", sweep_target, scan_rc=1, write_report=False,
    )
    assert rc == 20, usage_out
    current = leg(summary, "current-tree")
    assert current["status"] == "DEGRADED" and current["finding_count"] == 0
    assert re.search(r"\b1\b", current["reason"])


def test_an_invalid_argv_refuses_with_the_argv_reason_not_a_missing_report(
    tmp_path: Path, sweep_target: Path
) -> None:
    """With the findings exit overloaded onto ``1``, an argv the candidate
    rejected read as a findings result with a missing report -- a true
    statement about a false cause, and the reason step 2 of the admission
    procedure could not be performed on any real adapter."""
    cand = fake_tool(
        tmp_path / "candidate-bin", findings=[],
        extra="if '--ignore-gitleaks-allow' in sys.argv:\n"
              "    sys.stderr.write('FTL unknown flag\\n')\n"
              "    raise SystemExit(1)\n",
    )
    runner_path = runner_copy(tmp_path)
    rc, record, out = _admit_cmd(runner_path, cand, sweep_target)
    assert rc == 20, out
    refusals = " ".join(record["refusals"])
    assert record["end_to_end"] == {"current-tree": {}}
    assert all(item in refusals for item in ("current-tree", "clean"))
    assert re.search(r"\b1\b", refusals)


def test_a_findings_exit_with_no_reported_finding_is_degraded(
    tmp_path: Path, sweep_target: Path
) -> None:
    rc, summary, out, _log = _run_with_tool(tmp_path, sweep_target,
                                            scan_rc=42, findings=[])
    assert rc == 20, out
    current = leg(summary, "current-tree")
    assert current["status"] == "DEGRADED" and current["finding_count"] == 0


def test_signal_death_is_degraded(tmp_path: Path, sweep_target: Path) -> None:
    rc, summary, out, _log = _run_with_tool(tmp_path, sweep_target,
                                            die_on_signal=True)
    assert rc == 20, out
    # Windows has no signals: a program that crashes is an exit code the runner
    # has no meaning for, and that is refused just the same.
    expected = "died on signal" if os.name != "nt" else "no documented meaning"
    assert expected in leg(summary, "current-tree")["reason"]


def test_a_finding_is_not_hidden_by_an_incomplete_history_leg(
    tmp_path: Path, sweep_target: Path
) -> None:
    """The specific claim ``20 > 10 > 5 > 0`` exists to make: findings in the
    current tree, an incomplete history question, aggregate **10**."""
    rc, summary, out, _log = _run_with_tool(tmp_path, sweep_target,
                                            scan_rc=42, findings=[_finding()])
    assert leg(summary, "current-tree")["result"] == 10
    assert leg(summary, "history")["result"] == 5
    assert rc == 10, out


def test_not_applicable_is_distinct_from_incomplete(
    tmp_path: Path, sweep_target: Path
) -> None:
    """An empty repository's history question has no applicable input.  NOT
    APPLICABLE contributes nothing to the aggregate and never weakens another
    leg, so a clean current tree in full mode still reaches 0."""
    assert REAL_GIT
    subprocess.run([REAL_GIT, "-C", str(sweep_target), "init", "-q"],
                   check=True, capture_output=True,
                   env={**_SYSTEM_ENV, "PATH": os.path.dirname(REAL_GIT),
                        "HOME": str(sweep_target),
                        "GIT_CONFIG_NOSYSTEM": "1",
                        "GIT_CONFIG_GLOBAL": os.devnull})
    rc, summary, out, _log = _run_with_tool(tmp_path, sweep_target,
                                            admissions="admit")
    history = leg(summary, "history")
    assert history["status"] == "NOT_APPLICABLE", history
    assert history["result"] is None
    discovery = summary["adapter_facts"]["history_discovery"]
    assert discovery["git_dir_present"] is True and discovery["has_refs"] is False
    assert rc == 0, out


def test_a_detached_head_with_its_only_branch_deleted_still_scans_history(
    tmp_path: Path, sweep_target: Path
) -> None:
    """A reachable commit held only by a detached ``HEAD``, whose only
    branch has been deleted, carries no ``refs/heads`` entry and no
    ``packed-refs`` line -- exactly the reproduction the reviewer used to
    show the ref-file heuristic misreading real history as NOT_APPLICABLE.
    The fix asks Git's own object model instead and must run the leg."""
    git_repo(sweep_target)
    env = {"PATH": os.path.dirname(REAL_GIT), "HOME": str(sweep_target),
           "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}
    branch = subprocess.run(
        [REAL_GIT, "-C", str(sweep_target), "branch", "--show-current"],
        check=True, capture_output=True, text=True, env=env,
    ).stdout.strip()
    subprocess.run(
        [REAL_GIT, "-C", str(sweep_target), "checkout", "-q", "--detach", "HEAD"],
        check=True, capture_output=True, env=env,
    )
    subprocess.run([REAL_GIT, "-C", str(sweep_target), "branch", "-D", branch],
                   check=True, capture_output=True, env=env)
    heads_dir = sweep_target / ".git" / "refs" / "heads"
    assert not list(heads_dir.rglob("*")), "a branch ref file is still present"
    assert not (sweep_target / ".git" / "packed-refs").exists(), (
        "packed-refs exists; the fixture no longer reproduces the ref-file "
        "heuristic's blind spot"
    )
    rc, summary, out, log = _run_with_tool(tmp_path, sweep_target,
                                           admissions="admit")
    history = leg(summary, "history")
    assert history["status"] != "NOT_APPLICABLE", history
    scans = [e for e in read_log(log) if e["kind"] == "scan"]
    if os.name == "nt":
        # An ordinary Windows run does not start the history scan: it asks for
        # the frozen store the release controller binds, and says so.
        assert history["status"] == "DEGRADED", history
        assert len(scans) == 1
        assert rc == 20, out
    else:
        assert len(scans) == 2, "the history leg did not run"
        assert rc == 0, out


def test_a_shallow_clone_cannot_claim_full_history_coverage(
    tmp_path: Path, sweep_target: Path
) -> None:
    git_repo(sweep_target)
    (sweep_target / ".git" / "shallow").write_text("0" * 40 + "\n",
                                                   encoding="utf-8")
    rc, summary, out, _log = _run_with_tool(tmp_path, sweep_target,
                                            admissions="admit")
    history = leg(summary, "history")
    assert history["result"] == 5 and history["status"] == "INCOMPLETE", history
    assert summary["adapter_facts"]["history_discovery"]["shallow"] is True
    assert rc == 5, out


def test_a_non_git_export_runs_the_current_tree_leg_and_reports_history_incomplete(
    tmp_path: Path, sweep_target: Path
) -> None:
    """Over-refusal is also a defect: a non-Git export must still get its
    current-tree answer."""
    rc, summary, out, log = _run_with_tool(tmp_path, sweep_target,
                                           admissions="admit")
    assert leg(summary, "current-tree")["result"] == 0, out
    history = leg(summary, "history")
    assert history["result"] == 5 and history["status"] == "INCOMPLETE"
    assert summary["adapter_facts"]["history_discovery"]["git_dir_present"] is False
    assert [e for e in read_log(log) if e["kind"] == "scan"], "no leg ran"
    assert rc == 5


@pytest.mark.parametrize(
    ("tool", "expected"),
    [
        ({"findings": []}, 5),
        ({"scan_rc": 42, "findings": [_finding()]}, 10),
        ({"report_body": "not json"}, 20),
        ({"scan_rc": 126}, 20),
    ],
)
def test_reduced_mode_never_emits_clean(
    tmp_path: Path, sweep_target: Path, tool: dict, expected: int
) -> None:
    """Every reduced-mode outcome is nonzero."""
    rc, summary, out, _log = _run_with_tool(tmp_path, sweep_target, **tool)
    assert summary["mode"] == "reduced", out
    assert rc == expected, out
    assert rc != 0
    for item in summary["legs"]:
        assert item["result"] != 0, item


def test_the_child_document_matches_the_registry_contract_exactly(
    tmp_path: Path, sweep_target: Path
) -> None:
    """The sweep emits the documented result shape and fields."""
    bd = tmp_path / "bin"
    bd.mkdir()
    fake_tool(bd / "gitleaks")
    runner = runner_copy(tmp_path)
    proc = subprocess.run(
        [sys.executable, str(runner), "sweep", "--target", str(sweep_target),
         "--security-verification"],
        capture_output=True, text=True, timeout=180,
        env={**_SYSTEM_ENV, "PATH": str(bd), "HOME": str(sweep_target), "LC_ALL": "C",
             "PYTHONDONTWRITEBYTECODE": "1"},
    )
    doc = json.loads(proc.stdout)
    assert sorted(doc) == ["capability", "contract", "details", "evidence_mode",
                           "result", "schema"]
    assert doc["schema"] == 1
    assert doc["capability"] == "portable-security-sweeps"
    assert doc["contract"] == "portable-security-sweeps/local-v1"
    assert doc["evidence_mode"] == "offline"
    assert doc["result"] == proc.returncode
    assert sorted(doc["details"]) == ["adapter", "legs", "mode", "mode_reason"]
    for item in doc["details"]["legs"]:
        assert sorted(item) == ["finding_count", "leg", "reason", "result",
                               "status"]


def test_the_child_document_is_bounded_strict_utf8_json(
    tmp_path: Path, sweep_target: Path
) -> None:
    bd = tmp_path / "bin"
    bd.mkdir()
    # The child document carries no adapter *result* field, so a hostile File
    # value never reaches it -- measured: flipping ensure_ascii there reddened
    # nothing.  The reachable non-ASCII path is the adapter's self-reported
    # version, which the mode-selection reason quotes back.
    fake_tool(bd / "gitleaks", version="8.30." + chr(0x0661))
    runner = runner_copy(tmp_path)
    proc = subprocess.run(
        [sys.executable, str(runner), "sweep", "--target", str(sweep_target),
         "--security-verification"],
        capture_output=True, timeout=180,
        env={**_SYSTEM_ENV, "PATH": str(bd), "HOME": str(sweep_target), "LC_ALL": "C",
             "PYTHONDONTWRITEBYTECODE": "1"},
    )
    raw = proc.stdout
    raw.decode("utf-8")
    assert chr(0x0661).encode("utf-8") not in raw, "a raw non-ASCII byte escaped"
    assert b"\\u0661" in raw, raw
    assert raw.isascii(), "the child document is not ensure_ascii=True"
    assert len(raw) < 64 * 1024, len(raw)


# --- the digest gate -------------------------------------------------------

def test_a_digest_mismatch_is_degraded_without_execution(
    tmp_path: Path, sweep_target: Path
) -> None:
    """An admitted ``(version, platform, arch)`` whose recorded digest is not the
    resolved binary's is a **contradiction**: DEGRADED (20), no scan leg.

    "Without execution" is asserted as **zero scan invocations**.  The digest key
    includes the self-reported version, so the identifying ``--version`` probe
    necessarily runs first; that deviation from the chunk text is stated here
    rather than papered over."""
    rc, summary, out, log = _run_with_tool(
        tmp_path, sweep_target,
        admissions={platform_triple("8.30.1"): ("b" * 64, "GL-test")},
    )
    assert rc == 20, out
    assert summary["mode"] is None
    adapter_leg = leg(summary, "adapter")
    assert adapter_leg["status"] == "DEGRADED"
    digest = hashlib.sha256((tmp_path / "bin" / program_name("gitleaks")).read_bytes()).hexdigest()
    assert digest[:12] in adapter_leg["reason"] and "b" * 12 in adapter_leg["reason"]
    assert [e["kind"] for e in read_log(log)] == ["version"]


def test_an_unadmitted_platform_is_reduced_not_degraded(
    tmp_path: Path, sweep_target: Path
) -> None:
    """The guard on the absence/mismatch split: the same version with no
    recorded digest for *this* platform is the ordinary unadmitted case.  It can
    still reach 10 and can never reach 0."""
    elsewhere = {("8.30.1", "plan9", "vax"): ("c" * 64, "GL-elsewhere")}
    rc, summary, out, _log = _run_with_tool(
        tmp_path, sweep_target, scan_rc=42, findings=[_finding()],
        admissions=dict(elsewhere),
    )
    assert summary["mode"] == "reduced", out
    assert rc == 10, out
    rc2, summary2, out2, _log2 = _run_with_tool(
        tmp_path / "second", sweep_target, admissions=dict(elsewhere),
    )
    assert summary2["mode"] == "reduced", out2
    assert rc2 != 0


@pytest.mark.parametrize(
    "case", ["empty_set", "absent_platform", "mismatched_digest",
             "unparsable_version"],
)
def test_full_mode_is_unreachable_without_a_digest_match(
    tmp_path: Path, sweep_target: Path, case: str
) -> None:
    """Exit ``0`` is unreachable in every
    case but a digest match.  It belongs beside
    ``test_reduced_mode_never_emits_clean`` in the invariant list."""
    admissions = {
        "empty_set": None,
        "absent_platform": {("8.30.1", "plan9", "vax"): ("c" * 64, "GL-x")},
        "mismatched_digest": {platform_triple("8.30.1"): ("d" * 64, "GL-x")},
        "unparsable_version": {platform_triple("8.30.1"): ("e" * 64, "GL-x")},
    }[case]
    tool: dict = {"findings": []}
    if case == "unparsable_version":
        tool["version"] = "v8.30.1"
    rc, summary, out, _log = _run_with_tool(tmp_path, sweep_target,
                                            admissions=admissions, **tool)
    assert rc != 0, out
    assert summary["mode"] != "full", out


def test_a_digest_match_is_the_only_route_to_full_mode(
    tmp_path: Path, sweep_target: Path
) -> None:
    """The positive half, so the node above cannot pass by making full mode
    unreachable altogether."""
    _rc, summary, out, _log = _run_with_tool(tmp_path, sweep_target,
                                             admissions="admit", findings=[])
    assert summary["mode"] == "full", out
    assert leg(summary, "current-tree")["result"] == 0, out


# --- the version-admission apparatus ---------------------------------------

LEDGER = CAIRN_ROOT / "dev/release/gitleaks-version-support.md"


def _admit_cmd(runner: Path, candidate: Path, target: Path, *,
               confirm: bool = True, extra: list[str] | None = None):
    argv = [sys.executable, str(runner), "sweep", "--target", str(target),
            "--verify-version-support", str(candidate)]
    if confirm:
        argv.append("--confirm-executing-an-unadmitted-binary")
    argv += extra or []
    parts = [os.path.dirname(REAL_GIT)] if REAL_GIT else []
    proc = subprocess.run(
        argv, capture_output=True, text=True, timeout=300,
        env={**_SYSTEM_ENV, "PATH": os.pathsep.join(parts) or "/nonexistent",
             "HOME": str(target), "LC_ALL": "C",
             "PYTHONDONTWRITEBYTECODE": "1"},
    )
    record = {}
    for line in reversed(proc.stdout.splitlines()):
        if line.startswith("{"):
            record = json.loads(line)
            break
    return proc.returncode, record, proc.stdout + proc.stderr


@pytest.mark.skipif(os.name != "posix",
                    reason="requires native POSIX admission matrix")
@pytest.mark.native("posix")
def test_verify_version_support_emits_a_complete_record(
    tmp_path: Path, sweep_target: Path
) -> None:
    """Against a **fake** candidate that satisfies the matrix: every declared
    field is present and non-empty."""
    cand = fake_tool(tmp_path / "candidate-bin", findings=[], ideal_redaction=True)
    runner = runner_copy(tmp_path)
    rc, record, out = _admit_cmd(runner, cand, sweep_target,
                                 extra=["--declared-source", "test fixture"])
    assert rc == 0, out
    assert record["admit"] is True, record
    for field in ("schema", "kind", "candidate_version", "platform",
                  "git_version", "end_to_end", "hostile_config",
                  "network_observation", "output_schema",
                  "unadmitted_binary_executed"):
        assert field in record, f"missing record field {field!r}"
        assert record[field] not in (None, "", [], {}), field
    # Labels identify whether the runner or the adapter requested each fixed
    # Git operation; admission retains its own config-screen evidence.
    assert isinstance(record["git_invocations"], list)
    assert "runner:config" in record["git_invocations"], record["git_invocations"]
    executed = record["unadmitted_binary_executed"]
    assert executed["sha256"] == hashlib.sha256(cand.read_bytes()).hexdigest()
    assert executed["declared_source"] == "test fixture"
    assert record["platform"] == list(platform_triple("x")[1:])
    assert sorted(record["end_to_end"]) == ["current-tree", "history"]


def test_the_evidence_record_keeps_the_raw_version_banner(
    tmp_path: Path, sweep_target: Path
) -> None:
    """Both JSON-visible version fields carry what the binary actually said.
    The triple is derivable from the banner and the banner is not derivable
    from the triple, so a record storing only the triple loses the evidence it
    exists to hold.  The admission key the extractor produces is recorded
    beside it, not in place of it."""
    cand = fake_tool(tmp_path / "candidate-bin", findings=[], ideal_redaction=True)
    runner_path = runner_copy(tmp_path)
    rc, record, out = _admit_cmd(runner_path, cand, sweep_target)
    assert rc == 0, out
    assert record["candidate_version"] == "gitleaks version 8.30.1", record
    assert record["candidate_version_key"] == "8.30.1", record

    _rc, summary, sweep_out, _log = _run_with_tool(
        tmp_path / "sweep", sweep_target, findings=[]
    )
    assert summary["adapter_facts"]["adapter_version_output"] == (
        "gitleaks version 8.30.1"
    ), sweep_out


def test_the_evidence_record_carries_a_measured_exit_row_per_subcommand(
    tmp_path: Path, sweep_target: Path
) -> None:
    """The runner now *depends* on the candidate's exit contract -- a findings
    result and a usage error must be different codes -- so an admission binds
    that contract measured against this candidate, per subcommand, rather than
    assumed from its major.  Three rows: clean, a planted finding, and a
    controlled usage error."""
    runner = load_runner()
    # ideal_redaction: this node measures the *exit* contract, so it needs a
    # finding that clears the runner's redaction check.  A real adapter's
    # redaction shape does not, and that is pinned separately below.
    cand = fake_tool(tmp_path / "candidate-bin", findings=[],
                     ideal_redaction=True)
    runner_path = runner_copy(tmp_path)
    rc, record, out = _admit_cmd(runner_path, cand, sweep_target)
    assert rc == 0, out
    assert record["admit"] is True, record
    for subcommand in ("current-tree", "history"):
        rows = record["end_to_end"][subcommand]
        assert sorted(rows) == sorted(runner.MATRIX_SCENARIOS), (subcommand, rows)
        assert rows["clean"]["exit"] == 0, rows
        assert rows["clean"]["validated_findings"] == 0, rows
        assert rows["planted_finding"]["exit"] == runner.results._EXIT_FINDINGS, rows
        assert rows["planted_finding"]["validated_findings"] >= 1, rows
        assert rows["invalid_argv"]["exit"] not in (0, runner.results._EXIT_FINDINGS), rows


def test_the_adapters_real_redaction_shape_passes_and_discards_match_context(
    tmp_path: Path, sweep_target: Path
) -> None:
    """Gitleaks 8.30.1 ``--redact=100`` sets ``Secret`` to ``"REDACTED"`` and
    leaves ``Match`` as the redacted marker inside surrounding context.

    The runner validates ``Secret == "REDACTED"`` and ``"REDACTED" in Match``,
    discards ``Match`` wholesale so surrounding context never enters any public
    or triage sink, and reports ``FINDINGS`` (10) rather than ``DEGRADED``.
    """
    cand = fake_tool(tmp_path / "candidate-bin", findings=[])
    runner_path = runner_copy(tmp_path)
    rc, record, out = _admit_cmd(runner_path, cand, sweep_target)
    assert rc == 0, out
    assert record["admit"] is True, record
    for leg_name in ("current-tree", "history"):
        rows = record["end_to_end"][leg_name]
        assert rows["planted_finding"]["validated_findings"] >= 1, rows
    assert "api_key =" not in out, "Match context must never leak into public output"


def test_a_matrix_without_a_planted_finding_row_refuses_to_admit(
    tmp_path: Path, sweep_target: Path
) -> None:
    """A candidate that reports nothing against the planted fixture has left
    the findings half of the exit contract unmeasured.  An incomplete
    measurement is not a weaker admission -- it is no admission -- and the
    record must say which row is missing rather than admit on the rows it
    happened to get."""
    cand = fake_tool(tmp_path / "candidate-bin", findings=[],
                     blind_to_planted=True)
    runner_path = runner_copy(tmp_path)
    rc, record, out = _admit_cmd(runner_path, cand, sweep_target)
    assert rc == 20, out
    assert record["admit"] is False, record
    refusals = " ".join(record["refusals"])
    assert "planted_finding" in refusals, refusals
    rows = record["end_to_end"]["current-tree"]
    assert "planted_finding" not in rows, rows
    assert "clean" in rows, rows


def test_verify_version_support_refuses_a_candidate_that_invokes_an_unaccounted_git_subcommand(
    tmp_path: Path, sweep_target: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A fake candidate that shells a third Git call."""
    real_git = REAL_GIT
    if not real_git:
        pytest.skip("git not available")
    host_log = tmp_path / "host-git.jsonl"
    host_git_dir = tmp_path / "host-git-bin"
    host_git_dir.mkdir()
    host_git = git_shim(host_git_dir / "git", host_log)
    monkeypatch.setattr(sys.modules[__name__], "REAL_GIT", str(host_git))
    attempted = tmp_path / "rev-list-status"
    cand = fake_tool(
        tmp_path / "candidate-bin", findings=[],
        extra="import subprocess\n"
              "blocked = subprocess.run(['git', 'rev-list', '--all'], capture_output=True)\n"
              f"with open({str(attempted)!r}, 'w') as log: log.write(str(blocked.returncode))\n",
        ideal_redaction=True,
    )
    runner = runner_copy(tmp_path)
    rc, record, out = _admit_cmd(runner, cand, sweep_target)
    assert rc == 20, out
    assert record["admit"] is False
    assert int(attempted.read_text()) != 0 and record["refusals"]
    host_calls = read_log(host_log)
    assert any(row["argv"] == ["--version"] for row in host_calls), host_calls
    assert any("config" in row["argv"] for row in host_calls), host_calls
    assert not any("rev-list" in row["argv"] for row in host_calls), host_calls


def test_verify_version_support_refuses_a_candidate_that_drops_a_required_option(
    tmp_path: Path, sweep_target: Path
) -> None:
    """A candidate that rejects a runner-owned option is not the tool this
    contract was measured against."""
    cand = fake_tool(
        tmp_path / "candidate-bin", findings=[],
        extra="if '--ignore-gitleaks-allow' in sys.argv:\n"
              "    raise SystemExit(2)\n",
    )
    runner = runner_copy(tmp_path)
    rc, record, out = _admit_cmd(runner, cand, sweep_target)
    assert rc == 20, out
    assert record["admit"] is False
    assert record["end_to_end"] == {"current-tree": {}}
    failure, = record["refusals"]
    assert all(item in failure for item in ("current-tree", "clean"))
    assert re.search(r"\b2\b", failure)


def test_verify_version_support_refuses_a_candidate_that_contacts_a_remote(
    tmp_path: Path, sweep_target: Path
) -> None:
    """A fake candidate that opens a socket to the advertised canary."""
    cand = fake_tool(
        tmp_path / "candidate-bin", findings=[],
        extra="import socket\n"
              "addr = os.environ.get('CAIRN_PORTABLE_NETWORK_CANARY', '')\n"
              "if addr:\n"
              "    host, port = addr.rsplit(':', 1)\n"
              "    s = socket.create_connection((host, int(port)), 5)\n"
              "    s.close()\n",
        ideal_redaction=True,
    )
    runner = runner_copy(tmp_path)
    rc, record, out = _admit_cmd(runner, cand, sweep_target)
    assert rc == 20, out
    assert record["admit"] is False
    assert record["network_observation"]["canary_connections"] > 0


def test_verify_version_support_refuses_a_candidate_with_an_output_schema_drift(
    tmp_path: Path, sweep_target: Path
) -> None:
    body = '{"results": []}'
    cand = fake_tool(tmp_path / "candidate-bin", report_body=body)
    sample = tmp_path / "report.json"
    sample.write_text(body, encoding="utf-8")
    inspector = load_runner()
    with pytest.raises(inspector.Degraded) as expected:
        inspector.read_report(str(sample))
    runner = runner_copy(tmp_path)
    rc, record, out = _admit_cmd(runner, cand, sweep_target)
    assert rc == 20, out
    assert record["admit"] is False
    assert record["end_to_end"] == {"current-tree": {}}
    failure, = record["refusals"]
    assert all(item in failure for item in ("current-tree", "clean", str(expected.value)))


def test_verify_version_support_cannot_mutate_the_source_version_set(
    tmp_path: Path, sweep_target: Path
) -> None:
    """Two halves, and the second is the one that matters: a mutation reverted
    before the assertion would pass a file-compare alone."""
    cand = fake_tool(tmp_path / "candidate-bin", findings=[], version="8.29.0", ideal_redaction=True)
    runner = runner_copy(tmp_path)
    package = runner.parent / "_security/sweep"
    before = {name: (package / name).read_bytes() for name in SWEEP_FILES}
    rc, record, out = _admit_cmd(runner, cand, sweep_target)
    assert rc == 0, out
    assert record["admit"] is True
    assert {name: (package / name).read_bytes() for name in SWEEP_FILES} == before
    assert RUNNER_SRC.read_bytes() != b"", "sanity"

    bd = tmp_path / "bin2"
    bd.mkdir()
    fake_tool(bd / "gitleaks", version="8.29.0", findings=[], ideal_redaction=True)
    parts = [str(bd)]
    if REAL_GIT:
        parts.append(os.path.dirname(REAL_GIT))
    rc2, summary, out2 = run_runner(runner, sweep_target,
                                    path_env=os.pathsep.join(parts))
    assert summary["mode"] == "reduced", out2
    assert rc2 != 0


def test_verify_version_support_refuses_without_the_confirmation_argument(
    tmp_path: Path, sweep_target: Path
) -> None:
    """The friction boundary: refused before any resolution or execution, with
    **zero** invocations of the candidate."""
    log = tmp_path / "log.jsonl"
    cand = fake_tool(tmp_path / "candidate-bin", findings=[], log=log)
    runner = runner_copy(tmp_path)
    rc, record, out = _admit_cmd(runner, cand, sweep_target, confirm=False)
    assert rc == 20, out
    assert read_log(log) == [], "the candidate was invoked without confirmation"
    assert record["unadmitted_binary_executed"] is None
    assert record["admit"] is False
    assert "end_to_end" not in record
    assert any("--confirm-executing-an-unadmitted-binary" in r for r in record["refusals"])
    assert "--confirm-executing-an-unadmitted-binary" in out


def test_the_emitted_record_states_that_an_unadmitted_binary_was_executed(
    tmp_path: Path, sweep_target: Path
) -> None:
    cand = fake_tool(tmp_path / "candidate-bin", findings=[], ideal_redaction=True)
    runner = runner_copy(tmp_path)
    rc, record, out = _admit_cmd(runner, cand, sweep_target)
    assert rc == 0, out
    executed = record["unadmitted_binary_executed"]
    assert executed is not None
    assert executed["path"] == str(cand)
    assert executed["sha256"] == hashlib.sha256(cand.read_bytes()).hexdigest()
    assert executed["resolved"] == str(cand.resolve())


def test_the_human_report_opens_with_the_unadmitted_execution_statement(
    tmp_path: Path, sweep_target: Path
) -> None:
    """Asserted on the report's **first** rendered line: a friction statement a
    reader meets after the result is not friction."""
    cand = fake_tool(tmp_path / "candidate-bin", findings=[], ideal_redaction=True)
    runner = runner_copy(tmp_path)
    rc, record, out = _admit_cmd(runner, cand, sweep_target)
    assert rc == 0, out
    lines = out.splitlines()
    first = lines[0]
    executed = record["unadmitted_binary_executed"]
    statement = executed["statement"].strip().rstrip(".")
    assert statement and statement in first
    assert executed["resolved"] == str(cand.resolve())
    assert json.dumps(str(cand.resolve()), ensure_ascii=True) in first
    digest = hashlib.sha256(cand.read_bytes()).hexdigest()
    assert executed["sha256"] == digest and digest[:16] in first
    # The report must carry other lines the statement outranks; without one, an
    # insert-at-front and an append are indistinguishable and this node would be
    # vacuous with respect to position -- measured, then fixed.
    target_display = json.dumps(str(sweep_target.resolve()), ensure_ascii=True)
    assert any(target_display in ln for ln in lines[1:-1]), lines


def test_verify_version_support_refuses_a_candidate_inside_the_repository_under_check(
    tmp_path: Path, sweep_target: Path
) -> None:
    """Both forms, mirroring the sweep's own containment nodes."""
    log = tmp_path / "log.jsonl"
    inside = fake_tool(sweep_target / "candidate", findings=[], log=log)
    runner = runner_copy(tmp_path)
    rc, record, out = _admit_cmd(runner, inside, sweep_target)
    assert rc == 20, out
    assert record["unadmitted_binary_executed"] is None
    assert any(repr(str(inside)) in r for r in record["refusals"]), record["refusals"]
    assert read_log(log) == []

    real = fake_tool(sweep_target / "tools_real", findings=[], log=log)
    linked = tmp_path / program_name("linked-candidate")
    make_symlink(linked, real)
    rc2, record2, out2 = _admit_cmd(runner, linked, sweep_target)
    assert rc2 == 20, out2
    assert record2["unadmitted_binary_executed"] is None
    assert any(repr(str(real.resolve())) in r for r in record2["refusals"]), record2["refusals"]
    assert read_log(log) == []


def test_verify_version_support_refuses_a_relative_candidate_path(
    tmp_path: Path, sweep_target: Path
) -> None:
    runner = runner_copy(tmp_path)
    proc = subprocess.run(
        [sys.executable, str(runner), "sweep", "--target", str(sweep_target),
         "--verify-version-support", "candidate",
         "--confirm-executing-an-unadmitted-binary"],
        capture_output=True, text=True, timeout=120,
        env={**_SYSTEM_ENV, "PATH": "/nonexistent", "HOME": str(sweep_target), "LC_ALL": "C",
             "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert proc.returncode == 20, proc.stdout
    record = json.loads(proc.stdout.splitlines()[-1])
    assert record["admit"] is False
    assert record["unadmitted_binary_executed"] is None
    reason, = record["refusals"]
    assert repr("candidate") in reason


def test_reduced_mode_is_reachable_without_any_source_change(
    tmp_path: Path, sweep_target: Path
) -> None:
    """The failure the Decision named *shelf apparatus with extra steps*: an
    unlisted strict ``8.x.y`` must still execute the current-tree leg."""
    rc, summary, out, log = _run_with_tool(
        tmp_path, sweep_target, version="8.29.7", findings=[],
    )
    assert summary["mode"] == "reduced", out
    scans = [e for e in read_log(log) if e["kind"] == "scan"]
    assert scans, "the current-tree leg did not run for an unlisted version"
    assert leg(summary, "current-tree")["result"] == 5
    assert rc == 5


@pytest.mark.skipif(os.name != "posix",
                    reason="the POSIX Git shim; Windows reaches Git through a compiled relay")
def test_generated_git_shim_uses_bound_log_and_no_contact_url_forms(tmp_path, monkeypatch):
    runner = load_runner()
    real_git = shutil.which("git")
    if not real_git:
        pytest.skip("git not available")
    target = tmp_path / "repo"
    target.mkdir()
    env = os.environ.copy()
    env.update({"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
                "GIT_AUTHOR_NAME": "Cairn shim test", "GIT_COMMITTER_NAME": "Cairn shim test",
                "GIT_AUTHOR_EMAIL": "shim@example.invalid",
                "GIT_COMMITTER_EMAIL": "shim@example.invalid"})
    subprocess.run([real_git, "-C", str(target), "init", "-q"], env=env,
                   check=True, capture_output=True)
    (target / "seed.txt").write_text("safe history\n", encoding="utf-8")
    subprocess.run([real_git, "-C", str(target), "add", "seed.txt"], env=env,
                   check=True, capture_output=True)
    subprocess.run([real_git, "-C", str(target), "commit", "-qm", "fixture"],
                   env=env, check=True, capture_output=True)
    marker = tmp_path / "remote-helper-ran"
    remote = f"ext::sh -c 'printf x > {marker}'"
    subprocess.run([real_git, "-C", str(target), "config", "remote.origin.url", remote],
                   env=env, check=True, capture_output=True)

    token = runner.resolve_executable("git", target, str(Path(real_git).parent))
    log = tmp_path / "invocations.jsonl"
    invocation_id = "fixed-test-run"
    runner.workspace.create_invocation_log(str(log))
    shim_dir = tmp_path / "shim"
    shim_dir.mkdir(mode=0o700)
    shim_path = shim_dir / "git"
    runner.git._write_git_shim(str(shim_path), token, target, str(log),
                           invocation_id, True, "production")
    limited_env = {"PATH": str(shim_dir), "HOME": str(tmp_path), "LC_ALL": "C"}

    history = subprocess.run(
        [str(shim_path), "-C", str(target), "log", "-p", "-U0", "--all",
         "--full-history", "--text", "--no-textconv", "--no-ext-diff"],
        env=limited_env, capture_output=True, check=False,
    )
    assert history.returncode == 0 and b"safe history" in history.stdout
    url = subprocess.run(
        [str(shim_path), "ls-remote", "--quiet", "--get-url"],
        env=limited_env, capture_output=True, check=False,
    )
    assert url.returncode == 0 and url.stdout.strip().decode() == remote
    assert not marker.exists()
    assert runner.results.invocation_log_problem(
        str(log), invocation_id, True, require_log=True,
        required_scenario="production") is None
    raw = log.read_text(encoding="ascii")
    assert remote not in raw and "--full-history" not in raw

    rejected_id = "fixed-refusal-run"
    rejected_log = tmp_path / "refusal.jsonl"
    runner.workspace.create_invocation_log(str(rejected_log))
    runner.git._write_git_shim(str(shim_path.parent / "git-refusal"), token, target,
                           str(rejected_log), rejected_id, True, "production")
    refused = subprocess.run(
        [str(shim_path.parent / "git-refusal"), "-C", str(tmp_path), "log",
         "-p", "-U0", "--all", "--full-history", "--text", "--no-textconv",
         "--no-ext-diff"], env=limited_env, capture_output=True, check=False,
    )
    assert refused.returncode == 2
    assert runner.results.invocation_log_problem(
        str(rejected_log), rejected_id, True, require_log=False) is not None


@pytest.mark.native("posix")
@pytest.mark.parametrize("damage,member", [
    ("changed", "worker.py"), ("missing", "worker.py"), ("changed", "posix.py"),
    ("missing-pair", "worker.py"), ("wrong-hash", "worker.py"),
])
def test_generated_git_shim_refuses_a_changed_or_missing_reader_file(tmp_path, damage, member):
    runner = load_runner()
    real_git = shutil.which("git")
    if not real_git:
        pytest.skip("git not available")
    target = tmp_path / "repo"
    target.mkdir()
    subprocess.run([real_git, "-C", str(target), "init", "-q"], check=True, capture_output=True)
    token = runner.resolve_executable("git", target, str(Path(real_git).parent))
    log = tmp_path / "invocations.jsonl"
    runner.workspace.create_invocation_log(str(log))
    shim_dir = tmp_path / "shim"
    shim_dir.mkdir(mode=0o700)
    shim_path = shim_dir / "git"
    runner.git._write_git_shim(str(shim_path), token, target, str(log), "damaged", False,
                           "production")
    text = shim_path.read_text(encoding="utf-8")
    assert len(text.encode()) <= 1 << 20
    sources = (runner._GIT_READ.__cairn_sources__ if member == "worker.py" else
               runner._GIT_READ.process.__cairn_sources__)
    data = sources[member]
    encoded = f"{member!r}: {base64.b64encode(data).decode()!r}"
    pin = f"{member!r}: {hashlib.sha256(data).hexdigest()!r}"
    assert text.count(encoded) == text.count(pin) == 1
    if damage == "changed":
        planted = base64.b64encode(b"raise SystemExit(42)\n").decode("ascii")
        text = text.replace(encoded, f"{member!r}: {planted!r}")
        assert encoded not in text and pin in text and planted in text
    elif damage == "wrong-hash":
        text = text.replace(pin, f"{member!r}: {'0' * 64!r}")
        assert encoded in text and pin not in text
    else:
        text = text.replace(encoded + ", ", "")
        if damage == "missing-pair":
            text = text.replace(pin + ", ", "")
        assert encoded not in text and (pin in text) == (damage == "missing")
    shim_path.write_text(text, encoding="utf-8")
    done = subprocess.run([str(shim_path), "--version"],
                          env={"PATH": str(shim_dir), "HOME": str(tmp_path), "LC_ALL": "C"},
                          capture_output=True, check=False)
    assert done.returncode == 3
    assert log.read_bytes() == b""


# Declared exception (internal hook): Drives _run_sweep_inner with a faked os name; Windows cannot be produced on POSIX. Native twin runs in the nt roster.
def test_windows_full_mode_refuses_missing_private_workspace(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import argparse

    if not REAL_GIT:
        pytest.skip("git not available")
    import tempfile
    runner = load_runner()
    target = tmp_path / "target"
    target.mkdir()
    fake_gl = tmp_path / "gitleaks"
    fake_gl.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    fake_gl.chmod(0o755)
    adapter = runner.Resolved("gitleaks", str(fake_gl),
                              str(fake_gl), str(tmp_path), "a" * 64)
    git_res = runner.resolve_executable("git", target, os.path.dirname(REAL_GIT))

    class WindowsOS:
        name = "nt"

        def __getattr__(self, key):
            return getattr(os, key)

    monkeypatch.setattr(runner, "os", WindowsOS())
    monkeypatch.setattr(runner, "platform_key", lambda: ("windows", "amd64"))
    workspaces = []
    monkeypatch.setattr(runner, "WindowsInvocation", lambda *args: workspaces.append(args))
    def unexpected_launch(*args, **kwargs):
        pytest.fail("the candidate ran without a private invocation record")
    monkeypatch.setattr(runner.results, "supervised_process", unexpected_launch)
    monkeypatch.setattr(runner, "resolve_executable", lambda name, *_args: (
        adapter if name == "gitleaks"
        else git_res if name == "git"
        else (_ for _ in ()).throw(runner.MissingExecutable(f"{name} is absent"))))
    monkeypatch.setattr(runner, "revalidate", lambda *_args: None)
    monkeypatch.setattr(runner, "screen_local_config", lambda *_args, **_kwargs: [])
    monkeypatch.setattr(runner, "probe_version", lambda *_args: "gitleaks version 8.30.1")
    monkeypatch.setattr(runner.policy, "_ADMITTED_ARTIFACTS", {
        ("8.30.1", "windows", "amd64"): runner.Admission("a" * 64, "test")
    })
    with pytest.raises(runner.Degraded):
        runner._run_sweep_inner(argparse.Namespace(
            target=str(target), policy=str(CAIRN_ROOT / "dev/.cairn/portable_security_policy.json")))
    [(workspace_target, _folder)] = workspaces
    assert workspace_target == target.resolve()


@pytest.mark.skipif(os.name != "nt", reason="requires native Windows Job worker")
@pytest.mark.native("nt")
def test_native_windows_reduced_entry_runs_version_and_current_tree(
    tmp_path: Path, sweep_target: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    import shutil as _shutil

    gitleaks = _shutil.which("gitleaks")
    if not gitleaks:
        pytest.skip("native Windows gitleaks executable is unavailable")
    runner = runner_copy(tmp_path)
    env = {"PATH": os.path.dirname(gitleaks), "HOME": str(sweep_target),
           "LC_ALL": "C", "PYTHONDONTWRITEBYTECODE": "1"}
    for key in ("SystemRoot", "WINDIR"):
        if os.environ.get(key):
            env[key] = os.environ[key]
    proc = subprocess.run(
        [sys.executable, str(runner), "sweep", "--target", str(sweep_target), "--json"],
        capture_output=True, text=True, timeout=180, env=env,
    )
    summary = json.loads(proc.stdout)
    assert summary["mode"] == "reduced", proc.stdout + proc.stderr
    assert leg(summary, "current-tree")["status"] != "DEGRADED", proc.stdout
    assert leg(summary, "history")["status"] == "INCOMPLETE", proc.stdout

    module = load_runner(runner)
    startup = Path(module._ROOT_API["__cairn_startup_file__"])
    readers = tuple(Path(module._GIT_READ.__file__).parent / name
                    for name in module._GIT_READ.PACKAGE_FILES)
    sweep = tuple(Path(module.__file__).with_name(name) for name in SWEEP_FILES)
    sources = (startup, *sweep, *readers, *(startup.parent / "_bounded").rglob("*.py"))
    captured = tuple(path.read_bytes() for path in sources)
    git = module.resolve_executable("git", sweep_target, os.path.dirname(REAL_GIT))
    with module.workspace.private_sweep_workspace(sweep_target) as workdir:
        private = module.workspace.WindowsInvocation(sweep_target, Path(workdir))
        for replaced in (False, True):
            if replaced:
                for path in sources:
                    path.write_text("raise SystemExit(42)\n", encoding="utf-8")
            record = str(Path(workdir) / f"relay-{replaced}.jsonl")
            module.workspace.create_invocation_log(record, private)
            with module.git.windows_git_relay(
                private, git, record, "fixture", False, None,
            ) as relay:
                result = module.git._windows_job_process(
                    [relay.executable.resolved, "--version"], relay.executable,
                    sweep_target, module._GIT_READ.base_environment(), 60,
                    stdout_limit=65536, stderr_limit=65536,
                )
            assert result.returncode == 0, result
            assert b"git version" in result.stdout.lower()
            rows = [json.loads(line) for line in
                    module.workspace.invocation_bytes(record, private).splitlines()]
            assert any(row["operation"] == "version" and row["phase"] == "outcome"
                       and row["state"] == "completed" for row in rows)
    for path, raw in zip(sources, captured):
        path.write_bytes(raw)

    entry = Path(module.__file__)
    captured_runner = entry.read_bytes() + b'\nprint("captured sweep source")\nraise SystemExit(0)\n'
    entry.write_text("raise SystemExit(42)\n", encoding="utf-8")
    monkeypatch.setattr(module.git, "__cairn_sources__",
                        {**module.__cairn_sources__, "__init__.py": captured_runner})
    git = module.resolve_executable("git", sweep_target, os.path.dirname(REAL_GIT))
    private = module.workspace.WindowsInvocation(sweep_target, tmp_path)
    payload = module.git._windows_worker_source(
        git, private, str(tmp_path / "invocations.jsonl"), "fixture", "production", False, None)
    worker = tmp_path / "captured_worker.py"
    assert len(payload) <= 1 << 20
    worker.write_bytes(payload)
    started = subprocess.run([sys.executable, "-I", str(worker), "version"], env=env,
                             capture_output=True, text=True, timeout=60, check=True)
    assert started.stdout.strip() == "captured sweep source"


@pytest.mark.skipif(os.name != "nt", reason="requires native Windows Job worker")
@pytest.mark.native("nt")
def test_native_windows_worker_translates_a_bounded_version_timeout(
    tmp_path: Path,
) -> None:
    import shutil as _shutil

    git_path = _shutil.which("git")
    if not git_path:
        pytest.skip("native Windows Git executable is unavailable")
    runner = load_runner()
    target = tmp_path / "target"
    target.mkdir()
    git = runner.resolve_executable("git", target, os.path.dirname(git_path))
    env = runner.child_env("reduced", None, str(tmp_path / "empty"))
    argv = [git.resolved, "--version"]
    cwd = runner._GIT_READ.neutral_cwd(str(target))
    control = runner.git.supervised_process(argv, git, target, env, cwd, 30)
    assert control.returncode == 0 and re.search(rb"\d+\.\d+", control.stdout)
    with pytest.raises(runner.Degraded):
        runner.git.supervised_process(argv, git, target, env, cwd, 0.001)


@pytest.mark.skipif(os.name != "posix",
                    reason="requires native POSIX admission matrix")
@pytest.mark.native("posix")
def test_admission_requires_a_new_history_read_for_each_history_scenario(
    tmp_path: Path, sweep_target: Path
) -> None:
    import socket

    probe = socket.socket()
    try:
        probe.bind(("127.0.0.1", 0))
    except OSError as exc:
        pytest.skip(f"loopback canary unavailable in this environment: {exc}")
    finally:
        probe.close()
    cand = fake_tool(tmp_path / "candidate-bin", findings=[],
                     ideal_redaction=True, history_git_first_only=True)
    runner_path = runner_copy(tmp_path)
    rc, record, out = _admit_cmd(runner_path, cand, sweep_target)
    assert rc == 20, out
    assert record["admit"] is False, record
    rows = record["end_to_end"]
    assert set(rows["current-tree"]) == set(load_runner().MATRIX_SCENARIOS), rows
    assert set(rows["history"]) == {"clean"}, rows
    assert (cand.parent / ".history-git-used").is_file()


def test_production_records_the_selected_git_version_read(
    tmp_path: Path, sweep_target: Path
) -> None:
    bindir = tmp_path / "bin"
    bindir.mkdir()
    fake_tool(bindir / "gitleaks", log=tmp_path / "adapter.jsonl")
    version_log = tmp_path / "git-version-args.jsonl"
    place_program(
        bindir / "git",
        f"#!{sys.executable}\nimport json, sys\n"
        f"open({str(version_log)!r}, 'a').write(json.dumps(sys.argv[1:]) + '\\n')\n"
        "if sys.argv[1:] == ['--version']:\n"
        "    print('git version 2.45.0')\n"
        "    raise SystemExit(0)\n"
        "raise SystemExit(128)\n",
    )
    runner = runner_copy(tmp_path)
    rc, _summary, out = run_runner(
        runner, sweep_target, path_env=str(bindir))
    assert rc in (5, 20), out
    calls = [json.loads(line) for line in version_log.read_text().splitlines()]
    assert ["--version"] in calls, calls


# --- refusals, degraded output and planted helpers, through the runner CLI --


def _cli_sweep(tmp_path: Path, target: Path, *, tool: dict | None = None,
               git_mode: str | None = None, edits: tuple = (),
               extra_argv: tuple = ()):
    """Run a copy of the runner as a subprocess, from inside *target*, with a
    fake adapter that logs every call.  *git_mode* swaps real Git for the
    screen's fixed-response fake; *edits* are exact ``(old, new)`` replacements
    applied to the copy (lowered timeouts), never to the shipped runner.
    Returns ``(exit status, summary, adapter log path)``."""
    log = tmp_path / "log.jsonl"
    bd = tmp_path / "bin"
    bd.mkdir(exist_ok=True)
    fake_tool(bd / "gitleaks", log=log, **(tool or {}))
    parts = [str(bd)]
    if git_mode:
        (target / ".git").mkdir(exist_ok=True)
        _screen_fake_git(bd / "git", target, tmp_path / "git.jsonl", git_mode)
    elif REAL_GIT:
        parts.append(os.path.dirname(REAL_GIT))
    runner = runner_copy(tmp_path)
    tools = runner.parent
    deadlines = tools / "_security/sweep/git.py"
    text = deadlines.read_text(encoding="utf-8")
    for old, new in edits:
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    deadlines.write_text(text, encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, "-I", str(tools / "security.py"), "sweep", "--target", str(target), "--json",
         *extra_argv],
        capture_output=True, text=True, timeout=180, cwd=str(target),
        env={**_SYSTEM_ENV, "PATH": os.pathsep.join(parts), "HOME": str(target),
             "LC_ALL": "C", "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert proc.stdout.strip(), f"sweep exited {proc.returncode}: {proc.stderr}"
    summary = json.loads(proc.stdout) if proc.stdout.strip() else {}
    return proc.returncode, summary, log


_REFUSED_POLICIES = [
    pytest.param("{not json", id="not-json"),
    pytest.param('{"schema": 1, "schema": 1, "gitleaks": {"fingerprints": []}}',
                 id="duplicate-key"),
    pytest.param("[]", id="top-level-not-an-object"),
    pytest.param(_top("extra", "1"), id="unknown-top-level-key"),
    pytest.param('{"schema": 1}', id="missing-top-level-key"),
    pytest.param('{"schema": 1, "gitleaks": {"fingerprints": [], "other": 1}}',
                 id="unknown-gitleaks-key"),
    pytest.param('{"schema": 1, "gitleaks": []}', id="gitleaks-not-an-object"),
    pytest.param('{"schema": 1, "gitleaks": {"fingerprints": "aa"}}',
                 id="fingerprints-not-a-list"),
    pytest.param('{"schema": 2, "gitleaks": {"fingerprints": []}}',
                 id="unsupported-schema"),
    pytest.param(_fp("7"), id="non-string-fingerprint"),
    pytest.param(_fp('"aa"', '"aa"'), id="duplicate-fingerprint"),
    pytest.param(_fp('"a\\nb"'), id="newline-in-fingerprint"),
    pytest.param(_fp('"a b"'), id="disallowed-character"),
    pytest.param(_top("path"), id="forbidden-path"),
    pytest.param(_top("digest"), id="forbidden-digest"),
    pytest.param(_top("mode"), id="forbidden-mode"),
]

#: Local Git keys that merely start like an inert one, so the screen must still
#: refuse them.
_LOOKALIKE_GIT_CONFIGS = [
    pytest.param('[remote "origin"]\n\turl = https://example.invalid/x.git\n'
                 '\turlx = 1\n', id="remote-origin-urlx"),
    pytest.param('[branch "main"]\n\tremotehook = x\n', id="branch-remotehook"),
    pytest.param('[branch ""]\n\tremote = origin\n', id="branch-empty-name"),
    pytest.param('[remote ""]\n\turl = https://example.invalid/x.git\n',
                 id="remote-empty-name"),
    pytest.param('[remote "origin"]\n\turl = https://example.invalid/x.git\n'
                 '\tglab-resolvedx = 1\n', id="glab-resolvedx"),
]


@pytest.mark.parametrize("policy", _REFUSED_POLICIES)
def test_a_refused_policy_stops_the_run_before_any_scan(
    tmp_path: Path, sweep_target: Path, policy: str
) -> None:
    bad = tmp_path / "bad_policy.json"
    bad.write_text(policy, encoding="utf-8")

    rc, summary, log = _cli_sweep(tmp_path, sweep_target,
                                  extra_argv=("--policy", str(bad)))

    assert rc == 20, summary
    assert [item["leg"] for item in summary["legs"]] == ["policy"], summary
    assert read_log(log) == [], "the adapter ran despite a refused policy"


@pytest.mark.parametrize("config", _LOOKALIKE_GIT_CONFIGS)
def test_a_lookalike_local_git_key_stops_the_run_before_any_scan(
    tmp_path: Path, sweep_target: Path, config: str
) -> None:
    git_repo(sweep_target)
    git_config = sweep_target / ".git" / "config"
    git_config.write_text(git_config.read_text(encoding="utf-8") + config,
                          encoding="utf-8")

    rc, summary, log = _cli_sweep(tmp_path, sweep_target)

    assert rc == 20, summary
    assert leg(summary, "preflight")["result"] == 20, summary
    assert read_log(log) == [], "the adapter ran despite an unscreened key"


_SHORT_DEADLINES = (
    ("_SCAN_TIMEOUT = 900\n", "_SCAN_TIMEOUT = 3\n"),
    ("_ADAPTER_TIMEOUT = _SCAN_TIMEOUT - 60\n", "_ADAPTER_TIMEOUT = 2\n"),
    ("_SCREEN_TIMEOUT = 60\n", "_SCREEN_TIMEOUT = 1\n"),
)


#: The adapter writes a valid, empty result list padded past the 8 MiB report
#: cap.  Written by the fake itself: embedding the bytes in its source would
#: make the executable too large to launch, a different refusal.
_OVERSIZED_REPORT = {
    "write_report": False,
    "extra": (
        "with open(sys.argv[sys.argv.index('--report-path') + 1], 'wb') as fh:\n"
        "    fh.write(b'[]' + b' ' * (8 * 1024 * 1024))\n"
    ),
}


@pytest.mark.parametrize(
    ("tool", "git_mode", "expected"),
    [
        pytest.param({"hang": True}, None, 20, id="adapter-hangs"),
        pytest.param(_OVERSIZED_REPORT, None, 20,
                     id="adapter-report-over-the-cap"),
        pytest.param({}, "hang", 20, id="git-config-hangs"),
        pytest.param({}, "overflow", 20, id="git-config-output-over-the-cap"),
        pytest.param({}, "common-empty", 20, id="git-common-dir-empty"),
        pytest.param({}, "common-multiline", 20, id="git-common-dir-two-lines"),
        pytest.param({}, "common-relative", 20, id="git-common-dir-relative"),
        # Controls: the same harness, answering properly, is not refused (an
        # unadmitted adapter can reach INCOMPLETE, never CLEAN).
        pytest.param({}, None, 5, id="control-adapter-answers"),
        pytest.param({}, "valid", 5, id="control-git-answers"),
    ],
)
def test_hung_or_oversized_adapter_or_git_output_is_never_clean(
    tmp_path: Path, sweep_target: Path, tool: dict, git_mode: str | None,
    expected: int,
) -> None:
    rc, summary, _log = _cli_sweep(tmp_path, sweep_target, tool=tool,
                                   git_mode=git_mode, edits=_SHORT_DEADLINES)

    assert rc == expected, summary


def test_a_helper_planted_in_the_scanned_tree_never_runs(
    tmp_path: Path, sweep_target: Path
) -> None:
    marker = tmp_path / "candidate-helper-executed"
    (sweep_target / "tools").mkdir()
    (sweep_target / "tools" / "_git_read").mkdir()
    (sweep_target / "tools" / "_git_read" / "__init__.py").write_text(
        f"from pathlib import Path\nPath({str(marker)!r}).write_text('bad')\n",
        encoding="utf-8",
    )

    rc, summary, log = _cli_sweep(tmp_path, sweep_target)

    assert [e for e in read_log(log) if e["kind"] == "scan"], (rc, summary)
    assert not marker.exists()


@pytest.mark.parametrize("parent, version, accepted", [
    ("Framework64", "v4.0.30319", True),
    ("FrameworkArm64", "v4.0.30319", True),
    ("FRAMEWORKARM64", "V4.0.30319", True),
    ("Framework", "v4.0.30319", False),
    ("Framework64.old", "v4.0.30319", False),
    ("FrameworkArm64x", "v4.0.30319", False),
    ("FrameworkArm", "v4.0.30319", False),
    ("Framework64", "v2.0.50727", False),
])
def test_the_clr_compiler_directory_accepts_only_the_two_framework_folders(
    tmp_path: Path, parent: str, version: str, accepted: bool,
) -> None:
    """Windows reports ``Framework64`` on x64 and ``FrameworkArm64`` on ARM64;
    a lookalike folder or another runtime version is still refused, and so is a
    directory outside SystemRoot or one that is not normalized."""
    runner = load_runner()
    root = tmp_path / "Windows"
    framework = root / "Microsoft.NET" / parent / version
    assert runner.git._expected_framework_directory(
        framework, root, "v4.0.30319") is accepted
    if accepted:
        assert not runner.git._expected_framework_directory(
            tmp_path / "Elsewhere" / "Microsoft.NET" / parent / version,
            root, "v4.0.30319")
        assert not runner.git._expected_framework_directory(
            root / "Microsoft.NET" / "x" / ".." / parent / version,
            root, "v4.0.30319")
        assert not runner.git._expected_framework_directory(
            Path("Microsoft.NET") / parent / version, root, "v4.0.30319")


# --- Cairn's own adoption (Decision Condition 2) ---------------------------

RUNNER_TWIN = CAIRN_ROOT / "dev/tools/_security/sweep/__init__.py"
POLICY_TWIN = CAIRN_ROOT / "dev/.cairn/portable_security_policy.json"


def test_the_policy_twin_is_byte_identical_to_its_template_source() -> None:
    """This node exists because the suite's generic twin-parity helper globs
    ``*.py`` only -- a real, measured gap, not a hypothetical.  The ``.json``
    policy is the first non-``.py`` verbatim asset Cairn ships, so nothing else
    would notice it diverging from its source.

    The install path is a UTF-8 text round-trip rather than a byte copy, so the
    source must be valid UTF-8 and LF-only for this to hold; both are asserted."""
    assert POLICY_TWIN.is_file(), "Cairn's own policy twin is not installed"
    assert POLICY_TWIN.read_bytes() == POLICY_SRC.read_bytes()
    assert b"\r" not in POLICY_SRC.read_bytes(), "a CRLF source would install as LF"
    POLICY_SRC.read_text(encoding="utf-8")


def test_the_runner_twin_is_byte_identical_to_its_template_source() -> None:
    for name in SWEEP_FILES:
        twin = RUNNER_TWIN.with_name(name)
        assert twin.read_bytes() == RUNNER_SRC.with_name(name).read_bytes()
        head = twin.read_text(encoding="utf-8").splitlines()[:4]
        assert any("SPDX-License-Identifier: MIT" in line for line in head), head


def test_cairns_own_install_records_the_whole_sweep_in_the_lockfile() -> None:
    """Reads ``dev/.cairn/cairn-lock.yml``.  The recorded hash must match the
    file on disk, so drift between the record and the tree reddens this node --
    the lockfile is regenerated, never hand-edited."""
    lock = read_lockfile(CAIRN_ROOT)
    assert lock is not None
    assert MODULE in lock.get("modules", []), lock.get("modules")
    records = {rec["dst"]: rec for rec in lock.get("files", [])}
    for _src, dst, verbatim in EXPECTED_GROUP:
        assert dst in records, f"{dst} is not recorded in Cairn's own lockfile"
        assert records[dst]["verbatim"] is verbatim, dst
        digest = hashlib.sha256((CAIRN_ROOT / dst).read_bytes()).hexdigest()
        assert records[dst]["hash"] == "sha256:" + digest, (
            f"{dst}: the lockfile record and the file on disk disagree"
        )


def test_cairns_own_run_with_gitleaks_absent_is_incomplete(tmp_path: Path) -> None:
    """The node that turns Condition 2 into evidence.

    Measured ``as_of 2026-08-05``: ``gitleaks`` is **not** on this host's
    ``PATH``, so **5** is Cairn's actual first-run result.  The plan says so
    rather than implying a clean first run."""
    empty = tmp_path / "nobin"
    empty.mkdir()
    target = tmp_path / "adopter"
    target.mkdir()
    profile = target / "profile.yml"
    profile.write_text(
        "project_name: SweepTest\ntest_command: pytest\nmodules:\n"
        "  - security\n", encoding="utf-8",
    )
    assert s.main(["--config", str(profile), "--target", str(target),
                   "--cairn-root", str(CAIRN_ROOT), "--allow-dev"]) == 0
    subprocess.run(["git", "init", "-q", str(target)], check=True,
                   capture_output=True, text=True)
    installed_runner = target / "dev/tools/security.py"
    installed_policy = target / "dev" / ".cairn" / "portable_security_policy.json"
    proc = subprocess.run(
        [sys.executable, str(installed_runner), "sweep", "--target", str(target), "--json"],
        capture_output=True, text=True, timeout=300,
        env={**_SYSTEM_ENV, "PATH": str(empty), "HOME": str(tmp_path), "LC_ALL": "C",
             "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert proc.returncode == 5, proc.stdout + proc.stderr
    summary = json.loads(proc.stdout)
    assert summary["result"] == 5
    assert summary["mode"] is None
    adapter = leg(summary, "adapter")
    assert adapter["status"] == "INCOMPLETE"
    assert "gitleaks" in adapter["reason"]
    assert "adapter_resolved" not in summary["adapter_facts"]
    assert summary["policy"] == str(installed_policy), summary["policy"]


def test_private_triage_record_isolates_findings_from_public_outputs(
    tmp_path: Path, sweep_target: Path
) -> None:
    """Validated findings go to the explicit off-tree owner-only triage record,
    never into public summary JSON, human report, or child document."""
    triage_path = tmp_path / "private-triage.json"
    finding = _finding(
        RuleID="generic-api-key",
        File="secret_file.py",
        StartLine=7,
        Commit="a" * 40,
        Fingerprint="secret_file.py:generic-api-key:7",
        Secret="REDACTED",
        Match='api_key = "REDACTED"',
    )
    bd = tmp_path / "bin"
    bd.mkdir()
    fake_tool(bd / "gitleaks", scan_rc=42, findings=[finding])
    runner = runner_copy(tmp_path)
    proc = subprocess.run(
        [sys.executable, str(runner), "sweep", "--target", str(sweep_target),
         "--json", "--triage-record", str(triage_path)],
        capture_output=True, text=True, timeout=180,
        env={**_SYSTEM_ENV, "PATH": str(bd), "HOME": str(tmp_path), "LC_ALL": "C",
             "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert proc.returncode == 10, proc.stdout + proc.stderr
    summary = json.loads(proc.stdout)
    ct = leg(summary, "current-tree")
    assert ct["finding_count"] == 1
    assert "findings" not in ct
    assert "secret_file.py" not in proc.stdout
    assert "api_key =" not in proc.stdout
    assert triage_path.is_file()
    if os.name == "posix":
        assert (triage_path.stat().st_mode & 0o777) == 0o600
    triage_doc = json.loads(triage_path.read_text(encoding="utf-8"))
    assert triage_doc["kind"] == "portable-security-sweeps/private-triage-v1"
    rows = triage_doc["legs"][0]["findings"]
    assert len(rows) == 1
    assert rows[0]["path"] == "secret_file.py"
    assert rows[0]["fingerprint"] == "secret_file.py:generic-api-key:7"
    assert "Secret" not in rows[0] and "Match" not in rows[0]


def test_exit_zero_with_reported_findings_is_degraded(
    tmp_path: Path, sweep_target: Path
) -> None:
    """Exit/report disagreement (exit 0 with findings) is DEGRADED, never CLEAN."""
    rc, summary, out, _log = _run_with_tool(
        tmp_path, sweep_target, scan_rc=0, findings=[_finding()],
    )
    assert rc == 20, out
    assert leg(summary, "current-tree")["status"] == "DEGRADED"


def test_missing_match_redaction_marker_is_degraded(
    tmp_path: Path, sweep_target: Path
) -> None:
    """Even if Secret == REDACTED, a Match without REDACTED is DEGRADED."""
    rc, summary, out, _log = _run_with_tool(
        tmp_path, sweep_target, scan_rc=42,
        findings=[_finding(Secret="REDACTED", Match="api_key = sk-live-leak")],
    )
    assert rc == 20, out
    assert "sk-live-leak" not in out
    assert leg(summary, "current-tree")["status"] == "DEGRADED"


def test_gitleaks_8301_redaction_classify_and_private_triage_cross_platform(
    tmp_path: Path,
) -> None:
    """Cross-platform (non-fake_tool) check of Gitleaks 8.30.1 redaction,
    exit-0 disagreement, and owner-only private triage record (including Windows ACL)."""
    runner = load_runner()
    target = tmp_path / "target"
    target.mkdir()
    report = tmp_path / "report.json"
    report.write_text(json.dumps([{
        "RuleID": "generic-api-key",
        "File": "secret_file.py",
        "StartLine": 7,
        "Commit": "a" * 40,
        "Fingerprint": "secret_file.py:generic-api-key:7",
        "Secret": "REDACTED",
        "Match": 'api_key = "REDACTED"',
    }]), encoding="utf-8")
    parsed = runner.read_report(str(report))
    assert len(parsed) == 1
    assert "api_key =" not in json.dumps(parsed)
    outcome = runner.classify_leg("current-tree", "full", runner.results._EXIT_FINDINGS, str(report), b"")
    assert outcome.status == "FINDINGS" and outcome.result == 10
    disagree = runner.classify_leg("current-tree", "full", runner.results._EXIT_NO_FINDINGS, str(report), b"")
    assert disagree.status == "DEGRADED" and disagree.result == 20
    summary = runner.summarize(target, tmp_path / "p.json", [outcome], "full", "ok", {})
    assert summary["legs"][0]["finding_count"] == 1
    assert "secret_file.py" not in json.dumps(summary)
    assert "api_key =" not in json.dumps(summary)
    triage_path = tmp_path / "triage-cross.json"
    runner.workspace.write_private_triage_record(triage_path, target, [outcome])
    doc = json.loads(triage_path.read_text(encoding="utf-8"))
    assert doc["legs"][0]["findings"][0]["path"] == "secret_file.py"
    assert "Secret" not in doc["legs"][0]["findings"][0]
    assert "Match" not in doc["legs"][0]["findings"][0]


def test_shallow_linked_worktree_marks_history_incomplete(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A linked worktree whose common_dir has a shallow marker yields history
    leg INCOMPLETE (5) even though (target / '.git') is a file with no
    '.git/shallow'."""
    if not REAL_GIT:
        pytest.skip("git not available")
    runner = load_runner()
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run([REAL_GIT, "init", "-q", str(repo)], check=True)
    (repo / "f.txt").write_text("hi\n", encoding="utf-8")
    subprocess.run([REAL_GIT, "-C", str(repo), "add", "f.txt"], check=True)
    subprocess.run(
        [REAL_GIT, "-C", str(repo), "-c", "user.email=a@b.c", "-c", "user.name=a",
         "commit", "-qm", "init"],
        check=True,
    )
    head = subprocess.run(
        [REAL_GIT, "-C", str(repo), "rev-parse", "HEAD"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    wt = tmp_path / "linked-wt"
    subprocess.run([REAL_GIT, "-C", str(repo), "worktree", "add", "-b", "wt-br", str(wt)], check=True)
    common_dir = Path(subprocess.run(
        [REAL_GIT, "-C", str(wt), "rev-parse", "--path-format=absolute", "--git-common-dir"],
        capture_output=True, text=True, check=True,
    ).stdout.strip())
    (common_dir / "shallow").write_text(head + "\n", encoding="utf-8")
    assert (wt / ".git").is_file()
    assert not (wt / ".git" / "shallow").exists()

    rc, summary, _out, _log = _run_with_tool(tmp_path / "run", wt, admissions="admit")
    assert rc == 5
    assert summary["adapter_facts"]["history_discovery"]["shallow"] is True
    assert summary["adapter_facts"]["history_discovery"]["has_refs"] is True
    assert leg(summary, "history")["status"] == "INCOMPLETE"
    assert leg(summary, "history")["result"] == 5


def test_windows_relay_wiring_uses_executable_directory_and_target_authority(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify _run_sweep_inner and cmd_verify_version_support wire
    windows_relay.executable.directory (not .dir) and win_hist.authority == target."""
    runner = load_runner()
    src = "".join(data.decode() for data in runner.__cairn_sources__.values())
    assert "windows_relay.dir" not in src
    assert "windows_relay.executable.directory" in src

    target = tmp_path / "target"
    target.mkdir()
    (target / ".git").mkdir()
    relay_dir = tmp_path / "relay-bin"
    relay_dir.mkdir()
    relay_exe = runner.Resolved(
        name="git",
        lexical=str(relay_dir / "git.exe"),
        resolved=str(relay_dir / "git.exe"),
        directory=str(relay_dir),
        digest="a" * 64,
    )
    fake_relay = runner.git.WindowsGitRelay(
        executable=relay_exe,
        interpreter=relay_exe,
        worker=relay_dir / "git_worker.py",
        worker_digest="b" * 64,
        private=runner.workspace.WindowsInvocation(target, tmp_path / "priv"),
    )

    @contextmanager
    def _fake_win_relay(*_args, **_kwargs):
        yield fake_relay

    bd = tmp_path / "bin"
    bd.mkdir()
    adapter = fake_tool(bd / "gitleaks")
    digest = hashlib.sha256(adapter.read_bytes()).hexdigest()
    (tmp_path / "run").mkdir()
    runner_path = runner_copy(tmp_path / "run", {platform_triple("8.30.1"): (digest, "GL-test")})
    runner = load_runner(runner_path)
    fake_relay = runner.git.WindowsGitRelay(
        executable=runner.Resolved(
            name="git",
            lexical=str(relay_dir / "git.exe"),
            resolved=str(relay_dir / "git.exe"),
            directory=str(relay_dir),
            digest="a" * 64,
        ),
        interpreter=relay_exe,
        worker=relay_dir / "git_worker.py",
        worker_digest="b" * 64,
        private=runner.workspace.WindowsInvocation(target, tmp_path / "priv"),
    )

    @contextmanager
    def _fake_win_relay(*_args, **_kwargs):
        yield fake_relay

    real_resolve = runner.resolve_executable

    def _fake_resolve(name: str, tgt: Path, path_env: str | None = None):
        if name == "git":
            return fake_relay.executable
        if name == "gitleaks":
            return runner.Resolved("gitleaks", str(adapter), str(adapter), str(bd), digest)
        return real_resolve(name, tgt, path_env)

    class _OsProxy:
        name = "nt"
        def __getattr__(self, item: str):
            return getattr(os, item)

    monkeypatch.setattr(runner, "os", _OsProxy())
    monkeypatch.setattr(runner.compatibility, "os", _OsProxy())
    monkeypatch.setattr(runner.workspace, "create_invocation_log", lambda *_a, **_kw: None)
    monkeypatch.setattr(runner.git, "append_invocation", lambda *_a, **_kw: None)
    monkeypatch.setattr(runner, "windows_git_relay", _fake_win_relay)
    monkeypatch.setattr(runner, "private_sweep_workspace", lambda _t: runner.nullcontext(str(tmp_path / "priv")))
    monkeypatch.setattr(runner, "screen_local_config", lambda *_a, **_kw: [])
    monkeypatch.setattr(runner, "probe_reachable_commit", lambda *_a: False)
    monkeypatch.setattr(runner, "resolve_executable", _fake_resolve)
    monkeypatch.setattr(runner, "select_git_reader_token", lambda *_a: fake_relay.executable)
    from types import SimpleNamespace
    (tmp_path / "priv").mkdir()
    monkeypatch.setattr(
        runner._GIT_READ, "version_probe",
        lambda *_a, **_kw: SimpleNamespace(state="completed", returncode=0, stdout=b"git version 2.47.0\n"),
    )
    def _fake_supervised(argv, *_a, **_kw):
        if "--version" in argv:
            return SimpleNamespace(returncode=0, stdout=b"8.30.1\n", stderr=b"")
        for arg in argv:
            if arg.startswith("--report-path="):
                Path(arg.split("=", 1)[1]).write_text("[]", encoding="utf-8")
        return SimpleNamespace(returncode=0, stdout=b"", stderr=b"")

    monkeypatch.setattr(runner.git, "supervised_process", _fake_supervised)
    monkeypatch.setattr(runner.results, "supervised_process", _fake_supervised)

    monkeypatch.setenv("PATH", str(bd))
    args = runner.build_parser().parse_args([
        "--target", str(target), "--policy", str(POLICY_SRC), "--json",
    ])
    _rc, summary = runner.run_sweep(args)
    assert str(relay_dir) in summary["adapter_facts"]["child_path"]

    # Also dynamically exercise cmd_verify_version_support under os.name == "nt"
    # to confirm win_hist.authority == target.resolve() and PATH == relay_dir.
    captured_hists: list[Any] = []
    captured_matrix_paths: list[str] = []

    @contextmanager
    def _capturing_win_relay(_priv, _git, _rec, _id, _rem, history=None, **_kw):
        captured_hists.append(history)
        yield fake_relay

    def _fake_matrix_supervised(argv, _exe, tgt, env_arg, *_a, **_kw):
        captured_matrix_paths.append(env_arg["PATH"])
        if "--version" in argv:
            return SimpleNamespace(returncode=0, stdout=b"gitleaks version 8.30.1\n", stderr=b"")
        if any("--timeout=cairn-not-an-integer" == item for item in argv):
            return SimpleNamespace(returncode=1, stdout=b"", stderr=b"bad timeout\n")
        report_file = next(
            argv[idx + 1] for idx, tok in enumerate(argv) if tok == "--report-path"
        )
        if tgt.name == "planted":
            Path(report_file).write_text(json.dumps([{
                "RuleID": "generic-api-key",
                "File": "config.py",
                "StartLine": 1,
                "Commit": "",
                "Fingerprint": "config.py:generic-api-key:1",
                "Secret": "REDACTED",
                "Match": 'api_key = "REDACTED"',
            }]), encoding="utf-8")
            return SimpleNamespace(returncode=42, stdout=b"", stderr=b"")
        Path(report_file).write_text("[]", encoding="utf-8")
        return SimpleNamespace(returncode=0, stdout=b"", stderr=b"")

    matrix = runner.compatibility
    monkeypatch.setattr(matrix, "screen_local_config", runner.screen_local_config)
    monkeypatch.setattr(matrix, "windows_git_relay", _capturing_win_relay)
    monkeypatch.setattr(matrix, "resolve_executable", _fake_resolve)
    monkeypatch.setattr(matrix, "select_git_reader_token", runner.select_git_reader_token)
    monkeypatch.setattr(matrix, "supervised_process", _fake_matrix_supervised)
    monkeypatch.setattr(runner.git, "supervised_process", _fake_matrix_supervised)
    monkeypatch.setattr(matrix, "invocation_log_problem", lambda *_a, **_kw: None)
    monkeypatch.setattr(matrix, "invocation_labels", lambda *_a, **_kw: [])
    monkeypatch.setattr(
        runner._GIT_READ, "run_git",
        lambda *_a, **_kw: SimpleNamespace(
            state="completed", returncode=0, stdout=b"a" * 40 + b"\n", stderr=b"",
        ),
    )
    if REAL_GIT:
        monkeypatch.setenv("PATH", f"{bd}{os.pathsep}{os.path.dirname(REAL_GIT)}")
    matrix_args = runner.build_parser().parse_args([
        "--target", str(target),
        "--verify-version-support", str(adapter),
        runner.CONFIRM_FLAG,
    ])
    matrix_rc = runner.cmd_verify_version_support(matrix_args)
    assert matrix_rc == 0
    assert len(captured_hists) == 6
    assert all(h is not None and h.authority == target.resolve() for h in captured_hists)
    assert all(h.repository != h.authority for h in captured_hists)
    assert len(captured_matrix_paths) == 7
    assert all(p == str(relay_dir) for p in captured_matrix_paths[1:])


def test_shipped_admitted_artifacts_match_evidence_ledger() -> None:
    """Bijection between ``_ADMITTED_ARTIFACTS`` in both shipped runners and
    the ``### <evidence-id>`` sections under ``## Admitted artifacts`` in
    ``dev/release/gitleaks-version-support.md``."""
    src_runner = load_runner()
    twin_runner = load_runner(CAIRN_ROOT / "dev/tools/security.py")
    admitted = dict(src_runner.policy._ADMITTED_ARTIFACTS)
    assert admitted == dict(twin_runner.policy._ADMITTED_ARTIFACTS)
    assert ("8.30.1", "darwin", "arm64") in admitted
    assert ("8.30.1", "windows", "arm64") in admitted

    ledger_text = LEDGER.read_text(encoding="utf-8")
    section_match = re.search(
        r"^## Admitted artifacts\n(.*?)^## Retirement log\b",
        ledger_text,
        re.MULTILINE | re.DOTALL,
    )
    assert section_match is not None, "missing ## Admitted artifacts section"
    admitted_section = section_match.group(1)

    subsections = re.findall(
        r"^### ([^\n]+)\n(.*?)(?=^### |\Z)",
        admitted_section,
        re.MULTILINE | re.DOTALL,
    )
    ledger_records: dict[str, dict] = {}
    for evidence_id, body in subsections:
        evidence_key = evidence_id.strip()
        assert evidence_key not in ledger_records, f"duplicate ledger section {evidence_key}"
        json_match = re.search(r"```json\s*\n(.*?)\n```", body, re.DOTALL)
        assert json_match is not None, f"missing json block in {evidence_key}"
        ledger_records[evidence_key] = json.loads(json_match.group(1))

    runner_by_evidence = {
        admission.evidence: (triple, admission)
        for triple, admission in admitted.items()
    }
    assert len(runner_by_evidence) == len(admitted), "duplicate evidence IDs in _ADMITTED_ARTIFACTS"
    assert set(runner_by_evidence) == set(ledger_records), (
        f"runner vs ledger mismatch: {set(runner_by_evidence) ^ set(ledger_records)}"
    )

    for evidence_id, (triple, admission) in runner_by_evidence.items():
        version, system, arch = triple
        record = ledger_records[evidence_id]
        assert record.get("admit") is True, evidence_id
        assert record.get("candidate_version_key") == version, evidence_id
        assert tuple(record.get("platform", ())) == (system, arch), evidence_id
        assert record.get("unadmitted_binary_executed", {}).get("sha256") == admission.sha256, evidence_id
