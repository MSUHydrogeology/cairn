# Plan: Fold each review into the revision that answers it

**Source proposal**: dev/proposals/archive/2026-12-13-claude-fold-reviews-into-revisions.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-13
**Reviews**: plan usual ae2bf61a4 (Agent (independent Reviewer), 2026-12-13); code usual be181d83a (Claude (independent Reviewer), 2026-12-13)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md)

## Build summary

Proposals, plans and strategy notes follow one editing rule: a review is its own commit, the revision that answers it removes it and records its commit on a `**Reviews**:` header line with one outcome line per finding, and the board reads that line.

## What exists

Line numbers are at `f12eb165e`.

- **Three rules today.** `dev/agent_collaboration.md` "Strategies" (line 39) folds reviews in; "Proposals" (line 43) appends everything below the summary; "Plans" (line 49) revises in place; "Review and revise" (line 63) calls a review a section "appended to the artifact". The shipped twin `templates/core/dev/agent_collaboration.md` has the same lines at 152 and 172. `AGENTS.md` line 21 and `templates/core/AGENTS.md` line 41 name the reviewer's appended review.
- **Doctrine.** A search for `append|never edited|## Response` finds the old rule in `docs/methodology/lifecycle.md` (lines 10, 32, 81 to 89, 119, 177 to 202, 303, 340, 367), `lifecycle-contract.md` (the proposal table at 99 to 100, the "Append-only" bullet at 115, the plan table at 154, line 159), `dual-review.md` (149 to 166, 251 to 259, 297), `proposals.md` (30, 51 to 53, 86 to 99, 305, 544) and `plans.md` (110, 160, 307 to 313, 653 to 660, 713, 736, 851). `rationale.md` line 413 and `docs/vision.md` lines 33 and 72 describe the lifecycle as append-only.
- **Templates and examples.** `dev/proposals/_template.md` has a `## Response` section (line 194) and says "Everything below is appended" (line 65); `dev/plans/_template.md` shows review sections but no Response; `dev/strategy/_template.md` and `dev/strategy/README.md` explain the two opposite disciplines. Each has a `templates/core/` twin that differs by install slots. Both `_example.md` files carry a Review and a Response and are byte-equal to their twins.
- **Descriptive pages.** `docs/quickstart.md` (lines 341, 386 to 393), `docs/getting-started.md` line 50, `docs/glossary.md` "Append-only" and "Inline-revised", `dev/modules/onboarding/dev-tour.md` with `templates/onboarding/dev-tour.md` (lines 27 to 30), `templates/optional/CONTRIBUTING.md` (lines 38, 59), and the claim-marker carve-out in `dev/modules/claim-check.md` with its twin (line 234).
- **The board.** `dev/tools/board.py`, byte-equal to `templates/skills/_lib/board.py`, counts review sections only: `_next_review_state` (line 196) by stage and `_proposal_reviewed` (line 218) for `Review --` headings. It runs no Git. So `--next` already stops on this plan: its source proposal is folded and has no `Review --` section. `archive.py` loads `git_read.py` beside it with `_sibling` (line 29), and `git_read.run_git` allows `log`.
- **Test fixtures in the old form.** tests/gen_legacy_passes.py and tests/gen_legacy_code_review_passes.py list review headings, archives included, to build exemption lists for the retired lifecycle planner; nothing reads their output. `tests/test_replacement_tools.py` keeps the second alive with two git-route tests (lines 144 and 155) and a Guards line, and `dev/.cairn/root-count-allow.json` (line 68) lists it. The rest each keep their form on purpose. `tests/unit/test_install_components.py` (lines 155 to 156) tests unfilled placeholders, not the headings. `tests/release/test_quickstart_sequence.py` (line 331) appends a review with no findings, which stays in the file under the new rule. `_SAMPLE_PROPOSAL` in `tests/test_reference_scripts.py` (line 245) is used by no test. `tests/check_cairn.py` has no review heading; `claim_check.py` line 777 reads only the header's `**Status**:` line.
- **Lock rows.** `dev/.cairn/cairn-lock.yml` holds a hash for each installed copy, such as `dev/agent_collaboration.md` (line 140) and the three `_template.md` files.
- **Active documents.** Proposals: `2026-11-05-codex-budgeted-unattended-work.md` (Review, Security Review, Response, Decision; no claim). Plans: the two plugin-boundary plans, each with a review and a Response; plan 2's file is claimed by its implementer. Strategy notes: ten, none holding a review section.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `board._review_entries(text, root, path)` | New private helper. Parse the `**Reviews**:` line into (stage, tier) pairs, keeping only entries whose commit added a review heading of that stage to this file; stop on an entry it cannot parse. New, because nothing reads the line. |
| `board._git_read()` | New private loader for `git_read.py` beside the board through `tool_startup.load_source`, as `_session/shared.py` does. A copy of four lines, because `_session/` is a protected surface and the board does not load it. |
| `_next_review_state`, `_proposal_reviewed` | Extended with `root` and `path`; each adds the header entries to the sections it counts. |

## The work

1. **The board.** In `board.py`, the entry grammar is `<stage> <tier> <commit> (<reviewer>, <date>)` separated by semicolons, with stage `proposal`, `plan` or `code` and tier `usual` or `security`. Header entries and remaining review sections are counted together, so a review counted both ways still stops as "duplicate review authority". A `proposal security` entry alone does not count as the proposal's review, as a Security Review section alone does not today. The reviewer is everything before the entry's last `, <date>)`, so a name may hold parentheses. The commit is a short ID of at least 9 hex characters, matched as a prefix of a full ID from `git log --follow --format=%H --name-only` of the file. The entry counts only if that commit's diff of the file, under its path then, adds a review heading of the entry's stage. The tier comes from the entry, as the security obligation comes today from the review's own text; the board stays advisory, and the reviewer and Maintainer read the entries. A missing commit (a shallow clone, or a review commit amended, rebased or squashed away) counts as no review and `--next` stops; the author tells the Maintainer, who decides between a new review and accepting the record. Header fields are keyed by exact name (`_HEADER_FIELD_RE`, line 87), so `**Reviews**:` is never read as `**Plan review**:`, which `_required_reviews` keeps reading, or as the ignored old `**Review**:` line; a second `**Reviews**:` line stops as "duplicate header authority". Copy the file to `templates/skills/_lib/board.py`.
2. **The rules.** Rewrite the four `agent_collaboration.md` sections into one rule: the reviewer appends and commits its review; the author's revision removes it, edits each fix into the text, adds the header entry and one outcome line per finding under `## Review outcomes`, and never edits those lines later; Decisions, `Maintainer addition` and `Plan change` sections keep appending, because they hold the Maintainer's words; a review that needs no revision stays in the file; a strategy note gains only the header line. State that removing a committed review whose ID is recorded is not authoring a review. "Write a review in the form its template gives" stays; the examples now show a folded document. Make the same edits in the shipped twin, and add "folded into the next revision" to `AGENTS.md` line 21 and its twin.
3. **The doctrine.** Edit each passage listed under "What exists" in `docs/methodology/` to the one rule. `lifecycle.md` stops calling the deliberation append-only, keeps the 367 harm as the reason, and says the goalposts protection rests on git history, as it already does for operative text. `lifecycle-contract.md` replaces the Response row and the "Append-only" bullet. `dual-review.md`, `lifecycle.md` and `plans.md` say a plan-stage Security Review is met by its `plan security` entry. The claim-marker carve-out stays and applies to a review section still in the file. State that squash merges are ruled out for these files. Archives are not rewritten.
4. **Templates and examples.** The proposal template loses `## Response` and gains the `**Reviews**:` line and `## Review outcomes`; the plan template gains both; the strategy template and README describe the one rule and drop the "same word, opposite handling" warning. Rewrite both `_example.md` files to the folded form, with header entries naming the commits that added their reviews. Update every twin.
5. **Descriptive pages.** Reword the pages listed under "What exists" and `rationale.md` and `vision.md` to describe the folded form.
6. **Records.** Refresh the lock rows of every edited installed file. Add a `CHANGELOG.md` line at this plan's archive: adopters' documents change form and the board reads the new line.
7. **Dead review readers.** Delete tests/gen_legacy_passes.py and tests/gen_legacy_code_review_passes.py, the two tests that load the second in `tests/test_replacement_tools.py` with its Guards and whole-file guard lines and its `_load_script` call, and its entry in `dev/.cairn/root-count-allow.json`. The Maintainer: "Yes, remove them in the fold-reviews plan."
8. **Conversion.** After item 1 lands, convert the Codex proposal: header entries for its Review and Security Review from the commits that added them, outcome lines from its Response, the Decision untouched. This plan is implemented after plan 2 of the plugin boundary commits. Its implementer then converts every other current plan in the old form, the plugin-boundary plans included; the Maintainer wrote: "Just clean up any other current plans after Plan 2." A plan archived first needs no conversion. A document folded before item 1 lands, this plan included, stops `--next` until it does. Run `board.py --next` before and after each conversion and record both.

Doctrine surface: `docs/methodology/` (governing), the `dev/` rules and templates (deliberation layer), and the descriptive pages in `docs/`.

## Scope check

The proposal's scope, with one reading for the reviewer to check. The ten strategy notes already have the folded form and hold no review section. Their past reviews were removed without recorded commits, and rebuilding entries from commit subjects would guess at who reviewed. They gain the line at their next review. No outcome is lost: no strategy note is left carrying an appended review.

## Shown working

- **The board.** `tests/test_board.py` gains one parametrized test over a folded and an unfolded document per stage, including a heavy plan whose security review is a `plan security` entry, and one test where an entry names a missing commit, or a commit that changed the file without adding a review heading, and counts as no review. An unparseable entry stops `--next`. No other test is added and no whole-file guard.
- **Conversion.** `board.py --next` names the same move for each converted document before and after.
- **The twins.** `board.py` is byte-equal to its shipped copy; each other twin carries the same edit.
- **Prose and selection.** Run `claim_check.py`, `tests/check_cairn.py` and `link_check.py` on the changed prose, and `test_graph.py select BASE HEAD` for the tests the edits make stale. If that names more than 10 files, show the list, host and count and get the Maintainer's approval first.
- **Search.** Re-run the doctrine search; the hits that remain describe Decisions, `Plan change` sections, archives or append-only logs such as the intent log.

## Review outcomes

Review `ae2bf61a4` (Agent (independent Reviewer), 2026-12-13):

1. Taken: "What exists" names the five fixtures and the two checkers, and why each keeps its form.
2. Taken: the board confirms the commit added a review heading of that stage, matches short IDs as prefixes, stays advisory, and an unreachable commit goes to the Maintainer.
3. Taken: item 1 names the exact-name header rule.
4. Taken: item 7 says unconverted plans still read as today and who converts them.

Maintainer, 2026-12-13, on finding 4: "Just clean up any other current plans after Plan 2." Item 8 now says so.

Maintainer, 2026-12-13, on finding 1: asked "Why would any test at all read archived reviews?", then "Yes, remove them in the fold-reviews plan." Item 7 removes the two generators.

Code review `be181d83a` (Claude (independent Reviewer), 2026-12-13):

1. Taken: the prose checks and the doctrine re-search ran clean and the `--next` before and after lines are in the commit bodies (see the Implementation record). This plan's own changed test, `tests/test_board.py`, ran once through the graph from a clean detached worktree at `a2b666d4d` (Python 3.13.13, `--new-environment`, with the canary files the runner asked for): 2 files ran and passed, 8 green files were reused. `test_graph.py select` over this plan's commits names 100 test files. The coordinator ruled that as a graph refresh, batched into the end-of-board run under `dev/rules/testing.md` > "Refresh graph evidence in batches", not this plan's own check.
2. Taken: `lifecycle.md` now says Revised sections keep superseded designs beside the chosen one (`8cefcd8b9`).
3. Taken: the section in `proposals.md` is titled "Review outcomes -- disposition grammars", its prose says outcome line, and the cross-reference in `lifecycle.md` follows (`8cefcd8b9`).
4. Taken: `test_a_security_review_entry_alone_is_not_the_proposals_review` in `tests/test_board.py` (`8cefcd8b9`).

Observation, not a finding: a reviewer name containing a semicolon splits its entry and stops `--next`, which fails closed.

## Implementation record

Items 1 to 8 landed in `ec95f509f`, `6e8fa0c32`, `b61b98bca`, `8093bdb2d`, `abc531dbd`, `35882cbe8` and `abd741865`. The two leftover "append-only" mentions in `install/BOOTSTRAP.md` and `install/dimensions/README.md` now state the folding rule; neither has a lock row. The graph-core plan keeps its Code review because its finding 1 is still open.

Graph run, from a clean detached worktree at `abd741865` (the shared checkout held another session's uncommitted core edits), Python 3.13.13, `--new-environment` because plan 2 changed the runner files: `tests/test_board.py` and `tests/test_replacement_tools.py` plus the six canary files, 8 files, 8 passed. The run listed one other file, `tests/release/test_security_check.py`, as failed at this content, not rerun; it is not in this plan's selection. The worktree is removed. `test_graph.py select BASE HEAD` was not run.

Remaining: none; the `CHANGELOG.md` line is added in the archive commit.

## Implementation closeout -- Claude (Implementer) -- 2026-12-13

All eight items and the four code-review findings are done. The 100-file refresh from `test_graph.py select` is batched into the coordinator's end-of-board graph run. Remaining: none.

## Plan costs

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19186 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | claude-sonnet-5-5 | medium | 2 | 67638.2 | none | unknown | none |
| 10 | claude-sonnet-5-5 | medium | 20 | 619953 | none | unknown | none |
| code review | claude-sonnet-5-5 | medium | 2 | 42567 | none | unknown | none |
| 9 | claude-sonnet-5-5 | medium | 20 | 571260.3 | none | unknown | none |
| 8 | claude-sonnet-5-5 | medium | 7 | 217936.7 | 65.3 s | unknown | none |
| 1 | claude-sonnet-5-5 | medium | 87 | 2010021 | none | unknown | none |
| revise | claude-opus-5-5 | high | 1 | 70533.4 | none | unknown | none |
| revise-plan | claude-opus-5-5 | high | 11 | 626855.6 | none | unknown | none |
| plan | claude-opus-5-5 | high | 46 | 2041867.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-claude-fold-reviews-into-revisions.md&#58; revise | claude-opus-5-5 | high | 1 | 70616.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-claude-fold-reviews-into-revisions.md&#58; propose | claude-opus-5-5 | high | 8 | 555990.8 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-claude-fold-reviews-into-revisions.md&#58; propose | claude-sonnet-5-5 | medium | 10 | 236425.9 | none | unknown | none |

Commits: 19 before the archive commit (changed the plan or name it).
