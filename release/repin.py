#!/usr/bin/env python3
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
# SPDX-License-Identifier: MIT
"""Re-pin checksums and re-anchor the gate, as one command a person runs.

``status`` reads and writes nothing: it shows what the engine's AST pin and
the gate manifest owe, and which commits touched the files involved.
``packet`` writes the authorization packet and the launcher for an ordinary
ceremony into ``--ceremony-dir``, from the anchor's own launcher template; a
ceremony that changes an authority file is built by hand and this refuses it.
``package`` computes the AST pin's transaction (the new baseline bytes, and the
known-new file when it must change), prints its digest and writes only into
``--ceremony-dir``.  The write itself, ``apply_pin``, never commits: it stops
after one ``yes`` and prints the ``git commit`` line.  ``ceremony`` runs the
whole re-anchor at a terminal: it compares the launcher's digest, checks the
packet, the launcher against the anchor's template, the committed record,
the roster and the anchor signature, refuses a signing key that is loaded in any
agent or stored without a passphrase, writes an owed AST pin and stops, or runs
the launcher's two stages, asks you to read two summaries and verifies the
signature it gets.  The only secret is the passphrase you type at the signer's
own prompt; this tool never reads it.  It never pushes.  Nothing runs this
unprompted.

Every check reads the committed tree (``HEAD``), never the working tree: the
files are extracted from raw git objects, the code this process runs is
compared byte for byte with the signed anchor's manifest before it is
imported, the ten listed files are loaded by file location and the extraction is
never on the import path, and the process itself runs isolated (``-I``) with a
fresh bytecode folder.  A same-user edit to this file is outside what it can detect.

Promises:
- Refuses a baseline preparation whose external roster is substituted,
  before collecting anything.
- Refuses a missing or malformed reader record, with no traceback.
- Requires the reader record argument for a baseline preparation.
- Refuses a ceremony that changes an authority file, and writes nothing.
- Refuses a transition package for the wrong signer.
"""
import os
import sys

if __name__ == "__main__":
    if not sys.flags.isolated:
        if any(arg.startswith("--reviewed-layout-sha256") for arg in sys.argv[1:]):
            raise SystemExit("Run the reviewed layout bootstrap with the bound Python and -I.")
        os.execv(sys.executable,
                 [sys.executable, "-I", os.path.abspath(__file__), *sys.argv[1:]])
    import tempfile
    sys.pycache_prefix = tempfile.mkdtemp(prefix="repin-pyc-")

import argparse
import ast
import hashlib
import importlib.machinery
import importlib.util
import io
import json
import re
import secrets
import shlex
import shutil
import stat
import subprocess
import sysconfig
import tempfile
import types
import unicodedata
from pathlib import Path

ANCHOR_REF = "refs/cairn/gate-anchor"
MANIFEST_REL = "tests/fixtures/gate_manifest.json"
REPIN_REL = "release/repin.py"
RUNBOOK = "release/REANCHOR_RUNBOOK.md"
#: Files whose bytes must equal the anchor's before anything is imported: the
#: modules this process imports (the seven `_gate_preflight` loads and their
#: package marker), the AST child's module and the driver.  `repin.py` is the
#: running file and is judged separately.
LISTED = ["tests/__init__.py", "tests/_ast_attest.py",
          "tests/_gate_manifest.py", "tests/_gate_preflight.py",
          "tests/_gate_reanchor.py", "tests/_gate_transition.py",
          "tests/_oracle.py", "tests/_oracle_activation.py",
          "tests/_oracle_trust.py", "release/reanchor_ceremony.py"]
BASELINE_REL = "tests/fixtures/scaffold_ast_baseline.json"
KNOWN_NEW_REL = "tests/fixtures/scaffold_ast_known_new.json"
VERIFIER_REL = "tests/_gate_manifest.py"
VERIFIER_SCANNER_PATHS = [
    "tests/__init__.py", "tests/_gate_manifest.py",
    "tests/_gate_preflight.py", "tests/_gate_reanchor.py",
    "tests/_gate_transition.py", "tests/_oracle.py",
    "tests/_oracle_activation.py", "tests/_oracle_trust.py",
    "release/reanchor_ceremony.py",
]
VERIFIER_MANIFEST_REL = "tests/fixtures/gate_manifest.json"
# Raw paths at a signed anchor made before the layout move.
LEGACY_VERIFIER_MANIFEST_REL = "bootstrap/tests/fixtures/gate_manifest.json"
LEGACY_VERIFIER_SCANNER_PATHS = (
    "bootstrap/tests/__init__.py", "bootstrap/tests/_gate_manifest.py",
    "bootstrap/tests/_gate_preflight.py", "bootstrap/tests/_gate_reanchor.py",
    "bootstrap/tests/_gate_transition.py", "bootstrap/tests/_oracle.py",
    "bootstrap/tests/_oracle_activation.py", "bootstrap/tests/_oracle_trust.py",
    "scripts/reanchor_ceremony.py",
)
LEGACY_VERIFIER_REL = "bootstrap/tests/_gate_manifest.py"
LEGACY_LAUNCHER_REL = "bootstrap/reanchor-launcher.template.sh"
LEGACY_ROSTER_REL = "bootstrap/tests/fixtures/protected_test_roster.json"
LAYOUT_CATALOG_REL = "install/_scaffold/layout_catalog.py"
LAYOUT_ROSTER_REL = "tests/fixtures/protected_test_roster.json"
VERIFIER_PACKET = "verifier-evidence.json"
OBSERVER_SOURCE = '''import importlib.util, json, os, sys
from pathlib import Path
capture, nonce, prior, candidate, tool, *args = sys.argv[1:]
spec = importlib.util.spec_from_file_location("prior_gate_manifest", tool)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
original_collect = module._collect
calls = []
def collect(repo):
    result = original_collect(repo)
    calls.append((repo, result))
    return result
module._collect = collect
sys.argv = [tool, *args]
exit_code = module.main()
if len(calls) != 1:
    raise SystemExit(81)
if type(exit_code) is not int:
    raise SystemExit(82)
repo, result = calls[0]
envelope = json.dumps({"nonce": nonce, "prior_anchor": prior, "candidate": candidate,
    "target_repo": str(repo), "call_count": len(calls), "exit": result[2],
    "verifier_exit": exit_code,
    "node_ids": result[0], "skip_xfail_marked": result[1]}, sort_keys=True).encode()
fd = os.open(capture, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
with os.fdopen(fd, "wb") as stream:
    stream.write(envelope)
raise SystemExit(exit_code)
'''

LAYOUT_COLLECT = '''def collect(repo):
    fd, output = tempfile.mkstemp(suffix=".json")
    os.close(fd)
    try:
        env = dict(os.environ, CAIRN_GATE_COLLECT_OUT=output)
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "tests", "--collect-only", "-q",
             "-p", "tests._gate_manifest", "-p", "no:cacheprovider"],
            cwd=str(repo), env=env, capture_output=True, check=False)
        data = json.loads(Path(output).read_text(encoding="utf-8"))
        ids = sorted(data["collected"])
        marked = sorted(data["marked"])
    finally:
        Path(output).unlink(missing_ok=True)

    old_paths = {new: old for old, new in paths}
    def prior_id(node):
        path, sep, suffix = node.partition("::")
        return old_paths.get(path, path) + sep + suffix

    raw_calls.append((ids, marked))
    translated = (sorted(map(prior_id, ids)),
                  sorted(map(prior_id, marked)), result.returncode)
    calls.append((repo, translated))
    return translated
'''


def layout_observer_source():
    start = OBSERVER_SOURCE.index("def collect(repo):")
    stop = OBSERVER_SOURCE.index("module._collect = collect", start)
    source = OBSERVER_SOURCE[:start] + LAYOUT_COLLECT + OBSERVER_SOURCE[stop:]
    source = source.replace("import importlib.util, json, os, sys",
                            "import importlib.util, json, os, subprocess, sys, tempfile")
    source = source.replace("capture, nonce, prior, candidate, tool, *args",
                            "capture, nonce, prior, candidate, tool, mapfile, *args")
    source = source.replace("original_collect = module._collect",
                            "paths = json.loads(Path(mapfile).read_bytes())\nraw_calls = []")
    source = source.replace('"verifier_exit": exit_code,',
                            '"verifier_exit": exit_code,\n'
                            '    "raw_node_ids": raw_calls[0][0], '
                            '"raw_skip_xfail_marked": raw_calls[0][1],')
    return source


LAYOUT_SCAN_SOURCE = '''import json, sys
from pathlib import Path
prior_tools, repo, prior, candidate, manifest, path_map = sys.argv[1:]
sys.path.insert(0, str(Path(prior_tools) / "bootstrap" / "tests"))
import _gate_preflight as P
repo = Path(repo)
data = json.loads(Path(manifest).read_bytes())
paths = dict(json.loads(Path(path_map).read_bytes()))
old_tree, new_tree = (P._resolve_tree(ref, repo=repo) for ref in (prior, candidate))
changed = P._changed_paths(old_tree, new_tree, repo=repo)
if len(changed) != len(set(changed)):
    raise SystemExit("duplicate path in the prior scanner change set")
frozen = set(data["frozen_files"])
cascade = set(P.G.CASCADE_MUTABLE)
phase = set(P.G.PHASE_SPLIT_TARGETS)
# P explicitly freezes this protected phase-split test in its active roster.
# Keep that signed byte check if its earlier phase note is also present.
phase -= frozen & set(data["protected_roster"]["protected_python_paths"])
old_decides = set(P.declared_authority_closure()) | set(P._DECIDES_BEYOND_CLOSURE)
decides = old_decides | {paths.get(path, path) for path in old_decides}
inverse = {new: old for old, new in paths.items() if old != new}
classes = {}
for raw in changed:
    path = raw.decode("utf-8", "surrogateescape")
    old = inverse.get(path, path)
    P._verify_display(raw, P._display_path(raw))
    classes[raw] = P._classify_path(old, frozen, cascade, phase, P.G._MANIFEST_REL)
    if (P.R.A.is_sensitive(old)
            or old.startswith(P._SCAN_NEW_FILE_ROOTS)
            and not old.startswith(P._SCAN_NEW_FILE_EXCLUDED)
            or path.startswith(("install/", "release/")) and old == path):
        decides.add(path)
scan, _ = P._scan_range(old_tree, new_tree, changed, classes, frozenset(decides), repo=repo)
print(json.dumps({"digest": P.scan_digest(scan), "scan": scan}, sort_keys=True))
'''


class Refuse(Exception):
    """A check failed.  The text says what happened, why, and what to do next."""


D = None  # the anchor's encode_display, loaded once the anchor is read


def d(value):
    """Text from git, files or children, made safe for a terminal."""
    if D is None:
        # Pre-boot verifier preparation must not import candidate code merely to
        # get the anchor's encoder. Escape the text until P has been authenticated.
        return (value if isinstance(value, str) else
                bytes(value).decode("utf-8", "surrogateescape")).encode(
                    "unicode_escape").decode("ascii")
    return D(value if isinstance(value, str)
             else bytes(value).decode("utf-8", "surrogateescape"))


def say(*parts):
    print(*parts, flush=True)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


GIT = shutil.which("git") or "git"
_GIT_FLAGS = ["--no-replace-objects", "-c", "core.useReplaceRefs=false",
              "-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false",
              "-c", "core.quotePath=false", "-c", "core.pager=cat"]


def git_env():
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0", LC_ALL="C",
               GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    return env


def git(repo, *args, input=None, check=True):
    """Run git without the caller's configuration; bytes out, None on failure."""
    r = subprocess.run([GIT, "-C", str(repo), *_GIT_FLAGS, *args], input=input,
                       capture_output=True, env=git_env(), check=False)
    if r.returncode == 0:
        return r.stdout
    if check:
        raise Refuse(f"git {args[0]} failed (exit {r.returncode})"
                     + (f": {d(r.stderr.strip())}" if D else "")
                     + ". Nothing was written. Fix the repository, then run again.")
    return None


def git_text(repo, *args):
    return git(repo, *args).decode().strip()


# ---------------------------------------------------------------------------
# the reading order: resolve, read the anchor as data, extract, compare, import
# ---------------------------------------------------------------------------

def load_encoder(repo, anchor, tmp, *, session_rel="dev/tools/session.py"):
    """The one terminal encoder, from the anchor's tree: HEAD's copy never runs."""
    spec = f"{anchor}:{session_rel}"
    oid = git(repo, "rev-parse", "--verify", spec, check=False)
    blob = git(repo, "cat-file", "blob", spec, check=False)
    if oid is None or blob is None:
        raise Refuse("the anchor's tree has no dev/tools/session.py, the source of the "
                     "display encoder. Nothing was written. Ask the Maintainer.")
    path = tmp / "anchor-session" / "session.py"
    path.parent.mkdir()
    path.write_bytes(blob)
    if sha(path.read_bytes()) != sha(blob):
        raise Refuse("the extracted encoder module differs from the anchor's blob.")
    spec_ = importlib.util.spec_from_file_location("anchor_session", path)
    mod = importlib.util.module_from_spec(spec_)
    sys.modules["anchor_session"] = mod
    spec_.loader.exec_module(mod)
    if not hasattr(mod, "encode_display"):
        raise Refuse("the anchor's dev/tools/session.py has no encode_display.")
    return mod.encode_display, oid.decode().strip(), path


def cat_blobs(repo, oids):
    raw = git(repo, "cat-file", "--batch", input="".join(o + "\n" for o in oids).encode())
    out, pos = {}, 0
    for oid in oids:
        end = raw.index(b"\n", pos)
        name, kind, size = raw[pos:end].split()
        if name.decode() != oid or kind != b"blob":
            raise Refuse(f"git cat-file returned something other than blob {oid}.")
        out[oid] = raw[end + 1:end + 1 + int(size)]
        pos = end + 1 + int(size) + 1
    return out


def extract(repo, head, dest):
    """Write HEAD's tracked files into dest from raw objects.

    Not ``git archive``: it obeys a tracked ``.gitattributes`` (``export-ignore``
    drops a file, ``export-subst`` rewrites one).  Refuses symlinks, submodules,
    tracked compiled files, names equal after case-folding or normalisation and
    any path that would land outside ``dest``.
    """
    ents, seen = [], {}
    for rec in git(repo, "ls-tree", "-r", "-z", "--full-tree", head).split(b"\0"):
        if not rec:
            continue
        meta, _, raw = rec.partition(b"\t")
        mode, _, oid = meta.decode().split()
        path = raw.decode("utf-8", "surrogateescape")
        parts = path.split("/")
        key = unicodedata.normalize("NFD", unicodedata.normalize("NFD", path).casefold())
        if mode not in ("100644", "100755"):
            raise Refuse(f"the tree holds a symlink or submodule (mode {mode}) at "
                         f"{d(path)}. Remove it from the commit, then run again.")
        if any(p in ("", ".", "..") or p.lower() == ".git" for p in parts):
            raise Refuse(f"the tree holds the unusable path {d(path)}.")
        if path.endswith(".pyc") or "__pycache__" in parts:
            raise Refuse(f"a compiled file is tracked: {d(path)}. Python would run it "
                         f"in place of its source. Remove it from the commit.")
        if key in seen:
            raise Refuse(f"{d(path)} and {d(seen[key])} are one name on a "
                         f"case-insensitive disk. Rename one in a new commit.")
        seen[key] = path
        ents.append((mode, oid, path))
    if not ents:
        raise Refuse("HEAD tracks no files, so there is nothing to read.")
    blobs, root = cat_blobs(repo, [e[1] for e in ents]), dest.resolve()
    for _mode, oid, path in ents:
        target = root.joinpath(*path.split("/"))
        if root not in target.resolve().parents:
            raise Refuse(f"{d(path)} would be written outside the extraction folder.")
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "xb") as fh:
            fh.write(blobs[oid])
        if sha(target.read_bytes()) != sha(blobs[oid]):
            raise Refuse(f"{d(path)} read back from disk differs from its blob.")
    return ents


def baseline_prepare(repo, candidate, approved_roster, reader_record, output_dir):
    """Prepare a no-predecessor baseline package from one committed candidate.

    The approved roster and reader record are inputs from outside the candidate.
    Candidate code is collected only in an extracted tree with an allowlisted
    environment; it never receives the caller's signing credentials. This
    command prepares evidence only and cannot sign or move a ref.
    """
    repo = Path(repo).resolve()
    candidate = git_text(repo, "rev-parse", "--verify", candidate + "^{commit}")
    if git(repo, "cat-file", "blob", f"{candidate}:{REPIN_REL}", check=False) != Path(__file__).read_bytes():
        raise Refuse("running release/repin.py differs from the committed candidate; commit and review it first.")
    output = _plain_absolute_path(output_dir)
    parent = output.parent
    if output.exists() or output.is_symlink() or parent.is_symlink() or not parent.is_dir():
        raise Refuse("baseline package path must be new, with an existing plain parent.")
    roster_path = _plain_absolute_path(approved_roster)
    reader_path = _plain_absolute_path(reader_record)
    for path in (roster_path, reader_path):
        if path.is_symlink() or not path.is_file():
            raise Refuse("independent approved roster and reader record must be plain files.")
        if path == repo or repo in path.parents:
            raise Refuse("approved roster and reader record must be supplied outside the candidate checkout.")
    if output == repo or repo in output.parents:
        raise Refuse("baseline package must be written outside the candidate checkout.")
    roster_raw = roster_path.read_bytes()
    reader_raw = reader_path.read_bytes()
    reader = _unique_json(reader_raw, "baseline reader record")
    if (not isinstance(reader, dict)
            or reader.get("schema") != "cairn-baseline-reader/v1"
            or reader.get("candidate") != candidate
            or reader.get("roster_sha256") != sha(roster_raw)
            or not isinstance(reader.get("reviewer"), str) or not reader["reviewer"].strip()
            or reader.get("reviewed") is not True):
        raise Refuse("independent reader record is missing, malformed, or bound to different inputs.")

    temp = Path(tempfile.mkdtemp(prefix="repin-baseline-"))
    try:
        extracted = temp / "candidate"
        ents = extract(repo, candidate, extracted)
        required = baseline_required_paths()
        paths = {path for _mode, _oid, path in ents}
        sys.path.insert(0, str(extracted))
        try:
            import importlib
            gm = importlib.import_module("tests._gate_manifest")
            gp = importlib.import_module("tests._gate_preflight")
            approved = gm._roster_from_bytes(roster_raw, require_initial_approval=True)
            if not required.issubset(paths):
                raise Refuse("candidate is missing required baseline or authority files: "
                             + ", ".join(sorted(required - paths)))
            if approved["path"] not in required or git(
                    repo, "cat-file", "blob", f"{candidate}:{approved['path']}",
                    check=False) != roster_raw:
                raise Refuse("candidate roster differs from the independently supplied approved roster.")
        except (OSError, RuntimeError, ValueError, KeyError, ImportError) as exc:
            if isinstance(exc, Refuse):
                raise
            raise Refuse(f"independent approved roster is invalid: {exc}") from None
        engine = sorted(p for _m, _o, p in ents
                        if re.fullmatch(r"install/_scaffold/[^/]+\.py", p))
        probe_ctx = {"repo": repo, "head": candidate, "anchor": "no-signed-predecessor",
                     "ext": extracted, "tmp": temp, "engine": engine, "ents": ents,
                     "closure_changed": [], "baseline_mode": True,
                     "session_oid": git_text(repo, "rev-parse",
                                              f"{candidate}:dev/tools/session.py")}
        transaction = build_transaction(probe_ctx, baseline=True)
        if transaction is not None:
            raise Refuse("candidate still owes reviewed AST or lockfile preparation. Complete and "
                         "commit those changes before preparing the final baseline package.")
        # Load the candidate's manifest producer and independent static checker
        # from the extracted candidate, then compare their derived static fields.
        try:
            manifest = gm.produce(extracted, protected_roster=approved)
            static = gp.rederive_static_manifest(candidate, protected_roster=approved, repo=repo)
            if manifest.get("collection", {}).get("node_ids") == []:
                raise Refuse("candidate collection is empty.")
            manifest = gp.authoritative_manifest(manifest, static)
        except (OSError, RuntimeError, ValueError, KeyError, ImportError) as exc:
            if isinstance(exc, Refuse):
                raise
            raise Refuse(f"candidate static derivation failed: {exc}") from None
        finally:
            if sys.path and sys.path[0] == str(extracted):
                sys.path.pop(0)
        raw_manifest = dump(manifest)
        # Bind the program that prepares and installs this baseline too. The
        # reader's record is a review of the whole execution path, not just the
        # shared checker modules.
        tool_hashes = {p: sha(git(repo, "cat-file", "blob", f"{candidate}:{p}"))
                       for p in sorted(required) if p.endswith(".py") or p in
                       (RUNBOOK, "release/reanchor.sh", "release/reanchor-launcher.template.sh",
                        "dev/.cairn/allowed_signers")}
        package = {"schema": "cairn-baseline-package/v1", "candidate": candidate,
                   "candidate_tree_sha256": _candidate_tree_digest(repo, candidate),
                   "roster_sha256": sha(roster_raw), "manifest_sha256": sha(raw_manifest),
                   "collection_sha256": sha(dump({"node_ids": manifest["collection"]["node_ids"],
                                                   "skip_xfail_marked": manifest["collection"]["skip_xfail_marked"]})),
                   "interpreter": sys.version.split()[0], "python": os.path.realpath(sys.executable),
                   "python_sha256": sha(Path(os.path.realpath(sys.executable)).read_bytes()),
                   "tool_hashes": tool_hashes, "reader_record_sha256": sha(reader_raw),
                   "reader_record": str(reader_path), "old_anchor_id": (
                       git(repo, "rev-parse", "--verify", ANCHOR_REF + "^{commit}",
                           check=False) or b"missing").decode().strip()}
        packet = dump(package)
        baseline_ctx = {"repo": repo, "head": candidate, "baseline": package,
                        "baseline_manifest": raw_manifest}
        check_record(baseline_ctx, sha(packet), package["reader_record_sha256"],
                     baseline_record=reader_path)
        build_packet(baseline_ctx, output, baseline=True)
        say(f"prepared baseline package for candidate {candidate}; no authority changed")
        say(f"manifest {sha(raw_manifest)}; collection {manifest['collection']['node_count']} nodes; "
            f"reader record {sha(reader_raw)}")
        return package
    finally:
        shutil.rmtree(temp, ignore_errors=True)


def ctx_baseline_tool_paths():
    """The independent derivation and manifest producer used for preparation."""
    return ["tests/_gate_manifest.py", "tests/_gate_preflight.py"]


def baseline_required_paths():
    """Closed candidate input set used by both reader preparation and packaging."""
    return {"tests/fixtures/protected_test_roster.json",
            MANIFEST_REL, REPIN_REL, RUNBOOK, "dev/.cairn/allowed_signers", "dev/tools/session.py",
            "release/reanchor.sh", "release/reanchor-launcher.template.sh",
            *LISTED, *ctx_baseline_tool_paths()}


def baseline_reader_inputs(repo, candidate, approved_roster, output):
    """Write a reviewer-editable record draft bound to independently derived C1 inputs."""
    repo = _plain_absolute_path(repo)
    candidate = git_text(repo, "rev-parse", "--verify", candidate + "^{commit}")
    if git(repo, "cat-file", "blob", f"{candidate}:{REPIN_REL}") != Path(__file__).read_bytes():
        raise Refuse("running reader-input tool differs from release/repin.py at the committed candidate.")
    roster_path, output_path = _plain_absolute_path(approved_roster), _plain_absolute_path(output)
    if (roster_path.is_symlink() or not roster_path.is_file()
            or output_path.exists() or output_path.is_symlink() or output_path.parent.is_symlink()
            or not output_path.parent.is_dir()):
        raise Refuse("approved roster must be a plain file and reader draft must be a new file in a plain folder.")
    if any(path == repo or repo in path.parents for path in (roster_path, output_path)):
        raise Refuse("approved roster and reader draft must be outside the candidate checkout.")
    roster_raw = roster_path.read_bytes()
    tmp = Path(tempfile.mkdtemp(prefix="repin-baseline-reader-"))
    try:
        extracted = tmp / "candidate"
        ents = extract(repo, candidate, extracted)
        required = baseline_required_paths()
        paths = {path for _mode, _oid, path in ents}
        if not required.issubset(paths):
            raise Refuse("candidate is missing required baseline or authority files: "
                         + ", ".join(sorted(required - paths)))
        sys.path.insert(0, str(extracted))
        try:
            import importlib
            gm = importlib.import_module("tests._gate_manifest")
            gp = importlib.import_module("tests._gate_preflight")
            approved = gm._roster_from_bytes(roster_raw, require_initial_approval=True)
            if (approved["path"] not in required or git(
                    repo, "cat-file", "blob", f"{candidate}:{approved['path']}", check=False) != roster_raw):
                raise Refuse("candidate roster differs from the independently supplied approved roster.")
            engine = sorted(p for _mode, _oid, p in ents
                            if re.fullmatch(r"install/_scaffold/[^/]+\.py", p))
            transaction = build_transaction(
                {"repo": repo, "head": candidate, "anchor": "no-signed-predecessor",
                 "ext": extracted, "tmp": tmp, "engine": engine, "ents": ents,
                 "closure_changed": [], "baseline_mode": True,
                 "session_oid": git_text(repo, "rev-parse", f"{candidate}:dev/tools/session.py")},
                baseline=True)
            if transaction is not None:
                raise Refuse("candidate still owes reviewed AST or lockfile preparation; commit it before reader review.")
            manifest = gm.produce(extracted, protected_roster=approved)
            static = gp.rederive_static_manifest(candidate, protected_roster=approved, repo=repo)
            if not manifest.get("collection", {}).get("node_ids"):
                raise Refuse("candidate collection is empty.")
            manifest = gp.authoritative_manifest(manifest, static)
        except (OSError, RuntimeError, ValueError, KeyError, ImportError) as exc:
            if isinstance(exc, Refuse):
                raise
            raise Refuse(f"candidate reader inputs could not be derived: {exc}") from None
        finally:
            if sys.path and sys.path[0] == str(extracted):
                sys.path.pop(0)
        manifest_raw = dump(manifest)
        tool_hashes = {p: sha(git(repo, "cat-file", "blob", f"{candidate}:{p}"))
                       for p in sorted(required) if p.endswith(".py") or p in
                       (RUNBOOK, "release/reanchor.sh", "release/reanchor-launcher.template.sh",
                        "dev/.cairn/allowed_signers")}
        record = {"schema": "cairn-baseline-reader/v1", "candidate": candidate,
                  "roster_sha256": sha(roster_raw), "manifest_sha256": sha(manifest_raw),
                  "collection_sha256": sha(dump({"node_ids": manifest["collection"]["node_ids"],
                                                   "skip_xfail_marked": manifest["collection"]["skip_xfail_marked"]})),
                  "interpreter": sys.version.split()[0], "tool_hashes": tool_hashes,
                  "reviewer": "", "reviewed": False}
        write_new(output_path, dump(record))
        say(f"wrote unreviewed reader draft {output_path} for candidate {candidate}; "
            "independently verify every field, then fill reviewer and reviewed before preparation")
        return record
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def baseline_install(repo, candidate, package_dir, approved_roster, reader_record,
                     signing_key, expected_fingerprint, confirmed_package_sha256):
    """Install a reviewed baseline package through the existing signed-commit path.

    This is intentionally separate from ``ceremony``: an absent or invalid
    prior anchor never selects it. All package, reader, candidate and signer
    checks happen before the first signing operation. Candidate tests are not
    run here; collection is the reader-bound result prepared in C1.
    """
    repo = _plain_absolute_path(repo)
    candidate = git_text(repo, "rev-parse", "--verify", candidate + "^{commit}")
    if git_text(repo, "rev-parse", "--verify", "HEAD^{commit}") != candidate:
        raise Refuse("baseline installation requires HEAD to be the exact reviewed candidate.")
    if git(repo, "status", "--porcelain", check=False):
        raise Refuse("baseline installation requires a clean candidate worktree and index.")
    if git(repo, "cat-file", "blob", f"{candidate}:{REPIN_REL}") != Path(__file__).read_bytes():
        raise Refuse("running installer differs from release/repin.py at the reviewed candidate.")

    package_dir = _plain_absolute_path(package_dir)
    roster_path = _plain_absolute_path(approved_roster)
    reader_path = _plain_absolute_path(reader_record)
    for path in (package_dir, roster_path, reader_path):
        if path == repo or repo in path.parents:
            raise Refuse("package, approved roster and reader record must be outside the checkout.")
    if package_dir.is_symlink() or not package_dir.is_dir():
        raise Refuse("baseline package directory must be a plain directory.")
    if any(path.is_symlink() or not path.is_file() for path in (roster_path, reader_path)):
        raise Refuse("approved roster and reader record must be plain files.")
    package_file, manifest_file = package_dir / "baseline-package.json", package_dir / "gate_manifest.json"
    if any(path.is_symlink() or not path.is_file() for path in (package_file, manifest_file)):
        raise Refuse("baseline package and manifest must be plain files.")
    package_raw, manifest_raw = package_file.read_bytes(), manifest_file.read_bytes()
    if sha(package_raw) != confirmed_package_sha256:
        raise Refuse("baseline package bytes differ from the independently confirmed digest.")
    package = _unique_json(package_raw, "baseline package")
    expected_fields = {"schema", "candidate", "candidate_tree_sha256", "roster_sha256",
                       "manifest_sha256", "collection_sha256", "interpreter", "python",
                       "python_sha256", "tool_hashes", "reader_record_sha256",
                       "reader_record", "old_anchor_id"}
    if (not isinstance(package, dict) or set(package) != expected_fields
            or package.get("schema") != "cairn-baseline-package/v1"):
        raise Refuse("baseline package has an unknown schema or fields.")
    roster_raw, reader_raw = roster_path.read_bytes(), reader_path.read_bytes()
    if (len(package_raw) > 8 * 1024 * 1024 or len(manifest_raw) > 8 * 1024 * 1024
            or len(roster_raw) > 2 * 1024 * 1024 or len(reader_raw) > 2 * 1024 * 1024
            or not isinstance(package.get("tool_hashes"), dict)
            or not package["tool_hashes"]
            or any(not isinstance(k, str) or not isinstance(v, str)
                   or not re.fullmatch(r"[0-9a-f]{64}", v)
                   for k, v in package["tool_hashes"].items())
            or not re.fullmatch(r"[0-9a-f]{64}", confirmed_package_sha256 or "")):
        raise Refuse("baseline package or independent inputs are malformed or exceed their size limits.")
    if (package["candidate"] != candidate
            or package["candidate_tree_sha256"] != _candidate_tree_digest(repo, candidate)
            or package["roster_sha256"] != sha(roster_raw)
            or package["manifest_sha256"] != sha(manifest_raw)
            or package["reader_record_sha256"] != sha(reader_raw)
            or package["reader_record"] != str(reader_path)
            or package["interpreter"] != sys.version.split()[0]
            or package["python"] != os.path.realpath(sys.executable)
            or package["python_sha256"] != sha(Path(os.path.realpath(sys.executable)).read_bytes())):
        raise Refuse("baseline package is stale or mismatched against candidate, roster, reader, or interpreter.")
    manifest = _unique_json(manifest_raw, "baseline manifest")
    if not isinstance(manifest, dict):
        raise Refuse("baseline manifest is not a JSON object.")
    if sha(dump({"node_ids": manifest.get("collection", {}).get("node_ids"),
                 "skip_xfail_marked": manifest.get("collection", {}).get("skip_xfail_marked")})) != package["collection_sha256"]:
        raise Refuse("baseline package collection digest does not match its manifest.")
    if not re.fullmatch(r"SHA256:[A-Za-z0-9+/]{43}", expected_fingerprint or ""):
        raise Refuse("supply the independently authorized signer fingerprint.")
    reader = _unique_json(reader_raw, "baseline reader record")
    if not isinstance(reader, dict):
        raise Refuse("independent baseline reader record is not a JSON object.")
    expected_reader = {"schema": "cairn-baseline-reader/v1", "candidate": candidate,
                       "roster_sha256": package["roster_sha256"],
                       "manifest_sha256": package["manifest_sha256"],
                       "collection_sha256": package["collection_sha256"],
                       "interpreter": package["interpreter"],
                       "tool_hashes": package["tool_hashes"]}
    if (set(reader) != set(expected_reader) | {"reviewer", "reviewed"}
            or any(reader.get(key) != value for key, value in expected_reader.items())
            or reader.get("reviewed") is not True
            or not isinstance(reader.get("reviewer"), str) or not reader["reviewer"].strip()):
        raise Refuse("independent baseline reader record is missing, malformed or stale.")

    tmp = Path(tempfile.mkdtemp(prefix="repin-baseline-install-"))
    try:
        extracted = tmp / "candidate"
        entries = extract(repo, candidate, extracted)
        paths = {path for _mode, _oid, path in entries}
        if set(package["tool_hashes"]) != set(package["tool_hashes"]).intersection(paths):
            raise Refuse("baseline package tool closure contains a path outside the candidate.")
        for rel, digest in package["tool_hashes"].items():
            if not isinstance(digest, str) or sha((extracted / rel).read_bytes()) != digest:
                raise Refuse(f"candidate execution closure differs from package at {d(rel)}.")
        required_tool_hashes = (set(LISTED) | set(ctx_baseline_tool_paths())
                                | {REPIN_REL, "dev/tools/session.py", "dev/.cairn/allowed_signers"})
        if required_tool_hashes - set(package["tool_hashes"]):
            raise Refuse("baseline package does not bind the complete installer and checker closure.")
        # Imports below come only from the raw-object extraction whose full
        # closure has just been checked. No candidate test module is imported.
        before = set(sys.modules)
        made = {}
        try:
            made = load_listed(extracted, extracted / "dev/tools/session.py")
            check_loaded(before, made, extracted, package["tool_hashes"])
            gm = sys.modules["tests._gate_manifest"]
            gp = sys.modules["tests._gate_preflight"]
            roster = gm._roster_from_bytes(roster_raw, require_initial_approval=True)
            static = gp.rederive_static_manifest(candidate, protected_roster=roster, repo=repo)
            rebuilt = gp.authoritative_manifest(manifest, static)
            if dump(rebuilt) != manifest_raw:
                raise Refuse("baseline manifest static fields do not rederive from the candidate.")
            reader_ctx = {"repo": repo, "head": candidate, "baseline": package}
            check_record(reader_ctx, sha(package_raw), package["reader_record_sha256"],
                         baseline_record=reader_path)
            signer_path, signer_fingerprint = gp.validate_signing_key(signing_key)
            if signer_fingerprint != expected_fingerprint:
                raise Refuse("signing key does not match the independently authorized fingerprint.")
            signer_roster_path = extracted / "dev/.cairn/allowed_signers"
            signer_roster_raw = signer_roster_path.read_bytes()
            public = Path(signer_path).read_text(encoding="utf-8").split()
            if len(public) < 2 or not any(
                    fields[i:i + 2] == public[:2]
                    for line in signer_roster_raw.decode("utf-8").splitlines()
                    for fields in [line.split()] for i in range(max(0, len(fields) - 1))):
                raise Refuse("signing key is not present in the candidate's reader-bound signer roster.")
            principals = gp.parse_principals(signer_roster_raw.decode("utf-8"))
            width = len(git_text(repo, "rev-parse", "--verify", "HEAD^{commit}"))
            observed_anchor = git_text(repo, "rev-parse", "--verify",
                                       ANCHOR_REF + "^{commit}") if git(
                                           repo, "rev-parse", "--verify", ANCHOR_REF + "^{commit}",
                                           check=False) else "0" * width
            branch = git_text(repo, "symbolic-ref", "HEAD")
            if not branch.startswith("refs/heads/") or git_text(repo, "rev-parse", branch) != candidate:
                raise Refuse("baseline install requires the reviewed candidate at the current branch tip.")
            gp._require_direct_ref(branch, repo=repo)
            if git(repo, "rev-parse", "--verify", ANCHOR_REF, check=False):
                gp._require_direct_ref(ANCHOR_REF, repo=repo)
            say("Baseline installation inputs checked:")
            say(f"  reviewed candidate {candidate}")
            say(f"  package digest {confirmed_package_sha256} (supplied via --confirm-package-sha256; matches package bytes)")
            say(f"  approved roster digest {package['roster_sha256']}")
            say(f"  reader record digest {package['reader_record_sha256']}")
            say(f"  authorized signer fingerprint {expected_fingerprint}")
            say("Invoke this only after the separate Maintainer Decision authorizes these exact inputs. "
                "It signs one manifest-only commit and atomically advances the branch and anchor; it "
                "does not certify the historical anchor or publish refs.")
            message = ("Cairn forward trust baseline\n\n"
                       f"Candidate: {candidate}\nCandidate tree SHA-256: {package['candidate_tree_sha256']}\n"
                       f"Manifest SHA-256: {package['manifest_sha256']}\n"
                       f"Approved roster SHA-256: {package['roster_sha256']}\n"
                       f"Reader record SHA-256: {package['reader_record_sha256']}\n"
                       f"Authorized signer: {expected_fingerprint}\n"
                       f"Observed prior anchor: {observed_anchor}\n")
            new, blob = gp._construct_signed_commit(repo, candidate, manifest_raw, message,
                                                     signing_key=signer_path)
            gp.verify_constructed(repo, new, candidate,
                                  manifest_sha256="sha256:" + package["manifest_sha256"], message=message,
                                  principals=principals, roster_path=signer_roster_path,
                                  expected_fingerprint=expected_fingerprint)
            ok, detail = gp._advance_both_refs(repo, branch, new, branch_old=candidate,
                                               anchor_old=observed_anchor)
            if not ok:
                raise Refuse("atomic branch and anchor update refused; neither ref moved: " + detail)
            gp._sync_worktree(repo, manifest_raw, blob)
            say(f"installed reviewed baseline {new}; atomic refs advanced from observed anchor {observed_anchor}")
            return new
        finally:
            for name in reversed([n for n in made if n in sys.modules]):
                del sys.modules[name]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


#: The in-process modules, each after the ones it imports.  The others in LISTED
#: are the empty package marker (loaded first) and the AST child's module.
LOAD = ["tests._oracle_trust", "tests._oracle", "tests._oracle_activation",
        "tests._gate_transition", "tests._gate_manifest",
        "tests._gate_reanchor", "tests._gate_preflight",
        "release.reanchor_ceremony"]


def load_listed(ext, session_path):
    """Load the listed modules by file location under their dotted names.

    The extraction never joins ``sys.path``, so nothing else in the commit can be
    found by an import. The release parent package has an empty search path
    and the tests package marker is read from the verified extraction.
    Returns each loaded name with the file it came from."""
    made = {"anchor_session": session_path}
    release = types.ModuleType("release")
    release.__path__ = []
    release.__spec__ = importlib.machinery.ModuleSpec("release", None, is_package=True)
    sys.modules["release"] = made["release"] = release
    try:
        for name in ["tests", *LOAD]:
            path = ext / "tests/__init__.py" if name == "tests" else \
                ext.joinpath(*name.split(".")).with_suffix(".py")
            spec = importlib.util.spec_from_file_location(
                name, path, submodule_search_locations=[] if name == "tests" else None)
            mod = sys.modules[name] = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            parent_name, _, leaf = name.rpartition(".")
            if parent_name:
                setattr(sys.modules[parent_name], leaf, mod)
            made[name] = path
    except ImportError as exc:
        raise Refuse(f"a checked module imported something outside the checked list ({d(str(exc))}). "
                     f"Nothing further was run.")
    return made


def check_loaded(before, made, ext, frozen):
    """Judge every module this boot added by where the import system loaded it from
    (``__spec__``), never by the module's own ``__file__``, which it can reset."""
    stdlib = [os.path.realpath(sysconfig.get_path(k)) for k in ("stdlib", "platstdlib")]
    for name in sorted(set(sys.modules) - before):
        origin = getattr(getattr(sys.modules[name], "__spec__", None), "origin", None)
        if name in made:
            ours = made[name]
            if isinstance(ours, types.ModuleType):
                ok = sys.modules[name] is ours and origin is None
            else:
                rel = os.path.relpath(ours, ext)
                ok = (origin is not None and os.path.realpath(origin) == os.path.realpath(ours)
                      and (name == "anchor_session" or sha(Path(ours).read_bytes()) == frozen.get(rel)))
            if ok:
                continue
        elif origin in ("built-in", "frozen"):
            continue
        elif origin and "site-packages" not in os.path.realpath(origin) and any(
                os.path.realpath(origin).startswith(s + os.sep) for s in stdlib):
            continue
        raise Refuse(f"the module {name} loaded from {d(str(origin))}, which is not on the "
                     f"checked list. Nothing further was run.")


def boot(repo, tmp, *, prior_authority=False, prior_pin=False, anchor_id=None, head_id=None,
         expected_fingerprint=None):
    """The reading order.  Returns the context every verb works from."""
    global D
    before = set(sys.modules)
    repo = Path(repo).resolve()
    if Path(git_text(repo, "rev-parse", "--show-toplevel")).resolve() != repo:
        raise Refuse("this script is not inside the top level of its repository.")
    live_head = git_text(repo, "rev-parse", "--verify", "HEAD^{commit}")
    head = head_id or live_head
    if live_head != head:
        raise Refuse(f"HEAD moved from the reviewed candidate {head} to {live_head}.")
    live_anchor = git(repo, "rev-parse", "--verify", ANCHOR_REF + "^{commit}", check=False)
    if anchor_id is None and live_anchor is None:
        raise Refuse(f"{ANCHOR_REF} does not resolve in this repository. Fetch it: "
                     f"git fetch origin '+{ANCHOR_REF}:{ANCHOR_REF}'")
    anchor = anchor_id or live_anchor.decode().strip()
    if live_anchor is None or live_anchor.decode().strip() != anchor:
        raise Refuse("the trusted anchor moved while this command was starting.")
    manifest_raw = git(repo, "cat-file", "blob", f"{anchor}:{MANIFEST_REL}", check=False)
    if manifest_raw is None:
        raise Refuse("the anchor has no current-layout manifest. A legacy anchor requires "
                     "the reviewed repository-layout transition.")
    man = json.loads(manifest_raw)
    frozen = {k: (v if isinstance(v, str) else v["sha256"])
              for k, v in man.get("frozen_files", {}).items()}
    if not frozen:
        raise Refuse("the anchored manifest lists no frozen files.")
    D, session_oid, session_path = load_encoder(repo, anchor, tmp)
    ext = tmp / "ext"
    ents = extract(repo, head, ext)
    authority = tmp / "authority" if prior_authority else ext
    if prior_authority:
        extract(repo, anchor, authority)
        if prior_pin:
            checker = authority / "tests" / "_ast_attest.py"
            prior_driver = authority / REPIN_REL
            if (not checker.is_file() or sha(checker.read_bytes()) != frozen.get("tests/_ast_attest.py")
                    or not prior_driver.is_file() or sha(prior_driver.read_bytes()) != frozen.get(REPIN_REL)):
                raise Refuse("the prior AST checker or pin preparer is not byte-pinned by its signed manifest.")
    for rel in LISTED:
        got = sha((authority / rel).read_bytes()) if (authority / rel).is_file() else None
        if got != frozen.get(rel):
            raise Refuse(f"{rel} at HEAD does not equal the anchor's entry "
                         f"({got} against {frozen.get(rel)}). Its bytes decide what "
                         f"this tool runs, so nothing was imported. Only the by-hand "
                         f"ceremony in {RUNBOOK} anchors new bytes.")
    made = load_listed(authority, session_path)
    ctx = {k: sys.modules[v] for k, v in (("gm", "tests._gate_manifest"),
                                          ("gp", "tests._gate_preflight"),
                                          ("rc", "release.reanchor_ceremony"))}
    check_loaded(before, made, authority, frozen)
    running = Path(__file__).read_bytes()
    entry = frozen.get(REPIN_REL)
    at_head = (ext / REPIN_REL).read_bytes() if (ext / REPIN_REL).is_file() else None
    state = ("not committed at HEAD" if at_head is None else
             "anchored" if entry == sha(at_head) == sha(running) else
             "no anchored entry" if entry is None else "differs from the anchor")
    ctx.update(repo=repo, tmp=tmp, ext=ext, head=head, anchor=anchor, man=man,
               frozen=frozen, ents=ents, session_oid=session_oid, repin_state=state,
               prior_authority=prior_authority,
               prior_pin=prior_pin,
               authority=authority,
               expected_fingerprint=expected_fingerprint,
               engine=sorted(p for _, _, p in ents if re.fullmatch(
                   r"install/_scaffold/[^/]+\.py", p)))
    if not ctx["engine"]:
        raise Refuse("HEAD tracks no install/_scaffold/*.py, so the engine set is empty.")
    if prior_pin:
        ctx["prior_ast_checker"] = authority / "tests" / "_ast_attest.py"
        try:
            spec = importlib.util.spec_from_file_location("_repin_prior_authority", authority / REPIN_REL)
            prior_driver = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(prior_driver)
        except Exception as exc:
            raise Refuse(f"the signed prior pin preparer cannot be loaded: {d(str(exc))}")
        ctx["prior_driver"] = prior_driver
    # The authority files, from the byte-compared checker; a blob-id difference
    # from the anchor is a transition, which an AST pin never carries.
    members = ctx["gp"].declared_authority_closure()
    ctx["closure"] = members
    ctx["closure_changed"] = [m for m in members if
                              git(repo, "rev-parse", f"{anchor}:{m}", check=False)
                              != git(repo, "rev-parse", f"{head}:{m}", check=False)]
    return ctx


def check_head(ctx):
    now = git_text(ctx["repo"], "rev-parse", "--verify", "HEAD^{commit}")
    if now != ctx["head"]:
        raise Refuse(f"HEAD moved from {ctx['head']} to {now} while this ran. Nothing "
                     f"was written. Run again.")


def authenticate_transition(repo, tmp, expected_fingerprint):
    """Resolve P and C once, authenticate P before loading any prior authority, and freeze both IDs."""
    if not re.fullmatch(r"SHA256:[A-Za-z0-9+/]{43}", expected_fingerprint or ""):
        raise Refuse("supply the independently trusted prior signer fingerprint.")
    anchor = git_text(repo, "rev-parse", "--verify", ANCHOR_REF + "^{commit}")
    candidate = git_text(repo, "rev-parse", "--verify", "HEAD^{commit}")
    if not re.fullmatch(r"[0-9a-f]{40,64}", anchor) or not re.fullmatch(r"[0-9a-f]{40,64}", candidate):
        raise Refuse("the prior anchor and candidate must resolve to full commit IDs.")
    roster = tmp / "transition-prior-roster"
    roster_raw = git(repo, "cat-file", "blob", f"{anchor}:{ROSTER_REL}", check=False)
    if roster_raw is None:
        raise Refuse("the authenticated prior anchor has no signer roster.")
    write_new(roster, roster_raw)
    good, state, signer = verify_checkpoint(repo, anchor, roster, expected_fingerprint)
    if not good:
        raise Refuse(f"prior anchor {anchor} did not verify by the independently trusted fingerprint "
                     f"({state}, signer {signer!r}).")
    candidate_driver = git(repo, "cat-file", "blob", f"{candidate}:{REPIN_REL}", check=False)
    if candidate_driver is None or candidate_driver != Path(__file__).read_bytes():
        raise Refuse("the running preparation script differs from release/repin.py at exact candidate C.")
    if (git_text(repo, "rev-parse", "--verify", ANCHOR_REF + "^{commit}") != anchor
            or git_text(repo, "rev-parse", "--verify", "HEAD^{commit}") != candidate):
        raise Refuse("the prior anchor or candidate moved during authentication.")
    return anchor, candidate


def check_transition_anchor(ctx):
    """Recheck P and its exact signer at each transition approval boundary."""
    if not (ctx.get("transition_pin") or ctx.get("transition_packet")):
        return
    anchor = git_text(ctx["repo"], "rev-parse", "--verify", ANCHOR_REF + "^{commit}")
    if anchor != ctx["anchor"]:
        raise Refuse("the authenticated prior anchor moved; no transition action is authorized.")
    good, state, signer = verify_checkpoint(ctx["repo"], ctx["anchor"],
                                            ctx["authority"] / ROSTER_REL,
                                            ctx["expected_fingerprint"])
    if not good:
        raise Refuse(f"the prior anchor no longer verifies by the independently trusted fingerprint "
                     f"({state}, signer {signer!r}).")


# ---------------------------------------------------------------------------
# the engine's AST pin: what is owed, and which commits touched it
# ---------------------------------------------------------------------------

_AST_CHILD = r'''
import json, os, re, sys
root, fx, checker, mods = sys.argv[1], sys.argv[2] + "/", sys.argv[3], sys.argv[4:]
if checker == "-":
    sys.path.append(root + "/tests")
    import _ast_attest as A
else:
    spec = __import__("importlib.util", fromlist=["spec_from_file_location"]).spec_from_file_location("prior_ast_attest", checker)
    A = __import__("importlib.util", fromlist=["module_from_spec"]).module_from_spec(spec)
    spec.loader.exec_module(A)
base = json.load(open(fx + "scaffold_ast_baseline.json"))
known = json.load(open(fx + "scaffold_ast_known_new.json"))
merged, _ = A._merge_current([root + "/" + m for m in mods])
problems, changed, missing, dup, new = A._classify(base, merged)
rel = lambda p: os.path.relpath(p, root)
fresh = [k for k in new if not A._is_per_module_necessity(k)]
print(json.dumps({
    "isolated": sys.flags.isolated, "prefix": sys.pycache_prefix, "baseline_n": len(base),
    "changed": {k: [v[0], v[1], rel(v[2])] for k, v in changed.items()},
    "spans": {k: A.digest_module(v[2])[k]["span"] for k, v in changed.items()},
    "missing": missing, "dup": dup,
    "duplicate_named": sorted(k for k in merged if re.match(r"^(FunctionDef|AsyncFunctionDef|ClassDef):.+#(?:[2-9]|[1-9][0-9]+)$", k)),
    "new_known": {k: sorted(x for x, _ in merged[k]) for k in fresh},
    "new_files": {k: rel(merged[k][0][1]) for k in fresh}}))
'''


def ast_view(ctx, fixtures=None):
    """Run the AST comparison in a child: isolated, fresh bytecode folder."""
    fixtures = fixtures or ctx["ext"] / Path(BASELINE_REL).parent
    prefix = tempfile.mkdtemp(dir=ctx["tmp"], prefix="pyc-")
    checker = str(ctx["prior_ast_checker"]) if ctx.get("prior_ast_checker") else "-"
    r = subprocess.run([sys.executable, "-I", "-X", f"pycache_prefix={prefix}", "-c",
                        _AST_CHILD, str(ctx["ext"]), str(fixtures), checker, *ctx["engine"]], cwd=ctx["tmp"],
                       env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"}, capture_output=True)
    if r.returncode:
        raise Refuse(f"the AST comparison failed: {d(r.stderr.strip())}")
    out = json.loads(r.stdout)
    if not out["isolated"] or out["prefix"] != prefix:
        raise Refuse("the AST child did not run isolated with the fresh bytecode folder.")
    old = json.loads((fixtures / Path(KNOWN_NEW_REL).name).read_bytes())
    new = out["new_known"]
    out["rekeyed"] = sorted(k for k in old if k in new and sorted(old[k]) != new[k])
    out["added"] = sorted(set(new) - set(old))
    out["dropped"] = sorted(set(old) - set(new))
    out["owed"] = bool(out["changed"] or out["rekeyed"] or out["added"] or out["dropped"])
    return out


def provenance(ctx, files):
    """The commits since the baseline's last pin that touched *files*, each with
    the plans or proposals its message names.  Shown, never a refusal."""
    repo, head = ctx["repo"], ctx["head"]
    pin = git_text(repo, "log", "-1", "--format=%H", head, "--", BASELINE_REL)
    if not pin or not files:
        return []
    names = {}
    for _m, _o, path in ctx["ents"]:
        if re.fullmatch(r"dev/(plans|proposals)/.+\.md", path) and "_template" not in path:
            stem = path.rsplit("/", 1)[1][:-3]
            slug = re.sub(r"^\d{4}-\d\d-\d\d-[^-]+-", "", stem)
            text = (ctx["ext"] / path).read_text("utf-8", "replace")
            hit = re.search(r"^\*\*Status\*\*:\s*(.+)$", text, re.M)
            names[stem] = (slug, hit.group(1).strip() if hit else "no Status line")
    raw = git(repo, "log", "--format=%H%x1f%s%x1f%b%x1e", f"{pin}..{head}", "--", *sorted(files))
    rows = []
    for rec in raw.decode("utf-8", "surrogateescape").split("\x1e"):
        if not rec.strip("\n"):
            continue
        cid, subject, body = rec.strip("\n").split("\x1f", 2)
        low = (subject + "\n" + body).lower()
        named = [(s, st) for s, (slug, st) in sorted(names.items())
                 if (len(s) >= 6 and s.lower() in low) or (len(slug) >= 6 and slug.lower() in low)]
        rows.append((cid, subject, named))
    return rows


def show_provenance(rows):
    say(f"\nCommits since the last pin that touched those files: {len(rows)}")
    for cid, subject, named in rows:
        say(f"  {cid[:10]}  {d(subject)}")
        for stem, status in named:
            say(f"      the message names `{d(stem)}` (status `{d(status)}`)")
        if not named:
            say("      the message names no plan or proposal")


def first_screen(ctx):
    pin = ctx["man"]["interpreter"]["version_info"]
    gitsha = sha(Path(GIT).read_bytes()) if os.path.isfile(GIT) else "unreadable"
    say(f"HEAD     {ctx['head']}\nanchor   {ctx['anchor']}")
    say(f"git      {d(GIT)}  sha256 {gitsha}")
    say(f"python   {sys.version.split()[0]}  (the anchor pins {pin[0]}.{pin[1]}; "
        f"{'match' if list(sys.version_info[:2]) == pin[:2] else 'DIFFERENT MINOR'})")
    say(f"process  isolated={bool(sys.flags.isolated)}  compiled files go to "
        f"{d(str(sys.pycache_prefix))}")
    if ctx.get("layout_evidence"):
        say(f"checked  the reviewed relocated import roster before loading; "
            f"the display encoder is the anchor's blob {ctx['session_oid']}")
    else:
        source = "the anchor" if ctx["prior_authority"] else "HEAD"
        say(f"checked  {len(LISTED)} files at {source} equal the anchor's entries before any import; "
            f"the display encoder is the anchor's blob {ctx['session_oid']}")
    say(f"repin    {REPIN_REL}: {ctx['repin_state']}")
    changed = ctx["closure_changed"]
    say(f"closure  {len(changed)} of {len(ctx['closure'])} authority files differ from the anchor"
        + "".join(f"\n           {d(m)}" for m in changed))


def show_ast(ctx, view):
    say(f"\nEngine pin (AST attestation), over {len(ctx['engine'])} committed engine modules")
    for k in sorted(view["changed"]):
        old, new, rel = view["changed"][k]
        say(f"  CHANGED  {d(k)}  in {d(rel)}  {old} -> {new}")
    for tag in ("missing", "dup"):
        for k in view[tag]:
            say(f"  {'MISSING' if tag == 'missing' else 'DUPLICATE'}  {d(k)}  (a review item, never a pin)")
    for tag, label in (("rekeyed", "known-new REKEYED"), ("added", "known-new ADDED"),
                       ("dropped", "known-new DROPPED")):
        for k in view[tag]:
            say(f"  {label}  {d(k)}")
    say(f"  AST child isolated={bool(view['isolated'])}, compiled files go to {d(view['prefix'])}")
    say("  pin owed: " + ("yes" if view["owed"] else "no, the baseline accounts for the engine"))
    files = {v[2] for v in view["changed"].values()}
    files |= {view["new_files"][k] for k in view["rekeyed"] + view["added"]}
    show_provenance(provenance(ctx, files))


def manifest_status(ctx, dropped_from=None):
    """Static drift against the anchored manifest.  Collection is not checked."""
    man = {k: v for k, v in ctx["man"].items() if k != "object_format"}
    path = ctx["tmp"] / "anchored-manifest.json"
    path.write_text(json.dumps(man), encoding="utf-8")
    buf = io.StringIO()
    ctx["gm"].verify(path, repo=ctx["ext"], do_collect=False, out=buf)
    lines = [ln.strip() for ln in buf.getvalue().splitlines()]
    say("\nGate manifest drift, by checksum, against the anchored manifest")
    for tag in ("FROZEN-MODIFIED", "FROZEN-MISSING", "FROZEN-NEW"):
        rows = [ln for ln in lines if f"{tag}:" in ln]
        say(f"  {tag}: {len(rows)}")
        for ln in rows:
            say(f"    {d(ln[ln.index(tag):])}")
    for ln in lines:
        if ln and not re.search(r"FROZEN-(MODIFIED|MISSING|NEW)|^\[gate-manifest\]", ln):
            say(f"  other: {d(ln)}")
    say("  This does not check test collection: dropped test nodes appear only in "
        "the full verify run.")
    if dropped_from:
        dropped = re.findall(r"COLLECTION-DROPPED:\s*(\S+)",
                             Path(dropped_from).read_text("utf-8", "replace"))
        kept = [n for n in dropped if (ctx["ext"] / n.split("::")[0]).is_file()]
        say(f"\nDropped test nodes: {len(dropped)}; {len(kept)} sit in a test file "
            f"that still exists (shown first)")
        for n in kept + [n for n in dropped if n not in kept]:
            say(f"  {'file exists  ' if n in kept else 'file missing '}{d(n)}")


# ---------------------------------------------------------------------------
# the AST pin as a transaction, and the one write
# ---------------------------------------------------------------------------

#: The only paths `repin` ever writes.  The gate manifest is not among them: its
#: writer is the signed ceremony, so no transaction can reach it.
LOCKFILE_REL = "dev/.cairn/cairn-lock.yml"
OUTPUTS = (BASELINE_REL, KNOWN_NEW_REL, LOCKFILE_REL)
#: The two AST fixtures at the paths a signed anchor made before the layout move holds them,
#: and where they went.  The lockfile did not move.
LEGACY_MOVES = {
    "bootstrap/tests/fixtures/scaffold_ast_baseline.json": BASELINE_REL,
    "bootstrap/tests/fixtures/scaffold_ast_known_new.json": KNOWN_NEW_REL,
}
TXN_NAME = "ast-pin-transaction.json"
STOP_PREFIX = "ast-pin-stop-"


def dump(obj):
    return (json.dumps(obj, indent=2, sort_keys=True) + "\n").encode()


def split_lockfile(raw, *, unique=False):
    """The comment header (kept byte for byte) and the JSON body of the lockfile.  With
    *unique* a JSON key repeated in any object is a ValueError instead of the last copy winning."""
    lines = raw.decode().split("\n")
    n = next((i for i, ln in enumerate(lines) if ln.strip() and not ln.startswith("#")), len(lines))
    body = "\n".join(lines[n:])
    return "\n".join(lines[:n]), _unique_json(body, "lockfile") if unique else json.loads(body)


def parse_output(rel, raw):
    """An output as a flat dict, so old and new can be compared key by key."""
    if rel != LOCKFILE_REL:
        return json.loads(raw)
    header, doc = split_lockfile(raw)
    return {**{r["dst"]: r for r in doc["files"]},
            "(other fields)": {**{k: v for k, v in doc.items() if k != "files"}, "header": header}}


def lockfile_correction(ctx):
    """The install lockfile with stale records dropped and missing verbatim records added,
    or None.  The mappings are read from config.py at HEAD with ast and never imported."""
    tracked = {p for _m, _o, p in ctx["ents"]}
    if LOCKFILE_REL not in tracked:
        return None
    ext = ctx["ext"]
    header, doc = split_lockfile((ext / LOCKFILE_REL).read_bytes())
    mappings = ()
    if "install/_scaffold/config.py" in tracked:
        for node in ast.parse((ext / "install/_scaffold/config.py").read_bytes()).body:
            target = node.targets[0] if isinstance(node, ast.Assign) else getattr(node, "target", None)
            if getattr(target, "id", "") == "_SKILLS_MAPPINGS":
                mappings = ast.literal_eval(node.value)
    kept = [r for r in doc["files"] if r.get("dst") in tracked]
    recorded = {r.get("dst") for r in doc["files"]}
    added = []
    for src, dst, verbatim in mappings:
        if not verbatim or dst in recorded or dst not in tracked:
            continue
        if "templates/" + src not in tracked or (ext / "templates" / src).read_bytes() != (ext / dst).read_bytes():
            raise Refuse(f"{d(dst)} is not byte-identical to its template, so a verbatim record would hide a defect.")
        digest = "sha256:" + sha((ext / dst).read_bytes())
        added.append({"base_hash": digest, "dst": dst, "hash": digest, "src": src, "verbatim": True})
    if len(kept) == len(doc["files"]) and not added:
        return None
    doc["files"] = sorted(kept + added, key=lambda r: r.get("dst", ""))
    return (header + "\n" + json.dumps(doc, indent=2, sort_keys=True) + "\n").encode()


def render_changes(rel, old_raw, new_raw, *, reviewed_deletions=(), display_only=False):
    """Every key the write changes, from the bytes on disk against the bytes to be
    written.  Not stored text and not the checker's classifier.  *display_only* shows
    keys gained or lost instead of refusing them, and takes an *old_raw* of None (a file
    the old side lacks: every key is new); it is for a net change shown, never a write."""
    old = {} if display_only and old_raw is None else parse_output(rel, old_raw)
    new = parse_output(rel, new_raw)
    if (not display_only and rel == BASELINE_REL
            and (set(old) - set(new) != set(reviewed_deletions) or set(new) - set(old))):
        raise Refuse("the pin would add or drop a baseline key. That is a full "
                     "re-pin, which erases the motion record. Nothing was written.")
    fmt = lambda v: "(absent)" if v is None else json.dumps(v, sort_keys=True)
    return [f"  {Path(rel).name}  {d(k)}:  {d(fmt(old.get(k)))}  ->  {d(fmt(new.get(k)))}"
            for k in sorted(set(old) | set(new)) if old.get(k) != new.get(k)]


def build_transaction(ctx, *, reviewed_deletions=(), baseline=False):
    """The AST pin as data: the new bytes of each output and what they replace.
    None when no pin is owed."""
    if baseline and ctx.get("baseline_mode") is not True:
        raise Refuse("baseline transaction checks require the explicit baseline preparation context.")
    if ctx["closure_changed"] and not baseline and not ctx.get("transition_pin"):
        raise Refuse("these authority files differ from the anchor: "
                     + ", ".join(d(m) for m in ctx["closure_changed"])
                     + ". That is a transition ceremony, not an AST pin.")
    view = ast_view(ctx)
    deletions = sorted(reviewed_deletions)
    if view["dup"] or (baseline and view["duplicate_named"]) or sorted(view["missing"]) != deletions:
        raise Refuse("a baselined symbol is missing or defined twice. Name every reviewed deletion "
                     "exactly; duplicates cannot be pinned. Run `status` and read the symbols named.")
    ext, new, files = ctx["ext"], {}, set()
    old = {rel: (ext / rel).read_bytes() for rel in OUTPUTS if (ext / rel).is_file()}
    if view["owed"] or deletions:
        base = json.loads(old[BASELINE_REL])
        for key in deletions:
            del base[key]
        for key, (_old, digest, _file) in view["changed"].items():
            base[key]["digest"], base[key]["span"] = digest, view["spans"][key]
        new[BASELINE_REL] = dump(base)
        if view["rekeyed"] or view["added"] or view["dropped"]:
            new[KNOWN_NEW_REL] = dump(view["new_known"])
        check = ctx["tmp"] / "pinned-fixtures"
        check.mkdir(exist_ok=True)
        for rel in (BASELINE_REL, KNOWN_NEW_REL):
            (check / Path(rel).name).write_bytes(new.get(rel, old[rel]))
        if ast_view(ctx, check)["owed"]:
            raise Refuse("the pin built here would not account for the engine. Nothing was "
                         "written; this is a defect in repin, so tell the Maintainer.")
        files = set(ctx["engine"]) if deletions else set()
        files |= {v[2] for v in view["changed"].values()}
        files |= {view["new_files"][k] for k in view["rekeyed"] + view["added"]}
    if ctx.get("transition_pin"):
        try:
            trusted_lock = ctx["prior_driver"].lockfile_correction(ctx)
        except Exception as exc:
            raise Refuse(f"the signed prior lock evaluator cannot evaluate this candidate: {d(str(exc))}")
        lock = trusted_lock
    else:
        lock = lockfile_correction(ctx)
    if lock is not None:
        new[LOCKFILE_REL] = lock
    if not new:
        return None
    return {"schema": "repin-ast-transaction/v1", "head": ctx["head"], "anchor": ctx["anchor"],
            "reviewed_deletions": deletions,
            "influences": {"python": sys.version, "git_version": git_text(ctx["repo"], "--version"),
                           "display_encoder_blob": ctx["session_oid"]},
            "files": sorted(files),
            "outputs": {rel: {"preimage_blob": git_text(ctx["repo"], "rev-parse", f"{ctx['head']}:{rel}"),
                              "preimage_sha256": sha(old[rel]), "new_sha256": sha(raw),
                              "new_text": raw.decode()} for rel, raw in new.items()},
            "summary": [ln for rel, raw in new.items() for ln in render_changes(rel, old[rel], raw, reviewed_deletions=deletions if rel == BASELINE_REL else ())]}


def forward_context(repo, candidate):
    """Build the AST transaction inputs from one committed tree, without an anchor."""
    repo = Path(repo).resolve()
    candidate = git_text(repo, "rev-parse", "--verify", candidate + "^{commit}")
    tmp = Path(tempfile.mkdtemp(prefix="repin-forward-"))
    try:
        ext = tmp / "candidate"
        ents = extract(repo, candidate, ext)
        engine = sorted(p for _m, _o, p in ents
                        if re.fullmatch(r"install/_scaffold/[^/]+\.py", p))
        if not engine:
            raise Refuse("candidate tracks no install/_scaffold/*.py files.")
        session_oid = git_text(repo, "rev-parse", f"{candidate}:dev/tools/session.py")
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    return {"repo": repo, "head": candidate, "anchor": "forward-only-no-history",
            "ext": ext, "tmp": tmp, "engine": engine, "ents": ents,
            "closure_changed": [], "baseline_mode": True,
            "session_oid": session_oid}


def build_forward_packet(ctx, txn, txn_raw):
    """Derive every reviewer-visible claim from committed candidate bytes."""
    view = ast_view(ctx)
    symbol_changes = []
    for key, (old, new, rel) in sorted(view["changed"].items()):
        span = view["spans"][key]
        lines = (ctx["ext"] / rel).read_text("utf-8").splitlines()
        symbol_changes.append({"symbol": key, "file": rel, "location": span,
                               "old_digest": old, "proposed_digest": new,
                               "current_body": "\n".join(lines[span[0] - 1:span[1]])})
    fixture_hashes = {p: sha((ctx["ext"] / p).read_bytes())
                      for p in (BASELINE_REL, KNOWN_NEW_REL)}
    old_known = _unique_json((ctx["ext"] / KNOWN_NEW_REL).read_bytes(), "known-new fixture")
    proposed_known = _unique_json(txn["outputs"].get(KNOWN_NEW_REL, {}).get(
        "new_text", (ctx["ext"] / KNOWN_NEW_REL).read_text("utf-8")).encode(), "proposed known-new fixture")
    known_new_delta = {key: {"before": old_known.get(key), "after": proposed_known.get(key)}
                       for key in sorted(set(old_known) | set(proposed_known))
                       if old_known.get(key) != proposed_known.get(key)}
    tools = [REPIN_REL, "tests/_ast_attest.py", *ctx["engine"]]
    tool_hashes = {p: sha((ctx["ext"] / p).read_bytes()) for p in tools}
    return {"schema": "cairn-forward-ast/v1", "candidate": ctx["head"],
            "candidate_tree_sha256": _candidate_tree_digest(ctx["repo"], ctx["head"]),
            "history_certified": False, "interpreter": sys.version,
            "python": os.path.realpath(sys.executable),
            "python_sha256": sha(Path(os.path.realpath(sys.executable)).read_bytes()),
            "transaction_sha256": sha(txn_raw), "fixture_hashes": fixture_hashes,
            "tool_hashes": tool_hashes, "changed_symbols": symbol_changes,
            "proposed_fixture_changes": txn["summary"],
            "known_new_delta": known_new_delta,
            "outputs": sorted(txn["outputs"])}


def prepare_forward_pin(repo, candidate, evidence_dir):
    """Write a review packet and transaction outside the repository; read no anchor."""
    ctx = forward_context(repo, candidate)
    try:
        if git(repo, "cat-file", "blob", f"{ctx['head']}:{REPIN_REL}") != Path(__file__).read_bytes():
            raise Refuse("running release/repin.py differs from the committed candidate; commit and review it first.")
        manifest = _unique_json((ctx["ext"] / MANIFEST_REL).read_bytes(), "candidate gate manifest")
        if not isinstance(manifest, dict) or not isinstance(manifest.get("interpreter"), dict):
            raise Refuse("candidate gate manifest has no usable interpreter record.")
        pinned = manifest["interpreter"].get("version_info", [])
        if pinned[:2] != list(sys.version_info[:2]):
            raise Refuse("run under the candidate manifest's canonical Python minor version before preparing fingerprints.")
        output = _plain_absolute_path(evidence_dir)
        if output.exists() or output.is_symlink() or output.parent.is_symlink() or not output.parent.is_dir():
            raise Refuse("forward evidence path must be new, with an existing plain parent.")
        if output == ctx["repo"] or ctx["repo"] in output.parents:
            raise Refuse("forward evidence must be written outside the candidate checkout.")
        txn = build_transaction(ctx, baseline=True)
        if txn is None:
            raise Refuse("candidate has no AST or lockfile correction to prepare.")
        if LOCKFILE_REL in txn["outputs"]:
            raise Refuse("candidate owes lockfile correction; handle it separately before AST preparation.")
        txn_raw = encode_txn(txn)
        packet = build_forward_packet(ctx, txn, txn_raw)
        packet_raw = dump(packet)
        output.mkdir()
        try:
            write_new(output / "forward-transaction.json", txn_raw)
            write_new(output / "forward-packet.json", packet_raw)
            write_new(output / "README.txt", (
                "Forward AST correction evidence\n"
                f"Candidate: {ctx['head']}\nTransaction SHA-256: {sha(txn_raw)}\n"
                "Historical AST certification: not provided.\n"
                "Have fresh ordinary and Security reviewers read this packet and record their pass;\n"
                "record each review with `repin forward-review` before running\n"
                "`repin forward-guide` to resume the Maintainer approval flow.\n").encode())
        except BaseException:
            shutil.rmtree(output, ignore_errors=True)
            raise
        say(f"prepared forward AST evidence for {ctx['head']}; no repository file or ref changed")
        say(f"transaction {sha(txn_raw)}; packet {sha(packet_raw)}; history is not certified")
        return packet
    finally:
        shutil.rmtree(ctx["tmp"], ignore_errors=True)


def forward_review(evidence_dir, role, reviewer, model, elapsed, tokens, verdict, findings,
                   should, alternative, falsifier, coverage):
    """Create a plain review binding; reviewer records remain human-authored evidence."""
    cdir = plain_folder(evidence_dir)
    answers = (reviewer, model, elapsed, tokens, verdict, findings, should, alternative, falsifier, coverage)
    if (role not in ("ordinary", "security") or verdict not in ("ACCEPT", "REVISE")
            or any(not value.strip() for value in answers)
            or any("\n" in value or "\r" in value for value in answers)):
        raise Refuse("review role, author/model, verdict, findings, three Foundations answers, elapsed, tokens and coverage are required.")
    packet_raw = read_safe(cdir / "forward-packet.json")
    txn_raw = read_safe(cdir / "forward-transaction.json")
    packet = _unique_json(packet_raw, "forward packet")
    if (not isinstance(packet, dict) or not isinstance(packet.get("candidate"), str)
            or packet.get("schema") != "cairn-forward-ast/v1"
            or packet.get("transaction_sha256") != sha(txn_raw)):
        raise Refuse("forward packet and transaction do not match.")
    repo = Path(__file__).resolve().parent.parent
    if git_text(repo, "rev-parse", "--verify", "HEAD^{commit}") != packet.get("candidate"):
        raise Refuse("the candidate changed after preparation; prepare fresh evidence.")
    ctx = forward_context(repo, packet["candidate"])
    try:
        expected = build_transaction(ctx, baseline=True)
        if (expected is None or LOCKFILE_REL in expected["outputs"]
                or encode_txn(expected) != txn_raw):
            raise Refuse("transaction no longer matches the committed candidate.")
        if dump(build_forward_packet(ctx, expected, txn_raw)) != packet_raw:
            raise Refuse("packet claims do not match the committed candidate and transaction.")
    finally:
        shutil.rmtree(ctx["tmp"], ignore_errors=True)
    path = cdir / f"{role}-review.txt"
    body = (f"role: {role}\nreviewer: {reviewer.strip()}\n"
            f"model: {model.strip()}\nelapsed: {elapsed.strip()}\ntokens: {tokens.strip()}\n"
            f"verdict: {verdict}\nfindings: {findings.strip()}\n"
            f"candidate: {packet['candidate']}\npacket-sha256: {sha(packet_raw)}\n"
            f"transaction-sha256: {sha(txn_raw)}\n"
            f"should-happen: {should.strip()}\n"
            f"best-alternative: {alternative.strip()}\n"
            f"what-would-show-wrong: {falsifier.strip()}\n"
            f"coverage: {coverage.strip()}\n").encode()
    write_new(path, body)
    say(f"bound {role} review to candidate {packet['candidate']} and transaction {sha(txn_raw)}")


def forward_guide(repo, evidence_dir):
    """Resume the Maintainer's explicit approve, apply, exact-path commit flow."""
    cdir = plain_folder(evidence_dir)
    packet_raw, txn_raw = read_safe(cdir / "forward-packet.json"), read_safe(cdir / "forward-transaction.json")
    packet, txn = _unique_json(packet_raw, "forward packet"), _unique_json(txn_raw, "forward transaction")
    if (not isinstance(packet, dict) or not isinstance(txn, dict)
            or not isinstance(packet.get("candidate"), str) or not isinstance(txn.get("outputs"), dict)
            or packet.get("schema") != "cairn-forward-ast/v1" or packet.get("history_certified") is not False
            or packet.get("transaction_sha256") != sha(txn_raw) or txn.get("head") != packet.get("candidate")
            or not txn.get("outputs") or LOCKFILE_REL in txn["outputs"]
            or set(txn["outputs"]) - {BASELINE_REL, KNOWN_NEW_REL}):
        raise Refuse("forward evidence is malformed or does not bind this exact AST-only transaction.")
    reviews, review_bytes = [], {}
    for role in ("ordinary", "security"):
        review = read_safe(cdir / f"{role}-review.txt")
        review_bytes[role] = review
        text = review.decode("utf-8")
        lines = text.splitlines()
        if (lines.count(f"role: {role}") != 1 or lines.count(f"candidate: {packet['candidate']}") != 1
                or lines.count(f"packet-sha256: {sha(packet_raw)}") != 1
                or lines.count(f"transaction-sha256: {sha(txn_raw)}") != 1
                or any(not re.search(rf"^{field}: .+", text, re.M) for field in
                       ("model", "elapsed", "tokens", "verdict", "findings", "should-happen",
                        "best-alternative", "what-would-show-wrong", "coverage"))):
            raise Refuse(f"{role} review is missing or bound to different evidence; nothing was written.")
        if not re.search(r"^verdict: ACCEPT$", text, re.M):
            raise Refuse(f"{role} review did not accept this exact correction; do not apply it.")
        match = re.search(r"^reviewer: ([^\r\n]+)$", text, re.M)
        if not match:
            raise Refuse(f"{role} review has no single reviewer name.")
        reviews.append(match.group(1))
    if reviews[0] == reviews[1]:
        raise Refuse("ordinary and Security reviews must name different reviewers.")
    repo = Path(repo).resolve()
    head = git_text(repo, "rev-parse", "--verify", "HEAD^{commit}")
    if head != packet["candidate"]:
        raise Refuse("candidate changed after preparation; prepare fresh evidence.")
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        raise Refuse("a terminal is required for Maintainer approval and exact-path commit confirmation.")
    # Recompute from committed inputs before showing and applying any bytes.
    ctx = forward_context(repo, head)
    try:
        check_head(ctx)
        if git(repo, "diff-index", "--cached", "--raw", "-z", "--no-renames", head):
            raise Refuse("candidate index is not clean.")
        expected = build_transaction(ctx, baseline=True)
        if (expected is None or LOCKFILE_REL in expected["outputs"]
                or encode_txn(expected) != txn_raw):
            raise Refuse("candidate inputs changed; the reviewed transaction no longer matches.")
        if dump(build_forward_packet(ctx, expected, txn_raw)) != packet_raw:
            raise Refuse("review packet claims no longer match the committed candidate.")
        paths = sorted(txn["outputs"])
        dirty = worktree_diff(ctx)
        if set(dirty) - set(paths):
            raise Refuse("unreviewed worktree files changed: " + ", ".join(sorted(set(dirty) - set(paths))))
        current_bytes = {rel: read_safe(repo / rel) for rel in paths}
        applied = all(current_bytes[rel] == output["new_text"].encode()
                      for rel, output in txn["outputs"].items())
        if not applied:
            for rel, output in txn["outputs"].items():
                target = repo / rel
                if target.resolve() != target or not stat.S_ISREG(os.lstat(target).st_mode):
                    raise Refuse(f"{rel} is not a regular fixture without links.")
                current = current_bytes[rel]
                if sha(current) not in (output["preimage_sha256"], output["new_sha256"]):
                    raise Refuse(f"{rel} is neither the reviewed preimage nor reviewed output.")
        say("Reviewed forward correction changes: " + ", ".join(paths))
        say("This establishes current fingerprints only; historical AST certification is not provided.")
        if not applied:
            say("This approval applies the reviewed AST-only correction to the displayed fixture paths. "
                "It writes the bytes but does not commit them, certify historical AST review, or "
                "install a real baseline.")
            if not ask_yes("Apply this reviewed correction?"):
                raise Refuse("no `yes` was typed. Nothing was written.")
            check_head(ctx)
            if git(repo, "diff-index", "--cached", "--raw", "-z", "--no-renames", head):
                raise Refuse("the index changed after approval; nothing was written.")
            if (read_safe(cdir / "forward-packet.json") != packet_raw
                    or read_safe(cdir / "forward-transaction.json") != txn_raw
                    or any(read_safe(cdir / f"{role}-review.txt") != raw
                           for role, raw in review_bytes.items())):
                raise Refuse("review evidence changed after approval; nothing was written.")
            if set(worktree_diff(ctx)) - set(paths):
                raise Refuse("the worktree changed after approval; nothing was written.")
            for rel in paths:
                target = repo / rel
                if (target.resolve() != target or not stat.S_ISREG(os.lstat(target).st_mode)
                        or read_safe(target) != current_bytes[rel]):
                    raise Refuse(f"{rel} changed after approval; nothing was written.")
            for rel, output in txn["outputs"].items():
                target = repo / rel
                current = read_safe(target)
                if sha(current) == output["new_sha256"]:
                    continue
                if sha(current) != output["preimage_sha256"]:
                    raise Refuse(f"{rel} changed after review; no fixture was written.")
                fd, tmpfile = tempfile.mkstemp(dir=target.parent, prefix=target.name + ".", suffix=".tmp")
                with os.fdopen(fd, "wb") as stream:
                    stream.write(output["new_text"].encode())
                    stream.flush()
                    os.fsync(stream.fileno())
                os.chmod(tmpfile, stat.S_IMODE(os.lstat(target).st_mode))
                os.replace(tmpfile, target)
            say("Written paths: " + ", ".join(paths))
        else:
            say("The reviewed fixture bytes are already written; resuming at exact-path commit confirmation.")
        say("This approval commits only the reviewed fixture paths shown above. It does not certify "
            "historical AST review or install a real baseline; fresh reader evidence and the separate "
            "baseline approval still follow.")
        if not ask_yes("Commit exactly these reviewed paths?"):
            raise Refuse("correction is written but not committed; rerun this command to resume the exact-path commit step.")
        check_head(ctx)
        if git(repo, "diff-index", "--cached", "--raw", "-z", "--no-renames", head):
            raise Refuse("the index changed after approval; no commit was made.")
        if set(worktree_diff(ctx)) != set(paths):
            raise Refuse("the worktree changed after approval; no commit was made.")
        for rel, output in txn["outputs"].items():
            if sha(read_safe(repo / rel)) != output["new_sha256"]:
                raise Refuse(f"{rel} changed after approval; no commit was made.")
        commit_env = git_env()
        commit_env.pop("GIT_CONFIG_GLOBAL", None)
        commit_env.pop("GIT_CONFIG_NOSYSTEM", None)
        result = subprocess.run([GIT, "-C", str(repo), "commit", "-m",
                                 f"Forward AST baseline correction\n\nTransaction: {sha(txn_raw)}",
                                 "--", *paths], env=commit_env, capture_output=True, text=True, check=False)
        if result.returncode:
            raise Refuse("exact-path commit failed: " + result.stderr.strip())
        say(result.stdout.strip())
        say("Next: obtain fresh baseline reader inputs and continue the existing Maintainer-only baseline approval and signing ceremony.")
    finally:
        shutil.rmtree(ctx["tmp"], ignore_errors=True)


def encode_txn(txn):
    return json.dumps(txn, sort_keys=True, separators=(",", ":")).encode()


# Containment is written here, not imported from install/_scaffold/_guard.py:
# the AST baseline attests that module, so a pin run must not execute the very
# code whose digest it is about to write.
def read_safe(path, *, own=False):
    """Read a regular file without following a symlink; with own=True, only a file
    this user owns that no one else can write."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    except OSError as exc:
        raise Refuse(f"{d(str(path))} cannot be opened without following a link ({exc.strerror}).")
    with os.fdopen(fd, "rb") as fh:
        st = os.fstat(fh.fileno())
        if not stat.S_ISREG(st.st_mode) or (own and (st.st_uid != os.getuid() or st.st_mode & 0o022)):
            raise Refuse(f"{d(str(path))} is not a plain file that only this user can write.")
        return fh.read()


def plain_folder(cdir):
    cdir = Path(cdir)
    if cdir.is_symlink() or not cdir.is_dir():
        raise Refuse(f"the ceremony folder {d(str(cdir))} is not a plain folder.")
    return cdir


def store_txn(cdir, raw):
    cdir = plain_folder(cdir)
    fd, tmp = tempfile.mkstemp(dir=cdir, prefix=".txn-")
    with os.fdopen(fd, "wb") as fh:
        fh.write(raw)
    os.replace(tmp, cdir / TXN_NAME)
    return cdir / TXN_NAME


def worktree_diff(ctx):
    """Tracked paths whose bytes on disk differ from HEAD's blob.  Hashed with
    hash-object, so the stat cache, a clean filter or an index bit cannot hide one."""
    paths = [p for _m, _o, p in ctx["ents"]]
    if any("\n" in p for p in paths):
        raise Refuse("a tracked path holds a newline, which this check cannot read.")
    gone = {p for p in paths if not os.path.lexists(ctx["repo"] / p)}
    here = [(o, p) for _m, o, p in ctx["ents"] if p not in gone]
    out = git(ctx["repo"], "hash-object", "--no-filters", "--stdin-paths",
              input="".join(p + "\n" for _o, p in here).encode()).decode().split()
    return sorted(gone | {p for (o, p), h in zip(here, out) if o != h})


def check_preconditions(ctx, *, need_terminal=True):
    """Shared by `ceremony` step 2, the apply step and `packet`: refuse unless the tree
    is a clean, committed branch state that git can report on exactly.  `packet` needs
    no terminal: it asks nothing."""
    repo, pin = ctx["repo"], ctx["man"]["interpreter"]["version_info"]
    if need_terminal and not (sys.stdin.isatty() and sys.stdout.isatty()):
        raise Refuse("stdin and stdout must both be a terminal: a pipe cannot answer. "
                     "Run this in a terminal window. See the card in " + RUNBOOK + ".")
    if git(repo, "symbolic-ref", "-q", "HEAD", check=False) is None:
        raise Refuse("HEAD is detached. Check out the branch you mean to pin, then run again.")
    if list(sys.version_info[:2]) != pin[:2]:
        raise Refuse(f"this interpreter is {sys.version_info[0]}.{sys.version_info[1]} but the "
                     f"anchor pins {pin[0]}.{pin[1]}; the digests differ across minors.")
    hidden = [e[2:] for e in git(repo, "ls-files", "-v", "-z").decode("utf-8", "replace").split("\0")
              if e and e[0] != "H"]
    if hidden:
        raise Refuse("an index bit hides changes from git status: "
                     + ", ".join(d(h) for h in hidden[:5]) + ". Clear it with "
                     "`git update-index --no-assume-unchanged --no-skip-worktree <path>`.")
    if git(repo, "diff-index", "--cached", "--raw", "-z", "--no-renames", ctx["head"]):
        raise Refuse("the index holds staged changes. Commit or unstage them, then run again.")
    dirty = worktree_diff(ctx)
    if dirty:
        raise Refuse("tracked files differ from HEAD: " + ", ".join(d(p) for p in dirty[:5])
                     + ". Commit or discard those changes, then run again.")


def ask_yes(question):
    """Only the exact word `yes`, typed at a terminal, counts."""
    try:
        return input(f"\n{question}\n  type the word yes to continue, anything else stops: ") == "yes"
    except (EOFError, KeyboardInterrupt):
        return False


def apply_pin(ctx, cdir, raw, *, reviewed_head=None, approval_recheck=None):
    """`ceremony` step 5: write the AST pin this process just packaged, after one yes.
    Never commits.  *raw* is the transaction packaged in this very process."""
    check_preconditions(ctx)
    repo, head = ctx["repo"], ctx["head"]
    if read_safe(Path(cdir) / TXN_NAME, own=True) != raw:
        raise Refuse("the transaction file changed after it was packaged. Nothing was written.")
    txn = json.loads(raw)
    if txn["head"] != (reviewed_head or head) or not txn["outputs"] or not set(txn["outputs"]) <= set(OUTPUTS):
        raise Refuse(f"the transaction names paths outside {', '.join(OUTPUTS)} (the gate "
                     f"manifest is never written here) or another HEAD. Nothing was written.")
    modes, plan = {p: m for m, _o, p in ctx["ents"]}, []
    for rel, o in txn["outputs"].items():
        target = repo / rel
        if (modes.get(rel) not in ("100644", "100755") or target.resolve() != repo / rel
                or not stat.S_ISREG(os.lstat(target).st_mode)):
            raise Refuse(f"{rel} is not a tracked regular file with no link in its path.")
        new = o["new_text"].encode()
        disk = read_safe(target)
        if sha(new) != o["new_sha256"] or sha(disk) != o["preimage_sha256"]:
            raise Refuse(f"{rel} on disk, or its new bytes, differ from the transaction.")
        plan.append((rel, target, disk, new))
    say("\nSummary 1: every key this write changes, from the file on disk against the bytes to be written")
    for rel, _t, disk, new in plan:
        for line in render_changes(rel, disk, new, reviewed_deletions=txn.get("reviewed_deletions", ()) if rel == BASELINE_REL else ()):
            say(line)
    if KNOWN_NEW_REL in txn["outputs"]:
        say("  The known-new file is a frozen gate file: changing it owes a re-anchor ceremony.")
    show_provenance(provenance(ctx, set(txn["files"])))
    say("Purpose: apply the already reviewed pin transaction. This approval writes exactly the "
        "displayed reviewed bytes; it does not create a Git commit or move the trusted gate anchor. "
        "The separate exact-path commit follows.")
    if not ask_yes("Write these files?"):
        raise Refuse("no `yes` was typed. Nothing was written.")
    if approval_recheck is not None:
        approval_recheck()
    check_transition_anchor(ctx)
    temps, done = [], []
    try:
        for rel, target, _disk, new in plan:
            fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=target.name + ".", suffix=".tmp")
            temps.append(tmp)
            with os.fdopen(fd, "wb") as fh:
                fh.write(new)
                fh.flush()
                os.fsync(fh.fileno())
            os.chmod(tmp, stat.S_IMODE(os.lstat(target).st_mode))
        check_head(ctx)
        if any(read_safe(t) != disk for _r, t, disk, _n in plan):
            raise Refuse("a file changed while you were reading. Nothing was written.")
        for (rel, target, disk, _new), tmp in zip(plan, temps):
            if read_safe(target) != disk:
                raise Refuse("a file changed while it was being replaced.")
            os.replace(tmp, target)
            done.append(rel)
    except (Refuse, OSError) as exc:
        for tmp in temps:
            Path(tmp).unlink(missing_ok=True)
        if done:
            raise Refuse(f"{exc} Already replaced: {', '.join(done)}. Undo with: git restore "
                         f"--source={head} -- {' '.join(done)}")
        raise Refuse(f"{exc} Nothing was written.")
    undo = f"git restore --source={head} -- {' '.join(rel for rel, *_ in plan)}"
    blobs = {rel: git(repo, "hash-object", "--no-filters", "--stdin", input=new).decode().strip()
             for rel, _t, _d, new in plan}
    here = {rel: git(repo, "hash-object", "--no-filters", rel).decode().strip() for rel in blobs}
    if set(worktree_diff(ctx)) != set(blobs) or here != blobs:
        raise Refuse(f"after the write, the files that differ from HEAD are not exactly the ones "
                     f"named, or their bytes differ from those shown. Nothing was run to undo "
                     f"it. To undo: {undo}")
    digest = sha(raw)
    record = Path(cdir) / f"{STOP_PREFIX}{digest[:16]}.json"
    record.write_bytes(dump({"schema": "repin-ast-stop/v1", "head": head, "paths": blobs,
                             "transaction": digest}))
    say(f"\nWritten, not committed. HEAD is still {head}.\n"
        f"Run commit-reviewed-pin --ceremony-dir {d(str(cdir))} to review and commit exactly: "
        + ", ".join(blobs) + f".\nThen prepare fresh ceremony evidence; the re-run check reads {record.name}.")
    return record


def commit_reviewed_pin(ctx, cdir):
    """Commit only the previously approved write after rechecking its stop record."""
    cdir = plain_folder(cdir)
    raw = read_safe(cdir / TXN_NAME, own=True)
    digest = sha(raw)
    stop_path = cdir / f"{STOP_PREFIX}{digest[:16]}.json"
    stop_raw = read_safe(stop_path, own=True)
    record = json.loads(stop_raw)
    txn = json.loads(raw)
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        raise Refuse("a terminal is required to authorize the commit.")
    if ctx.get("transition_pin"):
        validate_transition_pin(ctx, cdir, raw, txn)
    else:
        check_record(ctx, sha(read_safe(cdir / PACKET_NAME)), sha(read_safe(cdir / LAUNCHER_NAME)))
    reader = (ctx["ext"] / RECORD_REL).read_text("utf-8")
    if re.findall(r"^ast-transaction-sha256 ([0-9a-f]{64})$", reader, re.M) != [digest]:
        raise Refuse("the reader record does not bind this transaction.")
    if git_text(ctx["repo"], "rev-list", "--parents", "-n", "1", ctx["head"]).split()[1:] != [txn.get("head")]:
        raise Refuse("the reader record is not the sole child of the reviewed commit.")
    paths = record.get("paths")
    if (record.get("schema") != "repin-ast-stop/v1" or record.get("transaction") != digest
            or record.get("head") != ctx["head"] or not isinstance(paths, dict)
            or not paths or set(paths) != set(txn.get("outputs", {}))
            or not set(paths) <= set(OUTPUTS)):
        raise Refuse("the stop record does not bind this transaction and HEAD.")

    def validate():
        check_head(ctx)
        if read_safe(cdir / TXN_NAME, own=True) != raw:
            raise Refuse("the reviewed transaction changed; no commit was made.")
        if ctx.get("transition_pin"):
            validate_transition_pin(ctx, cdir, raw, txn)
        else:
            check_record(ctx, sha(read_safe(cdir / PACKET_NAME)), sha(read_safe(cdir / LAUNCHER_NAME)))
        if read_safe(stop_path, own=True) != stop_raw:
            raise Refuse("the stop record changed after approval; no commit was made.")
        if set(worktree_diff(ctx)) != set(paths):
            raise Refuse("the changed files differ from the stop record; no commit was made.")
        for rel, blob in paths.items():
            target = ctx["repo"] / rel
            if (not os.path.lexists(target) or target.resolve() != target
                    or not stat.S_ISREG(os.lstat(target).st_mode)):
                raise Refuse(f"{rel} is not a regular file without links; no commit was made.")
            data = read_safe(target)
            expected = txn["outputs"][rel]
            if (sha(data) != expected["new_sha256"] or data != expected["new_text"].encode()
                    or git(ctx["repo"], "hash-object", "--no-filters", "--stdin", input=data).decode().strip() != blob):
                raise Refuse(f"{rel} differs from the reviewed write; no commit was made.")

    validate()
    say("Commit exactly these reviewed paths: " + ", ".join(sorted(paths)))
    say("Purpose: commit only the exact bytes already written and bound to the independent reader "
        "record. This creates an ordinary Git history commit on the current branch and follows "
        "configured hooks and commit-signing policy; it does not create or move the trusted gate "
        "anchor or publish refs.")
    if not ask_yes("Commit these files?"):
        raise Refuse("no `yes` was typed. No commit was made.")
    validate()
    message = f"AST pin\n\nTransaction: {digest}\nPython: {sys.version.split()[0]}"
    # A commit needs the operator's normal Git identity and hooks. Strip only
    # environment overrides so a global user.name/user.email still works.
    commit_env = git_env()
    commit_env.pop("GIT_CONFIG_GLOBAL")
    commit_env.pop("GIT_CONFIG_NOSYSTEM")
    result = subprocess.run([GIT, "--no-replace-objects", "-c", "core.useReplaceRefs=false",
                             "-C", str(ctx["repo"]), "commit", "-m", message, "--", *sorted(paths)],
                            env=commit_env, capture_output=True, text=True, check=False)
    relay(result.stdout + result.stderr)
    if result.returncode:
        raise Refuse("the exact-path commit failed; inspect the repository before retrying.")
    new = git_text(ctx["repo"], "rev-parse", "HEAD^{commit}")
    parents = git_text(ctx["repo"], "rev-list", "--parents", "-n", "1", new).split()[1:]
    if parents != [record["head"]]:
        raise Refuse("the resulting commit has an unexpected parent; inspect it before proceeding.")
    if ctx.get("transition_pin"):
        parts = git(ctx["repo"], "diff-tree", "-r", "-z", "--no-renames", "--no-commit-id",
                    "--raw", new).split(b"\0")
        committed = {parts[i + 1].decode("utf-8", "surrogateescape"): parts[i].split()[3].decode()
                     for i in range(0, len(parts) - 1, 2)}
        if committed != paths:
            raise Refuse("the resulting transition commit does not contain exactly the approved paths and blobs; "
                         "inspect it before proceeding.")
    else:
        check_stop_records(dict(ctx, head=new), cdir, False)
    say(f"Committed reviewed pin at {new}; prepare fresh ceremony evidence.")


NOTHING_OWED = "\nNo pin is owed: the baseline accounts for the engine and the lockfile has nothing to correct."


def package(ctx, cdir=None, *, reviewed_deletions=()):
    """The AST pin's transaction, its digest and (with a folder) the file; no repository write."""
    txn = build_transaction(ctx, reviewed_deletions=reviewed_deletions)
    if txn is None:
        say(NOTHING_OWED)
        return None
    raw = encode_txn(txn)
    say("\nAST pin transaction (what a write would change):")
    for line in txn["summary"]:
        say(line)
    if KNOWN_NEW_REL in txn["outputs"]:
        say("  The known-new file is a frozen gate file: changing it owes a re-anchor ceremony.")
    say(f"transaction digest {sha(raw)}")
    if cdir:
        if ctx.get("transition_pin"):
            cdir = _plain_absolute_path(cdir)
            if cdir == ctx["repo"] or ctx["repo"] in cdir.parents:
                raise Refuse("transition ceremony data must be outside the checkout.")
        check_head(ctx)
        check_transition_anchor(ctx)
        say(f"transaction file   {d(str(store_txn(cdir, raw)))}")
    return raw


# ---------------------------------------------------------------------------
# the ceremony: checks, the AST pin, the launcher's two stages, verification
# ---------------------------------------------------------------------------

KEYGEN, SSHADD, LAUNCHCTL, SH = "/usr/bin/ssh-keygen", "/usr/bin/ssh-add", "/bin/launchctl", "/bin/sh"
CHILD_PATH = "/usr/bin:/bin"
ARTIFACT_REL = "release/reanchor.sh"
ROSTER_REL = "dev/.cairn/allowed_signers"
TEMPLATE_REL = "release/reanchor-launcher.template.sh"
#: The launcher template's one slot, filled with the packet's digest.
SLOT = "@PACKET_SHA256@"
PACKET_NAME, LAUNCHER_NAME = "authorization-packet.txt", "reanchor-launcher.sh"
PACKET_SCHEMA = "cairn-authorization-packet/v1"
#: The reader's record, committed on the commit it read as the candidate's tip.
RECORD_REL = "dev/ceremony-record.md"
REPIN_TESTS = ("tests/test_repin.py", "tests/test_repin_ceremony.py")


def launchctl_socket():
    """The agent socket the login session would hand to any process, or None."""
    r = subprocess.run([LAUNCHCTL, "getenv", "SSH_AUTH_SOCK"], capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, env={"PATH": CHILD_PATH}, check=False)
    return r.stdout.strip() or None if r.returncode == 0 else None


def child(rec, argv, **kw):
    """Run a child this tool starts, with a short environment; record command and exit."""
    kw.setdefault("env", {"PATH": CHILD_PATH, "LC_ALL": "C"})
    kw.setdefault("stdin", subprocess.DEVNULL)
    r = subprocess.run(argv, capture_output=True, text=True, check=False, **kw)
    rec.append(f"ran {' '.join(argv)} -> exit {r.returncode}")
    return r


def relay(text):
    for line in text.splitlines():
        say(d(line))


def confirm(rec, question):
    if not ask_yes(question):
        raise Refuse("no `yes` was typed. Nothing further was run.")
    rec.append(f"yes typed on a terminal: {question}")


#: How a public key file begins: `ssh-ed25519`, `ssh-rsa`, `ecdsa-sha2-...`, `sk-ssh-ed25519@...`.
PUBLIC_KEY_STARTS = (b"ssh-", b"ecdsa-", b"sk-")


def check_public_key_file(pub):
    """A name ending in `.pub` is not proof: refuse a path that is a symbolic link, and a file whose
    first bytes are not a public-key type.  Reads at most 40 bytes and runs nothing."""
    where = f"signing_key in the values file, {d(pub)},"
    if os.path.islink(pub):
        raise Refuse(f"{where} is a symbolic link. It must name the public key file itself. "
                     f"No key file was read.")
    try:
        fd = os.open(pub, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError as exc:
        raise Refuse(f"{where} cannot be opened as a plain file ({exc.strerror}). No key file was read.")
    with os.fdopen(fd, "rb") as fh:
        if not stat.S_ISREG(os.fstat(fh.fileno()).st_mode):
            raise Refuse(f"{where} is not a plain file. No key file was read.")
        head = fh.read(40)
    if not head.startswith(PUBLIC_KEY_STARTS):
        raise Refuse(f"{where} does not start like a public key (ssh-, ecdsa- or sk-), so it is not read as "
                     f"one. A private key does not. At most 40 bytes of it were read and no program was run.")


def key_fingerprint(rec, pub):
    r = child(rec, [KEYGEN, "-lf", pub])
    found = [t for t in r.stdout.split() if t.startswith("SHA256:")]
    if r.returncode or not found:
        raise Refuse(f"{d(pub)} is not a readable public key.")
    return found[0]


def key_checks(rec, pub, private, fingerprint, launchctl, when):
    """Refuse a key that is loaded in any agent, or stored without a passphrase.
    The passphrase typed at the one prompt is then the only thing that signs."""
    sockets = [s for s in dict.fromkeys([os.environ.get("SSH_AUTH_SOCK"), launchctl()]) if s]
    for sock in sockets:
        r = child(rec, [SSHADD, "-l"], env={"PATH": CHILD_PATH, "SSH_AUTH_SOCK": sock},
                  start_new_session=True)
        if r.returncode == 2:
            say(f"  agent at {d(sock)}: could not ask it ({when}); shown, not refused")
            rec.append(f"agent at {d(sock)} could not be asked ({when})")
        elif r.returncode == 0 and fingerprint in r.stdout:
            raise Refuse(f"the signing key is loaded in an agent ({when}), which would sign with no "
                         f"passphrase. Remove it with:\n  SSH_AUTH_SOCK={d(sock)} {SSHADD} -d {d(pub)}")
    if child(rec, [KEYGEN, "-y", "-P", "", "-f", private], start_new_session=True).returncode == 0:
        raise Refuse(f"the signing key file {d(private)} has no passphrase ({when}). Encrypt it "
                     f"with ssh-keygen -p, then run again.")
    say(f"  key checks ({when}): not in any agent I could ask, and the file is encrypted")


def blob_at(repo, rev, path):
    rows = git(repo, "ls-tree", "-z", rev, "--", path, check=False)
    return rows.split(b"\0")[0].split()[2].decode() if rows else None


def verify_checkpoint(repo, commit, roster, fingerprint):
    """True only for a good signature, checked against *roster*, by *fingerprint*."""
    out = git(repo, "-c", "gpg.format=ssh", "-c", f"gpg.ssh.allowedSignersFile={roster}",
              "-c", f"gpg.ssh.program={KEYGEN}", "-c", f"gpg.program={os.devnull}",
              "-c", f"gpg.openpgp.program={os.devnull}", "-c", f"gpg.x509.program={os.devnull}",
              "log", "-1", "--format=%G?%x00%GK", commit)
    status, _, key = out.decode().strip().partition("\0")
    return status == "G" and key == fingerprint, status, key


def verifier_paths(repo, prior):
    """Select immutable prior paths as one complete layout."""
    layouts = (
        (VERIFIER_MANIFEST_REL, VERIFIER_REL, VERIFIER_SCANNER_PATHS),
        (LEGACY_VERIFIER_MANIFEST_REL, LEGACY_VERIFIER_REL, LEGACY_VERIFIER_SCANNER_PATHS),
    )
    matches = [paths for paths in layouts if blob_at(repo, prior, paths[0])]
    if len(matches) != 1:
        raise Refuse("the prior anchor must have exactly one supported manifest path.")
    return matches[0]


def _revision_tree(repo, commit):
    rows = {}
    for entry in git(repo, "ls-tree", "-r", "-z", "--full-tree", commit).split(b"\0"):
        if not entry:
            continue
        meta, name = entry.split(b"\t", 1)
        mode, kind, oid = meta.decode("ascii").split(" ")
        rel = name.decode("utf-8", "strict")
        if rel in rows:
            raise Refuse("duplicate path in the raw layout tree.")
        rows[rel] = (mode, kind, oid)
    return rows


def _layout_member(repo, tree, rel):
    entry = tree.get(rel)
    if entry is None or entry[0] not in {"100644", "100755"} or entry[1] != "blob":
        raise Refuse(f"layout member {d(rel)} is missing or is not a regular Git blob.")
    raw = git(repo, "cat-file", "blob", entry[2])
    return {"mode": entry[0], "sha256": sha(raw)}, raw


def _launcher_members(raw):
    # This list is data in a verified Git blob. Never start a launcher to
    # learn which files it claims to verify.
    matches = re.findall(rb"(?m)^EXPECTED_PATHS='([^']+)'$", raw)
    if len(matches) != 1:
        raise Refuse("the launcher does not declare one fixed member list.")
    members = matches[0].decode("utf-8", "strict").splitlines()
    if not members or members != sorted(set(members)):
        raise Refuse("the launcher member list is duplicate or unordered.")
    return members


def _layout_path_map(raw):
    wanted = {"LAYOUT_INSTALLS", "SOURCE_FILE_MOVES", "SOURCE_PREFIX_MOVES"}
    values = {}
    for node in ast.parse(raw).body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if isinstance(target, ast.Name) and target.id in wanted:
            if target.id in values:
                raise Refuse("the layout catalog repeats a source mapping.")
            values[target.id] = ast.literal_eval(node.value)
    if set(values) != wanted:
        raise Refuse("the layout catalog is missing a source mapping.")
    fixed = dict(values["SOURCE_FILE_MOVES"])
    for _, _, old, _, _, new in values["LAYOUT_INSTALLS"]:
        if old != new:
            fixed[old] = new

    def relocated(path):
        if path in fixed:
            return fixed[path]
        for old, new in values["SOURCE_PREFIX_MOVES"]:
            if path.startswith(old):
                return new + path[len(old):]
        return path

    return relocated


def _layout_evidence(repo, prior, candidate, prior_manifest):
    before, after = _revision_tree(repo, prior), _revision_tree(repo, candidate)
    prior_launcher, old_template = _layout_member(repo, before, LEGACY_LAUNCHER_REL)
    candidate_launcher, new_template = _layout_member(repo, after, TEMPLATE_REL)
    catalog, catalog_raw = _layout_member(repo, after, LAYOUT_CATALOG_REL)
    relocate = _layout_path_map(catalog_raw)
    paths = {old: relocate(old) for old in before}
    if len(set(paths.values())) != len(paths):
        raise Refuse("the reviewed source map gives two prior paths the same destination.")
    old_members, new_members = _launcher_members(old_template), _launcher_members(new_template)
    if sorted(paths.get(path, path) for path in old_members) != new_members:
        raise Refuse("the relocated launcher drops or adds an authority member.")
    # The shell closure and the in-process import roster have distinct roles.
    # Check their union, plus the candidate interpreter's engine inputs.
    prior_files = {
        path: _layout_member(repo, before, path)[0]
        for path in sorted(set(old_members) | set(LEGACY_VERIFIER_SCANNER_PATHS)
                           | {LEGACY_VERIFIER_MANIFEST_REL, "tools/session.py"})
    }
    old_engine = {paths[path] for path in before
                  if re.fullmatch(r"bootstrap/_scaffold/[^/]+\.py", path)}
    new_engine = {path for path in after
                  if re.fullmatch(r"install/_scaffold/[^/]+\.py", path)}
    if new_engine != old_engine | {
            "install/_scaffold/layout_catalog.py", "install/_scaffold/layout_migration.py"}:
        raise Refuse("the relocated scaffold engine member set differs from the reviewed layout.")
    candidate_files = {
        path: _layout_member(repo, after, path)[0]
        for path in sorted(set(new_members) | set(LISTED) | new_engine | {
            REPIN_REL, MANIFEST_REL, "tests/conftest.py", "dev/tools/session.py"})
    }
    old_roster, old_roster_raw = _layout_member(repo, before, LEGACY_ROSTER_REL)
    new_roster, new_roster_raw = _layout_member(repo, after, LAYOUT_ROSTER_REL)
    basis = prior_manifest.get("protected_roster")
    if (not isinstance(basis, dict) or basis.get("path") != LEGACY_ROSTER_REL
            or basis.get("sha256") != old_roster["sha256"]):
        raise Refuse("the historical roster is not bound by the signed prior manifest.")
    previous = _unique_json(old_roster_raw, "prior protected roster")
    relocated = _unique_json(new_roster_raw, "candidate protected roster")
    for name in ("protected_python_paths", "protected_fixture_paths",
                 "preserved_non_test_frozen_paths"):
        old_paths = previous.get(name)
        if (not isinstance(old_paths, list) or old_paths != basis.get(name)
                or [*sorted(map(relocate, old_paths))] != relocated.get(name)):
            raise Refuse(f"the candidate changes protected membership in {name}.")
    return {
        "schema": "cairn-layout-verifier/v1",
        "catalog": catalog, "path_pairs": [list(row) for row in sorted(paths.items())],
        "prior_members": prior_files, "candidate_members": candidate_files,
        "prior_launcher": prior_launcher, "candidate_launcher": candidate_launcher,
        "candidate_module_names": ["tests", *LOAD],
        "prior_roster": old_roster, "candidate_roster": new_roster,
        "prior_missing_protected_tests": sorted(
            old for old in basis["protected_python_paths"] if relocate(old) not in after),
    }


def _verifier_prepare(repo, prior, candidate, trusted_ref, expected_fingerprint,
                      evidence_dir):
    """Prepare raw prior tools and a clean candidate worktree for the human verifier.

    This pre-boot path is preparation only. The running repin.py is not treated as
    authenticated authority; the reader independently checks every emitted hash.
    """
    repo = Path(repo).resolve()
    prior = git_text(repo, "rev-parse", "--verify", prior + "^{commit}")
    candidate = git_text(repo, "rev-parse", "--verify", candidate + "^{commit}")
    trusted_ref = git_text(repo, "rev-parse", "--verify", trusted_ref + "^{commit}")
    if git(repo, "merge-base", "--is-ancestor", prior, trusted_ref, check=False) is None:
        raise Refuse(f"prior anchor {prior} is not reachable from trusted ref {trusted_ref}.")
    preparer = Path(__file__).read_bytes()
    candidate_preparer = git(repo, "cat-file", "blob", f"{candidate}:{REPIN_REL}", check=False)
    if candidate_preparer is None or sha(candidate_preparer) != sha(preparer):
        raise Refuse("the preparation script running now does not equal release/repin.py at exact candidate C.")
    if not re.fullmatch(r"SHA256:[A-Za-z0-9+/]{43}", expected_fingerprint):
        raise Refuse("supply the independently trusted SHA256 signing fingerprint.")
    roster_raw = git(repo, "cat-file", "blob", f"{prior}:{ROSTER_REL}", check=False)
    manifest_rel, verifier_rel, scanner_paths = verifier_paths(repo, prior)
    manifest_raw = git(repo, "cat-file", "blob", f"{prior}:{manifest_rel}", check=False)
    if roster_raw is None or manifest_raw is None:
        raise Refuse("prior anchor lacks its signer roster or gate manifest.")
    evidence = _plain_absolute_path(evidence_dir)
    parent = evidence.parent
    if (evidence.exists() or evidence.is_symlink() or parent.is_symlink()
            or not parent.is_dir()):
        raise Refuse("evidence path must be new, with an existing plain parent directory.")
    evidence.mkdir()
    evidence = evidence.resolve()
    prior_dir = evidence / "prior"
    prior_dir.mkdir()
    roster_path = prior_dir / "allowed_signers"
    roster_path.write_bytes(roster_raw)
    good, state, signer = verify_checkpoint(repo, prior, roster_path, expected_fingerprint)
    if not good:
        raise Refuse(f"prior signature did not verify against the independent fingerprint "
                     f"({state}, signer {signer!r}, expected {expected_fingerprint}).")
    manifest = json.loads(manifest_raw)
    frozen = manifest.get("frozen_files", {})
    if not frozen:
        raise Refuse("prior manifest has no frozen file map.")
    layout = None
    observer_source = OBSERVER_SOURCE
    if manifest_rel == LEGACY_VERIFIER_MANIFEST_REL:
        layout = _layout_evidence(repo, prior, candidate, manifest)
        observer_source = layout_observer_source()
        write_new(evidence / "layout-paths.json", dump(layout["path_pairs"]))
    prior_hashes = {}
    for rel in scanner_paths:
        raw = git(repo, "cat-file", "blob", f"{prior}:{rel}", check=False)
        entry = frozen.get(rel)
        pinned = entry if isinstance(entry, str) else entry.get("sha256") if isinstance(entry, dict) else None
        if raw is None or not pinned or sha(raw) != pinned:
            raise Refuse(f"prior verifier dependency {rel} is missing or differs from P's signed manifest.")
        dst = prior_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(raw)
        prior_hashes[rel] = sha(raw)
    manifest_path = prior_dir / "gate_manifest.json"
    manifest_path.write_bytes(manifest_raw)
    prior_hashes[manifest_rel] = sha(manifest_raw)
    observer_path = evidence / "verifier-observer.py"
    observer_path.write_text(observer_source, encoding="utf-8")
    observer_digest = sha(observer_source.encode())

    target = evidence / "candidate"
    if target.exists() or target.is_symlink():
        raise Refuse("candidate target already exists; use a new empty evidence folder.")
    git(repo, "clone", "--no-hardlinks", "--no-checkout", str(repo), str(target))
    git(target, "update-ref", ANCHOR_REF, prior)
    git(target, "checkout", "--detach", candidate)
    _assert_candidate_bytes(repo, candidate, target)
    record = {
        "schema": "cairn-prior-verifier-evidence/v1", "trusted_repo": str(repo),
        "trusted_ref": trusted_ref, "prior_anchor": prior, "candidate": candidate,
        "signer_fingerprint": signer, "expected_fingerprint": expected_fingerprint,
        "verifier": verifier_rel, "verifier_sha256": prior_hashes[verifier_rel],
        "manifest_sha256": prior_hashes[manifest_rel],
        "prior_dependencies": prior_hashes, "target": str(target),
        "target_tree_sha256": _candidate_tree_digest(repo, candidate),
        "observer": str(observer_path), "observer_sha256": observer_digest,
        "preparer_sha256": sha(preparer),
        "python": os.path.realpath(sys.executable),
        "python_sha256": sha(Path(os.path.realpath(sys.executable)).read_bytes()),
        "warning": "This preparer is not P-authenticated authority; the independent reader must verify P, signer provenance, and all hashes.",
    }
    if layout is not None:
        record["layout"] = layout
    path = evidence / VERIFIER_PACKET
    path.write_bytes(dump(record))
    say(f"prepared  {path}")
    say(f"prior P   {prior}  signer {signer} (expected independently: {expected_fingerprint})")
    say(f"candidate C {candidate}  raw tree {record['target_tree_sha256']}")
    say(f"verifier  sha256 {record['verifier_sha256']}  manifest sha256 {record['manifest_sha256']}")
    say(f"observer  {observer_path}  sha256 {observer_digest}")
    say(f"preparer  release/repin.py at C sha256 {record['preparer_sha256']}")
    if layout is not None:
        say(f"layout evidence SHA-256 {sha(path.read_bytes())}")
    say("Reader must independently verify P's signed commit, signer provenance, dependency hashes, exact clean C bytes, and the Python path and digest.")
    say("The target contains candidate code. Run the verifier only with the signing key away.")
    return path


def _candidate_tree_digest(repo, commit):
    rows = git(repo, "ls-tree", "-r", "-z", "--full-tree", commit)
    h = hashlib.sha256()
    for row in sorted(x for x in rows.split(b"\0") if x):
        h.update(row + b"\0")
    return h.hexdigest()


def _assert_candidate_bytes(repo, commit, target):
    """Compare the clean worktree against every raw object in C; refuse links."""
    dotgit = target / ".git"
    if dotgit.is_symlink() or not dotgit.is_dir():
        raise Refuse("candidate Git metadata must be its own plain .git directory.")
    actual_gitdir = Path(git_text(target, "rev-parse", "--absolute-git-dir"))
    if _plain_absolute_path(actual_gitdir) != dotgit:
        raise Refuse("candidate Git metadata is not contained in its prepared target.")
    entries = []
    for row in git(repo, "ls-tree", "-r", "-z", "--full-tree", commit).split(b"\0"):
        if not row:
            continue
        meta, _, name = row.partition(b"\t")
        mode, kind, oid = meta.split()
        rel = name.decode("utf-8", "surrogateescape")
        if mode not in (b"100644", b"100755") or kind != b"blob":
            raise Refuse(f"candidate contains a symlink or submodule at {d(rel)}.")
        entries.append((rel, oid.decode()))
    if not entries:
        raise Refuse("candidate commit has no tracked blobs.")
    for rel, oid in entries:
        path = target.joinpath(*rel.split("/"))
        parents = list(path.parents)
        if path.is_symlink() or any(p.is_symlink() for p in parents if p != target.parent) or not path.is_file():
            raise Refuse(f"candidate worktree is missing a regular file: {d(rel)}.")
        raw = git(repo, "cat-file", "blob", oid)
        if path.read_bytes() != raw:
            raise Refuse(f"candidate worktree bytes differ from raw C object {d(rel)}.")
    # Git status hides ignored files and can trust index flags. Enumerate the
    # filesystem independently so candidate imports see only committed bytes.
    expected_files = {rel for rel, _ in entries}
    expected_dirs = {str(parent) for rel in expected_files
                     for parent in Path(rel).parents if str(parent) != "."}
    for root, dirs, files in os.walk(target, topdown=True, followlinks=False):
        base = Path(root)
        if base == target and ".git" in dirs:
            dirs.remove(".git")
        for name in dirs:
            path = base / name
            rel = path.relative_to(target).as_posix()
            if path.is_symlink() or rel not in expected_dirs:
                raise Refuse(f"candidate has an unexpected directory or link: {d(rel)}.")
        for name in files:
            path = base / name
            rel = path.relative_to(target).as_posix()
            if path.is_symlink() or rel not in expected_files:
                raise Refuse(f"candidate has an unexpected file or link: {d(rel)}.")
    status = git(target, "status", "--porcelain=v1", "--untracked-files=all")
    if status.strip():
        raise Refuse("candidate worktree is not clean before verifier execution: " + d(status.strip()))
    if git_text(target, "rev-parse", "--verify", "HEAD^{commit}") != commit:
        raise Refuse("candidate worktree HEAD no longer equals exact candidate C.")


def _plain_absolute_path(path):
    """Refuse symlinks in every existing component before using a path."""
    path = Path(os.path.abspath(path))
    for part in (path, *path.parents):
        if part.is_symlink():
            raise Refuse(f"path has a symlink component: {d(str(part))}.")
    return path


def _verify_collection_report(manifest, collection, report):
    """Prove P's report names every delta in its same-call captured collection."""
    baseline = manifest.get("collection", {})
    old_ids, old_marked = set(baseline.get("node_ids", [])), set(baseline.get("skip_xfail_marked", []))
    live_ids, live_marked = set(collection["node_ids"]), set(collection["skip_xfail_marked"])
    roster = manifest.get("protected_roster")
    protected = set(roster.get("protected_python_paths", [])) if isinstance(roster, dict) else None
    expected = []
    def ordinary(node):
        return protected is not None and node.split("::", 1)[0] not in protected
    for node in sorted(old_ids - live_ids):
        if ordinary(node):
            expected.append(f"COLLECTION-ORDINARY-DROPPED: {node} (ordinary test collection changed)")
        else:
            expected.append(f"COLLECTION-DROPPED: {node} (reduced protected test collection)")
    for node in sorted(live_ids - old_ids):
        expected.append(f"COLLECTION-ADDED: {node} (new test — allowed, recorded)")
    for node in sorted(live_marked - old_marked):
        if ordinary(node):
            expected.append(f"SKIP-XFAIL-ORDINARY: {node} (ordinary marker change)")
        else:
            expected.append(f"SKIP-XFAIL-NEW: {node} (a protected test gained a skip/xfail marker)")
    for node in sorted(old_marked - live_marked):
        if ordinary(node):
            expected.append(f"SKIP-XFAIL-ORDINARY-REMOVED: {node} (ordinary marker change)")
    actual = []
    for line in report.decode("utf-8", "replace").splitlines():
        item = line.strip()
        if item.startswith("[gate-manifest] note: "):
            item = item[len("[gate-manifest] note: "):]
        if item.startswith("COLLECTION-") or item.startswith("SKIP-XFAIL-"):
            actual.append(item)
    if sorted(actual) != sorted(expected):
        raise Refuse("P report collection deltas do not match the same-call live collection capture.")


def _unique_json(raw, label):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError(f"duplicate {label} key {key!r}")
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs)


def _validate_collection_capture(raw, *, nonce, prior, candidate, target, verifier_exit,
                                 layout=None):
    collection = _unique_json(raw, "collection")
    node_ids, marked = collection.get("node_ids"), collection.get("skip_xfail_marked")
    fields = {"nonce", "prior_anchor", "candidate", "target_repo", "call_count",
              "exit", "verifier_exit", "node_ids", "skip_xfail_marked"}
    if layout is not None:
        fields |= {"raw_node_ids", "raw_skip_xfail_marked"}
    if (set(collection) != fields
            or collection.get("nonce") != nonce or collection.get("prior_anchor") != prior
            or collection.get("candidate") != candidate or collection.get("target_repo") != str(target)
            or type(collection.get("call_count")) is not int or collection.get("call_count") != 1
            or type(collection.get("exit")) is not int or collection["exit"] != 0
            or type(collection.get("verifier_exit")) is not int
            or collection["verifier_exit"] not in (0, 1)
            or collection["verifier_exit"] != verifier_exit
            or not isinstance(node_ids, list) or not node_ids
            or any(not isinstance(n, str) for n in node_ids)
            or node_ids != sorted(set(node_ids)) or not isinstance(marked, list)
            or any(not isinstance(n, str) for n in marked)
            or marked != sorted(set(marked)) or not set(marked).issubset(node_ids)):
        raise Refuse("P collection capture is stale, malformed, duplicate, incomplete, or not from one verifier call.")
    if layout is not None:
        new_paths = {new: old for old, new in layout["path_pairs"]}
        for raw_field, prior_ids in (("raw_node_ids", node_ids),
                                     ("raw_skip_xfail_marked", marked)):
            observed = collection[raw_field]
            if (not isinstance(observed, list)
                    or any(not isinstance(node, str) or "::" not in node for node in observed)
                    or observed != sorted(set(observed))):
                raise Refuse("the relocated collection contains invalid or ambiguous node IDs.")
            translated = []
            for node in observed:
                path, suffix = node.split("::", 1)
                translated.append(new_paths.get(path, path) + "::" + suffix)
            if sorted(translated) != prior_ids:
                raise Refuse("the prior and relocated collection IDs disagree with the reviewed map.")
    return collection


def _verify_layout_static(evidence, repo, prior, candidate, target, verifier_rel,
                          scanner_paths, python, reviewed_digest, *, scan_output=None):
    """Run only verified P code on the exact raw range before collection."""
    env = {"HOME": "/nonexistent", "PATH": "/usr/bin:/bin", "LC_ALL": "C"}
    isolated = [python, "-I", "-E", "-s", "-S", "-B"]
    manifest = evidence / "prior" / "gate_manifest.json"
    with tempfile.TemporaryDirectory(prefix="cairn-layout-prior-") as temporary:
        clean = Path(temporary)
        for rel in scanner_paths:
            path = clean / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            write_new(path, git(repo, "cat-file", "blob", f"{prior}:{rel}"))
        scan = subprocess.run(
            [*isolated, "-c", LAYOUT_SCAN_SOURCE, str(clean), str(repo), prior,
             candidate, str(manifest), str(evidence / "layout-paths.json")],
            cwd="/", env=env, capture_output=True, check=False)
        if scan.returncode:
            raise Refuse("the authenticated prior layout scanner failed: "
                         + scan.stderr.decode("utf-8", "replace").strip())
        scan_data = _unique_json(scan.stdout, "prior layout scan")
        if (set(scan_data) != {"digest", "scan"}
                or not re.fullmatch(r"[0-9a-f]{64}", scan_data["digest"])):
            raise Refuse("the authenticated prior scanner returned a malformed digest.")
        static = subprocess.run(
            [*isolated, str(clean / verifier_rel), "verify", "--manifest", str(manifest),
             "--target-repo", str(target), "--anchor-ref", prior, "--require-anchor",
             "--trusted-repo", str(repo), "--trusted-ref", prior, "--no-collect"],
            cwd="/", env=env, capture_output=True, check=False)
    raw = static.stdout + static.stderr
    marker = b"[gate-manifest] OK" if static.returncode == 0 else b"[gate-manifest] HOLD"
    if static.returncode not in (0, 1) or marker not in raw:
        raise Refuse("the authenticated prior static verifier did not produce a complete report.")
    if scan_output is None:
        replace_layout_output(evidence / "layout-static-report.txt", raw)
        scan_output = evidence / "layout-scan.json"
    replace_layout_output(scan_output, dump({
        **scan_data, "prior_anchor": prior, "candidate": candidate,
        "layout_evidence_sha256": reviewed_digest, "static_exit": static.returncode,
        "static_report_sha256": sha(raw),
    }))
    say(f"authenticated prior scanner digest {scan_data['digest']}")
    say(f"prior static verification {'HOLD' if static.returncode else 'OK'}")
    return scan_data["digest"]


def replace_layout_output(path, raw):
    path = _plain_absolute_path(path)
    fd, temporary = tempfile.mkstemp(prefix=".layout-proof-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(raw)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def _verifier_run(evidence_dir, expected_fingerprint, dispositions=None, *,
                  confirm_key_away=False, reviewed_layout=None, layout_static=False):
    evidence = _plain_absolute_path(evidence_dir)
    packet_path = evidence / VERIFIER_PACKET
    if packet_path.is_symlink() or not packet_path.is_file():
        raise Refuse("prior verifier evidence packet is missing or a symlink.")
    packet_raw = read_safe(packet_path)
    packet = _unique_json(packet_raw, "verifier evidence")
    if packet.get("schema") != "cairn-prior-verifier-evidence/v1":
        raise Refuse("prior verifier evidence packet has an unknown schema.")
    repo, prior, candidate = Path(packet["trusted_repo"]), packet["prior_anchor"], packet["candidate"]
    if packet.get("expected_fingerprint") != expected_fingerprint:
        raise Refuse("the expected signer fingerprint changed; prepare and review a fresh packet.")
    if sha(Path(__file__).read_bytes()) != packet.get("preparer_sha256"):
        raise Refuse("the preparation script changed since the evidence packet was made.")
    prior_now = git_text(repo, "rev-parse", "--verify", prior + "^{commit}")
    candidate_now = git_text(repo, "rev-parse", "--verify", candidate + "^{commit}")
    if (prior_now != prior or candidate_now != candidate
            or git_text(repo, "rev-parse", "--verify", packet["trusted_ref"] + "^{commit}")
            != packet["trusted_ref"]):
        raise Refuse("P, C, or trusted ref moved; prepare and review fresh evidence.")
    roster_path = _plain_absolute_path(evidence / "prior" / "allowed_signers")
    if roster_path.read_bytes() != git(repo, "cat-file", "blob", f"{prior}:{ROSTER_REL}"):
        raise Refuse("prior signer roster differs from immutable P.")
    good, state, signer = verify_checkpoint(repo, prior, roster_path, expected_fingerprint)
    if not good or signer != packet["signer_fingerprint"]:
        raise Refuse(f"P signature/fingerprint no longer verifies ({state}, {signer!r}).")
    manifest_rel, verifier_rel, scanner_paths = verifier_paths(repo, prior)
    layout = packet.get("layout")
    if manifest_rel == LEGACY_VERIFIER_MANIFEST_REL:
        if (not isinstance(layout, dict) or not reviewed_layout
                or sha(packet_raw) != reviewed_layout):
            raise Refuse("the legacy layout requires the independently reviewed evidence digest.")
    elif layout is not None or reviewed_layout or layout_static:
        raise Refuse("layout verification requires a legacy prior verifier.")
    manifest_raw = git(repo, "cat-file", "blob", f"{prior}:{manifest_rel}")
    frozen = json.loads(manifest_raw).get("frozen_files", {})
    dependencies = packet["prior_dependencies"]
    if set(dependencies) != set(scanner_paths) | {manifest_rel}:
        raise Refuse("prior verifier dependency set differs from the complete required set.")
    for rel in scanner_paths:
        entry = frozen.get(rel)
        pinned = entry if isinstance(entry, str) else entry.get("sha256") if isinstance(entry, dict) else None
        if not pinned or dependencies[rel] != pinned:
            raise Refuse(f"prior verifier dependency is not pinned by P at {d(rel)}.")
    if (dependencies[manifest_rel] != sha(manifest_raw)
            or packet.get("manifest_sha256") != sha(manifest_raw)
            or packet.get("verifier") != verifier_rel
            or packet.get("verifier_sha256") != dependencies[verifier_rel]):
        raise Refuse("prior verifier or manifest digest differs from immutable P.")
    for rel, expected in dependencies.items():
        raw = git(repo, "cat-file", "blob", f"{prior}:{rel}", check=False)
        path = _plain_absolute_path(evidence / "prior" / ("gate_manifest.json" if rel == manifest_rel else rel))
        if raw is None or sha(raw) != expected or path.is_symlink() or path.read_bytes() != raw:
            raise Refuse(f"prior verifier evidence changed at {d(rel)}; prepare again.")
    observer = _plain_absolute_path(packet["observer"])
    if observer != evidence / "verifier-observer.py":
        raise Refuse("observer is not the prepared evidence directory's observer.")
    observer_source = layout_observer_source() if layout is not None else OBSERVER_SOURCE
    if (packet.get("observer_sha256") != sha(observer_source.encode())
            or observer.is_symlink() or not observer.is_file()
            or sha(observer.read_bytes()) != packet["observer_sha256"]):
        raise Refuse("the collection observer differs from the reviewed preparation code.")
    target = _plain_absolute_path(packet["target"])
    if target != evidence / "candidate":
        raise Refuse("candidate target is not the prepared evidence directory's candidate.")
    if packet.get("target_tree_sha256") != _candidate_tree_digest(repo, candidate):
        raise Refuse("the reviewed candidate tree digest does not match the Git objects.")
    _assert_candidate_bytes(repo, candidate, target)
    manifest_obj = json.loads((evidence / "prior" / "gate_manifest.json").read_bytes())
    pinned_version = manifest_obj.get("interpreter", {}).get("version_info", [])
    if list(sys.version_info[:2]) != list(pinned_version[:2]):
        raise Refuse("the canonical interpreter minor does not match P's signed manifest.")
    python = packet["python"]
    current_python = os.path.realpath(sys.executable)
    if (not isinstance(python, str) or python != current_python
            or packet.get("python_sha256") != sha(Path(current_python).read_bytes())):
        raise Refuse("the reviewed Python executable differs from this running interpreter.")
    if layout is not None:
        if layout != _layout_evidence(repo, prior, candidate, manifest_obj):
            raise Refuse("the reviewed layout differs from the raw prior or candidate identity.")
        mapfile = _plain_absolute_path(evidence / "layout-paths.json")
        if read_safe(mapfile) != dump(layout["path_pairs"]):
            raise Refuse("the relocated collection map differs from the independently reviewed map.")
        layout_scan = _verify_layout_static(evidence, repo, prior, candidate, target, verifier_rel,
                                            scanner_paths, current_python, reviewed_layout)
        if layout_static:
            return 0
    if not confirm_key_away:
        raise Refuse("explicitly confirm the signing key is away before full collection.")
    say("Purpose: run P's full verifier against the exact candidate and bind its report and collection "
        "to the reviewed evidence.")
    say("Risk and limit: candidate code executes on this machine; this is not host containment. "
        "YES confirms only that the signing key is away and permits collection to run; it does not "
        "clear a HOLD or authorize signing.")
    say("The following full collection executes candidate code. Confirm the signing key is away and type YES.")
    if input("Signing key away? [YES]: ").strip() != "YES":
        raise Refuse("operator did not confirm key absence; verifier was not run.")
    verifier = evidence / "prior" / verifier_rel
    manifest = evidence / "prior" / "gate_manifest.json"
    env = {"HOME": "/nonexistent", "PATH": "/usr/bin:/bin", "LC_ALL": "C",
           "PYTHONDONTWRITEBYTECODE": "1"}
    nonce = secrets.token_hex(16)
    capture = evidence / f"verifier-collection-{nonce}.json"
    if capture.exists() or capture.is_symlink():
        raise Refuse("fresh collection capture path already exists; choose a new evidence folder.")
    verifier_args = ["verify", "--target-repo", str(target), "--manifest", str(manifest),
                     "--anchor-ref", prior, "--require-anchor", "--trusted-repo", str(repo),
                     "--trusted-ref", prior]
    argv = [python, "-I", "-E", "-s", "-B", str(observer), str(capture), nonce, prior,
            candidate, str(verifier), *([str(mapfile)] if layout is not None else []),
            *verifier_args]
    say("Running authenticated P verifier with full collection.")
    say("verifier argv " + json.dumps(argv))
    result = subprocess.run(argv, cwd="/", env=env, capture_output=True, text=True, check=False)
    report = (result.stdout + result.stderr).encode("utf-8", "replace")
    report_sha = sha(report)
    if capture.is_symlink() or not capture.is_file():
        raise Refuse("P verifier did not produce the full live collection record.")
    capture_raw = capture.read_bytes()
    collection = _validate_collection_capture(capture_raw, nonce=nonce, prior=prior,
                                              candidate=candidate, target=target,
                                              verifier_exit=result.returncode, layout=layout)
    if result.returncode != collection["verifier_exit"]:
        raise Refuse("the prior verifier process and captured collection have inconsistent exit results.")
    if ((result.returncode == 1 and b"[gate-manifest] HOLD" not in report)
            or (result.returncode == 0 and b"[gate-manifest] OK" not in report)):
        raise Refuse("the prior verifier exited without a matching complete report disposition.")
    _verify_collection_report(manifest_obj, collection, report)
    good, state, signer = verify_checkpoint(repo, prior, roster_path, expected_fingerprint)
    if not good or signer != packet["signer_fingerprint"]:
        raise Refuse(f"P signature/fingerprint changed during candidate collection ({state}, {signer!r}).")
    for rel, expected in packet["prior_dependencies"].items():
        raw = git(repo, "cat-file", "blob", f"{prior}:{rel}", check=False)
        path = _plain_absolute_path(evidence / "prior" / ("gate_manifest.json" if rel == manifest_rel else rel))
        if raw is None or sha(raw) != expected or path.is_symlink() or path.read_bytes() != raw:
            raise Refuse(f"prior verifier evidence changed during collection at {d(rel)}.")
    if sha(Path(current_python).read_bytes()) != packet["python_sha256"]:
        raise Refuse("the reviewed Python executable changed during collection.")
    if observer.is_symlink() or sha(observer.read_bytes()) != packet["observer_sha256"]:
        raise Refuse("collection observer changed during candidate execution.")
    (evidence / "verifier-report.txt").write_bytes(report)
    collection_semantic = dump({"node_ids": collection["node_ids"],
                                "skip_xfail_marked": collection["skip_xfail_marked"],
                                "exit": collection["exit"]})
    _assert_candidate_bytes(repo, candidate, target)
    holds = [ln.strip() for ln in report.decode("utf-8", "replace").splitlines()
             if ln.startswith("  ") and not ln.lstrip().startswith("[gate-manifest]")]
    notes = [ln.strip() for ln in report.decode("utf-8", "replace").splitlines()
             if ln.strip().startswith("[gate-manifest] note:")]
    bound_argv = [python, "-I", "-E", "-s", "-B", str(observer), "<fresh-capture>",
                  "<fresh-nonce>", prior, candidate, str(verifier),
                  *([str(mapfile)] if layout is not None else []), *verifier_args]
    binding = {"schema": "cairn-verifier-report-binding/v1", "prior_anchor": prior,
               "candidate": candidate, "verifier_sha256": packet["verifier_sha256"],
               "manifest_sha256": packet["manifest_sha256"], "report_sha256": report_sha,
               "preparer_sha256": packet["preparer_sha256"],
               "python_sha256": packet["python_sha256"],
               "collection_baseline_sha256": sha(dump(manifest_obj.get("collection", {}))),
               "collection_result_sha256": sha(collection_semantic),
               "collection_nonce": nonce, "collection_path": str(capture),
               "observer_sha256": packet["observer_sha256"],
               "collection_node_count": len(collection["node_ids"]),
               "collection_marked_count": len(collection["skip_xfail_marked"]),
               "argv": bound_argv, "environment": env,
               "exit": result.returncode, "holds": holds, "notes": notes}
    if layout is not None:
        binding["layout_evidence_sha256"] = reviewed_layout
        binding["prior_layout_scan_sha256"] = layout_scan
        binding["raw_collection_sha256"] = sha(dump({
            "node_ids": collection["raw_node_ids"],
            "skip_xfail_marked": collection["raw_skip_xfail_marked"],
        }))
        binding["missing_protected_paths"] = layout["prior_missing_protected_tests"]
    binding_path = evidence / "verifier-report-binding.json"
    binding_path.write_bytes(dump(binding))
    say(f"report    {evidence / 'verifier-report.txt'} sha256 {report_sha}")
    say(f"collection {capture} sha256 {binding['collection_result_sha256']} "
        f"({binding['collection_node_count']} nodes, {binding['collection_marked_count']} marked)")
    say(f"binding   {binding_path}")
    say(f"HOLDs ({len(holds)}):")
    for line in holds:
        say("  " + line)
    say(f"ordinary notes ({len(notes)}):")
    for line in notes:
        say("  " + line)
    if result.returncode != 0:
        if not holds:
            raise Refuse("prior verifier returned nonzero without a complete displayed HOLD list; no disposition can cover it.")
        disposition_path = Path(dispositions) if dispositions else evidence / f"verifier-dispositions-{nonce}.json"
        if dispositions:
            _check_dispositions(disposition_path, binding)
            say("Recorded dispositions match every exact HOLD and this report. The underlying verifier remains HOLD; this consistency check does not authorize signing or continuation.")
            return 1
        else:
            _write_disposition_template(disposition_path, binding)
            say(f"No signing authorization: verifier returned {result.returncode}. Review and disposition every displayed HOLD: {disposition_path}")
        return 1
    if dispositions and binding["holds"]:
        _check_dispositions(Path(dispositions), binding)
        say("All report items have explicit recorded human dispositions bound to this P/C/report. This does not authorize signing or waive any HOLD.")
    return 0


def _write_disposition_template(path, binding):
    obj = {**binding, "items": [{"item": h, "disposition": "", "reason": ""}
                                 for h in binding["holds"]]}
    with open(path, "xb") as stream:
        stream.write(dump(obj))


def _check_dispositions(path, binding):
    if path.is_symlink() or not path.is_file():
        raise Refuse("disposition record is missing or a symlink.")
    obj = _unique_json(read_safe(path), "disposition")
    for key in ("schema", "prior_anchor", "candidate", "preparer_sha256", "python_sha256", "verifier_sha256", "manifest_sha256", "observer_sha256", "report_sha256", "collection_baseline_sha256", "collection_result_sha256", "collection_node_count", "collection_marked_count", "argv", "environment", "exit", "holds", "notes"):
        if obj.get(key) != binding.get(key):
            raise Refuse(f"disposition evidence is stale or differs at {key}; fresh review is required.")
    for key in ("layout_evidence_sha256", "prior_layout_scan_sha256",
                "raw_collection_sha256", "missing_protected_paths"):
        if obj.get(key) != binding.get(key):
            raise Refuse(f"layout disposition evidence differs at {key}.")
    items = obj.get("items")
    if not isinstance(items, list) or [i.get("item") for i in items] != binding["holds"]:
        raise Refuse("dispositions do not cover the exact currently displayed HOLD set.")
    if any(i.get("disposition") not in ("proceed", "stop", "defer")
           or not isinstance(i.get("reason"), str) or not i["reason"].strip() for i in items):
        raise Refuse("every HOLD needs a proceed, stop, or defer disposition and a specific human reason.")
    return items


def boot_layout(args, tmp):
    """Admit an exact moved checkout before importing any of its modules."""
    global D
    evidence = _plain_absolute_path(args.layout_evidence_dir)
    reviewed = args.reviewed_layout_sha256
    if not reviewed or not re.fullmatch(r"[0-9a-f]{64}", reviewed):
        raise Refuse("supply the independently reviewed layout evidence digest.")
    _verifier_run(evidence, args.expected_fingerprint,
                  reviewed_layout=reviewed, layout_static=True)
    packet_raw = read_safe(evidence / VERIFIER_PACKET)
    if sha(packet_raw) != reviewed:
        raise Refuse("the independently reviewed layout evidence changed.")
    packet = _unique_json(packet_raw, "layout evidence")
    layout = packet["layout"]
    repo = Path(packet["trusted_repo"])
    prior, candidate = packet["prior_anchor"], packet["candidate"]
    head = git_text(repo, "rev-parse", "--verify", "HEAD^{commit}")
    if (git_text(repo, "rev-parse", "--verify", ANCHOR_REF + "^{commit}") != prior
            or git(repo, "merge-base", "--is-ancestor", prior, candidate, check=False) is None):
        raise Refuse("the reviewed candidate does not follow the live authenticated prior anchor.")
    if args.verb != "ceremony" and head != candidate:
        raise Refuse("prepare the layout packet and reader inputs at the exact reviewed candidate.")
    _assert_candidate_bytes(repo, head, repo)
    ext = tmp / "ext"
    ents = extract(repo, head, ext)
    members = _launcher_members((ext / TEMPLATE_REL).read_bytes())
    if any(sha((ext / rel).read_bytes()) != item["sha256"]
           for rel, item in layout["candidate_members"].items()):
        raise Refuse("a live authority member differs from independently reviewed candidate bytes.")
    changed = [path for path in members if layout["prior_members"].get(path)
               != layout["candidate_members"][path]]
    ctx = {"repo": repo, "tmp": tmp, "ext": ext, "head": head, "anchor": prior,
           "ents": ents, "closure": members, "closure_changed": changed,
           "prior_authority": True, "repin_state": "reviewed layout",
           "layout_evidence": reviewed, "layout_python": packet["python"],
           "layout_python_sha256": packet["python_sha256"],
           "engine": sorted(rel for rel in layout["candidate_members"]
                            if rel.startswith("install/_scaffold/"))}
    if args.verb == "ceremony":
        values = read_safe(_plain_absolute_path(args.values)).decode("utf-8")
        interpreters = [line.removeprefix("python ") for line in values.splitlines()
                        if line.startswith("python ")]
        if (len(interpreters) != 1
                or os.path.realpath(interpreters[0]) != packet["python"]
                or sha(read_safe(Path(interpreters[0]))) != packet["python_sha256"]):
            raise Refuse("the ceremony interpreter differs from the reviewed layout interpreter.")
        cdir = _plain_absolute_path(args.ceremony_dir)
        auth, launcher = read_safe(cdir / PACKET_NAME), read_safe(cdir / LAUNCHER_NAME)
        if launcher != (ext / TEMPLATE_REL).read_bytes().replace(SLOT.encode(), sha(auth).encode()):
            raise Refuse("the layout launcher differs from the independently checked template.")
        check_record(ctx, sha(auth), sha(launcher))
        if git_text(repo, "rev-parse", "HEAD^") != candidate:
            raise Refuse("the reader's record is not the only commit after the reviewed candidate.")
        binding_raw = read_safe(evidence / "verifier-report-binding.json")
        if sha(binding_raw) != args.verifier_report_sha256:
            raise Refuse("the key-away collection binding differs from the reviewed digest.")
        binding = _unique_json(binding_raw, "layout collection binding")
        if (binding.get("prior_anchor") != prior or binding.get("candidate") != candidate
                or binding.get("layout_evidence_sha256") != reviewed
                or binding.get("prior_layout_scan_sha256") != _unique_json(
                    read_safe(evidence / "layout-scan.json"), "layout scan")["digest"]
                or binding.get("report_sha256") != sha(read_safe(evidence / "verifier-report.txt"))):
            raise Refuse("the key-away collection report is absent or stale for this layout.")
        if binding.get("exit") != 0:
            if args.verifier_dispositions is None:
                raise Refuse("the prior verifier HOLDs require the existing Maintainer dispositions.")
            disposition_path = _plain_absolute_path(args.verifier_dispositions)
            items = _check_dispositions(disposition_path, binding)
            if any(item["disposition"] != "proceed" for item in items):
                raise Refuse("a prior verifier disposition stops or defers this cut.")
            say("The prior verifier remains HOLD. The existing proceeding dispositions apply to this report.")
        scan_out = tmp / "layout-stage-scan.json"
        ctx["layout_scan"] = _verify_layout_static(
            evidence, repo, prior, head, repo, LEGACY_VERIFIER_REL,
            LEGACY_VERIFIER_SCANNER_PATHS, packet["python"], reviewed,
            scan_output=scan_out)
        stage_data = _unique_json(read_safe(scan_out), "layout scan for the reader-record tip")
        stage_data["reviewed_candidate"] = candidate
        stage_data["roster_sha256"] = layout["candidate_roster"]["sha256"]
        stage_data["read_commit"] = head
        write_new(tmp / "layout-stage-context.json", dump(stage_data))
        ctx["layout_context"] = tmp / "layout-stage-context.json"
    D, session_oid, session_path = load_encoder(repo, prior, tmp, session_rel="tools/session.py")
    before = set(sys.modules)
    made = load_listed(ext, session_path)
    frozen = {rel: item["sha256"] for rel, item in layout["candidate_members"].items()}
    check_loaded(before, made, ext, frozen)
    ctx.update(gm=sys.modules["tests._gate_manifest"],
               gp=sys.modules["tests._gate_preflight"],
               rc=sys.modules["release.reanchor_ceremony"],
               session_oid=session_oid,
               man=_unique_json(read_safe(evidence / "prior" / "gate_manifest.json"), "prior manifest"),
               frozen=frozen)
    if sorted(ctx["gp"].declared_authority_closure()) != members:
        raise Refuse("the relocated checker and independently verified launcher closure disagree.")
    authority = tmp / "authority"
    authority.mkdir()
    (authority / ROSTER_REL).parent.mkdir(parents=True)
    write_new(authority / ROSTER_REL, git(repo, "cat-file", "blob", f"{prior}:{ROSTER_REL}"))
    ctx.update(authority=authority, expected_fingerprint=args.expected_fingerprint)
    return ctx


def anchor_state(ctx, roster):
    """('G', fp) good; ('N', ...) unsigned; anything else is a signature that fails."""
    ok, status, key = verify_checkpoint(ctx["repo"], ctx["anchor"], roster, None)
    return status, key


def last_signed(ctx, roster):
    rows = git(ctx["repo"], "-c", "gpg.format=ssh", "-c", f"gpg.ssh.allowedSignersFile={roster}",
               "-c", f"gpg.ssh.program={KEYGEN}", "-c", f"gpg.program={os.devnull}",
               "-c", f"gpg.openpgp.program={os.devnull}", "-c", f"gpg.x509.program={os.devnull}",
               "log", "--first-parent", "-n", "2000",
               "--format=%H%x00%G?", ctx["anchor"]).decode().splitlines()
    for n, row in enumerate(rows):
        if row.endswith("\0G"):
            return row.split("\0")[0], n
    return None, len(rows)


def check_stop_records(ctx, cdir, first_run):
    """Every commit since the anchor that changes an output path must be the commit
    a stop record in *cdir* describes: one parent (the recorded HEAD), exactly the
    recorded paths at the recorded blobs.  Compared from raw diff-tree output."""
    repo, anchor, head = ctx["repo"], ctx["anchor"], ctx["head"]
    recs = [json.loads(read_safe(f, own=True)) for f in sorted(Path(cdir).glob(STOP_PREFIX + "*.json"))]
    span = f"{anchor}..{head}"
    watched = tuple(OUTPUTS)
    # Path-limited listings print rewritten parents, so ask for each commit's real ones.
    listed = set(git_text(repo, "rev-list", "--full-history", span, "--", *watched).split())
    listed |= set(git_text(repo, "rev-list", "--merges", span).split())
    for name in sorted(listed):
        commit, *parents = git_text(repo, "rev-list", "--parents", "-n", "1", name).split()
        changed_output = any(blob_at(repo, commit, output) != blob_at(repo, parent, output)
                             for parent in parents for output in watched)
        if not changed_output:
            continue
        changed = {}
        if len(parents) == 1:
            parts = git(repo, "diff-tree", "-r", "-z", "--no-renames", "--no-commit-id", "--raw", commit).split(b"\0")
            changed = {parts[i + 1].decode("utf-8", "surrogateescape"): parts[i].split()[3].decode()
                       for i in range(0, len(parts) - 1, 2)}
        if len(parents) == 1 and any(r["head"] == parents[0] and r["paths"] == changed for r in recs):
            say(f"  commit {commit[:12]} matches a stop record: it changes exactly the paths and bytes written")
            continue
        msg = (f"commit {commit[:12]} changes {', '.join(OUTPUTS)} but matches no stop record in "
               f"{d(str(cdir))}: it is a merge, has another parent, adds a path, or holds other bytes "
               f"than the ones shown to you. To undo it: git revert {commit}")
        if not first_run:
            raise Refuse(msg)
        say("  shown, not refused (first run): " + msg)


def check_first_run(ctx, reviewed):
    repo = ctx["repo"]
    if ctx["repin_state"] == "anchored":
        raise Refuse("--first-run is for a repin the anchor does not yet pin, and this one is anchored. "
                     "Run without --first-run.")
    if not reviewed:
        raise Refuse("--first-run needs --reviewed-commit <id>: the last commit that edited repin or "
                     "its tests and that the code reviewer read.")
    rid = git(repo, "rev-parse", "--verify", reviewed + "^{commit}", check=False)
    if rid is None or git(repo, "merge-base", "--is-ancestor", rid.decode().strip(), ctx["head"],
                          check=False) is None:
        raise Refuse(f"{d(reviewed)} is not a commit that is an ancestor of HEAD.")
    for path in (REPIN_REL, *REPIN_TESTS):
        was = blob_at(repo, rid.decode().strip(), path)
        if was is None or was != blob_at(repo, ctx["head"], path):
            raise Refuse(f"{path} at HEAD is not the file the reviewed commit has. It was edited "
                         f"after review; a new review must name a newer commit.")
    txn = build_transaction(ctx)
    if txn is not None and set(txn["outputs"]) != {LOCKFILE_REL}:
        raise Refuse("a pin is owed (the AST baseline). The first run never carries one, because "
                     "repin's own unpinned bytes would decide it. Pin it by hand under "
                     "release/AST_BASELINE_RUNBOOK.md first.")
    if txn is None:
        say(NOTHING_OWED)
    else:
        say("\nA lockfile correction is owed. The first run does not apply it: the ordinary ceremony "
            "after this one does.")
        for line in txn["summary"]:
            say(line)


def anchored_template(ctx):
    """The launcher template as the anchor holds it, and the closure its fixed list names."""
    if ctx.get("layout_evidence"):
        raw = (ctx["ext"] / TEMPLATE_REL).read_bytes()
        members = _launcher_members(raw)
        if raw.count(SLOT.encode()) != 1 or members != ctx["closure"]:
            raise Refuse("the independently checked relocated template differs from the launch roster.")
        return raw, members
    raw = git(ctx["repo"], "cat-file", "blob", f"{ctx['anchor']}:{TEMPLATE_REL}", check=False)
    if raw is None or raw.count(SLOT.encode()) != 1:
        raise Refuse(f"the anchor has no {TEMPLATE_REL} with exactly one {SLOT} slot.")
    try:
        members = ctx["rc"].closure_members(ctx["repo"], ctx["anchor"])
    except SystemExit:
        raise Refuse(f"the closure list in the anchor's {TEMPLATE_REL} could not be read.")
    if sorted(members) != sorted(ctx["closure"]):
        raise Refuse("the launcher template's closure list differs from the checker's declared closure, "
                     "so the closure shown here cannot be trusted. Nothing was run.")
    return raw, members


def write_new(path, raw):
    """Create *path* and write *raw*; refuse an existing file or a link."""
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
    except OSError as exc:
        raise Refuse(f"{d(str(path))} cannot be created ({exc.strerror}). Move it aside, then run again.")
    with os.fdopen(fd, "wb") as fh:
        fh.write(raw)


def transition_packet_bytes(ctx, candidate):
    """Canonical transition packet over one fixed candidate and the authenticated anchor template."""
    template, members = anchored_template(ctx)
    rows = []
    for member in members:
        raw = git(ctx["repo"], "cat-file", "blob", f"{candidate}:{member}", check=False)
        if raw is None:
            raise Refuse(f"candidate {candidate} does not track {d(member)}.")
        rows.append(f"member {sha(raw)} {member}")
    artifact = git(ctx["repo"], "cat-file", "blob", f"{candidate}:{ARTIFACT_REL}", check=False)
    if artifact is None:
        raise Refuse(f"candidate {candidate} does not track {d(ARTIFACT_REL)}.")
    packet = "\n".join([f"schema {PACKET_SCHEMA}", "provenance repin packet",
                        f"artifact {ARTIFACT_REL}", f"artifact_sha256 {sha(artifact)}", *rows]).encode() + b"\n"
    launcher = template.replace(SLOT.encode(), sha(packet).encode())
    return template, members, packet, launcher


def validate_transition_packet(ctx, cdir, candidate):
    """Verify exact prior-template and candidate packet bytes, plus the existing structural reader."""
    cdir = _plain_absolute_path(cdir)
    if cdir == ctx["repo"] or ctx["repo"] in cdir.parents:
        raise Refuse("transition ceremony data must be outside the checkout.")
    packet_path, launcher_path = cdir / PACKET_NAME, cdir / LAUNCHER_NAME
    packet, launcher = read_safe(packet_path), read_safe(launcher_path)
    _template, _members, expected_packet, expected_launcher = transition_packet_bytes(ctx, candidate)
    if packet != expected_packet or launcher != expected_launcher:
        raise Refuse("transition packet or launcher differs from the exact prior template and candidate.")
    try:
        state = ctx["rc"].compare(ctx["repo"], candidate, packet_path)
    except SystemExit:
        raise Refuse("candidate and transition packet could not be compared.")
    if not ctx["rc"].check_packet_pair(state, packet_path, launcher_path):
        raise Refuse("candidate, transition packet and launcher do not agree.")
    return packet, launcher


def build_packet(ctx, cdir, *, transition=False, baseline=False):
    """`packet`: write the packet over HEAD's authority files and the launcher (the anchor's
    template with the packet's digest in its one slot).  Ordinary ceremonies only: a changed
    authority file means the packet and launcher are built by hand, so nothing is written.

    Baseline mode uses the same exclusive packet writer for the independently
    checked manifest/package pair; it is selected by the explicit baseline
    preparation command and never enters the ordinary ceremony path.
    """
    if baseline:
        output = _plain_absolute_path(cdir)
        if output.exists() or output.is_symlink() or output == ctx["repo"] or ctx["repo"] in output.parents:
            raise Refuse("baseline package destination must be new and outside the checkout.")
        output.mkdir()
        try:
            write_new(output / "gate_manifest.json", ctx["baseline_manifest"])
            write_new(output / "baseline-package.json", dump(ctx["baseline"]))
        except BaseException:
            shutil.rmtree(output, ignore_errors=True)
            raise
        return sha(dump(ctx["baseline"]))
    if ctx["closure_changed"] and not transition:
        raise Refuse("these authority files differ from the anchor: "
                     + ", ".join(d(m) for m in ctx["closure_changed"])
                     + f". That is a transition ceremony; its packet and launcher are built by hand "
                     f"under {RUNBOOK}. Nothing was written.")
    if transition and not ctx["closure_changed"]:
        raise Refuse("the authority closure is unchanged; use the ordinary packet command.")
    check_preconditions(ctx, need_terminal=False)
    if transition:
        cdir = _plain_absolute_path(cdir)
        if cdir == ctx["repo"] or ctx["repo"] in cdir.parents:
            raise Refuse("transition ceremony data must be outside the checkout.")
    cdir = plain_folder(cdir)
    if transition:
        template, members, packet, launcher = transition_packet_bytes(ctx, ctx["head"])
    else:
        template, members = anchored_template(ctx)
    gone = [m for m in members if not (ctx["ext"] / m).is_file()]
    if gone:
        raise Refuse("HEAD does not track " + ", ".join(d(m) for m in gone) + ". Nothing was written.")
    if not transition:
        rows = [f"member {sha((ctx['ext'] / m).read_bytes())} {m}" for m in members]
        packet = "\n".join([f"schema {PACKET_SCHEMA}", "provenance repin packet", f"artifact {ARTIFACT_REL}",
                            f"artifact_sha256 {sha((ctx['ext'] / ARTIFACT_REL).read_bytes())}", *rows]).encode() + b"\n"
        launcher = template.replace(SLOT.encode(), sha(packet).encode())
    paths = cdir / PACKET_NAME, cdir / LAUNCHER_NAME
    if any(os.path.lexists(p) for p in paths):
        raise Refuse(f"{d(str(cdir))} already holds a packet or a launcher. Move them aside, then run "
                     f"again. Nothing was written.")
    if transition:
        check_head(ctx)
        check_transition_anchor(ctx)
    write_new(paths[0], packet)
    try:
        write_new(paths[1], launcher)
    except Refuse:
        paths[0].unlink()
        raise
    say(f"\nwrote {d(str(paths[0]))}\n  sha256 {sha(packet)}\nwrote {d(str(paths[1]))}\n  sha256 {sha(launcher)}")
    say(f"HEAD, the commit the reader reads  {ctx['head']}\n"
        f"Give the reader these three values. The record ({RECORD_REL}) names them and is committed on "
        f"this HEAD, changing only that file.")


def pinned_blobs(ctx):
    """The three pinned files at the candidate, as raw Git blobs.  A candidate that lacks
    one refuses: there is no blob to record a digest of."""
    blobs = {}
    for rel in OUTPUTS:
        raw = git(ctx["repo"], "cat-file", "blob", f"{ctx['head']}:{rel}", check=False)
        if raw is None:
            raise Refuse(f"the candidate has no {d(rel)}, one of the three pinned files. Nothing was run.")
        blobs[rel] = raw
    return blobs


def ordinary_pin_outputs_changed(ctx):
    """Whether the ordinary anchored reader owes the final pin comparison."""
    if ctx["repin_state"] != "anchored" or ctx["closure_changed"]:
        return False
    repo = ctx["repo"]
    return any(blob_at(repo, ctx["anchor"], rel) != blob_at(repo, ctx["head"], rel)
               for rel in OUTPUTS)


def refuse_repeats(rel, raw, side):
    """The display keys a file by JSON key and the lockfile by destination, so a repeat would
    show one copy while a reader of the bytes (`install/verify_integrity.py` reads every lockfile
    record) sees both.  Fail closed: a repeated key or lockfile destination is refused, not shown."""
    if raw is None:
        return
    try:
        if rel == LOCKFILE_REL:
            dsts = [r["dst"] for r in split_lockfile(raw, unique=True)[1]["files"]]
            again = next((x for x in dsts if dsts.count(x) > 1), None)
            if again is not None:
                raise Refuse(f"{d(rel)} {side} lists the destination {d(again)} more than once, and the "
                             f"net change would show only one copy. Nothing was run.")
        else:
            _unique_json(raw, rel)
    except json.JSONDecodeError:
        raise                      # not JSON at all: the caller's "cannot be read" refusal says so
    except ValueError as exc:      # the repeated-key error `_unique_json` raises
        raise Refuse(f"{d(rel)} {side} repeats a JSON key ({d(str(exc))}), and the net change would "
                     f"show only one copy. Nothing was run.")


def net_change_lines(ctx):
    """The net change of the three pinned files from the anchor to the candidate, key by key,
    from Git objects: one heading per file, then each changed key.  A signed anchor made before
    the layout move holds the two fixtures at their old paths, which are mapped to the new ones;
    a file the anchor lacks shows every key as new.  Every key and value passes through `d()`.
    A file that repeats a key, or a lockfile that repeats a destination, is refused."""
    moved = {new: old for old, new in LEGACY_MOVES.items()} if ctx.get("layout_evidence") else {}
    lines = []
    for rel, new_raw in pinned_blobs(ctx).items():
        was = moved.get(rel, rel)
        old_raw = git(ctx["repo"], "cat-file", "blob", f"{ctx['anchor']}:{was}", check=False)
        try:
            refuse_repeats(rel, old_raw, "at the anchor")
            refuse_repeats(rel, new_raw, "at the candidate")
            changes = render_changes(rel, old_raw, new_raw, display_only=True)
        except (ValueError, KeyError, TypeError, AttributeError):
            raise Refuse(f"{d(rel)} cannot be read as keys and values at the anchor or the candidate, "
                         f"so its net change cannot be shown. Nothing was run.")
        state = ("not at the anchor, so every key is new" if old_raw is None else
                 f"{len(changes)} changed" if changes else "no change")
        where = f" (the anchor holds it at {d(was)})" if was != rel and old_raw is not None else ""
        lines.append(f"{d(rel)}: {state}{where}")
        lines.extend(changes)
    return lines


def net_change_digest(lines):
    """What the reader records: the printed lines joined by newlines, plus a final newline."""
    return sha(("\n".join(lines) + "\n").encode())


def show_net_change(lines):
    """Print the net change, opened by a line of the driver's own that counts what follows, so
    output relayed from stage 1 cannot pass as part of it.  The count line is not digested."""
    say(f"\nNet change of the three pinned files from the anchor to the candidate: "
        f"{len(lines)} lines follow.")
    for line in lines:
        say(line)


def prepare_reader_inputs(ctx, cdir, output):
    """Prepare facts for a separate reader; this is not the reader's record."""
    cdir = _plain_absolute_path(cdir)
    output = _plain_absolute_path(output)
    repo = ctx["repo"]
    if output == repo or repo in output.parents:
        raise Refuse("reader inputs must be written outside the checkout.")
    packet = cdir / PACKET_NAME
    launcher = cdir / LAUNCHER_NAME
    if ctx.get("transition_pin"):
        packet_raw, launcher_raw = validate_transition_packet(ctx, cdir, ctx["head"])
        _template, members = anchored_template(ctx)
    else:
        packet_raw, launcher_raw = read_safe(packet), read_safe(launcher)
        template, members = anchored_template(ctx)
        if launcher_raw != template.replace(SLOT.encode(), sha(packet_raw).encode()):
            raise Refuse("launcher differs from the prior template and packet.")
        try:
            state = ctx["rc"].compare(repo, ctx["head"], packet)
        except SystemExit:
            raise Refuse("candidate and packet could not be compared.")
        if not ctx["rc"].check_packet_pair(state, packet, launcher):
            raise Refuse("candidate, packet and launcher do not agree.")
    lines = ["# Reader inputs -- verify independently before writing a record",
             f"read-commit {ctx['head']}", f"prior-anchor {ctx['anchor']}",
             f"packet-sha256 {sha(packet_raw)}", f"launcher-sha256 {sha(launcher_raw)}"]
    if ctx.get("layout_evidence"):
        lines.append(f"layout-evidence-sha256 {ctx['layout_evidence']}")
    lines.extend(f"member {sha((ctx['ext'] / m).read_bytes())} {m}" for m in members)
    net = None
    if ctx["closure_changed"] or ordinary_pin_outputs_changed(ctx):
        net = net_change_lines(ctx)
        lines.extend(f"pinned-sha256 {sha(raw)} {rel}" for rel, raw in pinned_blobs(ctx).items())
        lines.append(f"net-change-sha256 {net_change_digest(net)}")
    transaction = cdir / TXN_NAME
    if transaction.exists() or transaction.is_symlink():
        txn_raw = read_safe(transaction, own=True)
        txn = json.loads(txn_raw)
        expected = build_transaction(ctx, reviewed_deletions=txn.get("reviewed_deletions", ()))
        if expected is None or encode_txn(expected) != txn_raw:
            raise Refuse("prepared transaction does not match this read commit.")
        lines.append(f"ast-transaction-sha256 {sha(txn_raw)}")
    raw = ("\n".join(lines) + "\n").encode()
    check_head(ctx)
    check_transition_anchor(ctx)
    write_new(output, raw)
    say(f"wrote reader inputs {d(str(output))} sha256 {sha(raw)}")
    if net is not None:
        show_net_change(net)
        for line in lines:
            if line.startswith(("pinned-sha256 ", "net-change-sha256 ")):
                say(line)
        say("Read the whole net change above, compute each pinned digest yourself from "
            "`git cat-file blob <read-commit>:<path>`, and only then record the digest of that text.")
    say("These are preparation data, not an independent review or authorization.")


def record_values(text):
    """The record's digest lines as data: the commit read, the packet, the launcher and each
    member.  A line repeated is a record that disagrees with itself."""
    one, members = {}, {}
    for line in text.splitlines():
        m = re.fullmatch(r"(read-commit|prior-anchor) ([0-9a-f]{40,64})|(packet-sha256|launcher-sha256|layout-evidence-sha256) ([0-9a-f]{64})", line)
        if m:
            key, val = (m[1], m[2]) if m[1] else (m[3], m[4])
            if key in one:
                raise Refuse(f"{RECORD_REL} states {key} twice.")
            one[key] = val
            continue
        m = re.fullmatch(r"member ([0-9a-f]{64}) (\S+)", line)
        if m:
            if m[2] in members:
                raise Refuse(f"{RECORD_REL} names {d(m[2])} twice.")
            members[m[2]] = m[1]
    return one, members


def record_pins(text):
    """A transition record's own lines as data: the digest of each pinned file and the digest
    of the net-change text.  A line of either kind that is malformed, or stated twice, is a
    record that disagrees with itself."""
    pins, nets = {}, []
    for line in text.splitlines():
        if line.startswith("pinned-sha256"):
            m = re.fullmatch(r"pinned-sha256 ([0-9a-f]{64}) (\S+)", line)
            if not m:
                raise Refuse(f"{RECORD_REL} has a malformed pinned-sha256 line.")
            if m[2] in pins:
                raise Refuse(f"{RECORD_REL} states pinned-sha256 for {d(m[2])} twice.")
            pins[m[2]] = m[1]
        elif line.startswith("net-change-sha256"):
            m = re.fullmatch(r"net-change-sha256 ([0-9a-f]{64})", line)
            if not m:
                raise Refuse(f"{RECORD_REL} has a malformed net-change-sha256 line.")
            nets.append(m[1])
    if len(nets) > 1:
        raise Refuse(f"{RECORD_REL} states net-change-sha256 twice.")
    return pins, nets


def check_record(ctx, packet_digest, launcher_digest, *, baseline_record=None, net_change=False):
    """The reader's record is the candidate's tip: committed on the commit the reader read,
    changing only itself, and naming this packet, this launcher and these member bytes.
    With *net_change* (a transition) it also needs a pinned-sha256 line for each of the three
    pinned files, each equal to the raw blob at the candidate, and a net-change-sha256 line;
    it hands that digest back, and the caller compares it with the text it computed."""
    if baseline_record is not None:
        path = _plain_absolute_path(baseline_record)
        if path.is_symlink() or not path.is_file():
            raise Refuse("independent baseline reader record is missing or a symlink.")
        record = _unique_json(path.read_bytes(), "baseline reader record")
        package = ctx["baseline"]
        expected = {"schema": "cairn-baseline-reader/v1", "candidate": package["candidate"],
                    "roster_sha256": package["roster_sha256"],
                    "manifest_sha256": package["manifest_sha256"],
                    "collection_sha256": package["collection_sha256"],
                    "interpreter": package["interpreter"], "tool_hashes": package["tool_hashes"]}
        if (set(record) != set(expected) | {"reviewer", "reviewed"}
                or any(record.get(key) != value for key, value in expected.items())):
            raise Refuse("independent baseline reader record is stale or mismatched.")
        if (record.get("reviewed") is not True or not isinstance(record.get("reviewer"), str)
                or not record["reviewer"].strip()
                or package["reader_record_sha256"] != sha(path.read_bytes())):
            raise Refuse("independent baseline reader record lacks review attribution or digest binding.")
        return
    repo, head, ext = ctx["repo"], ctx["head"], ctx["ext"]
    if not (ext / RECORD_REL).is_file():
        raise Refuse(f"{RECORD_REL} is not committed at HEAD. The reader commits it on the commit "
                     f"they read, before the ceremony. Nothing was run.")
    one, members = record_values((ext / RECORD_REL).read_text("utf-8", "replace"))
    if one.get("layout-evidence-sha256") != ctx.get("layout_evidence"):
        raise Refuse("the reader record's layout evidence digest does not match.")
    for key in ("read-commit", "packet-sha256", "launcher-sha256"):
        if key not in one:
            raise Refuse(f"{RECORD_REL} has no {key} line.")
    if net_change and one.get("prior-anchor") != ctx["anchor"]:
        raise Refuse(f"{RECORD_REL} prior-anchor does not match the authenticated prior commit.")
    parents = git_text(repo, "rev-list", "--parents", "-n", "1", head).split()[1:]
    if parents != [one["read-commit"]]:
        raise Refuse(f"HEAD's parent is {', '.join(parents) or 'nothing'}, but {RECORD_REL} says the reader "
                     f"read {one['read-commit']}. The record must be the one commit on top of what was read.")
    changed = git(repo, "diff-tree", "-r", "-z", "--no-commit-id", "--name-only", "--no-renames", head)
    names = [n.decode("utf-8", "surrogateescape") for n in changed.split(b"\0") if n]
    if names != [RECORD_REL]:
        raise Refuse("the record commit changes more than the record: "
                     + ", ".join(d(n) for n in names) + f". It may change only {RECORD_REL}.")
    want = {m: sha((ext / m).read_bytes()) for m in ctx["closure"]}
    for what, got, said in (("packet", packet_digest, one["packet-sha256"]),
                            ("launcher", launcher_digest, one["launcher-sha256"]),
                            ("authority files", want, members)):
        if got != said:
            raise Refuse(f"the {what} differ from the ones {RECORD_REL} names. Do not run this.")
    if not net_change:
        return None
    pins, nets = record_pins((ext / RECORD_REL).read_text("utf-8", "replace"))
    stray = sorted(set(pins) - set(OUTPUTS))
    if stray:
        raise Refuse(f"{RECORD_REL} has a pinned-sha256 line for {d(stray[0])}, which is not one of the "
                     f"three pinned files.")
    for rel in OUTPUTS:
        if rel not in pins:
            raise Refuse(f"{RECORD_REL} has no pinned-sha256 line for {d(rel)}.")
    if not nets:
        raise Refuse(f"{RECORD_REL} has no net-change-sha256 line.")
    for rel, raw in pinned_blobs(ctx).items():
        if sha(raw) != pins[rel]:
            raise Refuse(f"{d(rel)} at the candidate is not the file {RECORD_REL} names. Do not run this.")
    return nets[0]


def validate_transition_pin(ctx, cdir, txn_raw, txn):
    """Recheck the exact P/C packet, reader record, net change and prior-derived transaction."""
    cdir = _plain_absolute_path(cdir)
    if cdir == ctx["repo"] or ctx["repo"] in cdir.parents:
        raise Refuse("transition ceremony data must be outside the checkout.")
    if (not re.fullmatch(r"[0-9a-f]{40,64}", ctx["anchor"])
            or not re.fullmatch(r"[0-9a-f]{40,64}", txn.get("head", ""))
            or txn.get("anchor") != ctx["anchor"]):
        raise Refuse("the transition transaction does not bind the exact authenticated prior and candidate IDs.")
    check_transition_anchor(ctx)
    check_head(ctx)
    packet_raw, launcher_raw = validate_transition_packet(ctx, cdir, txn["head"])
    digest = check_record(ctx, sha(packet_raw), sha(launcher_raw), net_change=True)
    text = (ctx["ext"] / RECORD_REL).read_text("utf-8", "replace")
    one, _members = record_values(text)
    if one.get("prior-anchor") != ctx["anchor"] or one.get("read-commit") != txn["head"]:
        raise Refuse("the reader record does not name this authenticated prior and exact candidate.")
    source_ctx = dict(ctx, head=txn["head"])
    if digest != net_change_digest(net_change_lines(source_ctx)):
        raise Refuse("the reader's net-change digest differs from the exact candidate and prior-anchor contents.")
    expected = build_transaction(source_ctx, reviewed_deletions=txn.get("reviewed_deletions", ()))
    if expected is None or encode_txn(expected) != txn_raw:
        raise Refuse("the signed prior tools no longer derive this exact reader-bound transaction.")


def apply_reviewed_pin(ctx, cdir):
    """Apply only the transaction the independent record bound before writing."""
    check_preconditions(ctx)
    cdir = plain_folder(cdir)
    raw = read_safe(cdir / TXN_NAME, own=True)
    txn = json.loads(raw)
    if ctx.get("transition_pin"):
        validate_transition_pin(ctx, cdir, raw, txn)
    else:
        packet = read_safe(cdir / PACKET_NAME)
        launcher = read_safe(cdir / LAUNCHER_NAME)
        check_record(ctx, sha(packet), sha(launcher))
    record = (ctx["ext"] / RECORD_REL).read_text("utf-8")
    matches = re.findall(r"^ast-transaction-sha256 ([0-9a-f]{64})$", record, re.M)
    if matches != [sha(raw)]:
        raise Refuse("the reader record does not bind this exact AST transaction.")
    parents = git_text(ctx["repo"], "rev-list", "--parents", "-n", "1", ctx["head"]).split()[1:]
    if parents != [txn.get("head")]:
        raise Refuse("the reader record must be the sole child of the transaction's read commit.")
    prior_ctx = dict(ctx, head=txn["head"])
    expected = build_transaction(prior_ctx, reviewed_deletions=txn.get("reviewed_deletions", ()))
    if expected is None or encode_txn(expected) != raw:
        raise Refuse("the transaction no longer matches the independently reviewed commit.")
    def recheck_after_approval():
        if read_safe(Path(cdir) / TXN_NAME, own=True) != raw:
            raise Refuse("the reviewed transaction changed after approval; nothing was written.")
        validate_transition_pin(ctx, cdir, raw, txn)
    return apply_pin(ctx, cdir, raw, reviewed_head=txn["head"],
                     approval_recheck=(recheck_after_approval if ctx.get("transition_pin") else None))


def write_record(cdir, lines):
    raw = ("\n".join(lines) + "\n").encode()
    fd, tmp = tempfile.mkstemp(dir=cdir, prefix=".record-")
    with os.fdopen(fd, "wb") as fh:
        fh.write(raw)
    os.replace(tmp, Path(cdir) / "ceremony-record.txt")
    return Path(cdir) / "ceremony-record.txt", sha(raw)


def ceremony_command(argv):
    """The command the Maintainer runs after a passing `--check-only`: this program's own
    arguments with `--check-only` removed (argparse also accepts a prefix of it), run under the
    isolated interpreter as the driver itself re-executes."""
    kept = [a for a in argv if not (len(a) > 3 and "--check-only".startswith(a))]
    return [sys.executable, "-I", os.path.abspath(__file__), *kept]


def run_ceremony(ctx, args, launchctl, rec):
    rc, repo, tmp = ctx["rc"], ctx["repo"], ctx["tmp"]
    cdir, values = Path(args.ceremony_dir), Path(args.values)
    # --check-only makes every check the real run makes before the key probe and stops there: it
    # asks nothing (so no terminal), starts no stage and writes nothing in the ceremony folder.
    check_only = args.check_only
    check_preconditions(ctx, need_terminal=not check_only)
    packet, launcher = cdir / "authorization-packet.txt", cdir / "reanchor-launcher.sh"
    field = {k: rc.values_field(values, k) for k in ("checkout", "signing_key", "package", "home", "python")}
    if None in field.values() or Path(field["checkout"]).resolve() != repo:
        raise Refuse("the values file must name checkout, signing_key, package, home and python, and its "
                     "checkout must be this repository.")
    if ctx.get("layout_evidence") and (
            os.path.realpath(field["python"]) != ctx["layout_python"]
            or sha(read_safe(Path(field["python"]))) != ctx["layout_python_sha256"]):
        raise Refuse("the ceremony interpreter differs from the independently reviewed layout interpreter.")
    pub = field["signing_key"]
    if not pub.endswith(".pub"):
        # Every key read below names this path; a private key file would be read, not just its public half.
        raise Refuse(f"signing_key in the values file must name the public key, a file ending in .pub, "
                     f"and {d(pub)} does not. No key file was read.")
    check_public_key_file(pub)         # before the launcher's validate or any key program, in both modes
    private = pub[:-4]
    term = os.environ.get("TERM", "xterm")
    rec.append(f"repin ceremony at HEAD {ctx['head']}, anchor {ctx['anchor']}, python "
               f"{sys.version.split()[0]}, git {GIT} sha256 "
               f"{sha(Path(GIT).read_bytes()) if os.path.isfile(GIT) else 'unreadable'}")
    # 1. the launcher's digest, compared by eye and by this program
    ldigest = sha(read_safe(launcher))
    if check_only:
        # Nothing is pasted: the record check below compares this digest with the record's own.
        say(f"  launcher {d(str(launcher))}\n  computed {ldigest}")
    else:
        try:
            pasted = input("\nPaste the launcher digest from the record: ").strip()
        except EOFError:
            pasted = ""
        say(f"  launcher {d(str(launcher))}\n  computed {ldigest}\n  pasted   {d(pasted)}")
        if pasted != ldigest:
            raise Refuse("the launcher's digest is not the one in the record. Do not run it.")
        say("Purpose: compare the exact launcher bytes with the digest in the record. A match permits "
            "the existing validation checks to continue; it does not authorize signing or publication.")
        rec.append(f"launcher digest {ldigest} equals the pasted digest")
        confirm(rec, "Do the two digests match?")

    # The python the values file names, and the values file itself, are files stage 1's candidate
    # tests can rewrite before stage 2 starts them with the key about to be typed. Hashing them
    # before each run catches a change to those two files only; the interpreter's library folder
    # and the other tools stay as writable as before, so this is not containment.
    watched = {"the values file": values, "the python the values file names": Path(field["python"])}
    layout_env = {}
    if ctx.get("layout_context"):
        watched["the reviewed layout context"] = ctx["layout_context"]
        layout_env = {
            "CAIRN_LAYOUT_CONTEXT": str(ctx["layout_context"]),
            "CAIRN_LAYOUT_CONTEXT_SHA256": sha(read_safe(ctx["layout_context"])),
        }
    seen = {name: sha(read_safe(path)) for name, path in watched.items()}
    rec.append("values file digest " + seen["the values file"] + ", python digest "
               + seen["the python the values file names"])

    def launcher_unchanged():
        """The launcher runs twice, minutes and a prompt apart; it, the values file and the python
        are hashed before each run."""
        if sha(read_safe(launcher)) != ldigest:
            raise Refuse("the launcher changed after its digest was compared. Nothing further was run.")
        for name, path in watched.items():
            if sha(read_safe(path)) != seen[name]:
                raise Refuse(f"{name} changed after the ceremony started. Nothing further was run.")
    # 2. packet, launcher, artifact and values
    try:
        state = rc.compare(repo, ctx["head"], packet)
    except SystemExit as exc:
        raise Refuse(f"the closure could not be compared (exit {exc.code}).")
    if sorted(state["members"]) != sorted(ctx["closure"]):
        raise Refuse("the launcher template's closure list differs from the checker's declared closure, "
                     "so the closure shown here cannot be trusted. Nothing was run.")
    if not rc.check_packet_pair(state, packet, launcher):
        raise Refuse("the packet and launcher are not the pair the launcher demands.")
    want = rc.packet_artifact_digest(packet)
    art = (ctx["ext"] / ARTIFACT_REL).read_bytes()
    if sha(art) != want:
        raise Refuse(f"{ARTIFACT_REL} at HEAD is not the artifact the packet authorises. Nothing was run.")
    # A2: the launcher is the anchor's template with the packet's digest in its one slot, byte for
    # byte, so the reviewed text and the run text are one.  Checked before any child is started.
    anchored, _members = anchored_template(ctx)
    if read_safe(launcher) != anchored.replace(SLOT.encode(), sha(read_safe(packet)).encode()):
        raise Refuse("the launcher is not the anchor's launcher template with the packet's digest in "
                     "its one slot. Do not run it. Nothing was run.")
    # Compare the exact final evidence before the launcher starts.
    transition = args.transition and bool(ctx["closure_changed"])
    review_final_pins = transition or (
        not args.transition and not args.first_run and ordinary_pin_outputs_changed(ctx))
    recorded_net = check_record(ctx, sha(read_safe(packet)), ldigest, net_change=review_final_pins)
    rec.append(f"record {RECORD_REL} names the read commit, this packet, this launcher and these files")
    net = None
    if review_final_pins:
        net = net_change_lines(ctx)
        if net_change_digest(net) != recorded_net:
            raise Refuse(f"the net change of the pinned files is not the text whose digest {RECORD_REL} "
                         f"records the reader as reading. Do not run this. Nothing was run.")
        rec.append(f"net change of the three pinned files, {len(net)} lines, digest {recorded_net}, "
                   f"equals the one the record names")

    def reading(command):
        """validate, show-report and hash-package run through the launcher, which verifies the
        artifact and reads the values file before the artifact starts; the launcher is hashed first."""
        launcher_unchanged()
        env = {"PATH": CHILD_PATH, "HOME": field["home"], "LC_ALL": "C"}
        return child(rec, [SH, str(launcher), str(packet), str(values), ctx["head"], "--" + command], env=env)
    r = reading("validate")
    if r.returncode:
        relay(r.stdout + r.stderr)
        raise Refuse("the launcher's validate refused the values file. No report was shown.")
    # 3. roster and anchor. During a reviewed authority transition the old
    # anchor must be checked with its own roster, while the candidate roster
    # remains the authority for the signature this ceremony will create.
    roster = tmp / "roster"
    roster.write_bytes((ctx["ext"] / ROSTER_REL).read_bytes())
    fingerprint = key_fingerprint(rec, pub)
    rec.append(f"signing key fingerprint {fingerprint}")
    kt, kd = Path(pub).read_text().split()[:2]
    if not any(kt in t and kd in t and t.index(kd) == t.index(kt) + 1
               for t in (ln.split() for ln in roster.read_text().splitlines())):
        raise Refuse(f"the signing key {fingerprint} is not in the packet-pinned roster.")
    anchor_roster = roster
    if args.transition:
        if not ctx["prior_authority"] or not re.fullmatch(
                r"SHA256:[A-Za-z0-9+/]{43}", args.expected_fingerprint or ""):
            raise Refuse("a transition ceremony needs prior-authority boot and an independently trusted fingerprint.")
        anchor_roster = ctx["tmp"] / "authority-roster"
        anchor_roster.write_bytes((ctx["tmp"] / "authority" / ROSTER_REL).read_bytes())
    status, signer = anchor_state(ctx, anchor_roster)
    if args.transition:
        say(f"prior signer comparison: signature {status}; verified signer {signer}; "
            f"independently supplied expected fingerprint {args.expected_fingerprint}")
    if args.transition and (status != "G" or signer != args.expected_fingerprint):
        raise Refuse(f"the prior anchor must verify with the independently trusted fingerprint "
                     f"({status}, {signer!r}, expected {args.expected_fingerprint}).")
    if status == "N" and args.first_run:
        known, n = last_signed(ctx, roster)
        say(f"  the comparison base {ctx['anchor']} is unsigned; the last signed anchor is "
            f"{known or 'not found'}, {n} commits earlier; what this ceremony blesses since then "
            f"rests on the launcher digest you compared.")
    elif status != "G":
        raise Refuse(f"the anchor {ctx['anchor']} has signature state {d(status)}, not a good signature "
                     f"by a roster key. " + ("An unsigned anchor needs --first-run." if status == "N"
                                             else "--first-run does not waive a signature that fails."))
    # 4. the reading order's last findings
    if ctx["closure_changed"] and not args.transition:
        raise Refuse("authority files differ from the anchor: " + ", ".join(d(m) for m in ctx["closure_changed"])
                     + f". That is a transition ceremony. Run it by hand under {RUNBOOK}.")
    if args.transition and not ctx["closure_changed"]:
        raise Refuse("--transition requires changed authority files; use the ordinary ceremony.")
    if args.first_run:
        check_first_run(ctx, args.reviewed_commit)
    elif args.reviewed_commit or (ctx["repin_state"] != "anchored" and not ctx.get("layout_evidence")):
        raise Refuse(f"{REPIN_REL} is {ctx['repin_state']}; its bytes are not the anchor's. Only the "
                     f"first run may continue, with --first-run --reviewed-commit <id>.")
    if not args.transition:
        # A transition checks the end state and shows its net change instead of walking history.
        check_stop_records(ctx, cdir, args.first_run)
    if check_only:
        say("\ncheck-only passed: every check the ceremony makes before the key probe passed. It read no "
            "private key, started no stage, asked nothing and wrote nothing in the ceremony folder. "
            "Your command, to run in a terminal window:\n  " + shlex.join(ceremony_command(args.argv)))
        return None
    key_checks(rec, pub, private, fingerprint, launchctl, "before stage 1")
    # 5. an owed pin is written, then this stops (a first run shows a lockfile correction and leaves it)
    if not args.first_run and not args.transition and build_transaction(ctx) is not None:
        raise Refuse("an AST or lockfile transaction is owed. Prepare it at the read commit, "
                     "have the reader record its digest, then run apply-reviewed-pin. "
                     "No files were written.")
    # Read the prior scanner before stage 1 can run candidate code. Keep the
    # result in this process until the report is available for comparison.
    prior_scan = ctx.get("layout_scan")
    if not args.first_run and prior_scan is None:
        scan = reading("scan-digest")
        scan_lines = scan.stdout.splitlines()
        if scan.returncode or not scan_lines or not re.fullmatch(r"[0-9a-f]{64}", scan_lines[-1]):
            raise Refuse("the prior scanner failed; nothing was signed.")
        prior_scan = scan_lines[-1]
    # 6. stage 1: candidate code runs, in a new session with no terminal and a short environment
    if Path(field["package"]).exists():
        raise Refuse(f"{d(field['package'])} already exists; stage 1 must not overwrite it. Move it aside.")
    env = {"PATH": CHILD_PATH, "HOME": field["home"], "LC_ALL": "C", **layout_env}
    launcher_unchanged()
    r = child(rec, [SH, str(launcher), str(packet), str(values), ctx["head"]], env=env,
              start_new_session=True)
    relay(r.stdout + r.stderr)
    if r.returncode or not Path(field["package"]).is_file():
        raise Refuse(f"stage 1 failed (exit {r.returncode}). Nothing was signed and no ref moved.")
    # 7. Summary 2
    package_file = Path(field["package"])
    own = sha(read_safe(package_file))
    hashed = reading("hash-package")
    theirs = [t for t in hashed.stdout.split() if len(t) == 64 and t.isalnum()]
    if hashed.returncode or theirs[:1] != [own]:
        raise Refuse("the launcher's hash of the package and this program's disagree.")
    report = reading("show-report")
    if report.returncode:
        raise Refuse("the launcher could not show the authorization report. Nothing was signed.")
    # E7 uses the authenticated anchor scanner, independently of the candidate
    # report. Compare the exact digest displayed to the operator before approval.
    if not args.first_run:
        report_digests = re.findall(r"(?m)^\s*scan digest\s+([0-9a-f]{64})\s*$", report.stdout)
        if report_digests != [prior_scan]:
            raise Refuse("the prior scanner and authorization report disagree. Nothing was signed.")
        rec.append(f"prior scanner and report scan digest agree: {prior_scan}")
    if net is not None:
        show_net_change(net)
    say("\nSummary 2: what you are about to sign")
    relay(report.stdout)
    manifest_status(ctx)
    say(f"authority files changed since the anchor: {len(ctx['closure_changed'])} of {len(ctx['closure'])}\n"
        f"anchor signature: {'good, by a roster key' if status == 'G' else 'unsigned (first run)'}\n"
        f"signing key fingerprint: {fingerprint}\npackage digest: {own}")
    if args.transition:
        say(f"prior anchor signer comparison: {signer} matches independently supplied fingerprint "
            f"{args.expected_fingerprint}; candidate roster authorizes the new signing key above.")
        say("Your yes below also approves the net change of the three pinned files shown just above "
            "Summary 2: the end state of each, in place of a walk through the history.")
    elif review_final_pins:
        say("Your yes below also approves the final changes to the three pinned files shown above "
            "Summary 2. Each intervening pin commit has already been checked against its stop record.")
    say("Purpose: approve this exact report and package for the existing signing path. After yes, "
        "the driver rechecks the package and key, then the signer signs and moves the anchor; "
        "publication remains separate.")
    say("The report includes candidate-supplied claims, and a matching scan digest does not establish "
        "that the candidate is safe.")
    rec.append(f"package digest {own}")
    confirm(rec, "Does Summary 2 describe what you intend to sign?")
    if sha(read_safe(package_file)) != own:
        raise Refuse("the package was rewritten after you read the report. Nothing was signed.")
    # 8-9. (signing path) key checks again, then stage 2 with the terminal attached and a short environment
    key_checks(rec, pub, private, fingerprint, launchctl, "before stage 2")
    note = "This key must never be loaded into an agent: the signer asks for its passphrase itself."
    say(f"\nYou will be asked for the key's passphrase once, now. If you are asked at any other point, "
        f"type nothing and stop.\n{note}\nasked once, now")
    env = {"HOME": field["home"], "PATH": CHILD_PATH, "TERM": term, "LANG": "C", **layout_env}
    argv = [SH, str(launcher), str(packet), str(values), ctx["head"], "--stage2", own]
    launcher_unchanged()
    rec.append(f"ran {' '.join(argv)}")
    proc = subprocess.Popen(argv, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT)
    for raw_line in proc.stdout:
        line = raw_line.decode("utf-8", "replace").rstrip("\n")
        say(d(line))
    rec.append(f"stage 2 exit {proc.wait()}")
    if proc.returncode:
        say(note)
        raise Refuse(f"stage 2 failed (exit {proc.returncode}). Nothing was pushed.")
    # 10-11. (end of signing path) verify against the packet-pinned roster, then end
    new = git_text(repo, "rev-parse", "--verify", ANCHOR_REF + "^{commit}")
    if new == ctx["anchor"]:
        raise Refuse(f"stage 2 exited cleanly but the anchor did not move from {new}. Nothing was "
                     f"signed that this tool can see. Do not push.")
    if git(repo, "merge-base", "--is-ancestor", ctx["anchor"], new, check=False) is None:
        raise Refuse(f"stage 2 left the anchor at {new}, which does not descend from the old anchor "
                     f"{ctx['anchor']}: a checkpoint that is not a move forward. Do not push.")
    good, status, key = verify_checkpoint(repo, new, roster, fingerprint)
    if not good:
        raise Refuse(f"the new anchor {new} does not carry a good signature by {fingerprint} "
                     f"(state {d(status)}, key {d(key)}). Do not push.")
    branch = git_text(repo, "symbolic-ref", "HEAD")
    tip = git_text(repo, "rev-parse", "HEAD")
    rec.append(f"verified: new anchor {new}, good signature by {fingerprint}, branch {branch} at {tip}")
    return new, tip


def finish(ctx, path, digest, done, rec):
    say(f"\nrecord  {d(str(path))}\nrecord digest  {digest}")
    if done:
        new, tip = done
        branch = git_text(ctx["repo"], "symbolic-ref", "HEAD")
        unasked = [ln for ln in rec if "could not be asked" in ln]
        claim = ("The key was not in either agent when asked, before stage 1 and before stage 2." if not unasked
                 else f"{len(unasked)} agent check(s) could not be asked, so the key's absence from those "
                      f"agents is not shown; the record lists them.")
        say(f"Done: the new anchor is {new} and the new {branch} is {tip}; the anchor carries a good "
            f"signature by the roster key.\n{claim}\n"
            f"Publishing is yours; this tool never pushes:\n  git -C {d(str(ctx['repo']))} push --atomic "
            f"origin {branch}:{branch} {ANCHOR_REF}:{ANCHOR_REF}")


def prepare_values(repo, output, signing_key, home, ceremony_dir):
    """Write a fresh, reviewable values file with no authority or secret."""
    repo = _plain_absolute_path(repo)
    output = _plain_absolute_path(output)
    signing_key = _plain_absolute_path(signing_key)
    home = _plain_absolute_path(home)
    cdir = _plain_absolute_path(ceremony_dir)
    if not signing_key.is_file() or not home.is_dir() or not cdir.is_dir():
        raise Refuse("the public key, home and ceremony directory must exist.")
    if repo == cdir or repo in cdir.parents or repo == output or repo in output.parents:
        raise Refuse("the values file and ceremony directory must be outside the checkout.")
    package = cdir / ("authorization-package-" + secrets.token_hex(16) + ".json")
    values = {"schema": "cairn-ceremony-values/v1", "checkout": str(repo),
              "signing_key": str(signing_key), "package": str(package), "home": str(home)}
    for tool in ("env", "git", "python", "mktemp", "mkdir", "shasum", "sort", "cat"):
        located = sys.executable if tool == "python" else shutil.which(tool)
        if not located:
            raise Refuse(f"cannot locate executable {tool}.")
        resolved = Path(os.path.realpath(located))
        if not resolved.is_file() or not os.access(resolved, os.X_OK):
            raise Refuse(f"{tool} is not an executable regular file.")
        values[tool] = str(resolved)
    if any(any(ord(c) < 32 or ord(c) == 127 for c in value) or value.rstrip() != value
           or len((key + " " + value).encode()) > 4096 for key, value in values.items()):
        raise Refuse("a value contains a control character, trailing space or overlong line.")
    raw = "".join(f"{key} {value}\n" for key, value in values.items()).encode()
    write_new(output, raw)
    say(f"wrote values {d(str(output))} sha256 {sha(raw)}")
    say(f"fresh package path {d(str(package))}")
    say("The reader checks every path and digest; the launcher validates the file before use.")


def main(argv=None, *, launchctl=launchctl_socket):
    """Promises:

    - Report pin status or carry out the explicitly requested preparation,
      verification, or ceremony action.
    - Require the corresponding reviewed inputs and operator approvals for
      actions that change protected evidence or trusted refs.
    """
    ap = argparse.ArgumentParser(prog="repin", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="verb", required=True)
    st = sub.add_parser("status", help="show what the pins owe; writes nothing")
    st.add_argument("--dropped-from", metavar="FILE", help="the saved text of a "
                    "`_gate_manifest.py verify` run, to sort its dropped test nodes")
    pk = sub.add_parser("package", help="compute the AST pin's transaction and print its "
                        "digest; writes only into --ceremony-dir")
    pk.add_argument("--ceremony-dir", metavar="DIR", help="a folder to keep the transaction in")
    pk.add_argument("--delete-symbol", action="append", default=[], metavar="KEY",
                    help="exact missing baseline symbol for independent review; repeat for each")
    pk.add_argument("--transition", action="store_true",
                    help="prepare from authenticated prior authority during a reviewed transition")
    pk.add_argument("--expected-fingerprint", metavar="SHA256:...",
                    help="independently trusted prior signer; required with --transition")
    pt = sub.add_parser("packet", help="write the packet and the launcher for an ordinary ceremony "
                        "into --ceremony-dir; refuses a ceremony that changes an authority file")
    pt.add_argument("--ceremony-dir", required=True, metavar="DIR", help="a folder that holds neither yet")
    vp = sub.add_parser("prepare-values", help="write fresh reviewable ceremony values")
    vp.add_argument("--output", required=True, metavar="FILE")
    vp.add_argument("--signing-key", required=True, metavar="PUBLIC-KEY")
    vp.add_argument("--home", required=True, metavar="DIR")
    vp.add_argument("--ceremony-dir", required=True, metavar="DIR")
    tp = sub.add_parser("transition-packet", help="prepare a packet using authenticated prior authority")
    tp.add_argument("--ceremony-dir", required=True, metavar="DIR")
    tp.add_argument("--expected-fingerprint", required=True, metavar="SHA256:...")
    ri = sub.add_parser("prepare-reader", help="prepare facts for an independent reader")
    ri.add_argument("--ceremony-dir", required=True, metavar="DIR")
    ri.add_argument("--output", required=True, metavar="FILE")
    ri.add_argument("--expected-fingerprint", required=True, metavar="SHA256:...")
    ri.add_argument("--transition", action="store_true",
                    help="bind the reader inputs to an authenticated prior-authority pin transaction")
    apin = sub.add_parser("apply-reviewed-pin", help="apply a transaction bound by the reader record")
    apin.add_argument("--ceremony-dir", required=True, metavar="DIR")
    apin.add_argument("--transition", action="store_true",
                      help="authenticate the prior authority for a reviewed transition transaction")
    apin.add_argument("--expected-fingerprint", metavar="SHA256:...",
                      help="independently trusted prior signer; required with --transition")
    cp = sub.add_parser("commit-reviewed-pin", help="commit the approved AST write after a separate yes")
    cp.add_argument("--ceremony-dir", required=True, metavar="DIR")
    cp.add_argument("--transition", action="store_true",
                    help="authenticate the prior authority for a reviewed transition transaction")
    cp.add_argument("--expected-fingerprint", metavar="SHA256:...",
                    help="independently trusted prior signer; required with --transition")
    ce = sub.add_parser("ceremony", help="the whole re-anchor: checks, an owed AST pin (then stop), "
                        "the launcher's two stages, verification")
    ce.add_argument("--values", required=True, metavar="FILE", help="your values file")
    ce.add_argument("--ceremony-dir", required=True, metavar="DIR", help="holds the packet and "
                    "launcher, and receives the transaction, stop record and record")
    ce.add_argument("--first-run", action="store_true", help="the anchor does not pin this tool yet")
    ce.add_argument("--check-only", action="store_true",
                    help="for an agent to run first: make the checks the ceremony makes before it "
                    "touches the key, then stop; asks nothing and writes nothing in --ceremony-dir")
    ce.add_argument("--transition", action="store_true",
                    help="run the script-led ceremony for reviewed changed authority")
    ce.add_argument("--expected-fingerprint", metavar="SHA256:...",
                    help="independently trusted prior signer; required with --transition")
    ce.add_argument("--reviewed-commit", metavar="ID", help="with --first-run: the last commit the "
                    "code reviewer read that edited this tool or its tests")
    for parser in (tp, ri, ce):
        parser.add_argument("--layout-evidence-dir", metavar="DIR",
                            help="prepared authenticated-prior layout evidence")
        parser.add_argument("--reviewed-layout-sha256", metavar="SHA256",
                            help="independently reviewed layout evidence digest")
    ce.add_argument("--verifier-report-sha256", metavar="SHA256",
                    help="independently reviewed binding for the key-away collection")
    ce.add_argument("--verifier-dispositions", metavar="FILE",
                    help="existing Maintainer dispositions of exact prior verifier HOLDs")
    pv = sub.add_parser("prepare-verifier", help="prepare signed prior-P verifier and exact candidate evidence")
    pv.add_argument("--trusted-repo", required=True, metavar="REPO")
    pv.add_argument("--prior-anchor", default=ANCHOR_REF, metavar="SHA|REF",
                    help="defaults to the installed gate-anchor ref")
    pv.add_argument("--candidate", default="HEAD", metavar="SHA|REF",
                    help="defaults to the committed HEAD")
    pv.add_argument("--trusted-ref", default=ANCHOR_REF, metavar="REF")
    pv.add_argument("--expected-fingerprint", required=True, metavar="SHA256:...")
    pv.add_argument("--evidence-dir", required=True, metavar="DIR")
    vr = sub.add_parser("verify-candidate", help="run P's full verifier against prepared C and bind dispositions")
    vr.add_argument("--evidence-dir", required=True, metavar="DIR")
    vr.add_argument("--expected-fingerprint", required=True, metavar="SHA256:...")
    vr.add_argument("--dispositions", metavar="FILE", help="human dispositions bound to the exact prior report")
    vr.add_argument("--operator-confirms-key-away", action="store_true",
                    help="operator states that the signing key is away; a second terminal YES is required")
    vr.add_argument("--reviewed-layout-sha256", metavar="SHA256",
                    help="independently reviewed old-to-new layout evidence digest")
    vr.add_argument("--layout-static-only", action="store_true",
                    help="prepare the authenticated layout scan and static report without collection")
    bp = sub.add_parser("baseline-prepare", help="prepare a no-signed-predecessor baseline package")
    bp.add_argument("--candidate", default="HEAD", metavar="SHA|REF")
    bp.add_argument("--approved-roster", required=True, metavar="FILE")
    bp.add_argument("--reader-record", required=True, metavar="FILE")
    bp.add_argument("--output-dir", required=True, metavar="DIR")
    bri = sub.add_parser("baseline-reader-inputs", help="prepare an unreviewed independent reader-record draft")
    bri.add_argument("--candidate", default="HEAD", metavar="SHA|REF")
    bri.add_argument("--approved-roster", required=True, metavar="FILE")
    bri.add_argument("--output", required=True, metavar="FILE")
    bi = sub.add_parser("baseline-install", help="install an independently reviewed forward baseline")
    bi.add_argument("--candidate", default="HEAD", metavar="SHA|REF")
    bi.add_argument("--package-dir", required=True, metavar="DIR")
    bi.add_argument("--approved-roster", required=True, metavar="FILE")
    bi.add_argument("--reader-record", required=True, metavar="FILE")
    bi.add_argument("--signing-key", required=True, metavar="PUBLIC-KEY")
    bi.add_argument("--expected-fingerprint", required=True, metavar="SHA256:...")
    bi.add_argument("--confirm-package-sha256", required=True, metavar="SHA256")
    fp = sub.add_parser("forward-prepare", help="prepare an AST-only correction packet without reading an anchor")
    fp.add_argument("--candidate", default="HEAD", metavar="SHA|REF")
    fp.add_argument("--evidence-dir", required=True, metavar="DIR")
    fr = sub.add_parser("forward-review", help="bind an independent ordinary or Security review")
    fr.add_argument("--evidence-dir", required=True, metavar="DIR")
    fr.add_argument("--role", required=True, choices=("ordinary", "security"))
    fr.add_argument("--reviewer", required=True)
    fr.add_argument("--model", required=True)
    fr.add_argument("--elapsed", required=True)
    fr.add_argument("--tokens", required=True)
    fr.add_argument("--verdict", required=True, choices=("ACCEPT", "REVISE"))
    fr.add_argument("--findings", required=True)
    fr.add_argument("--should-happen", required=True)
    fr.add_argument("--best-alternative", required=True)
    fr.add_argument("--what-would-show-wrong", required=True)
    fr.add_argument("--coverage", required=True)
    fg = sub.add_parser("forward-guide", help="resume Maintainer approval, exact-path commit and baseline handoff")
    fg.add_argument("--evidence-dir", required=True, metavar="DIR")
    args = ap.parse_args(argv)
    args.argv = list(sys.argv[1:] if argv is None else argv)
    if args.verb == "forward-prepare":
        try:
            return (prepare_forward_pin(Path(__file__).resolve().parent.parent,
                                        args.candidate, args.evidence_dir) and 0)
        except (Refuse, OSError, ValueError, KeyError) as exc:
            print(f"\nrepin stopped; no repository authority changed.\n  {exc}", file=sys.stderr)
            return 2
    if args.verb == "forward-review":
        try:
            forward_review(args.evidence_dir, args.role, args.reviewer, args.model, args.elapsed,
                           args.tokens, args.verdict, args.findings, args.should_happen,
                           args.best_alternative, args.what_would_show_wrong, args.coverage)
            return 0
        except (Refuse, OSError, ValueError, KeyError) as exc:
            print(f"\nrepin stopped; no repository authority changed.\n  {exc}", file=sys.stderr)
            return 2
    if args.verb == "forward-guide":
        try:
            forward_guide(Path(__file__).resolve().parent.parent, args.evidence_dir)
            return 0
        except (Refuse, OSError, ValueError, KeyError, RuntimeError) as exc:
            print(f"\nrepin stopped; no ref moved unless the exact-path commit completed.\n  {exc}",
                  file=sys.stderr)
            return 2
    if args.verb in ("baseline-prepare", "baseline-reader-inputs"):
        saved_env = dict(os.environ)
        safe_home = tempfile.mkdtemp(prefix="repin-baseline-home-")
        safe_env = {key: os.environ[key] for key in ("PATH", "TMPDIR", "SYSTEMROOT")
                    if key in os.environ}
        safe_env.update(HOME=safe_home, LC_ALL="C", GIT_TERMINAL_PROMPT="0",
                        GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        try:
            os.environ.clear()
            os.environ.update(safe_env)
            repo = Path(__file__).resolve().parent.parent
            if args.verb == "baseline-prepare":
                baseline_prepare(repo, args.candidate, args.approved_roster,
                                 args.reader_record, args.output_dir)
            else:
                baseline_reader_inputs(repo, args.candidate, args.approved_roster, args.output)
            return 0
        except (Refuse, OSError, ValueError, KeyError) as exc:
            print(f"\nrepin stopped; no authority changed.\n  {exc}", file=sys.stderr)
            return 2
        finally:
            os.environ.clear()
            os.environ.update(saved_env)
            shutil.rmtree(safe_home, ignore_errors=True)
    if args.verb == "baseline-install":
        try:
            baseline_install(Path(__file__).resolve().parent.parent, args.candidate,
                             args.package_dir, args.approved_roster, args.reader_record,
                             args.signing_key, args.expected_fingerprint,
                             args.confirm_package_sha256)
            return 0
        except (Refuse, OSError, ValueError, KeyError, RuntimeError) as exc:
            print(f"\nrepin stopped; no ref moved unless atomic install completed.\n  {exc}",
                  file=sys.stderr)
            return 2
    if args.verb == "prepare-values":
        try:
            prepare_values(Path(__file__).resolve().parent.parent, args.output, args.signing_key,
                           args.home, args.ceremony_dir)
            return 0
        except (Refuse, OSError, ValueError) as exc:
            print(f"\nrepin stopped; no authority changed.\n  {exc}", file=sys.stderr)
            return 2
    if args.verb in ("prepare-verifier", "verify-candidate"):
        try:
            if args.verb == "prepare-verifier":
                _verifier_prepare(args.trusted_repo, args.prior_anchor, args.candidate,
                                  args.trusted_ref, args.expected_fingerprint, args.evidence_dir)
                return 0
            return _verifier_run(args.evidence_dir, args.expected_fingerprint, args.dispositions,
                                 confirm_key_away=args.operator_confirms_key_away,
                                 reviewed_layout=args.reviewed_layout_sha256,
                                 layout_static=args.layout_static_only)
        except (Refuse, OSError, ValueError, KeyError) as exc:
            print(f"\nrepin stopped; no authority changed.\n  {exc}", file=sys.stderr)
            return 2
    tmp = Path(tempfile.mkdtemp(prefix="repin-")).resolve()
    rec, done = [], None
    try:
        repo = Path(__file__).resolve().parent.parent
        layout = getattr(args, "layout_evidence_dir", None)
        if bool(layout) != bool(getattr(args, "reviewed_layout_sha256", None)):
            raise Refuse("layout transition requires both evidence directory and reviewed digest.")
        transition_ceremony = args.verb == "ceremony" and args.transition
        transition_pin = bool(getattr(args, "transition", False) and args.verb in
                              ("package", "prepare-reader", "apply-reviewed-pin", "commit-reviewed-pin"))
        if transition_pin and not getattr(args, "expected_fingerprint", None):
            raise Refuse("--transition requires --expected-fingerprint.")
        if not transition_pin and args.verb in ("package", "apply-reviewed-pin", "commit-reviewed-pin") \
                and getattr(args, "expected_fingerprint", None):
            raise Refuse("--expected-fingerprint is only used with --transition.")
        prior_route = (args.verb in ("transition-packet", "prepare-reader") or transition_pin)
        if transition_pin and layout:
            raise Refuse("same-layout --transition cannot use layout evidence; prepare a same-layout prior-authority transaction.")
        prior_anchor = candidate = None
        if not layout and prior_route:
            prior_anchor, candidate = authenticate_transition(
                repo, tmp, args.expected_fingerprint)
        if args.verb == "ceremony" and args.transition and args.first_run:
            raise Refuse("--transition cannot be combined with --first-run.")
        if args.verb == "ceremony" and args.expected_fingerprint and not args.transition:
            raise Refuse("--expected-fingerprint is only used with --transition.")
        if layout and args.verb == "ceremony" and not transition_ceremony:
            raise Refuse("the reviewed layout uses the existing transition ceremony.")
        if layout:
            ctx = boot_layout(args, tmp)
        else:
            ctx = boot(repo, tmp, prior_authority=prior_route or transition_ceremony,
                       prior_pin=transition_pin,
                       anchor_id=prior_anchor, head_id=candidate,
                       expected_fingerprint=getattr(args, "expected_fingerprint", None))
        ctx["transition_pin"] = transition_pin
        ctx["transition_packet"] = args.verb == "transition-packet"
        check_transition_anchor(ctx)
        if transition_pin and args.verb == "package" and not args.ceremony_dir:
            raise Refuse("transition package preparation requires --ceremony-dir for external evidence.")
        first_screen(ctx)
        if args.verb == "status":
            show_ast(ctx, ast_view(ctx))
            say("  lockfile correction owed: " + ("no" if lockfile_correction(ctx) is None else "yes"))
            manifest_status(ctx, args.dropped_from)
        elif args.verb == "package":
            package(ctx, args.ceremony_dir, reviewed_deletions=args.delete_symbol)
        elif args.verb == "packet":
            build_packet(ctx, args.ceremony_dir)
        elif args.verb == "transition-packet":
            build_packet(ctx, args.ceremony_dir, transition=True)
        elif args.verb == "prepare-reader":
            prepare_reader_inputs(ctx, args.ceremony_dir, args.output)
        elif args.verb == "apply-reviewed-pin":
            apply_reviewed_pin(ctx, args.ceremony_dir)
        elif args.verb == "commit-reviewed-pin":
            commit_reviewed_pin(ctx, args.ceremony_dir)
        elif args.check_only:
            run_ceremony(ctx, args, launchctl, rec)     # writes no record and prints no finish
        else:
            try:
                done = run_ceremony(ctx, args, launchctl, rec)
            finally:
                if Path(args.ceremony_dir).is_dir():
                    finish(ctx, *write_record(args.ceremony_dir, rec), done, rec)
        if args.verb not in ("ceremony", "apply-reviewed-pin", "commit-reviewed-pin"):
            check_head(ctx)
        check_transition_anchor(ctx)
        return 0
    except Refuse as exc:
        print(f"\nrepin stopped; nothing was written.\n  {exc}", file=sys.stderr)
        return 2
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        if Path(str(sys.pycache_prefix)).name.startswith("repin-pyc-"):
            shutil.rmtree(sys.pycache_prefix, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
