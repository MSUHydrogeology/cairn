# Revisit the Meter and the Pulse tool: remove, fold, then split

**Author**: Claude Sonnet 5.5 (Strategy)
**Status**: awaiting-decision
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-07
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Decision summary

Cairn rebuilds the Meter to the Maintainer's purpose: report the costs of developing plans, across Codex, Claude and Antigravity, with a cost table in each plan at archive and a summary at session end, without bloat. It removes what serves none of that (Pulse's test-report comparison and artifact reader, report versions 1 to 3, the waits checks, `requested_accounts`), retires Pulse as a tool by folding its usage reader into the Meter, and splits the Meter into a private package `dev/tools/_meter/` beside `meter.py`, in the order seams, removals, fold, moves, provider-reader rewrite. About 1,500 of 8,187 lines serve none of the four jobs (estimate, from the design note); the result is about 6,500. Every ledger, consent, privacy and Meter-command promise is kept. It starts after the v0.10.1 Meter fixes, and the Meter's import-time crash on a missing `pulse.py` is that release's defect fix, outside this proposal's scope.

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
