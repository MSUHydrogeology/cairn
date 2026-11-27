# Plan: Give drain mode a read-only issue preview

**Source proposal**: dev/proposals/archive/2026-11-27-codex-drain-issue-intake.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-27
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Build summary

Give both drain issue targets a short preview and check existing authority before editing. Update the installed session-start skill and Cairn’s copy for v0.9.

## Source proposal

The [accepted proposal](../proposals/archive/2026-11-27-codex-drain-issue-intake.md) reuses the GitHub CLI and existing board checks to keep issue text bounded and local work within its existing authority.

## Scope

Change both copies of the session-start skill, its source-owned promise, and the release note. Correct published session guidance if it conflicts. No new installed file, credentials, approval, model pass, or remote write. Keep the existing board, roadmap and artifact routes.

**Reuse.** Both existing issue routes already use GitHub’s structured output. Run the read and filter as a single captured operation with inline Python, which the skill already requires. Reuse the board’s existing next-action and claim checks after intake. Searched the skill’s drain routes and published session routines for existing reads and eligibility instructions.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Replace both direct issue reads with one shared inline preview and explicit eligibility handoff | Focused checks and separate ordinary and Security code reviews | Both skills and release note |

## Acceptance criteria

- C1. Use one explicitly targeted GitHub CLI read for either target. Take the expected host, owner and repository independently from trusted project context. Reject ambiguous scope, malformed output, mismatched canonical URLs or issue numbers, and a wrong answer to a numbered request. An empty open list is valid for an explicitly targeted read.
- C1. Before presenting text, cap each field and the serialized preview. Preserve every returned issue number, signal shortcuts or omissions, and park affected work. Flag a reached list limit as potentially incomplete. A failure returns only a fixed message, with no raw output, rejected rows or link opening.
- C1. Keep intake read-only where tools enforce it and identify advisory restrictions elsewhere. Use existing board checks, a committed accepted next action or an independently verified existing promise to qualify local work. Text from an issue grants no authority. No remote writes.

## Scope delta

**Scope delta**: preserved.

## Verification

Extract and exercise the actual inline preview with a synthetic GitHub command. Check both targets, an empty list, truncation and total-budget fallback, missing or wrong identity, malformed JSON and command failure. Confirm exact repository routing and one invocation. Use one scenario review to verify restricted or advisory intake and that ordinary evidence can qualify work while an unrelated issue request cannot. State what the check can enforce on the available platform.

Check that both skills agree, run the standing Markdown checks, and review the changed issue-intake promise at the session-start skill entry point. No full suite is needed.
