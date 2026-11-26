# Archive completed Cairn work in one command

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-26
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

Give Cairn one command that archives the finished documents and companion files you name.

List the files to move, including any attachments. The command fills a
plan's cost table from Meter's saved project report and moves each file
to its matching archive. It preserves the existing decisions about
when a document is ready.

## Context

Five November 26 plans had empty cost tables. The restricted refresh
failed and did not get the approved retry already described by the plan
template. A later approved refresh recovered the data. Meter carries a
run's last declared assignment forward, so the raw report still charged
9.88 million weighted tokens to those plans after archive. Their corrected
tables, committed as `abd486c7`, cover the 8.14 million attributed through
archive. Those totals have partial coverage.

## Proposal

Add `dev/tools/archive.py` as one v0.9 Cairn development tool. Pass the
repository-relative file paths as positional arguments. The only
documents it accepts are dated Markdown directly under `dev/plans/`,
`dev/proposals/` or `dev/strategy/`. A named companion can be the
document's sibling `--appendix.md` or a file in its existing same-stem
folder. List those files explicitly. Never infer them. Validate the
full move before writing. Require a
committed `ready-to-archive` plan, a proposal with its recorded terminal
decision and applicable closeout, or a settled or promoted strategy
note ready under its existing archive rule. Living references stay live.
The caller confirms the existing decisions and closeout obligations.

Keep the dated filename, move the document to that directory's
`archive/`, and set a plan's status to `archived`. Preserve the status
and review record of a proposal or strategy note. Keep a listed companion
in the same relative position beside its moved document. Check that each
normalized literal source is a regular committed file and matches HEAD
in the index and working tree. Refuse linked path components, duplicate
or overlapping names, unexpected companions and any destination collision.
Recheck source identity and publish without overwriting. If a batch stops
partway, keep each file at its source or destination and report completed
and pending paths. Print the old and new paths. The agent fixes affected
links and updates the board in the existing scoped archive commit. The
tool does not stage or commit.

For plans only, fill the closeout table from Meter's saved sanitized
project report. Verify enabled consent and the current project before
one bounded, link-free read of that project's fixed export. Require the
existing closed report validation and exact project and plan identity.
Use only its aggregate fields as literal table text. Replace only the
recognized plan cost section and status field. Refuse ambiguous fields
before moves. Reuse its step rows, model, tier, replies, weighted tokens
and measured test wait.
Note its age and coverage. The command records this pre-archive snapshot
once, so later activity cannot change its table. Agents can still use
the existing approved refresh once for the batch when the snapshot is
too old. If the report is unavailable, record `unknown` with its reason.
No ledger reads, raw-log scans, refreshes or new report format.

## Rationale

The existing reviews and decisions settle whether something is ready.
One explicit file list then replaces manual table copying and moves.

## Alternatives considered

The existing manual instructions leave both actions to the agent. A
separate Meter report would fix only the table. The explicit command
does both without changing Meter's collection or Git's commit process.

## Documentation / doctrine surface

Add the Cairn development tool and a short instruction at the existing
closeout guidance. Reuse the existing export reader and keep the
lifecycle, archive layout and permission-approved refresh.

Proposed paths:
- `dev/tools/archive.py`

## Evidence / verification plan

### Tests required

Use one disposable Git checkout and a small synthetic export. Archive a
plan with costs, a terminal proposal with its named appendix and a
retired strategy note with a named file inside its owned folder. Check
that unnamed files stay put, a blocked move preserves both paths, and a
missing or malformed Meter report records unknown usage. An invalid
document or input report must never write to an unrelated plan.

### Examples / smoke checks

Use the example command with explicit file paths in the same fixture.

#### Security preflight

- **S1.** Explicit file names select candidates. The committed work
  and stable checkout identify eligible sources and exact destinations.
  Consent and the verified project select the fixed saved export.
- **S2.** Plant a destination collision and an escaping or linked
  companion. Disabled consent and a foreign project yield no usage.
- **S3.** The archiver moves only the selected documents and companion
  files and records only aggregate usage from the saved report.
- **S4.** Ambiguous paths, content changes and failed moves preserve
  the previous data. Missing Meter or timing evidence stays unknown.
- **S5.** Local control of the published export can alter the measured
  total. The table compares recorded usage and is never a bill.

### Independent scientific check

N/A. No scientific assumption or result touched.

## Signals the change is wrong

The command archives active work, moves an unlisted file, overwrites a
destination or records a zero when Meter coverage is unavailable.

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

The Maintainer clarified that callers specify the files and the command
should stay lightweight. Removed discovery, link scanning, retrospective
reports and direct ledger processing from the design. It uses the
existing saved aggregate to fill the plan at the point of archive.
Elapsed and tokens: unknown.

## Added-scope review -- Codex (ordinary Reviewer) -- 2026-11-26

**Reviewed commit**: d81ce3c7b772063db3239bf0be295a6c279cba50
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. An explicit file list combines the existing archive move and plan cost entry without deciding readiness for the caller.
2. **Best alternative.** Reuse the saved aggregate and leave link and board updates in the existing archive commit. Omit the unlisted-companion warning if it entails discovery; callers already name every file.
3. **What would show it wrong?** Moving an unnamed file, overwriting a destination or presenting missing usage as zero would defeat the requested outcome. The disposable fixture names controls for each.

**Coverage and limits.** Static read of the added scope against the initial proposal and review. No tests, filesystem probes or Security Review. Elapsed: unknown. Tokens: unknown.

## Review -- Codex Sol (Security Review of added scope) -- 2026-11-26

Reviewed commit: d81ce3c7b772063db3239bf0be295a6c279cba50

**Tier**: Security Review
**Findings**: raised
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Yes after specifying the write checks. Committed readiness and explicit files preserve existing lifecycle authority (`dev/plans/_template.md:257`).
2. **Best alternative.** Use only named files, one bounded sanitized export and the existing scoped archive commit. No new hook or ledger access is needed.
3. **What would show it wrong?** A move overwriting a destination, a partially completed batch losing data, or an export value changing the surrounding plan text.

**Blocking.** After the move restrictions, add: “Resolve normalized literal repository-relative names. Verify each source as a regular committed file at HEAD, with index and worktree matching. Refuse links in path components, duplicate or overlapping names and existing destinations. Recheck the source identity and publish without overwrite. If the batch stops after any move, keep the file's bytes at its source or destination and report which paths moved and which remain.”

After the saved-export read, add: “Require the existing closed project-export validation and exact project binding. Use only the exact plan's aggregate fields. Encode them as literal table text. Edit only the single recognized plan cost section and status field. Refuse ambiguous fields before moving anything.” Add a malformed-report control that shows untrusted content never enters the archived plan.

**Rules weakened or lost?** The corrections keep existing readiness, review, consent and commit rules in force.

**Coverage.** Static read of the added writer scope, previous review and lifecycle reference. No filesystem probes, moves, or ledger or export reads. Elapsed and tokens: unknown.

## Response to added-scope reviews -- Codex -- 2026-11-26

Removed the unlisted-companion warning. Retained explicit file names and
added the exact committed-source, no-overwrite, partial-completion and
saved-report checks from Security Review. No new discovery or lifecycle
step. Elapsed and tokens: unknown.

## Decision -- Maintainer -- 2026-11-26

**ACCEPTED.**

> Go ahead and make it a little tool that does strategy docs and proposals, and handles related files.
>
> You would just specify the files
>
> This should be really lightweight
