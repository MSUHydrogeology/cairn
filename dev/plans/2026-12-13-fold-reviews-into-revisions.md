# Plan: Fold each review into the revision that answers it

**Source proposal**: dev/proposals/archive/2026-12-13-claude-fold-reviews-into-revisions.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-13
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md)

## Build summary

Proposals, plans and strategy notes follow one editing rule: a review is its own commit, the revision that answers it removes it and records its commit on a `**Reviews**:` header line with one outcome line per finding, and the board reads that line.

## What exists

Line numbers are at `f12eb165e`.

- **Three rules today.** `dev/agent_collaboration.md` "Strategies" (line 39) folds reviews in; "Proposals" (line 43) appends everything below the summary; "Plans" (line 49) revises in place; "Review and revise" (line 63) calls a review a section "appended to the artifact". The shipped twin `templates/core/dev/agent_collaboration.md` has the same lines at 152 and 172. `AGENTS.md` line 21 and `templates/core/AGENTS.md` line 41 name the reviewer's appended review.
- **Doctrine.** A search for `append|never edited|## Response` finds the old rule in `docs/methodology/lifecycle.md` (lines 10, 32, 81 to 89, 119, 177 to 202, 303, 340, 367), `lifecycle-contract.md` (the proposal table at 99 to 100, the "Append-only" bullet at 115, the plan table at 154, line 159), `dual-review.md` (149 to 166, 251 to 259, 297), `proposals.md` (30, 51 to 53, 86 to 99, 305, 544) and `plans.md` (110, 160, 307 to 313, 653 to 660, 713, 736, 851). `rationale.md` line 413 and `docs/vision.md` lines 33 and 72 describe the lifecycle as append-only.
- **Templates and examples.** `dev/proposals/_template.md` has a `## Response` section (line 194) and says "Everything below is appended" (line 65); `dev/plans/_template.md` shows review sections but no Response; `dev/strategy/_template.md` and `dev/strategy/README.md` explain the two opposite disciplines. Each has a `templates/core/` twin that differs by install slots. Both `_example.md` files carry a Review and a Response and are byte-equal to their twins.
- **Descriptive pages.** `docs/quickstart.md` (lines 341, 386 to 393), `docs/getting-started.md` line 50, `docs/glossary.md` "Append-only" and "Inline-revised", `dev/modules/onboarding/dev-tour.md` with `templates/onboarding/dev-tour.md` (lines 27 to 30), `templates/optional/CONTRIBUTING.md` (lines 38, 59), and the claim-marker carve-out in `dev/modules/claim-check.md` with its twin (line 234).
- **The board.** `dev/tools/board.py`, byte-equal to `templates/skills/_lib/board.py`, counts review sections only: `_next_review_state` (line 196) by stage and `_proposal_reviewed` (line 218) for `Review --` headings. It runs no Git. So `--next` already stops on this plan: its source proposal is folded and has no `Review --` section. `archive.py` loads `git_read.py` beside it with `_sibling` (line 29), and `git_read.run_git` allows `log`.
- **Lock rows.** `dev/.cairn/cairn-lock.yml` holds a hash for each installed copy, such as `dev/agent_collaboration.md` (line 140) and the three `_template.md` files.
- **Active documents.** Proposals: `2026-11-05-codex-budgeted-unattended-work.md` (Review, Security Review, Response, Decision; no claim). Plans: the two plugin-boundary plans, each with a review and a Response; plan 2's file is claimed by its implementer. Strategy notes: ten, none holding a review section.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `board._review_entries(text, root, path)` | New private helper. Parse the `**Reviews**:` line into (stage, tier) pairs, keeping only entries whose commit is in `git log --follow --format=%H` of that file; stop on an entry it cannot parse. New, because nothing reads the line. |
| `board._git_read()` | New private loader for `git_read.py` beside the board through `tool_startup.load_source`, as `_session/shared.py` does. A copy of four lines, because `_session/` is a protected surface and the board does not load it. |
| `_next_review_state`, `_proposal_reviewed` | Extended with `root` and `path`; each adds the header entries to the sections it counts. |

## The work

1. **The board.** In `board.py`, the entry grammar is `<stage> <tier> <commit> (<reviewer>, <date>)` separated by semicolons, with stage `proposal`, `plan` or `code` and tier `usual` or `security`. Header entries and remaining review sections are counted together, so a review counted both ways still stops as "duplicate review authority". A `proposal security` entry alone does not count as the proposal's review, as a Security Review section alone does not today. An entry whose commit is missing (a shallow clone) or did not change the file counts as no review, and `--next` stops as it does for any missing evidence. Copy the file to `templates/skills/_lib/board.py`.
2. **The rules.** Rewrite the four `agent_collaboration.md` sections into one rule: the reviewer appends and commits its review; the author's revision removes it, edits each fix into the text, adds the header entry and one outcome line per finding under `## Review outcomes`, and never edits those lines later; Decisions, `Maintainer addition` and `Plan change` sections keep appending, because they hold the Maintainer's words; a review that needs no revision stays in the file; a strategy note gains only the header line. State that removing a committed review whose ID is recorded is not authoring a review. "Write a review in the form its template gives" stays; the examples now show a folded document. Make the same edits in the shipped twin, and add "folded into the next revision" to `AGENTS.md` line 21 and its twin.
3. **The doctrine.** Edit each passage listed under "What exists" in `docs/methodology/` to the one rule. `lifecycle.md` stops calling the deliberation append-only, keeps the 367 harm as the reason, and says the goalposts protection rests on git history, as it already does for operative text. `lifecycle-contract.md` replaces the Response row and the "Append-only" bullet. `dual-review.md`, `lifecycle.md` and `plans.md` say a plan-stage Security Review is met by its `plan security` entry. The claim-marker carve-out stays and applies to a review section still in the file. State that squash merges are ruled out for these files. Archives are not rewritten.
4. **Templates and examples.** The proposal template loses `## Response` and gains the `**Reviews**:` line and `## Review outcomes`; the plan template gains both; the strategy template and README describe the one rule and drop the "same word, opposite handling" warning. Rewrite both `_example.md` files to the folded form, with header entries naming the commits that added their reviews. Update every twin.
5. **Descriptive pages.** Reword the pages listed under "What exists" and `rationale.md` and `vision.md` to describe the folded form.
6. **Records.** Refresh the lock rows of every edited installed file. Add a `CHANGELOG.md` line at this plan's archive: adopters' documents change form and the board reads the new line.
7. **Conversion.** After item 1 lands, convert the Codex proposal: header entries for its Review and Security Review from the commits that added them, outcome lines from its Response, the Decision untouched. Convert each plugin-boundary plan still active when this step runs, with its implementer's agreement or after its claim is released. Run `board.py --next` before and after each conversion and record both.

Doctrine surface: `docs/methodology/` (governing), the `dev/` rules and templates (deliberation layer), and the descriptive pages in `docs/`.

## Scope check

The proposal's scope, with one reading for the reviewer to check. The ten strategy notes already have the folded form and hold no review section. Their past reviews were removed without recorded commits, and rebuilding entries from commit subjects would guess at who reviewed. They gain the line at their next review. No outcome is lost: no strategy note is left carrying an appended review.

## Shown working

- **The board.** `tests/test_board.py` gains one parametrized test over a folded and an unfolded document per stage, including a heavy plan whose security review is a `plan security` entry, and one test where an entry names a missing commit or a commit that did not touch the file and counts as no review. An unparseable entry stops `--next`.
- **Conversion.** `board.py --next` names the same move for each converted document before and after.
- **The twins.** `board.py` is byte-equal to its shipped copy; each other twin carries the same edit.
- **Prose and selection.** Run `claim_check.py`, `tests/check_cairn.py` and `link_check.py` on the changed prose, and `test_graph.py select BASE HEAD` for the tests the edits make stale. If that names more than 10 files, show the list, host and count and get the Maintainer's approval first.
- **Search.** Re-run the doctrine search; the hits that remain describe Decisions, `Plan change` sections, archives or append-only logs such as the intent log.

## Plan review -- Agent (independent Reviewer) -- 2026-12-13

**Finding 1:** The plan misses test fixtures that use the old form. `tests/unit/test_install_components.py` (lines 155 to 156) builds a `## Review` and `## Response` pair, `tests/release/test_quickstart_sequence.py` (line 331) and `tests/test_reference_scripts.py` (line 250) carry appended reviews, and the generators `tests/gen_legacy_passes.py` and `tests/gen_legacy_code_review_passes.py` match on these headings. Item 4 edits the templates these may read, and none of the five appears in "What exists" or "Shown working". The selection step may catch them, but the plan should name them and say which keep the old form on purpose.

**Finding 2:** The board check proves less than the plan implies. It accepts any commit that touched the file, not one that added a review section. A header entry is also written by the author whose work is under review. State that this check is advisory evidence, or have the board confirm the cited commit added a `Review --` heading. Say too that an amended, rebased or squashed review commit leaves its entry unverifiable, and what the author does then. Say whether entries hold full or short hashes, since `%H` yields full ones.

**Finding 3:** Item 1 leaves a seam. `_required_reviews` (line 436 and 481) reads the `**Plan review**:` header field for the tier. The new `**Reviews**:` line differs by one letter and sits beside it. Name the parsing rule that keeps the two apart, and the tolerated old `**Review**:` line from `_proposal_reviewed`.

**Finding 4:** Item 7 converts the plugin-boundary plans "after its claim is released", yet the board stops on them until then. Say whether `--next` is expected to stay stopped for that plan, and who converts it.

I read the plan against `board.py`, `git_read.py` (`log` is allowed), `agent_collaboration.md` and the plan template. `board.py` and its twin are byte-equal. I ran no test or selection.

**Foundations:**

1. **What already exists?** `git_read.run_git` and the `_session/shared.py` loader cover the plan's Git read. The copied four-line loader is justified.
2. **Is the arc complete?** No: the test fixtures in Finding 1, and the claim-check and check_cairn files were not searched for the old headings.
3. **Is there a simpler set of changes, including fewer tests?** The two board tests are enough; add no whole-file guards.
