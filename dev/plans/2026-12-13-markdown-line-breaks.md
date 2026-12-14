# Plan: put each Markdown paragraph on one source line

**Source proposal**: dev/proposals/archive/2026-12-13-codex-markdown-line-breaks.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-13
**Reviews**: none yet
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

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Codex (Reviewer) -- 2026-12-13

1. The handoff omits the required test-graph coverage comparison. `dev/rules/testing.md` requires `python -B dev/tools/test_graph.py coverage BASE HEAD` at implementation handoff and resolution of incomplete comparisons. The plan's checks name direct prose and upgrade evidence but not this comparison. Add the command on the committed implementation range and resolve incomplete comparisons before handoff; the separate graph refresh can still follow the batching rule.

I compared the plan with the accepted proposal, the applicable rules, the installer upgrade guide and the current `prose_diff.py` and reader search results. The proposed disposable upgrade check covers the accepted local-edit outcome; its result remains to be established by implementation. I did not run the formatting comparison, upgrade or test suite, and I did not enumerate every line-sensitive consumer. The separate Security Review remains due.

## Plan Security Review -- Codex (Security Reviewer) -- 2026-12-13

1. **Preserve the raw upgrade ancestors.** The inventory includes 14 tracked Markdown files under `dev/.cairn/base/`, including wrapped text in `OPERATOR.md`. The current self-host lock names no Markdown base caches. `install/UPGRADE.md` describes this directory as an exact historical record. The upgrade reader checks cached bytes against the ancestor digest before merging (`install/_scaffold/upgrade.py:1095`). A source layout edit changes those bytes. Inventory these files as literal records, and require `git diff --exit-code BASE HEAD -- dev/.cairn/base/` to pass on the formatting commit.
2. **Record the on-change injection read.** Rule 7 in `install/SAFETY.md:157` keeps this read for methodology and other covered documents outside the shipped-prose release inventory. `tests/check_cairn.py:309` runs the scanner, which cannot perform that review. Have the existing code reviewer inspect the committed changes in those paths and record the coverage and findings. Keep the release sweep for the prose it covers.
3. **Bind finalized hashes to the checked files.** A scoped `--finalize` skips the dirty-tree guard and reads the current working files (`install/_scaffold/upgrade.py:3365` and `:3446`). An overlapping edit after the formatting comparison could be recorded as approved content and pass integrity verification. Serialize the lock refresh with other writers, derive its scope from changed lock destinations, and compare each finalized hash with the committed formatting bytes. Check the parsed lock diff for unrelated changes before committing it.

I reviewed `1fe9f0b7b`, the accepted scope, Rule 7, and the upgrade and integrity readers. I counted the cached Markdown paths from Git and inspected the committed lock. I did not run the formatter, scanner, upgrade or test graph. The proposed formatting and install checks still need implementation evidence.
