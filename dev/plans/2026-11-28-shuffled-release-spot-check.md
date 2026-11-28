# Plan: Replace strict release records with three shuffled spot checks

**Source proposal**: dev/proposals/archive/2026-11-28-codex-shuffled-release-spot-check.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-28
**Rules that apply**: dev/rules/certifying-runs.md, dev/rules/testing.md, dev/rules/protected-surfaces.md

## Build summary

At each cut, run a reproducible shuffled sample of 10 percent of each
host's green release files. Retire the separate strict history and test
record workflow. Keep three-platform graph certification, the full
release security sweep, and a standalone release Bandit check.

## Source proposal

The [accepted proposal](../proposals/archive/2026-11-28-codex-shuffled-release-spot-check.md)
sets the per-host percentage and replaces the strict record procedure.
The [existing certification plan](2026-11-24-graph-release-certification.md)
still owns the graph and any outstanding candidate evidence.

## Scope

Add a bounded `run --release-spot-check [--seed N]` mode to the existing
graph runner. Use the native `open_candidate`, read-only release verdict
and admitted file set. After a zero verdict, use the existing PRNG policy
with sorted relative paths, sampling `(len(files) + 9) // 10`. Generate
and print one seed when unspecified. Run the sample serially through
`start_pytest` with the existing collection shuffle flag. Reuse the
certification plug-in, isolated child settings, code-origin check,
saved exact node membership and `graph_release.receipts` validation.
Recheck candidate bytes and environment after the run. Report host,
commit, seed, paths and per-file counts. No store writes or additional
canary, fallback selection, baseline order or automatic retry.

Give `release/security_check.py` a standalone `--bandit <full candidate>`
route. Require the verified root at that commit, verify the checkout
before and after, and invoke the existing `run_bandit` with the active
Python in isolated mode. Preserve target derivation, report refusals,
allowlist checks, and the existing standalone `--cut-sweep` route.
Remove the retired freeze, record and join commands and their exclusively
owned helpers, pytest/report plumbing and tests. Audit live callers and
retain shared checkout readers, shuffle, platform skip policy and signed
transition paths. Preserve committed historical evidence. No pins or
signing actions belong in this plan.

Update Cairn's release procedure, signing or provenance references that
describe the retired route, certifying-run rules, test promises and
changelog. In existing release notes require one passing record per host
for the same full commit before push or tag. Preserve all non-retired
checks. Keep adopter commands and guidance unchanged.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Add the bounded shuffled check | Named graph command fixture | Cairn graph runner |
| C2 | Preserve Bandit and retire strict-only machinery | Existing scanner/checkout guards and live caller audit | Release checker and shared test plumbing |
| C3 | Wire the cut, check outcomes and archive | Exact three-host record walkthrough and independent code reviews | Cairn release guidance |

## Acceptance criteria

- C1. A green Mac, Linux or Windows candidate samples only its own
  required files, rounds up and launches once with the recorded seed.
  Missing certification, conflicting options, incomplete outcomes,
  unapproved skips, zero executed cases, changed bytes or environment
  refuse. Spot results are independent of the saved graph.
- C2. New Bandit entry refuses a dirty or mismatched candidate and a
  missing, incomplete or blocking scan. Existing sweep, graph admission,
  release membership and signed prior-verifier paths keep working. Live
  strict-only entry points and their exclusive code and tests are retired.
- C3. The cut uses a single passing spot result for each of the three
  hosts at the exact candidate. A missing, repeated-other-host or
  wrong-commit result cannot fill a host's slot. Report paths and seed
  reproduce a failure. Record archive and board status together.

## Scope delta

**Scope delta**: preserved.

## Verification

Extend `tests/test_test_graph_port.py` with one small release spot command
fixture for seeded host sampling, one actual pytest call, unchanged store
and refusal. Use focused existing scanner, exact checkout and native
membership controls in `tests/test_security_check.py` and
`tests/contract/test_release_members_contract.py`. Exercise missing, wrong
and repeated host records in a reviewer walkthrough of the release notes.
Compare live callers before and after retiring an entry point. Run
scoped prose checks and update affected Promises and Guards. The actual
three final-candidate samples run at the cut.

## Plan review — ordinary — 2026-11-28

**Reviewer**: Codex (ordinary review)
**Reviewed commit**: d08ea5de0d6f3c5e101bd54131c6d43d417c98da
**Obligation**: Internal
**Verdict**: REVISE

**Foundations**

1. The plan can deliver the accepted three-host check once the evidence gap
   below is closed; its Scope and C1–C3 specify bounded per-host runs and
   distinct same-commit records.
2. Reusing the graph runner, certification plug-in and existing Bandit
   implementation is a lean path; see Scope.
3. A missing per-file outcome in a release record would show the accepted
   evidence contract was not delivered; see the finding below.

**Blocking — per-file outcomes.** The accepted proposal requires release
notes to save per-file collection counts and outcomes. Scope requires the
command to report counts but does not name outcomes, and C3 requires only a
passing result. Add per-file outcomes to the command report and to each
required host record in the release notes.

The plan retains the sweep, membership checks, signed verifier and fresh
Bandit check, while retiring the accepted strict procedure. Its focused public
command fixture and retained controls are proportionate; actual host sample
runtime is unknown until the cut. The removed tests are limited in Scope to
strict-only code following a caller audit; retained promise coverage remains
a code review question.

**Coverage**: I read the plan at `d08ea5de`, the accepted proposal, plan
template and applicable rules. I ran no tests and did not audit all callers.
