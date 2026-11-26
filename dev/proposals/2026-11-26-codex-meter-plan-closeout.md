# Make plan cost records quick and accurate

**Author**: Codex (Strategy)
**Status**: revising
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-26
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

Have Meter print the cost table for a named plan so agents can put it in the plan at closeout.

Use data Meter already collected. If a fresh report is needed, refresh
once for the batch. An archived plan stops counting at its archive
commit. The change adds one read-only command and updates the existing
closeout instructions. It adds no Maintainer step.

## Context

Five November 26 plans had empty cost tables. The restricted refresh
failed and did not get the approved retry already described by the plan
template. A later approved refresh recovered the data. Meter carries a
run's last declared assignment forward, so the raw report still charged
9.88 million weighted tokens to those plans after archive. Their corrected
tables, committed as `abd486c7`, cover the 8.14 million attributed through
archive. Those totals have partial coverage.

## Proposal

Add one v0.9 command on the existing Meter tool, `plan-cost`, accepting
one or more named plans in the configured current project. Use the
existing consent, ledger and weighting rules. Read the ledger once. Print
one compact table per requested plan, with model, tier, replies, weighted
tokens, measured test wait when available, and coverage. Accept each
plan's repository-relative active or archive name. Resolve both forms
to the same attribution key. Verify that the requested plan belongs to
the configured current checkout using the existing safe Git reader.

Cut off an archived result at the commit that first added that archive
path. Count usage with reliable timing through that commit. When the
ledger has folded a day into a daily total, include it only if the entire
recorded interval fits before the cutoff. An indivisible overlapping
total is missing coverage. For an active plan show the measured usage
through the current ledger snapshot. Use the same cutoff for test waits
and mark an unavailable measure unknown. Show snapshot age so the agent
can tell when to use the existing approved batch refresh. Keep the
general usage report format and the existing ledger schema.

At archive preparation the agent puts the returned table in the plan's
existing cost section. Reuse one pre-archive report for the batch. Reuse
the command for later recovery with the archive cutoff. Keep new output
free of run identifiers, source paths and times of day. The command
writes no records and scans no raw logs.

## Rationale

Reading one useful table from the retained ledger avoids a scan or a
custom calculation for every plan. Using Git's existing archive record
keeps later work out of recovered totals without a new agent-maintained
close flag.

## Alternatives considered

The current template already explains how to take a snapshot. Better
compliance would recover the raw totals, but agents would still have to
extract the table and detect stale assignments themselves. An archive
hook could write the table automatically, at the cost of a new tracked
file writer and a dependency from commits to private accounting state.

## Documentation / doctrine surface

Update Meter and its installed twin, the current plan-template
instructions and shipped counterpart where applicable. Keep the existing
closeout rule and its permission-approved refresh path. No new artifact,
hook, or governing rule.

## Evidence / verification plan

### Tests required

Extend the existing Meter integration tests with a small synthetic ledger
and Git history. Show the same requested plan in active and archive
reports, exclusion of a later event, visible incomplete coverage for an
overlapping folded total, and no ledger writes or provider scan.

### Examples / smoke checks

After the focused fixture, use the existing configured ledger to compare
one recently archived plan with its recorded recovery. No collection run
is required for that comparison.

#### Security preflight

- **S1.** The operator supplies a plan identifier. Existing consent
  selects the project and ledger. Git supplies the archive cutoff.
- **S2.** Use late activity, an invalid plan path and an overlapping
  folded interval as separate refusal or incomplete-coverage controls.
- **S3.** `meter.py plan-cost` reads the requested plans in the verified
  current project and emits aggregate rows only.
- **S4.** Missing consent, ancestry or timing stays unavailable or
  incomplete. There is no unbounded fallback search or refresh.
- **S5.** Someone who controls the checkout history can falsify its
  archive date. The report remains a local comparison, never a bill.

### Independent scientific check

N/A. No scientific assumption or result touched.

## Signals the change is wrong

A cost report admits activity after archive, treats missing evidence as
zero, exposes private inputs, or needs a separate source scan per plan.

## Scope delta

**Scope delta**: preserved.

## Assurance path

**Assurance path**: high-assurance

## Review -- Codex (ordinary Reviewer) -- 2026-11-26

**Reviewed commit**: 39e37cdf3a82514c9ed50569add8dad56eb89947
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. A named-plan table makes the existing closeout duty easier and prevents later activity from inflating recovered archived totals, while showing incomplete coverage rather than implying precision.
2. **Best alternative.** Reuse the retained ledger and Git archive history with one read-only batch command. The existing closeout rule already requires a cost table, and an automatic archive writer would introduce a new write dependency on private accounting state.
3. **What would show it wrong?** Late activity included after archive, an overlapping folded total treated as complete, missing data reported as zero, or private source details exposed would defeat the outcome. The proposed synthetic history and ledger controls address those cases without a provider scan.

**Rules weakened or lost?** None identified. Existing consent, weighting, approved refresh and closeout duties remain; no Maintainer step is added.

**Coverage and limits.** Static read of the committed proposal, closeout rule and Meter's ledger and coverage references. Did not run tests, verify every ledger schema or inspect private data, or perform Security Review. Elapsed: unknown. Tokens: unknown.

## Review -- Codex Sol (Security Review) -- 2026-11-26

Reviewed commit: 39e37cdf3a82514c9ed50569add8dad56eb89947

**Tier**: Security Review
**Findings**: raised
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Yes once the proposal specifies the consent and history boundaries. The existing project matcher requires one configured directory match (`dev/tools/meter.py:3303`).
2. **Best alternative.** Reuse bounded ledger reads and validation. The refresh route locks and scans before reporting, so the cost command needs a separate read-only entry (`dev/tools/meter.py:343`, `dev/tools/meter.py:4189`).
3. **What would show it wrong?** Disabled or foreign-project input opening accounting data, ambiguous archive history yielding a confident cutoff, or output including private input details.

**Blocking.** After checkout verification, add: “Require enabled consent and one configured current checkout before opening the ledger. Read Meter's fixed local ledger with bounded, no-follow reads and existing validation. Accept only normalized literal Markdown plan paths directly under the active or archive plans directory. Require a regular committed plan on the checked-out history. Refuse missing or ambiguous identity and history. The command creates no ledger area and takes no refresh lock.” For the cutoff add: “Use the verified archive-add commit's UTC committer time. Missing, ambiguous or unreliable identity, ancestry or timing gives unavailable or incomplete coverage. Never substitute author date, file modification time, another commit or the current time.” Add synthetic disabled-consent and foreign-path controls that stop before opening ledger or provider data.

**Rules weakened or lost?** The corrections keep existing consent and separate approved refresh authority.

**Coverage.** Static read of the committed proposal, project selection, ledger loading and refresh entry. No raw logs, live ledger, tests or probes. Elapsed and tokens: unknown.
