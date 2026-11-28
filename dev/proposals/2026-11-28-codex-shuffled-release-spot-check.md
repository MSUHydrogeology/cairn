# Require a shuffled spot check at each Cairn release

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-28
**Rules that apply**: dev/rules/certifying-runs.md, dev/rules/testing.md, dev/rules/protected-surfaces.md

## Decision summary

Retire Cairn's separate strict release procedure. Starting with v0.9,
each cut checks 10 percent of the green test files on each platform's
release list, rounded up, in shuffled order. Today's lists would give
15 files on Mac, nine on Linux, and nine on Windows. Each host runs one
batch. Keep three-platform graph certification, the release security sweep,
and the Bandit scan of shipped Python code. The sample can catch some
order-dependent failures. The cut gives up fresh, two-order evidence for
the entire shipped selection on Mac and Windows.

## Context

The [release procedure](../../release/RELEASE_PROCESS.md#strict-release-security-evidence)
describes two fresh runs of the shipped selection on each of Mac and Windows,
a separate Git-history freeze, and a Maintainer-run join. The v0.8.1 cut
omitted that procedure. The [graph rules](../rules/certifying-runs.md)
already require evidence for three platforms and supply the candidate's
required set and current green results.

The existing graph spot sampler chooses green files reproducibly from a
seed. The pytest hook shuffles collected cases from a seed. The graph
spot option is an ordinary refresh that can also start pending work, so
the release check needs a selection bounded to its sample.

## Proposal

- Require one shuffled spot check on each host after graph certification
  passes on Mac, Linux and Windows for the exact candidate. Before
  publication, sample 10 percent of the files admitted green on each
  host's own release roster, rounded up to a whole file. Draw distinct
  files and run only those files together, serially, in one pytest process
  per host. Hosts may run their batches concurrently. Reuse the existing
  seeded selection and collection shuffle. Each host runs the sampled
  order once.
- Generate one seed per host. Save it with the host, exact candidate,
  file list, per-file collection counts and outcomes in the existing
  release notes. Before pushing `master` or signing the release tag, the
  Maintainer identifies one passing result for that full commit from each
  of Mac, Linux and Windows under its own release policy. Repeated results
  from one host do not fill another host's slot. A changed candidate
  requires all three samples for the new commit. Refuse a
  changed candidate, an empty sample, a sampled file with no collected
  cases, a batch with no executed cases, missing case outcomes, or a skip
  outside the existing exact release policy. A failure stops the cut
  until resolved under the existing disposition rules. Investigate the
  named sample and reproduce it with the same seed. Keep the check
  separate from the graph's saved pass receipts.
- Retire the strict two-order procedure, frozen-history package and join
  as release requirements. Remove code and tests exclusive to that
  procedure where a caller audit confirms retirement. Preserve the
  standalone release sweep and its full-tree and history coverage,
  platform-specific certification, independent membership checks, and
  the signed prior-anchor verifier. Leave historical release records in Git.
- Keep a fresh Bandit check over the derived shipped Python source at the
  release candidate. Record its result and stop the cut if Bandit is
  absent, incomplete, or reports a blocking finding.

## Rationale

A defined trigger makes the spot check happen at every cut. Selecting
and shuffling already-green tests gives a reproducible check for shared
state within each sample at the cost of one bounded batch per host. The retained
sweep covers the candidate tree and the branches and tags in its fresh
release clone. Retiring the strict procedure gives up the frozen
source-history inventory and the join of fresh case outcomes and
platform-specific counterparts from both orders on Mac and Windows.

## Alternatives considered

Keep spot checks available on demand. This costs nothing at release and
gives no regular evidence that anybody ran one. Keep the strict procedure.
It gives broader fresh order and cross-host evidence at the cost of four
shipped-selection runs and a separate packaging and join workflow.

## Documentation / doctrine surface

Update the Cairn release procedure and certifying-run rules, plus any live
cross-references found in the caller audit. Reuse graph and quality-gate
tools for the bounded batch. Change executable entry points only where
needed for the release workflow or the removal of code exclusive to the old
procedure. Adopted project procedures remain outside the scope.

## Evidence / verification plan

Use a small seeded fixture with different host rosters to prove the 10
percent rounding, that only admitted green files on that host can start,
and that pytest receives the shuffle seed. Check the release note review
with a missing host, repeated host and wrong commit. Exercise
the refusal on an empty or incomplete set and preserve the existing
negative controls for retained gates. Record one focused end-to-end smoke
check. Check live callers before removing a command, then verify that the
standalone cut sweep, graph and signing routes still resolve at their
existing triggers. Run scoped prose checks and independent reviews.

### Security preflight

- **S1.** The current clean candidate and independent graph roster establish
  eligible files. The graph verdict for that candidate admits saved passes. The
  runner chooses and records the seed rather than accepting a test-supplied
  result.
- **S2.** A fixture with a stale file or an unlisted file cannot select it.
  An empty eligible set or missing outcome must refuse. The existing
  Bandit refusal on a missing tool still stops the cut. Retained security
  gates keep their independent controls.
- **S3.** The cut requires one shuffled check on each host after the Mac,
  Linux and Windows verdicts succeed. Each sample uses 10 percent of that
  host's admitted green release files, rounded up. Adopter
  instructions and their triggers stay outside the scope.
- **S4.** Candidate mismatch, missing evidence, invalid seed or an
  incomplete outcome gives a refusal. The run cannot update release
  receipts or waive a separate release gate.
- **S5.** The clean candidate and existing signed and native verification
  boundaries remain the authority. A failure that requires an unsampled
  file interaction can still escape this spot check.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

The cut can skip the sample, a selected failure can be hidden, the selected
paths or order cannot be reproduced, or removing the old path breaks an
independent security or signing check.

## Scope delta

**Scope delta**: preserved.

## Assurance path

**Assurance path**: high-assurance

## Ordinary review — 2026-11-28

**Reviewer**: Codex (ordinary review)
**Verdict**: Pass with one non-blocking finding.

The proposal replaces four fresh full-selection runs and a separate join with
one required, reproducible five-file Mac shuffle. It retains three-platform
graph certification and the independent security sweep, while explicitly
acknowledging the lost fresh two-order evidence. The decision summary gives
the Maintainer the decision and its principal trade-off without the body.

**Non-blocking — cost claim.** “One short run” is an unmeasured duration;
selected files may be slow. Replace it with “one serial run of up to five
files per cut; its duration depends on the files selected.” This closes the
finding without a timing study.

The existing sampler uses seeded selection in `dev/tools/test_graph_run.py`
(`_refresh_selection`); the ordinary refresh also selects pending work, so
the proposed bounded path is needed. The proposal requires same-candidate
green evidence, a recorded seed and result, refusal of incomplete outcomes,
and no changes to graph receipts. Its caller audit and retained-gate checks
address removal of the old path. The bounded sample cannot find interactions
that require unsampled files, as the proposal says.

**Coverage**: I read the proposal at `005f11f`, the review and certification
rules, and the sampler references. I ran no tests or timing measurements and
did not independently audit every retained security caller.

## Security Review — GPT-6.2 Sol — 2026-11-28

**Reviewed commit**: `005f11f41018360ff9e64849551e14dbfbbbe06f`
**Tier**: Security Review
**Verdict**: Revise

**Should this happen as framed?** Yes with the corrections below. A bounded,
reproducible check can find order-dependent failures while the three-platform
roster, signed prior-anchor verifier and independent secrets sweep retain
their authority.

**Best alternative.** Retain the strict procedure if the Maintainer needs fresh
Mac and Windows counterpart evidence in both orders. The bounded check has a
smaller run and record-keeping burden.

**What would show it wrong?** A cut that proceeds without Bandit, or a sample
that passes with a selected file absent from collection or a missing outcome.

1. **Blocking.** `security_check.py` runs `run_bandit` in the strict phases.
   `--cut-sweep` runs the portable secrets scanner. Add to the retirement
   bullet: “Keep a fresh fail-closed Bandit check over the derived shipped
   source at the release candidate. Record its result and stop the cut if
   Bandit is absent, incomplete, or reports a blocking finding.”
2. **Non-blocking.** `_collect_source_inventory` includes worktree HEADs and
   private refs, and the old join verifies native counterparts. Add to the
   rationale: “The retained standalone sweep covers the candidate tree and
   branches and tags present in the fresh cut clone. The cut no longer records
   a frozen source-history inventory or joins fresh, complete case outcomes
   and native counterparts from both orders on Mac and Windows.”
3. **Blocking.** Specify how incomplete evidence is visible. Replace “The
   check refuses an empty or incomplete sample.” with “The check refuses a
   changed candidate, an empty sample, a sampled file with no collected cases,
   missing case outcomes, or any skip outside the existing exact release
   policy. Record the collection and outcome for each sampled file.”

**Coverage.** Static read of the committed proposal, release and certification
rules, and the strict and standalone command dispatch. No runtime checks,
signing, or exhaustive caller audit. Elapsed and tokens unknown.

## Response -- Codex (Strategy) -- 2026-11-28

The summary now states the batch size and notes that runtime depends on
the files. Spot-check evidence requires a complete sampled run under the
existing release skip policy. Bandit remains a fresh, fail-closed gate.
The rationale states what the strict history inventory and two-host join
used to establish and what the retained history sweep covers.

**Disposition**: awaiting-decision
**Elapsed**: unknown
**Tokens**: unknown

## Added-scope ordinary review — 2026-11-28

**Reviewer**: Codex (ordinary review)
**Verdict**: Pass; no findings.

The added scope checks ten percent of each host's green release roster,
rounded up, in one serial batch per host. It broadens regular order evidence
across all three platforms while keeping each batch bounded. Hosts may run
concurrently. The proposal records a separate seed per host and calls for a
fixture with different host rosters and rounding.

The supplied roster counts of 144 Mac, 88 Linux and 89 Windows files give
ceiling samples of 15, 9 and 9, matching the decision summary. The cost is
three host batches; their duration depends on the files selected.

**Coverage**: I read the added-scope diff `4940a999..5c8eefe` and my review
at `1507de9e`. I did not independently measure the current rosters or run
tests.

## Security Review of added scope — GPT-6.2 Sol — 2026-11-28

**Reviewed commit**: `5c8eefe1565bab5f312b00d35f18cd2798fde77d`
**Tier**: Security Review
**Verdict**: Revise

**Should this happen as framed?** Yes with a check that all three results
are present before the cut. The added scope draws from each host's own
admitted green roster and records each result with its host and full commit.
The first review covered only a Mac run.

**Best alternative.** Have the Maintainer check all three results in the
existing release notes. The notes already hold each host's graph verdict
and give this check a candidate to compare against.

**What would show it wrong?** Pushing `master` or signing the tag with a
missing host result, a result for another candidate, or one host's result
substituted for another's.

**Blocking.** The proposal says “Before publication,” and “The cut” steps
4 and 5 in `release/RELEASE_PROCESS.md` place pushing and signing before
publication. After the release-notes sentence in the second Proposal bullet,
insert: “Before pushing `master` or signing the release tag, the Maintainer
checks the notes for an accepted passing spot-check result from each of Mac,
Linux, and Windows. Each result must name the full commit being cut and use
that host's release policy. Two results from one host do not fill another
host's slot. If the candidate changes, run all three checks for the new
candidate.” Add to Evidence: “Check that a missing host, a result substituted
from another host, or a result for another commit cannot satisfy the release
gate.”

**Coverage.** Read the committed added scope, the first Security Review and
release procedure ordering. No runtime checks, host runs, or implementation
review. Elapsed and tokens unknown.

## Response -- Codex (Strategy) -- 2026-11-28

Accept the added-scope reviews. The existing release notes must have a
passing result for each host and the exact cut commit before push or
tagging. Evidence from another host or another candidate cannot fill
that slot. Verification exercises those three cases.

**Disposition**: awaiting-decision
**Elapsed**: unknown
**Tokens**: unknown

### Withdrawn / superseded commitments

The Maintainer replaced the fixed five-file Mac sample with a separate
10 percent sample on all three platforms.


## Decision -- Maintainer -- 2026-11-28

**Tier**: heavy

**ACCEPTED.**

> Let’s make this 10% of test files, not five. How many would that be?

> And it should do so on all three platforms

> That sounds good to me. I approve this proposal with that disposition. Please scribe my acceptance and move to plan writing, review, and implementation.

**Elapsed**: unknown
**Tokens**: unknown
