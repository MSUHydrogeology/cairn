# Plan: Focus the release sweep on shared code opportunities

**Source proposal**: dev/proposals/archive/2026-12-12-codex-architecture-tool-and-release-sweep.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-13
**Proposal costs**: omit
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Build summary

Give the release reviewer one procedure for finding shared code opportunities in recent changes.

## What exists

The previous release sweep ran `code_map.py --recommend` and read one lead per folder. A folder result tallies the possible shared helper and drops the identity of each function that might use it. The existing `--release` command outputs function pairs from a bounded whole-tree comparison. `--changed` already names both functions and starts from the files the reviewer supplies. [Release sweep](../../release/RELEASE_PROCESS.md) · [Code Map analysis](../../tools/_code_map/analysis.py) · [Code Map guide](../../../docs/code-map.md)

On revision `35abd704e`, none of the seven known helpers appeared among the 34 folder leads. Prior scratch tests of word and structure rankings also found no known pair in 34 leads. I repeated the scratch calculation with a narrower focus based on function definitions changed since v0.10.0. That left 3,222 candidate pairs and only five eligible focal functions in each of the two old sets. None of four rankings recovered a known pair from the original set within 34 leads. One of the five eligible extra cases appeared under the strongest relative word match combined with structure. These were the previously inspected cases. They cannot establish the quality of a new ranking.

**Planned symbols.** The sweep uses the existing `code_map.main` entry and its `--changed` mode.

## The work

1. Start with the changed code between the last architecture assessment and the pinned release candidate. Pick a few related changed Python files when there is a plausible opportunity and use the existing `--changed` report to find specific pairs across the tree. Use current paths and literal arguments. Review changes in other languages directly.
2. Read both functions and the surrounding callers. A useful finding names a shared home, preserves relevant behavior, and removes real duplication. Skip copies Cairn intentionally ships. Keep a note when similar code has a reason to stay separate. The findings go in the release assessment. Any implementation follows the ordinary proposal or plan procedure.
3. Use the comparison below to confirm the focused report helps the reviewer. Use Code Map's existing comparison limits, diagnostics and display escaping. Record any incomplete or sampled result when it affects what was inspected, and continue the source review.

## Scope check

The accepted proposal is the v0.11.1 Step 22 item at `6d51b703d`. The package plan owns the in-place refactor and its proposal costs. This plan owns the release-review procedure. Its source proposal allows an existing invocation if the comparison shows it gives the reviewer actionable pairs. The advisory result stays a prompt to read code and use the normal proposal process. The separate shared language-reader work owns test graph integration.

## Shown working

- Compare the existing folder and whole-tree reports with the focused report on pinned source revisions. Read promising pairs and name their shared home and preserving check. Include a high-scoring pair whose callers need different behavior.
- Check the existing installed command with a deletion, a rename, whitespace and leading-hyphen names, and a path outside its scan root. Distinguish a complete empty result from an incomplete selection. Use Cairn Python and the standing prose gates.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

## Frozen comparison cases

Use the parent of `274e4da23`, which extracted shared layout and module-upgrade fixtures. That extraction supplies the known positives. The focal file is the historical `tests/unit/test_upgrade_layout_and_modules.py`. The four focal functions and their counterparts are `_put` in `test_upgrade_layout_migration.py`, and `_write_lock`, `_make_pre_split`, and `_prepare_new_core_upgrade` in `test_upgrade_module_additions.py`. Score these four separately from any additional leads, and state that they are one family of installer-test code.

## Plan review -- GPT-6.1 Terra (Reviewer) -- 2026-12-13

**Finding — Equal effort.** Step 1 uses the same maximum number of leads, but the current folder result names a helper without naming a possible copy (`dev/tools/_code_map/analysis.py`, `recommendations`); a proposed pair names both. A reviewer may have to search for a copy before reading the baseline lead, so 34 folder leads and 34 pairs do not by themselves establish equal effort. Freeze the inspection procedure and a comparable effort budget before tuning, record the work actually done for each mode, and apply the same stated criteria for an actionable lead. The comparison should include the work needed to locate and read both functions for a folder lead.

**Finding — Deleted paths.** Step 3 passes changed paths from the release comparison to `--changed`. The scan reports `changed-path-missing` and an incomplete result when a requested file is absent (`dev/tools/_code_map/scan.py`, after `recommendations`). A normal comparison can include a deleted path or the old side of a rename. Define how to select current contained source paths from the comparison, and check a release comparison containing a deletion and a rename through the installed command. Otherwise the intended sweep can fail on ordinary release history.

I reviewed plan commit `51518b729`, the accepted proposal, the release sweep, the ranking implementation and its caller, and the prior replay record. I searched Code Map for existing recommendation and pair machinery and searched `dev/tools` for reuse and recommendation implementations; the existing `recommendations` and `neighbors` functions were known positives. I ran no scan or replay. The fresh set's size, the usefulness of its results, and the actual reading effort remain unmeasured.

**Foundations:**

1. **What already exists?** The release sweep reads one helper per folder; Code Map also offers bounded individual pairs. Neither proves a better release shortlist.
2. **Is the arc complete?** The plan keeps the current sweep unless a fresh comparison wins, but the two findings leave equal effort and routine changed-path handling unresolved.
3. **Is there a simpler set of changes?** Reuse the existing analysis and comparison, and retain the current sweep if a named-pair report does not earn its cost.

## Security Review -- Codex Sol (Internal Security Reviewer, high tier) -- 2026-12-13

I read `51518b729`, the accepted proposal, Sweep F, the bounded Git reader, and Code Map’s argument, traversal, and output paths. The release checkout, installed launcher, and isolated Python are trusted for this workflow. A contributor can still control filenames and source text. I ran no Code Map scan, replay, or host check. Both findings apply if the shortlist ships.

**Important — Pass changed names as literal arguments.** Step 3 leaves the Git-to-CLI handoff unspecified. The current validation starts after argument parsing (`dev/tools/_code_map/cli.py:105`), so it cannot repair names split or interpreted by a caller. Pin the assessment and candidate commit IDs and scan that candidate checkout. Use the existing bounded Git reader with NUL-separated names, then pass each name as one literal `--changed=PATH` argument without a shell. Match names against the existing contained walk (`dev/tools/_code_map/scan.py:192`), which keeps filenames from choosing a new scan root or opening a path. In the disposable sweep check, include legal filenames with whitespace and a leading hyphen and verify they select exactly the intended files.

**Important — Keep an incomplete sweep visible.** A failed Git read, an over-budget path list, or an incomplete scan can leave the reviewer without usable leads. Require Sweep F to record that state and continue the existing review of changed code. Reserve a successful empty shortlist for a completed comparison and scan. Code Map already reports missing selections and scan diagnostics (`dev/tools/_code_map/scan.py:354`), and its display encoder bounds repository-controlled strings (`docs/code-map.md:58`). Keep that encoding for all new fields and carry forward Sweep F’s advisory-only handling (`dev/release/RELEASE_PROCESS.md:68`). In the same disposable check, verify the sweep distinguishes an incomplete selection from a valid empty one.

## Response -- Codex (plan author) -- 2026-12-13

- **Effort and actionability.** Compare at the same time and lead limits. Count time spent locating and reading both functions in either mode. Record actual time, inspected leads, known matches, and verified reusable pairs.
- **Changed paths and literal transport.** Pin both revisions to the scanned candidate checkout. Read a bounded NUL-delimited changed-name list and pass one literal argument per current name. Verify deletion and rename behavior in the same disposable probe as whitespace, leading hyphens, and outside paths.
- **Incomplete results.** Preserve the incomplete status and bounded encoded output for failed Git, path selection or scans. Use the existing source review when leads are incomplete. Distinguish that case from a complete empty result.

## First replay and second frozen sample -- Codex (Implementation) -- 2026-12-13

On the frozen installer-test revision `a18703062`, I ran the installed-style launcher with Cairn Python 3.13.13 against an unpacked Git archive. The current `--recommend` command took 36 seconds and returned 53 folder leads. None of the 53 first-ranked results named a known helper. The `--release` command also took 36 seconds. Its 1,000,000 sampled comparisons emitted none of the four known pairs. These figures count retrieval and command time. They do not measure how many source pairs a reviewer could verify in three minutes.

The first scratch ranking compared exact Python syntax trees for function bodies. It omitted docstrings, same-file pairs, file copies with identical bytes and bodies below 25 syntax nodes. It sorted the pairs by body size. None of the four known pairs reached the first 34. That limit filled with copies of long test cases. I tried another ranking after seeing that result. It skips test entry points, groups exact pairs by the two source files, ranks the groups by number of matching functions then amount of code, and takes one pair per group before taking a second. It surfaced `_make_pre_split` at position five. The later extraction at `274e4da23` confirms that both copies could use `tests/_upgrade_fixture.py`, with the existing upgrade tests checking both callers. The new ranking was tried after reading the first results, so that case does not establish a fresh gain.

I froze a production-code sample before rerunning either ranking. Use `8bacfe03f`, the parent of `066e47deb`, as the candidate and the v0.10.0 tag as the changed-path baseline. Each of three earlier implementations switched to `dev/tools/_session/contained.py::path_has_link` in that commit. The three are `dev/tools/_intent/shared.py::_has_link_or_reparse`, `dev/tools/_session/interpreter.py::_path_has_link_or_reparse`, and `dev/tools/_session/contained.py::_has_symlink_component`. Keep both scratch rankings fixed for this comparison. The same-file case helps show what the cross-file ranking cannot find. Count actionable pairs only after reading their source and locating their preserving checks.

## Production replay -- Codex (Implementation) -- 2026-12-13

I ran `--recommend` and `--release` with Cairn Python 3.13.13 on an unpacked archive of `8bacfe03f`. The commands completed in 26 and 34 seconds respectively. Neither command returned a known production pair among its first 34 leads. Both scratch rankings also missed all three. Their top results repeated several pairings across the local and shipped source copies.

I spent 12 seconds on an initial same-name lookup for the first 34 folder leads. It yielded no confirmed pair, and it could miss candidate functions with different names. The scratch rankings supplied `_tracked_index_paths` in Link Check and Snippet Sync at positions ten and seven. I read both functions and confirmed that `git_read.py` could own the existing bounded Git index read and parse. The existing `tests/test_doc_drift_tools.py` check on both commands would preserve their common refusal. The existing `--release` report's first pair points to the same cleanup through the two `tracked_markdown` callers. I counted this as one opportunity across all three reports that supplied either pair. As a negative example, I compared the Windows reader pair from `--release`. Code Map and Link Check apply separate size limits, so the score cannot establish that the two readers can share their caller policy.

These runs establish retrieval on two fixed source revisions and one verified production opportunity outside the frozen cases. I did not complete a three-minute source review for each mode. There is no measured improvement over the existing pair report, and the old and proposed rankings all missed the frozen production cases. Keep Sweep F in place while comparing approaches on a broader set of real production reuse opportunities and timing the source inspection. No tool or release rule changed in this replay.

## One sweep using the existing command -- Codex (Implementation) -- 2026-12-13

The Maintainer asked for one release sweep whose job is to identify opportunities to share code. I tried the existing `--changed` command against the two prior snapshots. The selectors were the already identified changed files for each sample. This checks the workflow after a reviewer narrows a real area of change.

- At `a18703062`, `--changed=tests/unit/test_upgrade_layout_and_modules.py` returned the expected counterpart first for `_put`, `_write_lock`, and `_make_pre_split`. It missed `_prepare_new_core_upgrade`. The previous folder and whole-tree reports surfaced none of the four. The extraction in `274e4da23` confirms `tests/_upgrade_fixture.py` could own those fixtures. The existing upgrade tests preserve their callers. The command took 9 seconds with Cairn Python 3.13.13 and reported unsampled pairs.
- At `8bacfe03f`, I supplied `dev/tools/_intent/shared.py`, `dev/tools/_session/interpreter.py` and `dev/tools/_session/contained.py`. The report showed `path_has_link` as a neighbor of `_has_link_or_reparse` and `_path_has_link_or_reparse`. It missed `_has_symlink_component`. The earlier reports found none of these pairs. The consolidation in `066e47deb` confirms the shared home and shows the interpreter and intent checks. The command took 30 seconds with Cairn Python 3.13.13 and evaluated all 324,285 comparisons in this selection. The two runs establish useful leads in two families for a reviewer who starts from a few changed files. I did not time a review of the full release diff.
- I used the bounded Git reader on two disposable commits, then invoked a fresh installed CLI with each current name as a literal argument. The comparison left out a deletion and selected `new name.py` and `-added.py`. The installed report found the existing comparison function. A missing name and a parent-traversal name returned incomplete results. A Python file with no functions returned a complete empty result. The check used Cairn Python 3.13.13 on macOS. Earlier Code Map CLI and native checks are in the archived package plan.

Sweep F now starts from changed code and uses the existing focused report as its sole Code Map command. The reviewer still verifies behavior through the source.

## Code review -- GPT-6.1 Terra (Reviewer, medium tier) -- 2026-12-13

**Finding — The comparison does not establish the accepted reading budget.** The accepted proposal asks for a comparison under the same reading budget as the current sweep. The production replay above says the author did not complete a three-minute source review for each mode; the later focused-command replay records command times and known matches, but not the time spent locating and reading both functions and callers for each mode. Its selectors were also chosen after the relevant families were already identified. The results establish that the command can surface useful pairs, but not the required comparison of reviewer effort. Complete and record a same-budget source inspection for the existing and focused reports, including locating both functions, or obtain the Maintainer's explicit allowance for this scope delta.

**Finding — The Git-to-report handoff is not specified.** The plan response to Security Review commits to pinned revisions, a bounded NUL-delimited changed-name read, literal arguments and visible failure. `dev/release/RELEASE_PROCESS.md` Sweep F asks for literal arguments and current paths, but does not specify the bounded reader, NUL-delimited names, or what to record if reading the comparison fails. A whitespace or newline filename can be misidentified before it reaches the CLI, and a failed or truncated comparison can be mistaken for a complete source review. Specify the bounded Git read and literal transport, and record an incomplete comparison before continuing the source review when the read fails or exceeds its limit. The existing `dev/tools/git_read.py::run_git` provides bounded output; `dev/tools/_code_map/cli.py::_changed_paths` validates only after argument parsing.

I reviewed commit `f97b430ff`, the accepted proposal, Sweep F, the Code Map CLI, scan and pair ranking, and the reported replay and disposable CLI checks. I repeated the plan review's search for recommendation and pair machinery and searched `dev/tools` for reuse and recommendation code; `recommendations` and `neighbors` were positive controls. The implementation reports passing claim, link and snippet checks and eight pre-existing neutrality findings; I did not rerun those checks, the historical replays, or a full graph. The evidence reports useful leads in two previously identified families, not the recall or reading cost of a full release sweep.

**Foundations:**

1. **What already exists?** `--changed` names both sides and accounts for comparison sampling; the bounded Git reader already supplies a controlled read.
2. **Is the arc complete?** The procedure preserves source review and advisory findings, but the comparison and handoff gaps above remain.
3. **Is there a simpler change?** Keep the existing focused command and reader; record the missing comparison and specify their handoff without adding another ranking tool.

## Response and closeout -- Codex (Implementation) -- 2026-12-13

- **Reading effort.** I inspected the same intent and session changes at `8bacfe03f`, using the three-minute and 34-lead limits for both reports. The folder report had two first-ranked leads for those areas. I searched the folders for callers and possible copies and read the suggested functions. In 10 seconds I found that the hook already calls `_precommit_hook_block` and that the `read_log` lead deals with reading intent records. I recorded zero consolidations from those leads. For the focused report I skimmed the neighbor rows for the four link-checking functions, then read the two named pairs that suggested `path_has_link`. In 11 seconds I found one consolidation, as the two callers could share the walk while preserving their error handling. I checked the interpreter and intent tests named by the later change at `066e47deb`. These timings cover source inspection of this known area. I already knew the case locations and did not measure the time to choose those files in a full release review.
- **Paths and incomplete comparisons.** Sweep F now names the bounded Git reader and NUL delimiters for scripted collection, the literal argument handoff, and how to report a failed or incomplete comparison. It explicitly includes unchanged files in the search for a counterpart. The installed probe demonstrated that a newly added file found a match in unchanged `existing.py`, as well as the argument and refusal cases above.

## Plan costs

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

Agent turnaround sums the observed dispatches and shows their count. Timing uses the requested model. Meter usage comes from separate observations.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | gpt-6.2-sol | high | 8 | 178848.4 | none | unknown | none |
| review-response | gpt-6.2-sol | high | 7 | 167604.4 | none | unknown | none |
| implementation-review | gpt-6.2-sol | high | 9 | 215159.6 | none | unknown | none |
| code-review | gpt-6.1-terra | medium | 8 | 31312.4 | none | unknown | none |
| implement-sweep | gpt-6.2-sol | high | 18 | 447281.6 | none | unknown | none |
| evaluation | gpt-6.2-sol | high | 39 | 980048.6 | none | unknown | none |
| plan-response | gpt-6.2-sol | high | 5 | 510504.6 | none | unknown | none |
| plan-security-review | gpt-6.2-sol | high | 21 | 256720 | none | unknown | none |
| plan-review | gpt-6.2-sol | high | 26 | 3346512 | none | 334.188 s (1 run) | none |
| plan | gpt-6.2-sol | high | 9 | 848485.6 | none | unknown | none |
| plan-review | gpt-6.1-terra | medium | 16 | 83551 | none | 334.142 s (1 run) | none |
| implementation-review | gpt-6.1-terra | medium | 5 | 44207 | none | unknown | none |

Commits: 9 before the archive commit (changed the plan or name it).
