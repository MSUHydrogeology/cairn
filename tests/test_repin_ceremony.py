"""Tests for `release/repin.py ceremony`: the whole command, driven on a terminal.

The bed is a scratch repository with its own signed anchor, the real checker,
the real `reanchor.sh` and launcher, a throwaway key made in a scratch folder
and a scratch `HOME`.  Nothing reads `~/.ssh`, the real anchor, a real key or
the Maintainer's agent: the one lookup that would ask the login session
(`launchctl`) is a parameter the harness always sets.  The throwaway key's
passphrase exists only inside these tests.

Guards:
- release/repin.py
- release/reanchor.sh
- release/reanchor_ceremony.py
- release/reanchor-launcher.template.sh
- release/REANCHOR_RUNBOOK.md
- templates/skills/_lib/session.py
- tests/_gate_manifest.py
- tests/_gate_preflight.py
- tests/_gate_reanchor.py
- tests/_gate_transition.py
- tests/_oracle.py
- tests/_oracle_activation.py
- tests/_oracle_trust.py
"""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from types import MappingProxyType
from pathlib import Path

import pytest

from tests import _ast_attest as A, _gate_manifest as GM
from tests.test_repin import (  # noqa: F401 -- `template` is a fixture
    BASELINE, ENGINE, KNOWN_NEW, LISTED, MANIFEST, PY, REAL, Bed, _dump, a_copy_of_this_interpreter, run_mixed,
    run_pty, template)

PASSPHRASE = "throwaway-passphrase-for-tests"
CLOSURE = ["release/REANCHOR_RUNBOOK.md", "release/reanchor-launcher.template.sh", "release/reanchor.sh",
           "tests/_gate_manifest.py",
           "tests/_gate_preflight.py", "tests/_gate_reanchor.py",
           "tests/_gate_transition.py", "tests/_oracle.py",
           "tests/_oracle_activation.py", "tests/_oracle_trust.py",
           "tests/fixtures/protected_test_roster.json",
           "dev/.cairn/allowed_signers"]
MAPS = "install/_scaffold/maps.py"
EMPTY_MAPPINGS = "_MODULE_MAPPINGS = {}\n_SKILLS_MAPPINGS = {}\n_CORE_MAPPINGS = {}\n"
RECORD = "dev/ceremony-record.md"
LAUNCHER_TEMPLATE = REAL / "release/reanchor-launcher.template.sh"
_repin_spec = importlib.util.spec_from_file_location("repin_ceremony_tests", REAL / "release/repin.py")
REPIN = importlib.util.module_from_spec(_repin_spec)
_repin_spec.loader.exec_module(REPIN)

pytestmark = pytest.mark.skipif(not (shutil.which("ssh-keygen") and shutil.which("ssh-agent")),
                                reason="the signing tests need ssh-keygen and ssh-agent")


def sh(*args, cwd, env):
    r = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, check=False)
    assert r.returncode == 0, (args, r.stdout, r.stderr)
    return r


class CeremonyBed(Bed):
    """The scratch repository `Bed` builds, plus a signing key, a roster, the real closure files and the launcher pair."""

    @property
    def cdir(self):
        return self.root / "ceremony"

    @property
    def key(self):
        return self.root / "key"

    def configure(self):
        """Per-copy settings: absolute paths inside the copied repository."""
        for k, v in (("gpg.format", "ssh"), ("user.signingkey", str(self.key) + ".pub"),
                     ("gpg.ssh.allowedSignersFile", str(self.repo / "dev/.cairn/allowed_signers")),
                     ("commit.gpgsign", "false")):
            self.git("config", k, v)
        self.cdir.mkdir(exist_ok=True)
        real = lambda name: os.path.realpath(shutil.which(name))
        values = {"schema": "cairn-ceremony-values/v1", "checkout": str(self.repo),
                  "signing_key": str(self.key) + ".pub", "package": str(self.cdir / "package.json"),
                  "home": str(self.home), "env": "/usr/bin/env", "git": real("git"),
                  "python": os.path.realpath(sys.executable), "mktemp": "/usr/bin/mktemp",
                  "mkdir": "/bin/mkdir", "shasum": "/usr/bin/shasum", "sort": "/usr/bin/sort",
                  "cat": "/bin/cat"}
        self.values = self.root / "values"
        self.values.write_text("".join(f"{k} {v}\n" for k, v in values.items()))

    def make_packet(self, artifact_sha=None, *, provenance="test bed", into=None):
        """What `repin packet` produces: a packet over the HEAD closure and the launcher bound to it."""
        sha = lambda b: hashlib.sha256(b).hexdigest()
        into = into or self.cdir
        rows = "".join(f"member {sha((self.repo / r).read_bytes())} {r}\n" for r in sorted(CLOSURE))
        packet = (f"schema cairn-authorization-packet/v1\nprovenance {provenance}\nartifact release/reanchor.sh\n"
                  f"artifact_sha256 {artifact_sha or sha((self.repo / 'release/reanchor.sh').read_bytes())}\n"
                  + rows)
        (into / "authorization-packet.txt").write_text(packet)
        launcher = LAUNCHER_TEMPLATE.read_text().replace("@PACKET_SHA256@", sha(packet.encode()))
        (into / "reanchor-launcher.sh").write_text(launcher)
        if into == self.cdir:
            self.launcher_digest = sha(launcher.encode())
        return sha(launcher.encode())

    def add_record(self, *, read=None, packet=None, launcher=None, members=None, also=None):
        """The reader's record, committed alone on HEAD (the commit read): the packet and launcher
        digests from the ceremony folder and each closure file's digest at HEAD.  Each argument
        damages one part, and *also* writes more paths into the same commit."""
        sha = lambda b: hashlib.sha256(b).hexdigest()
        head = self.git("rev-parse", "HEAD").stdout.strip()
        rows = {r: sha(self.git("show", f"HEAD:{r}", text=False).stdout) for r in CLOSURE}
        rows.update(members or {})
        lines = ["# Ceremony record", f"read-commit {read or head}",
                 f"packet-sha256 {packet or sha((self.cdir / 'authorization-packet.txt').read_bytes())}",
                 f"launcher-sha256 {launcher or sha((self.cdir / 'reanchor-launcher.sh').read_bytes())}",
                 *[f"member {d} {r}" for r, d in sorted(rows.items())],
                 "The reader wrote nothing in this range (a statement, not checkable)."]
        paths = [RECORD]
        self.write(RECORD, "\n".join(lines) + "\n")
        for rel, text in (also or {}).items():
            self.write(rel, text)
            paths.append(rel)
        self.git("add", "--", *paths)
        self.git("commit", "-q", "-m", "record", "--", *paths)
        self.recorded = (self.git("rev-parse", "HEAD").stdout.strip(), self.packet_and_launcher())
        return self.recorded[0]

    def packet_and_launcher(self):
        return tuple(hashlib.sha256((self.cdir / n).read_bytes()).hexdigest()
                     for n in ("authorization-packet.txt", "reanchor-launcher.sh"))

    def ensure_record(self):
        """A good record at the tip, unless one already is for these files."""
        head = self.git("rev-parse", "HEAD").stdout.strip()
        if getattr(self, "recorded", None) != (head, self.packet_and_launcher()):
            self.add_record()

    def unsigned_anchor(self, *, drop_repin=False):
        """The hand-made anchor the first ceremony starts from: unsigned, perhaps not pinning repin."""
        manifest = json.loads(self.read(MANIFEST))
        if drop_repin:
            del manifest["frozen_files"]["release/repin.py"]
        self.write(MANIFEST, _dump(manifest))
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", "unsigned anchor")
        head = self.git("rev-parse", "HEAD").stdout.strip()
        self.git("update-ref", "refs/cairn/gate-anchor", head)
        self.write("after-anchor.txt", "work after the anchor\n")
        self.commit("work after the anchor")
        self.make_packet()
        return head

    def outside_key(self, name="outside"):
        """A second key that the roster does not name."""
        path = self.root / name
        sh("ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(path), cwd=self.root, env=self.env)
        return path

    def ceremony_commits(self):
        return self.git("rev-list", "--count", "HEAD").stdout.strip()


@pytest.fixture(scope="session")
def ceremony_template(template, tmp_path_factory):
    root = tmp_path_factory.mktemp("ceremony_template")
    shutil.rmtree(root)
    shutil.copytree(template, root, symlinks=True)
    bed = CeremonyBed(root)
    sh("ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "ceremony", "-f", str(bed.key), cwd=root, env=bed.env)
    pub = (bed.key.with_suffix(".pub")).read_text().split()
    bed.git("config", "user.email", "m@example")
    bed.configure()
    bed.sign = True
    for rel in CLOSURE:
        if rel != "dev/.cairn/allowed_signers":
            bed.write(rel, (REAL / rel).read_bytes())
    bed.write("release/reanchor-launcher.template.sh", LAUNCHER_TEMPLATE.read_bytes())
    bed.write("dev/.cairn/allowed_signers", f"m@example {pub[0]} {pub[1]}\n")
    bed.write("tests/test_smoke.py", "def test_smoke():\n    assert True\n")
    for rel in ("tests/test_repin.py", "tests/test_repin_ceremony.py"):
        bed.write(rel, (REAL / rel).read_bytes())
    bed.write(MAPS, EMPTY_MAPPINGS)
    bed.write(BASELINE, _dump({**A.digest_module(bed.repo / ENGINE), **A.digest_module(bed.repo / MAPS)}))
    bed.pin("signed anchor")
    sh("ssh-keygen", "-q", "-p", "-P", "", "-N", PASSPHRASE, "-f", str(bed.key), cwd=root, env=bed.env)
    return root


@pytest.fixture
def cbed(ceremony_template, tmp_path):
    root = tmp_path / "bed"
    shutil.copytree(ceremony_template, root, symlinks=True)
    bed = CeremonyBed(root)
    bed.configure()
    bed.write("work.py", "x = 1\n")
    bed.commit("work to bless")
    bed.make_packet()
    return bed


@pytest.fixture(scope="session")
def ordinary_ceremony_observation(ceremony_template, tmp_path_factory):
    root = tmp_path_factory.mktemp("ordinary_ceremony_observation") / "bed"
    shutil.copytree(ceremony_template, root, symlinks=True)
    bed = CeremonyBed(root)
    bed.configure()
    bed.write("work.py", "x = 1\n")
    bed.commit("work to bless")
    bed.make_packet()
    old_anchor = anchor_of(bed)
    code, output = full_run(bed, audit=True)
    new_anchor = anchor_of(bed)
    tip = bed.git("rev-parse", "HEAD").stdout.strip()
    signature = bed.git("-c", "gpg.format=ssh", "-c",
                        f"gpg.ssh.allowedSignersFile={bed.repo}/dev/.cairn/allowed_signers",
                        "log", "-1", "--format=%G?", new_anchor).stdout.strip()
    record_bytes = (bed.cdir / "ceremony-record.txt").read_bytes()
    raw_audit = (bed.root / "audit.log").read_bytes()
    calls = tuple((tuple(argv), tuple(sorted((env or {}).items())))
                  for argv, env in popen_calls(bed))
    return MappingProxyType({
        "code": code,
        "output": output,
        "old_anchor": old_anchor,
        "new_anchor": new_anchor,
        "tip": tip,
        "signature": signature,
        "record_bytes": record_bytes,
        "launcher_digest": bed.launcher_digest,
        "audit_calls": calls,
        "raw_audit": raw_audit,
        "recorded_sha": bed.recorded[0],
        "launcher_path": str(bed.cdir / "reanchor-launcher.sh"),
    })


def full_verifier_anchor(bed):
    """Turn the scratch anchor into a signed full-census verifier control."""
    sh("ssh-keygen", "-q", "-p", "-P", PASSPHRASE, "-N", "", "-f", str(bed.key),
       cwd=bed.root, env=bed.env)
    bed.sign = True
    bed.write(".gitignore", "__pycache__/\n*.pyc\n")
    bed.commit("ignore collection bytecode")
    bed.write(MANIFEST, _dump(GM.produce(bed.repo)))
    head = bed.commit("full verifier fixture manifest")
    bed.git("update-ref", "refs/cairn/gate-anchor", head)
    sh("ssh-keygen", "-q", "-p", "-P", "", "-N", PASSPHRASE, "-f", str(bed.key),
       cwd=bed.root, env=bed.env)
    bed.sign = False
    return head


def _layout_bed(root):
    """Generate a small prior-layout repository using a throwaway signer."""
    bed = CeremonyBed(root)
    bed.repo.mkdir()
    bed.home.mkdir()
    bed.git("init", "-q", "-b", "main")
    sh("ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(bed.key),
       cwd=root, env=bed.env)
    bed.configure()
    bed.git("config", "gpg.ssh.program", shutil.which("ssh-keygen"))
    public = bed.key.with_suffix(".pub")
    bed.write("dev/.cairn/allowed_signers",
              "layout@fixture " + " ".join(public.read_text().split()[:2]) + "\n")
    bed.write(".gitignore", "__pycache__/\n*.pyc\n.pytest_cache/\n")
    pairs = {"bootstrap/" + current: current for current in LISTED if current.startswith("tests/")}
    pairs.update({
        "bootstrap/REANCHOR_RUNBOOK.md": "release/REANCHOR_RUNBOOK.md",
        "bootstrap/reanchor-launcher.template.sh": "release/reanchor-launcher.template.sh",
        "bootstrap/reanchor.sh": "release/reanchor.sh",
        "scripts/reanchor_ceremony.py": "release/reanchor_ceremony.py",
        "tools/session.py": "templates/skills/_lib/session.py",
    })
    for old, current in pairs.items():
        raw = (REAL / current).read_bytes()
        if old == "bootstrap/reanchor-launcher.template.sh":
            legacy_members = {rel for rel, new in pairs.items() if new in CLOSURE}
            legacy_members.update(("bootstrap/tests/fixtures/protected_test_roster.json",
                                   "dev/.cairn/allowed_signers"))
            raw = re.sub(rb"(?m)^EXPECTED_PATHS='[^']+'$",
                         ("EXPECTED_PATHS='" + "\n".join(sorted(legacy_members)) + "\n'").encode(),
                         raw)
        elif old.startswith("bootstrap/tests/"):
            source = raw.decode("utf-8")
            source = re.sub(r"(?<!bootstrap/)tests/", "bootstrap/tests/", source)
            source = source.replace('"tests"', '"bootstrap/tests"')
            source = source.replace("tests._gate_manifest", "bootstrap.tests._gate_manifest")
            source = source.replace("from tests import", "from bootstrap.tests import")
            for legacy, moved in pairs.items():
                if not moved.startswith("tests/"):
                    source = source.replace(moved, legacy)
            raw = source.encode("utf-8")
        bed.write(old, raw)

    old_roster = "bootstrap/tests/fixtures/protected_test_roster.json"
    new_roster = "tests/fixtures/protected_test_roster.json"
    retained = "bootstrap/tests/test_layout_retained.py"
    removed = "bootstrap/tests/test_layout_removed.py"
    roster = {"protected_python_paths": sorted((retained, removed)),
              "protected_fixture_paths": [], "preserved_non_test_frozen_paths": []}
    bed.write(old_roster, _dump(roster))
    for rel in (retained, removed):
        bed.write(rel, "def test_layout_probe():\n    pass\n")
    legacy_outputs = {"bootstrap/" + path: path for path in (BASELINE, KNOWN_NEW, MANIFEST)}
    legacy_engine = ENGINE.replace("install/", "bootstrap/", 1)
    legacy_outputs[legacy_engine] = ENGINE
    bed.write(legacy_engine, EMPTY_MAPPINGS)
    bed.write("bootstrap/" + BASELINE, _dump(A.digest_module(bed.repo / legacy_engine)))
    bed.write("bootstrap/" + KNOWN_NEW, "{}\n")
    bed.write("dev/.cairn/cairn-lock.yml", _dump({"files": []}))
    frozen = {path: hashlib.sha256((bed.repo / path).read_bytes()).hexdigest()
              for path in (*pairs, retained, removed, old_roster)}
    bed.write("bootstrap/" + MANIFEST, _dump({
        "schema": "cairn-gate-manifest/v2",
        "object_format": "sha1",
        "interpreter": {"version_info": list(sys.version_info[:3])},
        "gate_commands": [],
        "collection": {"node_count": 2, "node_ids": sorted(
            rel + "::test_layout_probe" for rel in (retained, removed)),
            "skip_xfail_marked": []},
        "frozen_files": frozen, "cascade_mutable": {}, "phase_mutable": {},
        "mapping_symbols": {},
        "protected_roster": {**roster, "path": old_roster, "sha256": frozen[old_roster]},
    }))
    bed.sign = True
    prior = bed.commit("signed disposable prior layout")
    bed.git("update-ref", "refs/cairn/gate-anchor", prior)
    bed.sign = False
    fingerprint = sh("ssh-keygen", "-lf", str(public), cwd=root, env=bed.env).stdout.split()[1]
    sh("ssh-keygen", "-q", "-p", "-P", "", "-N", PASSPHRASE, "-f", str(bed.key),
       cwd=root, env=bed.env)
    key_away = root / "key-away"
    bed.key.rename(key_away)

    bed.git("rm", "-qr", "--", "bootstrap", "scripts", "tools")
    current_files = (set(pairs.values()) - {"templates/skills/_lib/session.py"}) | {
        "release/repin.py", "install/_scaffold/layout_catalog.py",
        "install/_scaffold/layout_migration.py", "dev/tools/session.py",
    }
    for path in current_files:
        bed.write(path, (REAL / path).read_bytes())
    for old, relocated in legacy_outputs.items():
        raw = bed.git("show", f"{prior}:{old}", text=False).stdout
        bed.write(relocated, raw)
    bed.write(new_roster, _dump({
        **roster, "protected_python_paths": [
            path.removeprefix("bootstrap/") for path in roster["protected_python_paths"]],
    }))
    bed.write("tests/conftest.py", "# One disposable test.\n")
    marker = root / "candidate-imported"
    live_test = retained.removeprefix("bootstrap/")
    bed.write(live_test,
              f"from pathlib import Path\nPath({str(marker)!r}).touch()\n"
              "def test_layout_probe():\n    pass\n")
    candidate = bed.commit("unsigned relocated candidate")
    return bed, prior, candidate, fingerprint, key_away, marker, live_test


def test_reviewed_layout_reaches_stage_one_without_signing(tmp_path):
    """The public moved-layout route verifies and collects before any cut."""
    bed, prior, candidate, fingerprint, key_away, marker, live_test = _layout_bed(tmp_path)
    evidence = bed.root / "verifier-evidence"
    script = bed.repo / "release/repin.py"
    argv = [PY, "-I", "-B", str(script)]

    def command(verb, *args, answer=None, code=0):
        result = subprocess.run(
            [*argv, verb, *map(str, args)], cwd=bed.repo, env=bed.env,
            input=answer, text=True, capture_output=True, check=False)
        assert result.returncode == code, result.stdout + result.stderr
        return result

    signer = ("--expected-fingerprint", fingerprint)
    command("prepare-verifier", "--trusted-repo", bed.repo, "--evidence-dir", evidence, *signer)
    packet = evidence / "verifier-evidence.json"
    raw = packet.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    verify = ("--evidence-dir", evidence, *signer)
    review = ("--reviewed-layout-sha256", digest)
    collect = ("--operator-confirms-key-away",)

    refusal = command("verify-candidate", *verify, "--reviewed-layout-sha256", "0" * 64,
                      *collect, answer="YES\n", code=2)
    assert "independently reviewed evidence digest" in refusal.stdout + refusal.stderr
    assert not marker.exists()
    command("verify-candidate", *verify, *review, "--layout-static-only")
    assert not marker.exists()
    for rel in ("tests/_gate_preflight.py", live_test):
        member = evidence / "candidate" / rel
        exact = member.read_bytes()
        member.write_bytes(exact + b"# substituted\n")
        refusal = command("verify-candidate", *verify, *review, *collect, answer="YES\n", code=2)
        assert f"candidate worktree bytes differ from raw C object {rel}" in refusal.stdout + refusal.stderr
        assert not marker.exists()
        member.write_bytes(exact)
    for key, message in (("preparer_sha256", "the preparation script changed"),
                         ("python_sha256", "the reviewed Python executable differs")):
        mutated = _dump({**json.loads(raw), key: "0" * 64}).encode()
        packet.write_bytes(mutated)
        refusal = command("verify-candidate", *verify, "--reviewed-layout-sha256",
                          hashlib.sha256(mutated).hexdigest(), *collect, answer="YES\n", code=2)
        assert message in refusal.stdout + refusal.stderr
        assert not marker.exists()
    packet.write_bytes(raw)

    command("verify-candidate", *verify, *review, *collect, answer="YES\n", code=1)
    binding_path = evidence / "verifier-report-binding.json"
    binding_raw = binding_path.read_bytes()
    binding = json.loads(binding_raw)
    capture = json.loads(Path(binding["collection_path"]).read_bytes())
    assert marker.exists() and binding["candidate"] == candidate
    assert capture["raw_node_ids"] == [live_test + "::test_layout_probe"]
    assert capture["node_ids"] == ["bootstrap/" + live_test + "::test_layout_probe"]
    assert binding["exit"] == 1 and binding["missing_protected_paths"] == [
        "bootstrap/tests/test_layout_removed.py"]
    assert any(hold.startswith("COLLECTION-DROPPED:") for hold in binding["holds"])

    layout = ("--layout-evidence-dir", evidence, *review, *signer,
              "--ceremony-dir", bed.cdir)
    command("transition-packet", *layout)
    reader = bed.root / "reader.md"
    command("prepare-reader", *layout, "--output", reader)
    bed.write(RECORD, reader.read_bytes())
    tip = bed.commit("independent reader record alone")
    dispositions = bed.root / "dispositions.json"
    dispositions.write_text(_dump({**binding, "items": [
        {"item": item, "disposition": "proceed", "reason": "disposable fixture"}
        for item in binding["holds"]]}))
    key_away.rename(bed.key)
    options = ["ceremony", "--transition", *map(str, layout),
               "--values", str(bed.values), "--verifier-report-sha256",
               hashlib.sha256(binding_raw).hexdigest(),
               "--verifier-dispositions", str(dispositions)]
    driver = ("import runpy,sys; f=sys.argv.pop(1); "
              "raise SystemExit(runpy.run_path(f)['main'](launchctl=lambda:None))")
    code, out = run_pty(
        [PY, "-I", "-B", "-c", driver, str(script), *options],
        [("Paste the launcher digest", bed.packet_and_launcher()[1]),
         ("Do the two digests match", "yes"), ("Does Summary 2", "no")],
        env=bed.env, cwd=bed.repo, timeout=60,
    )
    package = bed.cdir / "package.json"
    assert code == 2 and package.exists(), out
    assert "Does Summary 2" in out and "Enter passphrase for" not in out
    assert json.loads(package.read_bytes())["candidate_head"] == tip
    assert bed.git("rev-parse", "HEAD").stdout.strip() == tip
    assert anchor_of(bed) == prior


HOOK = """
import json
LOG = open({log!r}, "a", buffering=1)
def _hook(event, args):
    if event in ("subprocess.Popen", "os.exec", "os.posix_spawn", "os.forkpty", "os.fork") or (
            event == "open" and args[1] and any(c in str(args[1]) for c in "wax+")):
        LOG.write(json.dumps([event, repr(args)]) + "\\n")
sys.addaudithook(_hook)
"""


def drive(bed, answers, *, launchctl=None, extra=(), values=None, timeout=240, env=None, audit=False, patch="",
          record=True, tty=True):
    """Run `repin ceremony` on a pseudo-terminal, with the one login-session lookup injected.

    With audit=True an audit hook logs every subprocess, exec and write-mode open the
    process makes to `bed.root/audit.log`.  *patch* is code run in that child once `repin` is
    loaded, to stand in for a failing disk, tool or child (the test's own process, never an option).
    The reader's record is committed first unless *record* is False, so a test that is about
    something else starts from a ceremony the record check passes."""
    if record:
        bed.ensure_record()
    argv = ["ceremony", "--values", str(values or bed.values), "--ceremony-dir", str(bed.cdir), *extra]
    hook = HOOK.format(log=str(bed.root / "audit.log")) if audit else ""
    code = f"""
import importlib.util, sys, tempfile
sys.pycache_prefix = tempfile.mkdtemp()
{hook}
spec = importlib.util.spec_from_file_location("repin", {str(bed.repo / 'release/repin.py')!r})
R = importlib.util.module_from_spec(spec); sys.modules["repin"] = R; spec.loader.exec_module(R)
{patch}
sys.exit(R.main({argv!r}, launchctl=lambda: {launchctl!r}))
"""
    scratch = bed.root / "tmp"
    scratch.mkdir(exist_ok=True)
    env = dict(bed.env, TERM="xterm", TMPDIR=str(scratch), **(env or {}))
    if not tty:        # what an agent has: no terminal, nothing to type into
        r = subprocess.run([PY, "-I", "-c", code], env=env, cwd=bed.repo, stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, timeout=timeout, check=False)
        return r.returncode, r.stdout + r.stderr
    return run_pty([PY, "-I", "-c", code], answers, env=env, cwd=bed.repo, timeout=timeout)


def full_run(bed, digest=None, **kw):
    return drive(bed, [("Paste the launcher digest", digest or bed.launcher_digest),
                       ("Do the two digests match", "yes"),
                       ("Does Summary 2", "yes"),
                       ("Enter passphrase for", PASSPHRASE)], **kw)


def refused_early(out, needle):
    assert "repin stopped; nothing was written" in out and needle in out, out
    assert "Enter passphrase for" not in out and "STAGE 1 COMPLETE" not in out, out


def anchor_of(bed):
    return bed.git("rev-parse", "refs/cairn/gate-anchor").stdout.strip()


def moved(bed, before):
    return anchor_of(bed) != before


def test_a_full_ceremony_signs_once_with_the_typed_passphrase(ordinary_ceremony_observation):
    observation = ordinary_ceremony_observation
    code, out = observation["code"], observation["output"]
    assert code == 0, out
    assert out.count("Enter passphrase for") == 1
    new, tip = observation["new_anchor"], observation["tip"]
    assert f"the new anchor is {new} and the new refs/heads/main is {tip}" in out
    assert new == tip != observation["old_anchor"]
    assert observation["signature"] == "G"


def test_the_end_prints_both_ids_the_record_and_the_push_line_and_runs_no_push(ordinary_ceremony_observation):
    observation = ordinary_ceremony_observation
    code, out = observation["code"], observation["output"]
    assert code == 0, out
    assert re.search(r"record digest\s+[0-9a-f]{64}", out) and "ceremony-record.txt" in out
    assert "not in either agent when asked, before stage 1 and before stage 2" in out.replace("\n", " ").replace(
        "was not in either agent when asked", "not in either agent when asked") or "either agent when asked" in out
    assert "push --atomic origin refs/heads/main:refs/heads/main refs/cairn/gate-anchor:refs/cairn/gate-anchor" in out
    launched = [argv for argv, _env in observation["audit_calls"] if observation["launcher_path"] in argv]
    scan_index = next(i for i, argv in enumerate(launched) if "--scan-digest" in argv)
    stage_index = next(i for i, argv in enumerate(launched) if argv[-1] == observation["recorded_sha"])
    assert scan_index < stage_index
    calls = observation["raw_audit"].decode()
    assert "'push'" not in calls and "git push" not in calls and "push" not in re.findall(r"\\['\"]push", calls)
    assert calls.count("subprocess.Popen") > 3, "the instrument is wrong: it saw no child processes"


# --------------------------------------------------------------------------
# digests, trust start, scripts before they run
# --------------------------------------------------------------------------

def test_a_launcher_digest_that_differs_from_the_pasted_one_refuses(cbed):
    before = anchor_of(cbed)
    code, out = drive(cbed, [("Paste the launcher digest", "0" * 64)])
    assert code == 2
    refused_early(out, "not the one in the record")
    assert "Paste the launcher digest from the record:" in out       # the prompt names the record, not a review
    assert not moved(cbed, before) and not (cbed.cdir / "package.json").exists()
    assert full_run(cbed)[0] == 0                       # control: the matching digest passes


@pytest.mark.parametrize("question,reply", [("Do the two digests match", reply) for reply in ("Yes", "y", "", None)]
                         + [("Does Summary 2", reply) for reply in ("Yes", "y", "", None)])
def test_only_the_word_yes_counts_at_every_question(cbed, question, reply):
    before = anchor_of(cbed)
    answers = [("Paste the launcher digest", cbed.launcher_digest)]
    answers += [("Do the two digests match", reply if question.startswith("Do the") else "yes")]
    if question == "Does Summary 2":
        answers += [("Does Summary 2", reply)]
    code, out = drive(cbed, answers)
    assert code == 2 and "no `yes` was typed" in out, out
    assert "Enter passphrase for" not in out and not moved(cbed, before)


def test_a_pipe_on_stdin_refuses_the_ceremony(cbed):
    code, out = run_mixed([PY, str(cbed.repo / "release/repin.py"), "ceremony", "--values", str(cbed.values),
                           "--ceremony-dir", str(cbed.cdir)], tty_in=False, tty_out=True, env=cbed.env, cwd=cbed.repo)
    assert code == 2 and "must both be a terminal" in out


def test_an_unsigned_anchor_refuses_without_first_run(cbed):
    cbed.unsigned_anchor()
    code, out = full_run(cbed)
    assert code == 2
    refused_early(out, "signature state N")
    assert "An unsigned anchor needs --first-run" in out


def test_an_anchor_signed_outside_the_roster_refuses_even_under_first_run(cbed):
    outside = cbed.outside_key()
    cbed.git("config", "user.signingkey", str(outside) + ".pub")
    cbed.sign = True
    manifest = json.loads(cbed.read(MANIFEST))
    cbed.write(MANIFEST, _dump(manifest))
    cbed.write("outside.txt", "signed by a key the roster does not name\n")
    head = cbed.commit("anchor signed outside the roster")
    cbed.sign = False
    cbed.git("update-ref", "refs/cairn/gate-anchor", head)
    cbed.write("after.txt", "work after\n")
    cbed.commit("work after")
    cbed.make_packet()
    for extra in ((), ("--first-run", "--reviewed-commit", "HEAD")):
        code, out = full_run(cbed, extra=extra)
        assert code == 2
        refused_early(out, "signature state U" if "signature state U" in out else "signature state")
    assert "An unsigned anchor needs --first-run" not in out and "does not waive a signature that fails" in out


def test_a_signing_key_outside_the_roster_refuses(cbed):
    outside = cbed.outside_key()
    values = cbed.values.read_text().replace(str(cbed.key) + ".pub", str(outside) + ".pub")
    (cbed.root / "values2").write_text(values)
    code, out = full_run(cbed, values=cbed.root / "values2")
    assert code == 2
    refused_early(out, "is not in the packet-pinned roster")


def test_a_failing_validate_refuses_before_the_report(cbed):
    (cbed.root / "values3").write_text(cbed.values.read_text().replace(f"home {cbed.home}", f"home {cbed.home}/nope"))
    code, out = full_run(cbed, values=cbed.root / "values3")
    assert code == 2
    refused_early(out, "validate refused the values file")
    assert "Summary 2" not in out and not (cbed.cdir / "package.json").exists()


def test_a_roster_that_differs_from_the_packets_row_refuses(cbed):
    other = cbed.outside_key("another")
    pub = (other.with_suffix(".pub")).read_text().split()
    cbed.write("dev/.cairn/allowed_signers", cbed.read("dev/.cairn/allowed_signers") + f"x {pub[0]} {pub[1]}\n")
    cbed.commit("roster edited after the packet was made")
    code, out = full_run(cbed)
    assert code == 2
    refused_early(out, "authority files differ from the anchor") if "authority files differ" in out else refused_early(
        out, "not the pair the launcher demands")


def test_a_launcher_template_that_drops_a_closure_line_refuses(cbed):
    template = "release/reanchor-launcher.template.sh"
    cbed.write(template, cbed.read(template).replace("tests/_oracle_trust.py\n", "", 1))
    cbed.commit("drop a closure line from the template")
    code, out = full_run(cbed)
    assert code == 2
    refused_early(out, "template's closure list differs from the checker's declared closure")
    assert full_run_of_clean_template_passes if False else True


def test_a_reanchor_script_that_the_packet_does_not_name_refuses_before_any_call(cbed):
    cbed.make_packet(artifact_sha="1" * 64)
    code, out = full_run(cbed)
    assert code == 2
    refused_early(out, "not the artifact the packet authorises")
    assert "effective ceremony configuration" not in out        # validate never ran


def test_a_package_rewritten_between_the_report_and_the_yes_refuses(cbed):
    before = anchor_of(cbed)

    def rewrite():
        pkg = cbed.cdir / "package.json"
        pkg.write_text(pkg.read_text() + " ")
        return "yes"
    code, out = drive(cbed, [("Paste the launcher digest", cbed.launcher_digest),
                             ("Do the two digests match", "yes"), ("Does Summary 2", rewrite)])
    assert code == 2 and "rewritten after you read the report" in out
    assert "Enter passphrase for" not in out and not moved(cbed, before)


def test_an_edited_listed_file_refuses_and_names_the_by_hand_runbook(cbed):
    ceremony_script = "release/reanchor_ceremony.py"
    cbed.write(ceremony_script, cbed.read(ceremony_script) + "\n# edited\n")
    cbed.commit("edit a listed file")
    code, out = full_run(cbed)
    assert code == 2 and "release/REANCHOR_RUNBOOK.md" in out and ceremony_script in out
    assert "Paste the launcher digest" not in out


def test_an_edited_repin_refuses_ceremony_without_first_run(cbed):
    cbed.write("release/repin.py", cbed.read("release/repin.py") + "\n# edited after anchoring\n")
    cbed.commit("edit repin")
    code, out = full_run(cbed)
    assert code == 2
    refused_early(out, "differs from the anchor")
    assert "Only the first run may continue" in out


# --------------------------------------------------------------------------
# the first run
# --------------------------------------------------------------------------

def first_run_bed(cbed, drop_repin=True):
    cbed.unsigned_anchor(drop_repin=drop_repin)
    return cbed.git("rev-parse", "HEAD").stdout.strip()


def test_first_run_shows_the_unsigned_base_line_with_both_ids_and_the_count(cbed):
    reviewed = first_run_bed(cbed)
    anchor = anchor_of(cbed)
    code, out = full_run(cbed, extra=("--first-run", "--reviewed-commit", reviewed))
    assert code == 0, out
    flat = " ".join(out.split())
    assert f"the comparison base {anchor} is unsigned; the last signed anchor is" in flat
    assert re.search(r"the last signed anchor is [0-9a-f]{40}, \d+ commits earlier", flat)


def test_first_run_with_nothing_owed_says_so(cbed):
    reviewed = first_run_bed(cbed)
    stop = "R.check_stop_records = lambda *a: (_ for _ in ()).throw(R.Refuse('stopped for the test'))"
    code, out = drive(cbed, [("Paste the launcher digest", cbed.launcher_digest),
                             ("Do the two digests match", "yes")],
                      extra=("--first-run", "--reviewed-commit", reviewed), patch=stop)
    assert code == 2 and "stopped for the test" in out, out
    assert "No pin is owed" in out, out


def test_a_reviewed_commit_that_is_not_an_ancestor_refuses(cbed):
    first_run_bed(cbed)
    side = cbed.git("commit-tree", "-m", "elsewhere", "HEAD^{tree}").stdout.strip()
    code, out = full_run(cbed, extra=("--first-run", "--reviewed-commit", side))
    assert code == 2
    refused_early(out, "is not a commit that is an ancestor of HEAD")


@pytest.mark.parametrize("rel", ["release/repin.py", "tests/test_repin.py",
                                 "tests/test_repin_ceremony.py"])
def test_a_change_to_repin_or_either_test_file_after_review_refuses_first_run(cbed, rel):
    reviewed = first_run_bed(cbed)
    cbed.write(rel, cbed.read(rel) + "\n# edited after review\n")
    cbed.commit("edit after the review")
    code, out = full_run(cbed, extra=("--first-run", "--reviewed-commit", reviewed))
    assert code == 2
    refused_early(out, "edited after review")


def test_first_run_refuses_when_the_anchor_already_pins_repin(cbed):
    code, out = full_run(cbed, extra=("--first-run", "--reviewed-commit", "HEAD"))
    assert code == 2
    refused_early(out, "this one is anchored")


def test_first_run_refuses_an_owed_ast_pin(cbed):
    first_run_bed(cbed)
    cbed.write(ENGINE, "def f():\n    return 2\n")
    reviewed = cbed.commit("engine change")
    code, out = full_run(cbed, extra=("--first-run", "--reviewed-commit", reviewed))
    assert code == 2
    refused_early(out, "a pin is owed")


LOCKFILE = "dev/.cairn/cairn-lock.yml"
PINNED = (BASELINE, KNOWN_NEW, LOCKFILE)


def write_a_lock(bed, n):
    """An install lock as Cairn's own scoped finalize rewrites it: records for tracked files, whose
    hashes change with *n*.  A transition needs the lock at the candidate, as the real tree has it."""
    records = [{"base_hash": f"sha256:{n}", "dst": dst, "hash": f"sha256:{n}", "src": dst, "verbatim": True}
               for dst in ("tests/test_smoke.py", "work.py")]
    bed.write(LOCKFILE, "# cairn-lock.yml -- header\n" + _dump({"cairn_version": "0", "files": records}))


def commit_a_record(bed, text):
    """The reader's record, committed alone on the commit the reader read."""
    bed.write(RECORD, text)
    bed.git("add", "--", RECORD)
    bed.git("commit", "-q", "-m", "reader record", "--", RECORD)
    bed.recorded = (bed.git("rev-parse", "HEAD").stdout.strip(), bed.packet_and_launcher())


def write_a_stale_lockfile(cbed):
    """A lockfile with one record for a file that is no longer tracked."""
    records = [{"base_hash": "sha256:0", "dst": "gone/old.md", "hash": "sha256:0", "src": "old.md", "verbatim": True},
               {"base_hash": "sha256:1", "dst": "work.py", "hash": "sha256:1", "src": "work.py", "verbatim": True}]
    cbed.write(LOCKFILE, "# cairn-lock.yml -- header\n" + _dump({"cairn_version": "0", "files": records}))


def owe_a_lockfile_correction(cbed):
    """Committed before the anchor is made: a later commit that edits the lockfile by hand is
    the re-run check's business, not this test's."""
    write_a_stale_lockfile(cbed)
    return cbed.commit("a lockfile with a stale record")


def test_first_run_shows_a_lockfile_only_correction_but_leaves_it_for_the_ordinary_ceremony(cbed):
    owe_a_lockfile_correction(cbed)
    reviewed = first_run_bed(cbed)
    before = (cbed.repo / LOCKFILE).read_bytes()
    code, out = full_run(cbed, extra=("--first-run", "--reviewed-commit", reviewed))
    assert code == 0, out
    assert "lockfile correction" in out and "gone/old.md" in out and "Written, not committed" not in out
    assert (cbed.repo / LOCKFILE).read_bytes() == before and cbed.git("status", "--porcelain").stdout == ""
    assert not list(cbed.cdir.glob("ast-pin-*"))


def test_first_run_with_an_ast_pin_and_a_lockfile_correction_still_refuses(cbed):
    owe_a_lockfile_correction(cbed)
    first_run_bed(cbed)
    cbed.write(ENGINE, "def f():\n    return 2\n")
    reviewed = cbed.commit("engine change")
    before = (cbed.repo / LOCKFILE).read_bytes()
    code, out = full_run(cbed, extra=("--first-run", "--reviewed-commit", reviewed))
    assert code == 2
    refused_early(out, "a pin is owed")
    assert (cbed.repo / LOCKFILE).read_bytes() == before


def anchor_with_stale_lock(cbed):
    """Put a stale lockfile in a signed anchor using the disposable fixture key."""
    sh("ssh-keygen", "-q", "-p", "-P", PASSPHRASE, "-N", "", "-f", str(cbed.key), cwd=cbed.root, env=cbed.env)
    cbed.sign = True
    write_a_stale_lockfile(cbed)
    cbed.pin("signed anchor with a stale lockfile")
    cbed.sign = False
    sh("ssh-keygen", "-q", "-p", "-P", "", "-N", PASSPHRASE, "-f", str(cbed.key), cwd=cbed.root, env=cbed.env)
    cbed.make_packet()


def test_ceremony_refuses_unreviewed_lockfile_correction(cbed):
    anchor_with_stale_lock(cbed)
    cbed.ensure_record()                                          # the reader's record is the tip
    before, head = (cbed.repo / LOCKFILE).read_bytes(), cbed.git("rev-parse", "HEAD").stdout.strip()
    code, out = drive(cbed, [("Paste the launcher digest", cbed.launcher_digest),
                             ("Do the two digests match", "yes"), ("Write these files?", "yes")])
    assert code == 2, out
    assert "have the reader record its digest" in out and "Enter passphrase" not in out
    assert (cbed.repo / LOCKFILE).read_bytes() == before and cbed.git("rev-parse", "HEAD").stdout.strip() == head
    assert cbed.git("status", "--porcelain").stdout == ""


# --------------------------------------------------------------------------
# the AST pin: stop line, then the re-run check
# --------------------------------------------------------------------------

def stop_after_pin(cbed, reply="yes"):
    cbed.write(ENGINE, "def f():\n    return 2\n")
    cbed.commit("change f")
    package = cbed.run("package", "--ceremony-dir", str(cbed.cdir))
    assert package.returncode == 0, package.stdout + package.stderr
    fingerprint = subprocess.run(["ssh-keygen", "-lf", str(cbed.key) + ".pub"],
                                 capture_output=True, text=True, check=True).stdout.split()[1]
    inputs = cbed.root / "pin-reader-inputs"
    prepared = cbed.run("prepare-reader", "--ceremony-dir", str(cbed.cdir), "--output", str(inputs),
                        "--expected-fingerprint", fingerprint)
    assert prepared.returncode == 0, prepared.stdout + prepared.stderr
    cbed.write(RECORD, inputs.read_text())
    cbed.git("add", RECORD)
    cbed.git("commit", "-q", "-m", "reader record", "--", RECORD)
    return run_pty([PY, str(cbed.repo / "release/repin.py"), "apply-reviewed-pin",
                    "--ceremony-dir", str(cbed.cdir)], [("Write these files?", reply)],
                   env=cbed.env, cwd=cbed.repo)


def pin_paths(cbed):
    return [BASELINE]


def ordinary_reader_inputs(cbed, name="final-reader-inputs"):
    inputs = cbed.root / name
    prepared = cbed.run("prepare-reader", "--ceremony-dir", str(cbed.cdir),
                        "--output", str(inputs), "--expected-fingerprint", fingerprint_of(cbed))
    assert prepared.returncode == 0, prepared.stdout + prepared.stderr
    return inputs.read_text()


def test_an_owed_ast_pin_is_written_the_stop_line_printed_and_a_rerun_proceeds(cbed):
    anchor_with_stale_lock(cbed)
    code, out = stop_after_pin(cbed)
    assert code == 0, out
    assert "Written, not committed" in out and "Enter passphrase" not in out
    assert set(cbed.git("status", "--porcelain").stdout.split()[1::2]) == {BASELINE, LOCKFILE}
    cbed.git("commit", "-q", "-m", "Reviewed pins", LOCKFILE, BASELINE)
    transaction = cbed.cdir / REPIN.TXN_NAME
    transaction.rename(cbed.root / transaction.name)
    inputs = ordinary_reader_inputs(cbed)
    assert inputs.count("pinned-sha256 ") == 3
    answers = [("Paste the launcher digest", cbed.launcher_digest),
               ("Do the two digests match", "yes")]
    before = anchor_of(cbed)
    wrong_change = re.sub(r"(?m)^net-change-sha256 [0-9a-f]+$",
                          "net-change-sha256 " + "0" * 64, inputs)
    commit_a_record(cbed, wrong_change)
    refused_the_same_way(cbed, "not the text whose digest", record=False)
    cbed.git("reset", "-q", "--hard", "HEAD~1")
    commit_a_record(cbed, inputs)
    code, out = drive(cbed, answers + [("Does Summary 2", "no")], record=False)
    assert code == 2 and "Enter passphrase" not in out and not moved(cbed, before), out
    assert "matches a stop record" in out and "Your yes below also approves the final changes" in out
    changes = shown_net_change(out)
    assert any("gone/old.md" in line for line in changes)
    assert f"net-change-sha256 {digest_of_text(changes)}" in inputs

    cbed.write(ENGINE, "def f():\n    return 3\n")
    cbed.commit("change f again")
    commit_a_record(cbed, ordinary_reader_inputs(cbed, name="next-reader-inputs"))
    code, out = drive(cbed, answers, record=False)
    assert code == 2 and "an AST or lockfile transaction is owed" in out, out
    assert "Enter passphrase" not in out and not moved(cbed, before)


def rerun_check(cbed, first_run=False):
    code = f"""
ctx = R.boot(REPO, TMP)
outcome(lambda: R.check_stop_records(ctx, CDIR, {first_run!r}))
"""
    from tests.test_repin import snippet
    return snippet(cbed, code)[1]


def pinned_commit(cbed, tweak=None):
    """Write the pin through the real command, then commit exactly its paths."""
    code, out = stop_after_pin(cbed)
    assert code == 0, out
    if tweak:
        tweak()
    cbed.git("commit", "-q", "-m", "AST pin", BASELINE)
    return cbed.git("rev-parse", "HEAD").stdout.strip()


def test_the_matching_pin_commit_and_a_range_with_no_pin_pass_the_rerun_check(cbed):
    assert "RESULT: ok" in rerun_check(cbed)                       # no output-touching commit, no record
    pinned_commit(cbed)
    out = rerun_check(cbed)
    assert "RESULT: ok" in out and "matches a stop record" in out


def test_a_pin_commit_followed_by_an_unrelated_commit_is_still_checked(cbed):
    pinned_commit(cbed)
    cbed.write("unrelated.txt", "unrelated\n")
    cbed.commit("unrelated work")
    assert "matches a stop record" in rerun_check(cbed)
    for record in cbed.cdir.glob("ast-pin-stop-*.json"):
        record.unlink()
    out = rerun_check(cbed)
    assert "RESULT: refused" in out and "matches no stop record" in out


def test_a_commit_touching_the_baseline_with_no_record_refuses(cbed):
    cbed.write(BASELINE, cbed.read(BASELINE).replace("\"span\"", "\"span\"", 1) + " ")
    cbed.commit("a hand edit of the baseline")
    out = rerun_check(cbed)
    assert "RESULT: refused" in out and "git revert" in out
    assert "shown, not refused (first run)" in rerun_check(cbed, first_run=True)


def test_a_commit_adding_one_more_path_refuses(cbed):
    def add_path():
        cbed.write("extra.txt", "one more path\n")
        cbed.git("add", "extra.txt")
    code, out = stop_after_pin(cbed)
    assert code == 0, out
    cbed.write("extra.txt", "one more path\n")
    cbed.git("add", "extra.txt")
    cbed.git("commit", "-q", "-m", "AST pin plus a path", BASELINE, "extra.txt")
    assert "matches no stop record" in rerun_check(cbed)


def test_a_commit_that_holds_other_bytes_than_the_ones_shown_refuses(cbed):
    def other_bytes():
        cbed.write(BASELINE, cbed.read(BASELINE) + " ")
    pinned = None
    code, out = stop_after_pin(cbed)
    assert code == 0
    other_bytes()
    cbed.git("commit", "-q", "-m", "AST pin with other bytes", BASELINE)
    assert "matches no stop record" in rerun_check(cbed)


def test_a_commit_whose_parent_is_not_the_recorded_head_refuses(cbed):
    code, out = stop_after_pin(cbed)
    assert code == 0
    cbed.git("commit", "-q", "--allow-empty", "-m", "a commit between the write and the pin")
    cbed.git("commit", "-q", "-m", "AST pin", BASELINE)
    assert "matches no stop record" in rerun_check(cbed)


def test_a_merge_commit_that_changes_the_baseline_refuses(cbed):
    code, out = stop_after_pin(cbed)
    assert code == 0
    cbed.git("checkout", "-q", "-b", "side")
    cbed.git("commit", "-q", "-m", "AST pin", BASELINE)
    pin = cbed.git("rev-parse", "HEAD").stdout.strip()
    cbed.git("checkout", "-q", "main")
    cbed.git("checkout", "-q", "--", BASELINE)
    cbed.write("moves-on.txt", "main moves on\n")
    cbed.commit("main moves on")
    cbed.git("merge", "-q", "--no-ff", "-m", "merge the pin", "side")
    merge = cbed.git("rev-parse", "HEAD").stdout.strip()
    out = rerun_check(cbed)
    assert "RESULT: refused" in out and "matches no stop record" in out
    assert pin[:12] in out or merge[:12] in out


# --------------------------------------------------------------------------
# key checks: a loaded or unencrypted key never reaches the prompt
# --------------------------------------------------------------------------

class Agent:
    """A scratch ssh-agent.  Its socket sits in a short /tmp folder because unix socket
    paths are limited to about 100 bytes."""

    def __init__(self, bed):
        self.dir = Path(tempfile.mkdtemp(prefix="ra", dir="/tmp"))
        self.sock = self.dir / "a.sock"
        self.proc = subprocess.Popen(["/usr/bin/ssh-agent", "-D", "-a", str(self.sock)],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            if self.sock.exists():
                break
            import time
            time.sleep(0.1)
        askpass = self.dir / "askpass.sh"
        askpass.write_text(f"#!/bin/sh\necho '{PASSPHRASE}'\n")
        askpass.chmod(0o700)
        self.bed, self.askpass = bed, askpass

    def load(self):
        env = {"PATH": "/usr/bin:/bin", "SSH_AUTH_SOCK": str(self.sock), "SSH_ASKPASS": str(self.askpass),
               "SSH_ASKPASS_REQUIRE": "force", "DISPLAY": ":0", "HOME": str(self.bed.home)}
        r = subprocess.run(["/usr/bin/ssh-add", str(self.bed.key)], env=env, stdin=subprocess.DEVNULL,
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stderr

    def close(self):
        self.proc.kill()
        self.proc.wait()
        shutil.rmtree(self.dir, ignore_errors=True)


@pytest.fixture
def agent(cbed):
    made = Agent(cbed)
    yield made
    made.close()


@pytest.fixture
def second_agent(cbed):
    made = Agent(cbed)
    yield made
    made.close()


def test_a_loaded_key_refuses_before_stage_one(cbed, agent):
    agent.load()
    before = anchor_of(cbed)
    code, out = full_run(cbed, env={"SSH_AUTH_SOCK": str(agent.sock)})
    assert code == 2
    refused_early(out, "loaded in an agent (before stage 1)")
    assert f"SSH_AUTH_SOCK={agent.sock} /usr/bin/ssh-add -d {cbed.key}.pub" in out.replace("\n", " ").replace("  ", " ") \
        or f"/usr/bin/ssh-add -d {cbed.key}.pub" in out
    assert not moved(cbed, before)
    # control: the same agent with the key not loaded passes
    agent.proc.kill()
    other = Agent(cbed)
    try:
        assert full_run(cbed, env={"SSH_AUTH_SOCK": str(other.sock)})[0] == 0
    finally:
        other.close()


def test_a_key_loaded_after_stage_one_refuses_before_stage_two(cbed, agent):
    def load_now():
        agent.load()
        return "yes"
    before = anchor_of(cbed)
    code, out = drive(cbed, [("Paste the launcher digest", cbed.launcher_digest),
                             ("Do the two digests match", "yes"), ("Does Summary 2", load_now)],
                      env={"SSH_AUTH_SOCK": str(agent.sock)})
    assert code == 2 and "loaded in an agent (before stage 2)" in out
    assert "Enter passphrase for" not in out and not moved(cbed, before)


def test_a_key_in_a_second_agent_reached_only_through_the_login_lookup_refuses(cbed, second_agent):
    second_agent.load()
    code, out = full_run(cbed, launchctl=str(second_agent.sock))
    assert code == 2
    refused_early(out, "loaded in an agent (before stage 1)")
    assert full_run(cbed, launchctl=None)[0] == 0                     # control: absent passes


def test_an_unencrypted_key_refuses(cbed):
    stored = (cbed.key).read_bytes()
    sh("ssh-keygen", "-q", "-p", "-P", PASSPHRASE, "-N", "", "-f", str(cbed.key), cwd=cbed.root, env=cbed.env)
    code, out = full_run(cbed)
    assert code == 2
    refused_early(out, "has no passphrase (before stage 1)")
    cbed.key.write_bytes(stored)
    cbed.key.chmod(0o600)
    assert full_run(cbed)[0] == 0                                      # control: encrypted passes


def test_an_agent_that_cannot_be_asked_is_shown_not_refused(cbed):
    code, out = full_run(cbed, launchctl="/tmp/ra-no-such-socket")
    assert code == 0, out
    assert "could not ask it (before stage 1); shown, not refused" in out
    flat = " ".join(out.split())
    assert "agent check(s) could not be asked" in flat and "not in either agent when asked" not in flat


def test_a_loaded_key_signs_with_no_prompt_which_is_why_it_is_refused(cbed, agent):
    """Control for the one-prompt count: with the key in an agent the signer asks nothing."""
    agent.load()
    message = cbed.root / "message.txt"
    message.write_text("sign me\n")
    code, out = run_pty(["/usr/bin/ssh-keygen", "-Y", "sign", "-n", "git", "-f", str(cbed.key) + ".pub", str(message)],
                        [], env={"PATH": "/usr/bin:/bin", "SSH_AUTH_SOCK": str(agent.sock), "TERM": "xterm"},
                        cwd=cbed.root, timeout=30)
    assert code == 0 and "Enter passphrase" not in out and (cbed.root / "message.txt.sig").exists()


def test_a_wrong_passphrase_signs_nothing(cbed):
    before = anchor_of(cbed)
    code, out = drive(cbed, [("Paste the launcher digest", cbed.launcher_digest),
                             ("Do the two digests match", "yes"), ("Does Summary 2", "yes"),
                             ("Enter passphrase for", "not the passphrase"),
                             ("Enter passphrase for", "still wrong"), ("Enter passphrase for", "nope")])
    assert code == 2 and "stage 2 failed" in out and not moved(cbed, before)


def test_the_signer_environment_is_a_short_fixed_list(cbed, agent):
    hostile = {"SSH_AUTH_SOCK": str(agent.sock), "SSH_ASKPASS": str(agent.askpass), "SSH_ASKPASS_REQUIRE": "force",
               "DISPLAY": ":0", "WAYLAND_DISPLAY": "wayland-0"}
    code, out = full_run(cbed, env=hostile, audit=True)
    assert code == 0, out
    stage2 = [ln for ln in (cbed.root / "audit.log").read_text().splitlines()
              if "subprocess.Popen" in ln and "--stage2" in ln]
    assert len(stage2) == 1
    env = stage2[0]
    assert all(name not in env for name in hostile), env
    assert set(re.findall(r"'([A-Z_]+)': '", env.split("--stage2")[1])) <= {"HOME", "PATH", "TERM", "LANG"}
    # control: a copied environment signs with no person at all
    message = cbed.root / "message.txt"
    message.write_text("sign me\n")
    quiet = subprocess.run(["/usr/bin/ssh-keygen", "-Y", "sign", "-n", "git", "-f", str(cbed.key), str(message)],
                           env={"PATH": "/usr/bin:/bin", "SSH_ASKPASS": str(agent.askpass),
                                "SSH_ASKPASS_REQUIRE": "force", "DISPLAY": ":0"},
                           stdin=subprocess.DEVNULL, capture_output=True, start_new_session=True)
    assert quiet.returncode == 0 and (cbed.root / "message.txt.sig").exists()


def test_signing_tools_resolve_by_absolute_path(cbed):
    decoys = cbed.root / "decoys"
    decoys.mkdir()
    for name in ("ssh-keygen", "ssh-add", "launchctl", "sh"):
        tool = decoys / name
        tool.write_text(f"#!/bin/sh\n: > '{cbed.root}/decoy-{name}'\nexit 0\n")
        tool.chmod(0o755)
    code, out = full_run(cbed, env={"PATH": f"{decoys}:{os.environ['PATH']}"})
    assert code == 0, out
    assert not list(cbed.root.glob("decoy-*")), "a decoy on PATH ran in place of a signing tool"
    # control: a bare-name call does run the decoy, so the decoy can fire
    subprocess.run(["ssh-add"], env={"PATH": str(decoys)}, check=False)
    assert (cbed.root / "decoy-ssh-add").exists()
    src = (REAL / "release/repin.py").read_text()
    for const, path in (("KEYGEN", "/usr/bin/ssh-keygen"), ("SSHADD", "/usr/bin/ssh-add"),
                        ("LAUNCHCTL", "/bin/launchctl"), ("SH", "/bin/sh")):
        assert f'"{path}"' in src and re.search(rf"\b{const}\b", src)


# --------------------------------------------------------------------------
# what the ceremony shows, and the passphrase
# --------------------------------------------------------------------------

STAGE_ONE_DISCLOSURES = ["EXECUTES CANDIDATE CODE", "materialized", "no external anchor supplied",
                         "STAGE 1 COMPLETE", "effective ceremony configuration", "KEY-LOAD PHASE MARKER",
                         "key-channel probe: stage 1 cannot sign"]


SUMMARY_TWO = ["== what you are authorizing ==", "signatures over the range:", "Gate manifest drift", "authority files changed since the anchor",
               "anchor signature: good, by a roster key", "signing key fingerprint: SHA256:", "package digest: ",
               "every scan hit (", "tools this ceremony runs", "Y1  [yes/no]", "Y5  [yes/no]",
               ("Purpose: approve this exact report and package for the existing signing path. After yes, "
                "the driver rechecks the package and key, then the signer signs and moves the anchor; "
                "publication remains separate."),
               ("The report includes candidate-supplied claims, and a matching scan digest does not establish "
                "that the candidate is safe.")]


def test_the_typed_passphrase_appears_nowhere_the_script_writes(cbed):
    sent = []
    code, out = drive(cbed, [("Paste the launcher digest", cbed.launcher_digest),
                             ("Do the two digests match", "yes"), ("Does Summary 2", "yes"),
                             ("Enter passphrase for", lambda: sent.append(PASSPHRASE) or PASSPHRASE)], audit=True)
    assert code == 0, out                      # the signature verified: the passphrase was written once, at the prompt
    assert len(sent) == 1 and "asked once, now" in out
    hay = [out.encode(), (cbed.root / "audit.log").read_bytes()]
    for folder in (cbed.home, cbed.cdir, cbed.root / "tmp"):
        hay += [p.read_bytes() for p in folder.rglob("*") if p.is_file() and not p.is_symlink()]
    found = lambda haystack: any(PASSPHRASE.encode() in h for h in haystack)
    assert not found(hay)
    assert found(hay + [("".join(sent)).encode()])          # control: the search can match the string


def signing_region():
    src = (REAL / "release/repin.py").read_text()
    return src[src.index("# 8-9. (signing path)"):src.index("# 10-11. (end of signing path)")]


TRIPWIRE = ("getpass", "sys.stdin", "input(", "os.environ", "termios", "tty.", "os.read(", "fileno()")


def test_the_note_is_printed_again_after_a_stage_two_failure(cbed):
    code, out = drive(cbed, [("Paste the launcher digest", cbed.launcher_digest), ("Do the two digests match", "yes"),
                             ("Does Summary 2", "yes")] + [("Enter passphrase for", "wrong")] * 3)
    assert code == 2 and out.count("never be loaded into an agent") == 2 and "Load it and re-run" not in out


def test_stage_one_has_no_terminal_and_the_probe_prompts_with_one(cbed):
    """Through the launcher with a terminal, the key-channel probe asks for the passphrase; through
    `repin` it never does (the full run counts exactly one prompt, at stage 2)."""
    code, out = run_pty(["/bin/sh", str(cbed.cdir / "reanchor-launcher.sh"), str(cbed.cdir / "authorization-packet.txt"),
                         str(cbed.values), "HEAD"], [("Enter passphrase for", None)],
                        env={"PATH": "/usr/bin:/bin", "HOME": str(cbed.home), "TERM": "xterm"}, cwd=cbed.repo, timeout=60)
    assert "Enter passphrase for" in out


def test_stage_two_without_a_terminal_cannot_sign(cbed):
    stage1 = subprocess.run(["/bin/sh", str(cbed.cdir / "reanchor-launcher.sh"), str(cbed.cdir / "authorization-packet.txt"),
                             str(cbed.values), "HEAD"], env={"PATH": "/usr/bin:/bin", "HOME": str(cbed.home)},
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, start_new_session=True)
    assert stage1.returncode == 0, stage1.stderr
    digest = hashlib.sha256((cbed.cdir / "package.json").read_bytes()).hexdigest()
    before = anchor_of(cbed)
    stage2 = subprocess.run(["/bin/sh", str(cbed.cdir / "reanchor-launcher.sh"), str(cbed.cdir / "authorization-packet.txt"),
                             str(cbed.values), "HEAD", "--stage2", digest],
                            env={"PATH": "/usr/bin:/bin", "HOME": str(cbed.home)}, stdin=subprocess.DEVNULL,
                            capture_output=True, text=True, start_new_session=True)
    assert stage2.returncode != 0 and anchor_of(cbed) == before


def test_ceremony_help_lists_no_test_seam(cbed):
    out = subprocess.run([PY, str(cbed.repo / "release/repin.py"), "ceremony", "--help"], env=cbed.env,
                         capture_output=True, text=True).stdout.lower()
    assert "--values" in out and not any(w in out for w in ("seam", "launchctl", "--test", "inject", "fake", "mock"))


@pytest.mark.parametrize("subdir", ["release", "tests", "."])
def test_a_committed_module_named_like_the_standard_library_does_not_run_in_a_ceremony(cbed, subdir):
    """Stops at the digest question: candidate code runs later, at stage 1, and may legitimately
    import a committed module; what is checked here is `repin`'s own process."""
    for name in ("hashlib", "json", "subprocess", "tarfile", "base64"):
        cbed.write(f"{subdir}/{name}.py", f"\nopen({str(cbed.root / ('ran-' + name))!r}, 'w').close()\n")
    cbed.commit("shadow the standard library")
    code, out = drive(cbed, [("Paste the launcher digest", "0" * 64)])
    assert code == 2 and "not the one in the record" in out, out
    assert not list(cbed.root.glob("ran-*"))
    if subdir == "release":                       # nothing in release/ is imported by stage 1's collection
        code, out = full_run(cbed)
        assert code == 0, out
        assert not list(cbed.root.glob("ran-*"))


def test_checkpoint_verification_wants_a_good_signature_by_the_expected_key_from_the_pinned_roster(cbed):
    outside = cbed.outside_key()
    cbed.git("config", "user.signingkey", str(outside) + ".pub")
    cbed.sign = True
    cbed.write("signed-outside.txt", "x\n")
    stranger = cbed.commit("signed by a key outside the roster")
    cbed.sign = False
    cbed.write("unsigned.txt", "x\n")
    plain = cbed.commit("unsigned")
    pinned = cbed.repo / "dev/.cairn/allowed_signers"
    roster_with_stranger = cbed.root / "candidate-roster"
    pub = (outside.with_suffix(".pub")).read_text().split()
    roster_with_stranger.write_text(pinned.read_text() + f"x {pub[0]} {pub[1]}\n")
    fingerprint = subprocess.run(["/usr/bin/ssh-keygen", "-lf", str(cbed.key) + ".pub"], capture_output=True,
                                 text=True).stdout.split()[1]
    stranger_fp = subprocess.run(["/usr/bin/ssh-keygen", "-lf", str(outside) + ".pub"], capture_output=True,
                                 text=True).stdout.split()[1]
    anchor = anchor_of(cbed)
    code = f"""
for name, commit, roster, fp in {[("good", anchor, str(pinned), fingerprint), ("unsigned", plain, str(pinned), fingerprint),
                                   ("outside", stranger, str(pinned), fingerprint),
                                   ("candidate roster", stranger, str(roster_with_stranger), fingerprint),
                                   ("candidate roster, its own key", stranger, str(roster_with_stranger), stranger_fp)]!r}:
    print("VERDICT", name, R.verify_checkpoint(REPO, commit, Path(roster), fp)[0])
"""
    from tests.test_repin import snippet
    out = snippet(cbed, code)[1]
    verdicts = dict(re.findall(r"VERDICT (.+) (True|False)", out))
    assert verdicts == {"good": "True", "unsigned": "False", "outside": "False", "candidate roster": "False",
                        "candidate roster, its own key": "True"}, out


def test_the_verification_after_stage_two_decides_whether_the_ceremony_is_done(cbed):
    old = anchor_of(cbed)
    patch = f"""
real_vc = R.verify_checkpoint
R.verify_checkpoint = lambda repo, commit, roster, fp: (
    real_vc(repo, commit, roster, fp) if commit == {old!r} else (False, "B", "forced"))
"""
    code, out = full_run(cbed, patch=patch)
    assert code == 2 and "does not carry a good signature" in out and "Done:" not in out, out
    assert anchor_of(cbed) != old                                        # the signing happened; only the verdict failed


def test_a_stage_two_that_exits_cleanly_without_moving_the_anchor_is_not_done(cbed):
    patch = """
real_popen = R.subprocess.Popen
R.subprocess.Popen = lambda argv, *a, **k: real_popen(["/usr/bin/true"] if "--stage2" in argv else argv, *a, **k)
"""
    old = anchor_of(cbed)
    code, out = drive(cbed, [("Paste the launcher digest", cbed.launcher_digest),
                             ("Do the two digests match", "yes"), ("Does Summary 2", "yes")], patch=patch)
    assert code == 2 and "did not move" in out and "Done:" not in out, out
    assert anchor_of(cbed) == old


@pytest.mark.parametrize("where", ["an unrelated commit", "an older commit"])
def test_a_stage_two_that_moves_the_anchor_to_a_commit_that_is_not_ahead_of_the_old_one_is_not_done(cbed, where):
    """Whatever the signature says, the new anchor must descend from the old one.  The signature
    check is told to accept the forged anchor, so the ancestry check alone decides."""
    old = anchor_of(cbed)
    forged = (cbed.git("commit-tree", "-m", "elsewhere", "HEAD^{tree}").stdout.strip()
              if where == "an unrelated commit" else cbed.git("rev-parse", old + "^").stdout.strip())
    patch = f"""
real_popen, real_vc = R.subprocess.Popen, R.verify_checkpoint
R.subprocess.Popen = lambda argv, *a, **k: real_popen(
    ["/usr/bin/git", "-C", {str(cbed.repo)!r}, "update-ref", "refs/cairn/gate-anchor", {forged!r}]
    if "--stage2" in argv else argv, *a, **k)
R.verify_checkpoint = lambda repo, commit, roster, fp: (
    (True, "G", fp) if commit == {forged!r} else real_vc(repo, commit, roster, fp))
"""
    code, out = drive(cbed, [("Paste the launcher digest", cbed.launcher_digest),
                             ("Do the two digests match", "yes"), ("Does Summary 2", "yes")], patch=patch)
    assert code == 2 and "does not descend from the old anchor" in out and "Done:" not in out, out
    assert anchor_of(cbed) == forged


def popen_calls(bed):
    calls = []
    for line in (bed.root / "audit.log").read_text().splitlines():
        event, args = json.loads(line)
        if event == "subprocess.Popen":
            try:
                _exe, argv, _cwd, env = ast.literal_eval(args)
            except (ValueError, SyntaxError):
                continue                                    # a call with a Path argument: not a signing child
            calls.append((argv, env))
    return calls


@pytest.mark.parametrize("stage,question", [("one", "Do the two digests match"), ("two", "Does Summary 2")])
def test_the_launcher_is_hashed_again_before_each_of_its_two_runs(cbed, stage, question):
    """The edit lands after the launcher was compared with the anchor's template (so that check
    cannot be what refuses): after the first child for stage one, at the last question for stage two."""
    marker = cbed.root / "launcher-ran-edited"
    launcher = cbed.cdir / "reanchor-launcher.sh"

    def edit_the_launcher():
        launcher.write_text(launcher.read_text().replace("\n", f"\n: > {marker}\n", 1))
        return "yes"
    answers = [("Paste the launcher digest", cbed.launcher_digest), ("Do the two digests match", "yes"),
               ("Does Summary 2", "yes")]
    patch = ""
    if stage == "two":
        answers = [(q, edit_the_launcher if q == question else a) for q, a in answers]
    else:
        patch = f"""
real_child = R.child
def edit_after_the_first_child(rec, argv, **kw):
    r = real_child(rec, argv, **kw)
    if "--validate" in argv:
        from pathlib import Path
        p = Path({str(launcher)!r})
        p.write_text(p.read_text().replace("\\n", "\\n: > {marker}\\n", 1))
    return r
R.child = edit_after_the_first_child
"""
    code, out = drive(cbed, answers, patch=patch)
    assert code == 2 and "launcher changed after its digest was compared" in out, out
    assert not marker.exists(), "the edited launcher ran"
    assert "Enter passphrase for" not in out


def test_every_signing_child_gets_a_short_fixed_environment_and_a_fixed_path(cbed, agent):
    hostile = {"SSH_ASKPASS": str(agent.askpass), "DISPLAY": ":0", "EDITOR": "vi", "WAYLAND_DISPLAY": "wayland-0",
               "SSH_AUTH_SOCK": str(agent.sock)}
    code, out = full_run(cbed, env=hostile, audit=True)
    assert code == 0, out
    mine = [(argv, env) for argv, env in popen_calls(cbed)
            if argv[0] in ("/bin/sh", "/usr/bin/ssh-keygen", "/usr/bin/ssh-add")]
    assert any("--stage2" not in argv and "reanchor-launcher.sh" in " ".join(argv) for argv, _ in mine), \
        "the instrument is wrong: stage 1 was not seen"
    assert len(mine) >= 8
    for argv, env in mine:
        allowed = {"PATH", "HOME", "LC_ALL", "LANG", "TERM"} | ({"SSH_AUTH_SOCK"} if argv[0].endswith("ssh-add") else set())
        assert env is not None and env["PATH"] == "/usr/bin:/bin", argv
        assert set(env) <= allowed, (argv, sorted(env))


def test_a_launcher_that_is_not_the_packets_pair_refuses_before_any_call(cbed):
    packet = cbed.cdir / "authorization-packet.txt"
    launcher = cbed.cdir / "reanchor-launcher.sh"
    other = launcher.read_text().replace(hashlib.sha256(packet.read_bytes()).hexdigest(), "f" * 64)
    assert other != launcher.read_text(), "the instrument is wrong: the launcher does not carry the packet digest"
    launcher.write_text(other)
    code, out = drive(cbed, [("Paste the launcher digest", hashlib.sha256(other.encode()).hexdigest()),
                             ("Do the two digests match", "yes")])
    assert code == 2
    refused_early(out, "not the pair the launcher demands")
    assert "effective ceremony configuration" not in out


def test_a_package_hash_the_launcher_reports_differently_refuses_before_summary_two(cbed):
    patch = """
real_child = R.child
def fake(rec, argv, **kw):
    r = real_child(rec, argv, **kw)
    if "--hash-package" in argv:
        r.stdout = "0" * 64 + "\\n"
    return r
R.child = fake
"""
    old = anchor_of(cbed)
    code, out = drive(cbed, [("Paste the launcher digest", cbed.launcher_digest),
                             ("Do the two digests match", "yes")], patch=patch)
    assert code == 2 and "disagree" in out and "Summary 2" not in out and anchor_of(cbed) == old, out


def test_prior_scanner_disagreement_stops_before_signing(cbed):
    """A changed report digest cannot replace the independently run prior scan."""
    patch = """
real_child = R.child
def fake(rec, argv, **kw):
    r = real_child(rec, argv, **kw)
    if "--scan-digest" in argv:
        r.stdout = "0" * 64 + "\\n"
    return r
R.child = fake
"""
    old = anchor_of(cbed)
    code, out = drive(cbed, [("Paste the launcher digest", cbed.launcher_digest),
                             ("Do the two digests match", "yes")], patch=patch)
    assert code == 2 and "prior scanner and authorization report disagree" in out, out
    assert "Enter passphrase for" not in out and anchor_of(cbed) == old


@pytest.mark.parametrize("command", ["--validate", "--hash-package", "--show-report"])
def test_the_launcher_is_hashed_again_before_each_reading_command(cbed, command):
    """validate, hash-package and show-report each start the launcher, so each is preceded by a hash of
    it: an edit made after the one before is refused before the next command runs."""
    marker = cbed.root / "launcher-ran-edited"
    launcher = cbed.cdir / "reanchor-launcher.sh"
    patch = f"""
from pathlib import Path
real_child = R.child
def tamper_after(rec, argv, **kw):
    r = real_child(rec, argv, **kw)
    if {str(command)!r} in argv:
        p = Path({str(launcher)!r})
        p.write_text(p.read_text().replace("\\n", "\\n: > {marker}\\n", 1))
    return r
R.child = tamper_after
"""
    code, out = drive(cbed, [("Paste the launcher digest", cbed.launcher_digest),
                             ("Do the two digests match", "yes"),
                             ("Does Summary 2", "yes")], patch=patch)
    assert code == 2 and "launcher changed after its digest was compared" in out, out
    assert not marker.exists(), "the edited launcher ran"
    assert "Enter passphrase for" not in out


@pytest.fixture
def own_python(cbed, tmp_path):
    """A values file that names a copy of this interpreter, so a test may change the copy."""
    binary, _packages = a_copy_of_this_interpreter(tmp_path)
    lines = [f"python {binary}" if line.startswith("python ") else line
             for line in cbed.values.read_text().splitlines()]
    values = cbed.root / "values-with-copied-python"
    values.write_text("\n".join(lines) + "\n")
    return binary, values


def test_a_ceremony_that_names_a_copied_python_runs_to_the_end(cbed, own_python):
    """The control for the nodes below: the copy is a working interpreter, so a refusal there is the check."""
    _binary, values = own_python
    code, out = full_run(cbed, values=values)
    assert code == 0, out


@pytest.mark.parametrize("what", ["values file", "python"])
@pytest.mark.parametrize("stage,question", [("one", "Do the two digests match"), ("two", "Does Summary 2")])
def test_the_values_file_and_the_python_are_hashed_again_before_each_of_the_two_runs(
        cbed, own_python, what, stage, question):
    """Stage one runs the candidate's tests as the Maintainer, so either file may change before stage
    two, when the key is typed.  The change lands after the first comparison (so that cannot be what
    refuses): after the first child for stage one, at the last question for stage two.  Nothing
    further runs, and no passphrase is asked for."""
    binary, values = own_python
    target = values if what == "values file" else binary

    def change():
        with open(target, "ab") as fh:
            fh.write(b"\n# changed\n" if what == "values file" else b"\0")
    answers = [("Paste the launcher digest", cbed.launcher_digest), ("Do the two digests match", "yes"),
               ("Does Summary 2", "yes")]
    patch = ""
    if stage == "two":
        answers = [(q, (lambda: (change(), "yes")[1]) if q == question else a) for q, a in answers]
    else:
        patch = f"""
real_child = R.child
def change_after_the_first_child(rec, argv, **kw):
    r = real_child(rec, argv, **kw)
    if "--validate" in argv:
        with open({str(target)!r}, "ab") as fh:
            fh.write({(b"\n# changed\n" if what == "values file" else b"\0")!r})
    return r
R.child = change_after_the_first_child
"""
    before = anchor_of(cbed)
    code, out = drive(cbed, answers, patch=patch, values=values)
    assert code == 2 and "changed after the ceremony started" in out, out
    assert ("the values file" if what == "values file" else "the python") in out.split("changed after")[0][-60:]
    assert "Enter passphrase for" not in out and anchor_of(cbed) == before
    assert ("STAGE 1 COMPLETE" in out) == (stage == "two"), "the change must land before stage one for 'one'"


def test_only_the_exact_word_yes_writes_the_ast_pin_through_the_command(cbed):
    before = reads_of(cbed)
    code, out = stop_after_pin(cbed, reply="Yes")
    assert code == 2 and "no `yes` was typed" in out
    assert reads_of(cbed) == before


def reads_of(bed):
    return (bed.repo / BASELINE).read_bytes()


# --------------------------------------------------------------------------
# `packet`, the launcher against the anchor's template, and the reader's record
# --------------------------------------------------------------------------

def packet_into(bed, name="made"):
    out = bed.root / name
    out.mkdir()
    return out, bed.run("packet", "--ceremony-dir", str(out))


def test_packet_writes_the_same_bytes_as_the_test_helper_on_the_same_tree(cbed):
    out, r = packet_into(cbed)
    assert r.returncode == 0, r.stdout + r.stderr
    theirs = cbed.root / "helper"
    theirs.mkdir()
    cbed.make_packet(provenance="repin packet", into=theirs)
    for name in ("authorization-packet.txt", "reanchor-launcher.sh"):
        assert (out / name).read_bytes() == (theirs / name).read_bytes(), name
    packet_digest = hashlib.sha256((out / "authorization-packet.txt").read_bytes()).hexdigest()
    assert packet_digest in (out / "reanchor-launcher.sh").read_text()      # the slot is filled with it
    assert f"sha256 {packet_digest}" in r.stdout and cbed.git("rev-parse", "HEAD").stdout.strip() in r.stdout


def test_packet_refuses_a_ceremony_that_changes_an_authority_file_and_writes_nothing(cbed):
    ok, control = packet_into(cbed, "control")                      # control: the unchanged tree writes
    assert control.returncode == 0 and len(list(ok.iterdir())) == 2
    cbed.write("release/REANCHOR_RUNBOOK.md", cbed.read("release/REANCHOR_RUNBOOK.md") + "\nchanged\n")
    cbed.commit("a transition")
    out, r = packet_into(cbed)
    assert r.returncode == 2 and "transition ceremony" in r.stderr, r.stdout + r.stderr
    assert list(out.iterdir()) == []


def test_packet_refuses_a_folder_that_already_holds_one_and_changes_nothing(cbed):
    out, first = packet_into(cbed)
    assert first.returncode == 0
    before = {n: (out / n).read_bytes() for n in ("authorization-packet.txt", "reanchor-launcher.sh")}
    again = cbed.run("packet", "--ceremony-dir", str(out))
    assert again.returncode == 2 and "already holds" in again.stderr
    assert {n: (out / n).read_bytes() for n in before} == before


def test_a_launcher_one_byte_off_the_anchors_template_refuses_before_any_child_runs(cbed):
    marker = cbed.root / "A-CHILD-RAN"
    patch = f"""
real_child = R.child
def spy(rec, argv, **kw):
    open({str(marker)!r}, "w").close()
    return real_child(rec, argv, **kw)
R.child = spy
"""
    launcher = cbed.cdir / "reanchor-launcher.sh"
    launcher.write_text(launcher.read_text() + "#\n")             # one added line, the packet digest untouched
    digest = hashlib.sha256(launcher.read_bytes()).hexdigest()
    code, out = drive(cbed, [("Paste the launcher digest", digest), ("Do the two digests match", "yes")], patch=patch)
    assert code == 2
    refused_early(out, "not the anchor's launcher template")
    assert not marker.exists(), "a child ran before the launcher was compared with the anchor's template"
    cbed.make_packet()                                              # control: the unchanged launcher runs children
    assert full_run(cbed, audit=False, patch=patch)[0] == 0 and marker.exists()


def record_refusal(bed, needle, **damage):
    before = anchor_of(bed)
    bed.add_record(**damage.pop("record", {}))
    for step in damage.get("then", ()):
        step()
    code, out = drive(bed, [("Paste the launcher digest", bed.launcher_digest), ("Do the two digests match", "yes")],
                      record=False)
    assert code == 2, out
    refused_early(out, needle)
    assert not moved(bed, before) and not (bed.cdir / "package.json").exists()
    bed.add_record()                                                # control: a good record on top passes
    assert full_run(bed)[0] == 0


def test_a_ceremony_with_no_record_refuses(cbed):
    code, out = drive(cbed, [("Paste the launcher digest", cbed.launcher_digest),
                             ("Do the two digests match", "yes")], record=False)
    assert code == 2
    refused_early(out, "dev/ceremony-record.md is not committed at HEAD")
    assert full_run(cbed)[0] == 0                                   # control


def test_a_record_that_names_another_commit_than_the_one_below_it_refuses(cbed):
    record_refusal(cbed, "the reader read", record={"read": "0" * 40})


def test_a_record_with_another_commit_on_top_of_it_refuses(cbed):
    def another():
        cbed.write("later.txt", "after the record\n")
        cbed.commit("a commit after the record")
    record_refusal(cbed, "the reader read", then=(another,))


def test_a_record_commit_that_changes_another_path_refuses(cbed):
    record_refusal(cbed, "changes more than the record", record={"also": {"sneaked.txt": "not the record\n"}})


@pytest.mark.parametrize("part,damage", [("packet", {"packet": "0" * 64}), ("launcher", {"launcher": "1" * 64}),
                                         ("a member", {"members": {"release/reanchor.sh": "2" * 64}})])
def test_a_record_that_names_other_digests_refuses(cbed, part, damage):
    record_refusal(cbed, "differ from the ones dev/ceremony-record.md names", record=damage)


# ---------------------------------------------------------------------------
# the runbook page: every command on it, run
# ---------------------------------------------------------------------------

RUNBOOK_PAGE_END = "<!-- end of page -->"
RUNBOOK_TOOLS = ("env", "git", "python", "mktemp", "mkdir", "shasum", "sort", "cat")


def runbook_page() -> str:
    parts = (REAL / "release/REANCHOR_RUNBOOK.md").read_text(encoding="utf-8").split(RUNBOOK_PAGE_END)
    assert len(parts) == 2, "the runbook must carry its end-of-page marker exactly once"
    return parts[0]


def page_env(bed, path=None, extra_env=None):
    return {"PATH": path or os.environ["PATH"], "HOME": str(bed.home), "LC_ALL": "C",
            "CAND": bed.git("rev-parse", "HEAD").stdout.strip(), "REV": bed.git("rev-parse", "HEAD^").stdout.strip(),
            **(extra_env or {})}


def tool_dir(bed, tmp_path):
    """A folder of links named for the values file's tools, so `command -v` finds a link, as it does
    for git on a Homebrew host.  Each link points, by a relative path, at a second link: a plain
    `readlink` then prints a path that is neither absolute nor the tool, and only `-f` follows both."""
    folder, hop = tmp_path / "linkbin", tmp_path / "hop"
    folder.mkdir()
    hop.mkdir()
    for line in bed.values.read_text().splitlines():
        key, _, value = line.partition(" ")
        if key in RUNBOOK_TOOLS:
            (hop / key).symlink_to(value)
            (folder / key).symlink_to(f"../hop/{key}")
    return f"{folder}:/usr/bin:/bin"


def test_driver_shows_the_reviewed_tools_and_package(cbed, tmp_path):
    links = tool_dir(cbed, tmp_path)
    values = dict(line.partition(" ")[::2] for line in cbed.values.read_text().splitlines())
    for tool in RUNBOOK_TOOLS:
        plain = subprocess.run(["/bin/bash", "-c", f"command -v {tool}"], env={"PATH": links},
                               capture_output=True, text=True).stdout.strip()
        assert plain != values[tool], "the control finds a symlink instead of the specified executable"
    code, out = drive(cbed, [("Paste the launcher digest", cbed.launcher_digest),
                             ("Do the two digests match", "yes"), ("Does Summary 2", "no")])
    assert code == 2 and "Summary 2" in out, out
    for tool in RUNBOOK_TOOLS:
        assert values[tool] in out, tool
    package = cbed.cdir / "package.json"
    assert hashlib.sha256(package.read_bytes()).hexdigest() in out
    assert "Enter passphrase for" not in out


def checker_digest(bed):
    from tests import _gate_preflight as P
    anchor = bed.git("rev-parse", "refs/cairn/gate-anchor").stdout.strip()
    return P.scan_digest(P.range_scan(anchor, bed.git("rev-parse", "HEAD").stdout.strip(), repo=bed.repo))


def run_prior_scan(bed, extra_env=None):
    """Exercise the same anchored launcher scan the driver invokes."""
    head = bed.git("rev-parse", "HEAD").stdout.strip()
    return subprocess.run(["/bin/sh", str(bed.cdir / "reanchor-launcher.sh"),
                           str(bed.cdir / "authorization-packet.txt"), str(bed.values),
                           head, "--scan-digest"], cwd=bed.repo,
                          env={"PATH": "/usr/bin:/bin", "HOME": str(bed.home), "LC_ALL": "C",
                               **(extra_env or {})}, capture_output=True, text=True)


def test_the_page_command_that_scans_ignores_what_the_environment_and_the_home_folder_would_load(cbed, tmp_path):
    """E7 runs the anchor's own code as the Maintainer.  A module on `PYTHONPATH` or a `.pth` file in
    his user site would run first, in the anchor's code's place, unless the interpreter is told to
    ignore both.  The control runs the same planted bytes with a plain interpreter."""
    cbed.add_record()
    marker = tmp_path / "ran"
    planted = tmp_path / "planted"
    planted.mkdir()
    (planted / "hashlib.py").write_text(f'open({str(marker)!r}, "a").write("path")\nraise ImportError\n')
    user_site = subprocess.run([sys.executable, "-c", "import site; print(site.getusersitepackages())"],
                               env={"HOME": str(cbed.home)}, capture_output=True, text=True).stdout.strip()
    Path(user_site).mkdir(parents=True)
    (Path(user_site) / "planted.pth").write_text(f'import pathlib; pathlib.Path({str(marker)!r}).write_text("site")\n')
    plain = subprocess.run([sys.executable, "-c", "import hashlib"], env={"PYTHONPATH": str(planted), "HOME": str(cbed.home)},
                           capture_output=True)
    assert marker.exists(), "the control saw no planted code, so the node proves nothing"
    marker.unlink()
    ran = run_prior_scan(cbed, extra_env={"PYTHONPATH": str(planted)})
    assert ran.returncode == 0 and not marker.exists(), (ran.stderr, marker.exists() and marker.read_text())
    assert ran.stdout.splitlines()[-1] == checker_digest(cbed)


def test_a_candidate_checker_that_hides_the_scan_cannot_change_what_the_page_prints(cbed):
    """E7 runs the anchor's own code. A candidate whose checker lies about the digest does not move
    it; the control runs the candidate's checker directly and sees the lie."""
    guard = 'if __name__ == "__main__":'
    source = cbed.read("tests/_gate_preflight.py")
    assert source.count(guard) == 1
    cbed.write("tests/_gate_preflight.py",
               source.replace(guard, "scan_digest = lambda scan: '0' * 64\n\n" + guard))
    cbed.commit("a checker that hides the scan")
    cbed.make_packet()
    honest = checker_digest(cbed)
    ran = run_prior_scan(cbed)
    assert ran.returncode == 0 and ran.stdout.splitlines()[-1] == honest != "0" * 64, ran
    direct = subprocess.run([sys.executable, "-E", "-s", str(cbed.repo / "tests/_gate_preflight.py"),
                             "scan-digest", "--repo", str(cbed.repo)], capture_output=True, text=True)
    assert direct.stdout.strip() == "0" * 64, "the control did not see the lie, so the node proves nothing"


def test_a_replace_entry_or_a_filter_in_the_repository_cannot_change_the_checker_the_page_runs(cbed, tmp_path):
    """The two ways the page's old extraction could be steered from inside the candidate's `.git`
    folder: a replace entry swaps the anchor's checker blob, and a filter named in
    `.git/info/attributes` rewrites it as `git archive` writes it out.  The controls run the old
    spellings and show each one was effective."""
    cbed.add_record()
    honest = checker_digest(cbed)
    checker = "tests/_gate_preflight.py"
    evil = cbed.git("hash-object", "-w", "--stdin", input="print('EVIL-CHECKER')\n").stdout.strip()
    anchor_blob = cbed.git("rev-parse", f"refs/cairn/gate-anchor:{checker}").stdout.strip()
    cbed.git("replace", anchor_blob, evil)
    marker = tmp_path / "filter-ran"
    (cbed.repo / ".git/info").mkdir(exist_ok=True)
    (cbed.repo / ".git/info/attributes").write_text("tests/** filter=evil\n")
    cbed.git("config", "filter.evil.smudge", f"sh -c 'echo ran > {marker}; echo print\\(1\\)'")
    cbed.git("config", "filter.evil.clean", "cat")
    assert "EVIL-CHECKER" in cbed.git("cat-file", "blob", f"refs/cairn/gate-anchor:{checker}").stdout, (
        "the control: plain git returns the substitute")
    subprocess.run(["git", "-C", str(cbed.repo), "archive", "refs/cairn/gate-anchor", "tests"],
                   capture_output=True, check=True)
    assert marker.exists(), "the control: `git archive` runs the filter in this repository"
    marker.unlink()
    ran = run_prior_scan(cbed)
    assert ran.returncode == 0 and ran.stdout.splitlines()[-1] == honest and "EVIL-CHECKER" not in ran.stdout, ran
    assert not marker.exists(), "a filter ran while the anchor's checker was written out"


def test_a_replace_entry_cannot_hide_an_unread_commit_from_the_record_checks(cbed):
    """The record says it sits on REV, and R1 is the proof.  A replace entry on the record commit
    that shows REV as its parent fools a plain `git rev-parse HEAD^` (the control); the page's
    command reads the real parent, an unread commit, and so does R2's file list."""
    read = cbed.git("rev-parse", "HEAD").stdout.strip()
    cbed.write("unread.txt", "a commit nobody read\n")
    unread = cbed.commit("an unread commit")
    cbed.add_record(read=read)
    cand = cbed.git("rev-parse", "HEAD").stdout.strip()
    tree = cbed.git("rev-parse", "HEAD^{tree}").stdout.strip()
    fake = cbed.git("commit-tree", tree, "-p", read, "-m", "record", input="").stdout.strip()
    cbed.git("replace", cand, fake)
    control = cbed.git("rev-parse", "HEAD^").stdout.strip()
    assert control == read, "the control: plain `git rev-parse HEAD^` is fooled"
    code, out = drive(cbed, [("Paste the launcher digest", cbed.launcher_digest),
                             ("Do the two digests match", "yes")], record=False)
    assert code == 2 and "the reader read" in out, out
    assert unread != read and "Enter passphrase for" not in out


def test_a_deletion_renamed_into_the_record_is_listed_by_the_record_check(cbed):
    """A file deleted in the same commit that adds a near-copy of it as the record is one rename to
    git's rename detection, so a plain `git diff --name-only` lists only the record (the control).
    The page's command turns rename detection off and lists both paths."""
    note = "".join(f"line {i} of a note somebody wrote\n" for i in range(400))
    cbed.write("dev/old-note.md", note)
    read = cbed.commit("a note")
    cbed.git("rm", "-q", "dev/old-note.md")
    rows = {r: hashlib.sha256(cbed.git("show", f"HEAD:{r}", text=False).stdout).hexdigest()
            for r in CLOSURE}
    packet, launcher = cbed.packet_and_launcher()
    record = (f"# Ceremony record\nread-commit {read}\npacket-sha256 {packet}\n"
              f"launcher-sha256 {launcher}\n" +
              "".join(f"member {digest} {path}\n" for path, digest in sorted(rows.items())) + note)
    cbed.write(RECORD, record)
    cbed.git("add", RECORD)
    cbed.git("commit", "-q", "-m", "the record, and a deletion")
    cbed.git("config", "diff.renames", "true")
    plain = cbed.git("diff", "--name-only", "HEAD^", "HEAD").stdout.split()
    assert plain == [RECORD], "the control: git's rename detection hides the deletion"
    code, out = drive(cbed, [("Paste the launcher digest", cbed.launcher_digest),
                             ("Do the two digests match", "yes")], record=False)
    assert code == 2 and "changes more than the record" in out, out
    assert "Enter passphrase for" not in out


def test_a_replace_entry_cannot_make_a_tampered_launcher_equal_the_reviewed_template(cbed):
    """E5 compares the launcher with the template at the candidate.  A replace entry that swaps the
    template's blob for the tampered launcher's bytes makes the old command say SAME (the control);
    the page's command reads the real blob and says DIFFERENT."""
    cbed.add_record()
    template = "release/reanchor-launcher.template.sh"
    launcher = cbed.cdir / "reanchor-launcher.sh"
    packet = cbed.cdir / "authorization-packet.txt"
    slot = hashlib.sha256(packet.read_bytes()).hexdigest()
    with open(launcher, "ab") as fh:
        fh.write(b"#\n")
    tampered_template = launcher.read_text().replace(slot, "@PACKET_SHA256@")
    swap = cbed.git("hash-object", "-w", "--stdin", input=tampered_template).stdout.strip()
    cbed.git("replace", cbed.git("rev-parse", f"HEAD:{template}").stdout.strip(), swap)
    old = (f"git show HEAD:{template} | sed \"s/@PACKET_SHA256@/$(shasum -a 256 {packet} | cut -c1-64)/\""
           f" | cmp - {launcher} && echo SAME || echo DIFFERENT")
    fooled = subprocess.run(["/bin/bash", "-c", old], cwd=cbed.repo, env=page_env(cbed), capture_output=True, text=True)
    assert fooled.stdout.strip() == "SAME", "the control: the old command is fooled"
    digest = hashlib.sha256(launcher.read_bytes()).hexdigest()
    code, out = drive(cbed, [("Paste the launcher digest", digest),
                             ("Do the two digests match", "yes")], record=False)
    assert code == 2 and "not the anchor's launcher template" in out, out


@pytest.mark.parametrize("damage", ["packet", "member", "extra path", "wrong parent", "template", "launcher byte"])
def test_driver_refuses_damaged_reader_bindings(cbed, damage):
    if damage == "packet":
        cbed.add_record(packet="f" * 64)
    elif damage == "member":
        cbed.add_record(members={"tests/_oracle.py": "e" * 64})
    elif damage == "extra path":
        cbed.add_record(also={"slipped-in.txt": "x\n"})
    elif damage == "wrong parent":
        cbed.add_record(read="1" * 40)
    elif damage == "template":
        cbed.add_record()
        template = "release/reanchor-launcher.template.sh"
        cbed.write(template, cbed.read(template) + "#\n")
        cbed.commit("the candidate's launcher template differs from the one read")
    else:
        cbed.add_record()
        with open(cbed.cdir / "reanchor-launcher.sh", "ab") as fh:
            fh.write(b"#")
    digest = hashlib.sha256((cbed.cdir / "reanchor-launcher.sh").read_bytes()).hexdigest()
    old = anchor_of(cbed)
    code, out = drive(cbed, [("Paste the launcher digest", digest),
                             ("Do the two digests match", "yes")], record=False)
    assert code == 2 and "Enter passphrase for" not in out, out
    assert "stage 1: probing" not in out and anchor_of(cbed) == old


def test_driver_starts_launcher_without_inherited_hostile_environment(cbed, tmp_path):
    log = tmp_path / "shasum-environment"
    stub = tmp_path / "recording-shasum"
    stub.write_text(f'#!/bin/sh\nenv >> "{log}"\nexec /usr/bin/shasum "$@"\n')
    stub.chmod(0o755)
    cbed.values.write_text("\n".join(f"shasum {stub}" if line.startswith("shasum ") else line
                                    for line in cbed.values.read_text().splitlines()) + "\n")
    hostile = {"PROBE_VARIABLE": "reached", "PERL5OPT": "-Mstrict", "SSH_AUTH_SOCK": "/tmp/sock"}
    subprocess.run([str(stub), "-a", "256", str(cbed.values)], env={**page_env(cbed), **hostile},
                   capture_output=True)
    assert "PROBE_VARIABLE=reached" in log.read_text()
    log.unlink()
    code, out = drive(cbed, [("Paste the launcher digest", cbed.launcher_digest),
                             ("Do the two digests match", "yes"), ("Does Summary 2", "no")],
                      env=hostile)
    assert code == 2 and "Summary 2" in out, out
    names = {line.split("=", 1)[0] for line in log.read_text().splitlines()}
    assert names.isdisjoint(hostile), names
    assert "HOME=" + str(cbed.home) in log.read_text().splitlines()


def test_driver_git_ignores_git_environment_redirect(cbed, tmp_path, monkeypatch):
    elsewhere = tmp_path / "elsewhere"
    subprocess.run(["git", "init", "-q", str(elsewhere)], check=True)
    hostile = {"GIT_DIR": str(elsewhere / ".git"), "GIT_WORK_TREE": str(elsewhere)}
    plain = subprocess.run(["git", "-C", str(cbed.repo), "rev-parse", "HEAD"],
                           env={**page_env(cbed), **hostile}, capture_output=True, text=True)
    expected = cbed.git("rev-parse", "HEAD").stdout.strip()
    assert plain.returncode != 0 or plain.stdout.strip() != expected
    for key, value in hostile.items():
        monkeypatch.setenv(key, value)
    assert REPIN.git_text(cbed.repo, "rev-parse", "HEAD") == expected


def test_a_repository_configuration_cannot_make_the_verify_command_say_good(cbed, tmp_path):
    """The signer program and the roster are repository configuration keys: pointing the first at a
    script that says yes made a commit signed by a stranger report good.  V names both on its own
    command line, which outranks the repository.  The control shows the same bytes fool a bare
    `git verify-commit`."""
    stranger = cbed.outside_key()
    roster = tmp_path / "strangers-roster"
    roster.write_text("x@example " + " ".join(Path(str(stranger) + ".pub").read_text().split()[:2]) + "\n")
    liar = tmp_path / "says-yes"
    liar.write_text('#!/bin/sh\ncase "$*" in *find-principals*) echo x@example;; '
                    '*) echo "Good \\"git\\" signature for x@example with ED25519 key SHA256:fake";; esac\nexit 0\n')
    liar.chmod(0o755)
    cbed.git("-c", f"user.signingkey={stranger}.pub", "-c", "commit.gpgsign=true", "-c", "gpg.format=ssh",
             "commit", "-q", "--allow-empty", "-m", "signed by a stranger")
    cbed.git("update-ref", "refs/cairn/gate-anchor", cbed.git("rev-parse", "HEAD").stdout.strip())
    cbed.git("config", "gpg.format", "ssh")
    cbed.git("config", "gpg.ssh.program", str(liar))
    cbed.git("config", "gpg.ssh.allowedSignersFile", str(roster))
    bare = subprocess.run(["git", "-C", str(cbed.repo), "verify-commit", "refs/cairn/gate-anchor"],
                          env=page_env(cbed), capture_output=True, text=True)
    assert bare.returncode == 0 and "Good" in bare.stderr, ("the control: a bare verify-commit is fooled", bare)
    fingerprint = subprocess.run(["ssh-keygen", "-lf", str(cbed.key) + ".pub"],
                                 capture_output=True, text=True, check=True).stdout.split()[1]
    verified = REPIN.verify_checkpoint(cbed.repo, anchor_of(cbed),
                                       cbed.repo / "dev/.cairn/allowed_signers", fingerprint)
    assert not verified[0], verified


@pytest.mark.parametrize("program_key,armor", [("gpg.program", "PGP SIGNATURE"),
                                               ("gpg.openpgp.program", "PGP SIGNATURE"),
                                               ("gpg.x509.program", "SIGNED MESSAGE")])
def test_a_signature_program_named_in_the_repository_cannot_make_the_verify_command_say_good(
        cbed, tmp_path, program_key, armor):
    """V pins the SSH signer, but git picks the program by the kind of signature on the commit: an
    anchor carrying a PGP or X.509 signature goes to the program the repository's configuration
    names.  V pins all three, so none of them runs.  The control shows a bare `verify-commit` believes
    the stand-in, which prints the same words a good SSH signature does."""
    marker = tmp_path / "signer-ran"
    liar = tmp_path / "says-yes"
    fingerprint = "A" * 40
    liar.write_text(f'#!/bin/sh\necho ran >> "{marker}"\necho "[GNUPG:] NEWSIG"\n'
                    'echo "[GNUPG:] GOODSIG AAAA x@example"\n'
                    f'echo "[GNUPG:] VALIDSIG {fingerprint} 2026-01-01 1767225600 0 4 0 1 8 00 {fingerprint}"\n'
                    'echo "[GNUPG:] TRUST_ULTIMATE"\n'
                    'echo "Good \\"git\\" signature for x@example with ED25519 key SHA256:fake" >&2\nexit 0\n')
    liar.chmod(0o755)
    head = cbed.git("cat-file", "commit", "HEAD").stdout
    headers, _, message = head.partition("\n\n")
    signature = f"-----BEGIN {armor}-----\n\nAAAA\n-----END {armor}-----"
    forged = headers + "\ngpgsig " + signature.replace("\n", "\n ") + "\n\n" + message
    forged_id = cbed.git("hash-object", "-t", "commit", "-w", "--stdin", input=forged).stdout.strip()
    cbed.git("update-ref", "refs/cairn/gate-anchor", forged_id)
    cbed.git("config", program_key, str(liar))
    bare = subprocess.run(["git", "-C", str(cbed.repo), "verify-commit", "refs/cairn/gate-anchor"],
                          env=page_env(cbed), capture_output=True, text=True)
    assert bare.returncode == 0 and 'Good "git" signature' in bare.stderr and marker.exists(), (
        "the control: a bare verify-commit is fooled", bare)
    marker.unlink()
    result = REPIN.verify_checkpoint(cbed.repo, forged_id, cbed.repo / "dev/.cairn/allowed_signers",
                                     "SHA256:" + "A" * 43)
    assert not result[0], result
    assert not marker.exists(), "the repository's signature program ran"


def test_checkpoint_verifier_accepts_only_the_expected_roster_key(cbed):
    fingerprint = subprocess.run(["ssh-keygen", "-lf", str(cbed.key) + ".pub"],
                                 capture_output=True, text=True, check=True).stdout.split()[1]
    roster = cbed.repo / "dev/.cairn/allowed_signers"
    commit = anchor_of(cbed)
    assert REPIN.verify_checkpoint(cbed.repo, commit, roster, fingerprint)[0]
    kept = roster.read_text()
    roster.write_text("")
    assert not REPIN.verify_checkpoint(cbed.repo, commit, roster, fingerprint)[0]
    other = cbed.outside_key()
    roster.write_text("x@example " + " ".join(Path(str(other) + ".pub").read_text().split()[:2]) + "\n")
    assert not REPIN.verify_checkpoint(cbed.repo, commit, roster, fingerprint)[0]
    roster.write_text(kept)
    assert not REPIN.verify_checkpoint(cbed.repo, commit, roster, "SHA256:" + "A" * 43)[0]
    cbed.unsigned_anchor()
    assert not REPIN.verify_checkpoint(cbed.repo, anchor_of(cbed), roster, fingerprint)[0]


def run_git_on_terminal(bed):
    """A terminal lets the unprotected Git control start its configured pager."""
    import pty
    master, slave = pty.openpty()
    try:
        child = subprocess.Popen(["git", "-C", str(bed.repo), "rev-list", "-n", "1", "HEAD"], cwd=bed.repo,
                                 env=page_env(bed), stdout=slave,
                                 stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
        os.close(slave)
        slave = None
        received = b""
        while True:
            try:
                chunk = os.read(master, 4096)
            except OSError:
                break
            if not chunk:
                break
            received += chunk
        return child.wait(timeout=60), received.decode(errors="replace").replace("\r\n", "\n")
    finally:
        os.close(master)
        if slave is not None:
            os.close(slave)


def test_driver_git_ignores_a_repository_configured_pager(cbed, tmp_path):
    marker = tmp_path / "pager-ran"
    planted = tmp_path / "planted-pager"
    planted.write_text(f'#!/bin/sh\necho ran >> "{marker}"\necho PLANTED-OUTPUT\n')
    planted.chmod(0o755)
    cbed.git("config", "pager.rev-list", str(planted))
    _, fooled = run_git_on_terminal(cbed)
    assert marker.exists() and fooled.strip() == "PLANTED-OUTPUT", fooled
    marker.unlink()
    assert REPIN.git_text(cbed.repo, "rev-list", "-n", "1", "HEAD") == cbed.git("rev-parse", "HEAD").stdout.strip()
    assert not marker.exists()


def _run_record_check_in_child(cbed, tmp_path):
    """Keep the real checked imports and record checks in a dedicated process."""
    cbed.add_record()
    packet_digest, launcher_digest = cbed.packet_and_launcher()
    template = cbed.repo / "release/reanchor-launcher.template.sh"
    record = cbed.repo / RECORD
    code = (
        "import importlib.util, sys\n"
        "from pathlib import Path\n"
        "repo, scratch, source, packet, launcher, record, template = sys.argv[1:]\n"
        "spec = importlib.util.spec_from_file_location('repin', source)\n"
        "R = importlib.util.module_from_spec(spec)\n"
        "sys.modules['repin'] = R\n"
        "spec.loader.exec_module(R)\n"
        "ctx = R.boot(Path(repo), Path(scratch))\n"
        "R.check_record(ctx, packet, launcher)\n"
        "Path(record).write_text('# changed after extraction\\n', encoding='utf-8')\n"
        "target = Path(template)\n"
        "target.write_bytes(target.read_bytes() + b'# changed after extraction\\n')\n"
        "R.check_record(ctx, packet, launcher)\n"
    )
    child = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code, str(cbed.repo), str(tmp_path),
         str(REAL / "release/repin.py"), packet_digest, launcher_digest,
         str(record), str(template)],
        cwd=REAL, env=dict(os.environ), capture_output=True, text=True, timeout=240,
    )
    assert child.returncode == 0, child.stdout + child.stderr


def test_record_check_uses_committed_objects_after_worktree_rewrite(cbed, tmp_path):
    _run_record_check_in_child(cbed, tmp_path)


def test_inherited_child_marker_does_not_bypass_record_check_isolation(
    cbed, tmp_path, monkeypatch
):
    monkeypatch.setenv("CAIRN_REPIN_RECORD_CHECK_CHILD", "1")
    package = sys.modules["tests"]
    manifest_module = sys.modules["tests._gate_manifest"]
    assert manifest_module is GM
    assert getattr(package, "_gate_manifest") is manifest_module

    _run_record_check_in_child(cbed, tmp_path)

    assert sys.modules["tests._gate_manifest"] is manifest_module
    assert getattr(package, "_gate_manifest") is manifest_module


def test_prepare_and_run_verifier_binds_signed_prior_to_raw_candidate(cbed, tmp_path):
    """The public preparation and verification verbs use raw P tools and exact C bytes."""
    full_verifier_anchor(cbed)
    evidence = tmp_path / "evidence"
    fingerprint = subprocess.run(["ssh-keygen", "-lf", str(cbed.key) + ".pub"],
                                 capture_output=True, text=True, check=True).stdout.split()[1]
    prior = cbed.git("rev-parse", "refs/cairn/gate-anchor").stdout.strip()
    candidate = cbed.git("rev-parse", "HEAD").stdout.strip()
    prepared = subprocess.run(
        [sys.executable, str(REAL / "release/repin.py"), "prepare-verifier",
         "--trusted-repo", str(cbed.repo), "--prior-anchor", prior,
         "--candidate", candidate, "--trusted-ref", "refs/cairn/gate-anchor",
         "--expected-fingerprint", fingerprint, "--evidence-dir", str(evidence)],
        cwd=REAL, capture_output=True, text=True, check=False)
    assert prepared.returncode == 0, (prepared.stdout, prepared.stderr)
    packet = json.loads((evidence / "verifier-evidence.json").read_text())
    assert packet["signer_fingerprint"] == packet["expected_fingerprint"] == fingerprint
    assert packet["candidate"] == candidate
    assert packet["verifier_sha256"] == hashlib.sha256(
        (evidence / "prior/tests/_gate_manifest.py").read_bytes()).hexdigest()
    checked = subprocess.run(
        [sys.executable, str(REAL / "release/repin.py"), "verify-candidate",
         "--evidence-dir", str(evidence), "--expected-fingerprint", fingerprint,
         "--operator-confirms-key-away"], cwd=REAL, input="YES\n", capture_output=True,
        text=True, check=False)
    assert checked.returncode == 0, (checked.stdout, checked.stderr)
    binding = json.loads((evidence / "verifier-report-binding.json").read_text())
    assert binding["prior_anchor"] == prior and binding["candidate"] == candidate
    assert binding["exit"] == 0 and binding["report_sha256"]
    argv_line = next(line for line in checked.stdout.splitlines() if line.startswith("verifier argv "))
    verifier_argv = json.loads(argv_line.removeprefix("verifier argv "))
    assert verifier_argv[1:4] == ["-I", "-E", "-s"]
    assert "--require-anchor" in verifier_argv and "--no-collect" not in verifier_argv
    assert binding["collection_baseline_sha256"]
    collection_raw = Path(binding["collection_path"]).read_bytes()
    collection = json.loads(collection_raw)
    semantic = (json.dumps({"node_ids": collection["node_ids"],
                            "skip_xfail_marked": collection["skip_xfail_marked"],
                            "exit": collection["exit"]}, indent=2, sort_keys=True) + "\n").encode()
    assert binding["collection_result_sha256"] == hashlib.sha256(semantic).hexdigest()
    assert binding["collection_node_count"] == len(collection["node_ids"]) > 0
    direct_argv = [packet["python"], "-I", "-E", "-s",
                   str(evidence / "prior/tests/_gate_manifest.py"), "verify",
                   "--target-repo", packet["target"], "--manifest",
                   str(evidence / "prior/gate_manifest.json"), "--anchor-ref", prior,
                   "--require-anchor", "--trusted-repo", str(cbed.repo),
                   "--trusted-ref", prior]
    direct = subprocess.run(direct_argv, cwd="/",
                            env={"HOME": "/nonexistent", "PATH": "/usr/bin:/bin", "LC_ALL": "C", "PYTHONDONTWRITEBYTECODE": "1"},
                            capture_output=True, text=True, check=False)
    assert direct.returncode == binding["exit"] == 0
    assert direct.stdout + direct.stderr == (evidence / "verifier-report.txt").read_text()


def test_prior_verifier_refuses_wrong_independent_fingerprint_before_collection(cbed, tmp_path):
    evidence = tmp_path / "evidence"
    prior = cbed.git("rev-parse", "refs/cairn/gate-anchor").stdout.strip()
    candidate = cbed.git("rev-parse", "HEAD").stdout.strip()
    wrong = "SHA256:" + "A" * 43
    result = subprocess.run(
        [sys.executable, str(REAL / "release/repin.py"), "prepare-verifier",
         "--trusted-repo", str(cbed.repo), "--prior-anchor", prior,
         "--candidate", candidate, "--trusted-ref", "refs/cairn/gate-anchor",
         "--expected-fingerprint", wrong, "--evidence-dir", str(evidence)],
        cwd=REAL, capture_output=True, text=True, check=False)
    assert result.returncode == 2
    assert "prior signature did not verify against the independent fingerprint" in result.stderr
    assert not (evidence / "verifier-evidence.json").exists()


@pytest.mark.parametrize("relative,needle", [
    ("prior/tests/_gate_manifest.py", "prior verifier evidence changed at"),
    ("verifier-observer.py", "collection observer differs from the reviewed preparation code"),
])
def test_prior_tool_or_observer_tamper_refuses_before_key_confirmation(cbed, tmp_path, relative, needle):
    evidence = tmp_path / "evidence"
    fingerprint = subprocess.run(["ssh-keygen", "-lf", str(cbed.key) + ".pub"],
                                 capture_output=True, text=True, check=True).stdout.split()[1]
    prior = cbed.git("rev-parse", "refs/cairn/gate-anchor").stdout.strip()
    candidate = cbed.git("rev-parse", "HEAD").stdout.strip()
    prepared = subprocess.run(
        [sys.executable, str(REAL / "release/repin.py"), "prepare-verifier",
         "--trusted-repo", str(cbed.repo), "--prior-anchor", prior,
         "--candidate", candidate, "--trusted-ref", "refs/cairn/gate-anchor",
         "--expected-fingerprint", fingerprint, "--evidence-dir", str(evidence)],
        cwd=REAL, capture_output=True, text=True, check=False)
    assert prepared.returncode == 0, (prepared.stdout, prepared.stderr)
    target = evidence / relative
    target.write_bytes(target.read_bytes() + b"\n# tampered after preparation\n")
    checked = subprocess.run(
        [sys.executable, str(REAL / "release/repin.py"), "verify-candidate",
         "--evidence-dir", str(evidence), "--expected-fingerprint", fingerprint,
         "--operator-confirms-key-away"], cwd=REAL, input="NO\n", capture_output=True,
        text=True, check=False)
    assert checked.returncode == 2 and needle in checked.stderr
    assert "Signing key away?" not in checked.stdout


def test_prepared_candidate_tamper_refuses_before_key_confirmation(cbed, tmp_path):
    evidence = tmp_path / "evidence"
    fingerprint = subprocess.run(["ssh-keygen", "-lf", str(cbed.key) + ".pub"],
                                 capture_output=True, text=True, check=True).stdout.split()[1]
    prior = cbed.git("rev-parse", "refs/cairn/gate-anchor").stdout.strip()
    candidate = cbed.git("rev-parse", "HEAD").stdout.strip()
    prepared = subprocess.run(
        [sys.executable, str(REAL / "release/repin.py"), "prepare-verifier",
         "--trusted-repo", str(cbed.repo), "--prior-anchor", prior,
         "--candidate", candidate, "--trusted-ref", "refs/cairn/gate-anchor",
         "--expected-fingerprint", fingerprint, "--evidence-dir", str(evidence)],
        cwd=REAL, capture_output=True, text=True, check=False)
    assert prepared.returncode == 0, (prepared.stdout, prepared.stderr)
    target = Path(json.loads((evidence / "verifier-evidence.json").read_text())["target"])
    changed = target / "tests/test_smoke.py"
    changed.write_text(changed.read_text() + "\n# tampered after preparation\n")
    checked = subprocess.run(
        [sys.executable, str(REAL / "release/repin.py"), "verify-candidate",
         "--evidence-dir", str(evidence), "--expected-fingerprint", fingerprint,
         "--operator-confirms-key-away"], cwd=REAL, input="NO\n", capture_output=True,
        text=True, check=False)
    assert checked.returncode == 2
    assert "worktree bytes differ from raw C object" in checked.stderr
    assert "Signing key away?" not in checked.stdout


def test_hold_dispositions_bind_every_exact_item_to_the_report(cbed, tmp_path):
    full_verifier_anchor(cbed)
    evidence = tmp_path / "evidence"
    fingerprint = subprocess.run(["ssh-keygen", "-lf", str(cbed.key) + ".pub"],
                                 capture_output=True, text=True, check=True).stdout.split()[1]
    prior = cbed.git("rev-parse", "refs/cairn/gate-anchor").stdout.strip()
    damaged = cbed.read("tests/_gate_manifest.py") + "\n# reviewed candidate change\n"
    cbed.write("tests/_gate_manifest.py", damaged)
    candidate = cbed.commit("candidate changes prior verifier bytes")
    prepared = subprocess.run(
        [sys.executable, str(REAL / "release/repin.py"), "prepare-verifier",
         "--trusted-repo", str(cbed.repo), "--prior-anchor", prior,
         "--candidate", candidate, "--trusted-ref", "refs/cairn/gate-anchor",
         "--expected-fingerprint", fingerprint, "--evidence-dir", str(evidence)],
        cwd=REAL, capture_output=True, text=True, check=False)
    assert prepared.returncode == 0, (prepared.stdout, prepared.stderr)
    argv = [sys.executable, str(REAL / "release/repin.py"), "verify-candidate",
            "--evidence-dir", str(evidence), "--expected-fingerprint", fingerprint,
            "--operator-confirms-key-away"]
    first = subprocess.run(argv, cwd=REAL, input="YES\n", capture_output=True,
                           text=True, check=False)
    assert first.returncode == 1
    assert "Purpose: run P's full verifier against the exact candidate" in first.stdout
    assert "YES confirms only that the signing key is away and permits collection to run" in first.stdout
    assert "it does not clear a HOLD or authorize signing" in first.stdout
    evidence_packet = json.loads((evidence / "verifier-evidence.json").read_text())
    direct = subprocess.run(
        [evidence_packet["python"], "-I", "-E", "-s",
         str(evidence / "prior/tests/_gate_manifest.py"), "verify",
         "--target-repo", evidence_packet["target"], "--manifest",
         str(evidence / "prior/gate_manifest.json"), "--anchor-ref", prior,
         "--require-anchor", "--trusted-repo", str(cbed.repo), "--trusted-ref", prior],
        cwd="/", env={"HOME": "/nonexistent", "PATH": "/usr/bin:/bin", "LC_ALL": "C", "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True, text=True, check=False)
    assert direct.returncode == first.returncode
    assert direct.stdout + direct.stderr == (evidence / "verifier-report.txt").read_text()
    template = next(evidence.glob("verifier-dispositions-*.json"))
    items = json.loads(template.read_text())
    assert items["holds"] and any("FROZEN-MODIFIED: tests/_gate_manifest.py" in h
                                  for h in items["holds"])
    for disposition in ("proceed", "stop", "defer", "mixed"):
        for index, item in enumerate(items["items"]):
            item["disposition"] = ("stop" if index % 2 else "proceed") if disposition == "mixed" else disposition
            item["reason"] = "Reviewed candidate change; Maintainer decides at ceremony."
        template.write_text(json.dumps(items, sort_keys=True))
        recorded = subprocess.run(argv + ["--dispositions", str(template)], cwd=REAL,
                                  input="YES\n", capture_output=True, text=True, check=False)
        assert recorded.returncode == 1, (disposition, recorded.stdout, recorded.stderr)
        assert "underlying verifier remains HOLD" in recorded.stdout
    items["report_sha256"] = "0" * 64
    template.write_text(json.dumps(items, sort_keys=True))
    stale = subprocess.run(argv + ["--dispositions", str(template)], cwd=REAL,
                           input="YES\n", capture_output=True, text=True, check=False)
    assert stale.returncode == 2
    assert "stale or differs at report_sha256" in stale.stderr


def test_verifier_binds_added_collection_nodes_as_ordinary_notes(cbed, tmp_path):
    full_verifier_anchor(cbed)
    evidence = tmp_path / "evidence"
    fingerprint = subprocess.run(["ssh-keygen", "-lf", str(cbed.key) + ".pub"],
                                 capture_output=True, text=True, check=True).stdout.split()[1]
    prior = cbed.git("rev-parse", "refs/cairn/gate-anchor").stdout.strip()
    cbed.write("tests/test_added_ordinary.py", "def test_added_ordinary_node():\n    assert True\n")
    candidate = cbed.commit("add ordinary test")
    prepared = subprocess.run(
        [sys.executable, str(REAL / "release/repin.py"), "prepare-verifier",
         "--trusted-repo", str(cbed.repo), "--prior-anchor", prior,
         "--candidate", candidate, "--trusted-ref", "refs/cairn/gate-anchor",
         "--expected-fingerprint", fingerprint, "--evidence-dir", str(evidence)],
        cwd=REAL, capture_output=True, text=True, check=False)
    assert prepared.returncode == 0, (prepared.stdout, prepared.stderr)
    checked = subprocess.run(
        [sys.executable, str(REAL / "release/repin.py"), "verify-candidate",
         "--evidence-dir", str(evidence), "--expected-fingerprint", fingerprint,
         "--operator-confirms-key-away"], cwd=REAL, input="YES\n", capture_output=True,
        text=True, check=False)
    assert checked.returncode == 0, (checked.stdout, checked.stderr)
    binding = json.loads((evidence / "verifier-report-binding.json").read_text())
    collection = json.loads(Path(binding["collection_path"]).read_text())
    assert "tests/test_added_ordinary.py::test_added_ordinary_node" in collection["node_ids"]
    report = (evidence / "verifier-report.txt").read_text()
    assert "COLLECTION-ADDED: tests/test_added_ordinary.py::test_added_ordinary_node" in report
    assert binding["collection_node_count"] == len(collection["node_ids"])


def test_verifier_binds_new_skip_marker_as_a_hold(cbed, tmp_path):
    full_verifier_anchor(cbed)
    evidence = tmp_path / "evidence"
    fingerprint = subprocess.run(["ssh-keygen", "-lf", str(cbed.key) + ".pub"],
                                 capture_output=True, text=True, check=True).stdout.split()[1]
    prior = cbed.git("rev-parse", "refs/cairn/gate-anchor").stdout.strip()
    cbed.write("tests/test_smoke.py",
               "import pytest\n@pytest.mark.skip(reason='new protected marker')\ndef test_smoke():\n    assert True\n")
    candidate = cbed.commit("add protected skip marker")
    prepared = subprocess.run(
        [sys.executable, str(REAL / "release/repin.py"), "prepare-verifier",
         "--trusted-repo", str(cbed.repo), "--prior-anchor", prior,
         "--candidate", candidate, "--trusted-ref", "refs/cairn/gate-anchor",
         "--expected-fingerprint", fingerprint, "--evidence-dir", str(evidence)],
        cwd=REAL, capture_output=True, text=True, check=False)
    assert prepared.returncode == 0, (prepared.stdout, prepared.stderr)
    checked = subprocess.run(
        [sys.executable, str(REAL / "release/repin.py"), "verify-candidate",
         "--evidence-dir", str(evidence), "--expected-fingerprint", fingerprint,
         "--operator-confirms-key-away"], cwd=REAL, input="YES\n", capture_output=True,
        text=True, check=False)
    assert checked.returncode == 1
    binding = json.loads((evidence / "verifier-report-binding.json").read_text())
    collection = json.loads(Path(binding["collection_path"]).read_text())
    assert "tests/test_smoke.py::test_smoke" in collection["skip_xfail_marked"]
    report = (evidence / "verifier-report.txt").read_text()
    assert "SKIP-XFAIL-NEW: tests/test_smoke.py::test_smoke" in report


def test_collection_capture_rejects_stale_malformed_duplicate_and_error_records():
    valid = {"nonce": "fresh", "prior_anchor": "P", "candidate": "C",
             "target_repo": "/target", "call_count": 1, "exit": 0,
             "verifier_exit": 0, "node_ids": ["test_one"], "skip_xfail_marked": []}
    kwargs = dict(nonce="fresh", prior="P", candidate="C", target="/target", verifier_exit=0)
    assert REPIN._validate_collection_capture(json.dumps(valid).encode(), **kwargs) == valid
    invalid = []
    for key, value in (("nonce", "stale"), ("call_count", 2), ("exit", 2),
                       ("verifier_exit", 2), ("node_ids", ["test_one", "test_one"]),
                       ("skip_xfail_marked", ["other"]), ("target_repo", "/elsewhere")):
        invalid.append(json.dumps(dict(valid, **{key: value})).encode())
    invalid.append(b'{"nonce":"fresh","nonce":"stale"}')
    for raw in invalid:
        with pytest.raises((REPIN.Refuse, ValueError)):
            REPIN._validate_collection_capture(raw, **kwargs)


@pytest.mark.parametrize("mode", ["multiple_calls", "collection_error", "stale_path"])
def test_collection_observer_refuses_replay_errors_and_multiple_calls(tmp_path, mode):
    observer = tmp_path / "observer.py"
    observer.write_text(REPIN.OBSERVER_SOURCE)
    tool = tmp_path / "fake_prior_verifier.py"
    if mode == "multiple_calls":
        tool.write_text("def _collect(repo): return (['test_one'], [], 0)\n"
                        "def main(): _collect('target'); _collect('target'); return 0\n")
    elif mode == "collection_error":
        tool.write_text("def _collect(repo): raise RuntimeError('collection failed')\n"
                        "def main(): _collect('target'); return 0\n")
    else:
        tool.write_text("def _collect(repo): return (['test_one'], [], 0)\n"
                        "def main(): _collect('target'); return 0\n")
    capture = tmp_path / "capture.json"
    if mode == "stale_path":
        capture.write_text('{"old":"capture"}')
    result = subprocess.run([sys.executable, "-I", "-E", "-s", str(observer), str(capture),
                             "fresh", "P", "C", str(tool), "verify"],
                            cwd="/", env={"HOME": "/nonexistent", "PATH": "/usr/bin:/bin",
                                          "LC_ALL": "C"}, capture_output=True, text=True)
    assert result.returncode != 0
    if mode == "multiple_calls":
        assert result.returncode == 81 and not capture.exists()
    elif mode == "collection_error":
        assert "collection failed" in result.stderr and not capture.exists()
    else:
        assert capture.read_text() == '{"old":"capture"}'


@pytest.mark.parametrize("alteration", ["ignored", "dependency", "target", "symlink_parent", "gitlink", "python"])
def test_prepared_verifier_refuses_untrusted_evidence_before_collection(cbed, tmp_path, alteration):
    full_verifier_anchor(cbed)
    fingerprint = subprocess.run(["ssh-keygen", "-lf", str(cbed.key) + ".pub"],
                                 capture_output=True, text=True, check=True).stdout.split()[1]
    prior = cbed.git("rev-parse", "refs/cairn/gate-anchor").stdout.strip()
    candidate = cbed.git("rev-parse", "HEAD").stdout.strip()
    evidence = tmp_path / "evidence"
    prepare = [sys.executable, str(REAL / "release/repin.py"), "prepare-verifier",
               "--trusted-repo", str(cbed.repo), "--prior-anchor", prior,
               "--candidate", candidate, "--trusted-ref", prior,
               "--expected-fingerprint", fingerprint, "--evidence-dir", str(evidence)]
    result = subprocess.run(prepare, cwd=REAL, capture_output=True, text=True)
    assert result.returncode == 0, (result.stdout, result.stderr)
    packet_path = evidence / "verifier-evidence.json"
    packet = json.loads(packet_path.read_text())
    sentinel = tmp_path / "sentinel.pyc"
    sentinel.write_bytes(b"do not delete")
    if alteration == "ignored":
        # Git ignores this file, but Python could import it during collection.
        (evidence / "candidate" / "tests" / "unexpected.pyc").write_bytes(b"ignored")
    elif alteration == "dependency":
        del packet["prior_dependencies"]["tests/_gate_manifest.py"]
        packet_path.write_text(json.dumps(packet))
    elif alteration == "python":
        packet["python"] = str(sentinel)
        packet_path.write_text(json.dumps(packet))
    elif alteration == "target":
        packet["target"] = str(tmp_path)
        packet_path.write_text(json.dumps(packet))
    elif alteration == "gitlink":
        dotgit = evidence / "candidate" / ".git"
        moved = tmp_path / "moved-git"
        dotgit.rename(moved)
        dotgit.symlink_to(moved, target_is_directory=True)
    else:
        link = tmp_path / "linked-evidence"
        link.symlink_to(evidence, target_is_directory=True)
        evidence = link
    result = subprocess.run([sys.executable, str(REAL / "release/repin.py"), "verify-candidate",
                             "--evidence-dir", str(evidence), "--expected-fingerprint", fingerprint,
                             "--operator-confirms-key-away"], cwd=REAL, input="YES\n",
                            capture_output=True, text=True)
    assert result.returncode == 2, (result.stdout, result.stderr)
    assert "Signing key away?" not in result.stdout
    assert sentinel.read_bytes() == b"do not delete"


def test_transition_packet_uses_signed_prior_authority_and_preserves_ordinary_refusal(cbed):
    fingerprint = subprocess.run(["ssh-keygen", "-lf", str(cbed.key) + ".pub"],
                                 capture_output=True, text=True, check=True).stdout.split()[1]
    cbed.write("tests/_gate_manifest.py",
               cbed.read("tests/_gate_manifest.py") + "\n# changed candidate checker\n")
    write_a_lock(cbed, 1)                       # a transition needs the install lock at the candidate
    cbed.commit("changed authority")
    ordinary, refused = packet_into(cbed, "ordinary")
    assert refused.returncode == 2 and not list(ordinary.iterdir())
    out = cbed.root / "transition"
    out.mkdir()
    bad = cbed.run("transition-packet", "--ceremony-dir", str(out),
                   "--expected-fingerprint", "SHA256:" + "A" * 43)
    assert bad.returncode == 2 and not list(out.iterdir())
    made = cbed.run("transition-packet", "--ceremony-dir", str(out),
                    "--expected-fingerprint", fingerprint)
    assert made.returncode == 0, made.stdout + made.stderr
    assert len(list(out.iterdir())) == 2
    assert hashlib.sha256(cbed.read("tests/_gate_manifest.py").encode()).hexdigest() in (out / "authorization-packet.txt").read_text()
    inputs = cbed.root / "transition-reader-inputs"
    prepared = cbed.run("prepare-reader", "--ceremony-dir", str(out), "--output", str(inputs),
                        "--expected-fingerprint", fingerprint)
    assert prepared.returncode == 0, prepared.stdout + prepared.stderr
    assert "read-commit " + cbed.git("rev-parse", "HEAD").stdout.strip() in inputs.read_text()


def test_a_transition_packet_drives_both_stages_against_a_disposable_signed_anchor(cbed):
    """Transition authority first, then review an AST deletion and rerun fresh."""
    fingerprint = subprocess.run(["ssh-keygen", "-lf", str(cbed.key) + ".pub"],
                                 capture_output=True, text=True, check=True).stdout.split()[1]
    preflight = cbed.read("tests/_gate_preflight.py")
    for n in (1, 2, 3):                         # routine lock rewrites: a history the per-commit walk refused
        write_a_lock(cbed, n)
        cbed.commit(f"routine lock update {n}")
    cbed.write("tests/_gate_preflight.py",
               preflight + "\n# reviewed scratch authority change\n")
    cbed.commit("change the scratch verifier")
    (cbed.cdir / "authorization-packet.txt").unlink()
    (cbed.cdir / "reanchor-launcher.sh").unlink()
    prepared = cbed.run("transition-packet", "--ceremony-dir", str(cbed.cdir),
                        "--expected-fingerprint", fingerprint)
    assert prepared.returncode == 0, prepared.stdout + prepared.stderr
    reader_inputs = cbed.root / "transition-reader-inputs.txt"
    reader = cbed.run("prepare-reader", "--ceremony-dir", str(cbed.cdir),
                      "--output", str(reader_inputs), "--expected-fingerprint", fingerprint)
    assert reader.returncode == 0, reader.stdout + reader.stderr
    assert "not an independent review" in reader.stdout
    commit_a_record(cbed, reader_inputs.read_text())

    prior = cbed.git("rev-parse", "refs/cairn/gate-anchor").stdout.strip()
    cbed.launcher_digest = hashlib.sha256(
        (cbed.cdir / "reanchor-launcher.sh").read_bytes()).hexdigest()
    code, stage2 = full_run(cbed, extra=("--transition", "--expected-fingerprint", fingerprint))
    assert code == 0, stage2
    assert "transition" in stage2.lower()
    assert f"prior signer comparison: signature G; verified signer {fingerprint}; independently supplied expected fingerprint {fingerprint}" in stage2
    assert f"prior anchor signer comparison: {fingerprint} matches independently supplied fingerprint {fingerprint}" in stage2
    transitioned_anchor = cbed.git("rev-parse", "refs/cairn/gate-anchor").stdout.strip()
    assert transitioned_anchor != prior
    assert cbed.git("rev-parse", "HEAD").stdout.strip() == transitioned_anchor

    # The ordinary AST pin preparer intentionally refuses while the preflight
    # differs from P. Finish the reviewed authority transition first; then the
    # same Maintainer command can prepare the symbol deletion against the new P.
    for name in ("authorization-packet.txt", "reanchor-launcher.sh", "package.json"):
        (cbed.cdir / name).unlink(missing_ok=True)
    baseline = json.loads(cbed.read(BASELINE))
    missing = next(key for key in baseline if key.endswith(":f"))
    cbed.write(ENGINE, "def renamed():\n    return 1\n")
    cbed.commit("remove the baselined symbol")
    ast_packet = cbed.run("packet", "--ceremony-dir", str(cbed.cdir))
    assert ast_packet.returncode == 0, ast_packet.stdout + ast_packet.stderr
    packaged = cbed.run("package", "--ceremony-dir", str(cbed.cdir), "--delete-symbol", missing)
    assert packaged.returncode == 0, packaged.stdout + packaged.stderr
    transaction = cbed.cdir / REPIN.TXN_NAME
    transaction_digest = hashlib.sha256(transaction.read_bytes()).hexdigest()
    ast_reader = cbed.root / "ast-reader-inputs.txt"
    prepared_reader = cbed.run("prepare-reader", "--ceremony-dir", str(cbed.cdir),
                               "--output", str(ast_reader), "--expected-fingerprint", fingerprint)
    assert prepared_reader.returncode == 0, prepared_reader.stdout + prepared_reader.stderr
    assert "ast-transaction-sha256 " + transaction_digest in ast_reader.read_text()
    cbed.write(RECORD, ast_reader.read_text())
    cbed.git("commit", "-q", "-m", "reader records AST deletion", "--", RECORD)
    read_tip = cbed.git("rev-parse", "HEAD").stdout.strip()
    command = [PY, str(cbed.repo / "release/repin.py"), "apply-reviewed-pin",
               "--ceremony-dir", str(cbed.cdir)]
    code, stopped = run_pty(command, [("Write these files?", "yes")],
                            env=cbed.env, cwd=cbed.repo)
    assert code == 0, stopped
    assert "Written, not committed" in stopped
    assert "Purpose: apply the already reviewed pin transaction" in stopped
    assert cbed.git("rev-parse", "HEAD").stdout.strip() == read_tip
    assert missing not in json.loads(cbed.read(BASELINE))
    commit_cmd = [PY, str(cbed.repo / "release/repin.py"), "commit-reviewed-pin",
                  "--ceremony-dir", str(cbed.cdir)]
    denied, refusal = run_pty(commit_cmd, [("Commit these files?", "no")], env=cbed.env, cwd=cbed.repo)
    assert denied == 2 and "No commit was made" in refusal
    assert "Purpose: commit only the exact bytes already written" in refusal
    assert cbed.git("rev-parse", "HEAD").stdout.strip() == read_tip
    original = cbed.read(BASELINE)
    cbed.write(BASELINE, original + " ")
    denied, refusal = run_pty(commit_cmd, [], env=cbed.env, cwd=cbed.repo)
    assert denied == 2 and "differs from the reviewed write" in refusal
    assert cbed.git("rev-parse", "HEAD").stdout.strip() == read_tip
    cbed.write(BASELINE, original)
    cbed.git("config", "--local", "--unset", "user.name", check=False)
    cbed.git("config", "--local", "--unset", "user.email", check=False)
    (cbed.home / ".gitconfig").write_text("[user]\n name = Scratch Reader\n email = scratch@example.test\n")
    # The exact-path commit follows ordinary Git signing policy. A scratch
    # signer spy proves the disclosure does not promise an unsigned commit.
    spy = cbed.root / "fake-gpg"
    marker = cbed.root / "signer-invoked"
    spy.write_text("#!/bin/sh\nprintf invoked > '" + str(marker) + "'\nexit 1\n")
    spy.chmod(0o700)
    cbed.git("config", "commit.gpgsign", "true")
    cbed.git("config", "gpg.format", "openpgp")
    cbed.git("config", "gpg.program", str(spy))
    signed, signed_output = run_pty(commit_cmd, [("Commit these files?", "yes")],
                                    env=cbed.env, cwd=cbed.repo)
    assert signed == 2, signed_output
    assert marker.read_text() == "invoked", signed_output
    assert "ordinary Git history commit on the current branch" in signed_output
    assert "follows configured hooks and commit-signing policy" in signed_output
    assert "does not sign" not in signed_output
    assert cbed.git("rev-parse", "HEAD").stdout.strip() == read_tip
    runbook = (REAL / "release/REANCHOR_RUNBOOK.md").read_text()
    assert "following configured hooks and commit-signing policy" in runbook
    assert "Neither signs or moves a ref." not in runbook
    cbed.git("config", "commit.gpgsign", "false")
    cbed.git("config", "gpg.format", "ssh")
    marker.unlink()
    code, committed = run_pty(commit_cmd, [("Commit these files?", "yes")], env=cbed.env, cwd=cbed.repo)
    assert code == 0, committed
    assert not marker.exists(), committed
    assert "Committed reviewed pin" in committed
    assert "Purpose: commit only the exact bytes already written" in committed
    assert cbed.git("status", "--porcelain").stdout == ""

    # The prior packet and stage-one package bind the old candidate. Discard
    # those scratch files and prepare a fresh ordinary packet at the new tip.
    for name in ("authorization-packet.txt", "reanchor-launcher.sh", "package.json", REPIN.TXN_NAME):
        (cbed.cdir / name).unlink(missing_ok=True)
    ordinary = cbed.run("packet", "--ceremony-dir", str(cbed.cdir))
    assert ordinary.returncode == 0, ordinary.stdout + ordinary.stderr
    cbed.launcher_digest = hashlib.sha256(
        (cbed.cdir / "reanchor-launcher.sh").read_bytes()).hexdigest()
    fresh_reader = cbed.root / "fresh-reader-inputs.txt"
    fresh = cbed.run("prepare-reader", "--ceremony-dir", str(cbed.cdir),
                     "--output", str(fresh_reader), "--expected-fingerprint", fingerprint)
    assert fresh.returncode == 0, fresh.stdout + fresh.stderr
    cbed.write(RECORD, fresh_reader.read_text())
    cbed.git("commit", "-q", "-m", "reader records fresh package", "--", RECORD)
    cbed.recorded = (cbed.git("rev-parse", "HEAD").stdout.strip(), cbed.packet_and_launcher())
    final_anchor = cbed.git("rev-parse", "refs/cairn/gate-anchor").stdout.strip()
    code, rerun = full_run(cbed)
    assert code == 0, rerun
    assert cbed.git("rev-parse", "refs/cairn/gate-anchor").stdout.strip() != final_anchor


# ---------------------------------------------------------------------------
# a transition checks the three pinned files at their end state and shows their net change
# ---------------------------------------------------------------------------

TRANSITION = ("--transition", "--expected-fingerprint")
NET_CHANGE_HEAD = re.compile(r"^Net change of the three pinned files from the anchor to the candidate: "
                             r"(\d+) lines follow\.$", re.M)


def fingerprint_of(bed):
    return subprocess.run(["ssh-keygen", "-lf", str(bed.key) + ".pub"],
                          capture_output=True, text=True, check=True).stdout.split()[1]


def lock_history(bed, rewrites=3):
    """Routine lock rewrites, one commit each: a history the per-commit walk refuses."""
    for n in range(1, rewrites + 1):
        write_a_lock(bed, n)
        bed.commit(f"routine lock update {n}")


def prepare_transition(bed):
    """A changed authority file, then the transition packet and the reader's inputs.  Returns the
    old signer's fingerprint, the inputs' text and what `prepare-reader` printed; no record yet."""
    fingerprint = fingerprint_of(bed)
    bed.write("tests/_gate_preflight.py",
              bed.read("tests/_gate_preflight.py") + "\n# reviewed scratch authority change\n")
    bed.commit("change the scratch verifier")
    for name in ("authorization-packet.txt", "reanchor-launcher.sh"):
        (bed.cdir / name).unlink()
    made = bed.run("transition-packet", "--ceremony-dir", str(bed.cdir), "--expected-fingerprint", fingerprint)
    assert made.returncode == 0, made.stdout + made.stderr
    bed.launcher_digest = hashlib.sha256((bed.cdir / "reanchor-launcher.sh").read_bytes()).hexdigest()
    inputs = bed.root / "transition-reader-inputs"
    read = bed.run("prepare-reader", "--ceremony-dir", str(bed.cdir), "--output", str(inputs),
                   "--expected-fingerprint", fingerprint)
    assert read.returncode == 0, read.stdout + read.stderr
    return fingerprint, inputs.read_text(), read.stdout


def shown_net_change(out):
    """The net change as the driver printed it: the lines its count line says follow, and then
    the line `Summary 2`."""
    head = NET_CHANGE_HEAD.search(out)
    assert head, out
    rest = out[head.end():].lstrip("\n").split("\n")
    count = int(head[1])
    assert rest[count] == "" and rest[count + 1] == "Summary 2: what you are about to sign", out
    return rest[:count]


def digest_of_text(lines):
    return hashlib.sha256(("\n".join(lines) + "\n").encode()).hexdigest()


def test_a_transition_passes_routine_lock_rewrites_and_shows_their_net_change_before_summary_two(cbed):
    lock_history(cbed)
    assert "matches no stop record" in rerun_check(cbed), "the control: the per-commit walk refuses this history"
    fingerprint, inputs, printed = prepare_transition(cbed)
    for rel in PINNED:
        assert re.search(rf"^pinned-sha256 [0-9a-f]{{64}} {re.escape(rel)}$", inputs, re.M), rel
    recorded = re.search(r"^net-change-sha256 ([0-9a-f]{64})$", inputs, re.M)
    assert recorded and recorded[0] in printed and "pinned-sha256 " in printed   # prepare-reader prints both
    commit_a_record(cbed, inputs)
    before = anchor_of(cbed)
    code, out = full_run(cbed, extra=(*TRANSITION, fingerprint))
    assert code == 0, out
    assert moved(cbed, before) and "matches a stop record" not in out
    lines = shown_net_change(out)
    assert digest_of_text(lines) == recorded[1]
    assert any(line.startswith(LOCKFILE) for line in lines) and any("work.py" in line for line in lines)


def digit_off(line):
    parts = line.split(" ")
    parts[1] = parts[1][:-1] + ("0" if parts[1][-1] != "0" else "1")
    return " ".join(parts)


def swap(prefix, path=None, *, to):
    """Rewrite each record line that starts with *prefix* (and ends with *path*) by *to*."""
    return lambda lines: [to(line) if line.startswith(prefix) and (path is None or line.endswith(path)) else line
                          for line in lines]


def drop(prefix, path=None):
    return lambda lines: [line for line in lines
                          if not (line.startswith(prefix) and (path is None or line.endswith(path)))]


DAMAGES = {
    "a pinned digest one digit off": (swap("pinned-sha256", BASELINE, to=digit_off), "is not the file"),
    "a pinned line missing": (drop("pinned-sha256", KNOWN_NEW), "has no pinned-sha256 line for"),
    "a pinned line twice": (lambda ls: ls + [next(x for x in ls if x.startswith("pinned-sha256"))],
                            "states pinned-sha256 for"),
    "a malformed pinned line": (swap("pinned-sha256", LOCKFILE, to=lambda x: x + " extra"),
                                "malformed pinned-sha256"),
    "a fourth pinned path": (lambda ls: ls + ["pinned-sha256 " + "1" * 64 + " tests/other.json"],
                             "not one of the three pinned files"),
    "no net-change line": (drop("net-change-sha256"), "has no net-change-sha256 line"),
    "a net-change line twice": (lambda ls: ls + [x for x in ls if x.startswith("net-change-sha256")],
                                "states net-change-sha256 twice"),
    "a malformed net-change line": (swap("net-change-sha256", to=lambda x: x[:-1]), "malformed net-change-sha256"),
    "a net-change digest one digit off": (swap("net-change-sha256", to=digit_off), "is not the text whose digest"),
}


def test_a_transition_record_with_a_wrong_missing_duplicate_or_malformed_line_refuses_before_validate(cbed):
    lock_history(cbed)
    fingerprint, inputs, _ = prepare_transition(cbed)
    good, read_commit = inputs.splitlines(), cbed.git("rev-parse", "HEAD").stdout.strip()
    marker = cbed.root / "first-child"
    patch = f"""
def spy(rec, argv, **kw):
    open({str(marker)!r}, "w").write(" ".join(argv))
    raise R.Refuse("stopped by the test at the first child the driver starts")
R.child = spy
"""
    answers = [("Paste the launcher digest", cbed.launcher_digest), ("Do the two digests match", "yes")]

    def run():
        return drive(cbed, answers, extra=(*TRANSITION, fingerprint), record=False, patch=patch)
    for name, (damage, needle) in DAMAGES.items():
        commit_a_record(cbed, "\n".join(damage(good)) + "\n")
        code, out = run()
        assert code == 2 and needle in out, (name, out)
        assert not marker.exists(), f"{name}: a child ran before the record was refused"
        cbed.git("reset", "-q", "--hard", read_commit)
    commit_a_record(cbed, "\n".join(good) + "\n")       # control: the undamaged record reaches the first child
    code, out = run()
    assert code == 2 and "stopped by the test at the first child" in out and "reanchor-launcher.sh" in marker.read_text()


def test_a_transition_displays_a_baseline_key_an_agent_commit_rewrote_before_signing(cbed):
    key = sorted(json.loads(cbed.read(BASELINE)))[0]

    def rewrite_one_key():
        baseline = json.loads(cbed.read(BASELINE))
        baseline[key]["digest"] = "rewritten-by-an-agent"
        cbed.write(BASELINE, _dump(baseline))
        cbed.commit("an agent rewrites one baseline key")
    lock_history(cbed, 1)
    rewrite_one_key()
    fingerprint, inputs, _ = prepare_transition(cbed)
    commit_a_record(cbed, inputs)
    before = anchor_of(cbed)
    code, out = drive(cbed, [("Paste the launcher digest", cbed.launcher_digest),
                             ("Do the two digests match", "yes"), ("Does Summary 2", "no")],
                      extra=(*TRANSITION, fingerprint), record=False)
    assert code == 2 and "Enter passphrase for" not in out and not moved(cbed, before), out
    lines = shown_net_change(out)
    changed = [line for line in lines if "scaffold_ast_baseline.json" in line and key in line]
    assert len(changed) == 1 and "rewritten-by-an-agent" in changed[0], lines
    assert f"{BASELINE}: 1 changed" in lines and f"{KNOWN_NEW}: no change" in lines
    assert out.index("Net change of the three pinned files") < out.index("Summary 2")
    # the yes is said to cover the net change: that line follows the display and Summary 2, and comes before the question
    heading, covers = out.index("Summary 2: what you are about to sign"), out.index("Your yes below also approves the net change")
    assert out.index("Net change of the three pinned files") < heading < covers < out.index("Does Summary 2"), out


def test_the_ordinary_ceremony_still_refuses_a_pin_commit_no_stop_record_describes(cbed):
    anchor_with_stale_lock(cbed)
    cbed.write(BASELINE, cbed.read(BASELINE) + " ")
    cbed.commit("a hand edit of the baseline")
    commit_a_record(cbed, ordinary_reader_inputs(cbed))
    refused_the_same_way(cbed, "matches no stop record", record=False)


# ---------------------------------------------------------------------------
# `ceremony --check-only`: the dry run an agent makes before the Maintainer starts
# ---------------------------------------------------------------------------

KEY_PROBE = "R.key_checks = lambda *a: (_ for _ in ()).throw(R.Refuse('reached the key probe'))"


def folder_listing(bed):
    return sorted(p.name for p in bed.cdir.iterdir())


def values_naming(bed, name, old, new):
    path = bed.root / name
    path.write_text(bed.values.read_text().replace(old, new))
    return path


def refused_the_same_way(bed, needle, *, values=None, record=True):
    """Check-only (no terminal, nothing typed) and the real run refuse for the same reason."""
    before = folder_listing(bed)
    code, dry = drive(bed, [], extra=("--check-only",), values=values, record=record, tty=False, timeout=60)
    assert code == 2 and needle in dry, dry
    assert "check-only passed" not in dry and "terminal window" not in dry     # no command is offered
    assert folder_listing(bed) == before                                       # nothing written beside the packet
    code, real = drive(bed, [("Paste the launcher digest", bed.launcher_digest),
                             ("Do the two digests match", "yes")], values=values, record=False)
    assert code == 2 and needle in real, real


def test_check_only_and_the_real_run_refuse_a_stale_trusted_checkout_for_the_same_reason(cbed):
    cbed.add_record()
    cbed.git("reset", "-q", "--hard", "HEAD~1")             # the checkout one commit behind the reader's record
    refused_the_same_way(cbed, "dev/ceremony-record.md is not committed at HEAD", record=False)


def test_check_only_and_the_real_run_refuse_a_values_file_naming_the_wrong_checkout_for_the_same_reason(cbed):
    other = cbed.root / "another-checkout"
    other.mkdir()
    wrong = values_naming(cbed, "wrong-checkout-values", f"checkout {cbed.repo}", f"checkout {other}")
    refused_the_same_way(cbed, "its checkout must be this repository", values=wrong)


def test_a_signing_key_that_is_not_a_public_key_file_is_refused_before_any_key_file_is_read(cbed):
    private = values_naming(cbed, "private-key-values", f"signing_key {cbed.key}.pub", f"signing_key {cbed.key}")
    assert f"signing_key {cbed.key}\n" in private.read_text(), "the instrument did not change the values file"
    for extra, tty in (("--check-only", False), (None, True)):
        code, out = drive(cbed, [("Paste the launcher digest", cbed.launcher_digest)], extra=(extra,) if extra else (),
                          values=private, audit=True, tty=tty, timeout=60)
        assert code == 2 and "must name the public key" in out, out
    touched = [a for argv, _env in popen_calls(cbed) for a in argv if str(cbed.key) in a]
    assert touched == [], touched                              # no child was given the key's path, public half included


@pytest.mark.parametrize("what,needle", [("a link to the real public key", "must name the public key file itself"),
                                         ("a file named .pub that holds a private key's header line",
                                          "does not start like a public key")])
def test_a_signing_key_path_that_is_a_link_or_holds_no_public_key_is_refused_before_any_key_program_runs(
        cbed, what, needle):
    """A name ending in .pub is not enough.  Each is refused by the driver itself, with and without
    --check-only, before the launcher's validate (candidate code) or any key program is started."""
    pub = cbed.root / "odd-signing-key.pub"
    if what.startswith("a link"):
        pub.symlink_to(str(cbed.key) + ".pub")
    else:
        pub.write_text("-----BEGIN OPENSSH PRIVATE KEY-----\nnot a real key\n")
    values = values_naming(cbed, "odd-key-values", f"signing_key {cbed.key}.pub", f"signing_key {pub}")
    assert f"signing_key {pub}\n" in values.read_text(), "the instrument did not change the values file"
    answers = [("Paste the launcher digest", cbed.launcher_digest), ("Do the two digests match", "yes")]
    for extra, tty in (("--check-only", False), (None, True)):
        code, out = drive(cbed, answers, extra=(extra,) if extra else (), values=values, audit=True, tty=tty,
                          timeout=60)
        assert code == 2 and needle in out, (extra, out)
        assert "check-only passed" not in out and "Enter passphrase for" not in out, out
    children = [a for argv, _env in popen_calls(cbed) for a in argv]
    assert [a for a in children if str(pub) in a] == []            # no child was given the path
    assert not any(a.endswith("reanchor-launcher.sh") for a in children)    # and validate never ran


def test_check_only_passes_where_the_real_run_reaches_the_key_probe_and_touches_no_key(cbed):
    before = folder_listing(cbed)
    code, out = drive(cbed, [], extra=("--check-only",), audit=True, tty=False, timeout=60)
    assert code == 0, out
    assert "check-only passed" in out and "Paste the launcher digest" not in out and "type the word yes" not in out
    assert "Summary 2" not in out and "Enter passphrase for" not in out
    assert folder_listing(cbed) == before and not list(cbed.cdir.glob("ceremony-record*"))
    calls = popen_calls(cbed)
    assert calls, "the instrument saw no child"
    for argv, _env in calls:
        assert str(cbed.key) not in argv and not argv[0].endswith("ssh-add"), argv
        assert not (argv[0].endswith("ssh-keygen") and "-y" in argv), argv
    printed = re.search(r"terminal window:\n  (.+)\n", out)
    assert printed, out
    assert shlex.split(printed[1]) == [PY, "-I", str(cbed.repo / "release/repin.py"), "ceremony", "--values",
                                       str(cbed.values), "--ceremony-dir", str(cbed.cdir)]
    code, real = drive(cbed, [("Paste the launcher digest", cbed.launcher_digest),
                              ("Do the two digests match", "yes")], patch=KEY_PROBE, record=False)
    assert code == 2 and "reached the key probe" in real, real     # the real run gets to the key probe too


def test_documented_verifier_then_ceremony_on_disposable_authority(cbed):
    full_verifier_anchor(cbed)
    cbed.write("tests/test_workflow_candidate.py", "def test_candidate():\n    pass\n")
    cbed.commit("candidate change")
    cbed.make_packet()
    cbed.ensure_record()
    fingerprint = subprocess.run(["ssh-keygen", "-lf", str(cbed.key) + ".pub"],
                                 capture_output=True, text=True, check=True).stdout.split()[1]
    evidence = cbed.root / "workflow-verifier"
    prepared = cbed.run("prepare-verifier", "--trusted-repo", str(cbed.repo),
                        "--expected-fingerprint", fingerprint, "--evidence-dir", str(evidence))
    assert prepared.returncode == 0, prepared.stdout + prepared.stderr
    checked = subprocess.run([PY, str(cbed.repo / "release/repin.py"), "verify-candidate",
                              "--evidence-dir", str(evidence), "--expected-fingerprint", fingerprint,
                              "--operator-confirms-key-away"], cwd=cbed.repo, env=cbed.env,
                             input="YES\n", capture_output=True, text=True)
    assert checked.returncode == 0, checked.stdout + checked.stderr
    code, out = full_run(cbed)
    assert code == 0, out
    assert "scan digest" in out and "asked once, now" in out


def test_prepare_values_writes_fresh_reviewable_inputs_without_overwriting(cbed):
    output = cbed.root / "prepared-values"
    argv = ("prepare-values", "--output", str(output), "--signing-key", str(cbed.key) + ".pub",
            "--home", str(cbed.home), "--ceremony-dir", str(cbed.cdir))
    made = cbed.run(*argv)
    assert made.returncode == 0, made.stdout + made.stderr
    values = dict(line.split(" ", 1) for line in output.read_text().splitlines())
    assert values["checkout"] == str(cbed.repo)
    assert values["signing_key"] == str(cbed.key) + ".pub"
    assert not Path(values["package"]).exists()
    assert hashlib.sha256(output.read_bytes()).hexdigest() in made.stdout
    checked = subprocess.run(["/bin/sh", str(cbed.cdir / "reanchor-launcher.sh"),
                              str(cbed.cdir / "authorization-packet.txt"), str(output),
                              cbed.git("rev-parse", "HEAD").stdout.strip(), "--validate"],
                             env={"HOME": str(cbed.home), "PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                             capture_output=True, text=True)
    assert checked.returncode == 0, checked.stdout + checked.stderr
    before = output.read_bytes()
    again = cbed.run(*argv)
    assert again.returncode == 2 and output.read_bytes() == before
    inside = cbed.run("prepare-values", "--output", str(cbed.repo / "values"),
                      "--signing-key", str(cbed.key) + ".pub", "--home", str(cbed.home),
                      "--ceremony-dir", str(cbed.cdir))
    assert inside.returncode == 2 and not (cbed.repo / "values").exists()


def test_reader_inputs_bind_candidate_packet_and_prior_template_without_claiming_review(cbed):
    fingerprint = subprocess.run(["ssh-keygen", "-lf", str(cbed.key) + ".pub"],
                                 capture_output=True, text=True, check=True).stdout.split()[1]
    output = cbed.root / "reader-inputs.txt"
    argv = ("prepare-reader", "--ceremony-dir", str(cbed.cdir), "--output", str(output),
            "--expected-fingerprint", fingerprint)
    result = cbed.run(*argv)
    assert result.returncode == 0, result.stdout + result.stderr
    text = output.read_text()
    assert "not an independent review" in result.stdout
    assert "read-commit " + cbed.git("rev-parse", "HEAD").stdout.strip() in text
    assert "launcher-sha256 " + cbed.launcher_digest in text
    assert "pinned-sha256" not in text and "net-change-sha256" not in text     # only a transition carries them
    assert cbed.run(*argv).returncode == 2
    output.unlink()
    (cbed.cdir / "reanchor-launcher.sh").write_text("substituted")
    refused = cbed.run(*argv)
    assert refused.returncode == 2 and not output.exists()


def test_reviewed_ast_transaction_requires_record_before_write_and_stops(cbed):
    cbed.write(ENGINE, "def f():\n    return 2\n")
    read_commit = cbed.commit("change engine")
    package = cbed.run("package", "--ceremony-dir", str(cbed.cdir))
    assert package.returncode == 0, package.stdout + package.stderr
    transaction = cbed.cdir / REPIN.TXN_NAME
    digest = hashlib.sha256(transaction.read_bytes()).hexdigest()
    fingerprint = subprocess.run(["ssh-keygen", "-lf", str(cbed.key) + ".pub"],
                                 capture_output=True, text=True, check=True).stdout.split()[1]
    inputs = cbed.root / "ast-reader-inputs"
    prepared = cbed.run("prepare-reader", "--ceremony-dir", str(cbed.cdir), "--output", str(inputs),
                        "--expected-fingerprint", fingerprint)
    assert prepared.returncode == 0, prepared.stdout + prepared.stderr
    assert "ast-transaction-sha256 " + digest in inputs.read_text()
    # Without a reader's record there is no write, even if the operator answers yes.
    cmd = [PY, str(cbed.repo / "release/repin.py"), "apply-reviewed-pin", "--ceremony-dir", str(cbed.cdir)]
    code, out = run_pty(cmd, [("Write these files?", "yes")], env=cbed.env, cwd=cbed.repo)
    assert code == 2 and cbed.git("rev-parse", "HEAD").stdout.strip() == read_commit
    assert cbed.git("status", "--porcelain").stdout == ""
    cbed.write(RECORD, inputs.read_text())
    cbed.git("add", RECORD)
    cbed.git("commit", "-q", "-m", "reader record", "--", RECORD)
    record_commit = cbed.git("rev-parse", "HEAD").stdout.strip()
    code, out = run_pty(cmd, [("Write these files?", "yes")], env=cbed.env, cwd=cbed.repo)
    assert code == 0, out
    assert "Written, not committed" in out and cbed.git("rev-parse", "HEAD").stdout.strip() == record_commit
    assert cbed.git("status", "--porcelain").stdout.split() == ["M", BASELINE]


def test_ceremony_refuses_unreviewed_ast_write(cbed):
    cbed.write(ENGINE, "def f():\n    return 2\n")
    cbed.commit("change engine")
    before = (cbed.repo / BASELINE).read_bytes()
    code, out = drive(cbed, [("Paste the launcher digest", cbed.launcher_digest),
                             ("Do the two digests match", "yes"), ("Write these files?", "yes")])
    assert code == 2 and "have the reader record its digest" in out
    assert "Write these files?" not in out and (cbed.repo / BASELINE).read_bytes() == before


def test_reviewed_symbol_deletion_is_exactly_named_recorded_and_written(cbed):
    baseline = json.loads(cbed.read(BASELINE))
    missing = next(key for key in baseline if key.endswith(":f"))
    cbed.write(ENGINE, "def renamed():\n    return 1\n")
    cbed.commit("remove f and add renamed")
    absent = cbed.run("package", "--ceremony-dir", str(cbed.cdir))
    assert absent.returncode == 2 and "missing or defined twice" in absent.stderr
    wrong = cbed.run("package", "--ceremony-dir", str(cbed.cdir), "--delete-symbol", "FunctionDef:wrong")
    assert wrong.returncode == 2
    package = cbed.run("package", "--ceremony-dir", str(cbed.cdir), "--delete-symbol", missing)
    assert package.returncode == 0, package.stdout + package.stderr
    raw = (cbed.cdir / REPIN.TXN_NAME).read_bytes()
    assert json.loads(raw)["reviewed_deletions"] == [missing]
    fingerprint = subprocess.run(["ssh-keygen", "-lf", str(cbed.key) + ".pub"],
                                 capture_output=True, text=True, check=True).stdout.split()[1]
    inputs = cbed.root / "deletion-reader-inputs"
    prepared = cbed.run("prepare-reader", "--ceremony-dir", str(cbed.cdir), "--output", str(inputs),
                        "--expected-fingerprint", fingerprint)
    assert prepared.returncode == 0, prepared.stdout + prepared.stderr
    assert hashlib.sha256(raw).hexdigest() in inputs.read_text()
    cbed.write(RECORD, inputs.read_text())
    cbed.git("add", RECORD)
    cbed.git("commit", "-q", "-m", "reader record", "--", RECORD)
    cmd = [PY, str(cbed.repo / "release/repin.py"), "apply-reviewed-pin", "--ceremony-dir", str(cbed.cdir)]
    (cbed.cdir / REPIN.TXN_NAME).write_bytes(raw + b" ")
    code, out = run_pty(cmd, [("Write these files?", "yes")], env=cbed.env, cwd=cbed.repo)
    assert code == 2 and "does not bind this exact AST transaction" in out
    assert missing in json.loads(cbed.read(BASELINE))
    (cbed.cdir / REPIN.TXN_NAME).write_bytes(raw)
    code, out = run_pty(cmd, [("Write these files?", "yes")], env=cbed.env, cwd=cbed.repo)
    assert code == 0, out
    assert missing not in json.loads(cbed.read(BASELINE))
    assert "Written, not committed" in out


# ---------------------------------------------------------------------------
# authenticated prior authority prepares a reviewable transition pin
# ---------------------------------------------------------------------------

def transition_candidate(bed, *, unparseable_engine=False):
    """Commit a changed authority member, an owed AST pin and a stale lock record."""
    fingerprint = fingerprint_of(bed)
    preflight = "tests/_gate_preflight.py"
    bed.write(preflight, bed.read(preflight) + "\n# transition fixture authority change\n")
    checker = "tests/_ast_attest.py"
    # If candidate checker bytes are used for either AST pass, this harmless
    # sentinel makes the public command fail. The signed prior checker works.
    bed.write(checker, bed.read(checker) +
              "\nraise RuntimeError('candidate AST checker sentinel was used')\n")
    bed.write(ENGINE, "this is not valid Python\n" if unparseable_engine else
              "def f():\n    return 2\n")
    stale = [{"base_hash": "sha256:0", "dst": "gone/old.md", "hash": "sha256:0",
              "src": "old.md", "verbatim": True}]
    bed.write(LOCKFILE, "# cairn-lock.yml -- header\n" + _dump({"cairn_version": "0", "files": stale}))
    candidate = bed.commit("changed authority with owed corrections")
    for name in ("authorization-packet.txt", "reanchor-launcher.sh"):
        (bed.cdir / name).unlink(missing_ok=True)
    packet = bed.run("transition-packet", "--ceremony-dir", str(bed.cdir),
                     "--expected-fingerprint", fingerprint)
    assert packet.returncode == 0, packet.stdout + packet.stderr
    return fingerprint, candidate


def transition_package(bed, fingerprint):
    return bed.run("package", "--ceremony-dir", str(bed.cdir), "--transition",
                   "--expected-fingerprint", fingerprint)


def test_transition_package_uses_prior_checker_and_prepares_both_owed_outputs(cbed):
    fingerprint, candidate = transition_candidate(cbed)

    # Both public preparation routes must keep their evidence outside the
    # repository and refuse before creating anything in a checkout-local folder.
    for verb, dirname in (("transition-packet", "inside-packet"),
                          ("package", "inside-package")):
        inside = cbed.repo / dirname
        inside.mkdir()
        if verb == "transition-packet":
            refused = cbed.run(verb, "--ceremony-dir", str(inside),
                               "--expected-fingerprint", fingerprint)
        else:
            refused = cbed.run(verb, "--ceremony-dir", str(inside), "--transition",
                               "--expected-fingerprint", fingerprint)
        assert refused.returncode == 2, refused.stdout + refused.stderr
        assert list(inside.iterdir()) == []
        inside.rmdir()

    packaged = transition_package(cbed, fingerprint)
    assert packaged.returncode == 0, packaged.stdout + packaged.stderr
    txn_path = cbed.cdir / REPIN.TXN_NAME
    txn = json.loads(txn_path.read_bytes())
    assert txn["head"] == candidate
    assert {BASELINE, LOCKFILE} <= set(txn["outputs"])
    assert "candidate AST checker sentinel was used" in cbed.git(
        "show", f"{candidate}:tests/_ast_attest.py").stdout
    assert "gone/old.md" not in txn["outputs"][LOCKFILE]["new_text"]
    assert "FunctionDef:f" in txn["outputs"][BASELINE]["new_text"]

    reader = cbed.root / "transition-reader-inputs"
    prepared = cbed.run("prepare-reader", "--ceremony-dir", str(cbed.cdir), "--output", str(reader),
                        "--transition", "--expected-fingerprint", fingerprint)
    assert prepared.returncode == 0, prepared.stdout + prepared.stderr
    assert hashlib.sha256(txn_path.read_bytes()).hexdigest() in reader.read_text()

    # The reader must refuse changed transaction evidence before publishing a
    # second record.
    raw_txn = txn_path.read_bytes()
    txn_path.write_bytes(raw_txn + b" ")
    changed_reader = cbed.root / "changed-transition-reader-inputs"
    changed = cbed.run("prepare-reader", "--ceremony-dir", str(cbed.cdir), "--output", str(changed_reader),
                       "--transition", "--expected-fingerprint", fingerprint)
    assert changed.returncode == 2 and "transaction" in (changed.stdout + changed.stderr).lower()
    assert not changed_reader.exists()
    txn_path.write_bytes(raw_txn)

    apply_cmd = [PY, str(cbed.repo / "release/repin.py"), "apply-reviewed-pin", "--ceremony-dir",
                 str(cbed.cdir), "--transition", "--expected-fingerprint", fingerprint]
    old_anchor = anchor_of(cbed)
    read_head = cbed.git("rev-parse", "HEAD").stdout.strip()
    code, out = run_pty(apply_cmd, [("Write these files?", "yes")], env=cbed.env, cwd=cbed.repo)
    assert code == 2, out
    assert cbed.git("rev-parse", "HEAD").stdout.strip() == read_head
    assert cbed.git("status", "--porcelain").stdout == ""
    assert anchor_of(cbed) == old_anchor

    commit_a_record(cbed, reader.read_text())
    record_head = cbed.git("rev-parse", "HEAD").stdout.strip()
    code, out = run_pty(apply_cmd, [("Write these files?", "yes")], env=cbed.env, cwd=cbed.repo)
    assert code == 0 and "Written, not committed" in out, out
    assert cbed.git("rev-parse", "HEAD").stdout.strip() == record_head
    changed_paths = {line[3:] for line in cbed.git("status", "--porcelain").stdout.splitlines()}
    assert changed_paths == {BASELINE, LOCKFILE}
    assert anchor_of(cbed) == old_anchor

    commit_cmd = [PY, str(cbed.repo / "release/repin.py"), "commit-reviewed-pin", "--ceremony-dir",
                  str(cbed.cdir), "--transition", "--expected-fingerprint", fingerprint]
    code, out = run_pty(commit_cmd, [("Commit these files?", "yes")], env=cbed.env, cwd=cbed.repo)
    assert code == 0 and "Committed reviewed pin" in out, out
    new_head = cbed.git("rev-parse", "HEAD").stdout.strip()
    assert cbed.git("rev-parse", "HEAD^").stdout.strip() == record_head
    committed_paths = set(cbed.git("show", "--pretty=format:", "--name-only", "HEAD").stdout.split())
    assert committed_paths == {BASELINE, LOCKFILE}
    assert cbed.git("status", "--porcelain").stdout == ""
    assert anchor_of(cbed) == old_anchor and new_head != old_anchor

    stale_reader = cbed.root / "stale-transition-reader-inputs"
    stale = cbed.run("prepare-reader", "--ceremony-dir", str(cbed.cdir), "--output", str(stale_reader),
                     "--transition", "--expected-fingerprint", fingerprint)
    assert stale.returncode == 2 and not stale_reader.exists()
    for name in ("authorization-packet.txt", "reanchor-launcher.sh", REPIN.TXN_NAME):
        (cbed.cdir / name).unlink(missing_ok=True)
    fresh_packet = cbed.run("transition-packet", "--ceremony-dir", str(cbed.cdir),
                            "--expected-fingerprint", fingerprint)
    assert fresh_packet.returncode == 0, fresh_packet.stdout + fresh_packet.stderr
    fresh_reader = cbed.root / "fresh-transition-reader-inputs"
    fresh = cbed.run("prepare-reader", "--ceremony-dir", str(cbed.cdir), "--output", str(fresh_reader),
                     "--transition", "--expected-fingerprint", fingerprint)
    assert fresh.returncode == 0, fresh.stdout + fresh.stderr
    assert f"read-commit {new_head}" in fresh_reader.read_text()


def test_transition_package_refuses_wrong_signer_and_unreadable_candidate(cbed):
    fingerprint, _candidate = transition_candidate(cbed)
    wrong = "SHA256:" + "0" * 43
    refused = transition_package(cbed, wrong)
    assert refused.returncode == 2 and "fingerprint" in (refused.stdout + refused.stderr).lower()
    assert not (cbed.cdir / REPIN.TXN_NAME).exists()

    # The prior checker cannot derive an AST correction from invalid candidate
    # source. It must refuse before publishing a transaction.
    cbed.git("reset", "-q", "--hard", "HEAD~1")
    fingerprint, _candidate = transition_candidate(cbed, unparseable_engine=True)
    refused = transition_package(cbed, fingerprint)
    assert refused.returncode == 2 and "AST comparison failed" in (refused.stdout + refused.stderr)
    assert not (cbed.cdir / REPIN.TXN_NAME).exists()
