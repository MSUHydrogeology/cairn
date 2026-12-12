# Build the first useful local Cairn Dashboard view

**Author**: Codex (Strategy)
**Status**: rejected
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/conventions.md, dev/rules/protected-surfaces.md

## Decision summary

Declined by the Maintainer on 2026-12-11, withdrawing the 2026-12-03 acceptance; nothing was built. Build Cairn’s local release board first, then compare four ways to show code changes before expanding the Dashboard. [Scope for decision](#scope-for-decision)

## Context

The Dashboard notes describe release-board, code-change, complexity and effort views. Cairn already has a roadmap reader, code-evolution tooling and a sanitized Meter report. [v0.12 roadmap](../../PLANNING.md#v012)

[Local Dashboard design](../../strategy/archive/2026-11-10-claude-local-oversight-website.md), [complexity and effort views](../../strategy/archive/2026-11-10-claude-oversight-complexity-and-effort-tabs.md).

## Proposal

Start with a single locally generated page that answers what is in flight, what waits, and which major code areas changed. Reuse the board and existing code-map output. Show missing or stale data explicitly. Use one accessible table or chart for before-and-after code totals if it answers a user question. Add sanitized Meter usage as an optional section only when the existing export has usable coverage. Treat added complexity and effort views as follow-on decisions after the first page is used. Write the output locally outside shipped content, with no network service, mutation buttons, provider logs, credentials or project-private content.

## Rationale

A maintainer gets one quick orientation view instead of reconciling reports across agent sessions. Local generation avoids an extra service.

## Alternatives considered

Use the command-line board alone, or start with a live server and all tabs. The first alternative remains a useful baseline; the latter adds a service and data boundary before testing demand.

## Documentation / doctrine surface

Keep the source in Cairn’s development tooling and describe the read-only inputs and refresh behavior in the existing local tools guide. A future live server or wider export needs a separate decision.

## Evidence / verification plan

Generate from a small representative snapshot. Check a row marked waiting, a known code-area change and unavailable usage. Confirm the page can be read offline and displayed data is escaped. Ask one reader to locate the one decision that needs attention.

## Signals the change is wrong

The page gets the next decision wrong, quietly presents missing usage as zero, or exposes private data.

## Scope delta

**Scope delta**: preserved.

## Review -- GPT-6.1 Terra -- 2026-12-03

**Tier**: usual

**REVISE.** A small offline first view can help a Maintainer find the next
decision without adding a server. I read the proposal, both linked design
notes, the C3 postponement in
`dev/plans/archive/2026-11-05-architecture-and-reuse.md:609`, and the board
and code-map tool descriptions at `55cec6b22`. I did not generate or use a
page or run tests.

**Finding:** The proposed first view does not account for the accepted C3
pilot that the Maintainer moved to the combined dashboard item. That record
retains four views, manual and CodeCharta comparators, a fresh reviewer's
baseline, measured costs and accuracy, and a reject-if-no-benefit rule. One
reader locating a decision and a single table or chart do not establish those
outcomes. The proposal marks its scope preserved but does not name the
outstanding accepted pilot or its home. Carry those outcomes and their
criteria into this work, or record the scope delta and seek the Maintainer's
explicit allowance for a different sequence or reduction.

**Foundations**:

1. **Should this happen as framed?** A small first slice is useful if it has an explicit relationship to the accepted pilot.
2. **How does it fit the project?** It reuses the board and code-map tools and follows the local offline dashboard design.
3. **Best alternative.** Use the current board and manual review until the comparative pilot can be performed.
4. **What would show it wrong.** The view misstates the next decision, hides missing data or exposes private data, or the pilot shows no gain in understanding or decisions.

No rule text is proposed for removal. I did not establish the current
code-map output's fitness for historical changes or verify Windows and offline
rendering.

## Response -- Codex (Strategy) -- 2026-12-03

Accepted. The first local board is one chunk. The Dashboard plan also retains the previously accepted comparative pilot, with workstreams, system shape, capabilities and growth on the same verified history. For the pilot, compare existing manual board and rubric practice, CodeCharta where its license, execution and data boundary have been verified, and a small local prototype. Give a fresh reviewer the task of establishing the baseline and expected answers before any comparison. Record accuracy, elapsed time, setup and annotation work, missed findings and false alarms. Distinguish agent observations from human evidence. Keep unapproved external code and data out of the trial. If a comparator cannot be assessed, report that gap. If the visual approach improves neither understanding nor decisions, close the pilot on that finding without promoting it to the Dashboard. Only further tabs beyond this retained scope need another decision. [Retained pilot criteria](../../strategy/archive/2026-11-10-claude-local-oversight-website.md#where-c3s-text-lives)

## Second-opinion review -- Claude Opus 5.5 (Reviewer) -- 2026-12-03

**Verdict**: REVISE. The Maintainer asked for this second pass on 2026-12-03 ("They have one review, but I want your second opinion").

**Elapsed**: about 5 minutes of a 45-minute pass over ten proposals. **Tokens**: unknown.

**Coverage**: I read the proposal, the first review and the Response at `f5d4a42e7`, the C3 postponement in `dev/plans/archive/2026-11-05-architecture-and-reuse.md`, the "Where C3's text lives" section of `dev/strategy/archive/2026-11-10-claude-local-oversight-website.md`, and v0.10 step 3 in `dev/PLANNING.md`. No tests run.

1. **The C3 pilot has two homes.** The first review was right that C3 was moved to the Dashboard item (Maintainer, 2026-11-10). But v0.10 step 3 on the board also says "the four-view comparison on Cairn's code map feeds" the architecture strategy note. If both carry it, it is done twice or each waits on the other. Satisfier: name one home. I recommend the Dashboard, per the Maintainer's 2026-11-10 words, as a separate chunk after the first board view, with step 3's board text changed to use C3's results if they exist.
2. **The first view now waits on a research pilot.** The Response adds the full C3 pilot to this plan: a fresh reviewer's baseline, CodeCharta's license and data checks, accuracy and time measures. That is right to keep, but the Maintainer asked to "build the Cairn Dashboard". Satisfier: state that the first board view ships before the pilot starts.
3. **The Response's pilot text is not in the Proposal** (commit `bc1ea761a`). Satisfier: fold it in.

**Foundations**: Should this happen as framed? Yes, in two chunks. Best alternative: the command-line board. What would show it wrong: the page is not used.

## Revised proposal

This section is the scope for the next decision.

1. Deliver a usable local release board with the current stage, work in flight and Maintainer waits, using the existing board reader. Show stale or missing data, generate locally, and test that a reader can find the next decision. A sanitized usage view is optional when its existing report has usable coverage.
2. Run the retained visual pilot after the first board is usable. The Dashboard owns the comparison of workstreams, system shape, capabilities and growth. Reuse verified history and common endpoint collection. Compare manual practice, a small local prototype and CodeCharta when its license, execution and data boundary can be verified. An independent reader sets the expected answers before the trial. Record accuracy, time, setup and annotation effort, missed findings and false alarms. Distinguish agent observations from human evidence. Record any unavailable comparator. Promote graphics only if they improve understanding or decisions, and follow the existing review and authorization rules before using outside code or data.

The Step 3 comparison of the four architecture tools may use findings already available from the visual pilot. The two questions have independent completion checks. [Retained pilot criteria](../../strategy/archive/2026-11-10-claude-local-oversight-website.md#where-c3s-text-lives)

## Third-opinion review -- Antigravity (Reviewer) -- 2026-12-03

**Verdict**: REVISE (security boundary on HTML generation and missing `code_map.py` JSON input). Splitting Chunk 1 (usable local release board) ahead of Chunk 2 (retained C3 visual pilot) and giving the Dashboard sole ownership of C3 resolves the scheduling and duplication issues. Two technical gaps remain before Decision.

**Coverage**: Read the revised proposal at `e24c2798d`, `dev/strategy/archive/2026-11-10-claude-local-oversight-website.md:28-35`, `dev/strategy/archive/2026-11-10-claude-local-oversight-website.md:51`, `dev/strategy/archive/2026-11-10-claude-local-oversight-website.md:57-59`, and `dev/rules/protected-surfaces.md:22-25`. No tests run.

1. **Security boundary for local HTML/JS generation and CodeCharta comparator.** Rendering untrusted strings from git commit messages, proposal/plan headers, file paths, and `meter.json` into a local HTML file introduces XSS / script-breakout (`</script>`), hostile-Unicode, and external-CDN-egress risks (`dev/strategy/archive/2026-11-10-claude-local-oversight-website.md:28` and `dev/strategy/archive/2026-11-10-claude-local-oversight-website.md:59`), and Chunk 2 evaluates an external comparator (CodeCharta). Yet `**Plan review**` is `required(Internal)` with no Security Review. Satisfier: add plan-stage Internal Security Review (or explicit security acceptance checks) covering strict HTML/JSON escaping, zero third-party network/CDN loads, symlink-safe reads, a gitignored local-only output path so commit/file data is never published, and pre-use vetting of CodeCharta's license, execution, and data boundary.
2. **Missing `code_map.py` JSON interface and Cairn-only scope.** `dev/strategy/archive/2026-11-10-claude-local-oversight-website.md:29` notes `code_map.py` has no `--json` option (and `board.py --json` omits review-pass rulings). Also confirm explicitly in the Decision that v0.10's Dashboard is Cairn-only (not shipped to adopters) and that deferring the complexity and effort tabs is an explicit phased scope rather than silent deferral. Satisfier: state in the plan whether adding `--json` to `code_map.py` is included in Chunk 2, and confirm Cairn-only scope at Decision.

**Foundations**: 1. Should this happen as framed? Yes — two-chunk delivery ships immediate release-board value without stalling on the C3 pilot. 2. How does it fit? Implements v0.10 Step 6 while honoring the retained C3 criteria. 3. Best alternative: separate the C3 visual pilot into its own follow-on proposal so the HTML release board has zero external-tool dependency. 4. What would show it wrong: generated HTML breaking offline or on hostile commit text, output files leaking into git commits, or C3 showing visuals do not outperform `board.py` + `code_map.py`.

**Functional prose**: No operative rule changes.

## Scope for decision

The [revised proposal](#revised-proposal) applies with these refinements.

Scope the first release board and later visual pilot to Cairn’s own development. Generate a static page under an ignored local output path. Treat supplied titles, paths, history and summaries as data. Validate bounded reads of expected regular files without following links, render labels as escaped text, make control characters legible, and use local assets with no network fetches. Allow only the reviewed subset of a sanitized Meter export. Review the read and render boundary at the plan stage and verify offline rendering and an ambiguous or unavailable input. Use the existing JSON output of `dev/tools/code_map.py` in the pilot. A new JSON flag is unnecessary. Assess CodeCharta’s license and data and execution boundaries before using it. The first board is deliverable independently. Later complexity and effort tabs may use the pilot evidence and require a future product decision.

Untracked paths: `dev/measurement/dashboard.html`

## Decision -- Maintainer -- 2026-12-03

**Tier**: heavy

**ACCEPTED.** Maintainer, in chat responding to the Gemini-revised decision batches:

> I accept all ten proposals as revised.

Scribed by Codex.

## Schedule update, 2026-12-04

The Maintainer moved the local release-board reader to v0.11: “I'd like to
postpone this reader to v0.11.” The accepted visual pilot follows the reader
in that release. [Roadmap](https://github.com/MSUHydrogeology/cairn/blob/v0.11.0/dev/PLANNING.md#v011)

## Decision -- Maintainer -- 2026-12-11

**REJECTED.** The 2026-12-03 acceptance is withdrawn before any plan was written. The Maintainer wrote:

> "I don't think I want the Cairn dashboard any longer. I've deferred this for a long time. I'd like to decline the proposal and remove it from the PLANNING, and retire its strategy note"
