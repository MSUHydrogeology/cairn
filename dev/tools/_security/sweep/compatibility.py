# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Measure the compatibility of an explicitly authorized candidate scanner."""
from __future__ import annotations

import os
import secrets
import shutil
import subprocess
from contextlib import contextmanager, nullcontext
from pathlib import Path
from typing import Any, Iterator, NamedTuple

from . import _GIT_READ
from .policy import (
    Degraded, Resolved, _IGNORE_FILENAME, extract_version, file_digest, is_inside,
    platform_key, refuse_candidate_ignore_files, resolve_executable,
)
from .workspace import WindowsInvocation, Workspace, materialize_workspace
from .git import (
    WindowsFrozenHistory, _COUNTED_GIT_CONFIG, _SCAN_TIMEOUT, _SCREEN_TIMEOUT, child_env,
    _VERSION_TIMEOUT, materialize_sweep_git_shim, probe_version, recorded_read,
    screen_local_config, select_git_reader_token, supervised_process,
    windows_git_relay,
)
from .results import (
    MATRIX_SCENARIOS, _EXIT_FINDINGS, _EXIT_NO_FINDINGS, escape, invocation_labels,
    invocation_log_problem, leg_argv, read_report,
)


# --- the version-admission apparatus (Decision Condition 1) -------------------
#: Options every leg must carry.  The matrix refuses a candidate that does not
#: accept the runner-owned argv, because a candidate that rejects a suppression
#: or redaction control is not the tool this contract was measured against.
REQUIRED_LEG_OPTIONS = (
    "--config", "--gitleaks-ignore-path", "--ignore-gitleaks-allow",
    "--redact=100", "--no-color", "--no-banner", "--report-format",
    "--report-path", "--max-archive-depth=0", "--max-decode-depth=0",
)

#: The confirmation argument.  Its name states the act in words rather than
#: reading as a verbosity switch.
CONFIRM_FLAG = "--confirm-executing-an-unadmitted-binary"

#: The controlled invalid element the third row sends.  ``--timeout`` is
#: declared ``int``, so a non-integer is refused during argument parsing before
#: any candidate content is read: the row measures a usage error without
#: scanning anything.
_MATRIX_INVALID_TIMEOUT = "--timeout=cairn-not-an-integer"

#: The planted-finding fixture's shape.  A fresh high-entropy value in the
#: shape the default ruleset's ``generic-api-key`` rule matches; measured on
#: 8.30.1, ``--redact=100`` empties both ``Secret`` and ``Match``.
#:
#: **Not a published example credential.**  The default ruleset allowlists
#: AWS's own documented ``AKIAIOSFODNN7EXAMPLE``, so a matrix planted with it
#: scans clean and the row reads as a passing scan of a tree that had nothing
#: to find -- a silently wrong measurement, which is worse than a missing one.
_PLANTED_FIXTURE_TEMPLATE = 'api_key = "%s"\n'

_CANARY_ENV = "CAIRN_PORTABLE_NETWORK_CANARY"


class _Canary:
    """A loopback listener the matrix exposes as a proxy and as an explicit
    canary address.

    **Bounded, and the bound is stated in the record**: it observes a candidate
    that honours proxy environment variables or connects to the advertised
    address, plus every remote-capable Git subcommand through the logging shim.
    It is **not** a sandbox and does not establish absence of egress."""

    def __init__(self) -> None:
        import socket  # noqa: PLC0415
        import threading  # noqa: PLC0415

        self.hits = 0
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.bind(("127.0.0.1", 0))
        self._sock.listen(8)
        self.address = "%s:%d" % self._sock.getsockname()
        self._stop = False

        def serve() -> None:
            while not self._stop:
                try:
                    conn, _addr = self._sock.accept()
                except OSError:
                    return
                self.hits += 1
                conn.close()

        self._thread = threading.Thread(target=serve, daemon=True)
        self._thread.start()

    def close(self) -> None:
        self._stop = True
        try:
            self._sock.close()
        except OSError:
            pass


def identify_candidate(candidate: str, target: Path, declared_source: str | None,
                       record: dict[str, Any], report_lines: list[str]) -> Resolved:
    """Promises:
    - Require an absolute executable outside the target on a supported platform.
    - Record both paths, the digest and the explicit warning before the trial.
    """
    if not os.path.isabs(candidate):
        raise Degraded(f"the candidate path {candidate!r} is not absolute")
    lexical = os.path.abspath(candidate)
    resolved = os.path.realpath(lexical)
    for label, path_value in (("lexical", lexical), ("resolved", resolved)):
        for root in {os.path.realpath(str(target)), os.path.abspath(str(target))}:
            if is_inside(path_value, root):
                raise Degraded(
                    f"the candidate's {label} path {path_value!r} is inside the "
                    f"repository under check; refused before execution"
                )
    if not os.path.isfile(resolved):
        raise Degraded(f"the candidate {resolved!r} is not a regular file")
    if not os.access(resolved, os.X_OK):
        raise Degraded(f"the candidate {resolved!r} carries no executable bit")
    if os.name not in ("posix", "nt"):
        raise Degraded("unsupported platform for admission matrix")

    report_lines.append(
        "[portable] admission matrix: repository under check "
        + escape(str(target))
    )
    digest = file_digest(resolved)
    record["unadmitted_binary_executed"] = {
        "path": lexical, "resolved": resolved, "sha256": digest,
        "declared_source": declared_source or "unstated",
        "statement": (
            "This command executed an external file that Cairn has NOT "
            "admitted, at the operator's instruction."
        ),
    }
    report_lines.insert(0, (
        "[portable] This command executed an external file that Cairn has NOT "
        "admitted, at the operator's instruction: " + escape(resolved)
        + " sha256 " + digest[:16] + "..."
    ))
    return Resolved("gitleaks", lexical, resolved, os.path.dirname(resolved), digest)


class _Trial(NamedTuple):
    fixture: str
    planted: str
    work: Workspace
    git_identity: Resolved | None
    env: dict[str, str]
    canary: _Canary


@contextmanager
def prepare_trial(workdir: str) -> Iterator[_Trial]:
    """Promises:
    - Build clean and planted fixtures before measuring Git operations.
    - Supply a closed environment with a loopback canary and close it on exit.
    """
    real_git = shutil.which("git")
    fixture = os.path.join(workdir, "fixture")
    os.makedirs(fixture)
    with open(os.path.join(fixture, "seed.txt"), "w",
              encoding="utf-8") as handle:
        handle.write("nothing sensitive\n")
    planted = os.path.join(workdir, "planted")
    os.makedirs(planted)
    with open(os.path.join(planted, "config.py"), "w",
              encoding="utf-8") as handle:
        handle.write(
            _PLANTED_FIXTURE_TEMPLATE % secrets.token_urlsafe(32)
        )
    work = materialize_workspace(os.path.join(workdir, "work"), [])
    # The fixture is built with the REAL git, before the shim exists, so
    # the invocation oracle records only what the screen and the
    # candidate do -- never the harness's own setup.
    if real_git:
        setup_env = {
            "PATH": os.path.dirname(real_git), "HOME": work.empty_dir,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": work.empty_config,
            "GIT_AUTHOR_NAME": "cairn", "GIT_COMMITTER_NAME": "cairn",
            "GIT_AUTHOR_EMAIL": "cairn@example.invalid",
            "GIT_COMMITTER_EMAIL": "cairn@example.invalid",
        }
        for command in (["init", "-q"], ["add", "seed.txt"],
                        ["commit", "-qm", "fixture"]):
            subprocess.run([real_git, "-C", fixture, *command],
                           capture_output=True, env=setup_env,
                           timeout=_SCREEN_TIMEOUT, check=False)
        # The history subcommand reads commits, so the planted value
        # must be committed for the history leg's findings row to
        # measure anything.
        for command in (["init", "-q"], ["add", "config.py"],
                        ["commit", "-qm", "planted"]):
            subprocess.run([real_git, "-C", planted, *command],
                           capture_output=True, env=setup_env,
                           timeout=_SCREEN_TIMEOUT, check=False)
    git_identity = None
    if real_git:
        git_identity = resolve_executable(
            "git", Path(fixture), os.path.dirname(real_git))

    canary = _Canary()
    try:
        env = child_env("full", None, work.empty_dir, work.empty_config)
        env["http_proxy"] = "http://" + canary.address
        env["https_proxy"] = "http://" + canary.address
        env["ALL_PROXY"] = "http://" + canary.address
        env[_CANARY_ENV] = canary.address
        yield _Trial(fixture, planted, work, git_identity, env, canary)
    finally:
        canary.close()


def probe_trial(record: dict[str, Any], target: Path, trial: _Trial,
                exe: Resolved) -> str | None:
    """Promises:
    - Record the candidate and Git versions and screen the clean fixture.
    - Return a refusal reason when a probe or the screen fails.
    """
    fixture, git_identity = trial.fixture, trial.git_identity
    git_token = None
    try:
        version_text = probe_version(exe, trial.env, target)
    except Degraded as exc:
        return f"the candidate's --version is unusable: {exc}"
    # The banner verbatim, because a record exists to hold what the
    # binary actually said; beside it the version component of the
    # ``(version, platform, architecture)`` key a reviewed source
    # change would have to type, which is the extractor's output and
    # not the banner.
    record["candidate_version"] = version_text
    record["candidate_version_key"] = extract_version(version_text)
    record["platform"] = list(platform_key())
    record["git_version"] = "absent"
    if git_identity:
        git_token = select_git_reader_token(git_identity, Path(fixture))
        probe = recorded_read(
            "runner", "version",
            lambda: _GIT_READ.version_probe(
                git_token, fixture, timeout=_VERSION_TIMEOUT))
        if probe.state != "completed" or probe.returncode != 0:
            return "the runner could not confirm the selected Git version"
        record["git_version"] = probe.stdout.decode(
            "ascii", "replace").strip()

    # Runner-owned screening uses the real selected token through the
    # verified helper, separately from candidate Git reads.
    if git_identity and git_token:
        try:
            screen_local_config(
                git_identity, git_token, Path(fixture))
        except Degraded as exc:
            return (
                f"the configuration screen refused its own clean "
                f"fixture: {exc}"
            )
        record["screen"] = "ran through the bound helper token"
    return None


def run_trials(record: dict[str, Any], workdir: str, target: Path, trial: _Trial,
               exe: Resolved, git_log: str, invocation_id: str,
               private: WindowsInvocation | None) -> str | None:
    """Promises:
    - Measure clean, planted and invalid arguments for both legs.
    - Return a refusal reason on failure, retaining completed rows in the record.
    """
    fixture, planted, work, git_identity, env, _ = trial
    # Published as it fills, not at the end: a refusing record must
    # still show which rows were measured and which one stopped it,
    # because that is the difference between "this candidate failed
    # the matrix" and "the matrix never ran".
    scenarios: dict[str, Any] = {}
    record["end_to_end"] = scenarios
    for leg in ("current-tree", "history"):
        rows: dict[str, Any] = {}
        scenarios[leg] = rows
        for scenario, tree in (("clean", fixture),
                               ("planted_finding", planted),
                               ("invalid_argv", fixture)):
            argv, report = leg_argv(exe, leg, Path(tree), work)
            missing = [opt for opt in REQUIRED_LEG_OPTIONS
                       if opt not in argv]
            if missing:
                return (
                    f"the runner-owned argv for the {leg!r} leg is "
                    f"missing required option(s) {missing}"
                )
            if scenario == "invalid_argv":
                argv = [_MATRIX_INVALID_TIMEOUT
                        if item.startswith("--timeout=") else item
                        for item in argv]
            scenario_parent = os.path.join(
                workdir, f"matrix-{leg}-{scenario}")
            os.mkdir(scenario_parent, 0o700)
            scenario_env = dict(env)
            shim_executable = None
            shim_interpreter = None
            relay_cm = nullcontext()
            if git_identity is not None:
                if os.name == "nt":
                    assert private is not None
                    head_probe = _GIT_READ.run_git(
                        tree, ("rev-parse", "HEAD"),
                        executable=select_git_reader_token(git_identity, Path(tree)),
                        timeout=10, output_limit=256,
                    )
                    tree_head = head_probe.stdout.decode("ascii", "strict").strip()
                    win_hist = WindowsFrozenHistory(
                        Path(tree), Path(workdir), target, (tree_head,),
                    )
                    relay_cm = windows_git_relay(
                        WindowsInvocation(Path(tree), Path(workdir)),
                        git_identity, git_log, invocation_id, False,
                        win_hist, scenario=f"{leg}:{scenario}",
                    )
                else:
                    shim_dir, shim_executable, shim_interpreter = (
                        materialize_sweep_git_shim(
                            scenario_parent, Path(tree), git_identity,
                            git_log, invocation_id, False,
                            scenario=f"{leg}:{scenario}",
                        ))
                    scenario_env["PATH"] = shim_dir
            # Each row is measured against a report it wrote itself; a
            # row that reads the previous row's file measures nothing.
            try:
                os.unlink(report)
            except FileNotFoundError:
                pass
            try:
                with relay_cm as windows_relay:
                    if windows_relay is not None:
                        scenario_env["PATH"] = str(windows_relay.executable.directory)
                    proc = supervised_process(
                        argv, exe, Path(tree), scenario_env, workdir,
                        _SCAN_TIMEOUT, shim_executable, shim_interpreter,
                        windows_relay=windows_relay,
                    )
            except (OSError, subprocess.SubprocessError, Degraded) as exc:
                return (
                    f"the {leg!r} leg could not run the {scenario!r} "
                    f"scenario: {exc}"
                )
            problem = invocation_log_problem(
                git_log, invocation_id, False,
                leg == "history" and scenario != "invalid_argv",
                f"{leg}:{scenario}",
                private=private,
            )
            if problem:
                return problem
            if scenario == "invalid_argv":
                if proc.returncode in (_EXIT_NO_FINDINGS,
                                       _EXIT_FINDINGS):
                    return (
                        f"the {leg!r} leg's invalid argv exited "
                        f"{proc.returncode}, which this runner reads "
                        f"as a scan result; a usage error the runner "
                        f"cannot tell from a scan makes every other "
                        f"row unreadable"
                    )
                rows[scenario] = {
                    "exit": proc.returncode,
                    "element": _MATRIX_INVALID_TIMEOUT,
                }
                continue
            if proc.returncode not in (_EXIT_NO_FINDINGS,
                                       _EXIT_FINDINGS):
                return (
                    f"the candidate did not accept the runner-owned "
                    f"argv for the {leg!r} leg's {scenario!r} scenario "
                    f"(exit {proc.returncode}); a candidate that "
                    f"rejects a required option is not the tool this "
                    f"contract was measured against"
                )
            try:
                findings = read_report(report)
            except Degraded as exc:
                return (
                    f"output-schema drift on the {leg!r} leg's "
                    f"{scenario!r} scenario: {exc}"
                )
            expected = (_EXIT_NO_FINDINGS if scenario == "clean"
                        else _EXIT_FINDINGS)
            if proc.returncode != expected:
                return (
                    f"the {leg!r} leg's {scenario!r} scenario exited "
                    f"{proc.returncode}, not the {expected} this "
                    f"runner's exit contract requires"
                )
            if scenario == "planted_finding" and not findings:
                return (
                    f"the {leg!r} leg reported no validated finding "
                    f"against the planted fixture; the findings half "
                    f"of the exit contract is unmeasured"
                )
            if scenario == "clean" and findings:
                return (
                    f"the {leg!r} leg reported {len(findings)} "
                    f"finding(s) against a fixture that carries none"
                )
            rows[scenario] = {"exit": proc.returncode,
                              "validated_findings": len(findings)}
        absent = [name for name in MATRIX_SCENARIOS if name not in rows]
        if absent:
            return (
                f"the admission matrix for the {leg!r} leg is missing "
                f"scenario row(s) {absent}; an incomplete measurement "
                f"of the exit contract is not a weaker admission, it "
                f"is no admission"
            )

    return None


def check_trial(record: dict[str, Any], workdir: str, git_log: str, invocation_id: str,
                private: WindowsInvocation | None, canary: _Canary) -> str | None:
    """Promises:
    - Require the hostile suppression refusal, complete Git evidence and no
      observed connections. Record the evidence or return a refusal reason.
    """
    # The hostile-ambient-config matrix, run through the runner's own
    # pre-execution refusals rather than re-implemented here.
    hostile: dict[str, str] = {}
    probe_tree = os.path.join(workdir, "hostile")
    os.makedirs(probe_tree)
    with open(os.path.join(probe_tree, _IGNORE_FILENAME), "w",
              encoding="utf-8") as handle:
        handle.write("planted\n")
    try:
        refuse_candidate_ignore_files(Path(probe_tree))
        hostile["candidate_ignore_file"] = "NOT REFUSED"
    except Degraded:
        hostile["candidate_ignore_file"] = "refused before execution"
    if hostile["candidate_ignore_file"] == "NOT REFUSED":
        return "the candidate-ignore-file refusal did not fire"
    hostile["runner_owned_config_flag"] = "sent off-tree"
    hostile["counted_git_config_keys"] = str(len(_COUNTED_GIT_CONFIG))
    record["hostile_config"] = hostile

    problem = invocation_log_problem(
        git_log, invocation_id, False, require_log=False, private=private)
    if problem:
        return problem
    record["git_invocations"] = invocation_labels(git_log, invocation_id, private=private)
    record["network_observation"] = {
        "method": (
            "loopback canary advertised as http_proxy/https_proxy/"
            "ALL_PROXY and as " + _CANARY_ENV
            + ", plus helper-mediated fixed Git operations"
        ),
        "canary_connections": canary.hits,
        "bound": (
            "This observes a candidate that honours proxy variables or "
            "connects to the advertised address and the exact Git "
            "URL query.  It is NOT a sandbox and does not establish "
            "absence of egress."
        ),
    }
    if canary.hits:
        return (
            f"the candidate contacted the network canary "
            f"{canary.hits} time(s)"
        )
    record["output_schema"] = "validated on both legs"
    return None
