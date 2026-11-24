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

Security fixes target the **latest released minor** and the `main` branch.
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
  a fail-closed SHA-256 check of every file in your tree against the hashes
  **your own `dev/.cairn/cairn-lock.yml` records**, flagging any file that has
  changed since that lockfile was written. It detects *unilateral* modification;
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

*This checklist and the sections after it, through "Residuals, accepted and
dated", describe how Cairn's own maintainers release Cairn and authorize changes
to its own gate files (the re-anchor ceremony). They are not part of installing
or upgrading Cairn. The verification steps for an adopter are in
[`install/PROVENANCE.md`](install/PROVENANCE.md); the install and upgrade
steps are in [`install/BOOTSTRAP.md`](install/BOOTSTRAP.md) and
[`install/UPGRADE.md`](install/UPGRADE.md).*

**The local runs stay incomplete until the Maintainer joins Mac and Windows.**

Run the committed check independently on native Mac and Windows, using a new
absolute record path outside each checkout:

```bash
python release/security_check.py --record /absolute/path/mac.json
python release/security_check.py --record /absolute/path/windows.json
```

Each successful local run prints `INCOMPLETE` and exits 5. The exit means the
local evidence is ready for joining; child pytest exit 5 still means no tests
were collected and fails the local run. At the final release candidate SHA,
the Maintainer runs the same committed checker from its clean checkout:

```bash
python release/security_check.py --join /absolute/path/mac.json /absolute/path/windows.json
```

Only this join can print `PASS`. Attach both local records and the joined output
to the existing release notes. Keep all three at the named final commit.

This is the **fail-closed** release gate. It is the whole **locally
machine-checkable** bar — not a first item in a list a Maintainer then has to
remember the rest of. (It is not the *whole* release bar: the contained floor
check `install/container/floor-gate.sh`, the release-authenticity ceremony,
and the by-hand review items are separate Maintainer-run steps that this
command does **not** dispatch.) Four phases; phase 1 stops the command, and
phases 2–4 are all attempted even after one fails, so a single run yields a
complete repair list:

1. **Repository state.** The invocation must name the checkout root, the
   worktree must be clean of tracked **and untracked** changes, and `HEAD`
   must resolve to a full commit id. The checking phases execute from a
   temporary detached worktree materialized directly from that commit's Git
   blobs and byte-verified before and after use, so ignored repository files
   and checkout filters cannot influence the verdict. The operator checkout
   is re-checked after the phases, so a candidate that changed mid-run cannot
   be reported as clean.
2. **Bandit + `check_cairn`.** Unlike the dev test (which skips locally when
   Bandit is absent), this **fails** if Bandit is missing, errors, reports a
   file it could not open, reports any unallowlisted MEDIUM+ finding over the
   shipped Python surface — every file the scaffold ships **byte-for-byte** as
   Python — or carries an allowlist entry the scan no longer reports at
   MEDIUM+ (a suppression that suppresses nothing is deleted, not kept).
3. **The engine suite in default order.** The shipped-only `tests` selection
   runs in release mode: every test except the files in `RELEASE_EXCLUDED_TESTS` (`tests/security_manifest.py`), which the join prints in a `NOT CERTIFIED` block. A single fixed, reviewed policy table permits only the named opposite-platform setup skips. Missing, deselected or duplicate IDs,
   collection skips, other skips, xfails, xpasses and failures refuse.
4. **`python tests/quality_gate.py`** — its separate seed-0 child, which runs the same selection,
   vendor-neutrality and redundancy. Both suite orders record exact collected
   IDs and setup/call/teardown outcomes outside the verified checkout.
   Certifying runs before a re-anchor run every test.

The join checks both records against the clean current `HEAD`, Python 3.13,
the fixed policy identity and all phase results. Every expected native node
must pass exactly once in each order on its native host. Only opposite-host
native IDs may be skipped; portable cases must pass. It also refuses missing,
duplicate, malformed, wrong-platform, wrong-SHA, wrong-roster or substituted
order evidence. Local records are unauthenticated inputs: the Maintainer still
reviews who supplied them and records the join at release time.

A phase that failed, errored, was **unavailable**, produced **incomplete
evidence**, or ran against a **changed candidate** is non-zero. An absent tool
never reads as a pass.

**Record the full `HEAD` the command prints**, alongside its output, in the
release notes. That commit id is what binds the evidence to something a reader
can fetch; without it the run is a screenshot of an unnamed tree.

### What this command does not do — the residual, and when it expires

The command is machine-checkable. **Running it, reading it, and recording it
are not.** Three residuals are accepted deliberately, not overlooked:

* **Omission is possible.** Nothing forces the command to be run before a tag
  is cut. Its only trigger is a Maintainer typing it; Cairn has no CI, no
  mandatory hook, and no tag wrapper.
* **No self-authentication.** The command does not verify its own bytes or its
  own process. A modified `release/security_check.py` reports whatever it
  was modified to report.
* **No cryptographic binding to the tag.** The printed `HEAD` is copied into
  the release notes by hand. Nothing signs the gate result, and nothing ties
  it to the signed tag object beyond that transcription.

Cairn will not pretend to mechanize the Maintainer's act, so these are named
rather than papered over with machinery that would only move the trust one
step. **They expire — and this becomes a real gap needing real
machinery — on any of:** a second release Maintainer; accepting release-path
contributions from outside the trusted set; adding forge automation that can
cut or publish a tag; or a check being missed in practice even once.

## The authorization model, and what it rests on

Authorization is a **Maintainer-signed checkpoint bound to a canonical
range-review report**, not a property of the commits in the range.

The report binds the anchor, the candidate head and tree, the branch and its
expected-old value, the manifest schema and digest, and **every changed path in
exactly one class with the complete sorted list per class** — the
outside-coverage set listed in full rather than counted. Path identity is raw
bytes, carried as base64 with a deterministic ASCII-only rendering, so no
locale, filesystem decoding or terminal decides what a path *is*. The
checkpoint's message carries the report digest, and the constructed commit
object is re-read and checked before either ref moves.

### The key channel: two invocations, and what that buys

The re-anchor ceremony runs as **two separate processes**, not one paused one.

* **Stage 1** executes candidate code — it produces the pytest collection, which
  nothing else can derive — and writes a single authorization package naming the
  exact state it observed. It **holds no signing key**, it is invoked with **no
  agent socket at all**, and it probes the configured key path with a
  timeout-bounded signing attempt that is **required to fail** before it will
  run anything.

  **The probe is timeout-bounded but not silent, and an operator needs to know
  that in advance.** `ssh-keygen` reads a passphrase from `/dev/tty`, not from
  standard input, so on a terminal an encrypted key produces an ordinary
  `Enter passphrase for ...` prompt — indistinguishable from every other
  passphrase prompt of the day. **That prompt is the refusal working.** It is
  the ceremony asking whether the key is reachable; typing the passphrase
  answers *yes*, which makes the probe succeed, which is the failure case.
  **Decline it.** Declining is the act that establishes the precondition for
  that run. Nothing else in the ceremony asks you to withhold something, so
  nothing else is this easy to get backwards.
* Between the stages the Maintainer confirms the package's digest independently,
  reads the report it carries, repeats the pre-signing checks, and *only then*
  runs stage 2. The key is added to no agent at any point: the signer asks for
  its passphrase once, at stage 2.
* **Stage 2** re-extracts and hash-verifies its own checker bytes, seals
  candidate execution before deriving anything, validates the package against
  the confirmed digest, and signs. No candidate code runs in it at any point.

**What this does not claim.** Three things, stated because the earlier
single-process wording claimed protection at a strength it did not deliver:

* **It is sequencing, not containment.** Candidate code that ran in stage 1
  shared the machine with the key stage 2 loads and may have left persistence
  neither stage can see. Splitting the processes removes the *simultaneity*, not
  the residual.
* **Stage 1's probe reports the key channel; it cannot close it.** A readable,
  unencrypted private key next to its public half is findable by
  `ssh-keygen -Y sign` even under `env -i` with no agent socket — so no program
  running as that user can make the key unavailable to itself. The probe is
  evidence, and a `REFUSE` when it *can* sign is a real stop, but the property
  is established by the Maintainer keeping the key **encrypted at rest and
  loaded into no agent** during stage 1. If that cannot be arranged, the
  ceremony stops before stage 1 rather than proceeding with a weaker claim.
* **The confirmed digest authenticates bytes, not a decision.** It proves stage
  2 is acting on exactly the file stage 1 wrote. Whether the state that file
  describes *should* be anchored is the Maintainer's reading of the report
  inside it, which no digest can perform.

### The ceremony key is dedicated, and why a shared one is worse than it looks

**Use a key that does nothing else.** Encrypted at rest, added to no agent, and
used for no other purpose — not for signing your ordinary commits, and above all
not the key you authenticate to a forge with.

The requirement reads like hygiene and is not. The stage-1 precondition is that
the key is unreachable while candidate code runs, and **a shared authentication
key is one you are constantly making reachable on purpose.**

* **Agent auto-loading re-breaks the precondition between attempts.** A
  `~/.ssh/config` carrying `AddKeysToAgent yes` (or macOS `UseKeychain yes`) for
  that key means any ordinary use of it — one `git fetch`, one `ssh` to a host —
  silently re-adds it to the agent. The operator cannot satisfy the precondition
  *once*; they must re-satisfy it before every stage-1 attempt, against a
  configuration that keeps undoing it. **A dedicated key that is auto-loaded is
  not dedicated**, so check those settings before the rollover rather than
  after.
* **Removing a shared key from the agent breaks the rest of your day.** The
  operator who follows the instruction discovers their forge access is gone,
  puts the key back, and has now quietly reverted the control. A dedicated key
  can be withheld at no cost, which is the only version of this instruction that
  survives contact with a working day.
* **The roster is what makes a key the ceremony key.** A dedicated key that the
  anchored `allowed_signers` roster does not name cannot verify — and the
  ceremony discovers that at stage 2, one stage and one full authorization
  package later. Rolling over therefore means committing the new public half to
  the roster *in the same reviewed transition* that blesses it; the old anchored
  key authorizes exactly that one transition, and every ceremony after it uses
  the new key.

**Only the public half is ever committed.** Key creation and all private-key
handling are the Maintainer's, and no automated agent generates, moves,
encrypts, or loads it. That is a fence rather than a preference: an agent that
can load the ceremony key is an agent that can perform the ceremony, which is
the one thing the two-stage split exists to prevent.

### Residuals, accepted and dated

* **An unauthorized second person with write access can create an unsigned
  intermediate commit** indistinguishable from an agent commit by signature
  status alone. The checkpoint is safe only because the Maintainer compares the
  printed values and controls the signing act.
* **Signing authenticates a key, not a person or a process.**
* **The report proves what a scanner can prove.** It makes the authorized state
  bounded and inspectable; it does not establish that anyone read every diff.
  The ceremony asks for no outside reader: a fresh local session of the
  builder's own vendor reads the change and fixed scanners run, so a harmful
  change that both miss is not stopped by the ceremony.

**This posture is dated to the solo trusted-contributor model and expires**
when the checkout is not solely Maintainer-controlled, when another human gains
ordinary write authority, or when the ceremony key's availability cannot be
separated operationally. At that point branch/forge authorization and
contributor identity need a new design — silently restoring automatic
per-commit signing is not the default.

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
* **Lifecycle orientation escaping constrains shape, not meaning.** Externally
  sourced fields cannot create control sequences or imitate the stream's line
  and section grammar, but printable text is unchanged. An escaped payload is
  still legible, and an AI model may still interpret instructions contained in
  that one-line string.
* **Lifecycle relay coverage is deliberately partial.** The known sub-tool
  stdout relays remain unescaped because they carry another tool's structured
  stream, and git-derived lines are escaped but not length-capped. This is the
  set found during review, not a claim that every future relay is enumerated.
  Invalid UTF-8 from git is rendered with replacement characters; invalid
  UTF-8 in an artifact status degrades to `(no status line)` so it cannot abort
  the remainder of either lifecycle survey.
