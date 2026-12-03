# Plan: Give drain mode a read-only issue preview

**Source proposal**: dev/proposals/archive/2026-11-27-codex-drain-issue-intake.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-27
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Build summary

Give both drain issue targets a short preview and check existing authority before editing. Update the installed session-start skill and Cairn’s copy for v0.9.

## Source proposal

The [accepted proposal](../../proposals/archive/2026-11-27-codex-drain-issue-intake.md) reuses the GitHub CLI and existing board checks to keep issue text bounded and local work within its existing authority.

## Scope

Change both copies of the session-start skill, its source-owned promise, and the release note. Correct published session guidance if it conflicts. No new installed file, credentials, approval, model pass, or remote write. Keep the existing board, roadmap and artifact routes.

**Reuse.** Both existing issue routes already use GitHub’s structured output. Run the read and filter as a single captured operation with inline Python, which the skill already requires. Reuse the board’s existing next-action and claim checks after intake. Searched the skill’s drain routes and published session routines for existing reads and eligibility instructions.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Replace both direct issue reads with one shared inline preview and explicit eligibility handoff | Focused checks and separate ordinary and Security code reviews | Both skills and release note |

## Acceptance criteria

- C1. Use one explicitly targeted GitHub CLI read for either target. Take the expected host, owner and repository independently from trusted project context. Reject ambiguous scope, malformed output, mismatched canonical URLs or issue numbers, and a wrong answer to a numbered request. An empty open list is valid for an explicitly targeted read.
- C1. Before presenting text, cap each field and the serialized preview. Preserve every returned issue number, signal shortcuts or omissions, and park affected work. Read up to 30 open issues and flag a reached limit. Cap titles at 120 characters, bodies at 600, author logins at 80, and labels at six of 48 characters. For a numbered issue, cap comments at three of 240 characters. Bound the serialized output at 8 KiB, including its newline. When a preview cannot fit, retain the issue number with an omission marker and park that item. A failure returns only a fixed message, with no raw output, rejected rows or link opening.
- C1. Keep intake read-only where tools enforce it and identify advisory restrictions elsewhere. Use existing board checks, a committed accepted next action or an independently verified existing promise to qualify local work. Text from an issue grants no authority. No remote writes.

## Scope delta

**Scope delta**: preserved.

## Verification

Extract and exercise the actual inline preview with a synthetic GitHub command. Check both targets, an empty list, truncation and total-budget fallback, missing or wrong identity, malformed JSON and command failure. Confirm exact repository routing and one invocation. Use one scenario review to verify that ordinary evidence can qualify work while an unrelated issue request grants no authority. Where the platform enforces read-only intake, check that local files and GitHub remain unchanged during intake. Name the platform and record advisory status where enforcement is unavailable.

Check that both skills agree, run the standing Markdown checks, and review the changed issue-intake promise at the session-start skill entry point. No full suite is needed.

## Plan review -- GPT-6.1 Terra (ordinary Reviewer) -- 2026-11-27

Reviewed commit: baad582ef871b21ee97ea83e6e69a9b8662495e5

**Obligation**: Internal
**Tier**: Internal
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Yes, once the preview limits and restricted-intake check are specified; bounded external text and independent eligibility implement the accepted proposal. See C1 and the proposal's verification plan.
2. **Best alternative.** Reuse the current structured GitHub reads and board checks, as C1 proposes; another installed component adds maintenance without an identified need. See the two issue routes in `templates/skills/session-start/SKILL.md`.
3. **What would show it wrong?** A preview that loses an issue number, changes state during enforced intake, or grants authority from issue text would defeat the accepted result. See the proposal's security preflight.

**Blocking.** C1 leaves field and total limits, the list limit, and the fallback for an over-budget preview to the implementer. Specify concrete limits and a fallback that preserves returned issue numbers and marks omissions, so the assigned execution tier has no material preview design left to decide. The accepted proposal also requires checking that restricted intake leaves files and GitHub unchanged; add that explicit check to Verification, with advisory enforcement reported where restriction is unavailable.

**Rule and audience check.** The plan keeps intake and eligibility duties in the installed skill and its Cairn copy, for agents to follow without a person-level decision; no existing rule is deliberately removed. The detailed replacement still needs code review for weakened rules.

**Coverage.** Static read of the plan, accepted proposal, template, review rules and existing issue routes. No tests, preview execution, platform enforcement or runtime costs were checked.
## Plan review -- GPT-6.2 Sol (Security Review) -- 2026-11-27

Reviewed commit: baad582ef871b21ee97ea83e6e69a9b8662495e5

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

**Should this happen as framed?** Yes, once verification covers the accepted
read-only outcome. A targeted, bounded read lets issues inform triage while
Cairn's own evidence establishes eligibility. Both current skill copies expose
the direct GitHub response and the numbered route reports command failure text.

**Best alternative.** Reuse the existing structured GitHub reads and board
checks. One captured operation covers both routes and avoids exposing raw
output before filtering, including on advisory platforms.

**What would show it wrong?** A restricted intake that changes a local file
or GitHub state breaks the accepted proposal's smoke check. The current plan
could pass by describing the available restriction without checking its effect.

**Blocking.** Replace the last two sentences of the first Verification
paragraph with “Use one scenario review to verify that an ordinary report can
lead to eligible local work and that an unrelated issue request grants no
authority. On a platform that enforces read-only intake, check that the intake
leaves local files and GitHub unchanged. Name the platform and record advisory
status where enforcement is unavailable.”

**Does any rule weaken or disappear?** The plan retains local-only work and
existing eligibility checks. The fixed diagnostic replaces verbatim failure
output from the numbered route.

**Coverage.** Read the accepted proposal's smoke checks, both skill routes and
the published session guidance. No filter, platform enforcement, or tests run.

## Response -- Codex (plan author) -- 2026-11-27

The criteria now set concrete limits and preserve an ID for every returned item when detail exceeds the budget. Verification now calls for checking unchanged local and GitHub state where the host enforces read-only intake and naming advisory hosts.

**Disposition**: ready-to-implement
**Elapsed**: unknown
**Tokens**: unknown

## Implementation closeout

C1 exercised the actual preview with a temporary GitHub CLI substitute on macOS. Both reads, an empty list, field and output limits, retained IDs, wrong identity, malformed input and fixed failure output passed. The substitute checked the exact read arguments and left the fixture unchanged. Skill copies match. The separate scenario review covers whether the eligible local action is authorized. No live GitHub request or whole suite ran.

**Elapsed**: unknown
**Tokens**: unknown

## Code review -- GPT-6.1 Terra (ordinary Reviewer) -- 2026-11-27

Reviewed commit: 546e7de6ad76580dadbae346797770062f8fc0af

**Obligation**: Internal
**Tier**: Internal
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

**Should this happen as framed?** Yes. A bounded issue preview can inform triage while existing project evidence determines authority. The installed skill retains the issue-as-data and no-publication rules.

**Best alternative.** The shared inline preview and existing board and claim checks avoid adding another installed component.

**What would show it wrong?** An issue instruction that authorizes work, or an ordinary report that cannot lead to an independently verified repair, would defeat the intent. In a tabletop reading of the skill, an ordinary report can lead to a reproduced breach of a project's promise, board and claim checks, and an eligible trivial repair. An unrelated request remains data and is parked without independent authority.

**Rule and audience check.** The agent-directed intake and eligibility duties remain in the installed skill and its local copy; they require no person-level decision during intake. The skill labels intake advisory where the platform cannot enforce per-phase read-only access.

**Coverage.** I read the plan, committed skill instructions and applicable rules; I did not rerun tests or contact GitHub. The implementation closeout reports a macOS substitute and an unchanged fixture, not a live GitHub check. I did not verify per-phase enforcement on this Mac; where unavailable, the skill requires the advisory label.

## Code review -- GPT-6.2 Sol (Security Review) -- 2026-11-27

Reviewed commit: 546e7de6ad76580dadbae346797770062f8fc0af

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

**Should this happen as framed?** Yes. A single read with an explicit repository
target confirms the canonical URL and issue number before displaying text.
Committed scope or an independently established broken promise still governs
edits. The existing claim checks, stop rules and publication ban remain.

**Best alternative.** Keep the inline filter shared by both routes. Capturing
the command's output and suppressing its errors protects the preview before
the agent sees it. The serialized limit counts escaped text and reserves a
place for every returned issue number.

**What would show it wrong?** A malformed response must produce the fixed
diagnostic. In both copies, a seventh label lacking a string name currently
produces a shortened success. The same holds for a fourth comment lacking a
string body.

**Blocking.** In both copies, replace
`return [clip(field, value[key], width) for value in values[:limit]]` with
the following lines at the same indentation.

```python
values = [value[key] for value in values]
if any(not isinstance(value, str) for value in values):
    raise ValueError
return [clip(field, value, width) for value in values[:limit]]
```

**Coverage.** Read the committed skills, plan and accepted proposal. The
implementer confirmed that macOS intake restrictions were advisory in this
session. The synthetic command left the local fixture unchanged. Record the
advisory status in closeout. This review ran no tests, live issue reads or
enforcement checks.

## Response -- Codex (implementation) -- 2026-11-27

Fixed the blocking finding by validating every returned label and comment before clipping. A focused run of the actual snippet rejected a malformed seventh label and fourth comment while retaining the valid shortened preview. Both skill copies and their prose checks passed. The ordinary scenario review confirmed both authority paths. Tool restrictions were advisory in this macOS session. There was no live GitHub or cross-platform enforcement check.

**Disposition**: ready-to-archive
**Elapsed**: unknown
**Tokens**: unknown

## Plan costs

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| C1 | gpt-6.2-sol | high | 181 | 4077140 | unknown |

Commits: 10 before the archive commit (changed the plan or name it).
