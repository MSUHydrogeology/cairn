# Security

<!-- promises: Tells reporters how to disclose a vulnerability privately and identifies the supported security surfaces. -->

Cairn is a **methodology** — mostly prose (doctrine, templates, docs) plus
a small set of stdlib-only Python tools. This file is the public,
maintainer-facing security statement; the operational rules live in
[`install/SAFETY.md`](install/SAFETY.md) and the release-provenance
controls in [`install/PROVENANCE.md`](install/PROVENANCE.md).

## The threat model in one paragraph

Cairn's templates and doctrine are **forked into an adopter's repository
and auto-loaded by their AI agents as governing instructions** — Cairn is,
in effect, a *supply chain of agent-executed instructions*, and an upstream
compromise has a downstream blast radius across every adopter. So **template
integrity is a security property**, defended in four layers: release
provenance (which Cairn did I install?), source-integrity review *by file
class*, generated-output scanning (the artifact agents actually read), and
executable hardening of the shipped Python. The content scanner is a
**witness, not a proof** — it forces human review, it does not certify
safety. Full detail: `install/SAFETY.md` (Rules 7–8).

## Supported versions

Security fixes target the **latest released minor** and the `master` branch.
Adopters should **scaffold from a released tag, not an arbitrary branch**
(`install/PROVENANCE.md`). For a stable official release, they can choose the
ordinary route, which trusts the distribution channel without checking a
signature, or the optional stronger route, which verifies the signed tag
against independently checked fingerprints. Both record the selected full
commit for a Git-backed install or upgrade; neither changes Cairn's own
publisher signing, testing or publication requirements. Pull doctrine forward
via the documented upgrade path rather than copying ad hoc.

## Reporting a vulnerability

Submit suspected vulnerabilities through
[GitHub's private vulnerability reporting form](https://github.com/MSUHydrogeology/cairn/security/advisories/new).
Do not open a public issue for an unfixed vulnerability. This includes a hidden
instruction in a template, a way to make the scaffold write outside its target,
a bypass of the SSRF / content-integrity guards, or anything that could subvert
a downstream adopter's agents. Include a reproducer where possible.

## What an adopter should *not* trust blindly

* **A bootstrap profile from a third party.** The scaffold substitutes
  profile token values verbatim into agent-loaded files — treat a profile as
  **operationally-trusted input**: review it as code, diff it against the
  generated output, never run an unreviewed third-party profile
  (`SAFETY.md` Rule 8).
* **An unverified shipped script.** Run the shipped tools through a trusted
  interpreter — **`python scripts/x.py`**, never `./scripts/x.py` — so a
  hijacked `PATH` cannot substitute a shebang interpreter in a shared CI
  environment. After pulling or upgrading, confirm the installed tree still
  matches its recorded install: **from a trusted Cairn checkout / release,
  run `python <cairn>/install/verify_integrity.py --target <your-repo>`** —
  a fail-closed SHA-256 comparison with **your own `dev/.cairn/cairn-lock.yml`**
  for installed files that the integrity policy hash-checks. For example,
  Cairn records your [project changelog](install/UPGRADE.md#if-a-new-changelogmd-meets-your-existing-history)
  without hash-checking its content. The check detects changes to the files it covers;
  it is **not** tamper evidence, because the lockfile lives inside the tree being
  checked — an actor who rewrites a file and regenerates the lockfile over it
  verifies as `OK`. (Integrity
  verification is a Cairn-bootstrap operation run against your repo, like
  `scaffold` / `upgrade` — the verifier ships with Cairn's bootstrap, not
  into your tree.)
* **A clean scanner run as proof.** A clean `check_cairn` / content scan plus
  a by-class human injection review is the bar; the scanner alone never
  certifies a template safe.

## Release security checklist

*This checklist and the section after it describe how Cairn's own maintainers
release Cairn. They are not part of installing
or upgrading Cairn. The verification steps for an adopter are in
[`install/PROVENANCE.md`](install/PROVENANCE.md); the install and upgrade
steps are in [`install/BOOTSTRAP.md`](install/BOOTSTRAP.md) and
[`install/UPGRADE.md`](install/UPGRADE.md).*

The [release process](https://github.com/MSUHydrogeology/cairn/blob/master/dev/release/RELEASE_PROCESS.md#241-checks-to-run) requires
green test graphs on Mac, Linux and Windows. Each host also runs a shuffled
spot check for quality control. The independent documentation and quality
checks and two scans from the clean Mac release clone are also required:

```bash
python -B dev/release/security_check.py --bandit <full-candidate-commit>
python -B dev/release/security_check.py --cut-sweep <full-candidate-commit>
```

Use Python 3.13. Bandit checks shipped Python in a detached checkout whose
bytes are checked against the candidate before and after use. Missing
Bandit, incomplete results, blocking findings and stale allowlist entries
stop the cut. The portable sweep checks the candidate tree and the branches
and tags in the release clone. Only a complete, clean scan passes.

Keep the graph verdicts as the test evidence. Record the security scan
results and the full commit they checked in the release notes before push
and signing.

### Where the release checklist depends on the Maintainer

The tools check their inputs and report outcomes. The Maintainer runs the
checks and records their results. Three limits apply:

* **Omission is possible.** The Maintainer triggers the checks before the tag.
  Cairn has no CI, mandatory hook or tag wrapper for this step.
* **No self-authentication.** The command does not verify its own bytes or its
  own process. A modified `dev/release/security_check.py` reports whatever it
  was modified to report.
* **No cryptographic binding to the tag.** The Maintainer matches the commit
  printed by the checks to the one in the signed tag and records it in the
  release notes.

Cairn will not pretend to mechanize the Maintainer's act, so these are named
rather than papered over with machinery that would only move the trust one
step. **They expire — and this becomes a real gap needing real
machinery — on any of:** a second release Maintainer; accepting release-path
contributions from outside the trusted set; adding forge automation that can
cut or publish a tag; or a check being missed in practice even once.

## The release-signing key

The Maintainer signs each release tag, and adopters verify it
([`install/PROVENANCE.md`](install/PROVENANCE.md)). The signature covers every
byte of the release. Use a key that does nothing else: encrypted at rest,
added to no agent while the release is checked, and used for no other purpose,
above all not the key you authenticate to a forge with. An `~/.ssh/config` with
`AddKeysToAgent yes` (or macOS `UseKeychain yes`) for that key re-adds it to the
agent on every use, so check those settings before signing. Only the public half
is ever committed (`dev/.cairn/allowed_signers`); a new key's public half is
committed there before it signs anything, and published on both channels. Key creation and all
private-key handling are the Maintainer's; no automated agent generates, moves,
encrypts or loads it.

Signing authenticates a key, not a person or a process. This posture is dated
to the solo trusted-contributor model and expires when the checkout is not
solely Maintainer-controlled or another human gains ordinary write authority;
at that point branch and forge authorization need a new design.

## Documented residual risks (consciously accepted)

Recorded so a reviewer can tell *known and accepted* from *missed*, under the
stated threat model (no concurrent-filesystem attacker; no untrusted code
path):

* **`scaffold.py` write TOCTOU** — a small window between the
  `_assert_safe_write` containment check and the write; defense-in-depth
  only.
* **`check_cairn.py` `importlib` composition** — it loads sibling tools from
  **fixed, script-relative** paths (a deliberate dogfood), not from user
  input; not a dynamic-exec vector.
* **`link_check.py --check-external` DNS-rebind** — the SSRF guard validates
  each hop's resolved address against an `is_global` allowlist, but a
  rebinding resolver could change the answer between the check and
  `urllib`'s own connect. The probe is opt-in/off-by-default and blind (HEAD,
  response discarded); the residual is documented on the flag.
* **A linked `.claude` in an adopter's project is tolerated** (the Maintainer's
  decision, 2026-11-30) — when `.claude` is a link or not a folder, the
  installer and upgrade write nothing through or beside it and warn, and the
  install reports success. Claude Code then loads skills, settings and hooks
  from the link's target, which may lie outside the project and outside
  review. Restoring a refusal there is a contract change, not a fix.
* **Lifecycle orientation escaping constrains shape, not meaning.** Externally
  sourced fields cannot create control sequences or imitate the stream's line
  and section grammar, but printable text is unchanged. An escaped payload is
  still legible, and an AI model may still interpret instructions contained in
  that one-line string.
* **Lifecycle relay coverage is deliberately partial.** Lifecycle relay coverage
  is limited to the relays found in review. Child-tool output relayed by
  `session.py` is escaped line by line. Git-derived lines are escaped but not
  length-capped. Invalid UTF-8 is replaced or degrades to `(no status line)`. A
  relay added later is covered only if it uses the same encoder.
