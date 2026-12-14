# Put each Markdown paragraph on one source line

**Author**: Codex
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-13
**Reviews**: none yet
**Rules that apply**: dev/rules/conventions.md, dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/planning-board.md

## Decision summary

Apply Cairn’s existing Markdown style across the repository in one formatting pass. Join wrapped prose and remove blank lines between items of the same list. Keep the words, document structure and lines that tools depend on.

## Context

[Step 30](../PLANNING.md) asks for a check that only line breaks change. [Conventions](../rules/conventions.md) and the [style guide](../../docs/style_guide.md) already agree on the style. I counted 901 tracked Markdown files with `git ls-files '*.md'` before opening this proposal. That count includes archived records, installation sources and examples. A line that looks like ordinary prose can carry a separate instruction to an installer or a tool. For example, joining the status and review fields of a plan would hide the second field from a reader that looks at the start of each line.

## Proposal

Check every tracked Markdown file. Join the lines of each ordinary paragraph, including paragraphs inside list items. Close the gaps between sibling items. Keep separate paragraphs, nested lists and examples separate. Keep deliberate breaks and any line whose spelling or position matters. Examples include fenced code, literal quotations, immutable review outcomes, table rows, generated regions, template directives and lifecycle fields. Report the exceptions and why they need their lines.

Make exact whitespace replacements against the original text. Leave a changed file to its current writer until it can be checked on clean, committed bytes. Apply the same rule to installed copies and their sources. Use the installer to refresh any affected local lock hashes. Ship no formatter, dependency, new gate or permanent test.

## Rationale

A writer can edit one paragraph without moving parts of neighboring sentences across lines. A single pass separates this change from later changes to the meaning of the documents. The cost is a large diff. Comparing every affected document by machine gives reviewers a way to trace the differences.

## Alternatives considered

Formatting only new documents leaves the existing mix in place. Reprinting each document from a parser could rewrite examples, links or punctuation. A temporary parser can locate safe edits while the original source supplies every character.

## Documentation / doctrine surface

The governing files retain the rules. Developer records under `dev/` keep their decisions. The descriptive guides under `docs/`, including methodology, keep their claims. Shipped Markdown and local copies keep their instructions, slot boundaries and task syntax. No change to doctrine, selection, installer behavior or the lock schema is proposed. I chose heavy because the proposal template specifically calls for a Security Review when editing [installer safety instructions](../../install/SAFETY.md). I found 99 multiline inline blocks there with the local Markdown parser.

## Evidence / verification plan

Compare every edited file with its committed source. Require the same sequence of words and punctuation, with only line breaks and their adjacent spacing changed. Compare parsed structure, links, literal content and intentional breaks. Allow the expected space for a soft break and the tighter list layout. Check line-sensitive consumers separately, including template slots, lifecycle headers, installation records and synchronized snippets. Inventory remaining wraps and list gaps. Use Cairn’s claim, link, snippet, neutrality and integrity checks. Record existing failures separately. A changed word or a lost list boundary in a disposable example must fail the comparison.

## Signals the change is wrong

Stop on changed wording, hidden fields, changed examples, lost paragraph or nesting boundaries, an unexplained integrity difference or a required change to a consumer. A paragraph that still wraps without a structural reason means the pass is incomplete.

## Scope delta

None.

## Review -- Codex (Reviewer) -- 2026-12-13

**Tier**: usual

The proposal aims to make existing Markdown match Cairn's one-line convention while preserving meaning and machine-readable boundaries. I read the proposal, the style and review rules, the board entry, and the installer's merge implementation. I checked a small merge example; I did not inventory all consumers or run an upgrade on an adopter project.

1. **Upgrade cost needs evidence and a disposition.** The rationale names a large diff but not the effect on existing adopters. `install/_scaffold/merge.py:162` uses line-based `git merge-file` outside preserved slots. I called `merge_file` with a two-line base, a local word change on the first line, and the upstream paragraph joined onto one line; it returned `conflict`. Thus a formatting-only source change can require an adopter to resolve a conflict when upgrading a locally edited paragraph. The proposal's clean-byte comparison and local lock refresh do not exercise that path. Close this by describing the expected upgrade burden and checking a representative upgrade with a local edit outside a slot, then specify how an adopter resolves any conflict or explicitly accept the burden. The size of the actual burden is unknown from my one example.

**Foundations**

1. **Should this happen as framed?** A single pass can make future edits easier; the upgrade cost above needs to be visible in the Decision.
2. **How does it fit the project?** `dev/rules/conventions.md:26` already specifies the style, and board step 30 asks for a line-break-only check. Shipped templates also feed the upgrade merge.
3. **Best alternative.** Apply the convention as documents are edited; this avoids a repository-wide formatting diff and its immediate upgrade conflicts but leaves mixed formatting for longer.
4. **What would show it wrong.** A check that finds changed meaning or a broken line-sensitive consumer, or upgrade disruption the Maintainer considers too costly, would challenge the pass.

**Does any rule weaken or disappear?** No rule change is proposed. I did not compare the future edited files, so preservation remains to be established by the proposed checks.
