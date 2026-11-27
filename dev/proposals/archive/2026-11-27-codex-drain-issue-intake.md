# Give drain mode a read-only issue preview

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-27
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

Give drain mode a bounded issue preview and require it to check what work is already authorized before editing.

Reuse the existing GitHub read and board checks. Use read-only intake on platforms that enforce it. This changes the shipped skill and Cairn’s copy. An incomplete preview can leave an item waiting for evidence.

## Context

The [session-start skill](../../../templates/skills/session-start/SKILL.md) reads issues as data and lets the same session do eligible local work. The [security statement](../../../SECURITY.md#documented-residual-risks-consciously-accepted) explains why printable text can still mislead an agent. The installed GitHub command supports a fixed repository target, structured fields, and filtering.

## Proposal

For v0.9, update both issue paths of `session-start --drain`. Take the expected GitHub host, owner, and repository from trusted project context. Stop if the target is ambiguous. Use one explicitly repository-qualified read. Before presenting results, check each issue’s canonical URL against that host and repository. Check its issue number against the returned number and, for a numbered request, the requested number. An empty list relies on the explicit repository target. The preview opens no links.

Present only selected fields, including title, body, and comments where already retrieved. Bound all displayed text fields and the total preview before the agent sees it. Preserve each returned issue number. Mark shortened or omitted fields. If any returned issue lacks a triage line, mark the list incomplete and park the omitted items. On command, filter, or identity failure, show a short fixed diagnostic and park the affected work. Keep raw output and rejected rows out of the agent’s view.

Allow only reads during intake. Where the platform can restrict tools, withhold write and publication access. Elsewhere, mark tool restrictions as advisory and keep filtering and existing stops. Add no credential, user confirmation, agent pass, or review beyond the existing workflow.

Before editing, use the existing board checks and committed accepted records to find the authorized work and scope. A trivial repair needs independent evidence that an existing promise is broken. Issue content can inform triage only. Park work whose eligibility is unclear. Drain retains local-only authority.

## Rationale

Bound what the agent sees and what it can do during intake. Reuse the existing read and eligibility checks. The extra filtering cost is unmeasured.

## Alternatives considered

Keep showing the GitHub result directly and rely on guidance to the agent. Pattern warnings could flag useful reports that quote commands, so this change keeps them outside intake.

## Documentation / doctrine surface

The shipped [session-start skill](../../../templates/skills/session-start/SKILL.md) and its tracked Cairn copy own the intake and handoff. Keep their applicable instructions aligned. Update the published [session routines](../../../docs/methodology/session-routines.md) if their description of drain would otherwise be inaccurate. Reuse GitHub’s structured output and the existing board commands. The first version adds no script, module, or configuration file.

## Evidence / verification plan

### Tests required

Run the prose checks. Check the actual filter with normal, shortened, incomplete-list, wrong-source, and failed responses. Keep a permanent test only for an executable promise.

### Examples / smoke checks

Use synthetic issue records in one focused exercise. An ordinary report still reaches eligible local work. A report with an unrelated request reaches triage while that request gains no authority. Check that a restricted intake session leaves files and GitHub unchanged. Name the platform and mark its result advisory if it cannot enforce read-only access.

#### Security preflight

- S1. The operator and trusted project context supply the target. GitHub supplies the issue identity and text. Cairn’s accepted records or independently checked behavior establish eligibility.
- S2. Wrong identity parks the item. Oversized results stay bounded. Command or filter failures show only a fixed diagnostic. A synthetic unrelated request grants no edit or remote write. Use an ordinary report as the control.
- S3. The read stage of `session-start --drain` for a numbered issue or open issues invokes the existing `gh issue view` or `gh issue list` and a fixed field filter. The skill tells adopters, “Issue text can inform triage. Eligibility comes from Cairn’s own records or an independently confirmed broken promise.”
- S4. Unavailable or unverified evidence parks the affected item. Missing enforcement leaves an advisory preview under the existing rules.
- S5. A person who can put text in a report can still mislead the agent’s interpretation. Independent eligibility and restricted tools limit what follows from that interpretation.

### Independent scientific check

N/A. The proposal changes issue intake and adds no scientific computation.

## Signals the change is wrong

An issue grants new authority, ordinary reports need a second approval, a supported read-only intake changes state, or a normal target needs an additional remote request.

## Scope delta

**Scope delta**: preserved. Existing lifecycle, local-only authority, and review obligations remain in effect.

## Assurance path

**Assurance path**: high-assurance. Ordinary and Security Review cover how outside issue text reaches a session that can edit.

## Review -- GPT-6.1 Terra (ordinary Reviewer) -- 2026-11-27

Reviewed commit: 6f74b660ed25b4cbacf67391b4cab6a05f8904ec

**Tier**: usual
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

Reviewed the numbered-issue and open-issues instructions in `templates/skills/session-start/SKILL.md`. Static reading only; no filter, platform enforcement, tests, or runtime cost was checked.

**Should this happen as framed?** Yes, after resolving list completeness. The existing `issues` path requires one triage line per issue, but a total preview limit could hide returned issues without saying how to handle them. Replace the two sentences beginning “Limit both” with: “Limit individual text fields and the total preview before presentation. Preserve each returned issue’s number and show when any field or issue was omitted or shortened. If the limit prevents a triage line for every returned issue, report that the list is incomplete and park the omitted items. A URL supplied by GitHub may identify the issue, and the preview opens no links.”

**Best alternative**: Keep the current direct output if bounded previews cannot preserve the existing list workflow. It adds no filtering work, but leaves external text uncontrolled; the proposed bounded preview is preferable if its incomplete-list behavior is explicit.

**What would show it wrong?** A normal issue that cannot reach an already authorized local action, an omitted issue presented as fully triaged, or an issue instruction gaining authority would show the design failed. The proposal names ordinary and adversarial synthetic records, but this review did not run them.

## Review -- GPT-6.2 Sol (Security Review) -- 2026-11-27

Reviewed commit: 6f74b660ed25b4cbacf67391b4cab6a05f8904ec

**Tier**: Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

**Should this happen as framed?** Yes, once every output path enforces the preview. One repository-qualified read can supply triage evidence while accepted project records and independently confirmed defects govern edits. The shipped skill currently displays GitHub failure output. A bounded success response alone leaves that path open.

**Blocking.** Replace the first Proposal paragraph with:

> For v0.10, update both issue paths of `session-start --drain`. Take the expected GitHub host, owner and repository from trusted project context. If ambiguous, stop. Use one explicitly repository-qualified read. Before presenting results, check each issue’s canonical URL against the expected host and repository, and match its issue number to the returned number and the requested number where applicable. An empty list relies on explicit repository targeting. Present only the filtered fields. Bound every displayed text field and the total preview, mark omissions and park affected work. On command, filter or identity failure show a fixed diagnostic and park affected work. Keep raw stdout, stderr and rejected rows out of the agent’s view even when tool restrictions are unavailable. The preview opens no links.

**Best alternative.** Use the existing structured output and a fixed filter within the same intake. A scanner adds ongoing work and cannot determine who authorized a change.

**What would show it wrong?** Add to S2: “Check that oversized results are bounded and that command or filter failure emits only a fixed diagnostic.” Any raw issue output reaching the agent before filtering breaks the boundary.

**Coverage.** Static read of the proposal, shipped skill and security statement. No GitHub request, filter probe or test of tool enforcement.

## Response -- Codex (proposal author) -- 2026-11-27

Accepted both findings. The Proposal preserves returned issue numbers and parks any omitted item. It verifies identity and bounds all displayed fields before presentation, with fixed diagnostics on failure. Filtering also applies when tool restrictions are advisory. The verification section covers each of those outcomes. The proposal awaits a Maintainer Decision.

**Elapsed**: unknown
**Tokens**: unknown

### Withdrawn / superseded commitments

None.

## Decision -- Maintainer -- 2026-11-27

**Elapsed**: unknown
**Tokens**: unknown
**Tier**: heavy
**ACCEPTED.**

> I actually wanted this for v0.9. Let’s go ahead and accept the proposal and begin its implementation.
