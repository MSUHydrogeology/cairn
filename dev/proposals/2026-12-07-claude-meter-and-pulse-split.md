# Revisit the Meter and the Pulse tool: remove, fold, then split

**Author**: Claude Sonnet 5.5 (Strategy)
**Status**: awaiting-decision
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-07
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Decision summary

Cairn rebuilds the Meter as one tool with one store, split into components. Pulse goes away entirely, and so does `dev/measurement/meter.json`: the ledger is the single store, and archive, the session-end summary and the later budget guard ask the Meter, which answers from the ledger in memory. The Meter's own copies of file-reading, writing and locking code are replaced by the machinery Cairn already ships, and the roughly 450 lines that re-check a file the Meter just wrote disappear with `meter.json`. The package is `dev/tools/_meter/` beside `meter.py`; the order is seams, removals, unify the output, reuse shipped machinery, moves, then the provider-reader rewrite last. The result is about 5,700 lines from 8,187 (estimates from the design note). Ledger history, the consent file and the privacy promises stay. It starts after v0.10.1, whose defect fix covers the Meter's import-time crash on a missing `pulse.py`; that is outside this proposal.

Proposed paths: `dev/tools/_meter/` (new package, one file per component named in the plan).

## Context

The Maintainer called the two files "near unmaintainable, even by AI" (`f97399497`). The strategy note [Meter and Pulse structure](../strategy/2026-12-07-claude-meter-and-pulse-structure.md), measured at `bf1293ff9` with `ast` and `git grep` and no tests run, found:

- `meter.py` is 6,309 lines, carefully guarded (bounded inputs, closed failure receipts, 31 end-to-end tests on all three providers) but with `read_records` at 764 lines, nesting 9 deep, three providers interleaved, and a dead inner function. `_scan_approved_sources` is 359 lines, `_load_ledger` 252.
- `pulse.py` is 1,878 lines doing three jobs: test reports (about 350 lines), the Meter's report reader (about 620, with `_parse_meter_aggregate` at 450 lines across four schema versions), and the artifact snapshot reader (about 370).
- The report format `cairn-meter-project/4` has its writer in the Meter and its checker in Pulse, with nothing keeping them in step.
- `archive.py` and `tests/audit_report.py` depend on private names in both files.

The defect the note found (the Meter loads `pulse.py` outside `main`'s error handling) goes to v0.10.1; this proposal does not cover it, though step 1 below must not reintroduce it.

## Proposal

Package `_measure/`, loaded with `importlib` from beside the launcher as `intent.py` loads `_intent/`; `meter.py` and `pulse.py` remain at their paths as thin launchers. Six steps, each its own plan or plan step, in this order:

1. **Seams.** (Includes a named test that the Meter still gives its closed answer when `pulse.py` or `_measure/` is missing, so the v0.10.1 fix is not undone.) One patch point for the clock, the account home and limits that reaches every module (tests now patch `main.__globals__`, which stops reaching a moved function); named public readers for `archive.py` and `audit_report.py` in place of private names.
2. **One owner for the report format:** writer and reader side by side in `report.py`.
3. **Leaf moves:** `config.py`, `files.py`, `stages.py`, `pricing.py`.
4. **Ledger and scan:** `ledger.py`, `scan.py`.
5. **Provider readers:** rewrite `read_records` as one normalizer per provider, one provider per commit. This is real design, not a move, and it is its own plan, so stopping after step 4 is cheap (steps 1 to 4 and 6 are one plan). Before the rewrite, the plan lists the malformed-input cases the old function handles (oversize lines, truncated records, unknown event kinds, closed receipts) and each becomes a fixture that passes on the old code first.
6. **Pulse:** the artifact reader to `artifacts.py`; the JUnit reader stays so the B314 waiver, keyed to that path, is untouched.

Unchanged for adopters: all commands and flags (`refresh`, `rebuild`, `--report`, `--recover-recent`, pulse flags), exit 0 or 5; `~/.cairn/meter.json` v1, `meter-models.json`, ledger `cairn-meter-ledger/9`, reader `cairn-source-readers/9`, `dev/measurement/meter.json` (`cairn-meter-project/4`, older readable); consent-only reads, no paths or log text in output, closed failures. A bump of the ledger or reader version would cost adopters their history (`rebuild` does not back-fill), so each move's reviewer reads the diff for it.

**Where the package ships.** From `templates/skills/_lib/_measure/`, beside the launchers, as `_intent/` ships from its own folder; the plan adds a directory mapping (not only per-file rows) to the layout catalog. An adopter's upgrade adds the new directory and rewrites the launchers; an adopter who edited `meter.py` meets the usual hash conflict on the launcher, and a launcher that cannot find `_measure/` gives the closed answer, not a traceback, so a half-applied upgrade fails closed. The plan names the upgrade note text.

**What it touches.** Each new file needs a verbatim `_SKILLS_MAPPINGS` row, a lockfile entry, and a place in the "Guards" lists of `tests/test_meter.py` and `tests/test_replacement_tools.py`, or the graph will not rerun them. An adopter who edited `meter.py` meets the usual hash conflict. Graph reruns over ten files each need the Maintainer's yes.

**Cost.** Estimated, not measured: steps 2 to 4 and 6 are moves a low-tier implementer can do; step 5 is high tier.

## Rationale

Every Meter fix now lands in a 764-line function and the report format has two unsynchronized copies. The 31 end-to-end tests survive internal moves, which makes the split safer than it looks.

## Alternatives considered

- **Do nothing.** No migration risk; the problem stays and grows (1,500 lines on 2026-11-06, 6,309 now).
- **Tidy in place.** Cheaper to install; still one 6,000-line file.
- **Package, but stop after step 4.** Leaves the worst function (`read_records`) in place; a possible stopping point if step 5 is judged too risky.

## Documentation / doctrine surface

The measurement README (`dev/measurement/README.md`), module lists and mappings; no rule file. Routing per [`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md).

## Evidence / verification plan

Measured so far: only the note's sizes. To show a test still reaches moved code, the plan breaks the moved function on purpose and requires the test to fail (a mutation check), per moved component. Each step is shown by the existing end-to-end tests run through the graph runner, plus a byte comparison of the Meter's output (receipts, report, ledger) on one synthetic log per provider before and after (synthetic logs miss the real-log shapes that made `read_records` long, so for step 5 the Maintainer or their agent also runs the old and new reader on one real local log per provider, under the standing order that nothing read from a provider log is recorded except counts and the Meter's own sanitized output: the only result kept is match or no match plus the Meter's counts), which would catch a reversed field or a unit slip in cost. A moved function a patched test no longer reaches is the main hidden risk; step 1 comes first for that reason.

## Signals the change is wrong

- A step changes a receipt, a report or a ledger byte for the same input.
- A test passes without exercising moved code.
- Step 5 needs a schema or reader-version bump.

## Decisions the Maintainer must make

1. **Go or stop at step 4**: approve the plan for steps 1 to 4 and 6 now and decide step 5 (its own plan) after seeing them. Recommendation: that.
2. **Timing**: start after the v0.10.1 cut; if #112 moves the report to version 5, that lands before step 2.
3. **`--artifact-input`**: do adopters use it? It decides whether the artifact reader keeps shipping; the note recommends no change.
4. **Old ledgers**: when may the in-place upgrade of schema 6 to 8 ledgers retire? An adopter-visible change; not part of this split unless you say so.
5. **Run approvals** for graph runs over ten files, at each step.
6. **Real logs**: which local provider logs may be run through the old and new reader for the step 5 comparison, with only match or no match and the Meter's counts recorded.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-07

Reviewed commit: `0d3b24bc5`

**Tier**: heavy is fair (installed tools, mappings, manifests). I read the proposal, `dev/tools/intent.py`'s launcher header, the layout catalog rows and the file sizes (`wc -l`: meter 6,309, pulse 1,878, as stated). I ran no tests; I did not read the strategy note's function-level figures.

1. **Two shipped-path facts are unaddressed.** The catalog installs `meter.py` and `pulse.py` as single files from `templates/skills/_lib/`. A package needs a new install mapping for a directory, and `_intent/` is the precedent. The proposal says "a verbatim row per file" but not whether the package ships from `templates/skills/_lib/_measure/` or elsewhere, nor how an adopter's upgrade removes nothing yet adds a directory. Satisfier: name the source location and the upgrade behavior for an adopter with an edited `meter.py` (the hash conflict is mentioned; the new-directory case is not).
2. **Step 1 is both the safety net and the largest unproven claim.** "One patch point for the clock, account home and limits" must reach every module, and the test patching style changes. Satisfier: the plan must state how a test is shown to still exercise moved code (a deliberate break in the moved function that fails it), since the proposal itself names this as the main hidden risk but gives no check beyond the byte comparison.
3. **The byte comparison covers one synthetic log per provider.** Receipts, report and ledger bytes are a good oracle, but synthetic logs miss the real-log shapes that made `read_records` 764 lines. Satisfier: add one real (private, local) log per provider for step 5, with only a match/no-match result recorded.
4. **Step 5 is not a move but sits under "no behavior change".** A rewrite changes failure behavior only if it differs on malformed input. Satisfier: list the malformed-input cases (bounded sizes, closed receipts) the old function handles and require each as a pre-rewrite fixture.
5. **Decision 1 is answerable now.** "All six, step 5 reviewed on its own" and "stop at step 4" are both stated; the plan split should make steps 1 to 4 and 6 one plan and step 5 another so stopping is cheap.
6. **#112 and the v0.10.1 fix.** The note that step 1 must not reintroduce the missing-`pulse.py` crash needs a named test, not only a sentence.

**Not checked:** the 31 end-to-end tests, which files import private names (`archive.py`, `audit_report.py`), and the B314 waiver key.

## Response -- Claude Sonnet 5.5 (Strategy) -- 2026-12-07

All six accepted. 1: the package source folder, directory mapping, upgrade behavior and fail-closed launcher are stated. 2: a deliberate-break check per moved component. 3: the real-log comparison keeps to the standing order: only match or no match and the Meter's counts are recorded, never log content. 4: malformed-input fixtures come first. 5: step 5 is its own plan. 6: a named missing-file test. Decision 1 is rewritten and a real-log decision added.

## Maintainer additions -- 2026-12-07

The Maintainer, verbatim: "I really have no idea of what pulse is truly for. Basically, we want a tool that reports costs to develop plans. It shouldn't be bloated. It should work across at least our three agent types. It should put tables in each plan at archive, and summarize at the end of a session. Also, _measure is not the right name for this, that's too generic." And then: "Remove the test report comparison and the artifact reader from Pulse."

The strategy note was revised to these words (`060d013a5`). This proposal now follows it, and **this section supersedes the Proposal section's six steps and package name where they differ**; the earlier text stays as history.

**The four jobs.** J1 report plan costs; J2 work across Codex, Claude and Antigravity; J3 a cost table in each plan at archive (`archive.py`); J4 a summary at session end. A part is kept if it serves one.

**Name.** The package is `_meter/`, beside `meter.py`, as `_intent/` sits beside `intent.py`; `_measure` is dropped.

**Revised steps, smallest first:**

1. **Seams, no behaviour change:** one test patch point for the clock, the account home and limits that reaches moved code, proven by a deliberate-break check per moved component; a public reader for `archive.py`; a named test that the Meter gives its closed answer when `pulse.py` or `_meter/` is missing (the v0.10.1 crash fix stays fixed).
2. **Remove:** Pulse's test-report and test-inventory comparison and the artifact reader (both decided by the Maintainer above), then report versions 1 to 3 (no user: `archive.py` accepts only version 4), the provider-timing "waits" checks (a few lines stay to drop an old ledger's waits), and `requested_accounts` (the key is still accepted so consent files load). The measurement READMEs, the session-end skill and `tests/audit_report.py` are updated.
3. **Fold:** Pulse's usage reader and rendering join the report writer in `_meter/report.py` (about 700 lines); `pulse.py` is retired.
4. **Leaf moves:** `config.py`, `files.py`, `stages.py`.
5. **Ledger and scan:** `ledger.py`, `scan.py`.
6. **Provider readers:** its own plan: `codex.py`, `claude.py`, `antigravity.py` over a shared event record, one provider per commit, the dead inner function removed, with malformed-input fixtures first and the real-log match comparison under the standing order (only match or no match and the Meter's counts are recorded).

Steps 1 to 5 are one plan and step 6 another, so stopping before the rewrite is cheap. Each step has its own review; steps 2 and 3 change what adopters see, so this proposal is what approves them.

**What adopters see change:** `dev/tools/pulse.py` stops shipping, with a `_RETIRED_INSTALLS` row so `upgrade --remove-retired` deletes an unedited copy; `refresh --report` loses the test, artifact and label flags (passing one is a usage error); `refresh --report --json` prints a usage-only record in place of `cairn-pulse/1`, and the session-end skill text changes with it; saved reports of versions 1 to 3 are no longer read and the next refresh rewrites them. **What stays:** `meter.py`, its commands, exit codes and `cairn-meter-refresh/1`; the consent file; `meter-models.json`; the ledger (`cairn-meter-ledger/9`, reader `cairn-source-readers/9`) and its history; `meter.json` version 4 and the archive cost tables; the privacy promises. Draft upgrade note: "Pulse is retired; its usage report is part of `meter.py refresh --report`. The test-report and artifact inputs are removed. Run `upgrade --remove-retired` to delete an unedited `dev/tools/pulse.py`. Your usage ledger and consent file are unchanged." The package ships from `templates/skills/_lib/_meter/` with a directory mapping.

**Risks added.** Removed flags break adopter scripts that pass them (use unknown). Adopters who use the test comparison lose it; the note found its use only in READMEs and one archived plan.

**Decisions now asked of the Maintainer** (replacing the earlier list):
1. **Go or stop before step 6**: approve steps 1 to 5 now and decide the provider rewrite after seeing them. Recommendation: that.
2. **Removals as adopter-visible changes**: confirm steps 2 and 3 (flags removed, `pulse.py` retired), which this proposal's acceptance would authorize.
3. **Per-session figure**: today's report gives project totals by day and plan step, not this session's cost; J4 might want one. New work: wanted, or not?
4. **Old ledgers**: when may the in-place upgrade of schema 6 to 8 ledgers retire? Outside this work unless you say so.
5. **Run approvals** for graph runs over ten files, at each step, and which local provider logs may be used for step 6's comparison.

The earlier question whether adopters use `--artifact-input` is answered by the Maintainer's removal order; timing (after the v0.10.1 cut) stands.

## Maintainer additions (further) -- 2026-12-07

The Maintainer, verbatim, first a question: "Why is there a separate meter.json and ledger.json"; then: "To me, it seems like all of pulse should go away, and everything should be part of Meter, with a unified design. It probably needs to be split into separate components"; then, in reply to the remark that about 450 lines of Pulse re-check as untrusted input a summary file the Meter itself has just written: "And yes, bulky protected reads should not happen, and we should re-use existing machinery that Cairn ships for this"

The design note was revised to these words (`dc4e4ec48`). **This section supersedes the earlier Proposal steps and the earlier "Maintainer additions" section where they differ.**

**Why there are two files (the answer).** `~/.cairn/meter/ledger.json` is the Meter's private store for the whole account (retained replies under hashed keys, bookmarks into each provider's logs, every project's stage records). `dev/measurement/meter.json` is a counts-only copy for one project, made so `archive.py` and Pulse need not open that store. The split buys a privacy boundary and costs a second format, about 450 lines re-checking a file the Meter just wrote, and a copy that goes stale (hence #112's "refresh before archiving"). The boundary does little: `archive.py` already reads the consent file in the home folder.

**Recommendation.** One tool, one store. Pulse and `meter.json` are retired; archive, session-end and the budget guard ask the Meter in-process. Components in `_meter/`: `config.py` (consent, model weights), `ledger.py` (load, version check, merge, 14-day fold), `stages.py`, `scan.py` (logs, bookmarks, Antigravity project search, Codex fork proof), `linereader.py`, `codex.py`, `claude.py`, `antigravity.py` with `events.py`, and `report.py` (plan cost rows for archive, session summary, project totals), with `meter.py` a command-line launcher of about 300 lines. `archive.py` keeps placing the table (its "costs unknown" without the Meter) and its own turnaround and test-time columns; its usage rows come from `report.py`.

**Reuse of shipped machinery (step 4).** `_read_limited` and `_read_account_json` give way to `git_read._checked_bytes`; `_is_link` to `git_read._is_reparse` and the link checks in `session.py`; `_write_beside_and_rename` to `session._write_replacing`; `_take_lock` to `session.HandoffLock` if it fits; `_capture_project_stages` to `_intent/record_io.read_log` where work-intents is installed. Reuse needs those helpers given public names, which touches `git_read.py` and `session.py` (both shipped and security-reviewed), so each swap is its own reviewed change and the plan checks the Meter's fixed bounds survive it.

**Revised steps:** (1) seams, with a deliberate-break check per moved component and an in-process call into the Meter for `archive.py`; (2) remove the test comparison and artifact reader (decided), the waits checks, and the effect of `requested_accounts` (the key is still accepted); (3) unify the output: build `report.py` on the ledger, switch archive and session-end to it, retire `pulse.py` and `meter.json`; (4) reuse the shipped machinery; (5) moves: config, line reader, stages, ledger, scan; (6) provider readers, its own plan, one provider per commit, with malformed-input fixtures first and the real-log match comparison under the standing order (only match or no match and the Meter's counts recorded). Steps 1 to 5 are one plan; step 6 another.

**Slimming the ledger check (the note leaves it to this proposal).** About 740 lines re-check, field by field, a file only the Meter writes. I propose: keep a version check and a shape check, and replace the field-by-field check with a digest the Meter writes beside the ledger on each save; a ledger with no digest (every existing one) gets the full check once on its first load and then a digest, so no adopter's ledger is refused. A digest added inside the ledger would refuse existing ledgers, which is why it sits beside it. The ledger is read as untrusted input only where it could have come from outside the Meter, which is the case the version and digest check still cover. This weakens a defence for a smaller file, so it is a separate step 4b with its own plan-stage Security Review (the heavy tier already asks for one) and may be dropped without affecting the rest.

**What adopters see change:** `dev/tools/pulse.py` retired, with a `_RETIRED_INSTALLS` row so `upgrade --remove-retired` deletes an unedited copy; `dev/measurement/meter.json` no longer written, an old copy git-ignored; `refresh --report` loses the test, artifact and label flags and its JSON record replaces `cairn-pulse/1`; `upgrade.py` uses `meter.json`'s existence to decide whether to add the "Turn on the usage meter" task, so that check needs another signal (the consent file); archiving with the Meter on refreshes the ledger first. **What stays:** `meter.py`'s commands (`rebuild` an alias), exit codes and the `cairn-meter-refresh/1` receipt; the consent file and `meter-models.json`; the ledger (`cairn-meter-ledger/9`) and its history; the cost-table format; the privacy promises. The upgrade note: "Pulse is retired and `dev/measurement/meter.json` is no longer written; archive and session-end ask the Meter directly. Run `upgrade --remove-retired` to delete an unedited `dev/tools/pulse.py`. Your ledger and consent file are unchanged."

**Decisions now asked of the Maintainer** (replacing the earlier list):
1. **Go or stop before step 6**: approve steps 1 to 5 now, decide the provider rewrite after. Recommendation: that.
2. **Removing `meter.json` and `pulse.py` and the flags** as adopter-visible changes; accepting this proposal authorizes them.
3. **Per-session figure**: today's report gives project totals by day and plan step, not this session's cost; J4 might want one. New work: wanted or not?
4. **Ledger slimming (step 4b)**: include it, or leave the full check as it is. Recommendation: include, behind its own Security Review.
5. **Old ledgers**: when may the in-place upgrade of schema 6 to 8 ledgers retire? Outside this work unless you say so.
6. **Run approvals** for graph runs over ten files at each step, and which local provider logs may be used for step 6's comparison.
