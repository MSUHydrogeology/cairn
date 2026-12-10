# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""The handoff steps of ``session-end``: preparation, Meter refresh and the prunes.

``--prepare-handoff`` gathers evidence and previews the prunes; ``--handoff``,
behind the designation marker and the handoff lock, refreshes Meter and then
prunes old reflections and released work-intent pairs. Moved whole from
``session.py`` (the prune code as the one-prune-path plan left it); nothing here
changes what a command does.

Promises:
- Refuse a handoff that lacks the designation marker, without waiting for
  input.
- Prune only regular reflection files whose names match the reflection
  grammar, never a link.
- Skip both prunes when the Meter refresh fails or is not recognised.
- Print the Meter report from a second child, bounded and line by line through
  ``encode_display``; its result never changes whether the prunes run.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import signal
import stat
import subprocess
import sys
import threading
from pathlib import Path
from typing import List


#: Reflections older than this are pruned at full-handoff (`session-routines.md`
#: makes reflections ephemeral; durable observations migrate out before then).
_REFLECTION_GRACE_DAYS = 14


#: The reflection file grammar is the one `_do_reflection` writes:
#: `<date>-<agent>-<session>.md`. Only names that match are pruned; the date is
#: checked for a real calendar day after.
_REFLECTION_NAME = re.compile(
    r"^(\d{4}-\d{2}-\d{2})-[a-z0-9]+(?:-[a-z0-9]+)+\.md$"
)


#: Released claim/release *pairs* older than this are pruned from the work-intent
#: coordination surface at full handoff.  Independent of the reflection window on
#: purpose: a reflection is a document, a claim is a lock.  Never applied to an
#: *unreleased* claim -- that is a session that died holding a lock, so it is
#: reported instead (proposal 2026-08-11-claude-intent-ledger-pruning).
_INTENT_GRACE_DAYS = 30


def _designation_marker_present(root: Path) -> bool:
    """Whether the maintainer-designation marker is set.

    The marker is an **anti-accidental-run / operating-mode gate, not an
    authorization boundary** -- it is trivially self-set, so it never proves the
    maintainer authorized the run; it only stops a routine full-handoff from
    firing unbidden.  Honored forms: ``CAIRN_HANDOFF_OWNER`` truthy, or a
    maintainer-created ``dev/.cairn/handoff-owner`` state file.
    """
    env = os.environ.get("CAIRN_HANDOFF_OWNER", "").strip()
    if env and env not in ("0", "false", "False", "no"):
        return True
    return (_state_dir(root) / "handoff-owner").exists()


def _reflection_prune_candidates(root: Path, days: int) -> List[Path]:
    """List reflections older than `days` without changing any file.

    Only a regular file whose name matches the reflection grammar counts: a
    link, a folder, or any other non-file is skipped, and so is a dated name
    without an agent and session segment. The date must also be a real calendar date.
    """
    refl_dir = _reflections_dir(root)
    # A linked reflections folder could send the preview somewhere unexpected;
    # refuse before listing, just as the destructive path does.
    assert_not_linked(refl_dir, root)
    if not refl_dir.is_dir():
        return []
    candidates: List[Path] = []
    cutoff = _dt.date.today() - _dt.timedelta(days=days)
    for path in sorted(refl_dir.glob("*.md")):
        match = _REFLECTION_NAME.match(path.name)
        if match is None:
            continue  # README.md, or a name outside the reflection grammar
        if path.is_symlink() or not path.is_file():
            continue  # never prune a link or a non-file
        try:
            file_date = _dt.date.fromisoformat(match.group(1))
        except ValueError:
            continue  # not a real calendar date
        if file_date < cutoff:
            candidates.append(path)
    return candidates


def _prune_reflections(root: Path, days: int, *, dry_run: bool) -> List[Path]:
    """Prune old reflections, or report the same candidates under `dry_run`."""
    candidates = _reflection_prune_candidates(root, days)
    if not dry_run:
        for path in candidates:
            try:
                path.unlink()
            except OSError as exc:
                _warn(f"could not prune {encode_display(path.name)}: "
                      f"{encode_display(str(exc))}")
    return candidates


_METER_REFRESH_TIMEOUT_SECONDS = 300


_METER_REFRESH_STDOUT_LIMIT = 16 * 1024


_METER_REFRESH_STDERR_LIMIT = 4 * 1024


def _stop_meter_child(proc: subprocess.Popen) -> bool:
    """Stop only the process tree started for this Meter refresh, boundedly."""
    if proc.poll() is not None:
        return True
    try:
        if os.name == "posix":
            os.killpg(proc.pid, signal.SIGTERM)
        else:
            proc.terminate()
    except (OSError, ProcessLookupError):
        pass
    try:
        proc.wait(timeout=1.0)
        return True
    except subprocess.TimeoutExpired:
        try:
            if os.name == "posix":
                os.killpg(proc.pid, signal.SIGKILL)
            else:
                proc.kill()
        except (OSError, ProcessLookupError):
            pass
        try:
            proc.wait(timeout=1.0)
        except subprocess.TimeoutExpired:
            return False
        return proc.poll() is not None


_METER_PARTIAL_REASONS = frozenset({"catching_up", "source_too_large",
                                        "retained_recovery_partial"})


def _meter_refresh_receipt(stdout: bytes, returncode: int) -> str | None:
    """Validate the closed Meter receipt without relaying child output.

    Returns "ok" for ok or disabled, the partial reason for an accepted partial
    receipt, or None. Status and exit code are bound both ways.
    """
    if isinstance(stdout, bytes) and stdout.endswith(b"\r\n"):
        # Windows print() output uses CR-LF; fold that one terminator only.
        stdout = stdout[:-2] + b"\n"
    if (returncode not in (0, 5) or not isinstance(stdout, bytes)
            or not stdout.endswith(b"\n") or b"\r" in stdout
            or stdout.count(b"\n") != 1):
        return None

    def unique_pairs(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise ValueError
            value[key] = item
        return value

    def reject_constant(_text):
        raise ValueError

    try:
        value = json.loads(stdout[:-1].decode("ascii"), object_pairs_hook=unique_pairs,
                           parse_constant=reject_constant)
    except (UnicodeError, ValueError, TypeError):
        return None
    if not isinstance(value, dict) or set(value) != {"schema", "status", "reason", "coverage"}:
        return None
    if value["schema"] != "cairn-meter-refresh/1" or value["coverage"] != "unknown":
        return None
    # Bound both ways: ok and disabled need exit 0; partial needs exit 5.
    if (value["status"] == "ok" and value["reason"] == "none" and returncode == 0):
        return "ok"
    if (value["status"] == "disabled" and returncode == 0
            and value["reason"] in {"disabled", "config_missing"}):
        return "ok"
    if (value["status"] == "partial" and returncode == 5
            and value["reason"] in _METER_PARTIAL_REASONS):
        return value["reason"]
    return None


def meter_refresh_before_prune(root: Path, interpreter: str) -> str | None:
    """Run the fixed sibling Meter helper and require its exact closed receipt.

    Returns "ok", the partial reason, or None for any failure.

    Promises:
    - Run only the fixed sibling ``meter.py`` of ``root``, never through a link,
      and return ``"ok"``, the partial reason, or None for any failure.
    - Accept only the helper's exact closed receipt; anything else is None.
    """
    tool_rel = _tool_rel()
    meter_tool = root / tool_rel / "meter.py"
    try:
        if (path_has_link(meter_tool)
                or not stat.S_ISREG(os.lstat(meter_tool).st_mode)):
            return None
    except (OSError, LifecycleError):
        return None
    argv = [interpreter, str(meter_tool), "refresh", "--json"]
    options = {
        "cwd": str(root), "stdin": subprocess.DEVNULL,
        "stdout": subprocess.PIPE, "stderr": subprocess.PIPE,
        "env": _git_env(), "close_fds": True,
    }
    if os.name == "posix":
        options["start_new_session"] = True
    else:
        options["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    try:
        proc = subprocess.Popen(argv, **options)
    except (OSError, ValueError, TypeError):
        return None

    captured = {}
    failures = []

    def drain(name, pipe, limit):
        data = bytearray()
        try:
            while True:
                block = pipe.read(4096)
                if not block:
                    break
                room = limit + 1 - len(data)
                if room > 0:
                    data.extend(block[:room])
            captured[name] = bytes(data)
        except (OSError, ValueError):
            failures.append(name)
            captured[name] = b""

    readers = [
        threading.Thread(target=drain, args=("stdout", proc.stdout,
                                             _METER_REFRESH_STDOUT_LIMIT), daemon=True),
        threading.Thread(target=drain, args=("stderr", proc.stderr,
                                             _METER_REFRESH_STDERR_LIMIT), daemon=True),
    ]
    try:
        for reader in readers:
            reader.start()
        timed_out = False
        try:
            proc.wait(timeout=_METER_REFRESH_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            timed_out = True
            if not _stop_meter_child(proc):
                return None
        for reader in readers:
            reader.join(timeout=1.0)
        if any(reader.is_alive() for reader in readers):
            if os.name == "posix":
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except (OSError, ProcessLookupError):
                    pass
                for reader in readers:
                    reader.join(timeout=1.0)
            if any(reader.is_alive() for reader in readers):
                return None
        if timed_out or failures or proc.returncode not in (0, 5):
            return None
        stdout = captured.get("stdout", b"")
        stderr = captured.get("stderr", b"")
        if (len(stdout) > _METER_REFRESH_STDOUT_LIMIT
                or len(stderr) > _METER_REFRESH_STDERR_LIMIT):
            return None
        return _meter_refresh_receipt(stdout, proc.returncode)
    except (OSError, ValueError, TypeError, RuntimeError):
        _stop_meter_child(proc)
        return None
    finally:
        for stream in (proc.stdout, proc.stderr):
            if stream is not None:
                try:
                    stream.close()
                except OSError:
                    pass


#: The Meter report is shown, never trusted: it may be cut short, may be absent,
#: and never changes whether the prunes run.
_METER_REPORT_STDOUT_LIMIT = 16 * 1024
_METER_REPORT_MAX_LINES = 60
_METER_REPORT_LINE_LIMIT = 200


def meter_report_after_refresh(root: Path, interpreter: str) -> List[str] | None:
    """Run the fixed sibling `meter.py refresh --report` and return its bounded lines.

    The result never decides the prune: None means the report could not be
    read, and the caller says so and goes on. Only the child's stdout is read,
    at most 16 KB, 60 lines and 200 characters a line; the caller prints each line
    through ``encode_display``.

    Promises:
    - Return the helper's report as bounded lines (at most 16 KB, 60 lines and
      200 characters a line), or None when it cannot be read.
    - Never decide the prune: a None result is reported and the caller goes on.
    """
    meter_tool = root / _tool_rel() / "meter.py"
    try:
        if (path_has_link(meter_tool)
                or not stat.S_ISREG(os.lstat(meter_tool).st_mode)):
            return None
    except (OSError, LifecycleError):
        return None
    options = {
        "cwd": str(root), "stdin": subprocess.DEVNULL,
        "stdout": subprocess.PIPE, "stderr": subprocess.DEVNULL,
        "env": _git_env(), "close_fds": True,
    }
    if os.name == "posix":
        options["start_new_session"] = True
    else:
        options["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    try:
        proc = subprocess.Popen([interpreter, str(meter_tool), "refresh", "--report"], **options)
    except (OSError, ValueError, TypeError):
        return None
    data = bytearray()

    def drain():
        try:
            while True:
                block = proc.stdout.read(4096)
                if not block:
                    return
                room = _METER_REPORT_STDOUT_LIMIT + 1 - len(data)
                if room > 0:
                    data.extend(block[:room])
        except (OSError, ValueError):
            return

    reader = threading.Thread(target=drain, daemon=True)
    try:
        reader.start()
        try:
            proc.wait(timeout=_METER_REFRESH_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            _stop_meter_child(proc)
            return None
        reader.join(timeout=1.0)
        if reader.is_alive() or proc.returncode != 0 or len(data) > _METER_REPORT_STDOUT_LIMIT:
            return None
        text = bytes(data).decode("utf-8", errors="replace")
        return [line[:_METER_REPORT_LINE_LIMIT]
                for line in text.splitlines()[:_METER_REPORT_MAX_LINES]]
    except (OSError, ValueError, TypeError, RuntimeError):
        _stop_meter_child(proc)
        return None
    finally:
        try:
            proc.stdout.close()
        except OSError:
            pass


def prune_intents(root: Path, interpreter: str, days: int, *,
                   dry_run: bool) -> None:
    """Prune released claim/release pairs from the intent log, if installed.

    Full-handoff only.  The intent log is a coordination surface, not an
    archive, and the tool that owns it does the pruning -- invoked as a
    subprocess exactly like :func:`_surface_intents`, so this module never
    imports the intent engine.  The command refuses on its own if any claim is
    still active, and it never deletes an unreleased claim or an unparseable
    line; both are reported.

    Promises:
    - Prune released claim/release pairs through ``intent.py prune``, only for a
      verified main checkout; skip with a warning otherwise or when the tool is
      not installed.
    - Report the tool's output and any failure by encoded text and never raise
      for a failing or missing child.
    """
    _emit_section("pruning the work-intent surface")
    dotgit = root / ".git"
    try:
        main_checkout = (
            not path_has_link(dotgit)
            and stat.S_ISDIR(os.lstat(dotgit).st_mode)
        )
    except (OSError, LifecycleError):
        main_checkout = False
    if not main_checkout:
        _emit("skipping intent prune: this is not a verified main checkout")
        return
    # Resolve against *root*, not via
    # _sibling_tool -- which returns the copy beside THIS file regardless of the
    # target root.  That distinction is invisible in an adopter tree (the CLI is
    # installed in the tree it operates on) but it matters here: the intent
    # engine computes its ledger path from its OWN location, so a root-blind
    # lookup would rewrite the installing tree's ledger while reporting on the
    # target.  It also made this wiring untestable, which is why review could
    # replace the call with `pass` and see every suite stay green.
    tool_rel = _tool_rel()
    intent_tool = root / tool_rel / "intent.py"
    if not intent_tool.is_file():
        intent_tool = _sibling_tool("intent.py")
    if intent_tool is None or not intent_tool.is_file():
        _warn("intent.py (work-intents) not installed -- skipping.")
        return
    argv = [interpreter, str(intent_tool), "prune", "--older-than-days",
            str(days)]
    if dry_run:
        argv.append("--dry-run")
    try:
        proc = subprocess.run(
            argv, cwd=str(root), capture_output=True, check=False,
            env=_git_env(),
        )
        stdout = _decode_child_output(proc.stdout)
        stderr = _decode_child_output(proc.stderr)
        sys.stdout.write(_encode_child_output(stdout, terminate=True))
        if proc.returncode != 0 and stderr:
            _warn(_encode_child_output(stderr.strip()))
    except OSError as exc:  # pragma: no cover -- defensive
        _warn(f"intent prune failed to run: {encode_display(str(exc))}")


def _surface_intents(root: Path, interpreter: str) -> None:
    """Read-only surface of active work-intents, if intent.py is installed.

    Used by both `session-start` (who holds which paths before the first edit)
    and the full handoff (a coordination-safety check: whether another session
    still has claimed work).  Skip-with-note when the optional coordination
    tool is absent -- the default-on skill never hard-requires it.  Invoked as
    an explicit argv list under the resolved interpreter, never a shell string
    (the interpreter-binding contract).
    """
    _emit_section("active work-intents")
    intent_tool = _sibling_tool("intent.py")
    if intent_tool is None:
        _warn(
            "intent.py (work-intents) not installed -- skipping the "
            "active-intent read; if your team uses work-intents, install it."
        )
        return
    try:
        proc = subprocess.run(
            [interpreter, str(intent_tool), "list"],
            cwd=str(root),
            capture_output=True,
            check=False,
            env=_git_env(),
        )
        stdout = _decode_child_output(proc.stdout)
        stderr = _decode_child_output(proc.stderr)
        sys.stdout.write(_encode_child_output(stdout, terminate=True))
        if proc.returncode != 0 and stderr:
            _warn(f"intent list reported: {_encode_child_output(stderr.strip())}")
    except OSError as exc:
        _warn(f"could not run intent.py list: {encode_display(str(exc))}")


def _do_handoff_preparation(root: Path, args: argparse.Namespace) -> int:
    """Gather handoff evidence and preview pruning without invoking either pruner."""
    interpreter, _ = resolve_interpreter(root)

    _emit_section("full-handoff preparation manifest")
    would_prune = _reflection_prune_candidates(
        root, args.reflection_grace_days
    )
    names = encode_display(", ".join(p.name for p in would_prune)) or "(none)"
    _emit(f"would prune {len(would_prune)} reflection(s) older than "
          f"{args.reflection_grace_days}d: {names}")
    _surface_intents(root, interpreter)
    _emit(f"would prune released work-intent pairs older than "
          f"{args.intent_grace_days}d (never an unreleased claim) if installed")

    _emit(
        "handoff preparation complete. This intent listing is a snapshot; it "
        "cannot prove that no session is appending or that the log will stay "
        "quiet. Complete the reflection, roadmap scrub, next-session note, "
        "custom steps, and handoff commit; then check recent claims and confirm "
        "no session is appending before the user runs the guarded prune."
    )
    return 0


def _do_full_handoff(root: Path, args: argparse.Namespace) -> int:
    """The guarded destructive path: manifest -> marker -> lock -> steps."""
    grace = args.reflection_grace_days

    # Always emit the mutation manifest before any real run.
    _emit_section("full-handoff mutation manifest")
    would_prune = _prune_reflections(root, grace, dry_run=True)
    names = encode_display(", ".join(p.name for p in would_prune)) or "(none)"
    _emit(f"would prune {len(would_prune)} reflection(s) older than {grace}d: "
          f"{names}")
    _emit("would surface active intents (read-only) if installed")
    _emit(f"would prune released work-intent pairs older than "
          f"{args.intent_grace_days}d (never an unreleased claim) if installed")

    if args.dry_run:
        _emit("[dry-run] manifest only -- nothing mutated, no marker required.")
        return 0

    # The marker is an anti-accidental-run gate (not an authorization
    # control).  Refuse non-interactively -- never block on input.
    if not _designation_marker_present(root):
        raise LifecycleError(
            "refusing the full handoff: no maintainer-designation marker. To run "
            "it as the designated single owner, set CAIRN_HANDOFF_OWNER=1 for one "
            "command. In bash or zsh: CAIRN_HANDOFF_OWNER=1 python dev/tools/session.py "
            "session-end --handoff. In PowerShell: $env:CAIRN_HANDOFF_OWNER = '1'; "
            "python dev/tools/session.py session-end --handoff; "
            "Remove-Item Env:CAIRN_HANDOFF_OWNER. Or create the file "
            "dev/.cairn/handoff-owner. This is an anti-accidental-run gate, not an "
            "authorization control -- run with --dry-run to preview the manifest first."
        )

    interpreter, _ = resolve_interpreter(root)

    # Fail-closed concurrent-handoff lock; released on clean exit AND
    # exception (the context manager's __exit__).
    with HandoffLock(root, _resolve_agent(root)) as lock:
        # Surface active claims before Meter refresh and both destructive steps.
        # The Meter persists claim attribution before intent pruning can remove it.
        _surface_intents(root, interpreter)
        lock.heartbeat()

        _emit_section("refreshing Meter before pruning")
        refresh = meter_refresh_before_prune(root, interpreter)
        if refresh is None:
            _warn("Meter refresh failed or was not recognised; both prune steps were skipped.")
            return 5
        if refresh != "ok":
            _warn(f"Meter refresh was partial ({refresh}): stage attribution was saved, "
                  "usage coverage is incomplete; continuing the prune.")
        lock.heartbeat()

        _emit_section("Meter report")
        report_lines = meter_report_after_refresh(root, interpreter)
        if report_lines is None:
            _warn("the Meter report could not be read; the prune goes on.")
        else:
            for line in report_lines:
                if line.strip():
                    _emit(encode_display(line))
        lock.heartbeat()

        _emit_section("pruning reflections")
        pruned = _prune_reflections(root, grace, dry_run=False)
        _emit(f"pruned {len(pruned)} reflection(s) older than {grace}d.")
        lock.heartbeat()

        # Destructive, and deliberately AFTER the read-only surface above so the
        # operator sees the live state before anything is removed.  Runs under
        # the handoff lock: the prune rewrites a file whose concurrent-append
        # atomicity is best-effort, so a live appender could otherwise lose a
        # claim (and a lost claim is a lost lock).
        prune_intents(root, interpreter, args.intent_grace_days, dry_run=False)
        lock.heartbeat()

    _emit(
        "guarded pruning complete. This command does not fill in the "
        "reflection or perform the roadmap scrub, next-session note, custom "
        "steps, or handoff commit."
    )
    return 0


# Names from components that import this one are bound last, so a cycle of
# calls between components resolves once every definition exists.
from .contained import assert_not_linked, path_has_link  # noqa: E402
from .encoder import (  # noqa: E402
    _decode_child_output,
    _encode_child_output,
    encode_display,
)
from .end import _reflections_dir  # noqa: E402
from .interpreter import resolve_interpreter  # noqa: E402
from .lock import HandoffLock  # noqa: E402
from .shared import (  # noqa: E402
    LifecycleError,
    _emit,
    _emit_section,
    _git_env,
    _resolve_agent,
    _sibling_tool,
    _state_dir,
    _tool_rel,
    _warn,
)
