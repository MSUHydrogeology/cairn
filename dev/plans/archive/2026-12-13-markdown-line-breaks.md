# Plan: put each Markdown paragraph on one source line

**Source proposal**: dev/proposals/archive/2026-12-13-codex-markdown-line-breaks.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-13
**Reviews**: plan usual 1fa817fcf (Codex, 2026-12-13); plan security 49b88dbeb (Codex, 2026-12-13); code usual ecbeab17e (Codex, 2026-12-14)
**Rules that apply**: dev/rules/conventions.md, dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/planning-board.md

## Build summary

Join wrapped prose across Cairn and close gaps between sibling list items without changing the words or the structure readers use.

## What exists

The style guide and developer conventions already describe this format. I found no repository formatter for this task. `dev/tools/prose_diff.py` compares sentences and individual list lines. It treats joining an item’s continuation as a change to the item. Use it for context, with an exact check on the edits themselves. The local Cairn interpreter has Markdown It 4.3.0, which maps Markdown blocks to source lines. Use those positions in a disposable script. Keep the original text as the only source of replacement characters except for the joining space.

**Planned symbols.** none

## The work

1. Inventory all tracked Markdown at a named commit using Git. Include hidden folders, root files, templates, installed copies, examples, reference projects, instructions, guides, tests and archives. Record the baseline of the prose gates. Inspect existing slot, onboarding, synchronization and lifecycle readers. Claim the changed paths before writing. Recheck the base bytes, including staged changes. Recompute any paths that other writers finish during this work.
2. In ordinary paragraphs and item text, replace a wrapping newline and its adjacent indentation with one space. Remove only blank lines that separate sibling items in one list. Preserve separate paragraphs within an item. Use exact source slices and check every replacement. Do not regenerate documents. Keep front matter, quotes, decisions, Maintainer additions, plan changes, review outcomes, directives, lifecycle fields, literal blocks, tables, deliberate breaks and parsed task records intact. Preserve promises, slots, tokens, heading text, synchronized regions and the boundaries of examples. Inventory remaining breaks by reason. Fix any unexplained ones.
3. Compare every old and proposed document before writing. Require identical words and punctuation in order and identical Markdown structure, including links, list type, nesting, hard breaks and literal content. Allow a space for a soft break and the change from loose to tight lists between siblings. Check protected lines directly. Exercise the comparison with a changed word and a lost list boundary. Repeat the comparison on the delivered content. Inspect the path diff, then commit only verified edits.
4. Compare installed pairs, including shared template portions. Use `install/scaffold.py upgrade --target . --finalize` with only affected destinations for the local lock. Verify the new hashes with `install/verify_integrity.py --target .`. Check the upgrade experience by installing the old source in a disposable project, changing a wrapped paragraph outside a slot and staging the upgrade from the new source. Verify that either the edit survives or the staged merge exposes both versions for resolution. In a conflict, preserve the edited wording and check the resolved text against it. Document the one-time upgrade cost at closeout.
5. Run the checks below and compare with the baseline. Submit the evidence for the usual code review and fold its findings according to the collaboration guide. Archive, update the release records, and close the Meter step.

## Scope check

Same as the accepted proposal. Doctrine in `AGENTS.md`, developer rules, installer safety guidance, methodology and shipped instructions keep their meaning and authority. This work applies an existing convention to source layout. No changes to how a consumer works, to tests or to rules. The archive record and board status are separate from the formatting diff.

## Shown working

Use the project Python for the temporary comparisons and for `tests/check_cairn.py`, `dev/tools/claim_check.py`, `dev/tools/link_check.py`, `dev/tools/sync_doc_snippets.py --check`, `tests/quality_gate.py --sub neutrality`, `dev/tools/board.py` and installer integrity. Check claims per edited document under the ordinary exclusions. Keep the four known historical links from the cost refresh separate from any new failures. Compare seed task blocks, slot markers, template tokens, lifecycle fields and Markdown promise comments against the baseline. Check that a second pass finds no eligible edits. Use direct evidence for prose and the disposable upgrade. Add no permanent test or runtime dependency.

Keep the 14 files under `dev/.cairn/base/` byte-for-byte as historical records. Check `git diff --exit-code BASE HEAD -- dev/.cairn/base/`. Serialize the scoped lock refresh. Match each changed hash to the committed destination, checking the parsed lock for unrelated edits. Include the architecture record corrected separately in `6336be340` if it needs a hash update.

At handoff run `python -B dev/tools/test_graph.py coverage BASE HEAD` and resolve incomplete comparisons. In the usual code review, read the committed changes to methodology, other guides, case studies and agent instructions outside the shipped release inventory for injected instructions under Rule 7 of `install/SAFETY.md`. Record the paths covered and findings. Leave the separate release read in place.

## Implementation evidence

I inventoried 903 Markdown files at `bb7f4001c`. Formatting commit `ef2aaf5dc` changed 575. It joined 87,268 wraps and removed 735 blank lines between items. The temporary comparison rejected a changed word and a collapsed list. I checked the same word sequence, parser structure and exact expected bytes for every changed document. The second pass proposed no eligible edits. The comparison kept fields and preserved records, quotations, parsed tasks, syntax and directives, intentional breaks, and six breaks around examples in the bootstrap guide. I checked all 14 raw ancestors against Git.

All 9,219 field lines, 225 slot markers, 167 promise comments, 118 installer tokens and 34 seed task matches were unchanged. Of the 43 mapped Markdown pairs, 15 were identical and stayed so. One differed only in whitespace. The other 27 already had local differences. In `9d4bc827e` I compared all 35 changed hashes with the committed destinations. The installer left the changelog alone. All 193 integrity records matched. The separate architecture reference correction in `6336be340` cleared the only baseline claim failure.

With Cairn Python 3.13.13, the 575 individual claim checks passed under ordinary archive exclusions. The local link and prose gates passed on 235 documents. Snippet checks passed on all 903. Neutrality reported zero failures. The board read all six active records. I did not probe external links or run permanent tests.

The disposable solo project installed 192 files from the old source. Staging the formatted source exposed one conflict in an edited paragraph outside the operator slot. Keeping the local wording in the new layout matched the adopter’s original paragraph after folding whitespace. The two template value prompts also appeared in a plan against the old source. The upgrade reported the changed onboarding placeholder and kept the filled text. The source archives lacked Git history for a version distance check. The exercise ended with the resolved staged file. It did not apply an upgrade or measure the burden on other adopters.

The graph coverage comparison from `bb7f4001c` to `9d4bc827e` exited 0. It found no new or incomplete comparison. It reported 290 existing uncovered declarations and 33 existing unresolved guards. The direct checks above cover the proposed change.

## Review outcomes

1. Taken. Shown working includes the coverage comparison requested in the usual review.
2. Taken. Shown working excludes historical upgrade ancestors from editing and checks their bytes.
3. Taken. The code reviewer will check the changed instructions under Rule 7 and record the read.
4. Taken. Shown working binds each refreshed lock hash to committed content and checks the full lock difference.

Code review `ecbeab17e`

1. Taken. Commit `a30a21122` restores the five physical fence lines around the bootstrap commands.
2. Taken. The same commit keeps both archived examples with tabs at their original columns.

## Implementation closeout -- Codex -- 2026-12-14

The final pass joins 87,259 wraps and removes 735 blank lines. It preserves eleven breaks around literal delimiters and four around tabbed examples. I repeated the exact comparison against all 575 delivered documents. Pandoc’s GitHub Markdown reader matched all 2,087 code and raw elements in the three corrected files against the original. The reviewer compared 510 paths outside the templates and read the agent instructions under Rule 7. The review found no injected instruction or change to authority. The release read remains a release duty.

The advisory prose report reached its 120-second limit. Reading verified Git blobs in batches let me inspect its units. One archived proposal exceeded the report’s unit cap. I checked it with the same direct word and Markdown comparison as the rest. The apparent heading and table differences in seven archives were issue numbers and a shell pipe. I checked the lock as structured data separately. No checks required for the formatting remain open.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19202 project replies have no plan assignment.

Agent turnaround sums the observed dispatches and shows their count. Timing uses the requested model. Meter usage comes from separate observations.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | gpt-6.3-astra | frontier | 1 | 66475.2 | none | unknown | none |
| code-revision | gpt-6.3-astra | frontier | 3 | 222808 | none | unknown | none |
| code-review | gpt-6.2-sol | high | 30 | 456180 | none | 241.697 s (1 run) | none |
| code-review | gpt-6.3-astra | frontier | 34 | 2261496 | none | unknown | none |
| verification | gpt-6.3-astra | frontier | 24 | 1464196.8 | none | unknown | none |
| implementation | gpt-6.3-astra | frontier | 29 | 1723947.2 | none | unknown | none |
| implementation | gpt-6.1-terra | medium | 18 | 82008.2 | none | 223.243 s (1 run) | none |
| plan-revision | gpt-6.3-astra | frontier | 2 | 120350.4 | none | unknown | none |
| plan-review | gpt-6.3-astra | frontier | 32 | 1480080 | none | unknown | none |
| plan-review | gpt-6.2-sol | high | 22 | 409060 | none | 160.43 s (1 run) | none |
| plan-review | gpt-6.1-terra | medium | 13 | 61599.2 | none | 60.536 s (1 run) | none |
| plan | gpt-6.3-astra | frontier | 3 | 164553.6 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-codex-markdown-line-breaks.md&#58; decision | gpt-6.3-astra | frontier | 1 | 43920 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-codex-markdown-line-breaks.md&#58; proposal-revision | gpt-6.3-astra | frontier | 4 | 187833.6 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-codex-markdown-line-breaks.md&#58; proposal-review | gpt-6.3-astra | frontier | 14 | 620788.8 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-codex-markdown-line-breaks.md&#58; proposal-review | gpt-6.1-terra | medium | 11 | 66051.6 | none | 68.512 s (1 run) | none |
| dev&#47;proposals&#47;2026-12-13-codex-markdown-line-breaks.md&#58; proposal | gpt-6.3-astra | frontier | 15 | 571254.4 | none | unknown | none |

Commits: 13 before the archive commit (changed the plan or name it).
