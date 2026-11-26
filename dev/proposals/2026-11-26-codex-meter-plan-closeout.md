# Archive completed Cairn work in one command

**Author**: Codex (Strategy)
**Status**: revising
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-26
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

Give Cairn one command to archive a finished plan, proposal, or strategy note with its own supporting files.

The command writes a plan's cost table from the latest saved Meter data,
moves the dated document and its owned files into the matching archive,
and identifies live links that need updating. It adds one Cairn
development tool and no Maintainer step. It preserves the existing
decisions about when a document is ready to archive.

## Context

Five November 26 plans had empty cost tables. The restricted refresh
failed and did not get the approved retry already described by the plan
template. A later approved refresh recovered the data. Meter carries a
run's last declared assignment forward, so the raw report still charged
9.88 million weighted tokens to those plans after archive. Their corrected
tables, committed as `abd486c7`, cover the 8.14 million attributed through
archive. Those totals have partial coverage.

## Proposal

Add `dev/tools/archive_plan.py` as one v0.9 Cairn development tool for
named lifecycle documents. Accept one or more literal repository-relative
dated Markdown paths directly under `dev/plans/`, `dev/proposals/` or
`dev/strategy/`. Validate the full move before writing. Require a
committed `ready-to-archive` plan, a proposal with its recorded terminal
decision and applicable closeout, or a settled or promoted strategy
note ready under its existing archive rule. Living references stay live.
The caller confirms the existing decisions and closeout obligations.

Keep the dated filename, move the document to that directory's
`archive/`, and set a plan's status to `archived`. Preserve the status
and review record of a proposal or strategy note. Move tracked owned
companions alongside their document: the exact proposal
`--appendix.md` and an existing same-stem folder with its contents.
Refuse links, unexpected or uncommitted contents, ambiguous ownership
and any destination collision. Leave shared assets at their canonical
paths. Rebase relative links in moved Markdown and report tracked live
links that still point at the old paths. The agent fixes those links and
updates the board in the existing scoped archive commit. The tool
does not stage or commit.

For plans only, write one cost table from the existing Meter ledger in
the established closeout section. Read once per batch, with enabled
consent and one verified configured checkout before opening the fixed
ledger. Use the existing bounded safe read, weighting and step
attribution. Show reply counts, weighted tokens, model, tier, measured
test wait when available, and the age and limits of coverage. The
existing approved refresh remains available once for the whole batch.
If the report still cannot be obtained, record `unknown` with the reason
and finish the existing archive action.

One report-only option can recover costs for a named archived plan from
that same checkout. Match its active and archived forms as one plan.
Use the UTC committer time of the verified commit that added the archive
path as the cutoff for replies and waits. Mark ambiguous history or
timing as incomplete. Count a folded total only if its whole recorded
interval fits before the cutoff. Keep run identifiers, source locations
and times of day out of the recorded table. The tool neither creates
Meter's ledger area nor locks it, scans provider logs, or changes the
general Meter report or ledger schema.

## Rationale

One explicit command does the repeated bookkeeping while the existing
reviews, decisions and commit continue to govern archival. Reuse the
retained ledger and Git history so recovery does not require a raw scan
or a new flag that every agent has to remember to set.

## Alternatives considered

The current template gives agents the steps, which still leaves a
manual table and move. A separate Meter report would fix the table
alone. A commit hook would make ordinary Git activity depend on private
accounting state. The explicit command writes only the selected archive
files and keeps commit review where it already happens.

## Documentation / doctrine surface

Add the Cairn-only archive tool and a short command at the existing
closeout instructions. Reuse the local Meter library. Adoption and
installation stay outside this v0.9 change. Keep the existing lifecycle,
archive folder convention and permission-approved Meter refresh.

Proposed paths:
- `dev/tools/archive_plan.py`

## Evidence / verification plan

### Tests required

Use one disposable Git checkout and a small synthetic ledger. Show a
plan with costs, a terminal proposal with its appendix and a retired
strategy note with its owned folder. Confirm live references are
reported, shared assets stay put, a blocked move preserves source and
destination, and rerun finishes or safely reports an interrupted move.
Check one archived plan's late-event cutoff and missing Meter coverage.

### Examples / smoke checks

Compare the command's read-only report for one recently archived plan
with its recorded recovery from the existing ledger.

#### Security preflight

- **S1.** Explicit document names select candidates. The committed work
  and stable checkout identify eligible sources and exact destinations.
  Consent selects the ledger and Git supplies the archived cutoff.
- **S2.** Plant a destination collision, an escaping or linked
  companion, and a post-archive reply. Disabled consent and a foreign
  path refuse before ledger or provider reads.
- **S3.** The archiver moves only the selected documents and exact owned
  paths. Report-only emits aggregate plan rows and writes nothing.
- **S4.** Ambiguous paths, content changes and failed moves preserve
  the previous data. Missing Meter or timing evidence stays unknown.
- **S5.** Local control of Git history can alter its archive times.
  The table compares recorded usage and is never a bill.

### Independent scientific check

N/A. No scientific assumption or result touched.

## Signals the change is wrong

The command archives active work, moves an unrelated or existing file,
leaves a failed move unrecoverable, or reports post-archive activity as
cost of the plan.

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

## Response -- Codex -- 2026-11-26

Applied both initial reviews. The fixed ledger stays behind enabled
consent and the verified checkout. Recovery uses the committed archive
cutoff and reports incomplete intervals. Incorporated the Maintainer's
added request to move plans, proposals, strategy notes and their owned
files in the same explicit tool. This adds an independent review of the
filesystem changes. Elapsed and tokens: unknown.
