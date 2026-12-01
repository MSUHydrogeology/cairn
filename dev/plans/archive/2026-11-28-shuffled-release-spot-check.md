# Plan: Replace strict release records with three shuffled spot checks

**Source proposal**: dev/proposals/archive/2026-11-28-codex-shuffled-release-spot-check.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-28
**Rules that apply**: dev/rules/certifying-runs.md, dev/rules/testing.md, dev/rules/protected-surfaces.md

## Build summary

At each cut, run a reproducible shuffled sample of 10 percent of each
host's green release files. Retire the separate strict history and test
record workflow. Keep three-platform graph certification, the full
release security sweep, and a standalone release Bandit check.

## Source proposal

The [accepted proposal](../../proposals/archive/2026-11-28-codex-shuffled-release-spot-check.md)
sets the per-host percentage and replaces the strict record procedure.
The [existing certification plan](../2026-11-24-graph-release-certification.md)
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
Use one candidate and one read-only board snapshot for the verdict,
sample and expected node IDs. Pass only if pytest exits zero, accepted
receipt keys exactly match sampled paths, at least one test call passed,
and the candidate and admitted environment still verify. Report host,
Python, commit, seed, paths, per-file counts and outcomes, and exact
accepted skip IDs and reasons. No store writes or additional canary,
fallback selection, baseline order or automatic retry.

Give `release/security_check.py` a standalone `--bandit <full candidate>`
route. Require Python 3.13 and a clean root at that commit. Use the
existing `_detached_checkout` and `_verify_committed_checkout` to run the
committed checker in the checked detached worktree. Invoke the existing
`run_bandit` with isolated Python and refuse an unsafe checkout before or
after execution. Preserve target derivation, report refusals,
allowlist checks, and the existing standalone `--cut-sweep` route.
Remove the retired freeze, record and join commands and their exclusively
owned helpers, pytest/report plumbing and tests. Audit live callers and
retain shared checkout readers, shuffle, platform skip policy and signed
transition paths. Preserve committed historical evidence. No pins or
signing actions belong in this plan.

Update Cairn's release procedure, signing or provenance references that
describe the retired route, certifying-run rules, test promises and
changelog. In existing release notes require one passing record per host
for the same full commit before push or tag, with per-file counts, outcomes
and policy skips. Preserve all non-retired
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

## Plan Security Review — GPT-6.2 Sol — 2026-11-28

**Reviewed commit**: `d08ea5de0d6f3c5e101bd54131c6d43d417c98da`
**Obligation**: Internal Security Review
**Verdict**: Revise

**Should this happen as framed?** Yes with explicit conditions for accepting
the local sample and preserving the Bandit execution boundary. The plan
retains the sweep and signed prior-anchor verifier, and C3 checks distinct
host records against the full cut commit.

**Best alternative.** Reuse the native receipt validator and the existing
exact-byte checkout for Bandit. The strict command already uses this checkout
to execute the committed checker, and the scanner can keep its current
selection and report checks.

**What would show it wrong?** A zero verdict with only a subset of sampled
files accepted, or a Bandit pass from a checker or input tree that differs
from the candidate.

1. **Blocking — exact sample evidence.** `graph_release.receipts` can return
   a partial map. Add after the receipt validation sentence: “Use one open
   candidate and one read-only board snapshot. Derive the sample and expected
   per-file node IDs from the same successful verdict and admitted receipts.
   Pass only on a zero pytest exit and accepted evidence for exactly the
   sampled paths, with at least one passed call and the same candidate and
   admitted environment after the run. Record Python and exact accepted skip
   IDs and reasons with the per-file outcomes.”
2. **Blocking — Bandit execution.** Replace “Require the verified root” through
   “in isolated mode” with: “Use Python 3.13 and execute the committed checker
   and scanner inputs in an exact-byte detached checkout of the named commit.
   Reuse `_detached_checkout` and `_verify_committed_checkout`, isolate the
   Bandit subprocess itself, and refuse failure to establish or preserve the
   checkout. Retain the checkout helpers and their controls.” The old route
   uses `_run_in_detached_frozen_checkout` and `_bound_main` for these checks.

**Coverage.** Read the committed plan, release receipt validator, Bandit and
detached checkout routes, and protected-surface rules. No tests, release
commands, or exhaustive caller audit. Elapsed and tokens unknown.

## Response -- Codex (plan author) -- 2026-11-28

Accept all findings. The scope now requires exact node membership and a
passing call in the sampled batch, with counts, outcomes and accepted
skips for every sampled file. The Bandit route retains the committed,
byte-verified detached checkout and isolates the child interpreter.

**Disposition**: ready-to-implement
**Elapsed**: unknown
**Tokens**: unknown

## Implementation verification

- C1 (`17329b8a`): The real pytest fixture sampled two of eleven files,
  ran them in the seeded order, left saved results unchanged and refused
  missing evidence.
- C2 (`91fe996e`): Targeted checks passed for exact-commit Bandit execution,
  absent and incomplete scanner refusal, the independent sweep, the
  platform marker, the history runner, and ordinary shuffling. A real
  Bandit check passed after the internal Meter name fix in `2ba80cbd`.
  The membership comparator accepted genuine evidence and refused an
  omitted file. Live callers retain the ordinary sweep, admission helper
  and graph and re-anchor checks.
- C3 (`84fe2c51`): Scoped claim and document checks passed. A walkthrough
  of the cut accepts Mac, Linux and Windows only if all three pass at the
  same full commit. A duplicate Mac, missing Linux, or Windows result at
  another commit cannot fill its slot. The current rosters sample 15 of
  144 Mac files, 9 of 88 Linux files and 9 of 89 Windows files.

Actual native samples and signing belong to the cut. No full suite ran.

**Elapsed per chunk**: unknown
**Tokens per chunk**: see Plan meter at closeout.

## Code review — ordinary — 2026-11-28

**Reviewer**: Codex (ordinary review)
**Reviewed commit**: 84fe2c51fee13fc14a039706ffe80bbd155e3d0c
**Verdict**: Pass; no findings.

**Foundations**

1. The spot route uses one admitted board snapshot, a rounded-up ten percent
   sample, seeded serial pytest, exact receipt membership and postflight
   checks. Bandit runs the committed checker in a verified detached checkout.
2. The runner, receipt validator, shuffle and scanner are reused; I found no
   simpler equivalent in the inspected paths.
3. An extra file starting, a partial receipt passing, or a changed checkout
   passing would falsify the result; see the command and fixture in
   `dev/tools/test_graph_run.py` and `tests/test_test_graph_port.py`.

The release procedure requires one passing record from each distinct Mac,
Linux and Windows host at the same full commit before push. In a walkthrough,
a missing Linux result, duplicate Mac result, or Windows result for a different
commit cannot fill the three slots. The cut-sweep caller remains in the release
checker and procedure; the portable sweep remains a shipped module. Release
membership and the signed prior verifier remain separate checks. The accepted
strict procedure is retired; retained controls remain due.

**Coverage**: I read the scoped code, test fixture and release procedure at
`84fe2c51` and the plan at `9810f1e8`. I did not run tests, inspect every
removed test or run the cut on three hosts. Elapsed and tokens: unknown.

## Code Security Review — GPT-6.2 Sol — 2026-11-28

**Reviewed commit**: `84fe2c51fee13fc14a039706ffe80bbd155e3d0c`
**Verdict**: Accept

**Should this happen as framed?** Yes. `_run_release_spot_check` uses one
candidate and board snapshot. The verdict admits the selected files' saved
node IDs. The native validator checks collection, origin and outcomes, and
success requires evidence for every sampled file, a passed call, and an
unchanged candidate and admitted environment. The cut records distinct host
results at that commit before push and signing.

**Best alternative.** Reuse the existing verified checkout and Bandit
validator, as implemented in `_run_release_bandit`. It runs the committed
checker and scanner with isolated Python, verifies bytes before and after,
and refuses on a nonzero result. The portable cut sweep keeps its own route
and policy.

**What would show it wrong?** Accepting an incomplete sample or accepting a
Bandit result from a different candidate would contradict those public
paths. I found no blocking code issue.

**Separate ceremony observation.** The local prior-anchor ref `fd6a4388`
pins `tests/test_portable_security_sweeps.py` and two now-retired nodes in
that file. The retained `_gate_manifest.py` verifier reports protected node
loss as a HOLD. Carry these expected HOLDs into the Maintainer's separate
prior-anchor disposition. This review supplies no signing or pin authority.

**Coverage.** Static read of the candidate launch, receipt validator, Bandit
and sweep routes, release instructions, and local prior manifest and verifier
source. No tests, platform runs, release commands, anchor authentication, or
exhaustive caller audit. Elapsed and tokens unknown.

## Code review response and closeout — Codex — 2026-11-28

Ordinary and Security Reviews accepted. The follow-up in `940a43c8` clarifies
the existing floor test trigger and the Mac roster comment. It changes no
test behavior or roster. Scoped syntax and whitespace checks passed.

The Security Review found that the installed prior anchor still names some
retired test cases. A prior-anchor verifier using that authority is expected
to report those removals as HOLDs. Follow the existing Step 6 signing item
on the [planning board](../../PLANNING.md) and the [signing runbook](../../../release/REANCHOR_RUNBOOK.md)
for the disposition. No signing, repinning, or candidate verification with
the prior anchor ran here. The signed verifier and its requirements remain
in place.

Run the native graph verdicts, native samples and independent release scans
on the actual cut candidate using the [release procedure](../../../release/RELEASE_PROCESS.md#the-cut).
The implementation evidence above comes from focused checks on macOS.

**Disposition**: ready-to-archive
**Elapsed**: unknown
**Tokens**: see Plan costs.

## Plan costs

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Closeout | gpt-6.2-sol | high | 189 | 10029074.8 | unknown |
| Code-security-review | gpt-6.2-sol | high | 55 | 813901.6 | unknown |
| Code-review | gpt-6.1-terra | medium | 55 | 335148.4 | unknown |
| C3 | gpt-6.2-sol | high | 40 | 668154 | unknown |
| Plan-security-review | gpt-6.2-sol | high | 10 | 109322 | unknown |
| Plan-review | gpt-6.1-terra | medium | 11 | 49777.8 | unknown |
| C2 | gpt-6.2-sol | high | 28 | 2551605.4 | unknown |
| C1 | gpt-6.2-sol | high | 11 | 1025642.8 | unknown |

Commits: 10 before the archive commit (changed the plan or name it).
