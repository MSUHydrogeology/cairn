# Drive Sweep A from the changelog

**Author**: Claude (claude-opus-5-5)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-15
**Reviews**: none yet
**Rules that apply**: dev/agent_collaboration.md

## Decision summary

Sweep A reads each page that describes a changed feature against what the release now does, then reads the adopter path once from start to finish; the existing checks stay as its cheap first pass.

## Context

Sweep A asks for rule wording that changed since the last release, then runs mechanical checks (`dev/release/RELEASE_PROCESS.md` > "Sweep A: bring the docs in line"). It never sends anyone to a page whose feature changed without a rule changing. This cycle's record (`dev/release/evidence/v0.11.1-sweeps-2026-12-14.md`) is almost all mechanical: 786 files through the checks, link repairs and template copy comparisons. The Maintainer said: "I feel like our Sweep A doesn't really fully capture the documentation sweep that should happen at release."

## Proposal

Replace the **Doc drift** paragraph in `dev/release/RELEASE_PROCESS.md` with this paragraph, and leave the rest of Sweep A unchanged:

> **Read the docs against the release.** For each entry under `## Unreleased` in `CHANGELOG.md`, and each rule whose wording changed since the last release, find every page that describes it: the README, `docs/`, the install guides, the shipped modules and templates, the glossary and the tool's `--help` text. Read each against what the release now does. A new feature needs a page reachable from `docs/README.md`; a retired one appears only in migration notes. Rewrite, do not patch, a passage that describes a retired procedure. Then read the adopter path once, from start to finish, as a newcomer would: the README, `install/on-ramp/README.md`, `docs/quickstart.md` and `docs/getting-started.md`.

The checks in the second paragraph become the first step, because they are cheap and catch broken links before the reading starts. No tool, check or file is added.

## Rationale

The changelog already lists what changed for adopters, so it is the natural list of pages to read. Behavior changes, such as Code Map's removed link limit this cycle, reach the docs only by luck today. A whole-page read also catches a page that several plans edited into contradiction while each line passed the checks.

## Alternatives considered

Doing nothing leaves Sweep A checking form, not content. A tool that maps changelog entries to pages would be machinery to maintain for a reading task; agents can search.

## Documentation / doctrine surface

One paragraph in `dev/release/RELEASE_PROCESS.md`, the deliberation layer. No shipped file changes.

## Evidence / verification plan

Run `python dev/tools/prose.py claims` and `python tests/check_cairn.py` on the edited file. The next release's Sweep A record shows whether the reading found what the checks missed.

## Review -- Claude Opus 5.5 (independent Proposal Reviewer) -- 2026-12-15

**Tier**: usual

At its strongest, the proposal uses the changelog's list of adopter-visible changes to tell Sweep A which pages to read for content. The timing works: `## Unreleased` held 68 bullets during this cycle's sweeps, and Cut Step 2 consolidates them later (`dev/release/evidence/v0.11.1-sweeps-2026-12-14.md:67`).

**Finding 1 — Putting the checks first leaves rewrites unchecked.** The prose checks run "on the changed text" (`dev/release/RELEASE_PROCESS.md:51`). Run first, they miss whatever the reading rewrites, and moving them contradicts "leave the rest of Sweep A unchanged". Fix: delete the sentence "The checks in the second paragraph become the first step…". The current order already checks the rewritten text.

**Finding 2 — The paragraph never says to fix what the reading finds.** The old paragraph said "bring each into line". The new one says only "Read each against what the release now does", apart from retired procedures. Fix: "Read each against what the release now does and bring it into line."

**Finding 3 — Three terms are unclear.** (a) "the tool's `--help` text" does not say which tool. Use "each changed tool's `--help` text". (b) "migration notes" already names the note written when a plan is archived (`docs/methodology/plans.md:388`). Use "only in `install/UPGRADE.md` and the changelog". (c) "needs a page" could mean a new page for every feature. Use "is described on a page reachable from `docs/README.md`".

**Finding 4 — The Rationale's example does not show luck.** Commit `c837b334b` removed the Code Map link limit and edited `docs/code-map.md` in the same commit. Fix: drop "such as Code Map's removed link limit this cycle", or cite a page that actually went stale.

**Foundations**

1. **Should this happen as framed?** The aim holds once the four fixes land; doing nothing leaves the gap the Maintainer named.
2. **How does it fit the project?** One paragraph changes; the adopter read-through touches Sweep B's fresh-adopter question.
3. **Best alternative.** Keep the old paragraph and add only the newcomer read-through; shorter, but behavior changes stay unread.
4. **What would show it wrong.** The next Sweep A record finds no content mismatch that the checks missed.

**Does any rule weaken or disappear?** Only "bring each into line", which Finding 2 restores.

**Coverage:** I read the proposal, Sweep A and its method, the 2026-12-14 sweep evidence, `CHANGELOG.md` Unreleased and commit `c837b334b`, and confirmed the five named pages exist. I ran no checks or tests.
