# Drive Sweep A from the changelog

**Author**: Claude (claude-opus-5-5)
**Status**: accepted
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-15
**Reviews**: proposal usual 234c4eaed (Claude Opus 5.5 (independent Proposal Reviewer), 2026-12-15)
**Rules that apply**: dev/agent_collaboration.md

## Decision summary

Sweep A reads each page that describes a changed feature against what the release now does and brings it into line, then reads the adopter path once from start to finish; the existing checks then run on the changed text, as now.

## Context

Sweep A asks for rule wording that changed since the last release, then runs mechanical checks (`dev/release/RELEASE_PROCESS.md` > "Sweep A: bring the docs in line"). It never sends anyone to a page whose feature changed without a rule changing. This cycle's record (`dev/release/evidence/v0.11.1-sweeps-2026-12-14.md`) is almost all mechanical: 786 files through the checks, link repairs and template copy comparisons. The Maintainer said: "I feel like our Sweep A doesn't really fully capture the documentation sweep that should happen at release."

## Proposal

Replace the **Doc drift** paragraph in `dev/release/RELEASE_PROCESS.md` with this paragraph, and leave the rest of Sweep A unchanged:

> **Read the docs against the release.** For each entry under `## Unreleased` in `CHANGELOG.md`, and each rule whose wording changed since the last release, find every page that describes it: the README, `docs/`, the install guides, the shipped modules and templates, the glossary and each changed tool's `--help` text. Read each against what the release now does and bring it into line. A new feature is described on a page reachable from `docs/README.md`; a retired one appears only in `install/UPGRADE.md` and the changelog. Rewrite, do not patch, a passage that describes a retired procedure. Then read the adopter path once, from start to finish, as a newcomer would: the README, `install/on-ramp/README.md`, `docs/quickstart.md` and `docs/getting-started.md`.

No tool, check or file is added.

## Rationale

The changelog already lists what changed for adopters, so it is the natural list of pages to read. Today a behavior change reaches the docs only if the plan that makes it remembers to; no release step checks. A whole-page read also catches a page that several plans edited into contradiction while each line passed the checks.

## Alternatives considered

Doing nothing leaves Sweep A checking form, not content. A tool that maps changelog entries to pages would be machinery to maintain for a reading task; agents can search.

## Documentation / doctrine surface

One paragraph in `dev/release/RELEASE_PROCESS.md`, the deliberation layer. No shipped file changes.

## Evidence / verification plan

Run `python dev/tools/prose.py claims` and `python tests/check_cairn.py` on the edited file. The next release's Sweep A record shows whether the reading found what the checks missed.

## Review outcomes

1. Taken: the checks keep their place after the reading; the sentence moving them first is gone.
2. Taken: the paragraph says "Read each against what the release now does and bring it into line."
3. Taken: "each changed tool's `--help` text", "only in `install/UPGRADE.md` and the changelog" and "is described on a page reachable from `docs/README.md`".
4. Taken: the Rationale drops the Code Map example; `c837b334b` updated its page in the same commit.

## Decision -- Maintainer -- 2026-12-15

**Tier**: light

**ACCEPTED.** The Maintainer's words, verbatim:

> "I accept the proposal at light tier"

## Implementation verification -- Claude -- 2026-12-15

`2329451c6` replaces the "Doc drift" paragraph in `dev/release/RELEASE_PROCESS.md` with the accepted paragraph, word for word; the rest of Sweep A is unchanged. On the Mac with Cairn Python 3.13.13, `prose.py claims` and `prose.py links` on that file returned 0, and `tests/check_cairn.py` passed on 226 Markdown files. No changelog entry: the file does not ship. The reading itself is untried until the next release's Sweep A.
