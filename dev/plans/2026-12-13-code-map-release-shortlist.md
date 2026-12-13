# Plan: Evaluate a Code Map shortlist for the release sweep

**Source proposal**: dev/proposals/archive/2026-12-12-codex-architecture-tool-and-release-sweep.md
**Status**: implementing
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-13
**Proposal costs**: omit
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Build summary

Give a release reviewer a short list of changed functions and possible shared helpers when it yields more actionable leads at the same review effort.

## What exists

The release sweep runs `code_map.py --recommend` and reads one lead per folder. A folder result tallies the possible shared helper and drops the identity of each function that might use it. Code Map already builds those pairs when it ranks individual functions. Its legacy `--release` also outputs function pairs through a bounded whole-tree comparison. Keep that command as a comparison during evaluation. [Current release sweep](../release/RELEASE_PROCESS.md) · [Code Map analysis](../tools/_code_map/analysis.py) · [Code Map guide](../../docs/code-map.md)

On revision `35abd704e`, none of the seven known helpers appeared among the 34 folder leads. Prior scratch tests of word and structure rankings also found no known pair in 34 leads. I repeated the scratch calculation with a narrower focus based on function definitions changed since v0.10.0. That left 3,222 candidate pairs and only five eligible focal functions in each of the two old sets. None of four rankings recovered a known pair from the original set within 34 leads. One of the five eligible extra cases appeared under the strongest relative word match combined with structure. These were the previously inspected cases. They cannot establish the quality of a new ranking.

**Planned symbols.** The first step is a disposable replay. If the measured change ships, extend the existing `code_map.main` and package analysis entry. Record the final scoring rule and any new helper here before implementing it.

| Symbol | Job |
|---|---|
| `code_map.main` | Allow `--recommend` with the existing `--changed PATH` arguments to request a focused shortlist. Keep existing input checks, modes, and limits. |
| `_code_map.analysis.recommendations` | Use the existing analysis to return bounded pairs for the named source files when focus is requested. Name both functions and give the reason for the pairing. |

## The work

1. **Freeze a fresh evaluation set.** Choose historical reuse opportunities whose accepted project changes show both old definitions. Record the earlier source revision and exact locations. Keep these cases out of ranking development. Compare both reports on the same checkout with up to three minutes and 34 leads per mode. The time includes finding the potential copy for a folder lead and reading both source functions. Record actual effort and known matches. Count a lead as actionable only when the reviewer can identify both functions, a shared home, and an existing check that would preserve the relevant behavior.
2. **Test the smallest useful report in scratch.** Keep the source function when Code Map builds a possible pair. Start candidates from code changed since the last architecture assessment and search the scanned project for existing shared helpers. Use existing bounded Git and Code Map analysis functions. Try a limited set of candidate rankings using shared words, code structure, and a preference for distinct suggestions. Show both function locations and the evidence for the pairing. Compare against the current sweep and the existing pair output before choosing a new interface.
3. **Only ship a verified improvement.** If the fresh comparison shows more confirmed actionable leads at equal effort, wire the shortlist through the existing launcher and its package. Pin the prior assessment and candidate commits, and scan the candidate checkout. Read current changed names through the bounded Git reader as NUL-delimited bytes. Exclude deletions and use the new name for a rename. Pass one literal `--changed=PATH` argument per name without a shell. Match the selectors through the existing contained walk. A failed comparison, excessive selection, or incomplete scan is recorded as incomplete and prompts the existing review of changed code. A completed comparison and scan may return a valid empty shortlist. Keep display escaping and the advisory use of leads. If the candidate fails, record what it missed and continue the remaining evaluation work.

## Scope check

The accepted proposal is the v0.11.1 Step 22 item at `6d51b703d`. The package plan owns the in-place refactor and its proposal costs. This plan owns shortlist quality and the conditional sweep change. The advisory result stays a prompt to read code and use the normal proposal process. The separate shared language-reader work owns any test graph integration.

## Shown working

- Save the exact inputs and outputs of the disposable replay, the number of pairs each reviewer reads, and the matched helpers and actionable findings for each mode. Compare with the same ranking version and commit. Include one candidate that looks similar but is not safe to consolidate until someone reads both functions' promises.
- If a candidate earns inclusion, exercise the installed CLI with a deletion, a rename, whitespace and leading-hyphen names, and a path outside its scan root. Compare a complete empty result with a failed or interrupted selection. Compare source and template copies, existing outline and Code Map security checks on the committed implementation, and how the release agent reads the result. Use Cairn Python and the standing prose gates. Request separate approval for any new permanent test.
- Record the comparison and disposition in the plan. Neither a faster run nor an increase in uninspected suggestions establishes a quality gain.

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
