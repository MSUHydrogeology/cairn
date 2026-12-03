<!-- ^ The forward-reference test file this proposal would create; declared under "Proposed paths" below and cited again in the Tests section. -->

# Fork advisory semantics — the comparison bytes come from the caller, never from the tree being checked

**Author**: Claude (Strategy)
**Model**: Claude Opus 5
**Date opened**: 2026-08-03
**Status**: accepted
**Touches**: `bootstrap/_scaffold/lockfile.py` (`forked_facade_findings`,
`format_forked_facade_warning`), `bootstrap/_scaffold/install.py` (one new
helper), `bootstrap/_scaffold/upgrade.py` (`cmd_upgrade`, one call site),
`bootstrap/verify_integrity.py` (one call site), `bootstrap/UPGRADE.md`,
`bootstrap/_scaffold/SECURITY_MUTATIONS.md` (one recorded trigger sentence),
`bootstrap/tests/test_verify_integrity.py` (call-signature update, assertions
unchanged), and a new test file
**Related**: successor **scope 3 of 4** from the superseded `identity-not-name`
proposal (Decision 2026-08-03), which this proposal executes; its External
Security Review finding **[IDN4]**, its author Response accepting [IDN4]
including the omission; the `gate-reanchor-preflight` lifecycle, whose
dated-posture expiry pattern the residuals below reuse; the
`lockfile-provenance-fields` lifecycle, the direct precedent for changing
`bootstrap/_scaffold/lockfile.py` and re-anchoring the AST baseline afterwards
**Plan review**: **required(External, security lens)** — see *Why this tier*
below. This is not a discretionary escalation: `bootstrap/_scaffold/` is on
`AGENTS.md`'s high-risk-surface list, which is an independent Security-Review
trigger, and the specific defect class here has a demonstrated same-author blind
spot recorded in the parent lifecycle.

## Context

**A one-paragraph glossary first**, because three Cairn-specific terms carry the
whole argument. A **facade** is a thin launcher script Cairn installs into an
adopter's tree (`tools/intent.py`) that loads an **engine package** sitting
beside it (`tools/_intent/`) — the launcher is deliberately tiny and the real
code lives in the package. The **lockfile**
(`dev/.cairn/cairn-lock.yml`) is a machine-generated record of every file the
install wrote, with a SHA-256 hash for each, so `bootstrap/verify_integrity.py`
can later attest that nobody swapped a shipped script. Each lockfile record
carries two hashes: `hash` (what is on disk now, as last attested) and
`base_hash` (nominally the upstream template the file started from).

`bootstrap/_scaffold/lockfile.py` contains a **fork advisory**: a detector that
warns when a facade has diverged from upstream while its engine package sits
installed, on the theory that you are then running a stale launcher against a
maintained engine. Two things about it are wrong, and both were verified by
execution against this tree on 2026-08-03 under the canonical interpreter
(`~/conda_envs/lhm/bin/python`, 3.13.13).

**(a) It fires on files that have not forked.** Running the verifier against
Cairn's own tree emits two notes:

```
$ python bootstrap/verify_integrity.py --target .
verify_integrity: NOTE -- facade 'tools/intent.py' is forked from upstream
  (hash != base_hash) but its engine package 'tools/_intent' is installed.
  You are running an un-maintained fork of the launcher while the
  maintained engine sits dormant; upstream engine fixes will not take effect.
  ...
verify_integrity: NOTE -- facade 'tools/lifecycle_metrics.py' is forked ...
verify_integrity: OK -- 76 recorded file(s) match dev/.cairn/cairn-lock.yml
  (5 adopter-authored living-state file(s) ...)          # as_of 2026-08-03
```

Both notes are false in both of their claims. Each facade is **byte-identical**
to its current template source — `tools/intent.py` and
`templates/modules/team-gated/intent.py` both hash `sha256:6462d404…`;
`tools/lifecycle_metrics.py` and `templates/modules/default-on/lifecycle_metrics.py`
both hash `sha256:86a64b0a…`. And the engine is not dormant: `tools/_intent/`
holds 7 modules and `tools/intent.py`'s `_load_engine()` raises `RuntimeError`
if the package is absent, so the launcher cannot run *without* loading it.

The cause is the comparison. The detector's fork test is `hash != base_hash`,
and `base_hash` is not reliably an upstream hash. `bootstrap/_scaffold/upgrade.py`
documents that `--finalize` preserves `base_hash` and, for a record predating
that field, **backfills it from the then-current installed hash** — a snapshot of
the local tree. So every legitimate edit-then-finalize widens the apparent gap.
It ratchets, and it never narrows.

This is not a self-hosting curiosity. Any adopter who customizes a facade and
runs `--finalize` inherits the same permanent warning telling them their tree is
compromised.

**(b) The remediation string advises an action that breaks the tool** — and it
is **not in this proposal's scope.** The Maintainer's Decision on
`identity-not-name` routes it out as condition 3: it lands immediately as a
trivial-class commit outside all four successor scopes, because it has no design
question attached. Recorded here only so a reader can see it is routed, not
dropped. Its sequencing interaction with this proposal is in *Coordination* below.

**What [IDN4] added, and why it is the real content of this proposal.** The
parent proposal's fix was one sentence: *"when a template source is resolvable,
compare against it."* The External Security Review found that under-specified in
exactly the way its own [IDN1] was:

> Resolving `src` from the target or a path named by its lockfile would let the
> tree being checked choose the comparison bytes.

The parent's Response accepted this and named the invariant that survived the
whole exchange:

> **The artifact under verification must not supply the material used to verify it.**

That is the design constraint this proposal exists to satisfy. Getting the false
positive to stop is the easy half; getting it to stop **without handing the
target a lever** is the half that needs a security review.

## Proposed paths

Proposed paths:
- `bootstrap/tests/test_fork_advisory.py` — the new test home for this change; lands with the implementing plan.

## Proposal

### The shape of the change

The detector gains a **required, caller-supplied trusted upstream**, and the
lockfile stops contributing anything the comparison depends on.

`bootstrap/_scaffold/lockfile.py`:

```python
class UpstreamSource(NamedTuple):
    templates_root: Path            # trusted, caller-resolved, absolute
    src_for_dst: Mapping[str, str]  # trusted dst -> templates-relative src
    ref: str                        # "<cairn_version>@<cairn_commit>", for the note

def forked_facade_findings(
    target: Path,
    lock: dict[str, Any],
    *,
    upstream: UpstreamSource | None,      # NO default -- see below
) -> list[dict[str, Any]]: ...
```

**`upstream` is keyword-only and has no default.** A caller must decide, in
writing, which bytes it is comparing against; passing `None` is a legal and
explicit choice meaning *"I have no trusted upstream — report install-time
semantics only."* Omitting the argument is a `TypeError`. That is deliberate:
the failure mode this whole class produces is a caller silently inheriting an
ambiguous default, and a required parameter is the only construction that makes
that impossible rather than merely discouraged.

### Where each caller's bytes come from

Per [IDN4]'s satisfier, the source is defined **per caller** and neither caller
derives a root from anything the target controls.

| Caller | `templates_root` | Meaning of the note |
|---|---|---|
| `bootstrap/verify_integrity.py` | `CAIRN_ROOT / "templates"`, where `CAIRN_ROOT` is resolved from the verifier script's own on-disk location | *differs from the upstream in the verifier checkout you ran* |
| `cmd_upgrade` in `bootstrap/_scaffold/upgrade.py` | the already-resolved `cairn_root / "templates"` it computes before dispatch | *differs from the upstream you are upgrading against* |
| `cmd_upgrade` with `--to <ref>` | **`None`** | *could not be confirmed against upstream* (see R3) |

`src_for_dst` is built once by a new helper in `bootstrap/_scaffold/install.py`,
beside `install_manifest()` which supplies its data:

```python
def trusted_upstream(cairn_root: Path) -> UpstreamSource: ...
```

`install_manifest()` returns `(source, destination, verbatim)` derived purely
from the engine's own registries (`_CORE_MAPPINGS`, `_SKILLS_MAPPINGS`,
`_ALWAYS_ON_MAPPINGS`, `_MODULE_MAPPINGS`) and **already refuses a duplicate
destination**, so the destination→source map is well-defined. Measured on this
tree: 95 rows, 95 unique destinations, 0 duplicates, `as_of 2026-08-03`.

This is stronger than validating the lockfile's `src` field, and it is the
substantive design decision in this proposal. The lockfile's `src` is
target-controlled data; under the parent's phrasing it would have chosen which
template the comparison read. Here **`src` is never used for comparison at all.**
The lockfile contributes only `dst` — which is also the path being read off
disk, so it cannot select bytes independently of the file it is about — and `dst`
is used to *look up* a source in a map built entirely from trusted code. A tree
cannot point the comparison at a lookalike template it planted, because the tree
never names the source.

`src` is still read, for one purpose: if the lockfile's recorded `src` disagrees
with the trusted map for the same `dst`, the finding carries
`src_relabelled: True` and the note appends a tamper line. A disagreement can
never *suppress* a note; it can only add one.

### The one-way property, stated as an invariant

**Invariant F1 — the new finding set is a subset of today's finding set.**
Supplying a trusted upstream can only *remove* a finding (when the on-disk file
is byte-identical to trusted upstream, so the "un-maintained fork" claim is false
by construction). It can never add one.

F1 is what makes this change safe for adopters whose install is legitimately
behind the templates in the checkout they happen to be verifying from. The
parent proposal named that scenario as the finding it most expected a reviewer to
land — *"if comparing against the template source produces new false positives in
adopter trees where the template legitimately advanced ahead of the install"* —
and F1 forecloses it structurally rather than by argument. If a reviewer breaks
F1, the design is wrong, not the wording.

### Path validation on the source side

Even though `src_rel` now comes from trusted code, the joined path is validated
before it is read, because [IDN4]'s satisfier asks for it and because a
templates tree can be tampered with independently:

1. `src_rel` must be relative, POSIX-shaped, and free of `..` components.
2. `(templates_root / src_rel)` is checked with the engine's existing
   containment guard `_assert_safe_write(candidate, templates_root)` from
   `bootstrap/_scaffold/security.py` — three fail-closed checks: the path is not
   itself a symlink, no directory between the root and the path is a symlink, and
   the resolved path stays inside the root.
3. The result must be an existing **regular file**, not a symlink.

Any failure means **no comparison happens** and the finding is retained with an
explicit "could not confirm" kind. It is never treated as a match. The exception
is caught inside `lockfile.py` so a malformed templates tree degrades the
advisory instead of crashing the verifier.

Reusing `_assert_safe_write` on a *read* path is a deliberate reuse of an
already-reviewed, regression-pinned primitive rather than a second copy of the
same three checks; its write-flavoured message is caught and never surfaced. The
naming mismatch is recorded as **R6** below rather than fixed by growing the
security leaf for a single caller.

### What the note says, and what each phrasing means

[IDN4] requires the note's meaning to be stated rather than left ambiguous. It
has three kinds, and the kind is a field on the finding, not a guess the reader
makes:

* **`differs-from-upstream`** — a trusted upstream was resolved and the on-disk
  file differs from it. The note names the upstream it compared against
  (`<version>@<commit>`), so the reader can see whose bytes decided the verdict.
* **`unconfirmed`** — no trusted upstream was available for this record (the
  caller passed `None`, `dst` is absent from the trusted map, the file is
  missing, or validation refused). The note says the file differs from its
  **install-time baseline** and that this **could not be confirmed against
  upstream**. This is today's behaviour, now labelled instead of implied.
* **skew annotation** — when the trusted upstream's `cairn_version` /
  `cairn_commit` differ from the lockfile's, the note appends a line saying so:
  *"the comparison upstream is Cairn X (commit c) while this tree was installed
  from Y (d); a difference may be a version gap rather than a fork."* Skew is
  labelled, not resolved. Under F1 it cannot manufacture a finding.

### What this change does **not** fix

Stated explicitly, because the parent lifecycle recorded its author overstating a
protection three times and the review caught each one.

1. **It does not authenticate the checkout that supplies the comparison bytes.**
   `verify_integrity`'s `CAIRN_ROOT` is derived from the script's own location.
   Run a tampered verifier and you get tampered comparison bytes. That is the
   pre-existing trust root, and the out-of-band bootstrap for it is the
   **release-authenticity** successor's job ([IDN1]), not this one. This change
   moves the comparison from *target-controlled* to *caller-controlled*; it does
   not move it to *cryptographically-anchored*.
2. **It does not repair `base_hash`.** For an `unconfirmed` record the ratchet is
   still there. Re-anchoring `base_hash` during `--finalize` was considered and
   rejected in the parent proposal — it would make finalize bless the current
   tree as upstream, a strictly worse failure than a noisy note — and this
   proposal does not revisit that.
3. **It does not change any exit code.** The advisory stays advisory. A genuinely
   forked facade still passes `verify_integrity` (its on-disk bytes match the
   recorded `hash`), exactly as today.
4. **It does not attest the engine package's contents** — only its presence
   (a directory holding at least one `.py`). Engine members are covered by the
   ordinary lockfile hash check, or not at all.
5. **It does not close `fork_acknowledged`**, the target-controlled verify-time
   opt-out. Unchanged.
6. **It does not fix the remediation string** (condition 3 routes that out).

### Coordination

* **The trivial-class remediation-string commit should land first.** It edits
  `format_forked_facade_warning`, the same function this proposal rewrites. If it
  lands after, it re-touches a function this plan already changed and the AST
  delta below must be re-derived. **A coordination hazard worth the Maintainer's
  attention, offered without reopening condition 3:** that commit is trivial in
  *design*, but because it edits `bootstrap/_scaffold/`, it inherits the same
  supervised AST re-anchor obligation described below. It therefore needs either
  its own supervised re-anchor, or — cheaper, and the recommendation here — it
  lands first and this plan's single re-anchor absorbs both deltas. Which of the
  two is the Maintainer's call, not this proposal's.

  **The cost of the cheaper path, priced rather than assumed.** If the trivial
  commit lands first and waits for *this* plan's re-anchor, the canonical suite
  command is **red** for the whole interval between them — measured in a scratch
  copy under the canonical interpreter on 2026-08-03: a one-clause edit to
  `format_forked_facade_warning`'s string changes its structural digest and fails
  exactly two nodes in `bootstrap/tests/test_ast_attest.py`, with no other net
  delta. This plan's lifecycle is weeks, not hours, and any concurrent session
  inherits that red tree — which sits badly against `AGENTS.md`'s "run the test
  suite after any substantive change". The three shapes actually available are:
  (1) trivial commit + its own Maintainer-run one-key re-anchor **in the same
  sitting**, keeping the tree green and costing one extra ceremony;
  (2) trivial commit first, re-anchor deferred to this plan, cheapest in ceremony
  and red in between; (3) the trivial fix folds into this plan as its first chunk,
  one ceremony and no red window, at the cost of the dangerous advice staying live
  until this lifecycle completes — **and that shape requires the Maintainer to
  amend condition 3**, which this proposal does not ask for and would not take
  without an explicit instruction. Recorded because condition 3 was written before
  the AST gate's reach on this function was measured.
* **No collision with the other successors.** Scope 1 touches
  `bootstrap/container/verify-ref.sh` and `bootstrap/PROVENANCE.md`; scope 2
  touches `tools/lifecycle_planner.py` and its shipped twin; scope 4 touches
  root documentation. None touches `bootstrap/_scaffold/lockfile.py` or
  `bootstrap/verify_integrity.py`.
  **One adjacency worth an implementer's attention, and it is not a collision.**
  Scope 4's residual **R1** identifies a defect in `bootstrap/_scaffold/upgrade.py`
  — `_infer_init_lock_axes` infers `human_team` from the mere *presence* of a root
  `CONTRIBUTING.md` — and declines to fix it on exactly this proposal's gate
  reasoning (the fix is an engine change carrying an AST re-anchor). **This scope
  does not claim that fix either**, and says so deliberately: it is a different
  function from the three this change touches, folding it in would break the
  falsifiable AST target enumerated below (3 CHANGED, not 4), and scope 4 already
  carries it as a residual with three observable triggers. Recorded so an
  implementer working in `upgrade.py` sees the adjacent item rather than
  discovering it, and so no reader concludes scope 3 absorbed it.
* **No collision with the concurrent Theme 3 proposals.** Checked by grep across
  the seven proposals opened 2026-08-03: none names `lockfile.py`,
  `verify_integrity`, or the fork advisory.

### Class C — a declared departure from the Decision's *Carried forward*, needing ratification

> **This section is worded identically in scope 1 (`release-authenticity`),**
> **apart from two cross-reference sentences that necessarily point the other way.**
> It records a *joint* disposition reached by both drafting authors, so the two
> proposals cannot be read as disagreeing. A reader needs it in only one place;
> it appears in both so that whichever proposal is read first carries it.

The superseding Decision carries forward the `SECURITY_MUTATIONS.md` Class C
follow-on — six `upgrade`-family commands (`cmd_update_profile`, `cmd_init_lock`,
`cmd_rebase`, `cmd_verify`, `cmd_drift`, `cmd_complete_merge`) that write into an
adopter tree without routing through the `_assert_safe_write` containment guard —
as a candidate for scope 1 or scope 3, *"at the drafting author's judgment"*. The
Decision's own condition 1 exists because that follow-on was routed to a roadmap
row in a prior lifecycle and **never opened**.

**Both authors exercised that judgment and both declined.** That is the departure,
and it is stated rather than disguised, because a candidate that each scope
assumes the other took is exactly how this item went missing the first time.

* **Scope 1 declines** because it touches **no** `bootstrap/_scaffold/` file at
  all. Absorbing Class C would attach the entire engine gate set — the Bandit
  engine gate and a Maintainer-run AST baseline re-anchor — to a change that is
  otherwise a shell script and three markdown files, and would stall the v0.4.0
  tag behind it. That coupling is precisely what the four-way split exists to
  prevent.
* **Scope 3 declines** because Class C is a **behavioral change to six write
  paths**, and scope 3 adds no write at all: its detector reads, and
  `test_security_leaf.py`'s pinned `_GUARDED_WRITE_FUNCS` set is untouched by it.
  Folding Class C in would put two contracts and two gate sets in one plan — the
  same failure. Scope 3 already carries two `FROZEN-MODIFIED` HOLDs and an AST
  re-anchor; a six-command write-capability redesign is not a rider on that.

**Shared-package adjacency is not a shared contract.** The one argument for
folding Class C into scope 3 is that both live in `bootstrap/_scaffold/`. Both
authors judged that insufficient: co-location in a package is not co-location in
a *contract*, and "it is in the same directory" is the reasoning that produced
the parent proposal's four-gate-sets-in-one-artifact failure.

**The consequence, stated plainly:** on this disposition Class C is **not claimed
by any of the four successors**, and it therefore needs **its own proposal**.
Neither drafting author has authority to open a fifth scope, so this is put to the
Maintainer as a decision, not resolved here.

**What the Maintainer must choose.** Option 1 is what both authors propose;
options 2 and 3 are recorded as honest alternatives, not straw men.

1. **Ratify the departure and open Class C as its own proposal** — *the option
   both authors propose.* It gets the same anti-debt treatment condition 1 gave
   the four: it is *opened*, not routed. The cheapest form matching condition 1's
   shape is to extend that condition — `identity-not-name` does not archive until
   Class C is opened either. That is a Maintainer condition and only the
   Maintainer can add it.
2. **Overrule scope 3's decline** and direct it to absorb Class C. The cost is
   named above and it is real: two contracts, two gate sets, and a longer
   External security read on the successor that already carries the heaviest gate
   accounting.
3. **Overrule scope 1's decline.** Both authors judge this the worst of the three
   — it puts adopter-tree write containment inside a cryptographic
   release-provenance proposal, and the two share no surface, no test home and no
   reviewer lens — but it is recorded so the choice is a full one.

**The anti-drop mechanism, whichever branch is taken**, because naming a home is
what failed last time: the disposition lands as a `dev/PLANNING.md` row in the
Decision commit of **whichever successor is decided first**, and as one recorded
sentence in `SECURITY_MUTATIONS.md`'s own Class C section — **R7** below owns that
sentence and its trigger. An accepted proposal archives, and archived proposals
are not read — that is the lesson `gate-reanchor-preflight` Round 5 recorded when
it moved its non-mechanical expiry triggers out of the proposal and into
`dev/PLANNING.md` and the runbook. What is not acceptable is the row existing
nowhere; that state is what the Decision's conditions were written to make
impossible.

### Documentation / doctrine surface

* **`bootstrap/UPGRADE.md`** (descriptive layer, adopter-facing how-to) gains a
  short subsection stating the advisory's three note kinds and what each means.
  Today `UPGRADE.md` does not document the fork advisory at all, so an adopter
  who receives the note has no documented referent. This is the doc deliverable.
* **`bootstrap/_scaffold/SECURITY_MUTATIONS.md`** gains **one sentence** in its
  Class C section recording that the follow-on is **unclaimed by any of the four
  successors** as of this proposal — the declared departure above — and naming
  R7's three triggers. Not a re-classification; a durable home for a residual,
  per the pattern `gate-reanchor-preflight` established. The wording follows the
  Maintainer's ratification, so this sentence is written at plan time, not
  proposal time.
* **No `AGENTS.md` change and no `doctrine/` change is proposed.** One
  `AGENTS.md` correction is *identified* and deliberately **not** taken — see
  **R8**; it is a governing-layer edit on a different contract and bundling it
  would lose the git-workflow approval carve-out and mix two review tiers.

### Doctrine-change rate-limit

**Not applicable.** This proposal changes no rule, process, or contract that
every contributor follows. It is a defect fix in engine code, its tests, and one
descriptive-layer document. The one item that *would* engage the gate (R8's
`AGENTS.md` pointer correction) is explicitly routed out; the recurrence
evidence for it is recorded under R8 for whoever takes it.

## Rationale

* **Which user workflow does it improve?** The first-two-weeks adopter workflow.
  A scientist who customizes a facade — the thing Cairn's templates invite — and
  runs `--finalize` currently gets a permanent warning that their tree is running
  an un-maintained fork against a dormant engine. Both halves are false, and the
  adopter has no way to tell. Cairn's own tree demonstrates it today.
* **What contract does it preserve or clarify?** The lockfile's fork semantics
  are part of the install contract. Right now the advisory reports *"differs from
  a snapshot of your own tree"* while saying *"forked from upstream."* This makes
  the words match the computation, and names which upstream.
* **Reproducibility / correctness?** A verification tool that cries wolf trains
  its user to ignore it. For a repository whose product is an honest record, an
  integrity advisory that is wrong on its own tree is the worst possible
  demonstration.
* **Why now?** Three reasons. The parent proposal is superseded and does not
  archive until this successor is opened (condition 1), so this is on the
  critical path. The remediation-string fix is landing imminently in the same
  function, so the two want sequencing now rather than a merge conflict later.
  And the supervised re-anchor this change needs is cheapest while the baseline
  is clean — measured green today, 174 baselined symbols, 0 CHANGED,
  `as_of 2026-08-03` — rather than after unrelated drift accumulates.

### Why this tier — `required(External, security lens)`

Three independent reasons, any one of which would suffice:

1. **`bootstrap/_scaffold/` is on `AGENTS.md`'s high-risk-surface list** ("the
   scaffold / merge engine … guarded by a symlink/containment check and a Bandit
   gate over the whole engine package"). That is a Security-Review trigger by the
   letter of the rule, not by judgment.
2. **The defect class has a demonstrated same-author blind spot in this exact
   lifecycle.** The parent's Revised section records it plainly: the author found
   the "artifact must not supply its own verification material" violation at
   07:59 and then wrote two fresh instances of the identical class into the
   proposal within the hour. An Internal (same-type, fresh-session) read is by
   construction the same reasoning that produced the error. This is the strongest
   argument, and it is empirical rather than procedural.
3. **The parent's [IDN4] finding was BLOCKING DESIGN**, and the design it blocked
   is the whole content of this proposal. A blocking finding's satisfier deserves
   the tier that produced it.

**Additionally recommended, though not required by the Decision:** an External
security read of *this proposal* before its own Decision. The Decision required
proposal-time resolution of [IDN1]/[IDN2] for scope 1 for the same reason that
applies here — the trust-boundary design is settled in the proposal, so that is
where it should be attacked.

## Alternatives considered

* **Do nothing.** Not defensible. The advisory actively misleads today, on
  Cairn's own tree, in a first-two-weeks surface.
* **Validate the lockfile's `src` and use it** (the parent proposal's shape, with
  [IDN4]'s validation bolted on). Rejected. Validation proves *containment*, not
  *provenance*: a contained, regular, non-symlinked file under `templates/` can
  still be a template the target chose. Using the trusted destination→source map
  removes the choice instead of policing it. This is the difference between
  checking that the burglar used the front door and not giving them a key.
* **Re-anchor `base_hash` at `--finalize`.** Rejected in the parent proposal and
  not revisited: it would make finalize silently bless the current tree as
  upstream — a silent wrong answer replacing a noisy one.
* **Make the advisory blocking.** Rejected. It is heuristic (it correlates two
  weak signals: a hash gap and a directory's presence). A heuristic that changes
  an exit code is a heuristic people disable.
* **Add a read-flavoured containment sibling to `bootstrap/_scaffold/security.py`.**
  Considered and deferred. It is the tidier long-term shape, but it grows the
  security leaf — a high-risk surface — by a symbol with exactly one caller. Kept
  as R6 with a trigger (the second read-side caller) rather than taken now.
* **Materialize `--to <ref>`'s templates via `git show` and compare against
  those.** Rejected for this proposal as scope creep with its own trust
  questions (which ref, verified how). `--to` falls back to `unconfirmed`, which
  is honest, and R3 carries the trigger.
* **Suppress the note entirely when a trusted upstream matches, and drop the
  detector's `base_hash` test.** Rejected: `base_hash` is still the only signal
  available for `unconfirmed` records, and dropping it would silently retire
  coverage rather than fix it.

## Evidence / verification plan

Every factual claim above was verified by execution against this tree on
2026-08-03 under the canonical interpreter (`~/conda_envs/lhm/bin/python`,
3.13.13). Reproductions are inline so a reviewer can re-run them.

### The gate accounting — mandatory, and the thing the parent omitted

The parent proposal's Response called this omission *"a straight miss, not a
scoping choice … the single strongest argument for splitting."* It is carried
here in full. **Two different re-anchor ceremonies apply, and they are routinely
conflated** — including by `AGENTS.md` itself (R8).

**(i) The AST source-motion attestation.** `bootstrap/tests/test_ast_attest.py`
pins every top-level symbol in `bootstrap/_scaffold/*.py` against a committed
baseline (`bootstrap/tests/fixtures/scaffold_ast_baseline.json`) by a structural
digest that is insensitive to comments and formatting but sensitive to any logic
change. It **does not auto-update**. Verified today: 29 tests pass, 174 baselined
symbols, 0 CHANGED / MISSING / DUPLICATE, `as_of 2026-08-03`.

The self-service repair path is **not available** here. `_ast_attest.py`'s
`_UPDATE_ALLOWLIST` admits exactly four symbols (`_MODULE_MAPPINGS`,
`_SKILLS_MAPPINGS`, `_CORE_MAPPINGS`, `install_onboarding`); none of the symbols
this change touches is among them. The mechanism that actually applies is the
one the `lockfile-provenance-fields` plan established and used: a **Maintainer-run,
dry-run-verified direct-correction script**, whose result is recorded in a commit
the Maintainer authors — *"the correction itself was performed and decided by the
Maintainer, per `bootstrap/REANCHOR_RUNBOOK.md`'s 'must not bless its own
verifier' principle"* (commit `c3d5bd9`). **An implementing agent does not
perform it.**

The **falsifiable pre-re-anchor target**, derived from the designed edit and
re-derived by the plan against real digests before the handoff:

* **exactly 3 CHANGED** — `FunctionDef:forked_facade_findings`,
  `FunctionDef:format_forked_facade_warning` (both in `lockfile.py`),
  `FunctionDef:cmd_upgrade` (in `upgrade.py`);
* **0 MISSING, 0 DUPLICATE**;
* NEW-note set exactly `{FunctionDef:trusted_upstream, ClassDef:UpstreamSource}`,
  plus rotated `Import:` keys — reported as notes, never failures. The module
  docstring of `lockfile.py` also changes (its dependency paragraph must name the
  new import), but `_classify()` skips `Docstring*` keys in both directions, so
  it produces neither a failure nor a NEW note;
* `FunctionDef:_facade_engine_dir` **unchanged**.

A 4th CHANGED symbol is a stop-and-explain, not a re-run. (If the trivial-class
remediation commit lands first and is re-anchored with it, the target is measured
against that post-commit baseline; the count is unchanged.)

**(ii) The gate manifest.** `bootstrap/tests/_gate_manifest.py` freezes a set of
gate-defining files by SHA — **162 files, `as_of 2026-08-03`** — discovered by
glob over `bootstrap/*.py` (non-recursive), `bootstrap/tests/**/*.py`,
`bootstrap/tests/fixtures/**/*`, `scripts/*.py`, and
`templates/modules/**/*.py`. Editing a frozen file produces `FROZEN-MODIFIED`,
which the verifier records as a **HOLD** — a hard stop the run cannot
self-certify. This *is* the ceremony `bootstrap/REANCHOR_RUNBOOK.md` governs, and
its Phase 0 and Phase 4 are explicitly **Maintainer-only**.

Confirmed by direct membership check against the committed manifest,
`as_of 2026-08-03`:

| File | Frozen? | Consequence |
|---|---|---|
| `bootstrap/_scaffold/lockfile.py` | no (0 `_scaffold` entries in the frozen set) | AST attestation only |
| `bootstrap/_scaffold/install.py` | no | AST attestation only |
| `bootstrap/_scaffold/upgrade.py` | no | AST attestation only |
| `bootstrap/verify_integrity.py` | **yes** | `FROZEN-MODIFIED` → HOLD → supervised re-anchor |
| `bootstrap/tests/test_verify_integrity.py` | **yes** | `FROZEN-MODIFIED` → HOLD → supervised re-anchor |
| a new `bootstrap/tests/test_fork_advisory.py` | n/a | `FROZEN-NEW` → note, allowed and recorded |
| `bootstrap/UPGRADE.md` | no (`bootstrap/*.py` is non-recursive and matches no `.md`; the only `.md`-reaching glob is `bootstrap/tests/fixtures/**/*`) | free |
| `bootstrap/_scaffold/SECURITY_MUTATIONS.md` | no (same reason) | free |

**Both frozen-file edits are unavoidable and both are non-weakening.**
`verify_integrity.py` must change because the trusted upstream is supplied at the
call site — that is the entire point of the design. `test_verify_integrity.py`
must change because one existing node calls `forked_facade_findings`
positionally (`assert forked_facade_findings(target, lock) == []`) and the new
keyword is required; **its assertions are untouched** — the edit adds one
keyword argument to one call —
which is the same character as the `test_intents_tool.py` precedent already
recorded in `_gate_manifest.py`'s `PHASE_SPLIT_TARGETS` ("ASSERTIONS UNCHANGED").
The Maintainer's falsifiable check is that the diff on that file shows only added
keyword arguments. All *new* nodes go in the new file, never appended to the
frozen one — the lesson from `lockfile-provenance-fields`'s blocking [R2].

**(iii) The engine security gates.** `bootstrap/tests/test_security_lint.py` runs
Bandit over the engine package; the change adds no `subprocess`, no `eval`, no
new file write, and no new dependency (standard library only, per
`bootstrap/DEPENDENCY_BUDGET.md`). `bootstrap/tests/test_security_leaf.py`'s
pinned `_GUARDED_WRITE_FUNCS` set is unchanged, because this change adds no
adopter-tree write.

**(iv) The full suite.** `python -m pytest bootstrap/tests` under the canonical
interpreter, captured as a **live invariant** at implementation time — equal
counts before and after, plus the new nodes. No figure is asserted here; the
plan captures its own pre-edit baseline rather than inheriting a stale one.

### Author-accounting — invariants, failure modes, edge cases

* **Invariants.**
  * **F1** (subset property, above) — enforced by a test that runs the fixture
    matrix through both the `upstream=None` path and the trusted-upstream path
    and asserts the second's finding set is a subset of the first's.
  * **F2** — the trusted upstream is never derived from `target` or from lock
    data. Enforced by the target-supplied-lookalike test and by the
    `src`-relabelled test: neither can suppress a note.
  * **F3** — the advisory never changes an exit code. Enforced by a test
    asserting `verify_integrity.verify(target) == 0` with a live finding
    present. This test doubles as R5's mechanical trigger.
  * **F4** — a caller cannot omit the comparison source. Enforced by a test
    asserting `TypeError` on the positional two-argument call.
* **Failure modes.** The advisory is a **fail-loud** surface: every degradation
  path (no trusted map row, missing file, containment refusal, `--to <ref>`,
  `upstream=None`) **retains** the finding under the `unconfirmed` kind rather
  than dropping it. The only path that removes a finding is a successful
  byte-equality against validated trusted upstream. Containment refusals are
  caught inside `lockfile.py` so a malformed templates tree degrades the advisory
  instead of aborting the verifier — an intentional open edge on an advisory-only
  surface, and the only one.
* **Edge-case inventory.** Handled: `dst` absent from the trusted map; source
  file missing; source is a symlink; source has a symlinked parent; `src_rel`
  absolute or containing `..`; source-version skew in both directions; lock `src`
  disagreeing with the trusted map; a target-planted `templates/` tree; facade
  present with engine absent; engine directory present but holding no `.py`;
  non-`.py` `dst`; record with no `base_hash`; `upstream=None`. Out of scope:
  authenticating the trusted checkout itself (R1); engine-package content
  attestation (item 4 under *does not fix*); a concurrently-mutating templates
  tree (the read is not atomic, and the advisory is not a security boundary).
* **Public-path → test mapping.** Deferred to plan time against real node names,
  written there as relative markdown links so the link checker verifies them.
  The four public paths that must each get a through-test rather than a helper
  test: `forked_facade_findings`, `format_forked_facade_warning`,
  `trusted_upstream`, and `verify_integrity.verify` end-to-end. Naming node names
  now would be a forward reference this proposal cannot verify.
* **Known omissions.** I have not measured the advisory's behaviour on a real
  adopter tree — only on Cairn's self-host and on synthetic fixtures; the two
  differ in that Cairn's `templates/` is co-located with its install. That gap is
  what the fixture matrix exists to cover, and a reviewer should treat the
  fixtures as the evidence rather than the self-host run. I have also not swept
  for *other* consumers of `base_hash` that inherit the same ratchet; that sweep
  is named, not claimed.

### Tests required

All new nodes land in a **new** `bootstrap/tests/test_fork_advisory.py`
(`FROZEN-NEW`, allowed and recorded), importing existing fixture helpers rather
than duplicating them. The matrix [IDN4] requires, plus the invariant guards:

1. **No false positive** — a facade byte-identical to its trusted template
   source emits **no** note, even when `hash != base_hash`. (The headline
   regression; reproduces today's two live false notes as a fixture.)
2. **Source-version skew** — a trusted upstream whose `cairn_version` /
   `cairn_commit` differ from the lockfile's: the skew line fires, the finding
   set does not grow (F1), and a byte-identical facade is still suppressed.
3. **Unsafe source paths** — four nodes: `src` absolute; `src` containing `..`;
   source is a symlink; source has a symlinked parent. Each: comparison refused,
   finding **retained** as `unconfirmed`, never suppressed, no exception escapes.
4. **Missing source** — `dst` absent from the trusted map, and source file
   absent: `unconfirmed`, finding retained.
5. **Target-supplied lookalike template** — the target tree carries its own
   templates directory holding a file byte-identical to its forked facade,
   **and** the lockfile's `src` is re-pointed at it. The note is **not**
   suppressed, and `src_relabelled` fires. This is the [IDN4] regression proper.
6. **Both facade/engine layouts** — facade + populated engine dir (finding);
   facade + no engine dir (no finding); engine dir present but empty of `.py`
   (no finding); non-`.py` `dst` (no finding).
7. **F1 subset property** over the whole matrix.
8. **F3** — exit code unchanged with a live finding.
9. **F4** — `TypeError` on the positional call.
10. **Both callers** — `verify_integrity` honours `fork_acknowledged`; `upgrade`
    does not; the `--to <ref>` path yields `unconfirmed`.

### Examples / smoke checks

* `python bootstrap/verify_integrity.py --target .` — **zero** fork notes on
  Cairn's own clean tree (today: two). The end-to-end demonstration.
* `python bootstrap/scaffold.py --manifest` — row count unchanged (a live
  invariant; the plan captures the pre-edit number).
* `python bootstrap/tests/_ast_attest.py verify …` — the 3-CHANGED target above,
  before the supervised re-anchor; 0 after.
* `python bootstrap/tests/_gate_manifest.py verify` — exactly 2
  `FROZEN-MODIFIED` holds (`bootstrap/verify_integrity.py`,
  `bootstrap/tests/test_verify_integrity.py`), 1 `FROZEN-NEW` note, plus
  `COLLECTION-ADDED` notes for the new nodes. Any third hold is a stop.
* `python scripts/check_cairn.py` and `python scripts/claim_check.py` — for the
  `UPGRADE.md` and `SECURITY_MUTATIONS.md` prose.

## Residuals and proposed expiry triggers

Per the Maintainer's second anti-debt condition — *"Each successor's Decision
states its residuals with an expiry trigger"* — reusing the pattern
`gate-reanchor-preflight` established, which distinguishes **mechanical**
triggers (a check that fires on its own) from **non-observable** ones, and which
records each residual **where it will actually be read** rather than in a
proposal that archives.

**Dated posture.** All of the below are scoped to Cairn as it stands
`as_of 2026-08-03`: single maintainer, pre-first-external-adopter, self-hosting
tree with `templates/` co-located with the install. They are not standing
assumptions.

| # | Residual | Trigger | Kind | Durable home |
|---|---|---|---|---|
| **R1** | The comparison bytes are only as trustworthy as the checkout hosting the verifier. This change makes the source caller-controlled, not cryptographically anchored. | Resolved when the release-authenticity successor lands an out-of-band trust bootstrap. Re-opened on the first Cairn install verified from a checkout the adopter did not obtain themselves. | non-observable | the note string itself (it prints the root and ref it compared against, so an operator sees whose bytes decided it) + `bootstrap/UPGRADE.md` + a `dev/PLANNING.md` row opened at **plan-open** |
| **R2** | `base_hash` still ratchets for `unconfirmed` records; `--finalize`'s backfill is unchanged. | The next change touching `--finalize`'s `base_hash` backfill (observable in review), **or** the first adopter report of a persistent note on a tree where a trusted upstream *was* available. | half-mechanical | a `#` comment at the backfill site in `bootstrap/_scaffold/upgrade.py` (AST-invisible, no delta) |
| **R3** | `upgrade --to <ref>` gets `unconfirmed` semantics only — the ref's template bytes are not materialized. | When any caller materializes a ref's templates for comparison, **or** the first adopter report. | mechanical (the note says so on every `--to` run) | the note string + `bootstrap/UPGRADE.md` |
| **R4** | Destinations absent from the trusted install manifest — adopter-authored files, `--adopt-module` forks — keep `unconfirmed` semantics. | When the fork-entry recorder gains a trusted-source pointer, **or** when the manifest gains adopter-declared rows. | mechanical (a test pins the `unconfirmed` kind for an unmapped `dst`) | the test + `bootstrap/UPGRADE.md` |
| **R5** | `fork_acknowledged` remains a target-controlled verify-time opt-out. Tolerable only while the advisory is advisory. | **Mechanical**: F3's test asserts the advisory never changes an exit code. The moment someone makes it blocking, that test fails, forcing the opt-out to be re-evaluated in the same change. | mechanical | the F3 test |
| **R6** | A write-flavoured containment guard (`_assert_safe_write`) is reused on a read path; its message would read oddly if it ever surfaced. | The **second** read-side caller — at which point it is renamed to a neutral containment primitive in the security leaf. | non-observable | a comment at the call site in `bootstrap/_scaffold/lockfile.py` |
| **R7** | The `SECURITY_MUTATIONS.md` **Class C** follow-on (RR6/SR6) is **not claimed** by this scope, and scope 1 has independently declined it too — the joint disposition above, which departs from the Decision's *Carried forward* and needs Maintainer ratification. Until that ratification the follow-on is **unowned**, and this row is the only thing holding it. | Three, and the **first** to occur discharges it: **(a)** the Maintainer's ratification at the first successor Decision, which either opens Class C as its own proposal or assigns it — this is the intended discharge and the one the disposition asks for; **(b)** the next change that adds or modifies an adopter-tree write in `bootstrap/_scaffold/upgrade.py` — the condition `SECURITY_MUTATIONS.md`'s own closing line already names ("Re-take the inventory if a future stage adds an adopter-tree write"); **(c)** **backstop: v0.4.0 release preparation.** A follow-on that is still unowned when a release is being cut is the debt state, not a posture, and at that point it is opened cold or explicitly closed as won't-fix with a reason. | half-mechanical — (a) and (c) are calendar-independent events on the Maintainer's own path; (b) is observable in review | one sentence in `SECURITY_MUTATIONS.md`'s Class C section recording the decline, the departure and all three triggers, plus a `dev/PLANNING.md` row opened at **plan-open** |
| **R8** | `AGENTS.md`'s operational-pitfall entry routes the AST-baseline re-anchor to `bootstrap/REANCHOR_RUNBOOK.md`, which never governs it. Identified, deliberately **not** fixed here (governing layer, different contract). | Already met on the recurrence limb: **three** artifacts now record it (the `adopter-licensing-compliance` plan review, the `lockfile-provenance-fields` plan's Chunk G, and this proposal), `as_of 2026-08-03`. Routed to a doc-correction commit or the next proposal touching that list. | mechanical — `grep -n -iE 'ast_attest\|scaffold_ast_baseline' bootstrap/REANCHOR_RUNBOOK.md` returns zero hits (re-run against the working tree 2026-08-03; the runbook is under concurrent edit by another session, so a re-check before acting is cheap) | a `dev/PLANNING.md` row opened at **plan-open** |

**Rejected as a trigger: a calendar timer.** For the same reason
`gate-reanchor-preflight` rejected one — a refusal that fires on the calendar is
a refusal the operator learns to route around, and it says nothing about whether
the condition actually changed.

**Why plan-open and not archive.** An accepted proposal archives, and archived
proposals are not read. Every non-observable residual above therefore opens its
`dev/PLANNING.md` row at plan-open, so the row exists before this proposal stops
being read. That mechanic is `gate-reanchor-preflight`'s, adopted wholesale.

## Signals the change is wrong

* **F1 is breakable.** If a reviewer constructs a tree where supplying a trusted
  upstream *adds* a finding that `upstream=None` would not produce, the subset
  property is not an invariant and the central safety argument collapses.
  Recovery: make the trusted-upstream path strictly suppression-only in code
  (compute the legacy finding set first, then filter), rather than relying on the
  branch structure to preserve it.
* **The trusted map is not actually trusted.** If a reviewer shows a path by
  which `install_manifest()`'s output can be influenced by the target — a profile
  read from the target tree, a module list derived from lock data — then the
  design has the same defect it was written to fix, one level up. Recovery: pass
  an explicitly-enumerated map from each caller rather than deriving it.
  **This is the finding I would most expect a security reviewer to land**, and it
  is the right place to attack this proposal.
* **The note is now too quiet.** If a genuinely stale facade stops being reported
  because it happens to match a *newer* upstream the adopter never installed, the
  suppression rule is wrong even though F1 holds. Recovery: gate suppression on
  the absence of version skew rather than on byte-equality alone.
* **Two frozen-file edits are judged too expensive.** If the Maintainer judges
  the supervised gate re-anchor disproportionate for a false-positive fix,
  the design should be reshaped so `verify_integrity.py` does not change —
  which, on my reading, forces the comparison source back into the engine and
  reintroduces the ambiguity [IDN4] blocked. Recovery: say so explicitly and
  defer the whole scope rather than take the cheaper, worse shape.
* **The `unconfirmed` kind is where everything lands.** If, in practice, real
  adopter trees almost never resolve a trusted upstream, this change relabels the
  noise rather than removing it. Recovery: measure on a real adopter install
  before the plan's final chunk, and if the rate is high, reconsider whether the
  advisory earns its place at all.

## Review -- Gemini Flash (External, Security Review) -- 2026-08-03

**Model**: Gemini 3.6 Flash (External, different-agent-type)
**Verdict**: SHIP (recommend ACCEPT; verified claims a–c, verified complete target-independence of caller-supplied comparison source)

### Steelman

This proposal satisfies the core Cairn integrity invariant: *"The artifact under verification must not supply the material used to verify it."* By refactoring `forked_facade_findings` to take a required, keyword-only `upstream: UpstreamSource` parameter with no default value, the proposal forces callers to supply their own trusted upstream template root and destination-to-source mapping.

The design completely removes the lockfile's `src` field from comparison path resolution—using it only to detect and flag relabeling tamper attempts—and builds `src_for_dst` from static engine mappings (`install_manifest(modules=None)`). This closes the vulnerability where a target tree could point the verification logic at a lookalike or target-planted template file.

### Concerns and Findings

* **[G1] (Verification of Claims a, b, and c)**
  * **Claim (a) — SHA-256 Byte-Identity of `tools/intent.py` Twins:**
    Verified under Python 3.13.13. `tools/intent.py` and `templates/modules/team-gated/intent.py` are byte-identical.
    * *Command:* `~/conda_envs/lhm/bin/python -c "import hashlib, pathlib; h1 = hashlib.sha256(pathlib.Path('tools/intent.py').read_bytes()).hexdigest(); h2 = hashlib.sha256(pathlib.Path('templates/modules/team-gated/intent.py').read_bytes()).hexdigest(); print('tools/intent.py:', h1); print('templates/modules/.../intent.py:', h2); print('Identical:', h1 == h2)"`
    * *Output:*
      ```
      tools/intent.py: 6462d4041d5d88d1013a88b02d2c52a28523472899ddc8fde3ad51491a016e03
      templates/modules/.../intent.py: 6462d4041d5d88d1013a88b02d2c52a28523472899ddc8fde3ad51491a016e03
      Identical: True
      ```
  * **Claim (b) — Runtime Load of `tools._intent.*` Package:**
    Verified under Python 3.13.13. All 7 modules in `tools._intent/` load without error.
    * *Command:* `~/conda_envs/lhm/bin/python -c "import importlib, pathlib; pkg = pathlib.Path('tools/_intent'); files = sorted([p.name for p in pkg.glob('*.py')]); print('Files:', files); imported = [importlib.import_module('tools._intent.' + f[:-3] if f != '__init__.py' else 'tools._intent').__name__ for f in files]; print('Loaded:', len(imported), imported)"`
    * *Output:*
      ```
      Files: ['__init__.py', 'cli.py', 'conflict.py', 'hooks.py', 'identity.py', 'record_io.py', 'shared.py']
      Loaded: 7 ['tools._intent', 'tools._intent.cli', 'tools._intent.conflict', 'tools._intent.hooks', 'tools._intent.identity', 'tools._intent.record_io', 'tools._intent.shared']
      ```
  * **Claim (c) — Documentation of `--finalize` `base_hash` Backfill:**
    Verified in `bootstrap/_scaffold/upgrade.py:1624-1628`. The docstring explicitly documents that `--finalize` preserves `base_cache` / `base_hash` and copies `hash` to `base_hash` for records predating `base_hash`.

* **[G2] (Deep Security Evaluation — Target Independence Trace)**
  * *Question:* Can the target tree being checked (`target`) influence the comparison source?
  * *Trace of Caller 1 (`bootstrap/verify_integrity.py`):*
    1. Resolves `CAIRN_ROOT = Path(__file__).resolve().parent.parent` from the location of `verify_integrity.py` itself (the runner checkout).
    2. Builds `upstream = trusted_upstream(CAIRN_ROOT)` where `templates_root = CAIRN_ROOT / "templates"` and `src_for_dst` comes from `install_manifest(modules=None)`.
    3. `install_manifest(modules=None)` evaluates static in-memory Python structures (`_CORE_MAPPINGS`, `_SKILLS_MAPPINGS`, `_ALWAYS_ON_MAPPINGS`, `_MODULE_MAPPINGS` in `config.py`). It reads zero files from `target`.
    4. Inside `forked_facade_findings`: `target` is used to locate `target / dev/.cairn/cairn-lock.yml` and read target files on disk. `rec["src"]` from `target`'s lockfile is ignored for path resolution. `rec["dst"]` is used as a lookup key in `upstream.src_for_dst`.
    5. If `rec["dst"]` is not in `src_for_dst`, `src_rel` is `None` -> degrades to `unconfirmed` (no template read, no suppression). If `rec["dst"]` is in `src_for_dst`, `src_rel` is hardcoded by the engine. `template_path = upstream.templates_root / src_rel` is validated via `_assert_safe_write` inside `upstream.templates_root`.
  * *Trace of Caller 2 (`cmd_upgrade` in `bootstrap/_scaffold/upgrade.py`):*
    1. `cairn_root` is resolved from CLI `--cairn-root` or `_cairn_root()` (`Path(__file__).resolve().parents[2]`). Neither reads `target`.
    2. If `--to <ref>` is specified, `upstream` is set to `None`, falling back to `unconfirmed` without reading templates.
  * *Verdict:* **ZERO target-influence paths exist.** The comparison source is strictly caller-controlled and target-independent.

* **[G3] (Coordination with Trivial Remediation String Commit)**
  Confirming the proposal's coordination recommendation: because `format_forked_facade_warning` is edited by both the trivial remediation fix and this proposal, the trivial commit should land first (or be absorbed into this plan's Chunk 1) to avoid invalidating the AST attestation baseline on `lockfile.py`.

### Covered (Lenses Swept & Verbatim Executions)

Executed under canonical interpreter `~/conda_envs/lhm/bin/python` (Python 3.13.13).

1. **Byte-Identity Check (`tools/intent.py` vs `templates/modules/team-gated/intent.py`):**
   * *Command:*
     ```bash
     ~/conda_envs/lhm/bin/python -c "import hashlib, pathlib
     h1 = hashlib.sha256(pathlib.Path('tools/intent.py').read_bytes()).hexdigest()
     h2 = hashlib.sha256(pathlib.Path('templates/modules/team-gated/intent.py').read_bytes()).hexdigest()
     print('tools/intent.py sha256:                    ', h1)
     print('templates/modules/team-gated/intent.py sha256:', h2)
     print('Byte identical:', h1 == h2)
     "
     ```
   * *Output:*
     ```
     tools/intent.py sha256:                     6462d4041d5d88d1013a88b02d2c52a28523472899ddc8fde3ad51491a016e03
     templates/modules/team-gated/intent.py sha256: 6462d4041d5d88d1013a88b02d2c52a28523472899ddc8fde3ad51491a016e03
     Byte identical: True
     ```

2. **Runtime Import Check (`tools._intent.*` package):**
   * *Command:*
     ```bash
     ~/conda_envs/lhm/bin/python -c "import importlib, pathlib
     pkg = pathlib.Path('tools/_intent')
     files = sorted([p.name for p in pkg.glob('*.py')])
     print('Files in tools/_intent:', files)
     imported = []
     for f in files:
         mod_name = 'tools._intent.' + f[:-3] if f != '__init__.py' else 'tools._intent'
         mod = importlib.import_module(mod_name)
         imported.append(mod.__name__)
     print('Loaded modules (count:', len(imported), '):', imported)
     "
     ```
   * *Output:*
     ```
     Files in tools/_intent: ['__init__.py', 'cli.py', 'conflict.py', 'hooks.py', 'identity.py', 'record_io.py', 'shared.py']
     Loaded modules (count: 7 ): ['tools._intent', 'tools._intent.cli', 'tools._intent.conflict', 'tools._intent.hooks', 'tools._intent.identity', 'tools._intent.record_io', 'tools._intent.shared']
     ```

3. **Docstring Inspection (`bootstrap/_scaffold/upgrade.py:1624-1628`):**
   Opened file `bootstrap/_scaffold/upgrade.py` and inspected lines 1624-1628 confirming exact wording regarding `base_hash` backfill logic.

### Not Covered / Low Confidence (Negative Space)

* **Un-Patched Code Verification:** The proposed refactoring of `lockfile.py`, `install.py`, and `upgrade.py` has not been implemented in code yet; all verifications were conducted against the current un-patched codebase and proposal text.
* **Out-of-Band Checkout Authenticity (R1):** This review confirms that the target tree cannot influence the comparison source, but does not verify that the runner's checkout (`CAIRN_ROOT`) is cryptographically authentic. That trust boundary is explicitly assigned to Scope 1 (`release-authenticity`).

## Decision (placeholder -- superseded by the Decision at the end of this file)

*(Awaiting the Maintainer. The proposal has cleared External Security Review. The Maintainer may accept the proposal to proceed with plan creation.)*

## Addendum — 2026-08-03 — the mechanical reason Class C was dropped

> **This addendum is worded identically in scope 1 (`release-authenticity`), for the same reason
> the *Class C* section above is: the two proposals must not be readable as
> disagreeing about the disposition or about how it is held.** It is *appended*
> rather than folded into that section because that section is committed
> lifecycle record. It states what its authors believed when they wrote it —
> before anyone had measured whether the mechanism they proposed is the kind of
> mechanism that holds. Rewriting it would erase that, so the correction is a
> later section.

**What this adds.** The *Class C* section above establishes *that* the follow-on
was documented, routed, and never opened, and takes from it the lesson that
"naming a home is what failed last time." It does not say **why** naming a home
failed. A later audit proposed a mechanical answer. I re-measured it rather than
adopting it on report, and the measured version is stronger and more specific
than the reported one. The disposition does not change; the strength ranking of
the parts holding it does, and one drafting defect in the mechanism surfaces.

### The measurement

Two forms have to be kept apart, and the distinction is the finding.

* **The commit-body form** is what the doctrine actually requires. Cairn's
  archive precondition says the archive commit *body* must name where each
  deferred item went, in a literal `Follow-ups migrated to:` block — the stated
  purpose being that the migration is auditable from the commit log alone
  (`doctrine/proposals.md:370`).
* **The in-file form** is what the only checker in the tree actually looks for:
  a `Follow-ups migrated to:` block inside the artifact.

Measured on this repository, `as_of 2026-08-03`:

* **Commit-body form: 0 of 9** archived plans and **0 of 12** archived proposals.
  Across the entire history exactly one commit message contains the phrase, and
  it is the commit that *introduced* the doctrine, not an archive commit. Plans
  record the migration in prose instead ("Lasting-truth migration: … moved to
  `dev/PLANNING.md` > Queued"). Neither side satisfies the doctrine as written.
* **In-file form: 7 of 9** archived plans carry the block; **1 of 12** archived
  proposals do. The single compliant proposal is a *superseded* one that carries
  the block inside its own Decision section — hand-written, in a Decision commit
  that also performed the archive move.

Method, so this is re-runnable rather than asserted: for the in-file form,
`grep -rl` for the phrase across `dev/plans/archive/` and
`dev/proposals/archive/`; for the commit-body form, for each archived file the
commit that added it at its archive path, then that commit's message body. The
7-of-9 / 1-of-12 figures reproduce the audit's exactly. The commit-body figures
are new here.

### The mechanism, and it is not carelessness

`tools/lifecycle_planner.py` — with its byte-parity twin shipped under
`templates/skills/_lib/` — is the only place in the tree where this precondition
is checked at all. Two facts about it:

* The parser computes the field for **every** artifact, plan or proposal; it is
  kind-independent (`tools/lifecycle_planner.py:488`).
* The *check* is not. It sits inside the plan branch's archived-status arm
  (`tools/lifecycle_planner.py:654`). The proposal branch has no counterpart.

And in the current model it cannot have one, which is the real finding.
`archived` is a plan status; it is **not** a proposal status. The proposal state
tuple (`tools/lifecycle_planner.py:501`) runs `proposed → reviewed → revised →
accepted / rejected / superseded` and stops there; the transition table returns
the empty list from `accepted`, carrying an inline comment that says why — the
archive move is a file operation, not a status flip. There is therefore no
proposal state for an archive-time precondition to attach to. On the proposal
side the gate is not lax. It is **structurally absent**.

That asymmetry is visible in one pair of commands (output abridged,
`as_of 2026-08-03`):

```
$ python tools/lifecycle_planner.py next dev/plans/archive/interpreter-trust-root-fallback.md
lifecycle-planner: current state: archived
lifecycle-planner: VIOLATION: status is 'archived' but no 'Follow-ups migrated to:'
                   block is present (archive precondition).

$ python tools/lifecycle_planner.py next dev/proposals/archive/2026-07-11-claude-record-corrections.md
lifecycle-planner: current state: accepted
   ... three VIOLATIONs reported, none of them about follow-ups ...
lifecycle-planner: (terminal state -- no status transition; any archive move is a
                   file operation, not a status flip.)
```

An archived plan missing its migration block is told so by name. An archived
proposal missing its migration block is told about three unrelated things and
then told the archive is not a transition. (Both artifacts are cited by path in
the transcript because they are literal command arguments; in prose they are the
`interpreter-trust-root-fallback` plan and the `record-corrections` proposal.)

### What this corrects

The superseding Decision's condition 1 in `identity-not-name` diagnosed the loss
this way: the existing archive-precondition rule *"is satisfied by a roadmap
row, and a roadmap row is where `SECURITY_MUTATIONS.md`'s Class C gap went."*
That is right about the outcome and it understates the cause. The rule is not
merely satisfiable by a weak home on the proposal side — on the proposal side it
is not applied at all, and 1-of-12 is what that looks like from outside. Class C
did not slip past a permissive gate. It was routed to the one half of the
lifecycle where the gate does not run.

This is a correction *in favour of* condition 1's instinct, not against it. The
condition was written against the right failure; the failure is worse than
stated.

### Does the anti-drop mechanism inherit the weakness? Yes

Stated plainly, because the *Class C* section above rests on it. The mechanism
proposed there is a `dev/PLANNING.md` row landed in the first successor's
Decision commit. That is **a roadmap row on the proposal side of the lifecycle**
— the same class of object, on the same side, as the one that lost Class C. On
this measurement it is not a stronger mechanism than the one that failed; it is
the same mechanism.

The inheritance is not total, and the two refinements both cut the same way:

* The row lands at **Decision**, not at archive, and `accepted` / `rejected` /
  `superseded` *are* modeled proposal states that the checker validates. So the
  moment is one the tooling can see. But the terminal-state validation checks
  three things — that a `## Decision` section exists, that it carries an isolated
  verbatim-authorization blockquote, and that its byline classifies as a known
  human Maintainer — and follow-up migration is not among them. The row is
  unenforced at precisely the moment it is supposed to land.
* Nothing later can catch its absence. The transition table returns no legal
  target from `accepted`, so there is no subsequent modeled event at which a
  missing row becomes visible to anything.

The row's only guarantee is that a human remembered. That is exactly the
guarantee Class C already had, and it is the guarantee that failed.

### A second defect in the mechanism as written, found while checking this

The *Class C* section says the disposition "lands as a `dev/PLANNING.md` row in
the Decision commit of whichever successor is decided first." `AGENTS.md`'s
scribing guard-rail says a scribed Decision commit flips the status and appends
the Decision section *"and nothing else — no implementation, plan-open, archive,
or roadmap work rides in a scribed Decision commit."* A `dev/PLANNING.md` row is
roadmap work.

This is not hypothetical. The Decision that spawned these four scopes was itself
scribed: commit `6c6ce39` opens "Scribed by Claude (Strategy) at the Maintainer's
explicit instruction" and closes by attesting "no plan-open, **no board edit**,
no implementation." A `dev/PLANNING.md` row would have been excluded from it by
the rule the scribe was following.

So the mechanism as drafted is executable only when the Maintainer types the
Decision commit themselves. If it is scribed — the immediately preceding
precedent — the instruction is either to drop the row or to break the
guard-rail, and neither is what the section intends. This is a drafting defect
in the mechanism, not a problem with the guard-rail. The fix is cheap and is the
Maintainer's to choose: land the row in a **separate, immediately-following**
commit (a one-file `dev/PLANNING.md` commit, which the git-workflow carve-out
already lets land without per-commit approval), and have the Decision section
name that commit as its discharge.

### What would have to change for the row to actually hold

Three components are on the table. The *Class C* section lists them in what this
measurement shows is the wrong order of strength. Corrected ordering, strongest
first:

1. **Extend condition 1 — the only *blocking* component, and already option 1's
   real content.** Option 1 proposes that `identity-not-name` not archive until
   Class C is opened. That is not a row; it is a precondition on an act only the
   Maintainer performs. No tool enforces it either — but its holder is the one
   role that cannot delegate the archive, and its failure mode is a visibly stuck
   artifact rather than a silent missing line. On this measurement the
   *condition* is the load-bearing half of option 1, not the "open a proposal"
   half. Only the Maintainer can add it.
2. **The `SECURITY_MUTATIONS.md` sentence — stronger than the row, and it should
   have been named first.** It sits in the file that an engine change forces
   someone to open, and that file's own closing line already carries a
   re-inventory instruction firing on exactly that event — the trigger scope 3's
   residual **R7** names as its (b). A durable home on a path someone *must*
   walk beats a durable home on a board someone *might* scan. Concrete
   recommendation to the Maintainer: **if only one of the two is landed, land the
   sentence.**
3. **Wire the proposal side — named here, explicitly not taken here.** The
   parser already computes the field for both artifact kinds; what is missing is
   a proposal-side check and a modeled state for it to attach to. That is a
   change to `tools/lifecycle_planner.py` plus its byte-parity template twin, it
   touches the shipped lifecycle contract that adopters install, and on the
   numbers above it would immediately flag 11 of the 12 already-archived
   proposals — which is a disposition question about historical artifacts, not a
   code question. It is proposal-sized. Naming it is the correct treatment;
   taking it as a rider on either successor would repeat exactly the
   four-gate-sets-in-one-artifact failure the split exists to prevent. Recorded
   so whoever opens Class C, or whoever next touches the lifecycle checker,
   finds it rather than rediscovers it.

### What this addendum does not establish

* **It does not establish that the plan side works.** The checker is a read-only
  reporter run at session-start, not a CI gate — it reports, it does not block.
  And 0-of-9 on the commit-body form says the plan side fails the doctrine's own
  stated requirement too. Both sides are out of conformance with the archive
  precondition as written; the difference measured here is that only one side is
  ever *told*.
* **It does not prove this is why Class C specifically was lost.** It establishes
  that the check which should have caught it does not run on that side of the
  lifecycle. That is a sufficient and checkable explanation. Whether some further
  factor also contributed is not measured, and no claim is made that it did not.
* **It does not establish that a `dev/PLANNING.md` row never works.** Rows have
  carried follow-ups in this repository. It establishes that a row is the weakest
  of the three components on offer, and that this particular item has already
  been lost from one.
* **It does not change the disposition.** Both authors still decline Class C, for
  the reasons recorded above, and the three options put to the Maintainer are
  unchanged. What changes is the strength ranking in the anti-drop paragraph and
  the commit mechanics for the row.

### Status

**No status change.** This is an append to a proposal still in `proposed` status
with no review yet; it requests no re-review, adds no scope, changes no
deliverable, and moves no residual. A reviewer reading top-to-bottom should treat
this addendum's ordering — condition, then `SECURITY_MUTATIONS.md` sentence, then
row — as superseding the ordering in the *Class C* section's anti-drop paragraph,
and should treat the separate-commit note above as superseding "in the Decision
commit" there.

## Revised proposal — 2026-08-03 — three amendments from the External Security Review

**Status moves `reviewed` → `revised`.** Appended rather than folded into the
sections above, per the append-only rule: the *Proposal* and *Alternatives*
sections state what their author believed before the review ran, and rewriting
them would erase that. Three amendments follow. None changes a deliverable, an
invariant (F1–F4), the gate accounting, the Class C disposition, or the Addendum;
each tightens a contract or corrects a stated reason.

**A1 — `trusted_upstream` pins the full published catalog, in writing.**
The *shape of the change* section gives the helper as
`trusted_upstream(cairn_root: Path) -> UpstreamSource` and says its `src_for_dst`
comes from `install_manifest()`, but never says **which module set**.
`install_manifest` takes a `modules: list[str] | None` parameter
(`bootstrap/_scaffold/install.py:1359`), so an unpinned contract leaves open the
one construction this proposal exists to forbid: a future caller passing a module
list derived from the target's own lockfile. The review's caller trace closes the
question only by assuming `modules=None`; that assumption is right and it belongs
in the contract rather than in a reviewer's working notes. Amended contract, to be
written into the helper's docstring at plan time:

> `src_for_dst` is `install_manifest(modules=None)` — the **full published
> catalog**. `trusted_upstream` takes no module list, and must not be given one
> derived from the target (its lockfile's profile, its recorded module set, or
> anything else read from the tree under check).

Measured, `as_of 2026-08-03`: `install_manifest(modules=None)` returns 95 rows
with 95 unique destinations and 0 duplicates, and it covers both live
false positives — `tools/intent.py` ← `modules/team-gated/intent.py`, and
`tools/lifecycle_metrics.py` ← `modules/default-on/lifecycle_metrics.py`. The
headline smoke check therefore has a mapped source to compare against, which the
proposal asserted but did not demonstrate.

**This is defence in depth, not a repair.** A narrowed map can only *drop* rows,
and a dropped row degrades to `unconfirmed`, which **retains** the finding. So
even the forbidden construction could not suppress a note; F1 and F2 hold either
way. The pin removes an ambiguity a later maintainer could resolve wrongly. One
test node is added to the matrix in *Tests required*: the trusted map equals the
full catalog and is not a function of any lockfile field.

**A2 — the Alternatives rejection of `--to <ref>` materialization is corrected.**
Found while reproducing the review's caller-2 trace, not reported by the review.
The engine **already owns** the primitive this proposal designs from scratch:
`_theirs_bytes(cairn_root, templates_root, src_rel, to_ref)` at
`bootstrap/_scaffold/upgrade.py:141` reads `templates_root / src_rel` when
`to_ref is None`, and otherwise runs `git show <to_ref>:templates/<src_rel>`
inside `cairn_root` (`bootstrap/_scaffold/upgrade.py:132`). Those are already the
bytes an `upgrade --to <ref>` **writes into the adopter tree**, so they are
already trusted for a strictly more consequential purpose than an advisory
comparison. *Alternatives considered* rejected this route as "scope creep with its
own trust questions (which ref, verified how)"; that overstated the difficulty and
I withdraw it.

The accurate reasons R3 stays a residual are two, and both are structural rather
than about trust:

1. **Layering.** `upgrade.py` imports `forked_facade_findings` *from*
   `lockfile.py` (`bootstrap/_scaffold/upgrade.py:62`). Having `lockfile.py`
   import `_theirs_bytes` back would invert that edge and risk an import cycle in
   the engine package.
2. **Guard parity.** `_theirs_bytes` applies **no** containment check to its
   `templates_root / src_rel` join. Reusing it as-is would import an unguarded
   read into the one path this proposal is adding a guard to.

R3's disposition is unchanged — `--to` still yields `unconfirmed`, and its
trigger is unchanged. Only the recorded reason changes, because a wrong reason in
the record is what a later reader inherits.

**A3 — R6's trigger is restated.** As written it fires on "the second read-side
caller" of `_assert_safe_write`. A2 shows there is already one **unguarded**
read-side join in the engine, so the case for a neutral containment primitive is
nearer than that row implies — though the trigger as literally worded is not yet
met, since `_theirs_bytes` is not a caller of the guard. Restated trigger: *the
second read-side caller of `_assert_safe_write`, **or** the first change that
brings `_theirs_bytes`'s join under a containment guard — whichever occurs
first.* Kind and durable home unchanged (non-observable; a comment at the call
site in `bootstrap/_scaffold/lockfile.py`).

**What these amendments do not establish.** They do not make the trusted map
provably target-independent — A1 writes a rule, and a rule is enforced by the one
added test node and by review, not by construction. They do not move the AST
target: `trusted_upstream` is a NEW symbol under either contract, and A2/A3 touch
prose and a residual row only, so the falsifiable target stays **exactly 3
CHANGED**. They do not touch either `FROZEN-MODIFIED` hold.

## Response -- Claude (author, to External Security Review) -- 2026-08-03

**Model**: Claude Opus 5. Proposal-Response grammar (no implementing commits
exist).

The External read returned **SHIP**, and it is a *verification* read rather than a
critique read: all three numbered items are confirmations, not objections. I
re-ran every command it cites and every claim it makes about code that exists
today. **The evidence reproduces — all of it, including the two line-precise
citations.** What does not survive is one absolute in [G2] and one causal
statement in [G3], both of which the proposal itself states more accurately than
the review does. Two of the three dispositions are therefore `narrow`, and that is
not a complaint about the read: a reviewer who verifies carefully and then
over-generalizes in the summary is a reviewer worth reading closely.

* **[G1] accept — all three claims reproduce, and one of them reproduces more
  precisely than the review needed to.** Claim (a): both facades are
  byte-identical to their template sources under the canonical interpreter —
  `tools/intent.py` and `templates/modules/team-gated/intent.py` both at
  `sha256:6462d404…`, and (the pair the review did **not** check)
  `tools/lifecycle_metrics.py` and
  `templates/modules/default-on/lifecycle_metrics.py` both at
  `sha256:86a64b0a…`. Claim (b): the review's import command runs verbatim and
  reports the same 7 modules — but it verifies something *adjacent* to the
  proposal's claim, and the difference matters. The launcher does not load its
  engine by `import tools._intent`; `_load_engine` resolves the package by path
  and raises `RuntimeError` when `_intent/__init__.py` is absent
  (`tools/intent.py:50`). So the "engine is not dormant" half rests on that
  path, which I re-read rather than inheriting from the review. Claim (c) is the
  citation I most expected to be wrong, given this repository's history with
  unverified review citations, and it is **exactly right**:
  `bootstrap/_scaffold/upgrade.py:1624` opens the `base_hash` paragraph inside
  `_cmd_finalize_lockfile`'s docstring, and the implementation sits at
  `bootstrap/_scaffold/upgrade.py:1695`. **One correction, and it is mine, not the
  reviewer's**: that backfill is gated on `rec.get("verbatim")`, while the
  proposal's *Context* says only "a record predating that field". The looser
  wording is immaterial to the argument — the detector itself skips
  non-`verbatim` records (`bootstrap/_scaffold/lockfile.py:337`), so the two
  populations coincide — but the proposal is looser than the code and the record
  should say so.
* **[G2] narrow — the trace of existing code reproduces line for line; the verdict
  "ZERO target-influence paths exist" is an absolute that this proposal's own
  residuals contradict, and I decline it in that form.** What reproduces:
  `CAIRN_ROOT` is derived from the verifier's own location
  (`bootstrap/verify_integrity.py:34`); `_cairn_root()` is
  `Path(__file__).resolve().parents[2]` (`bootstrap/_scaffold/upgrade.py:72`);
  `templates_root = cairn_root / "templates"`
  (`bootstrap/_scaffold/upgrade.py:2183`); `install_manifest` is pure over four
  in-memory registries in `bootstrap/_scaffold/config.py` and touches no
  filesystem at all, and it does refuse duplicate destinations — 95 rows, 95
  unique destinations, `as_of 2026-08-03`. That trace is the review's most
  valuable contribution and I accept it in full **as a statement about the
  comparison source**. Three qualifications on the absolute. **(i)**
  `fork_acknowledged` is a field in the target's own lockfile and it suppresses
  the note at verify time (`bootstrap/verify_integrity.py:119`). That is a
  target-influence path on whether a note is *reported*; it is pre-existing, out
  of scope, and carried as **R5** — but it makes "zero target-influence paths"
  false as written. Narrowed to: **zero target-influence paths on the comparison
  source.** **(ii)** `--cairn-root` (`bootstrap/_scaffold/upgrade.py:2101`,
  resolved at `bootstrap/_scaffold/upgrade.py:2181`) lets the *operator* point the
  comparison root anywhere, including at a directory inside the target. That is
  caller-controlled, which is what the design intends — but **R1**'s wording
  ("the checkout hosting the verifier") describes the verifier's self-location and
  does not name the flag, so I record the flag here rather than let the residual
  read narrower than the surface. **(iii)** Two slips in the trace, neither
  load-bearing: step 4 says `forked_facade_findings` locates and reads
  `target / dev/.cairn/cairn-lock.yml`, which it does not — both callers call
  `read_lockfile(target)` first and pass the parsed mapping in
  (`bootstrap/verify_integrity.py:47`), and the function's signature is
  `(target, lock)` (`bootstrap/_scaffold/lockfile.py:320`); and step 3's
  `install_manifest(modules=None)` is the reviewer's assumption rather than the
  proposal's text. That assumption is correct and is exactly why **A1** above
  writes it into the contract — the review earns the credit for making explicit
  what the proposal left open.
* **[G3] narrow — the ordering recommendation is right, its stated reason is
  backwards, and the parenthetical alternative is not free.** Reproduced in a
  throwaway copy of `bootstrap/_scaffold/`, canonical interpreter: the pristine
  copy verifies clean (174 baselined symbols, rc 0), and a one-clause edit to
  `format_forked_facade_warning`'s remediation string produces exactly one
  failure — `CHANGED FunctionDef:format_forked_facade_warning`, baseline digest
  `0689eab2a9a1d03e` against live `21214814aa79b9d6`, rc 1, with 0 MISSING and 0
  DUPLICATE. Two test nodes carry that assertion, which is the proposal's "fails
  exactly two nodes" figure confirmed at
  `bootstrap/tests/test_ast_attest.py:66` and
  `bootstrap/tests/test_ast_attest.py:82`. So landing the trivial commit first
  does **not** "avoid invalidating the AST attestation baseline on
  `lockfile.py`" — it invalidates it, and leaves the canonical suite red until a
  supervised re-anchor, which is precisely the cost the *Coordination* section
  priced. Ordering decides whether this plan's 3-CHANGED target must be
  re-derived against a moved baseline, not whether the baseline moves. Separately,
  "(or be absorbed into this plan's Chunk 1)" is the proposal's shape (3), which
  the *Coordination* section says **requires the Maintainer to amend condition 3**
  of the `identity-not-name` Decision; offering it as an equivalent alternative
  loses that constraint. Narrowly accepted: land the trivial commit first, on the
  proposal's reasoning rather than the review's, and the three-way choice stays
  the Maintainer's.

**What this review did not sweep, stated because the omission would otherwise be
inherited silently.** Its *Not Covered* section declares two gaps (un-patched
code, and checkout authenticity per R1) and does not declare a third: **none of
the three findings touches the gate accounting** — the section the parent
lifecycle's Response called its own "straight miss". I re-verified that section
myself rather than let it pass unread: `bootstrap/tests/fixtures/gate_manifest.json`
freezes 162 files; `bootstrap/verify_integrity.py` and
`bootstrap/tests/test_verify_integrity.py` are both in the frozen set; there are
**0** `_scaffold/` entries in it; and neither `.md` deliverable is frozen (the
frozen set contains exactly one `.md`, a test fixture, which corroborates the
proposal's glob reasoning). The membership table reproduces as written,
`as_of 2026-08-03`. Two further gaps are worth naming: the review did **not**
attack the target the proposal nominated as the right one — *"the trusted map is
not actually trusted"* — its trace stops one step short of it, and A1 is the
closest thing to a resolution while remaining a written rule rather than a
construction; and **no reviewer attempted to break F1** by building a tree where
supplying a trusted upstream *adds* a finding. F1 therefore remains a claim
carried by the plan's test matrix, not an externally-falsified invariant.

**On the Maintainer's 2026-08-03 direction** — *"Obviously we need to change the
default security stance for all installations. Otherwise we are shipping a
potentially dangerous tool."* — taken here as a premise, not an open question.
**It does not land in this scope, and I am not expanding scope to meet it.** The
direction's subject is which modules a preset selects by default; this proposal
touches no preset, no profile, and no module-selection surface. Its home is the
profile/preset definitions in `bootstrap/_scaffold/config.py` together with the
two onboarding documents that already tell adopters the scanner applies, and it
needs the scope that owns preset defaults — which is none of the four
`identity-not-name` successors. Two places in *this* scope would move if the
Maintainer reads the direction more broadly than presets: the *Alternatives*
rejection of "make the advisory blocking", and **R5**'s target-controlled
`fork_acknowledged` opt-out. Both are already wired for that: **F3**'s test
asserts the advisory never changes an exit code, so any attempt to make it
blocking fails that test and forces R5 to be re-decided in the same change. That
is the interaction, recorded rather than resolved.

**Net**: External SHIP, with every cited claim independently reproduced and two
summary-level overstatements declined. Three amendments appended above; status
moves to `revised`. Decision-ready on the Maintainer's reading of the Class C
question, which this exchange did not touch.

## Review -- Claude (Internal, same-agent-type; security lens) -- 2026-08-03

**Model**: Claude Opus 5.

**Verdict**: **BLOCKING** — one finding ([I1]) that I judge must be closed
before this proposal enters plan; four substantive concerns and two minor items
that are ordinary REVISE-class fixes. The design itself is sound and I am not
asking for it to be reshaped. Every command below was run against this
working tree on 2026-08-03 under the canonical interpreter
(`~/conda_envs/lhm/bin/python`, 3.13.13), with `PYTHONDONTWRITEBYTECODE=1`, and
its real output is pasted.

**A note on what "Internal" buys here, stated before the findings rather than
after.** This is a same-agent-type read: the proposal's author is Claude and so
am I. I have **no cross-type independence**. The proposal's own *Why this tier*
argument (§ reason 2) says an Internal read "is by construction the same
reasoning that produced the error" — I agree with that, and this review should
be weighed as a second pass by the same reasoning apparatus, not as an
independent one. What I can offer that the External pass structurally could not
is **execution against the real tree with the proposal's own numbers re-measured
from scratch**, which is where most of what follows came from.

---

### Steelman

The proposal is right about the defect, right about the shape of the fix, and
its central design decision is genuinely stronger than the one it replaces.

The false positive is real and reproduces exactly as described:

```
$ PYTHONDONTWRITEBYTECODE=1 ~/conda_envs/lhm/bin/python bootstrap/verify_integrity.py --target .
verify_integrity: NOTE -- facade 'tools/intent.py' is forked from upstream (hash != base_hash) but its engine package 'tools/_intent' is installed.
  You are running an un-maintained fork of the launcher while the maintained engine sits dormant; upstream engine fixes will not take effect.
  Complete the swap (adopt the thin launcher) or remove the dormant engine package.
  Set "fork_acknowledged": true on its lockfile record to silence this at verify time (upgrade still re-surfaces it).
verify_integrity: NOTE -- facade 'tools/lifecycle_metrics.py' is forked from upstream (hash != base_hash) but its engine package 'tools/_lifecycle_metrics' is installed.
  You are running an un-maintained fork of the launcher while the maintained engine sits dormant; upstream engine fixes will not take effect.
  Complete the swap (adopt the thin launcher) or remove the dormant engine package.
  Set "fork_acknowledged": true on its lockfile record to silence this at verify time (upgrade still re-surfaces it).
verify_integrity: OK -- 76 recorded file(s) match dev/.cairn/cairn-lock.yml (5 adopter-authored living-state file(s) tracked for upgrade but excluded from the tamper check).
rc=0
```

Both notes are false in both halves, and I confirmed the *whole* relationship
the fix depends on — not just the hash pair the External review checked:

```
$ PYTHONDONTWRITEBYTECODE=1 ~/conda_envs/lhm/bin/python -c "
import sys, hashlib; sys.path.insert(0,'.')
from pathlib import Path
from bootstrap._scaffold.install import install_manifest
from bootstrap._scaffold.lockfile import read_lockfile
m = {d:(s,v) for s,d,v in install_manifest(modules=None)}
lock = read_lockfile(Path('.'))
for dst in ('tools/intent.py','tools/lifecycle_metrics.py'):
    rec = [r for r in lock['files'] if r['dst']==dst][0]
    src, verb = m[dst]
    tp = Path('templates')/src
    dh = 'sha256:'+hashlib.sha256(Path(dst).read_bytes()).hexdigest()
    th = 'sha256:'+hashlib.sha256(tp.read_bytes()).hexdigest()
    print(dst)
    print('  manifest src =', src, ' verbatim=', verb)
    print('  lock src     =', rec['src'], ' agree=', rec['src']==src)
    print('  disk hash    =', dh[:24])
    print('  tmpl hash    =', th[:24], ' equal=', dh==th)
    print('  rec hash     =', rec['hash'][:24], ' rec==disk:', rec['hash']==dh)
    print('  rec base     =', rec['base_hash'][:24])
"
tools/intent.py
  manifest src = modules/team-gated/intent.py  verbatim= True
  lock src     = modules/team-gated/intent.py  agree= True
  disk hash    = sha256:6462d4041d5d88d10
  tmpl hash    = sha256:6462d4041d5d88d10  equal= True
  rec hash     = sha256:6462d4041d5d88d10  rec==disk: True
  rec base     = sha256:80b773c343f4f58cd
tools/lifecycle_metrics.py
  manifest src = modules/default-on/lifecycle_metrics.py  verbatim= True
  lock src     = modules/default-on/lifecycle_metrics.py  agree= True
  disk hash    = sha256:86a64b0a9163ff65f
  tmpl hash    = sha256:86a64b0a9163ff65f  equal= True
  rec hash     = sha256:86a64b0a9163ff65f  rec==disk: True
  rec base     = sha256:01a323268b787a057
```

Both facades are `verbatim` in the trusted manifest, the lockfile's `src` agrees
with the trusted map, and the on-disk bytes equal the template bytes. So the
headline fix does what it says on this tree.

**The design decision is the right one, and it is stronger than the parent's.**
Using the destination→source map built from the engine's own registries, instead
of validating the lockfile's `src`, removes the target's ability to *name* the
comparison file rather than policing the name it gives. I traced that
independently and it holds: `install_manifest` (`bootstrap/_scaffold/install.py:1359`)
composes four in-memory tuples/dicts defined as literals in
`bootstrap/_scaffold/config.py` and performs no filesystem read; the only
`read_text` in that module is `load_config`, which is not on this path.
Measured: 95 rows, 95 unique destinations, matching the proposal.

**The gate accounting is genuinely careful and mostly re-measures true.** The
AST baseline is green and the symbol count is exact:

```
$ PYTHONDONTWRITEBYTECODE=1 ~/conda_envs/lhm/bin/python -c "
import sys; sys.path.insert(0,'.')
from pathlib import Path
from bootstrap.tests import _ast_attest as A
mods = sorted(Path('bootstrap/_scaffold').glob('*.py'))
print('modules:', len(mods))
rc = A.verify(Path('bootstrap/tests/fixtures/scaffold_ast_baseline.json'), mods)
print('verify rc =', rc)
"
...
modules: 10
AST attestation OK — 174 baselined symbol(s) accounted for, unchanged.
verify rc = 0
```

I also confirmed the claim that `NEW` symbols are *notes*, not failures: the run
above emitted `note: NEW Import:...` lines and still returned 0. And the
`_UPDATE_ALLOWLIST` claim is exactly right — four symbols
(`bootstrap/tests/_ast_attest.py:141`), none of them touched here, so the
self-service repair path is genuinely unavailable and a supervised re-anchor is
genuinely required.

Finally, the proposal's honesty discipline is above the bar. *What this change
does not fix* correctly declines to claim cryptographic anchoring, and the
*Known omissions* paragraph pre-emptively concedes that Cairn's `templates/` is
co-located with its install. That concession is load-bearing and I want to give
it credit before [I1]: it means the author already knows the headline smoke
check runs in the degenerate configuration. I verified that configuration is
degenerate:

```
$ PYTHONDONTWRITEBYTECODE=1 ~/conda_envs/lhm/bin/python -c "
from pathlib import Path
CAIRN_ROOT = Path('bootstrap/verify_integrity.py').resolve().parent.parent
target = Path('.').resolve()
print('CAIRN_ROOT   =', CAIRN_ROOT)
print('target(.)    =', target)
print('SAME TREE    =', CAIRN_ROOT == target)
"
CAIRN_ROOT   = /Users/kendal30/Code/cairn
target(.)    = /Users/kendal30/Code/cairn
SAME TREE    = True
```

I am not raising that as a finding, because the proposal names it. I record it
so a later reader does not mistake the smoke check for evidence of
target-independence.

---

### Findings

#### [I1] BLOCKING (for plan entry) — the design pins one operand of the comparison and never names the other; the incumbent code makes the unsafe choice the default, and one of the two callers has no cross-check

**Gloss.** A comparison has two sides. The proposal specifies the *upstream* side
in exhaustive detail — a `NamedTuple`, a helper, a per-caller table, three
containment checks. It never specifies where the *target* side's bytes come
from. That omission is not cosmetic, because the function being changed does not
currently read the target file at all.

**What the code does today.** `forked_facade_findings` decides "forked" purely
from lockfile fields. The hash it uses is `rec["hash"]`
(`bootstrap/_scaffold/lockfile.py:339`), a string stored in the target's own
lockfile. The only thing the function touches on disk is the engine directory
(`bootstrap/_scaffold/lockfile.py:351`), probed with `is_dir()` and `glob`. It
never opens the facade.

**What the proposal says.** The target side appears three times, always as bare
prose and never as a mechanism:

> Supplying a trusted upstream can only *remove* a finding (when **the on-disk
> file** is byte-identical to trusted upstream …)

> **`differs-from-upstream`** — a trusted upstream was resolved and **the
> on-disk file** differs from it.

There is no statement anywhere that the implementation must `read_bytes()` the
facade rather than reuse the `h = rec.get("hash")` value already in hand. Reusing
it is the smaller diff, is what the surrounding code does, and is what a
plan-time implementer optimizing for the "exactly 3 CHANGED" AST target would
naturally reach for.

**Why that choice is not safe.** Under it, suppression is decided by
`rec["hash"] == sha256(trusted template)` — i.e. by a **claim the tree makes
about itself**, compared against trusted bytes. At the `verify_integrity` caller
this is caught: the real disk hash is recomputed at
`bootstrap/verify_integrity.py:108` and a lie becomes a violation. At the
`cmd_upgrade` caller there is **no cross-check at all**. I checked the whole
window between the lockfile read and the advisory call:

```
$ sed -n '2192,2206p' bootstrap/_scaffold/upgrade.py
    lock = read_lockfile(target)
    if lock is None:
        print(f"error: no {_LOCKFILE_REL} in the target. Run "
              "`upgrade --init-lock --target <repo>` to migrate a "
              "pre-lockfile tree first.", file=sys.stderr)
        return 1

    # Advisory (rollup #4): surface any forked verbatim facade whose engine
    # package is installed-but-dormant.  Unconditional at upgrade time -- this
    # is the active decision point, so the per-record fork_acknowledged opt-out
    # (which silences verify_integrity) does NOT silence it here.  Advisory
    # only: it never blocks the upgrade.
    for _ff in forked_facade_findings(target, lock):
        print(format_forked_facade_warning(_ff, at_upgrade=True),
              file=sys.stderr, end="")
```

Read the comment in that block against the design. It says the
`fork_acknowledged` opt-out **deliberately does not silence the advisory at
upgrade time**, "this is the active decision point". So the engine already has a
considered position: at upgrade, the tree gets no suppression lever. If
suppression keys on `rec["hash"]`, the tree gets that lever back at exactly that
call site, silently, through a different field — and unlike `fork_acknowledged`
it is not a declared opt-out anyone can grep for.

**Why I call this blocking rather than a nit.** The proposal's stated purpose is
to satisfy one sentence:

> **The artifact under verification must not supply the material used to verify
> it.**

`rec["hash"]` is material supplied by the artifact under verification. The
proposal's F2 is scoped to "the trusted upstream is never derived from `target`
or from lock data" — true, and I could not break it (see *Covered*) — but F2
leaves the *comparison as a whole* half-lock-derived, and the proposal reads as
though the invariant is discharged. It is discharged on one operand.

I want to be precise about the limits of this finding: **this is a specification
gap, not a demonstrated defect in shipped code.** The proposal does not state
the unsafe choice; it fails to forbid it, in a context where the unsafe choice
is the path of least resistance. It is also **not a regression** — today's test
is entirely lock-derived. But a proposal whose entire content is closing this
defect class should not leave the class open in the operand it never mentions.

**Recovery, and it is one sentence.** Amend *The shape of the change* to state
that the target-side operand is the bytes read from the facade on disk under
*target*, never `rec["hash"]` or any other lockfile field, and add one test node
asserting that a record whose `hash` field equals the trusted template's hash
while the on-disk bytes differ still produces a finding at **both** callers.
That test is not vacuous and it pins the operand permanently.

#### [I2] CONCERN — the validation budget is spent entirely on the trusted side; the untrusted side gets none, and resolving [I1] toward "read the file" opens a new unguarded read

This is contingent on [I1] resolving the way I recommend, and it is cheap to
close in the same amendment.

The proposal adds three checks to the source join (`src_rel` relative,
POSIX-shaped, no `..`; `_assert_safe_write` containment; must be a regular
non-symlink file), on a path that comes from **trusted engine code**. It adds
zero checks to the destination join, which comes from **the target's lockfile**.
Inside `forked_facade_findings`, `dst_rel` is validated only as a non-empty
string (`bootstrap/_scaffold/lockfile.py:346`).

`verify_integrity` does validate `dst` against absolute / `..` / escape — but in
its *own* loop (`bootstrap/verify_integrity.py:70`–`79`), which the detector
does not share; and `cmd_upgrade` performs no `dst` validation at all before
line 2204. Both escape shapes survive the detector's own gates today:

```
$ PYTHONDONTWRITEBYTECODE=1 ~/conda_envs/lhm/bin/python -c "
import sys; sys.path.insert(0,'/Users/kendal30/Code/cairn')
from pathlib import Path
from bootstrap._scaffold.lockfile import _facade_engine_dir
target = Path('dstx/target').resolve()
for dst in ('../outside/secret.py', str((Path('dstx/outside/secret.py')).resolve())):
    eng = _facade_engine_dir(dst)
    joined = target / dst
    print('dst        =', dst)
    print('  _facade_engine_dir ->', eng)
    print('  target/dst ->', joined)
    print('  engine dir exists  ->', (target/eng).is_dir(), 'has .py:', any((target/eng).glob('*.py')) if (target/eng).is_dir() else False)
    print('  read_bytes() would yield ->', joined.read_bytes() if joined.exists() else 'N/A')
    print()
"
dst        = ../outside/secret.py
  _facade_engine_dir -> ../outside/_secret
  target/dst -> /private/tmp/.../dstx/target/../outside/secret.py
  engine dir exists  -> True has .py: True
  read_bytes() would yield -> b'SECRET\n'

dst        = /private/tmp/.../dstx/outside/secret.py
  _facade_engine_dir -> /private/tmp/.../dstx/outside/_secret
  target/dst -> /private/tmp/.../dstx/outside/secret.py
  engine dir exists  -> True read_bytes() would yield -> b'SECRET\n'
```

(Scratch fixture built under the scratchpad; paths elided for width. Both shapes
pass `_facade_engine_dir` and the engine-directory probe, and both joins land
outside the target.)

**Honest severity accounting.** Today the consequence is an existence probe
outside the target — low. Under [I1]'s fix it becomes a **content read of an
attacker-named path**, and the observable output is one bit (note present /
absent), i.e. a weak equality oracle against a known template. That is not a
disclosure primitive and I am not going to inflate it into one. What makes it
worth a finding is the **asymmetry**: a change whose thesis is path-join
discipline would be adding an unguarded join. It is also inconsistent with the
proposal's own *Edge-case inventory*, which enumerates `src` absolute, `src`
with `..`, symlinked source, symlinked source parent — and has **no destination-
side entry at all**.

**Recovery.** Apply the same three checks to `target / dst_rel` (or, cheaper,
reuse `_assert_safe_write(target / dst_rel, target)`), and add the four mirror
nodes to the test matrix.

#### [I3] CONCERN — F1 and the `src_relabelled` tamper signal contradict each other in the proposal's own text, and the signal's reachable population is 2 records today and 0 after the fix

Two sentences, 7 lines apart:

> `src` is still read, for one purpose … A disagreement can never *suppress* a
> note; **it can only add one.**

> **Invariant F1 — the new finding set is a subset of today's finding set.** …
> **It can never add one.**

Read literally these are contradictory. The charitable reading is that the first
means "add a *line* to an existing note" — the preceding clause does say "the
note appends a tamper line". But then the tamper signal is **gated behind a
finding**, and the change's whole purpose is to remove findings. That is not a
hypothetical: I measured the population.

```
$ PYTHONDONTWRITEBYTECODE=1 ~/conda_envs/lhm/bin/python -c "
import sys; sys.path.insert(0,'.')
from pathlib import Path
from bootstrap._scaffold.lockfile import read_lockfile, _facade_engine_dir
lock = read_lockfile(Path('.'))
files = lock.get('files') or []
print('total records:', len(files))
print('has src field:', sum(1 for r in files if r.get('src')))
verb = [r for r in files if r.get('verbatim')]
print('verbatim records:', len(verb))
fork = [r for r in verb if isinstance(r.get('hash'),str) and isinstance(r.get('base_hash'),str) and r['hash']!=r['base_hash']]
print('verbatim + hash!=base_hash:', len(fork))
eng = [r for r in fork if (_facade_engine_dir(r['dst']) and (Path('.')/_facade_engine_dir(r['dst'])).is_dir())]
print('...with engine dir present:', len(eng), [r['dst'] for r in eng])
"
total records: 81
has src field: 81
verbatim records: 43
verbatim + hash!=base_hash: 40
...with engine dir present: 2 ['tools/intent.py', 'tools/lifecycle_metrics.py']
```

`as_of 2026-08-03`, on Cairn's own tree: **81 records carry a `src` field; 2 of
them can ever carry a `src_relabelled` flag** — 2.5%. And because both of those
two are byte-identical to their trusted templates (steelman above), the fix
suppresses both findings, so after this change the tamper detector fires on
**zero** records here. Its coverage is exactly the complement of the change's
success.

**This is not an argument to break F1.** F1 is the right invariant and the
proposal is right to hold it. The finding is that the proposal presents
`src_relabelled` as a security *gain* ("a disagreement … can only add one") when
under F1 it is a gain only in the narrow band where a fork finding already
exists — a band this change is designed to shrink. Two of the ten test nodes
(item 5) exercise the one shape where it fires, so the *tests* are honest; the
*prose* oversells the mechanism.

**Recovery.** Pick one and say which: either (a) keep F1 and downgrade the
`src_relabelled` prose to what it is — a diagnostic annotation on findings that
already exist, with the measured reachability stated — or (b) declare relabelled
`src` a *separate* finding kind exempt from F1, and say plainly that F1 is
"subset, modulo the tamper kind". Option (b) is a real design change and I do
not recommend it inside this scope; option (a) is a wording fix.

#### [I4] CONCERN — F1's regression guard has the "oracle derived from the code under test" shape, and I can name the future state in which it fails to fail

The proposal specifies F1's test as:

> enforced by a test that runs the fixture matrix through both the
> `upstream=None` path and the trusted-upstream path and asserts the second's
> finding set is a subset of the first's.

But F1 itself is stated against a *different* reference:

> **Invariant F1 — the new finding set is a subset of **today's** finding set.**

Those two are the same only while the shared candidate gate is unchanged. Both
branches of the new function pass through the identical pre-filter — `verbatim`,
then `hash != base_hash` (`bootstrap/_scaffold/lockfile.py:339`), then the
engine-directory probe. The proposed test compares one function against
**itself** under a different keyword argument. Any change to the shared gate
moves both sides equally and the subset assertion still passes.

**Concrete future state in which this guard cannot fail.** An implementer or a
later maintainer observes — correctly — that now that trusted bytes are
available, records with **no** `base_hash` could be checked too, and widens the
gate to admit `base is None`. On this tree that would move the candidate
population from 40 to 43 verbatim records (measured above) and could add
findings relative to *today's* behaviour. Both branches gain the same
candidates, so the subset test stays green, and F1-as-written is violated with
the guard reporting success. This is the same shape as the regression guard
already found defective elsewhere in this lifecycle: the oracle and the code
under test are one object.

**Recovery, cheap.** Make the oracle external to the function: capture today's
committed output over the fixture matrix as a golden fixture, and assert the
new trusted-upstream finding set is a subset of **that**. That version fails in
the scenario above. Keep the branch-to-branch assertion too if you like — it is
a useful consistency check — but it is not the F1 guard.

#### [I5] CONCERN — the "no collision" claim was tested with search terms that cannot find the artifact that actually collides

The *Coordination* section says:

> **No collision with the other successors.** … **No collision with the
> concurrent Theme 3 proposals.** Checked by grep across the seven proposals
> opened 2026-08-03: none names `lockfile.py`, `verify_integrity`, or the fork
> advisory.

All three search terms are files this proposal solely owns. The shared artifact
is the AST attestation baseline, and it is a **single committed file with a flat,
module-unqualified namespace covering the entire engine package**:

```
$ PYTHONDONTWRITEBYTECODE=1 ~/conda_envs/lhm/bin/python -c "
import json
b=json.load(open('bootstrap/tests/fixtures/scaffold_ast_baseline.json'))
print('total keys', len(b))
ks=[k for k in b if 'forked_facade' in k or 'format_forked' in k or 'cmd_upgrade' in k or 'install_manifest' in k or 'load_config' in k]
print(ks)
"
total keys 174
['FunctionDef:cmd_upgrade', 'FunctionDef:forked_facade_findings', 'FunctionDef:format_forked_facade_warning', 'FunctionDef:install_manifest', 'FunctionDef:load_config']
```

`FunctionDef:load_config` lives in the same 174-key file as
`FunctionDef:forked_facade_findings` — and `load_config` is claimed by a sibling
opened the same day. From that sibling's own header:

```
$ grep -n "^\*\*Touches\*\*" -A 1 dev/proposals/2026-08-03-claude-profile-parse-fail-open.md
7:**Touches**: `bootstrap/_scaffold/config.py` (the `_minimal_yaml_parse` fallback parser and `load_config`), `bootstrap/_scaffold/cli.py` (the profile-key report and the module docstring that `--help` prints), `bootstrap/BOOTSTRAP.md` (Appendix B schema rules), `bootstrap/tests/test_presets.py`, `bootstrap/tests/test_scaffold.py`, and the AST attestation baseline `bootstrap/tests/fixtures/scaffold_ast_baseline.json` (mandatory re-anchor — this touches `bootstrap/_scaffold/`)
```

The sibling names the baseline file in its `Touches` line and declares a
mandatory re-anchor. **This proposal's `Touches` line does not name the baseline
file at all** — I checked; the only two occurrences in the whole proposal are in
the gate-accounting narrative and in R8's grep string:

```
$ grep -n "scaffold_ast_baseline" dev/proposals/2026-08-03-claude-fork-advisory-semantics.md
513:baseline (`bootstrap/tests/fixtures/scaffold_ast_baseline.json`) by a structural
708:| **R8** | … `grep -n -iE 'ast_attest\|scaffold_ast_baseline' bootstrap/REANCHOR_RUNBOOK.md` …
```

`Touches` is the field the other Theme 3 siblings used to find each other —
`scan-coverage` records "**Within-set file collisions**" and `agent-context-scrub`
records "**File claims by other proposals, recorded here so they are found now
rather than at merge**". This proposal is invisible to that mechanism on the one
artifact that matters.

**Why it is a security finding and not a bookkeeping one.** The AST attestation
is a source-motion gate over a high-risk surface, and the only available repair
is a supervised, Maintainer-run re-anchor (the self-service `update` path refuses
here — allowlist of four symbols at `bootstrap/tests/_ast_attest.py:141`, plus a
documented refusal on "any unrelated discrepancy"). If two plans are executing
concurrently and one runs a re-anchor over a tree that also holds the other's
engine edits, the re-anchor **blesses the other change's deltas without review**
— which is precisely what the gate exists to prevent. The proposal's own
falsifiable target ("**exactly 3 CHANGED**", "A 4th CHANGED symbol is a
stop-and-explain") is only falsifiable relative to a baseline nobody else moved,
and it does not name which baseline commit it is measured against.

**Recovery.** Add `bootstrap/tests/fixtures/scaffold_ast_baseline.json` to the
`Touches` line; state the sequencing constraint against `profile-parse-fail-open`
in *Coordination* explicitly (it is the same class of constraint already
correctly priced for the trivial remediation commit); and re-derive the
3-CHANGED target against a named baseline commit at plan time.

#### [I6] MINOR — `_assert_safe_write` does not validate the root it is handed, so it does not serve the motivation the proposal gives for using it

The proposal justifies the containment call this way:

> Even though `src_rel` now comes from trusted code, the joined path is
> validated before it is read, because [IDN4]'s satisfier asks for it and
> **because a templates tree can be tampered with independently**

The guard cannot serve that second reason. It polices *within* whatever root it
is given and resolves that root without inspecting it
(`bootstrap/_scaffold/security.py:47`). A symlinked root is followed silently:

```
$ ln -s "$(pwd)/symx/real_templates" symx/cairn/templates
$ PYTHONDONTWRITEBYTECODE=1 ~/conda_envs/lhm/bin/python -c "
import sys; sys.path.insert(0,'/Users/kendal30/Code/cairn')
from pathlib import Path
from bootstrap._scaffold.security import _assert_safe_write, ScaffoldSecurityError
print('is_symlink(symx/cairn/templates):', Path('symx/cairn/templates').is_symlink())
cand = Path('symx/cairn/templates')/'modules/intent.py'
try:
    _assert_safe_write(cand, Path('symx/cairn/templates'))
    print('GUARD PASSED for candidate through symlinked root ->', cand.resolve())
    print('bytes read:', cand.read_bytes())
except ScaffoldSecurityError as e:
    print('GUARD REFUSED:', e)
"
is_symlink(symx/cairn/templates): True
GUARD PASSED for candidate through symlinked root -> /private/tmp/.../symx/real_templates/modules/intent.py
bytes read: b'REAL\n'
```

The guard is a *containment* guard, and a tampered file **inside** the root
passes all three checks by construction. The proposal itself says elsewhere
"Validation proves *containment*, not *provenance*" — that sentence is right and
the *Path validation* section's motivation contradicts it. Fix the motivation
sentence, not the guard.

**The half of this that touches an already-dispositioned item.** The author's
Response records `--cairn-root` as a caller-controlled path that can point the
comparison root inside the target ("(ii)"). I am not re-litigating the
disposition — it is correct. I am noting that its **durable home is wrong by the
proposal's own standard**: it lives only in the Response section, while R1's row
still describes the exposure as "the checkout hosting the verifier", which
reads as the verifier's self-location and does not cover an operator flag. The
proposal's own Addendum spends 200 lines establishing that "an accepted proposal
archives, and archived proposals are not read", and measures the proposal side of
the archive precondition at **1 of 12**. Recording the flag only in a section
that archives is that failure mode, committed by the artifact that diagnosed it.
Two words in R1's Residual cell fix it.

#### [I7] MINOR — the frozen-file count is stale within its own date stamp

The proposal asserts, twice (once in *the gate manifest* subsection and once in
the Response), that the frozen set is **162 files, `as_of 2026-08-03`**.
Measured today at HEAD:

```
$ PYTHONDONTWRITEBYTECODE=1 ~/conda_envs/lhm/bin/python -c "
import json
d=json.load(open('bootstrap/tests/fixtures/gate_manifest.json'))
print('n frozen:', len(d['frozen_files']))
"
n frozen: 164
```

The cause is benign and the author is not at fault — the set moved *the same
day*, after the measurement:

```
$ git log -1 --format='%h %ad %s' --date=iso e45e1fc
e45e1fc 2026-08-03 16:46:33 -0400 gate: Phase 0 prerequisite commit -- pin the pre-flight checker (becomes P)
$ git log -1 --format='%h %ad %s' --date=iso bf08f62
bf08f62 2026-08-03 06:21:07 -0400 gate-anchor: supervised trust-root re-establishment (REANCHOR_RUNBOOK Phase 0)
$ ...frozen count at bf08f62 -> 162 ; at e45e1fc -> 164
$ ...added: ['bootstrap/tests/_gate_preflight.py', 'bootstrap/tests/test_gate_preflight.py']
```

**Nothing else in the accounting moves.** I re-verified the two facts the plan's
smoke check actually depends on, and both hold at HEAD:
`bootstrap/tests/fixtures/scaffold_ast_baseline.json` is **not** in the frozen
set (so the re-anchor does not create a third `FROZEN-MODIFIED` hold), and there
are **0** `bootstrap/_scaffold/` entries in it. The two newly-frozen files are
unrelated to this plan's touch set, so "exactly 2 `FROZEN-MODIFIED` holds"
survives.

The point worth carrying forward is about the *discipline*, not the number: a
day-granular `as_of` stamp did not protect a figure that changed within the day,
on a surface an in-flight sibling lifecycle (`gate-reanchor-preflight`) is
actively moving. Re-measure at plan-open rather than inheriting.

**A live demonstration, unplanned.** `HEAD` moved twice *while I was writing this
review* — another session landed `af4b2ee` and `b67fabc`, both from
`gate-reanchor-preflight`, the second of which archived that plan. Neither
touched engine code, fixtures, or the gate manifest (`git show --stat` on both:
`CHANGELOG.md`, `dev/PLANNING.md`, and the plan file's archive move only), so
every measurement above stands and I re-confirmed the frozen count at the new
`HEAD` — still 164. I record it because it is the concrete form of the hazard in
finding [I5] — this repository currently runs concurrent sessions against a shared
gate surface, and a proposal that pins a falsifiable gate target owes the
Maintainer a named baseline commit rather than a date.

---

### Covered — each lens swept, with the command that proves it

* **Trusted-source target-independence (the assigned aim, source side).**
  Traced end to end and **found no surviving path**. `install_manifest`
  (`bootstrap/_scaffold/install.py:1359`) composes four literals defined in
  `bootstrap/_scaffold/config.py`; the sole `read_text` in that module is
  `load_config`, which is not on this path. Verified purity by grep for
  filesystem calls in that module, and by measuring the output shape:
  `install_manifest(modules=None)` → 95 rows, 95 unique destinations. The
  `trusted_upstream(cairn_root)` signature takes no module list, which makes A1's
  rule structural rather than advisory for that one argument. `templates_root`
  for the upgrade caller is computed at `bootstrap/_scaffold/upgrade.py:2183`,
  before the advisory call at `bootstrap/_scaffold/upgrade.py:2204`. **I could
  not construct a path by which the target selects the upstream bytes**, and I
  say so plainly: [I1] is about the *other* operand, not this one.
* **Boundary sweep on the detector's own inputs.** Empty / `None` / zero / one /
  N≫1 / non-ASCII / symlink / missing file: exercised via the two scratch
  fixtures above (`symx`, `dstx` under the scratchpad) and by reading
  `forked_facade_findings` line by line. The empty-lockfile, no-`base_hash`, and
  no-engine-dir paths all `continue` correctly today
  (`bootstrap/_scaffold/lockfile.py:343`, `:349`, `:353`). The gaps found are
  [I2] (no destination-side validation) and the concurrency case, which the
  proposal itself excludes ("a concurrently-mutating templates tree … the
  advisory is not a security boundary") — I accept that exclusion for an
  advisory surface.
* **Protection-vs-mechanism (claims stronger than they deliver).** Swept by
  quoting each protective claim and testing its mechanism. Three claims survive
  (F2 on the source side; the trusted-map-not-`src` argument; the
  `FROZEN-MODIFIED` accounting). Two do not: the `_assert_safe_write` motivation
  ([I6], reproduced with a symlinked root) and the `src_relabelled` framing
  ([I3], reproduced by counting the 81-record population).
* **Vacuous-test check.** Ran the named shape against every proposed invariant
  guard. F3 (exit code unchanged) and F4 (`TypeError` on the positional call) are
  both sound and both can genuinely fail. F1's proposed guard has the
  oracle-from-the-same-object shape — [I4], with a named future state.
* **Sibling-proposal interaction.** Swept all twelve proposals under
  `dev/proposals/` dated 2026-08-03 by counting engine-file mentions
  (`grep -c -E "_scaffold/(install|upgrade|config|lockfile)\.py"`), then read the
  `Touches` line of every proposal that scored non-zero. Result: [I5]. The
  proposal's handling of `release-authenticity`, `contributor-entry`
  (which explicitly disclaims `bootstrap/_scaffold/`) and scope 4's R1
  `_infer_init_lock_axes` adjacency is **correct and better than most** — the
  miss is specific to `profile-parse-fail-open` and to the baseline artifact.
* **Gate accounting re-measured from scratch.** AST baseline: 174 symbols, rc 0,
  `NEW` reported as notes (command in the Steelman). `_UPDATE_ALLOWLIST`: four
  symbols, none touched. Frozen set: 164 at HEAD (see [I7]), 0 `_scaffold`
  entries, baseline JSON not frozen, `bootstrap/verify_integrity.py` and
  `bootstrap/tests/test_verify_integrity.py` both frozen — the membership table
  otherwise reproduces as written.
* **Author's Response claims, checked with the same suspicion as the review's.**
  Spot-checked its three most load-bearing new assertions. `_theirs_bytes`
  performs an unguarded `templates_root / src_rel` read
  (`bootstrap/_scaffold/upgrade.py:142`) — A2 reproduces. `--cairn-root` is
  resolved at `bootstrap/_scaffold/upgrade.py:2181` — reproduces. The 95-row /
  95-unique-destination figure reproduces. The **162** figure does not — [I7].
* **Whole-file claim check** of this review, run standalone per the house rule
  (`~/conda_envs/lhm/bin/python scripts/claim_check.py <this file>`) — clean —
  with every `path:line` citation on its own line; verified the checker was
  actually resolving repo paths by running a negative control that flagged a
  bogus file and an out-of-bounds line.
* **Re-verification after `HEAD` moved mid-review** (see [I7]): re-ran the
  frozen-count measurement at the new `HEAD` and inspected both new commits with
  `git show --stat`. No measurement in this review is stale.

### Not covered / low confidence — the negative space

* **Same-agent-type limitation, stated plainly and first.** This is an
  **Internal** review: the author is Claude and so am I. There is **no
  cross-type structural independence here**. The proposal argues (correctly, and
  with recorded evidence from the parent lifecycle) that a same-type read is "by
  construction the same reasoning that produced the error". Every finding above
  should be read with that discount applied. In particular, if the *design*
  premise is wrong in a way that a Claude-shaped reasoner is systematically blind
  to, I would not have seen it, and nothing in this review is evidence that no
  such blindness exists. This review does **not** discharge the proposal's
  `required(External, security lens)` tier, and must not be counted toward it.
* **No code exists.** Every finding is against the proposal text plus the
  *current* implementations of `forked_facade_findings`, `cmd_upgrade`,
  `verify_integrity.verify`, `install_manifest` and `_assert_safe_write`. [I1],
  [I2] and [I4] are predictions about an implementation that has not been
  written; a plan that pins the operand and the oracle disposes of all three.
* **I did not attempt a full F1 falsification.** The proposal correctly notes
  that no reviewer has tried to build a tree where a trusted upstream *adds* a
  finding. Neither did I, in the constructive sense — I reasoned about the branch
  structure and measured the candidate population, but I did not build the tree.
  F1 remains an un-falsified claim carried by a test matrix, and [I4] argues that
  matrix cannot carry it as specified.
* **COULD NOT REPRODUCE — nothing.** Every command I ran is pasted with its real
  output. Where I did not run something, I said so rather than inferring, and I
  ran no command whose output I have not shown.
* **Not swept.** Other consumers of `base_hash` (the author names this omission
  and I did not close it). The `--to <ref>` path end to end (I read
  `_theirs_bytes` but did not exercise a git-ref materialization). The
  `UPGRADE.md` and `SECURITY_MUTATIONS.md` prose deliverables, which do not exist
  yet. The Class C disposition and the Addendum's archive-precondition
  measurement — out of the security lens, and the Addendum is self-consistent on
  its face. The Maintainer's 2026-08-03 default-security-stance direction: I
  agree with the Response that it does not land in this scope, and I did not
  re-open it.

### Second-round recommendation

**Recommended — a focused second External read, not a full re-review, and not
another Internal one.**

Reasons, in order:

1. **[I1] changes the contract, not just the prose.** Pinning the target-side
   operand is a statement about what the design guarantees, on the same invariant
   the External pass was convened for. It should be attacked by the tier that
   produced [IDN4], and by an agent type that is not the author's. An Internal
   read — this one — has already been spent.
2. **The re-read is small and can be scoped.** [I1], [I2] and [I4] are the whole
   security surface of a second round; [I3], [I5], [I6] and [I7] are wording,
   `Touches`-line and re-measurement fixes that a revision can absorb without a
   reviewer. A second External pass should be given exactly three questions:
   *is the target-side operand pinned to on-disk bytes at both callers; is the
   destination join validated; and is F1's oracle external to the function?*
3. **The nominated attack target is still unattacked.** The proposal names its
   own most likely failure — *"The trusted map is not actually trusted"* — and
   the Response concedes the External trace "stops one step short of it". I got
   one step closer (the registries are literals; the helper takes no module list)
   and still did not break it. That is two same-family reasoners failing to break
   it, which is weaker evidence than it looks.

**What I would *not* do.** I would not defer the whole scope, and I would not
reshape the design to avoid the two `FROZEN-MODIFIED` holds — the proposal's own
*Signals* section is right that the cheaper shape reintroduces the ambiguity
[IDN4] blocked. The design is sound. It is under-specified in one operand and
over-claimed in two sentences.

**Decision-readiness, stated for the Maintainer.** On the security lens I would
hold the Decision until [I1] is amended, because the amendment is one sentence
and the alternative is discovering the operand choice at implementation review,
after the supervised re-anchor has already been spent. [I5] should be fixed
before the Decision too, since it is a sequencing constraint the Maintainer is
the one to arbitrate. The rest can ride into the plan.

## Revised proposal — 2026-08-03 (round 2) — eight amendments from the Internal Security Review

**Status stays `revised`.** Appended rather than folded in, per the append-only
rule. Round 1's amendments (A1–A3) stand unchanged; this round's are numbered
**B1–B8** so the two sets never collide in a later citation.

**[I1] is accepted in full and fixed here, at proposal time, not deferred to the
plan.** The reviewer is right, and the reason it is worth doing at proposal time
rather than plan time is not politeness: **this is the third instance of the same
shape inside this one proposal lineage.** [IDN1] (a release tag verified against
a roster committed inside that tag), [IDN4] (a comparison whose source path the
target names), and now [I1] (a comparison whose *target-side* operand is a field
the target writes). All three were caught by review; the third was written *into
the proposal that exists to close the class*, in the same document that quotes
the invariant as its whole purpose. A defect that reappears inside its own remedy
is not closed by another round of "fix it in the plan" — it is closed by writing
the property down in a form the plan cannot miss and a reviewer can check for
completeness.

### B1 — the operand inventory: every input to the advisory, its provenance, and what it is allowed to decide

This table is the amendment [I1] actually asks for. The proposal specified one
operand exhaustively and left the other to prose, and there was no artifact in
which that asymmetry was visible. The table makes the *whole* comparison
inspectable in one place, so a reviewer can check completeness instead of
discovering one more operand per round.

Read it with one distinction in mind, which is new in this round and does the
real work:

> A target-supplied operand may **select** what gets examined. It may never
> **suppress** — never decide that an examined file is clean.

That is the form of *"the artifact under verification must not supply the
material used to verify it"* that survives the obvious objection: the artifact
under verification necessarily supplies the bytes being checked. It is the
*verdict*, not the *subject*, that must not come from the target.

| # | Operand | Where it comes from | Provenance | What it may decide | Pinned by |
|---|---|---|---|---|---|
| **O1** | `templates_root` | the caller (`CAIRN_ROOT / "templates"`; `cairn_root / "templates"`; or an operator's `--cairn-root`) | trusted-by-caller / operator-controlled | which tree upstream bytes are read from | F2; **R1** (amended, B7) |
| **O2** | `src_for_dst` | `install_manifest(modules=None)` — four in-memory literals in the engine | trusted (code) | which template file a given `dst` maps to | A1; F2 |
| **O3** | upstream bytes | `read_bytes(templates_root / src_rel)` after the three source-side checks | trusted-by-caller | one side of the byte comparison | F2 |
| **O4** | **target-side bytes** | `read_bytes(target / dst_rel)` after the three destination-side checks | **target-supplied — and correctly so; this is the thing under check** | the other side of the byte comparison | **F5 (new, B2)** |
| **O5** | `dst` | the target's lockfile | target-supplied | *which* file is examined, and nothing else | **F6 (new, B3)** |
| **O6** | `hash`, `base_hash` | the target's lockfile | target-supplied | **candidate selection only** — never suppression | F5; **R10 (new)** |
| **O7** | `src` | the target's lockfile | target-supplied | **nothing.** Annotation only | F1; **R9 (new)** |
| **O8** | `fork_acknowledged` | the target's lockfile | target-supplied | verify-time display only | R5 |
| **O9** | `cairn_version` / `cairn_commit` | lockfile vs. `UpstreamSource.ref` | mixed | a skew annotation line | F1 |
| **O10** | engine-package presence | disk under `target` | target-supplied | candidate selection only | F6 |

**What the table shows that the prose did not.** Before this round, exactly one
row (O4) had no pin at all, and it is the row on which every suppression
decision rests. O6's cell is the honest one: `hash` and `base_hash` are still
target-supplied and still select the candidate set. That is not fixed here and
**cannot** be fixed while `base_hash` is a lockfile field — recorded as **R10**
rather than papered over.

### The completeness statement — what "done" means for this contract

Scoped **to this proposal's contract only**. It is not a repo-wide definition of
secure-enough and does not propose one; generalizing it would be a doctrine
change and would engage the rate-limit gate this proposal declares *not
applicable*. Recorded here so that the next review has a stopping condition
rather than an open-ended hunt.

This proposal is complete when all six hold, and each is checkable by one named
command or one named test node:

1. **Every operand is inventoried with a provenance** — the B1 table; checked by
   reading it against the implemented signature.
2. **No target-supplied operand can suppress a finding** — F5; test node 16
   (parametric over all four lockfile fields).
3. **The target-side operand is bytes read from disk** — F5; test node 11.
4. **Every path the detector opens or probes is containment-checked on both
   sides** — F6; test nodes 3 and 13.
5. **Every degradation path retains the finding** — the existing fail-loud rule,
   extended to the destination side; test nodes 4, 12, 13.
6. **Each invariant's guard can actually fail** — F1's oracle is external (B5);
   F3 and F4 were already shown falsifiable by the Internal read.

Anything a later review finds that is **not** an instance of 1–6 is new scope and
should be recorded as a residual, not folded in. Anything that *is* an instance
of 1–6 and is still open is a blocking gap. That is the stopping rule.

### B2 — the target-side operand is pinned to bytes read from disk (closes [I1])

Amending *The shape of the change*:

> **The target-side operand is the bytes read from the facade on disk under
> `target`, at the validated join `target / dst_rel`.** The comparison is
> `disk_bytes == upstream_bytes` — a byte comparison of two reads, not a
> comparison of hash strings. `rec["hash"]`, `rec["base_hash"]`, and every other
> lockfile field are **forbidden** as the target-side operand. A caller may not
> pass precomputed hashes in to avoid the read.

**Invariant F5 (new) — suppression provenance.** A finding may be removed from
the set by exactly one condition: byte-equality between the two validated reads
above. No lockfile field, and no combination of lockfile fields, may cause a
suppression. Enforced by test node 16, which mutates each of `hash`,
`base_hash`, `src` and `fork_acknowledged` in turn on a record whose disk bytes
differ from trusted upstream, and asserts the finding survives at the
`cmd_upgrade` caller.

**Why the read, and not the recorded hash — reproduced rather than argued.** See
the Response below for the run. The short version: today the function decides
"forked" without ever opening the facade, and will happily report a finding
about a file that **does not exist on disk**. That is the operand gap in its
purest form.

**Two destination-side edge cases the inventory was missing**, added to
*Edge-case inventory* (which today enumerates six source-side shapes and zero
destination-side ones):

* **`dst` missing on disk** → no comparison; finding **retained** as
  `unconfirmed`. (`verify_integrity` separately reports it as a `missing:`
  violation in its own loop; the advisory does not depend on that.)
* **`dst` not a regular file** (directory, symlink, device) → no comparison;
  finding retained as `unconfirmed`.

**Gate impact: none.** The read lands inside `forked_facade_findings`, already
one of the three CHANGED symbols. The falsifiable target stays **exactly 3
CHANGED**.

### B3 — the destination join is validated with the same three checks as the source join (closes [I2])

The proposal spends its whole validation budget on the trusted side. Amending
*Path validation on the source side*, which is renamed **Path validation on both
sides**, and gains:

1. `dst_rel` must be relative, POSIX-shaped, and free of `..` components.
2. `(target / dst_rel)` is checked with `_assert_safe_write(candidate,
   target_resolved)` — the same containment primitive, same three fail-closed
   checks.
3. The result must be an existing regular file, not a symlink.
4. `forked_facade_findings` **resolves `target` once at entry** and uses the
   resolved root for the containment check, the destination join *and* the
   engine-directory probe. Today both callers happen to pass a resolved path
   (`bootstrap/verify_integrity.py:146`
   and `bootstrap/_scaffold/upgrade.py:2177`), but the detector must not depend
   on caller ordering for a containment property.

Failure of any check means **no comparison happens** and the finding is retained
as `unconfirmed` — identical to the source-side disposition, so F1 and F5 are
undisturbed.

**Invariant F6 (new) — read containment.** Every path the detector opens or
probes resolves inside `target` (destination side) or inside `templates_root`
(source side). A refusal never suppresses.

**Severity, stated at the level the evidence supports.** Today the consequence
of the missing destination validation is an existence probe outside the target
plus a *finding printed about a path outside the tree* — the reproduction below
shows the detector emitting a finding naming an absolute path in another
directory. Under B2 it becomes a content read of an attacker-named path whose
observable is one bit (note present / absent), i.e. a weak equality oracle
against a file whose contents the attacker already knows. **That is not a
disclosure primitive and I am not going to inflate it into one.** The reason it
is fixed at proposal time rather than carried is narrower and sufficient: B2 adds
a read, and adding an unguarded read is not something a proposal whose thesis is
path-join discipline gets to do.

### B4 — the `src_relabelled` prose is downgraded to what it is, with its measured reach (closes [I3])

The reviewer offers (a) keep F1 and downgrade the prose, or (b) make relabelled
`src` a separate finding kind exempt from F1. **Taking (a)**, and saying so
plainly, per the request to pick one.

Replacing the sentence *"A disagreement can never suppress a note; it can only
add one"* — which reads as a claim about findings and contradicts F1's "it can
never add one" — with:

> A `src` disagreement can never suppress a note. It is an **annotation on a
> finding that already exists**: one extra line on an existing note, never a new
> note. Its reach is therefore exactly the complement of this change's success —
> a facade whose disk bytes match trusted upstream is suppressed, annotation and
> all. Measured on Cairn's own tree at commit `54478e2` (the lockfile itself is
> tracked, last moved at `073c6bd`, and clean in the working tree): **81 lockfile records,
> all 81 carrying a `src` field, 2 of which can ever carry `src_relabelled`
> (2.5%) — and 0 after this change, because both are byte-identical to their
> trusted templates.** The signal is a diagnostic aid on genuinely forked
> facades, not a tamper detector for the `src` field.

Test node 15 (new) pins that reading rather than leaving it as prose: a record
with a relabelled `src` whose disk bytes match trusted upstream produces **no
note at all**. The node exists to make the coverage limit fail loudly if someone
later assumes coverage the mechanism does not have.

**Recorded as R9** so the limit has a durable home outside a proposal that
archives.

### B5 — F1's guard gets an oracle external to the function (closes [I4])

Accepted, with one modification to the mechanism. **A term first**, since the
whole finding turns on it: a test's **oracle** is whatever supplies the expected
answer. If the oracle is computed by the same code the test is checking, the test
cannot fail — it agrees with the code by construction, however wrong the code is.
That is the shape here.

The proposed guard runs the fixture matrix through `upstream=None` and through
the trusted upstream and asserts subset. Both branches pass through the **same**
candidate gate (`verbatim`, then `hash != base_hash`, then the engine probe), so
the guard compares the function against itself under a different keyword. Any
change to the shared gate moves both sides equally and the assertion still
passes — while F1, which is stated against *today's* finding set, is violated.
This is the shape this repository has already measured once: a regression
assertion that derives its expectation from the object under test, green for 63
days while the drift it named occurred.

**Amended F1 guard.** The expected set is a **committed literal** in
`bootstrap/tests/test_fork_advisory.py`, generated once at plan time by running
the *pre-change* code over the fixture matrix and pasted in; never computed at
test time, and never derived from `forked_facade_findings`. The trusted-upstream
finding set must be a subset of that literal. The branch-to-branch assertion is
kept as a consistency check, explicitly **not** labelled the F1 guard.

**Modification, and its reason.** The review says "golden fixture"; a separate
fixture file under `bootstrap/tests/fixtures/` would land a **second**
`FROZEN-NEW` note (that glob is frozen). A literal in the new test file gets the
same externality for one fewer gate artifact. Honest cost: a literal can be
lazily re-pasted when it fails. That is a **review-visible diff**, which is
exactly the property the derived oracle lacked.

**One correction to the finding's illustration, which does not touch the
finding.** The review names the failure state as a maintainer widening the gate
to admit `base is None`, moving the candidate population "from 40 to 43". On this
tree, `as_of` commit `54478e2`: **0** verbatim records lack `base_hash`, so that
specific widening admits **nothing**; the 3 records separating 40 from 43 are
those with `hash == base_hash`, and **none of the three has an engine directory
present**, so even dropping the base test entirely adds **zero** findings here.
The tree therefore does not currently exhibit the failure. The finding stands
regardless, and is demonstrated below by construction rather than by population
count — which is the stronger evidence anyway, since the population is a fact
about today's tree and the guard has to hold for every tree.

### B6 — `Touches`, the sequencing constraint, and a named baseline commit (closes [I5])

**The amended `Touches` line**, authoritative from this section forward:

> **Touches**: `bootstrap/_scaffold/lockfile.py` (`forked_facade_findings`,
> `format_forked_facade_warning`), `bootstrap/_scaffold/install.py` (one new
> helper), `bootstrap/_scaffold/upgrade.py` (`cmd_upgrade`, one call site),
> `bootstrap/verify_integrity.py` (one call site), `bootstrap/UPGRADE.md`,
> `bootstrap/_scaffold/SECURITY_MUTATIONS.md` (one recorded trigger sentence),
> `bootstrap/tests/test_verify_integrity.py` (call-signature update, assertions
> unchanged), **`bootstrap/tests/fixtures/scaffold_ast_baseline.json` (mandatory
> supervised re-anchor — this touches `bootstrap/_scaffold/`)**, and a new test
> file

Whether the header line itself is edited in place is a Maintainer call (see
*Maintainer decisions* below); this section is authoritative either way.

**The sequencing constraint, stated explicitly.** `profile-parse-fail-open`
(status `revised`, `as_of` commit `54478e2`) names the same baseline file in its
own `Touches` and declares a mandatory re-anchor. The AST baseline is a **single
committed file with a flat, module-unqualified namespace over the whole engine
package** — 174 keys, `as_of` commit `54478e2` — so the two lifecycles share one
artifact and one supervised ceremony. If both plans execute concurrently, a
re-anchor run for one blesses the other's engine deltas without review, which is
the exact outcome the gate exists to prevent. **Only one of the two may hold an
open plan at a time**; which one goes first is the Maintainer's arbitration, with
exact wording offered below.

**The falsifiable AST target is pinned to a commit, not a date.** The
**exactly 3 CHANGED** target is measured against the baseline as committed at
**`c3d5bd9`** (2026-07-31, the `lockfile-provenance-fields` Chunk G re-anchor),
which is the most recent commit to touch that file and is unmodified in the
working tree at `54478e2`. If the baseline moves before this plan opens, the
target is re-derived against the new commit and the new sha is written into the
plan. A date stamp does not survive a day in this repository (see B8).

**One correction and one addition to the review's sweep**, both from re-running
it rather than inheriting it:

* `r6-unused-def-blindspot` surfaces in a `Touches` grep for
  `bootstrap/_scaffold/`, but it is a **disclaimer**, not a claim — its header
  reads *"No `AGENTS.md`, no doctrine rule, no shipped template, no install
  manifest, no gate manifest, no `bootstrap/_scaffold/` engine code."* Not a
  collision.
* **`gate-claims-vs-enforcement` has already claimed R8**, which this proposal's
  residual table still records as unrouted. Its Class F row F1 takes the exact
  `AGENTS.md` mispointing R8 identifies, names the correct governing artifact,
  and records the hand-off from this proposal by name. **R8's disposition
  therefore changes from "routed to a doc-correction commit or the next proposal
  touching that list" to "claimed, owner named"** — amended row below. This is
  the residual mechanism working as intended, and it is worth recording that the
  sibling found this proposal's row rather than the reverse.

### B7 — the `_assert_safe_write` motivation, and `--cairn-root`'s durable home (closes [I6])

**The motivation sentence is wrong and is corrected.** *Path validation* today
justifies the containment call partly "because a templates tree can be tampered
with independently". It cannot serve that reason: the guard resolves the root it
is handed without inspecting it
(`bootstrap/_scaffold/security.py:47`), so a symlinked `templates_root` is
followed silently, and a tampered file *inside* the root passes all three checks
by construction. Replacement:

> Even though `src_rel` now comes from trusted code, the joined path is
> validated before it is read, because [IDN4]'s satisfier asks for it and
> because the *path* must not escape the root even when the *name* is trusted.
> Validation proves **containment, not provenance**: a tampered file inside
> `templates_root`, or a symlinked `templates_root` itself, passes all three
> checks. Provenance of the checkout is **R1**, and is not addressed here.

That wording agrees with the sentence the proposal already gets right elsewhere
("Validation proves *containment*, not *provenance*") instead of contradicting
it.

**`--cairn-root` moves into R1's durable cell.** The reviewer's point is not
about the disposition — that stands — but about where it lives: a Response
section archives with the proposal, and R1's Residual cell reads "the checkout
hosting the verifier", which describes the verifier's self-location and does not
cover an operator flag. Amended R1 below. This is the archive-precondition
failure the proposal's own Addendum measures at 1 of 12; it should not be
committed by the artifact that diagnosed it.

### B8 — the frozen-file figure is re-measured and commit-pinned (closes [I7])

The proposal asserts **162 frozen files, `as_of 2026-08-03`**, twice. Re-measured
at commit `54478e2`: **164**. The set moved the same day, after the measurement,
when `gate-reanchor-preflight`'s Phase 0 commit `e45e1fc` added
`bootstrap/tests/_gate_preflight.py`
and `bootstrap/tests/test_gate_preflight.py`.

Every figure in the gate-accounting section is therefore restated
**commit-pinned**, `as_of` `54478e2`: frozen set **164**; `bootstrap/_scaffold/`
entries in the frozen set **0**; `bootstrap/tests/fixtures/scaffold_ast_baseline.json`
**not** frozen; AST baseline **174** symbols, verify rc **0**. The membership
table is unaffected and the "exactly 2 `FROZEN-MODIFIED` holds" expectation
survives — the two newly-frozen files are outside this plan's touch set. The plan
re-measures all four at plan-open rather than inheriting them.

**One expectation in *Examples / smoke checks* does change**, and not because of
the count: B5's decision to keep the F1 oracle as a literal rather than a fixture
file is what holds the `FROZEN-NEW` note count at **1**
(`bootstrap/tests/test_fork_advisory.py`). Had the oracle landed as a fixture
file it would have been 2, since `bootstrap/tests/fixtures/**/*` is a frozen
glob. Recorded so the smoke check's expected output is exact rather than
approximately right.

### Author-accounting — additions from this round

* **New invariants.**
  * **F5** — suppression provenance (B2). Enforced by test node 16, parametric
    over `hash`, `base_hash`, `src`, `fork_acknowledged`; and by test node 11.
    **Can fail**: reusing `rec["hash"]` as the target-side operand fails node 11
    at both callers.
  * **F6** — read containment on both sides (B3). Enforced by test nodes 3 and
    13. **Can fail**: dropping either join's validation fails four nodes.
* **New test nodes**, all in the new `bootstrap/tests/test_fork_advisory.py`,
  extending the 10-item matrix:
  11. **Target-side operand pinned** — a record whose `hash` equals the trusted
      template's hash while the on-disk bytes differ still produces a finding, at
      **both** callers.
  12. **Target-side file missing** — facade absent from disk while the record
      claims a fork: `unconfirmed`, retained, no exception.
  13. **Unsafe destination joins** — four nodes: `dst` absolute; `dst` with
      `..`; `dst` a symlink; `dst` with a symlinked parent. Each: nothing read
      outside `target`, finding retained as `unconfirmed`.
  14. **F1 golden oracle** — the committed literal from B5.
  15. **`src_relabelled` is annotation-only** — relabelled `src` plus matching
      disk bytes produces no note at all.
  16. **Suppression provenance (F5)** — parametric over the four lockfile
      fields; none can turn a finding into no-finding at the `cmd_upgrade`
      caller.
* **Edge-case inventory, destination side** (previously empty): `dst` missing;
  `dst` not a regular file; `dst` a symlink; `dst` with a symlinked parent; `dst`
  absolute; `dst` containing `..`; `dst` non-`.py`; unresolvable `target`.
* **Failure modes, restated.** The fail-loud rule now covers both sides: every
  degradation path — no trusted map row, missing source, missing destination,
  containment refusal on either side, `--to <ref>`, `upstream=None` — **retains**
  the finding as `unconfirmed`. The only removal path is F5's byte-equality.
* **Gate accounting, unchanged by this round.** Exactly 3 CHANGED; 0 MISSING; 0
  DUPLICATE; NEW-note set as stated, plus one additional `Import:` key
  (`lockfile.py` gains `from .security import …`; `security.py` is a stdlib-only
  leaf, so this is a downward dependency and no cycle). 2 `FROZEN-MODIFIED`
  holds, 1 `FROZEN-NEW` note. `_GUARDED_WRITE_FUNCS` untouched — the detector
  still performs no adopter-tree write.

### Amended and new residual rows

| # | Residual | Trigger | Kind | Durable home |
|---|---|---|---|---|
| **R1** *(amended, B7)* | The comparison bytes are only as trustworthy as the checkout that supplies them — **the checkout hosting the verifier, or any directory an operator names with `--cairn-root`, which may point inside the target**. This change makes the source caller-controlled, not cryptographically anchored, and validation proves containment, not provenance. | Unchanged: resolved when the `release-authenticity` successor lands an out-of-band trust bootstrap; re-opened on the first Cairn install verified from a checkout the adopter did not obtain themselves. | non-observable | unchanged, **plus** the `--cairn-root` clause carried in this cell rather than only in a Response section |
| **R8** *(amended, B6)* | `AGENTS.md`'s operational-pitfall entry routes the AST-baseline re-anchor to `bootstrap/REANCHOR_RUNBOOK.md`, which never governs it. | **Now claimed**: `gate-claims-vs-enforcement` takes it as its Class F row F1 and records the hand-off from this row by name. Discharged when that proposal's Decision lands or it explicitly drops the row. | mechanical — unchanged grep | unchanged, **plus** the sibling's row F1 |
| **R9** *(new, B4)* | `src_relabelled` annotates findings that already exist; it cannot detect a relabelled `src` on a facade whose bytes match trusted upstream. Measured reach on this tree: 2 of 81 records before the change, **0** after. | The first request for `src`-field tamper detection independent of fork status, **or** the first adopter report of an undetected `src` relabel. Taking it is a separate proposal — it is a new finding kind and would need F1 restated. | half-mechanical — test node 15 pins the current semantics and fails if someone widens the annotation into a finding | test node 15 + `bootstrap/UPGRADE.md` |
| **R10** *(new, B1)* | **Candidate selection remains lock-derived.** F5 pins the *verdict* to trusted-vs-disk bytes, but `hash`, `base_hash`, `dst` and the engine-directory probe still decide *which* records are examined. A lockfile asserting `hash == base_hash` evades the advisory entirely. This is unfixable while `base_hash` is a lockfile field, and this change does not attempt it. | The next change that gives the detector a trusted candidate source (an install-manifest-derived facade list, or a `base_hash` re-anchored from upstream), **or** the first adopter report of a fork the advisory missed. | non-observable | this row + a `#` comment at the candidate gate in `bootstrap/_scaffold/lockfile.py`, alongside R2's existing comment |

### What these amendments do not establish

Stated at the same standard the proposal's own *What this change does not fix*
section sets, because two of this round's amendments are easy to over-read.

* **B1's table is an inventory, not a proof.** It is checked by reading, and by
  the six tests it points at. Nothing enforces that a future operand gets a row.
  A later maintainer adding a parameter to `forked_facade_findings` will not be
  stopped by anything mechanical.
* **F5 pins the verdict, not the question.** See R10. A lying lockfile still
  controls which records reach the comparison. The advisory is a heuristic
  correlation and remains one.
* **B3 buys containment, not provenance** — the same limit B7 writes into the
  source-side motivation now applies symmetrically to the destination side.
* **The completeness statement is scoped to this contract.** It is not a
  definition of secure-enough-to-ship for Cairn, it is not doctrine, and it does
  not engage the doctrine-change rate-limit gate. Whether the shape generalizes
  is a question for a separate proposal, and I am not asking for one here.
* **Nothing in this round was reviewed by a different agent type.** B1–B8 answer
  a same-type read. The proposal's `required(External, security lens)` tier is
  undischarged and this round does not count toward it.

### Maintainer decisions this round asks for

**A note on this section.** An earlier draft supplied, for each option, a
pre-written sentence for the Maintainer to say back. Those have been removed.
Cairn's scribing guard-rail requires the authorization be quoted **verbatim**,
because a paraphrase "admits semantic drift, condition-softening, or a
hallucinated approval" — and a sentence an agent wrote for the Maintainer to
repeat is the agent's decision wearing the Maintainer's name. The options below
describe what each choice means; the wording of any authorization is the
Maintainer's own.


Three, each with a recommendation and the reasoning behind it.
Nothing here is an open question; each has a default the author recommends.

**(1) The `Touches` header line.** [I5]'s recovery asks for
`bootstrap/tests/fixtures/scaffold_ast_baseline.json` to be added to the header
`Touches` line — but the header states what the author believed at open time, and
the append-only rule protects that. `Status` is already treated as a mutable
header field, so `Touches` plausibly is too; the author will not decide it.
**Recommendation: edit it in place**, because `Touches` is the *discovery index*
siblings grep, and a stale index is precisely the failure [I5] names. B6 records
the original wording verbatim above, so nothing is erased either way.

  Edit the Touches line in place to add the AST baseline file; B6 keeps the
  original wording on the record.
Or, to leave the header untouched:

  Leave the header alone — B6's restated Touches line is authoritative.
**(2) Which lifecycle holds the AST baseline first.** `fork-advisory-semantics`
and `profile-parse-fail-open` both require a supervised re-anchor of the same
174-key file, and a re-anchor run while the other's engine edits are in the tree
blesses them unreviewed. **Recommendation: `fork-advisory-semantics` first** — it
is on the critical path (`identity-not-name` does not archive until its four
successors are opened), its 3-CHANGED target is already derived, and the trivial
remediation-string commit is queued against the same function.

  fork-advisory-semantics opens its plan first; profile-parse-fail-open does
  not open a plan until fork-advisory's re-anchor commit has landed.
Or the reverse:

  profile-parse-fail-open goes first; fork-advisory-semantics re-derives its
  AST target against the baseline commit that leaves.
**(3) Whether a second External read runs before the Decision.** The Internal
review recommends a focused second External pass and holds Decision-readiness on
[I1] and [I5], both of which are now closed in text. **Recommendation: run it,
scoped to the three questions the reviewer named** — now answerable as
yes/no against B2, B3 and B5 rather than as an open hunt, plus the fourth
question the proposal itself nominates and no reviewer has yet attacked. The four,
written out so the authorization has a referent:

1. Is the target-side operand pinned to bytes read from disk at **both** callers
   (B2 / F5)?
2. Is the destination join containment-validated (B3 / F6)?
3. Is F1's oracle external to the function under test (B5)?
4. Can the trusted map's output be influenced by the target — the attack the
   proposal nominates as its own most likely failure, still unattempted?

  Run the focused External security read on the four scoped questions, then
  bring it back for Decision.
Or, to decide without it:

  [I1] and [I5] are closed in the revision; take the Decision now and hold the
  External security read for the plan.
**Unchanged and still pending from earlier rounds**, listed so nothing is
assumed closed: the **Class C** three-way choice (ratify / overrule scope 3 /
overrule scope 1), and the **condition-3 sequencing** three-way choice for the
trivial remediation-string commit. Neither is reopened here and neither moved.

## Response -- Claude (author, to Internal Security Review) -- 2026-08-03

**Model**: Claude Opus 5. Proposal-Response grammar (no implementing commits
exist). Every command below was run against this working tree on 2026-08-03 at
commit `54478e2` under the canonical interpreter
(`~/conda_envs/lhm/bin/python`, 3.13.13) with `PYTHONDONTWRITEBYTECODE=1`.
Reproduction fixtures were built under the harness scratchpad; **nothing was
written into the repository**.

**Verdict on the verdict: BLOCKING was the right call, and [I1] is accepted
without qualification.** I re-ran every command in the review and reproduced
every finding independently rather than inheriting it. Seven of seven reproduce.
Two carry corrections to their *illustrations* — [I4]'s population arithmetic and
[I5]'s sweep — and in both cases the correction leaves the finding standing and,
in [I5]'s case, makes it larger. One thing the review did not claim, which I owe
the record: **[I1] is the third instance of this defect shape in this lineage** —
after [IDN1] and [IDN4] — and it sits inside the document whose whole stated
purpose is closing the class. That is the reason it is fixed here rather than in
the plan.

* **[I1] accept.** No hedging, no narrowing, no deferral. The finding is a
  specification gap and the reviewer says so; what the reviewer could not do
  without code is show how cleanly the gap already exists. It does. Today
  `forked_facade_findings` decides "forked" from lockfile fields alone
  (`bootstrap/_scaffold/lockfile.py:339`) and the only thing it touches on disk is
  the engine directory
  (`bootstrap/_scaffold/lockfile.py:351`).

  **Reproduction A — the function reports a fork in a file that does not exist.**
  This is the operand gap with nothing else in the frame:

  ```
  $ PYTHONDONTWRITEBYTECODE=1 ~/conda_envs/lhm/bin/python repro_i1.py
  === A. the facade does not exist on disk at all ===
  facade on disk : False
  finding(s)     : [{'dst': 'tools/intent.py', 'engine': 'tools/_intent', 'acknowledged': False}]
  ```

  **Reproduction B — the counterfactual the proposal fails to forbid.** Disk
  bytes are hostile; the lockfile claims the trusted template's hash. I
  implemented both candidate plan-time readings in the scratchpad — suppress on
  `rec["hash"] == sha256(trusted)`, versus suppress on
  `read_bytes(target/dst) == trusted`:

  ```
  === B. disk bytes are hostile; lockfile claims the trusted hash ===
  disk bytes     : b"# HOSTILE launcher\nprint('pwn')\n"
  disk hash      : sha256:ba2bb9782a913400d
  lock 'hash'    : sha256:8181e6abe066d18ee (== trusted tmpl)
  trusted tmpl   : sha256:8181e6abe066d18ee
  today's finding: [{'dst': 'tools/intent.py', ...}]
  unsafe variant : [] <- note GONE
  safe   variant : [{'dst': 'tools/intent.py', ...}] <- note KEPT
  ```

  The reviewer's severity accounting is also right and I adopt it: at
  `verify_integrity` the lie is caught, because the disk hash is recomputed in
  that caller's own loop (`bootstrap/verify_integrity.py:108`) and a mismatch is
  a violation. I checked the one bypass that loop has — the `living_state`
  opt-out, which `continue`s before the recompute — and it is **not** a way in:
  the authoritative set holds five paths, **none** of them `.py`, and a `.py`
  record claiming `living_state` fails closed as a tamper attempt. At
  `cmd_upgrade` there is no cross-check at all: the lockfile is read at
  `bootstrap/_scaffold/upgrade.py:2192` and the advisory fires at
  `bootstrap/_scaffold/upgrade.py:2204` with nothing between them but an error
  branch. And the reviewer's sharpest observation is the one about intent: the
  comment in that block records a *considered* decision that the tree gets no
  suppression lever at upgrade time. Keying suppression on `rec["hash"]` would
  hand the lever back at that exact site, through a field nobody would think to
  grep for. **Closed by B1 (the operand inventory), B2 (F5 and the pinned
  read), and test nodes 11 and 16.**

* **[I2] accept.** Reproduced, and it is one step worse than the review states:
  both escape shapes do not merely survive `_facade_engine_dir` and the engine
  probe, they produce a **finding**, so the detector's own output today names a
  path outside the target:

  ```
  $ PYTHONDONTWRITEBYTECODE=1 ~/conda_envs/lhm/bin/python repro_i2.py
  dst                    : ../outside/secret.py
    _facade_engine_dir   : ../outside/_secret
    finding emitted      : [{'dst': '../outside/secret.py', 'engine': '../outside/_secret', ...}]
    (target / dst) reads : b'SECRET\n'
    lands inside target  : False

  dst                    : /private/tmp/.../fx2/outside/secret.py     # absolute
    finding emitted      : [{'dst': '/private/tmp/.../fx2/outside/secret.py', ...}]
    (target / dst) reads : b'SECRET\n'
    lands inside target  : False
  ```

  `verify_integrity` does validate `dst` in its own loop
  (`bootstrap/verify_integrity.py:70`), but that guard runs in a different loop
  and does not stop the detector from emitting the note; `cmd_upgrade` validates
  nothing before line 2204. Inside the detector, `dst_rel` is checked only for
  being a non-empty string
  (`bootstrap/_scaffold/lockfile.py:346`). I accept the reviewer's refusal to
  inflate the severity and have carried that refusal into B3 verbatim in spirit:
  the reason to fix it is that B2 adds a read, not that the read is a disclosure
  primitive. **Closed by B3 (F6) and test node 13.**

* **[I3] accept with modification.** The contradiction is real as literal text
  and I am not going to defend it with a charitable reading — the two sentences
  say "it can only add one" and "it can never add one" seven lines apart, about
  different referents, with nothing marking the difference. Taking the
  reviewer's **option (a)**: F1 stands, the prose comes down to what the
  mechanism does. Population re-measured independently, `as_of` `54478e2`: 81
  records, 81 with a `src` field, 43 `verbatim`, 40 with `hash != base_hash`, 2
  with an engine directory present (`tools/intent.py`,
  `tools/lifecycle_metrics.py`) — and both of those are byte-identical to their
  trusted templates, so after the fix the annotation's reachable population on
  this tree is **0**. The modification beyond wording: one test node (15) that
  pins the annotation-only semantics, and a residual row (**R9**) so the limit
  outlives the proposal. **Closed by B4.**

* **[I4] accept with modification.** The guard shape is the finding and it is
  correct: the proposed test compares the function against itself under a
  different keyword, both branches share the candidate gate
  (`bootstrap/_scaffold/lockfile.py:339`), and F1 is stated against a different
  reference than the guard tests. The modification is twofold. **First, the
  illustration is wrong on this tree and I would rather correct it than let a
  future reader inherit it**: 0 verbatim records lack `base_hash`, so admitting
  `base is None` widens the candidate set by nothing; the 3 records between 40
  and 43 are the `hash == base_hash` ones, and none of the three has an engine
  directory, so even the wider change adds 0 findings here. **Second, I replaced
  the population argument with a construction**, which is stronger because the
  guard has to hold on every tree, not this one:

  ```
  $ PYTHONDONTWRITEBYTECODE=1 ~/conda_envs/lhm/bin/python repro_i4.py
  golden (today's committed finding set): ['tools/a.py', 'tools/b.py']

  today's gate
    PROPOSED guard (B subset A) passes: True
    GOLDEN  guard (B subset golden) passes: True

  WIDENED gate
    upstream=None branch     : ['tools/a.py', 'tools/b.py', 'tools/c.py']
    trusted-upstream branch  : ['tools/b.py', 'tools/c.py']
    PROPOSED guard (B subset A) passes: True
    GOLDEN  guard (B subset golden) passes: False
  ```

  The proposed guard is green while F1 is violated; the external oracle is red.
  That is the finding, demonstrated. The third modification is the oracle's form
  — a committed literal rather than a fixture file, for the gate reason in B5,
  with the re-paste weakness stated rather than hidden. **Closed by B5 and test
  node 14.**

* **[I5] accept with modification — and the finding gets bigger, not smaller.**
  The `Touches` gap reproduces exactly: `profile-parse-fail-open` names
  `bootstrap/tests/fixtures/scaffold_ast_baseline.json` in its `Touches` line and
  declares a mandatory re-anchor; this proposal's `Touches` line does not name it,
  and its only two occurrences outside review text are in the gate narrative and
  in R8's grep string. The security framing is right — a shared 174-key flat
  namespace, a supervised-only repair path, and a falsifiable target that is only
  falsifiable against a baseline nobody else moved. I re-ran the sweep across all
  twelve 2026-08-03 proposals rather than trusting it, with two results:

  * **One apparent third claimant is not one.** `r6-unused-def-blindspot` matches
    a `Touches` grep for `bootstrap/_scaffold/` only because it *disclaims* the
    surface in that line. Recorded so the next sweeper does not re-flag it.
  * **R8 is already claimed, and this proposal's residual table does not know
    it.** `gate-claims-vs-enforcement` takes the identical `AGENTS.md`
    mispointing as its Class F row F1, names the correct governing artifact, and
    explicitly records the hand-off from this proposal's R8 row. R8's disposition
    changes accordingly.

  **Closed by B6**, which amends `Touches`, states the one-plan-at-a-time
  sequencing constraint, pins the AST target to baseline commit `c3d5bd9`, and
  amends R8. The arbitration between the two lifecycles is the Maintainer's and
  is put to them with exact wording rather than left open.

* **[I6] accept.** Both halves. The guard reproduces as described — it resolves
  the root it is handed without inspecting it
  (`bootstrap/_scaffold/security.py:47`):

  ```
  $ PYTHONDONTWRITEBYTECODE=1 ~/conda_envs/lhm/bin/python repro_i6.py
  templates_root is a symlink : True
  guard verdict               : PASSED
  candidate resolves to       : /private/tmp/.../fx6/planted_templates/modules/team-gated/intent.py
  bytes the comparison reads  : b'# PLANTED, not the real template\n'
  ```

  The reviewer's prescription is exactly right — *fix the motivation sentence,
  not the guard* — and I am taking it unchanged; the guard is a containment
  guard and is correct as a containment guard. On the second half: the
  `--cairn-root` disposition is not being re-litigated, only re-homed, and the
  reviewer is right that recording it only in a section that archives is the
  failure mode this proposal's own Addendum spends 200 lines diagnosing. **Closed
  by B7**, in the motivation sentence and in R1's cell.

* **[I7] accept.** Re-measured at `54478e2`: **164**, not 162, and the review's
  causal account is right — commit `e45e1fc` added
  `bootstrap/tests/_gate_preflight.py`
  and `bootstrap/tests/test_gate_preflight.py`
  the same day, after the original measurement. I re-confirmed the three facts
  the smoke check depends on and all three hold: 0 `bootstrap/_scaffold/` entries
  in the frozen set, the AST baseline JSON not frozen, and the two newly-frozen
  files outside this plan's touch set — so "exactly 2 `FROZEN-MODIFIED` holds"
  survives. The reviewer's real point is the discipline one and I am taking it
  literally: **every gate figure in this proposal is now pinned to a commit
  rather than a date** (B8). A day-granular `as_of` is not precise enough for a
  surface an in-flight sibling lifecycle is actively moving — the review watched
  `HEAD` move twice while it was being written, and it has moved again since.

**On the review's own limits, which it stated first and I am not going to soften.**
This was a same-agent-type read with no cross-type independence, and it says so
before its findings. Every acceptance above should be read with that discount.
What it bought that the External pass structurally could not was execution
against the real tree, and that is where six of the seven findings came from —
including the two that no amount of re-reading the proposal would have produced
([I2]'s escape shapes and [I7]'s stale count). It does **not** discharge the
`required(External, security lens)` tier and must not be counted toward it.

**One thing neither review has done, restated because it is still true after this
round.** The proposal nominates its own most likely failure — *"the trusted map
is not actually trusted"* — and it remains unattacked. The External pass stopped
one step short; the Internal pass got one step closer (the registries are
literals; the helper takes no module list) and did not break it. Two same-family
reasoners failing to break something is weaker evidence than it looks, and A1
remains a **written rule** enforced by one test node and by review, not a
construction. I am not claiming otherwise.

**What this round did not sweep.** Other consumers of `base_hash` (still named,
still not measured). The `--to <ref>` path end to end. The `UPGRADE.md` and
`SECURITY_MUTATIONS.md` prose, which do not exist yet. Whether B1's operand table
is *complete* — I built it by enumerating every input the current function reads
plus the two the design adds, and a reviewer who finds an eleventh operand has
found a real gap in this round's central artifact. That is the attack I would
most want made on B1, and I am naming it rather than waiting for it.

**Net**: Internal BLOCKING accepted in full. [I1] closed at proposal time by B1
and B2 rather than deferred; [I2]–[I7] closed by B3–B8. Two illustrations
corrected, neither disturbing its finding; one finding ([I5]) enlarged by
re-running its sweep. Two new invariants (F5, F6), six new test nodes, two new
residuals (R9, R10), and a scoped completeness statement so the next review has a
stopping rule. Status stays `revised`. Three Maintainer decisions are put with
exact authorizing wording; none is left open.

## Decision -- Anthony Kendall (Maintainer) -- 2026-08-03

**Accepted, as revised.** Scribed by Claude (Strategy) at the Maintainer's
explicit instruction.

**Maintainer's authorization (verbatim):**

> I approve each of the seven proposals that you have listed as ready to accept,
> as revised.

The seven were presented as a ledger with a per-proposal recommendation; this is
one of them. The authorization is quoted rather than paraphrased, per the
scribing guard-rail: a paraphrase admits semantic drift, condition-softening, or
a hallucinated approval.

**Scribe-coupling disclosure.** The scribe is the proposal's author. That is the
weaker configuration -- the party whose work was reviewed transcribes the ruling
on it. Mitigations: the authorization is quoted verbatim, and this commit carries
the Decision only.

**Engine obligations.** Touches `bootstrap/_scaffold/`, so the plan carries the
high-risk engine obligations and a Maintainer-run AST baseline re-anchor.
**Batch it** with `profile-parse-fail-open` so that ceremony is paid once.
The Class C follow-on this scope declined is deferred, not dropped.

## Class C ruling -- Anthony Kendall (Maintainer) -- 2026-08-04

**Ratified, and scope 3's decline is overruled.** This resolves the question the
*Class C* section put to the Maintainer and left open at the Decision above --
the one the closing line records as "deferred, not dropped". Scribed by Claude
(Implementation) at the Maintainer's explicit instruction.

**Maintainer's authorization (verbatim):**

> I ratify the departure and overrule scope 3's decline: fork-advisory-semantics
> absorbs the SECURITY_MUTATIONS.md Class C follow-on. Class C lands as
> additional chunks on that plan after its current chunks commit, not by
> reopening its scope now. Commit this Decision.

**What this decides.** The *Class C* section presented three options and both
drafting authors proposed **option 1** (open Class C as its own proposal). The
Maintainer chose **option 2**: `fork-advisory-semantics` absorbs the follow-on --
the six `upgrade`-family commands (`cmd_update_profile`, `cmd_init_lock`,
`cmd_rebase`, `cmd_verify`, `cmd_drift`, `cmd_complete_merge`) that write into an
adopter tree without routing through the `_assert_safe_write` containment guard.
The cost scope 3's decline named is accepted with the ruling, not waived: two
contracts and two gate sets in one plan, on the successor already carrying two
`FROZEN-MODIFIED` HOLDs and an AST re-anchor, and a longer External security
read.

**Sequencing, as instructed.** The scope is **not** reopened now. Class C lands
as *additional chunks* on the existing plan after its current chunks commit, so
the verified work already in flight -- and the batched AST re-anchor ceremony it
gates -- is not held behind a six-command write-capability redesign.

**Consequence for residual R7.** R7 held the follow-on precisely because it was
unowned, and its trigger (a) is "the Maintainer's ratification at the **first**
successor Decision, which either opens Class C as its own proposal or assigns
it". This ruling **assigns** it, so trigger (a) is discharged here.
`SECURITY_MUTATIONS.md` records the discharge separately; R7's row is not edited
in place.

**Scribe-coupling disclosure.** The scribe is an agent of the same type as the
proposal's author. The authorization is quoted verbatim and visually isolated
rather than paraphrased, per the scribing guard-rail, and this commit carries the
ruling only -- no implementation, no plan amendment, no roadmap row.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/fork-advisory-semantics.md`.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/interpreter-trust-root-fallback.md`.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/profile-parse-fail-open.md`.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/record-corrections.md`.
