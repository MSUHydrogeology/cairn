# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Run bounded audit tools with an explicit child environment."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

from . import __cairn_process__

# --------------------------------------------------------------------------
#: The CLOSED allowlist of environment variables a security tool inherits.
#: A denylist strips the names someone thought of; completeness is the property
#: under test, and a denylist cannot have it -- a future tool that honours a
#: variable nobody has heard of would still be steerable. Only these names (and
#: the ``LC_`` prefix below) reach a child; **everything else is dropped**,
#: including ``PYTHON*``, ``PIPAPI_PYTHON_LOCATION``, every ``PIP_*`` /
#: ``PIP_AUDIT_*``, ``*_PROXY``, ``REQUESTS_CA_BUNDLE`` and ``SSL_CERT_FILE``.
#: Interpreter selection, vulnerability service, endpoint, proxy and trust
#: store are then argv decisions, not ambient ones.
_ENV_ALLOWLIST = (
    "PATH", "HOME", "LANG",
    "TMPDIR", "TEMP", "TMP",
    # Windows minimum for an interpreter to start at all.
    "SYSTEMROOT", "SystemRoot", "COMSPEC", "PATHEXT", "USERPROFILE",
    "APPDATA", "LOCALAPPDATA", "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE",
)
#: Name prefixes the allowlist also admits (locale only).
_ENV_ALLOWLIST_PREFIXES = ("LC_",)

#: Wall-clock ceiling for one security-tool subprocess, and the ceiling on the
#: bytes retained from it. Both are **module constants and deliberately NOT
#: environment-configurable**: the environment is the attack surface this
#: boundary closes, so a knob there would re-open it.
_TOOL_TIMEOUT_S = 900
_TOOL_OUTPUT_CAP_BYTES = 8 * 1024 * 1024
#: Poll interval for the bounded wait, and the grace given to each kill signal.
_TOOL_POLL_S = 0.05
_TOOL_KILL_GRACE_S = 5.0

#: Control characters kept verbatim when rendering tool output (TAB, LF).
_CONTROL_KEEP = frozenset((0x09, 0x0A))


class ToolRun(NamedTuple):
    """The outcome of one security-tool subprocess at the trusted boundary.

    ``status`` is the **boundary's** verdict and is distinct from the tool's
    own exit ``code``. Only ``"ran"`` licenses a caller to classify from
    ``code``; ``"tool-absent"``, ``"job-unavailable"``, ``"timeout"``,
    ``"truncated"``,
    ``"undecodable"`` and any ``"...+cleanup-failed"`` variant are DEGRADED,
    because output that could not be completed, bounded or read is output that
    cannot be parsed. ``stdout`` / ``stderr`` are the decoded text; they are
    rendered through :func:`escape_controls`, never raw.

    Promises:
    - Records a bounded tool run, its status and sanitized streams.
    """

    code: int
    status: str
    stdout: str
    stderr: str


def escape_controls(text: str) -> str:
    """Neutralise terminal control characters in tool output.

    Tool output is relayed to the operator's terminal and is the evidence for a
    security decision. Left raw, a crafted filename carrying ``ESC [ 2K`` +
    ``CR`` can erase the current line and **forge a report line** -- including
    a clean verdict. C0 (except TAB / LF), DEL and C1 are rendered as ``\\xNN``;
    every other character passes through **verbatim**. This sanitizes control
    characters only -- it does not rewrite, truncate or re-encode the text.

    Promises:
    - Escapes control characters before reporting child evidence.
    """
    out: list[str] = []
    for ch in text:
        cp = ord(ch)
        if cp in _CONTROL_KEEP:
            out.append(ch)
        elif cp < 0x20 or cp == 0x7F or 0x80 <= cp <= 0x9F:
            out.append(f"\\x{cp:02x}")
        else:
            out.append(ch)
    return "".join(out)


def build_child_env(passthrough: tuple[str, ...] = ()) -> dict[str, str]:
    """Build a security tool's child environment from the CLOSED allowlist.

    ``passthrough`` names variables the operator opted into explicitly (the
    ``--pass-env`` flag); they are added on top of the allowlist and are always
    **named in the report** (see :func:`describe_child_env`) -- inheritance is
    never silent. A closed allowlist can break a tool that legitimately needs
    an unlisted variable (a corporate trust store is the realistic case); that
    is the release valve, and the failure mode is loud (the tool errors ->
    DEGRADED), never a quiet mis-scan.

    Promises:
    - Returns the closed environment and explicit pass-through values.
    """
    env = {
        name: value for name, value in os.environ.items()
        if name in _ENV_ALLOWLIST or name.startswith(_ENV_ALLOWLIST_PREFIXES)
    }
    for name in passthrough:
        value = os.environ.get(name)
        if value is not None:
            env[name] = value
    return env


def describe_child_env(passthrough: tuple[str, ...] = ()) -> str:
    """The one report line stating the child-environment policy for a pass.

    Every explicitly passed-through variable is **named here**, in the report
    the operator reads, so an inherited proxy or trust store is a visible,
    risk-accepted decision rather than an ambient one.

    Promises:
    - Describes the inherited environment without reporting values.
    """
    if not passthrough:
        return ("child environment: CLOSED allowlist -- nothing is inherited "
                "beyond the named minimum, and no variable was passed through.")
    return ("child environment: CLOSED allowlist PLUS explicit, risk-accepted "
            "pass-through of: " + ", ".join(sorted(passthrough)))


def _read_capped(path: Path, cap: int) -> tuple[bytes, bool]:
    try:
        size = path.stat().st_size
        with path.open("rb") as handle:
            data = handle.read(cap)
    except OSError:
        return b"", False
    return data, size > cap


def _decode_tool_bytes(raw: bytes) -> tuple[str, bool]:
    """Decode captured bytes, reporting whether replacement was needed."""
    try:
        return raw.decode("utf-8"), False
    except UnicodeDecodeError:
        return raw.decode("utf-8", errors="replace"), True


def run_tool(argv: list[str], *, label: str,
              env: dict[str, str] | None = None,
              timeout: float | None = None,
              output_cap: int | None = None) -> ToolRun:
    """Run a security tool with a trusted boundary:

    * ``shell=False`` + a fixed argument vector (no shell, no word-splitting);
    * the child interpreter runs in **isolated mode** (``python -I``: no cwd /
      no ``PYTHONPATH`` / no user-site on ``sys.path``) so a repository
      package cannot shadow the real tool;
    * a **neutral temporary working directory** off the candidate tree (so the
      cwd that ``-m`` would otherwise add is empty);
    * a **closed-allowlist environment** (:func:`build_child_env`) -- not a
      denylist: only named variables reach the child.

    Four further guarantees, each of which maps a violation to DEGRADED rather
    than to a clean or parseable result:

    1. **Timeout.** ``_TOOL_TIMEOUT_S`` bounds the wall clock. On expiry the
       child is terminated, then killed, and the status is ``"timeout"``. A
       timeout is never clean.
    2. **Bytes, not text.** Output is captured as **bytes** and decoded with an
       explicit policy at render time. A decode that needed replacement is
       recorded (``"undecodable"``): output that could not be read is output
       that cannot be parsed. Previously a single invalid byte raised
       ``UnicodeDecodeError`` out of this function, out of ``main()``, and the
       process died with a traceback and exit 1 -- a code inside the
       *component* space the aggregate exit table promises never to collide
       with.
    3. **Bounded capture.** ``_TOOL_OUTPUT_CAP_BYTES`` caps the combined
       stdout+stderr retained; exceeding it kills the child and yields
       ``"truncated"``.
    4. **Control-character escaping.** Output is rendered through
       :func:`escape_controls`, so a crafted filename cannot forge a report
       line.

    **Two named residuals, stated rather than discovered.** (a) The byte cap
    bounds *this process's* memory -- it does **not** bound what the child
    writes to its own disk. (b) Descendant cleanup uses a POSIX process group;
    on Windows it uses a kill-on-close Job Object. Both stop remaining
    workers even on normal exit. Unconfirmed cleanup degrades the result. If that job cannot be built the tool is not run
    (``"job-unavailable"``, DEGRADED).

    Target paths are passed by the caller as resolved + contained absolutes, so
    a neutral cwd does not lose them. ``argv`` MUST begin
    ``[sys.executable, "-I", "-m", ...]``.

    Promises:
    - Run the supplied command with bounded time and output. Return the exit
      code and decoded streams with a distinct status for unavailable tools,
      timeouts, excess output, invalid encoding, or unconfirmed cleanup.
    """
    child_env = build_child_env() if env is None else env
    limit = _TOOL_OUTPUT_CAP_BYTES if output_cap is None else output_cap
    budget = _TOOL_TIMEOUT_S if timeout is None else timeout
    try:
        with tempfile.TemporaryDirectory(prefix="cairn-audit-") as neutral:
            out_p = Path(neutral) / "stdout.bin"
            err_p = Path(neutral) / "stderr.bin"
            with out_p.open("wb") as out, err_p.open("wb") as err:
                proc = __cairn_process__.run(
                    argv, child_env, neutral, budget, stdout=out, stderr=err,
                    cap=limit, poll_s=_TOOL_POLL_S, grace=_TOOL_KILL_GRACE_S)
            timed_out = proc.reason == "timeout"
            overflowed = proc.reason == "overflow"
            cleanup_ok = proc.cleanup_ok and proc.reason != "process-or-cleanup-incomplete"
            out_raw, out_over = _read_capped(out_p, limit)
            err_raw, err_over = _read_capped(err_p, limit)
    except FileNotFoundError:
        print(f"[{label}] NOT INSTALLED in the active interpreter "
              f"({sys.executable}); cannot run this pass.", file=sys.stderr)
        return ToolRun(127, "tool-absent", "", "")
    except __cairn_process__.ProcessError as exc:
        print(f"[{label}] could not supervise the tool ({exc}).", file=sys.stderr)
        status = "job-unavailable" if str(exc).startswith("windows-") else "cleanup-failed"
        return ToolRun(127, status, "", "")

    out_text, out_replaced = _decode_tool_bytes(out_raw)
    err_text, err_replaced = _decode_tool_bytes(err_raw)
    if timed_out:
        status = "timeout"
    elif overflowed or out_over or err_over:
        status = "truncated"
    elif out_replaced or err_replaced:
        status = "undecodable"
    else:
        status = "ran"
    if not cleanup_ok:
        status = f"{status}+cleanup-failed"

    if out_text:
        print(escape_controls(out_text))
    if err_text:
        print(escape_controls(err_text), file=sys.stderr)
    if status != "ran":
        print(f"[{label}] BOUNDARY STATUS {status!r} -- this tool's output "
              "cannot be trusted as evidence; the pass is DEGRADED, not clean.",
              file=sys.stderr)
    code = proc.returncode if proc.returncode is not None else 127
    return ToolRun(code, status, out_text, err_text)


def parse_pass_env(args: list[str]) -> tuple[str, ...]:
    """Parse ``--pass-env NAME`` / ``--pass-env=NAME`` (repeatable).

    The **only** way a variable outside the closed allowlist reaches a security
    tool. It is an argv decision, taken by the operator, and every name is
    printed in the report -- inheritance is never silent.

    Promises:
    - Returns only names explicitly supplied on the audit command.
    """
    names: list[str] = []
    for index, arg in enumerate(args):
        if arg == "--pass-env" and index + 1 < len(args):
            names.append(args[index + 1])
        elif arg.startswith("--pass-env="):
            names.append(arg.split("=", 1)[1])
    return tuple(name for name in names if name)
