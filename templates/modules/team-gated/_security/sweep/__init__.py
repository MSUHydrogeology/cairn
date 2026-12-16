#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Portable offline security-sweep orchestrator -- the portable-security-sweeps
adapter runner.

**Standard-library only.**  Installs no scanner and bundles none.  It drives
exactly one adapter -- Gitleaks, offline, with no network flag -- over two scan
questions (the current tree, the committed history) and reports on the shared
aggregate exit space ``0 / 5 / 10 / 20`` with precedence ``20 > 10 > 5 > 0``.

Three properties are the contract, and every one of them is a refusal rather
than a best effort:

1. **A leg that did not run never renders as CLEAN.**  A missing binary is
   INCOMPLETE (5), loudly.  Absence is never clean.
2. **Candidate-tree content cannot choose the executable, its configuration,
   or a suppression.**  The adapter is resolved from the trusted host
   environment and refused if it lives inside the tree under check; the
   adapter config, the ignore file and the report path are runner-owned and
   materialized off-tree; reviewed suppressions come from the validated policy
   and from nowhere else.
3. **Full mode -- the only CLEAN-capable mode -- is reachable only when the
   resolved executable's SHA-256 matches a digest the admission ceremony
   recorded for this ``(version, platform, architecture)``.**  A recorded
   digest that does not match is a contradiction and degrades (20); no
   recorded digest for this platform is the ordinary *unadmitted* case and
   takes the reduced-provenance path, which can never reach 0.

A clean run is a **tripwire, not a proof**.

Two pre-execution refusals run **before any adapter invocation at all**: a
candidate ``.gitleaksignore`` anywhere in the tree, and a deny-by-default screen
over the candidate's *include-expanded* repository-local Git configuration.  The
counted Git config keys forced onto the child are **defence in depth over the
keys they name, not a boundary** -- measured, an ``include.path`` line steps
around them.

Every displayed string is rendered through ``json.dumps(..., ensure_ascii=True)``
so a hostile path cannot become a terminal control or forge a status line, and
**no child stdout or stderr is ever relayed verbatim**.  No secret-bearing
adapter field -- ``Secret``, ``Match``, ``Author``, ``Email``, ``Message`` -- is
selected into any sink.

Promises:
- Refuses an executable found inside the tree under check, without starting
  it.
- Refuses a candidate suppression file in the tree before the scanner
  starts.
- Reports a missing scanner as incomplete, never clean.
- Degrades when the scanner's recorded digest does not match, starting only
  the version check.
- Never reports clean in reduced mode.
- Relays none of the scanner's own output in its report.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from contextlib import nullcontext
from pathlib import Path
from typing import Any, NamedTuple

PACKAGE_FILES = (
    "__init__.py", "policy.py", "workspace.py", "git.py", "results.py", "compatibility.py",
)

_ROOT_API = globals().get("__cairn_startup_api__")
_GIT_READ = globals().get("__cairn_git_read__")
if _ROOT_API is None or _GIT_READ is None:
    raise RuntimeError("git-read-binding-failed")

from .policy import (
    Admission, Degraded, MissingExecutable, ModeChoice, PolicyError, Resolved, TRUST_ROOTS,
    _AGG_CLEAN, _AGG_DEGRADED, _AGG_INCOMPLETE, _NOT_APPLICABLE, _POLICY_MAX_BYTES, _SCHEMA,
    extract_version, file_digest, load_policy, parse_policy, parse_version,
    platform_key, refuse_candidate_ignore_files, resolve_executable, revalidate, select_mode,
)
from .workspace import (
    WindowsInvocation, Workspace, materialize_workspace, start_invocation,
    private_sweep_workspace, write_private_triage_record,
)
from .git import (
    _VERSION_TIMEOUT, child_env, history_discovery, materialize_sweep_git_shim,
    parse_screen_output, probe_reachable_commit, probe_version, recorded_read,
    screen_local_config, select_git_reader_token, windows_git_relay,
)
from .results import (
    FORBIDDEN_RESULT_FIELDS, LegOutcome, MATRIX_SCENARIOS, RESIDUALS, aggregate,
    child_document, classify_leg, escape, leg_argv, read_report, render_report, run_legs,
    summarize,
)
from .compatibility import CONFIRM_FLAG, REQUIRED_LEG_OPTIONS
from . import compatibility, git as git_ops


def cmd_verify_version_support(args: argparse.Namespace) -> int:
    """Run the admission matrix against a candidate binary and emit a record.

    **This subcommand deliberately executes an external file that Cairn has not
    admitted, at the operator's instruction.**  It is absent from ordinary sweep
    flow -- no ordinary run reaches it -- and no standing command may name it.

    It **never mutates the admitted-artifact set**: admission stays a reviewed
    human code change, and this command's output is evidence for that review.

    Promises:
    - Run the explicit admission-evidence matrix without modifying the admitted-artifact set.
    """
    report_lines: list[str] = []
    record: dict[str, Any] = {
        "schema": _SCHEMA,
        "kind": "portable-security-sweeps/version-support-record",
        "unadmitted_binary_executed": None,
        "admit": False,
        "refusals": [],
    }

    def refuse(reason: str) -> int:
        record["refusals"].append(reason)
        record["admit"] = False
        sys.stdout.write("\n".join(report_lines) + "\n" if report_lines else "")
        sys.stdout.write(json.dumps(record, ensure_ascii=True, sort_keys=True) + "\n")
        return _AGG_DEGRADED

    if not args.confirm_executing_an_unadmitted_binary:
        report_lines.append(
            "[portable] REFUSED: this command executes an external file that "
            "Cairn has NOT admitted.  Re-run with " + CONFIRM_FLAG + " to "
            "authorize executing the candidate binary."
        )
        return refuse(f"the mandatory {CONFIRM_FLAG} argument was absent; no "
                      f"candidate was resolved and nothing was executed")

    target = Path(args.target).resolve()
    try:
        exe = compatibility.identify_candidate(
            args.verify_version_support, target, args.declared_source, record, report_lines,
        )
    except Degraded as exc:
        return refuse(str(exc))

    try:
        ws_cm = (private_sweep_workspace(target) if os.name == "nt"
                 else tempfile.TemporaryDirectory(prefix="cairn-admit-"))
        with ws_cm as workdir, compatibility.prepare_trial(workdir) as trial:
            private = (WindowsInvocation(target, Path(workdir))
                       if os.name == "nt" else None)
            git_log, invocation_id = start_invocation(workdir, private)
            git_ops.active_invocation = (git_log, invocation_id, private)
            problem = compatibility.probe_trial(record, target, trial, exe)
            if problem:
                return refuse(problem)
            problem = compatibility.run_trials(
                record, workdir, target, trial, exe, git_log, invocation_id, private,
            )
            if problem:
                return refuse(problem)
            problem = compatibility.check_trial(
                record, workdir, git_log, invocation_id, private, trial.canary,
            )
            if problem:
                return refuse(problem)
    finally:
        git_ops.active_invocation = None

    record["admit"] = True
    report_lines.append(
        "[portable] matrix passed.  This record is EVIDENCE for a reviewed "
        "source change; it does not admit anything by itself."
    )
    sys.stdout.write("\n".join(report_lines) + "\n")
    sys.stdout.write(json.dumps(record, ensure_ascii=True, sort_keys=True) + "\n")
    return _AGG_CLEAN


def _default_policy_path() -> Path:
    return Path(_ROOT_API["settings_dir"]()) / "portable_security_policy.json"


def build_parser() -> argparse.ArgumentParser:
    """Promises:
    - Keep the sweep's existing argument names and meanings after the command token.
    """

    parser = argparse.ArgumentParser(
        prog="security.py sweep",
        description=(
            "One measured offline security sweep over the current tree and the "
            "committed history.  Installs no scanner."
        ),
    )
    parser.add_argument("--target", default=".",
                        help="repository to sweep (default: the current directory)")
    parser.add_argument("--policy", default=None,
                        help="policy document (default: dev/.cairn/portable_security_policy.json)")
    parser.add_argument("--json", action="store_true",
                        help="emit the deterministic JSON summary")
    parser.add_argument(
        "--security-verification", action="store_true",
        help=("the local/offline security-verification entry point: emit the "
              "bounded child result document and nothing else"),
    )
    parser.add_argument(
        "--verify-version-support", default=None, metavar="CANDIDATE",
        help=("run the admission matrix against an operator-supplied candidate "
              "binary and emit an evidence record.  EXECUTES AN UNADMITTED "
              "EXTERNAL FILE; requires " + CONFIRM_FLAG),
    )
    parser.add_argument(
        CONFIRM_FLAG, action="store_true",
        help=("authorize executing the unadmitted candidate binary named by "
              "--verify-version-support.  Mandatory for that subcommand."),
    )
    parser.add_argument(
        "--declared-source", default=None,
        help="where the candidate binary came from, recorded verbatim",
    )
    parser.add_argument(
        "--triage-record", default=None, metavar="PATH",
        help="optional off-tree absolute path for owner-only private finding triage",
    )
    return parser


class _ScanInputs(NamedTuple):
    adapter: Resolved
    git: Resolved | None
    git_token: Any
    git_reason: str


def _prepare_scan(
    target: Path, policy_path: Path, facts: dict[str, Any],
) -> _ScanInputs | tuple[int, dict[str, Any]]:
    """Resolve both executables or return the specific refusal summary."""
    # 2. The two trust roots -- resolution and containment only, no execution.
    try:
        adapter = resolve_executable("gitleaks", target, os.environ.get("PATH"))
    except MissingExecutable as exc:
        legs = [LegOutcome("adapter", _AGG_INCOMPLETE, "INCOMPLETE", str(exc))]
        return _AGG_INCOMPLETE, summarize(
            target, policy_path, legs, None,
            "the adapter is absent; absence is never clean", facts,
        )
    except Degraded as exc:
        legs = [LegOutcome("adapter", _AGG_DEGRADED, "DEGRADED", str(exc))]
        return _AGG_DEGRADED, summarize(
            target, policy_path, legs, None,
            "the adapter failed shape or containment validation", facts,
        )
    facts["adapter_lexical"] = adapter.lexical
    facts["adapter_resolved"] = adapter.resolved
    facts["adapter_digest"] = adapter.digest

    git: Resolved | None = None
    git_token: Any = None
    git_reason = ""
    try:
        git = resolve_executable("git", target, os.environ.get("PATH"))
        git_token = select_git_reader_token(git, target)
        facts["git_lexical"] = git.lexical
        facts["git_resolved"] = git.resolved
    except MissingExecutable as exc:
        git_reason = str(exc)
    except Degraded as exc:
        legs = [LegOutcome("git", _AGG_DEGRADED, "DEGRADED", str(exc))]
        return _AGG_DEGRADED, summarize(
            target, policy_path, legs, None,
            "the transitive Git trust root failed validation", facts,
        )

    return _ScanInputs(adapter, git, git_token, git_reason)


def _history_leg(target: Path, common_dir: Path | None, prepared: _ScanInputs,
                 mode: str, facts: dict[str, Any]) -> LegOutcome | None:
    """Return the outcome for a skipped history scan, or None to run it."""
    _, git, git_token, git_reason = prepared
    discovery = history_discovery(target, common_dir)
    facts["history_discovery"] = discovery
    if not discovery["git_dir_present"]:
        return LegOutcome(
            "history", _AGG_INCOMPLETE, "INCOMPLETE",
            "the target is a non-Git export, so the history question could "
            f"not be asked; discovery {escape(discovery)}",
        )
    if git is None:
        return LegOutcome(
            "history", _AGG_INCOMPLETE, "INCOMPLETE",
            git_reason or "git is absent; the history question was not asked",
        )
    try:
        has_commit = probe_reachable_commit(git, git_token, target)
    except Degraded as exc:
        return LegOutcome(
            "history", _AGG_DEGRADED, "DEGRADED", str(exc)
        )
    if has_commit is False:
        return LegOutcome(
            "history", None, _NOT_APPLICABLE,
            "the repository carries no commit, so the history "
            f"question has no applicable input; discovery "
            f"{escape(discovery)}",
        )
    if mode != "full":
        return LegOutcome(
            "history", _AGG_INCOMPLETE, "INCOMPLETE",
            "reduced provenance: Git is unreachable from the "
            "child environment, so the history question was not "
            "asked",
        )
    if discovery["shallow"]:
        return LegOutcome(
            "history", _AGG_INCOMPLETE, "INCOMPLETE",
            "the repository is a shallow clone; the observed "
            "boundary is reported and full-history coverage is "
            f"NOT claimed; discovery {escape(discovery)}",
        )
    if os.name == "nt":
        return LegOutcome(
            "history", _AGG_DEGRADED, "DEGRADED",
            "frozen history has not been bound to the Windows relay",
        )
    return None


def _run_sweep_inner(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    """The ordinary sweep, in the order the contract requires.

    Policy refusal precedes every side effect.  Executable resolution and
    containment precede any execution.  The identifying ``--version`` probe is
    the only adapter invocation that precedes mode selection; **no scan leg
    runs** until a mode is selected."""
    target = Path(args.target).resolve()
    policy_path = (
        Path(args.policy).resolve() if args.policy else _default_policy_path()
    )
    facts: dict[str, Any] = {}

    def refuse(leg: str, detail: str, reason: str) -> tuple[int, dict[str, Any]]:
        outcome = LegOutcome(leg, _AGG_DEGRADED, "DEGRADED", detail)
        return _AGG_DEGRADED, summarize(target, policy_path, [outcome], None, reason, facts)

    # Policy comes first, before resolution or workspace creation.
    try:
        policy = load_policy(policy_path)
    except PolicyError as exc:
        return refuse("policy", str(exc), "policy refused before any side effect")

    prepared = _prepare_scan(target, policy_path, facts)
    if not isinstance(prepared, _ScanInputs):
        return prepared
    adapter, git, git_token, _ = prepared

    with private_sweep_workspace(target) as workdir:
        work = materialize_workspace(
            workdir, policy["gitleaks"]["fingerprints"]
        )
        empty_dir = work.empty_dir
        invocation_log = invocation_id = None
        private = WindowsInvocation(target, Path(workdir)) if os.name == "nt" else None
        if os.name == "posix" or private is not None:
            invocation_log, invocation_id = start_invocation(workdir, private)
            git_ops.active_invocation = (invocation_log, invocation_id, private)
        if git_token is not None:
            version = recorded_read(
                "runner", "version",
                lambda: _GIT_READ.version_probe(
                    git_token, str(target), timeout=_VERSION_TIMEOUT))
            if version.state != "completed" or version.returncode != 0:
                return refuse("git", "the runner could not confirm the selected Git version",
                              "the selected Git version read did not complete")
        remote_urls_present = False
        facts["adapter_config"] = work.config
        facts["reviewed_ignore_file"] = work.ignore

        # Both checks precede the first scanner invocation, including --version.
        try:
            refuse_candidate_ignore_files(target)
        except Degraded as exc:
            return refuse("preflight", str(exc),
                          "a candidate suppression file refused the run before execution")
        discovered_common_dirs: list[Path] = []
        if git is not None and (target / ".git").exists():
            try:
                pairs = screen_local_config(
                    git, git_token, target, _common_dir_out=discovered_common_dirs,
                )
            except Degraded as exc:
                return refuse("preflight", str(exc),
                              "the repository-local configuration screen refused the run "
                              "before execution")
            facts["screened_local_config_keys"] = sorted({key for _o, key in pairs})
            remote_urls_present = any(
                key.lower().startswith("remote.") and key.lower().endswith(".url")
                for _origin, key in pairs
            )

        # Files can change during preflight. Recheck the scanner before launch.
        probe_environment = child_env("reduced", None, empty_dir, work.empty_config)
        try:
            revalidate(adapter, target)
            version_text = probe_version(adapter, probe_environment, target)
        except Degraded as exc:
            return refuse("adapter", str(exc), "the adapter is present but unsound")
        # The raw banner is what the fact records; the extractor's output is
        # what selects the mode.
        facts["adapter_version_output"] = version_text

        choice = select_mode(
            extract_version(version_text), adapter.digest, platform_key()
        )
        if choice.mode is None:
            status = "DEGRADED" if choice.result == _AGG_DEGRADED else "INCOMPLETE"
            legs = [LegOutcome("adapter", choice.result, status, choice.reason)]
            return choice.result, summarize(
                target, policy_path, legs, None, choice.reason, facts,
            )

        # Full scans mediate scanner Git calls through a private shim or relay.
        shim_dir = shim_executable = shim_interpreter = None
        relay_cm = nullcontext()
        if choice.mode == "full" and git is not None:
            if not invocation_log or not invocation_id:
                raise Degraded(
                    "full Git mediation requires a private invocation record")
            if os.name == "nt":
                if private is None:
                    raise Degraded(
                        "Windows full Git mediation requires a private workspace")
                relay_cm = windows_git_relay(
                    private, git, invocation_log, invocation_id,
                    remote_urls_present, None, scenario="production",
                )
            else:
                shim_dir, shim_executable, shim_interpreter = materialize_sweep_git_shim(
                    workdir, target, git, invocation_log, invocation_id,
                    remote_urls_present,
                )
        with relay_cm as windows_relay:
            if windows_relay is not None:
                shim_dir = str(windows_relay.executable.directory)
            environment = child_env(choice.mode, git, empty_dir, work.empty_config,
                                    shim_dir)
            facts["child_path"] = environment["PATH"]
            facts["empty_path_dir"] = empty_dir
            current_argv, current_report = leg_argv(
                adapter, "current-tree", target, work
            )
            facts["current_tree_report"] = current_report
            legs_to_run = [("current-tree", current_argv, current_report)]
            common_dir = discovered_common_dirs[0] if discovered_common_dirs else None
            skipped = _history_leg(
                target, common_dir, prepared, choice.mode, facts,
            )
            if skipped is None:
                history_argv, history_report = leg_argv(
                    adapter, "history", target, work,
                )
                facts["history_report"] = history_report
                legs_to_run.append(("history", history_argv, history_report))
            outcomes = run_legs({
                "adapter": adapter, "target": target, "env": environment,
                "cwd": workdir, "legs": legs_to_run, "mode": choice.mode,
                "git_shim": shim_executable,
                "git_interpreter": shim_interpreter,
                "invocation_log": invocation_log,
                "invocation_id": invocation_id,
                "windows_private": private,
                "windows_relay": windows_relay,
                "remote_urls_present": remote_urls_present,
                "require_log": any(row[0] == "history" for row in legs_to_run),
                "required_scenario": "production",
            })
            if skipped is not None:
                outcomes.append(skipped)
            triage_record = getattr(args, "triage_record", None)
            if triage_record:
                write_private_triage_record(
                    Path(triage_record), target, outcomes, private=private,
                )
            summary = summarize(
                target, policy_path, outcomes, choice.mode,
                choice.reason, facts,
            )
    return summary["result"], summary


def run_sweep(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    """Run one sweep and release its private invocation-record binding.

    Promises:
    - Orchestrates the current-tree and history questions through one offline
      adapter and returns aggregate status without relaying adapter output.
    - Keeps missing legs incomplete, digest contradictions degraded, and clean
      results exclusive to full mode with a matching admitted digest.
    """
    try:
        return _run_sweep_inner(args)
    except (Degraded, _GIT_READ.GitReadError, OSError):
        if sys.platform != "win32":
            raise
        target = Path(args.target).absolute()
        policy = Path(args.policy).absolute() if args.policy else _default_policy_path()
        reason = "the Windows private sweep workspace or worker could not be verified"
        legs = [LegOutcome("preflight", _AGG_DEGRADED, "DEGRADED", reason)]
        return _AGG_DEGRADED, summarize(target, policy, legs, None, reason, {})
    finally:
        git_ops.active_invocation = None


def main(argv: list[str] | None = None) -> int:
    """Promises:
    - An ordinary invocation prints only the validated report or JSON summary
      with the sweep's aggregate exit status.
    - The explicit version-support command emits evidence only and never
      changes the admitted-artifact set.
    """
    args = build_parser().parse_args(argv)
    if args.verify_version_support is not None:
        return cmd_verify_version_support(args)
    result, summary = run_sweep(args)
    if args.security_verification:
        sys.stdout.write(
            json.dumps(child_document(summary), ensure_ascii=True,
                       sort_keys=True) + "\n"
        )
    elif args.json:
        sys.stdout.write(
            json.dumps(summary, ensure_ascii=True, sort_keys=True) + "\n"
        )
    else:
        sys.stdout.write(render_report(summary) + "\n")
    return result


if __name__ == "__main__":  # pragma: no cover -- exercised by subprocess
    raise SystemExit(main())
