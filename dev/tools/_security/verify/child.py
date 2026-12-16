# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Launch a local check with authenticated source bytes in an isolated interpreter."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

from . import __cairn_process__
from .registry import Degraded, RegistryEntry, _LAUNCHER_REL

#: The CLOSED allowlist of environment variables a dispatched child inherits.
#: Mirrors ``templates/modules/team-gated/_security/audit/tools.py``'s
#: ``_ENV_ALLOWLIST`` rationale verbatim: a denylist cannot have the
#: completeness property under test -- only named variables ever reach a
#: child, no matter what a future proxy or credential variable is called.
_CHILD_ENV_ALLOWLIST: frozenset[str] = frozenset({
    "PATH", "HOME", "LANG",
    "TMPDIR", "TEMP", "TMP",
    # Windows minimum for an interpreter to start at all.
    "SYSTEMROOT", "SystemRoot", "COMSPEC", "PATHEXT", "USERPROFILE",
    "APPDATA", "LOCALAPPDATA", "NUMBER_OF_PROCESSORS",
    "PROCESSOR_ARCHITECTURE",
})
#: Name prefixes the allowlist also admits (locale only) -- the CPython
#: runtime itself may inject an ``LC_CTYPE`` into a child's own environment
#: under PEP 538 legacy-C-locale coercion, independent of anything this
#: dispatcher passes; excluding it would not stop it from appearing and
#: would only make this constant lie about what a child actually receives.
_CHILD_ENV_ALLOWLIST_PREFIXES: tuple[str, ...] = ("LC_",)

_CHILD_TIMEOUT_S = 60.0
_CHILD_OUTPUT_CAP_BYTES = 65536  # 64 KiB -- a JSON evidence report is small.
_CHILD_POLL_S = 0.02


def _build_child_env(credential_names: tuple[str, ...] = ()) -> dict[str, str]:
    env = {
        k: v for k, v in os.environ.items()
        if k in _CHILD_ENV_ALLOWLIST or k.startswith(_CHILD_ENV_ALLOWLIST_PREFIXES)
    }
    for name in credential_names:
        if os.environ.get(name):
            env[name] = os.environ[name]
    return env


# ---------------------------------------------------------------------------
# Trusted child invocation -- fixed command arguments, closed-allowlist env, a
# neutral temp cwd, bounded wall clock AND bounded captured bytes on both
# streams (T6-T10).
# ---------------------------------------------------------------------------

def _read_capped(path: Path, cap: int) -> bytes:
    try:
        with path.open("rb") as handle:
            return handle.read(cap)
    except OSError:
        return b""


_HANDOFF_LIMIT = 6 * 1024 * 1024

# The child executes the captured launcher with its original lexical origin.
# The private handoff is authenticated by its digest from the parent command.
_CHILD_BOOTSTRAP = """
import base64, hashlib, json, sys

handoff_path, digest, origin, limit, *args = sys.argv[1:]
with open(handoff_path, "rb") as handle:
    payload = handle.read(int(limit) + 1)
if len(payload) > int(limit) or hashlib.sha256(payload).hexdigest() != digest:
    raise SystemExit(20)
sources = {name: base64.b64decode(data, validate=True)
           for name, data in json.loads(payload).items()}
sys.argv = [origin, *args]
globals().update(__file__=origin, __cairn_security_sources__=sources)
exec(compile(sources["dev/tools/security.py"], origin, "exec", dont_inherit=True))
"""


def run_child(
    entry: RegistryEntry, repo_root: Path, sources: dict[str, bytes],
    command: str, credential_names: tuple[str, ...] = (),
) -> tuple[object, bytes]:
    """Launch the admitted command from the already bound source bytes.

    Promises:
    - Pass the captured sources in a bounded, digest-checked handoff.
    - Use only allowed variables and named local API credentials. Limit time
      and output and return process status and capped stdout.
    """
    payload = json.dumps({name: base64.b64encode(data).decode("ascii")
                          for name, data in sources.items()}).encode("ascii")
    if len(payload) > _HANDOFF_LIMIT:
        raise Degraded("runner source handoff exceeds its size limit")
    env = _build_child_env(credential_names)
    with tempfile.TemporaryDirectory(prefix="cairn-secver-") as td:
        cwd = Path(td)
        handoff = cwd / "source"
        handoff.write_bytes(payload)
        origin = repo_root / _LAUNCHER_REL
        argv = [sys.executable, "-I", "-c", _CHILD_BOOTSTRAP,
                str(handoff), hashlib.sha256(payload).hexdigest(), str(origin),
                str(_HANDOFF_LIMIT), command, *entry.argv_mode]
        out_p = cwd / "stdout.bin"
        err_p = cwd / "stderr.bin"
        with out_p.open("wb") as out_f, err_p.open("wb") as err_f:
            result = __cairn_process__.run(
                argv, env, str(cwd), _CHILD_TIMEOUT_S, stdout=out_f, stderr=err_f,
                cap=_CHILD_OUTPUT_CAP_BYTES, poll_s=_CHILD_POLL_S)
        out_bytes = _read_capped(out_p, _CHILD_OUTPUT_CAP_BYTES)
    return result, out_bytes
