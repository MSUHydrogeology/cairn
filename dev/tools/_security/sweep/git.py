# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Screen Git configuration, mediate fixed reads and supervise scanner processes."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
import stat
import types
from contextlib import contextmanager, nullcontext
from pathlib import Path
from typing import Any, Iterator, NamedTuple

from . import _GIT_READ, _ROOT_API, __cairn_sources__, __cairn_startup_source__
from .policy import (
    Degraded, MissingExecutable, Resolved, file_digest, is_inside, resolve_executable,
    revalidate,
)
from .workspace import (
    WindowsInvocation, append_invocation, win_private_create, win_private_open,
    write_windows_private_bytes,
)


#: Outer deadlines.  The adapter's own ``--timeout`` is set strictly shorter
#: than the outer scan deadline: equal deadlines make the inner timeout
#: unobservable.
_VERSION_TIMEOUT = 30
_SCAN_TIMEOUT = 900
_ADAPTER_TIMEOUT = _SCAN_TIMEOUT - 60
_SCREEN_TIMEOUT = 60


active_invocation: tuple[str, str, WindowsInvocation | None] | None = None


def recorded_read(source: str, operation: str, call):
    """Promises:
    - Record the operation and outcome, including failures, for the active run.
    """
    active = active_invocation
    if active is None:
        return call()
    path, invocation_id, private = active
    append_invocation(path, invocation_id, source, operation, "start", private=private)
    try:
        result = call()
    except BaseException:
        append_invocation(path, invocation_id, source, operation, "outcome",
                           state="failed", code=3, reason="read-failed", private=private)
        raise
    state = getattr(result, "state", "completed")
    code = getattr(result, "returncode", 0)
    reason = ("" if state == "completed" and code == 0 else
              "no-commit" if operation == "commit" and state == "completed"
              and code == 1 else "read-failed")
    append_invocation(path, invocation_id, source, operation, "outcome",
                       state=state, code=code, reason=reason, private=private)
    return result


def select_git_reader_token(git: Resolved, target: Path) -> Any:
    """Bind helper reads to the exact Git identity already selected by sweep.

    Promises:
    - Bind the shared Git reader to the already selected Git executable.
    """
    try:
        token = _GIT_READ.select_git(
            str(target), path_value=os.path.dirname(git.lexical))
    except _GIT_READ.GitReadError:
        raise Degraded(
            "the verified Git reader could not select the sweep executable"
        ) from None
    if token is None:
        raise Degraded(
            "the verified Git reader could not select the sweep executable"
        )
    normalize = lambda value: os.path.normcase(os.path.normpath(
        os.path.abspath(value)))
    if (normalize(token.lexical) != normalize(git.lexical)
            or normalize(token.resolved) != normalize(git.resolved)
            or token.digest != git.digest):
        raise Degraded(
            "the host Git identity changed before verified reads"
        )
    return token


def _read_failure(action: str, result: Any) -> Degraded:
    if result.reason == "executable-changed-before-launch":
        return Degraded(
            "the host Git executable drifted between validation and "
            f"invocation before {action}; refusing"
        )
    return Degraded(f"the host Git {action} was unavailable; refusing")


def probe_version(exe: Resolved, env: dict[str, str], target: Path) -> str:
    """Record the adapter's ``--version`` output.

    A ``--version`` that fails, times out or emits nothing is **present but
    unsound**: DEGRADED (20), not INCOMPLETE.

    Promises:
    - Capture the version of the identified executable with the existing time and output limits.
    """
    try:
        proc = supervised_process(
            [exe.resolved, "--version"], exe, target, env,
            _GIT_READ.neutral_cwd(str(target)), _VERSION_TIMEOUT,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise Degraded(f"{exe.name!r} --version could not be run: {exc}") from None
    if proc.returncode != 0:
        raise Degraded(
            f"{exe.name!r} --version exited {proc.returncode}; the adapter is "
            f"present but unsound"
        )
    try:
        text = proc.stdout.decode("utf-8")
    except UnicodeDecodeError:
        raise Degraded(f"{exe.name!r} --version output is not valid UTF-8") from None
    first = text.splitlines()[0].strip() if text.strip() else ""
    if not first:
        raise Degraded(f"{exe.name!r} --version emitted nothing")
    return first


def child_env(
    mode: str, git: Resolved | None, empty_dir: str,
    empty_config: str | None = None, git_shim_dir: str | None = None,
) -> dict[str, str]:
    """Build the child environment from an **allowlist**, never a denylist.

    Because the base is an allowlist, **every** inherited ``GIT_*``,
    ``GITLEAKS_*``, proxy, Python-import, pager and prompt variable is dropped
    by construction rather than by name -- a denylist that misses one is the
    failure mode this shape removes.

    **Full mode** gets a minimal ``PATH`` containing *only* the verified Git
    directory -- the adapter needs Git for the history leg and nothing else.
    **Reduced mode** gets an **off-tree empty directory**, so Git is neither
    resolved nor reachable: that is what makes reduced mode structurally unable
    to answer the history question rather than merely declining to.

    Promises:
    - Return the closed child environment for the chosen scan mode.
    """
    if mode == "full" and git is not None:
        path = git_shim_dir or git.directory
    else:
        path = empty_dir
    env = {
        "PATH": path,
        "HOME": empty_dir,
        "LC_ALL": "C",
        "TZ": "UTC",
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_NO_REPLACE_OBJECTS": "1",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": empty_config or os.devnull,
        "GIT_OPTIONAL_LOCKS": "0",
        "GIT_CONFIG_COUNT": str(len(_COUNTED_GIT_CONFIG)),
    }
    for index, (key, value) in enumerate(_COUNTED_GIT_CONFIG):
        env[f"GIT_CONFIG_KEY_{index}"] = key
        env[f"GIT_CONFIG_VALUE_{index}"] = value
    return env


# --- the candidate-configuration boundary ------------------------------------
#: Counted Git config keys forced onto every child.  ``GIT_CONFIG_COUNT``
#: entries behave like ``-c`` and outrank repository-local config, which matters
#: precisely because *the adapter* spawns Git, so the runner cannot pass ``-c``
#: itself.
#:
#: **This is defence in depth over the keys it names.  It is NOT a boundary.**
#: Measured: a candidate steps around it with one ``include.path`` line, or one
#: ``includeIf``, needing no new Git version and no exotic key; and Git offers
#: **no** way to disable the repository-local tier -- there is no
#: ``GIT_CONFIG_LOCAL``, and ``GIT_CONFIG_NOSYSTEM`` + ``GIT_CONFIG_GLOBAL`` +
#: ``GIT_CONFIG_SYSTEM`` together leave it live.  What bounds the configuration
#: surface is :func:`screen_local_config`.
_COUNTED_GIT_CONFIG: tuple[tuple[str, str], ...] = (
    ("core.useReplaceRefs", "false"),   # refs/replace/<sha> forges history
    ("core.hooksPath", os.devnull),     # a hook is candidate-supplied execution
    ("core.fsmonitor", "false"),        # a monitor program runs during status
    ("core.pager", "cat"),
    ("core.quotePath", "false"),
    ("diff.external", ""),
    ("protocol.allow", "never"),
    ("protocol.file.allow", "never"),
)

#: The screen's own command.  ``--includes`` is load-bearing: **measured**, a
#: listing without it shows ``include.path=...`` and *neither* injected key, so
#: a screen written the obvious way is silently defeated.
_SCREEN_ARGV_TAIL = (
    "config", "--list", "--local", "--includes", "--show-origin", "-z",
)
_SCREEN_MAX_BYTES = 256 * 1024

#: How many offending key names one refusal may name before it elides the rest
#: and says how many it elided.  Offending names are candidate-controlled text
#: entering a durable sink, so the refusal's *size* must not be
#: candidate-steerable; ten is enough for an operator to recognize the
#: offending family.  ``_SCREEN_MAX_BYTES`` bounds the input, this bounds the
#: report.
_SCREEN_MAX_NAMED_KEYS = 10

#: The **source-owned** inert allowlist for repository-local configuration.
#: Deny-by-default: anything not named here refuses before execution.  Not
#: policy-controlled.
_INERT_LOCAL_KEYS = frozenset({
    "core.repositoryformatversion", "core.filemode", "core.bare",
    "core.logallrefupdates", "core.ignorecase", "core.precomposeunicode",
    "core.symlinks", "core.sharedrepository",
})
#: Inert key *families* an ordinary repository carries.  Refusing these would
#: make the screen unusable on real trees, which is the over-refusal failure
#: mode that gets a security control switched off.  None of them is a program
#: reference: transport is pinned inert by ``protocol.allow=never`` and no leg
#: fetches.
#:
#: **Deny-by-default is on the variable, not the subsection.**  A Git key is
#: ``section.subsection.variable``, Git stores the subsection verbatim, and
#: what can reference a program is the variable -- ``branch.<anything>.remote``
#: is a tracking string whatever ``<anything>`` is.  Fencing the subsection
#: with ``[^.]+`` bought no security property and refused legal names: measured,
#: ``git checkout -b v1.2`` writes ``branch.v1.2.remote`` and the screen
#: refused the checkout before any leg ran.  The subsection is an anchored
#: greedy ``.+``; the variable stays a closed named set.  ``.`` does not match
#: a newline, so a newline-bearing key still refuses.
_INERT_LOCAL_PATTERNS = (
    re.compile(r"\Aextensions\.[a-z0-9]+\Z"),
    re.compile(
        r"\Aremote\..+\.(url|fetch|pushurl|mirror|tagopt|glab-resolved)\Z"
    ),
    re.compile(r"\Abranch\..+\.(remote|merge|rebase|vscode-merge-base)\Z"),
)

def _key_is_inert(key: str) -> bool:
    if key in _INERT_LOCAL_KEYS:
        return True
    return any(pattern.match(key) for pattern in _INERT_LOCAL_PATTERNS)


def parse_screen_output(raw: bytes) -> list[tuple[str, str]]:
    """Parse ``git config --list --local --includes --show-origin -z`` into
    ``(origin, key)`` pairs.  An unexpected shape is a refusal, never a
    best-effort parse.

    Promises:
    - Parse bounded origin and key records or refuse unrecognized Git configuration output.
    """
    if not raw:
        return []
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise Degraded("the configuration listing is not valid UTF-8") from None
    fields = text.split("\0")
    if fields and fields[-1] == "":
        fields.pop()
    if len(fields) % 2 != 0:
        raise Degraded(
            f"the configuration listing has an unexpected shape "
            f"({len(fields)} fields); refusing rather than guessing"
        )
    pairs: list[tuple[str, str]] = []
    for index in range(0, len(fields), 2):
        origin = fields[index]
        key = fields[index + 1].split("\n", 1)[0]
        pairs.append((origin, key))
    return pairs


def _discover_git_common_dir(
    git: Resolved, git_token: Any, target: Path
) -> Path:
    """Hardened discovery of the repository's actual common/config directory
    -- an injected include cannot reach it.

    A **linked worktree's** ``.git`` is a *file* naming the main repository's
    per-worktree metadata directory, not the directory that holds the local
    config the screen must bound; ``(target / ".git").resolve()`` names the
    wrong boundary for a linked worktree and every legitimate local-config key
    then reports an origin "outside" it.  Parsing that gitfile ad hoc against
    candidate-controlled bytes is refused in favour of asking Git, which
    already resolves the common directory correctly for both an ordinary
    repository and a linked worktree.

    ``--path-format=absolute`` (Git >= 2.31) removes the remaining ambiguity:
    without it, a worktree whose ``commondir`` file stores a relative path can
    report a path relative to the worktree's own git-dir rather than this
    process's cwd, and re-deriving that relationship by hand would be exactly
    the ad hoc parsing this function exists to avoid.  A Git older than 2.31
    refuses the flag, and this function DEGRADES rather than falling back to
    a weaker computation.

    Revalidates the sweep's resolved executable before delegating the exact
    bound helper token; the helper revalidates that token immediately before
    launch."""
    revalidate(git, target)
    result = recorded_read(
        "runner", "common-dir",
        lambda: _GIT_READ.run_git(
            str(target),
            ("rev-parse", "--path-format=absolute", "--git-common-dir"),
            executable=git_token, timeout=_SCREEN_TIMEOUT, output_limit=4096,
        ))
    if result.state != "completed" or result.returncode != 0:
        raise _read_failure("common-directory discovery", result)
    try:
        text = result.stdout.decode("utf-8", "strict")
    except UnicodeDecodeError:
        raise Degraded(
            "the git-common-dir discovery output is not valid UTF-8"
        ) from None
    if text.endswith("\r\n"):
        line = text[:-2]
    elif text.endswith("\n"):
        line = text[:-1]
    else:
        line = text
    if not line or "\n" in line or "\r" in line:
        raise Degraded(
            "the git-common-dir discovery returned empty or multiple lines"
        )
    candidate = Path(line)
    if not candidate.is_absolute():
        raise Degraded(
            f"the git-common-dir discovery returned a non-absolute path "
            f"{line!r}; refusing rather than guessing"
        )
    return candidate.resolve()


def screen_local_config(
    git: Resolved, git_token: Any, target: Path,
    *, _common_dir_out: list[Path] | None = None,
) -> list[tuple[str, str]]:
    """**Deny-by-default pre-execution screen** over the candidate's
    *include-expanded* repository-local configuration.

    Refuses on any key outside the source-owned inert allowlist, on any origin
    file that resolves outside the repository's **actual common/config
    directory** -- discovered by :func:`_discover_git_common_dir` so an
    ordinary repository and a linked worktree are both handled correctly
    -- which is how an ``include.path`` or ``includeIf`` injection
    presents, and on a listing that fails, times out or exceeds a byte cap.

    Runs through the helper's fixed closed environment, with the exact same
    selected Git identity used by the sweep. Measured: a hostile
    ``core.pager`` does **not** execute, so the screen's own Git call does not
    hand control to candidate configuration.

    The residual is the same **snapshot** race the ignore-file refusal accepts,
    and the screen bounds *configuration* -- not everything a candidate
    repository controls.

    Promises:
    - Refuse repository-local configuration outside the existing inert set before execution.
    """
    git_dir = _discover_git_common_dir(git, git_token, target)
    if _common_dir_out is not None:
        _common_dir_out.append(git_dir)
    revalidate(git, target)
    result = recorded_read(
        "runner", "config",
        lambda: _GIT_READ.run_git(
            str(target), tuple(_SCREEN_ARGV_TAIL),
            executable=git_token, timeout=_SCREEN_TIMEOUT,
            output_limit=min(_SCREEN_MAX_BYTES, _GIT_READ.CONFIG_MAX_BYTES),
        ))
    if result.state != "completed" or result.returncode != 0:
        raise _read_failure("repository configuration screen", result)
    if len(result.stdout) > _SCREEN_MAX_BYTES:
        raise Degraded(
            f"the configuration listing exceeds {_SCREEN_MAX_BYTES} bytes; "
            f"refused"
        )
    pairs = parse_screen_output(result.stdout)
    #: Non-inert keys accumulate; the two origin checks above them do not.
    #: A screen that stopped at the first non-inert key made an operator fix
    #: one key, re-run, and meet the next -- and it *masked* an injected origin
    #: sitting behind that first refusal.  The origin checks stay
    #: first-failure: an escape already detected must not be followed by more
    #: ``resolve()`` calls on candidate-controlled origin strings.
    non_inert: list[str] = []
    for origin, key in pairs:
        if not origin.startswith("file:"):
            raise Degraded(
                f"configuration key {key!r} has a non-file origin {origin!r}"
            )
        origin_path = origin[len("file:"):]
        candidate = Path(origin_path)
        if not candidate.is_absolute():
            candidate = target / origin_path
        resolved_origin = candidate.resolve()
        if not is_inside(str(resolved_origin), str(git_dir)):
            raise Degraded(
                f"configuration key {key!r} comes from {str(resolved_origin)!r}, "
                f"outside the candidate's .git/ directory -- an include or "
                f"includeIf injection; refused before execution"
            )
        if not _key_is_inert(key):
            non_inert.append(key)
    if non_inert:
        named = non_inert[:_SCREEN_MAX_NAMED_KEYS]
        elided = len(non_inert) - len(named)
        tail = (
            f"; {elided} further key(s) not named" if elided else ""
        )
        raise Degraded(
            f"repository-local configuration key(s) {named!r} are not on the "
            f"reviewed inert allowlist; refused before execution{tail}"
        )
    return pairs


def history_discovery(
    target: Path, common_dir: Path | None = None,
) -> dict[str, Any]:
    """Filesystem-only discovery for facts and for the shallow-clone /
    non-Git-export determination, both of which a ref-file presence check
    answers correctly.

    **``has_refs`` is advisory only** -- kept in the returned facts for
    observability, never for classification.  A commit held only by a
    detached ``HEAD`` whose only branch has been deleted carries no
    ``refs/heads`` entry and no ``packed-refs`` line, so this heuristic alone
    misreads a repository that plainly has history as having none.  The
    authoritative answer to "does a commit exist at all" is
    :func:`probe_reachable_commit`, which asks Git's own object model instead
    of inferring from ref-file presence.

    Promises:
    - Describe Git metadata and shallow boundaries without treating refs as proof of a commit.
    """
    git_dir = target / ".git"
    ref_root = common_dir if (git_dir.is_file() and common_dir is not None) else git_dir
    heads = ref_root / "refs" / "heads"
    has_refs = (ref_root / "packed-refs").exists() or (
        heads.is_dir() and any(heads.rglob("*"))
    )
    shallow = (git_dir / "shallow").exists() or (
        common_dir is not None and (common_dir / "shallow").exists()
    )
    return {
        "git_dir_present": git_dir.exists(),
        "shallow": shallow,
        "has_refs": bool(has_refs),
    }


def probe_reachable_commit(
    git: Resolved, git_token: Any, target: Path
) -> bool:
    """Authoritative determination, from Git's own object model, of whether
    the candidate has a reachable commit.

    ``git rev-parse --verify -q HEAD^{commit}`` answers correctly regardless
    of *how* a commit is reachable: exit ``0`` means a commit exists (a
    detached ``HEAD`` with its branch deleted included), exit ``1`` means
    ``HEAD`` does not resolve to one (an unborn repository -- genuinely no
    applicable input), and any other outcome is a result this runner does not
    trust enough to classify either way.

    Revalidates the resolved path and content **immediately** before passing
    the bound helper token. The helper revalidates it again before launch.

    Promises:
    - Identify whether a reachable commit exists using the bound Git reader.
    """
    revalidate(git, target)
    result = recorded_read(
        "runner", "commit",
        lambda: _GIT_READ.run_git(
            str(target), ("rev-parse", "--verify", "-q", "HEAD^{commit}"),
            executable=git_token, timeout=_SCREEN_TIMEOUT, output_limit=4096,
        ))
    if result.state != "completed":
        raise _read_failure("commit-reachability probe", result)
    if result.returncode == 0:
        return True
    if result.returncode == 1:
        return False
    raise Degraded(
        "the commit-reachability probe had an undocumented result; refusing"
    )


def _write_git_shim(path: str, git: Resolved, target: Path,
                    invocation_log: str, invocation_id: str,
                    remote_urls_present: bool, scenario: str) -> Resolved:
    """Materialize the fixed-operation shim from the verified helper buffer."""
    python = resolve_executable(sys.executable, target, os.path.dirname(sys.executable))
    revalidate(python, target)
    if not python.resolved.startswith(os.sep) or any(c.isspace() for c in python.resolved):
        raise Degraded("the isolated shim interpreter has no kernel-usable spelling")
    shebang = f"#!{python.resolved} -ISB\n"
    if len(shebang.encode("utf-8")) > 127:
        raise Degraded("the isolated shim interpreter exceeds the kernel shebang limit")
    startup = _GIT_READ.__cairn_startup_source__
    sources = dict(_GIT_READ.__cairn_sources__)
    if not isinstance(startup, bytes) or not startup:
        raise Degraded("the verified Git reader was bound without its startup helper")
    files = {name: base64.b64encode(data).decode("ascii") for name, data in sources.items()}
    pins = {name: hashlib.sha256(data).hexdigest() for name, data in sources.items()}
    expected = (git.lexical, git.resolved, git.digest)
    shim_source = r'''@@SHEBANG@@
import base64, hashlib, json, os, signal, stat, sys, types
@@LOADER@@
_cancelled = False
def _cancel(_signum, _frame):
    global _cancelled
    _cancelled = True
for _sig in (signal.SIGTERM, signal.SIGINT, getattr(signal, "SIGHUP", signal.SIGTERM)):
    try:
        signal.signal(_sig, _cancel)
    except (OSError, ValueError):
        pass
_STARTUP = base64.b64decode("@@STARTUP@@", validate=True)
if hashlib.sha256(_STARTUP).hexdigest() != "@@STARTUP_PIN@@":
    raise SystemExit(3)
_startup = types.ModuleType("_cairn_sweep_startup")
_startup.__file__ = "tool_startup.py"
exec(compile(_STARTUP, "<verified embedded startup helper>", "exec", dont_inherit=True),
     _startup.__dict__)
try:
    _services = load_services(_startup.load_service, ".", @@SERVICES@@)
    _git_read = _startup.load_git_reader(
        ".", startup_source=_STARTUP, services=_services, pins=@@PINS@@,
        sources={_name: base64.b64decode(_data, validate=True) for _name, _data in @@FILES@@.items()})
except Exception:
    raise SystemExit(3)
_TARGET = @@TARGET@@
_RECORD = @@RECORD@@
_RUN = @@RUN@@
_SCENARIO = @@SCENARIO@@
_GIT = @@GIT@@
_REMOTE_URLS = @@REMOTE@@
_MAX_BYTES = 1048576
_MAX_RECORDS = 4096
_MAX_RECORD = 4096
_git_read.set_cancel_check(lambda: _cancelled)
def _record(operation, phase, state="", code=None, reason=""):
    row = {"id": _RUN, "source": "shim", "operation": operation,
           "phase": phase, "scenario": _SCENARIO}
    if phase == "outcome":
        row.update(state=state, code=code, reason=reason)
    data = json.dumps(row, ensure_ascii=True, sort_keys=True).encode("ascii") + b"\n"
    if len(data) > _MAX_RECORD:
        raise SystemExit(3)
    prior, _key, _chain = _git_read.files.checked_bytes(_RECORD, _MAX_BYTES)
    if len(prior) + len(data) > _MAX_BYTES or prior.count(b"\n") >= _MAX_RECORDS:
        raise SystemExit(3)
    fd = os.open(_RECORD, os.O_WRONLY | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0))
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077:
            raise SystemExit(3)
        if os.write(fd, data) != len(data):
            raise SystemExit(3)
    finally:
        os.close(fd)
def _same_git(token):
    return (token is not None and token.lexical == _GIT[0]
            and token.resolved == _GIT[1] and token.digest == _GIT[2])
def _run():
    argv = sys.argv[1:]
    if argv == ["--version"]:
        operation = "version"
        git_args = None
    elif (len(argv) == 10 and argv[0] == "-C" and argv[1] == _TARGET
          and argv[2:] == ["log", "-p", "-U0", "--all", "--full-history",
                           "--text", "--no-textconv", "--no-ext-diff"]):
        operation = "log"
        git_args = ("log", "-p", "-U0", "--all", "--full-history", "--text",
                    "--no-textconv", "--no-ext-diff")
    elif argv == ["ls-remote", "--quiet", "--get-url"]:
        operation = "url"
        git_args = ("ls-remote", "--quiet", "--get-url")
    else:
        operation = "unknown"
        git_args = None
    _record(operation, "start")
    if operation == "unknown":
        _record(operation, "outcome", state="failed", code=2, reason="unsupported-operation")
        return 2
    try:
        token = _git_read.select_git(_TARGET, path_value=os.path.dirname(_GIT[0]))
        if not _same_git(token) or not _git_read.snapshot_still_matches(token):
            raise RuntimeError("git-identity-changed")
        if operation == "version":
            result = _git_read.version_probe(token, _TARGET, timeout=30)
        else:
            limit = (_git_read.HISTORY_MAX_BYTES if operation == "log"
                     else _git_read.ROOTS_MAX_BYTES)
            result = _git_read.run_git(
                _TARGET, git_args, executable=token, timeout=10, output_limit=limit)
        if _cancelled:
            state, reason = "failed", "cancelled"
        elif result.state == "completed":
            state = "completed"
            reason = "no-remote" if operation == "url" and result.returncode == 128 else ""
            if operation == "url" and result.returncode == 128 and _REMOTE_URLS:
                state, reason = "failed", "read-failed"
        else:
            state, reason = "failed", "read-failed"
        _record(operation, "outcome", state=state, code=result.returncode, reason=reason)
        if result.stdout:
            sys.stdout.buffer.write(result.stdout)
            sys.stdout.buffer.flush()
        return result.returncode if result.returncode is not None else 3
    except BaseException:
        _record(operation, "outcome", state="failed", code=3, reason="shim-failed")
        return 3
if __name__ == "__main__":
    raise SystemExit(_run())
'''
    shim_source = (shim_source.replace("@@SHEBANG@@", shebang)
                   .replace("@@STARTUP@@", base64.b64encode(startup).decode("ascii"))
                   .replace("@@STARTUP_PIN@@", hashlib.sha256(startup).hexdigest())
                   .replace("@@LOADER@@", _GIT_READ.worker.SERVICE_LOADER)
                   .replace("@@SERVICES@@", repr(_GIT_READ.worker.service_payload()))
                   .replace("@@FILES@@", repr(files))
                   .replace("@@PINS@@", repr(pins))
                   .replace("@@TARGET@@", repr(str(target)))
                   .replace("@@RECORD@@", repr(invocation_log))
                   .replace("@@RUN@@", repr(invocation_id))
                   .replace("@@SCENARIO@@", repr(scenario))
                   .replace("@@GIT@@", repr(expected))
                   .replace("@@REMOTE@@", repr(remote_urls_present)))
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    fd = os.open(path, flags, 0o700)
    try:
        payload = shim_source.encode("utf-8")
        if len(payload) > 1 << 20:
            raise Degraded("the fixed Git shim exceeds its byte cap")
        if os.write(fd, payload) != len(payload):
            raise Degraded("the fixed Git shim write was incomplete")
    finally:
        os.close(fd)
    os.chmod(path, 0o700)
    return python


def materialize_sweep_git_shim(workdir: str, target: Path, git: Resolved,
                                invocation_log: str, invocation_id: str,
                                remote_urls_present: bool,
                                scenario: str = "production") -> tuple[str, Resolved, Resolved]:
    """Promises:
    - Create and identify the bounded off-target POSIX shim or refuse.
    """
    if os.name != "posix":
        raise Degraded("full Git mediation is unavailable on this platform")
    parent = os.path.realpath(workdir, strict=True)
    exclusions = _GIT_READ.worktree_exclusions(str(target))
    _GIT_READ.assert_off_target(workdir, parent, exclusions)
    _GIT_READ.files.lstat_chain(parent)
    directory = os.path.join(parent, "git-shim")
    os.mkdir(directory, 0o700)
    rows = _GIT_READ.files.lstat_chain(directory)
    leaf = rows[-1]
    if (not stat.S_ISDIR(leaf.st_mode) or leaf.st_mode & 0o077
            or os.path.realpath(directory) != directory):
        raise Degraded("the owned Git shim directory failed validation")
    _GIT_READ.assert_off_target(directory, os.path.realpath(directory), exclusions)
    shim = os.path.join(directory, "git")
    python = _write_git_shim(shim, git, target, invocation_log, invocation_id,
                             remote_urls_present, scenario)
    _GIT_READ.files.checked_bytes(shim, 1 << 20)
    lexical = os.path.abspath(shim)
    resolved = os.path.realpath(lexical, strict=True)
    _GIT_READ.assert_off_target(lexical, resolved, exclusions)
    executable = Resolved("git", lexical, resolved, os.path.dirname(resolved),
                          file_digest(resolved))
    revalidate(executable, target)
    return directory, executable, python


_WINDOWS_LOG_OPTS = ("--full-history", "--root", "--diff-merges=first-parent",
                     "--text", "--no-textconv", "--no-ext-diff")
_WINDOWS_WORKER_MAX = 1 << 20


class WindowsFrozenHistory(NamedTuple):
    """Controller-attested store and immutable peeled commit roots.

    Promises:
    - Bind a repository and its frozen commit roots to their workspace and authority.
    """
    repository: Path
    root: Path
    authority: Path
    roots: tuple[str, ...]


class WindowsGitRelay(NamedTuple):
    """Promises:
    - Carry the Windows relay and checked worker identities with their private workspace.
    """
    executable: Resolved
    interpreter: Resolved
    worker: Path
    worker_digest: str
    private: WindowsInvocation


def windows_shim_operation(
    operation: str, git: Resolved, private: WindowsInvocation, record: str,
    invocation_id: str, scenario: str, remote_urls_present: bool,
    history: WindowsFrozenHistory | None,
) -> int:
    """Run one relay operation in the scanner's inherited Windows Job.

    Promises:
    - Record a fixed Windows Git operation and refuse unknown operations or unbound history.
    """
    if operation not in {"version", "url", "log"}:
        operation = "unknown"
    arguments = (record, invocation_id, "shim", operation)
    append_invocation(*arguments, "start", scenario=scenario, private=private)
    if operation == "unknown":
        append_invocation(*arguments, "outcome", scenario=scenario, private=private,
                           state="failed", code=2, reason="unsupported-operation")
        return 2
    try:
        revalidate(git, private.target)
        if operation == "log":
            if history is None:
                raise Degraded("frozen history has not been bound to the Windows relay")
            with win_private_open(history.repository, target=history.authority,
                                   directory=True, protected_root=history.root):
                token = select_git_reader_token(git, history.repository)
                result = _GIT_READ.run_git(
                    str(history.repository),
                    ("log", "-p", "-U0", *_WINDOWS_LOG_OPTS, *history.roots, "--"),
                    executable=token, timeout=10, output_limit=_GIT_READ.HISTORY_MAX_BYTES)
        else:
            token = select_git_reader_token(git, private.target)
            if operation == "version":
                result = _GIT_READ.version_probe(token, str(private.target), timeout=30)
            else:
                result = _GIT_READ.run_git(
                    str(private.target), ("ls-remote", "--quiet", "--get-url"),
                    executable=token, timeout=10, output_limit=_GIT_READ.ROOTS_MAX_BYTES)
        code = result.returncode
        state, reason = result.state, ""
        if state != "completed":
            state, reason = "failed", "read-failed"
        elif operation == "url" and code == 128 and not remote_urls_present:
            reason = "no-remote"
        elif code != 0:
            state, reason = "failed", "read-failed"
        if state == "completed" and result.stdout:
            if sys.stdout.buffer.write(result.stdout) != len(result.stdout):
                raise Degraded("the Windows Git relay output was incomplete")
            sys.stdout.buffer.flush()
    except (Degraded, _GIT_READ.GitReadError, OSError, ValueError):
        state, code, reason = "failed", 3, "shim-failed"
    append_invocation(*arguments, "outcome", scenario=scenario, private=private,
                       state=state, code=code, reason=reason)
    return code if state == "completed" and code is not None else 3


_WINDOWS_RELAY_SOURCE = r'''
using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;

static class CairnGit {
    [StructLayout(LayoutKind.Sequential)]
    struct StartupInfo {
        public uint Size;
        public IntPtr Reserved, Desktop, Title;
        public uint X, Y, Width, Height, XChars, YChars, Fill, Flags;
        public ushort Show, ReservedSize;
        public IntPtr ReservedBytes, Input, Output, Error;
    }

    [StructLayout(LayoutKind.Sequential)]
    struct StartupInfoEx {
        public StartupInfo Startup;
        public IntPtr Attributes;
    }

    [StructLayout(LayoutKind.Sequential)]
    struct ProcessInfo {
        public IntPtr Process, Thread;
        public uint ProcessId, ThreadId;
    }

    [DllImport("kernel32.dll", ExactSpelling = true)]
    static extern IntPtr GetCurrentProcess();
    [DllImport("kernel32.dll", ExactSpelling = true)]
    static extern IntPtr GetStdHandle(int number);
    [DllImport("kernel32.dll", ExactSpelling = true)]
    static extern bool DuplicateHandle(IntPtr process, IntPtr source, IntPtr target,
        out IntPtr duplicate, uint access, bool inherit, uint options);
    [DllImport("kernel32.dll", ExactSpelling = true)]
    static extern bool CloseHandle(IntPtr handle);
    [DllImport("kernel32.dll", ExactSpelling = true)]
    static extern bool InitializeProcThreadAttributeList(IntPtr list, int count,
        uint flags, ref IntPtr bytes);
    [DllImport("kernel32.dll", ExactSpelling = true)]
    static extern void DeleteProcThreadAttributeList(IntPtr list);
    [DllImport("kernel32.dll", ExactSpelling = true)]
    static extern bool UpdateProcThreadAttribute(IntPtr list, uint flags, IntPtr attribute,
        IntPtr value, IntPtr size, IntPtr previous, IntPtr bytes);
    [DllImport("kernel32.dll", ExactSpelling = true, CharSet = CharSet.Unicode)]
    static extern bool CreateProcessW(string application, StringBuilder command,
        IntPtr processSecurity, IntPtr threadSecurity, bool inherit, uint flags,
        IntPtr environment, string directory, ref StartupInfoEx startup, out ProcessInfo process);
    [DllImport("kernel32.dll", ExactSpelling = true)]
    static extern uint WaitForSingleObject(IntPtr handle, uint milliseconds);
    [DllImport("kernel32.dll", ExactSpelling = true)]
    static extern bool GetExitCodeProcess(IntPtr process, out uint code);

    static int RunWorker(string python, string operation) {
        IntPtr current = GetCurrentProcess();
        IntPtr[] stdio = new IntPtr[3];
        IntPtr attributes = IntPtr.Zero, handles = IntPtr.Zero, bytes = IntPtr.Zero;
        bool initialized = false;
        ProcessInfo child = new ProcessInfo();
        try {
            for (int index = 0; index < stdio.Length; index++) {
                IntPtr original = GetStdHandle(-10 - index);
                // Each child receives exactly these three inherited handles.
                if (original == IntPtr.Zero || original == new IntPtr(-1) ||
                    !DuplicateHandle(current, original, current, out stdio[index], 0, true, 2))
                    return 3;
            }
            InitializeProcThreadAttributeList(IntPtr.Zero, 1, 0, ref bytes);
            if (bytes.ToInt64() <= 0 || bytes.ToInt64() > 65536) return 3;
            attributes = Marshal.AllocHGlobal(bytes);
            initialized = InitializeProcThreadAttributeList(attributes, 1, 0, ref bytes);
            if (!initialized) return 3;
            int handleBytes = IntPtr.Size * stdio.Length;
            handles = Marshal.AllocHGlobal(handleBytes);
            for (int index = 0; index < stdio.Length; index++)
                Marshal.WriteIntPtr(handles, IntPtr.Size * index, stdio[index]);
            // PROC_THREAD_ATTRIBUTE_HANDLE_LIST
            if (!UpdateProcThreadAttribute(attributes, 0, new IntPtr(0x00020002),
                handles, new IntPtr(handleBytes), IntPtr.Zero, IntPtr.Zero)) return 3;
            StartupInfoEx startup = new StartupInfoEx();
            startup.Startup.Size = (uint)Marshal.SizeOf(typeof(StartupInfoEx));
            startup.Startup.Flags = 0x100; // STARTF_USESTDHANDLES
            startup.Startup.Input = stdio[0];
            startup.Startup.Output = stdio[1];
            startup.Startup.Error = stdio[2];
            startup.Attributes = attributes;
            var command = new StringBuilder("\"" + python + "\" " + @@ARGS@@ + " " + operation);
            // EXTENDED_STARTUPINFO_PRESENT | CREATE_NO_WINDOW. No Job breakaway.
            if (!CreateProcessW(python, command, IntPtr.Zero, IntPtr.Zero, true, 0x08080000,
                IntPtr.Zero, @@CWD@@, ref startup, out child)) return 3;
            uint code;
            return WaitForSingleObject(child.Process, UInt32.MaxValue) == 0 &&
                GetExitCodeProcess(child.Process, out code) ? unchecked((int)code) : 3;
        } finally {
            if (child.Thread != IntPtr.Zero) CloseHandle(child.Thread);
            if (child.Process != IntPtr.Zero) CloseHandle(child.Process);
            if (initialized) DeleteProcThreadAttributeList(attributes);
            if (attributes != IntPtr.Zero) Marshal.FreeHGlobal(attributes);
            if (handles != IntPtr.Zero) Marshal.FreeHGlobal(handles);
            foreach (IntPtr handle in stdio)
                if (handle != IntPtr.Zero) CloseHandle(handle);
        }
    }

    static bool Matches(string[] actual, string[] expected) {
        if (actual.Length != expected.Length) return false;
        for (int i = 0; i < actual.Length; i++)
            if (!String.Equals(actual[i], expected[i], StringComparison.Ordinal)) return false;
        return true;
    }

    static int Main(string[] args) {
        string operation = "unknown";
        if (Matches(args, new string[] {"--version"})) operation = "version";
        if (Matches(args, new string[] {"ls-remote", "--quiet", "--get-url"})) operation = "url";
        if (Matches(args, new string[] {@@LOG@@})) operation = "log";
        try {
            string python = @@PYTHON@@;
            for (string path = python; !String.IsNullOrEmpty(path); path = Path.GetDirectoryName(path)) {
                if ((File.GetAttributes(path) & FileAttributes.ReparsePoint) != 0) return 3;
            }
            using (var image = File.Open(python, FileMode.Open, FileAccess.Read, FileShare.Read))
            using (var sha = SHA256.Create()) {
                if (image.Length <= 0 || image.Length > 64 * 1024 * 1024) return 3;
                string digest = BitConverter.ToString(sha.ComputeHash(image)).Replace("-", "");
                if (!String.Equals(digest, @@DIGEST@@, StringComparison.OrdinalIgnoreCase)) return 3;
                return RunWorker(python, operation);
            }
        } catch { return 3; }
    }
}
'''


def _windows_job_process(
    argv: list[str], exe: Resolved, target: Path, env: dict[str, str],
    timeout: float, *, stdout_limit: int, stderr_limit: int,
):
    """Use the verified Windows Job capture without the origin-config input protocol."""
    revalidate(exe, target)
    snapshot = _GIT_READ.snapshot_executable(exe.lexical)
    if (snapshot is None or snapshot.resolved != exe.resolved
            or snapshot.digest != exe.digest or not _GIT_READ.snapshot_still_matches(snapshot)):
        raise Degraded("the supervised executable changed before launch")
    exclusions = _GIT_READ.worktree_exclusions(str(target))
    _GIT_READ.assert_off_target(exe.lexical, exe.resolved, exclusions)
    for key, value in _GIT_READ.base_environment().items():
        if key in {"SystemRoot", "WINDIR"}:
            env[key] = value
    try:
        result = _GIT_READ.capture_process(
            argv, env, _GIT_READ.neutral_cwd(str(target), exclusions), timeout,
            stdout_limit, stderr_limit, snapshot, str(target), exclusions=exclusions)
    except _GIT_READ.GitReadError as exc:
        raise Degraded("the Windows Job could not supervise the private process") from exc
    if result.state != "completed":
        raise Degraded("the Windows Job process timed out or cleanup was incomplete")
    return result


def _windows_worker_source(
    git: Resolved, private: WindowsInvocation, record: str, invocation_id: str,
    scenario: str, remote_urls_present: bool, history: WindowsFrozenHistory | None,
) -> bytes:
    startup_source = __cairn_startup_source__
    if not startup_source or len(startup_source) > _WINDOWS_WORKER_MAX:
        raise Degraded("verified worker source is missing or exceeds its byte cap")
    sweep_sources = {name: base64.b64encode(data).decode("ascii")
                     for name, data in __cairn_sources__.items()}
    sweep_pins = {name: hashlib.sha256(data).hexdigest()
                  for name, data in __cairn_sources__.items()}
    startup_path = str(_ROOT_API.get("__cairn_startup_file__", _ROOT_API["__file__"]))
    tools = os.path.dirname(startup_path)
    pins = {name: hashlib.sha256(data).hexdigest() for name, data in _GIT_READ.__cairn_sources__.items()}
    git_sources = {name: base64.b64encode(data).decode("ascii")
                   for name, data in _GIT_READ.__cairn_sources__.items()}
    history_expr = "None"
    if history is not None:
        repo, root, authority = map(str, (history.repository, history.root, history.authority))
        history_expr = (f"runner.git.WindowsFrozenHistory(Path({repo!r}), Path({root!r}), "
                        f"Path({authority!r}), {history.roots!r})")
    worker = f"""import base64, hashlib, sys
from pathlib import Path
{_GIT_READ.worker.SERVICE_LOADER}
startup_path = {startup_path!r}
startup = {{"__file__": startup_path, "__name__": "_cairn_windows_startup"}}
startup_source = base64.b64decode({base64.b64encode(startup_source).decode("ascii")!r})
if hashlib.sha256(startup_source).hexdigest() != {hashlib.sha256(startup_source).hexdigest()!r}:
    raise SystemExit(3)
exec(compile(startup_source, startup_path, "exec", dont_inherit=True), startup)
git_sources = {{name: base64.b64decode(data, validate=True)
               for name, data in {git_sources!r}.items()}}
services = load_services(startup["load_service"], {tools!r}, {_GIT_READ.worker.service_payload()!r})
git_read = startup["load_git_reader"]({tools!r}, sources=git_sources, pins={pins!r},
                                      startup_source=startup_source, services=services)
sweep_sources = {{name: base64.b64decode(data, validate=True)
                 for name, data in {sweep_sources!r}.items()}}
try:
    runner = startup["load_source_package"](
        "_cairn_windows_sweep", {os.path.dirname(__file__)!r}, sweep_sources,
        pins={sweep_pins!r}, startup_source=startup_source,
        attrs={{"__cairn_startup_api__": startup, "__cairn_git_read__": git_read,
               "__cairn_sweep_source__": sweep_sources.get("__init__.py")}})
except RuntimeError:
    raise SystemExit(3)
if len(sys.argv) != 2:
    raise SystemExit(3)
private = runner.workspace.WindowsInvocation(Path({str(private.target)!r}), Path({str(private.root)!r}))
raise SystemExit(runner.git.windows_shim_operation(
    sys.argv[1], runner.Resolved(*{tuple(git)!r}), private, {record!r}, {invocation_id!r},
    {scenario!r}, {remote_urls_present!r}, {history_expr}))
"""
    payload = worker.encode("utf-8")
    if len(payload) > _WINDOWS_WORKER_MAX:
        raise Degraded("the Windows Git worker exceeded its byte cap")
    return payload


def _windows_relay_source(
    python: Resolved, worker: Path, digest: str, private: WindowsInvocation,
) -> bytes:
    # The bootstrap executes the same bounded bytes it hashes. The command
    # suffix is one fixed operation token, never Git's original argv.
    bootstrap = (
        "import hashlib,sys\n"
        f"with open({str(worker)!r}, 'rb') as stream: data = stream.read({_WINDOWS_WORKER_MAX + 1})\n"
        f"if len(data) > {_WINDOWS_WORKER_MAX} or hashlib.sha256(data).hexdigest() != {digest!r}:\n"
        "    raise SystemExit(3)\n"
        "exec(compile(data, '<verified Windows Git worker>', 'exec', dont_inherit=True))\n"
    )
    arguments = subprocess.list2cmdline(["-I", "-S", "-B", "-c", bootstrap])
    scanner_args = ("-C", str(private.target), "log", "-p", "-U0", *_WINDOWS_LOG_OPTS)
    replacements = {
        "LOG": ", ".join(json.dumps(arg, ensure_ascii=True) for arg in scanner_args),
        "PYTHON": json.dumps(python.resolved, ensure_ascii=True),
        "DIGEST": json.dumps(python.digest, ensure_ascii=True),
        "ARGS": json.dumps(arguments, ensure_ascii=True),
        "CWD": json.dumps(_GIT_READ.neutral_cwd(str(private.target)), ensure_ascii=True),
    }
    return re.sub(r"@@([A-Z]+)@@", lambda match: replacements[match[1]],
                  _WINDOWS_RELAY_SOURCE).encode("ascii")


#: The two parent folders the inbox CLR host may report for the v4 compiler:
#: x64 Windows reports ``Framework64``; Windows on ARM64 reports ``FrameworkArm64``.
_WINDOWS_FRAMEWORK_FOLDERS = frozenset({"framework64", "frameworkarm64"})


def _expected_framework_directory(framework: Path, system_root: Path, version: str) -> bool:
    """True only for an absolute, normalized ``<SystemRoot>/.../<folder>/<version>``."""
    return (framework.is_absolute() and framework == Path(os.path.normpath(framework))
            and framework.is_relative_to(system_root)
            and framework.name.casefold() == version
            and framework.parent.name.casefold() in _WINDOWS_FRAMEWORK_FOLDERS)


def _windows_framework_directory(system_root: Path) -> Path:
    """Ask the inbox CLR host for the exact v4 compiler directory."""
    import ctypes as C
    from ctypes import wintypes as W
    from uuid import UUID

    def guid(value: str):
        return (C.c_ubyte * 16).from_buffer_copy(UUID(value).bytes_le)

    def method(interface, slot, result, *parameters):
        table = C.cast(interface, C.POINTER(C.POINTER(C.c_void_p)))[0]
        return C.WINFUNCTYPE(result, C.c_void_p, *parameters)(table[slot])

    host, runtime = C.c_void_p(), C.c_void_p()
    host_class = guid("9280188d-0e8e-4867-b30c-7fa83884e8de")
    host_interface = guid("d332db9e-b9b3-4125-8207-a14884f53216")
    runtime_interface = guid("bd39d1d2-ba2f-486a-89b0-b4b0cb466891")
    version = "v4.0.30319"
    try:
        create = C.WinDLL("mscoree.dll", winmode=0x800).CLRCreateInstance
        create.restype = C.c_long
        create.argtypes = [C.c_void_p, C.c_void_p, C.POINTER(C.c_void_p)]
        if create(C.byref(host_class), C.byref(host_interface), C.byref(host)) or not host:
            raise MissingExecutable("the Windows CLR host is unavailable")
        # ICLRMetaHost::GetRuntime is the first method after IUnknown.
        get_runtime = method(host, 3, C.c_long, W.LPCWSTR, C.c_void_p, C.POINTER(C.c_void_p))
        if get_runtime(host, version, C.byref(runtime_interface), C.byref(runtime)) or not runtime:
            raise MissingExecutable("the Windows CLR v4 runtime is unavailable")
        # ICLRRuntimeInfo::GetRuntimeDirectory follows GetVersionString.
        get_directory = method(runtime, 4, C.c_long, W.LPWSTR, C.POINTER(W.DWORD))
        directory = C.create_unicode_buffer(32768)
        size = W.DWORD(len(directory))
        if get_directory(runtime, directory, C.byref(size)) or not 0 < size.value <= len(directory):
            raise MissingExecutable("the Windows CLR runtime directory is unavailable")
    except (AttributeError, OSError) as exc:
        raise MissingExecutable("the Windows CLR host is unavailable") from exc
    finally:
        for interface in (runtime, host):
            if interface:
                method(interface, 2, W.ULONG)(interface)  # IUnknown::Release
    framework = Path(directory.value)
    if not _expected_framework_directory(framework, system_root, version):
        raise Degraded("the Windows CLR returned an unexpected compiler directory")
    return framework


@contextmanager
def windows_git_relay(
    private: WindowsInvocation, git: Resolved, record: str, invocation_id: str,
    remote_urls_present: bool, history: WindowsFrozenHistory | None,
    scenario: str = "production",
) -> Iterator[WindowsGitRelay]:
    """Build and hold the fixed Windows relay; no public scan dispatch calls this yet.

    Promises:
    - Build and verify a private Windows relay from captured worker inputs or refuse.
    """
    if history is not None and (
            not history.roots or not history.repository.is_absolute()
            or any(not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", oid) for oid in history.roots)
            or len({len(oid) for oid in history.roots}) != 1
            or sum(len(oid) + 1 for oid in history.roots) > 16 * 1024):
        raise Degraded("the Windows Git relay has invalid frozen roots")
    target = private.target
    revalidate(git, target)
    python = resolve_executable(sys.executable, target, os.path.dirname(sys.executable))
    revalidate(python, target)
    env = _GIT_READ.base_environment()
    if not env.get("SystemRoot"):
        raise MissingExecutable("the Windows compiler root is unavailable")
    framework = _windows_framework_directory(Path(env["SystemRoot"]))
    compiler_path = framework / "csc.exe"
    compiler = resolve_executable(str(compiler_path), target, str(framework))
    references = [framework / name for name in ("mscorlib.dll", "System.dll")]
    runtime_files = [*references, framework / "clr.dll"]
    if not all(path.is_file() for path in runtime_files):
        raise MissingExecutable("the Windows compiler framework assemblies are unavailable")
    for path in (compiler_path, *runtime_files):
        _GIT_READ.files.lstat_chain(str(path), leaf_regular=True)
    directory = private.root / ("relay-" + secrets.token_hex(8))
    hold_history = nullcontext()
    if history is not None:
        hold_history = win_private_open(history.repository, target=history.authority,
                                         directory=True, protected_root=history.root)
    with hold_history, win_private_create(directory, target=target, directory=True):
        worker = directory / "git_worker.py"
        payload = _windows_worker_source(
            git, private, record, invocation_id, scenario, remote_urls_present, history)
        digest = hashlib.sha256(payload).hexdigest()
        write_windows_private_bytes(worker, payload, private)
        source = directory / "git_relay.cs"
        write_windows_private_bytes(source, _windows_relay_source(
            python, worker, digest, private), private)
        relay = directory / "git.exe"
        env.update({"TMP": str(directory), "TEMP": str(directory)})
        _GIT_READ.assert_off_target(str(relay), str(relay),
                                     _GIT_READ.worktree_exclusions(str(target)))
        with win_private_open(source, target=target, directory=False, protected_root=private.root,
                               require_protected=True):
            result = _windows_job_process(
                [compiler.resolved, "/nologo", "/noconfig", "/nostdlib+", "/target:exe",
                 "/platform:anycpu", *(f"/reference:{path}" for path in references),
                 f"/out:{relay}", str(source)],
                compiler, target, env, 30, stdout_limit=65536, stderr_limit=65536)
        if result.returncode != 0:
            raise Degraded("the Windows Git relay compiler failed")
        with win_private_open(relay, target=target, directory=False, protected_root=private.root):
            executable = resolve_executable(str(relay), target, str(directory))
            revalidate(executable, target)
            with win_private_open(worker, target=target, directory=False,
                                   protected_root=private.root, require_protected=True):
                yield WindowsGitRelay(executable, python, worker, digest, private)


def supervised_process(argv: list[str], exe: Resolved, target: Path,
                        env: dict[str, str], cwd: str, timeout: float,
                        shim: Resolved | None = None,
                        interpreter: Resolved | None = None, *,
                        windows_relay: WindowsGitRelay | None = None):
    """Promises:
    - Recheck executable identities and refuse incomplete or timed-out child processes.
    """
    if os.name not in ("posix", "nt"):
        raise Degraded("bounded child supervision is unavailable")
    if os.name == "nt":
        if shim is not None or interpreter is not None:
            raise Degraded("full Git mediation is unavailable on Windows")
        version_form = argv == [exe.resolved, "--version"]
        current_tree_form = (
            len(argv) >= 3 and argv[0] == exe.resolved and argv[1] == "dir"
            and argv[2] == str(target) and os.path.isabs(argv[2])
        )
        history_form = (windows_relay is not None and argv[0:5] == [
            exe.resolved, "git", str(target), "--log-opts", " ".join(_WINDOWS_LOG_OPTS)])
        if argv[0:1] != [exe.resolved] or not (version_form or current_tree_form or history_form):
            raise Degraded("Windows supervision accepts only fixed adapter reads")
        if windows_relay is not None:
            if windows_relay.private.target != target:
                raise Degraded("the Windows relay belongs to another checkout")
            relay = windows_relay.executable
            revalidate(relay, target)
            revalidate(windows_relay.interpreter, target)
            if file_digest(str(windows_relay.worker)) != windows_relay.worker_digest:
                raise Degraded("the Windows Git worker changed before launch")
            windows_env = dict(env)
            windows_env.update({"PATH": relay.directory, "PATHEXT": ".EXE",
                                "NoDefaultCurrentDirectoryInExePath": "1"})
            result = _windows_job_process(
                argv, exe, target, windows_env, timeout,
                stdout_limit=8 * 1024 * 1024, stderr_limit=64 * 1024)
            return types.SimpleNamespace(returncode=result.returncode,
                                         stdout=result.stdout, stderr=b"")
    revalidate(exe, target)
    if shim is not None:
        revalidate(shim, target)
    if interpreter is not None:
        revalidate(interpreter, target)
    snapshot = _GIT_READ.snapshot_executable(exe.lexical)
    if (snapshot is None or snapshot.resolved != exe.resolved
            or snapshot.digest != exe.digest
            or not _GIT_READ.snapshot_still_matches(snapshot)):
        raise Degraded("the supervised executable changed before launch")
    exclusions = _GIT_READ.worktree_exclusions(str(target))
    _GIT_READ.assert_off_target(exe.lexical, exe.resolved, exclusions)
    if os.name == "nt":
        try:
            cwd = _GIT_READ.neutral_cwd(str(target), exclusions)
        except _GIT_READ.GitReadError:
            raise Degraded("the neutral Windows working directory is unavailable") from None
        windows_env = dict(env)
        base_env = _GIT_READ.base_environment()
        for key in ("SystemRoot", "WINDIR"):
            if key in base_env:
                windows_env[key] = base_env[key]
        env = windows_env
    try:
        result = _GIT_READ.capture_process(
            argv, env, cwd, timeout, 8 * 1024 * 1024, 64 * 1024,
            snapshot, str(target), exclusions=exclusions,
        )
    except _GIT_READ.GitReadError:
        raise Degraded("the supervised process could not be started safely") from None
    if result.state != "completed":
        raise Degraded("the supervised process timed out or cleanup was incomplete")
    return types.SimpleNamespace(returncode=result.returncode,
                                 stdout=result.stdout, stderr=b"")
