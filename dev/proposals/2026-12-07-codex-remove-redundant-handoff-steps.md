# Remove the generic upstream-filing question from handoff

**Author**: Codex, Strategy (GPT-6.2-Astra)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-07
**Rules that apply**: [protected surfaces](../rules/protected-surfaces.md), [testing](../rules/testing.md).

## Decision summary

Remove the generic question about filing improvements upstream from handoff preparation and the guarded prune. Projects can still configure their own reminder, and agents still draft reports when they find a problem. The incident-tracker check continues to run in both modes.

## Context

The owner sees the question during preparation. The Maintainer sees it again in the terminal after pruning and after the owner has committed the handoff. Neither question creates a draft. The [published method](../../docs/methodology/session-routines.md#goodnight-foldback-capture) already makes this search for portable improvements a project choice. The [assessment](../strategy/2026-12-07-codex-handoff-closing-steps.md) found no filing attributed to the question among the tracked handoffs examined. I have no measure of how often adopters act on it.

The tracker has a separate function. It reads dated incident rows and reports recurrence of the same event class within a tracker's window. The default threshold is two reported occurrences. The December 5 run recorded four trackers evaluated and six files skipped (`a70acc9ce`). The [existing checker tests](../../tests/integration/test_evolution_infer.py) include a positive recurrence and an excluded prevented incident. A quiet run does not measure whether the check is useful across projects.

## Proposal

Remove the unconditional question and its explanatory comments from `_do_handoff_preparation` and `_do_full_handoff` in [the shipped session command](../../templates/skills/_lib/session.py) and [its installed copy](../tools/session.py). Keep the copies byte-identical. Both routines continue to call the tracker with their existing previews, output and error handling. The existing owner designation, lock, heartbeats, active-intent read, Meter refresh and pruning sequence continue to apply.

A project can place a reminder in its Goodnight routine and ask the owner to consider improvements before committing the handoff. An agent who finds a Cairn or dependency problem still follows the [outward-report duty](../agent_collaboration.md#outward-reports). The [publication protocol](../upstream/foldback.md#publication-protocol) requires screening and explicit approval of the actual report and destination. The session skill retains its rules for sharing a lesson from a private reflection.

## Rationale and alternatives

Removing both questions lets each project choose when a general search for improvements earns the owner's time. Keeping one question during preparation would avoid repeating it after the handoff but would still prompt projects that never chose that practice. Keeping both preserves a cue that may help an unconfigured project remember a useful improvement. A documented filing that depended on that cue would justify reconsideration.

## Documentation and doctrine surface

Correct the one preparation description in [the shipped skill](../../templates/skills/session-end/SKILL.md) and [its installed copy](../../.agents/skills/session-end/SKILL.md) that promises a capture prompt. Keep the skill's separate directions for project-configured capture, the tracker module's migration instructions, and the published method. Record the adopter-visible change at normal closeout.

## Evidence and verification plan

Update the two [session-mode tests](../../tests/test_session_routines.py) only where they assert the retired question and remove the corresponding assertion in the [real command test](../../tests/test_session_failsafe.py). Preserve independent checks for the existing session modes, tracker output, and actual prune behavior. Through the two public commands in a disposable checkout, verify that the generic filing question is absent while the preparation preview and successful guarded prune still identify their real work. Use the existing tests and a direct output check. Run the prose gates and compare both pairs of shipped and installed files.

A one-chunk heavy plan gets Internal and Internal Security Review at the plan stage because the shipped Python session template changes behavior. Verify by inspecting the diff that the edit removes only the message and its promise. The tracker wrapper, protected tests, native roster, policy digest and certification requirements stay intact. I read the code, tests and recorded observations. I ran no live handoff or tests for this revision.

## Scope delta

**Scope delta**: lost — the initial draft proposed retiring both automatic tracker launches. **disposition**: accept. The Maintainer asked to understand the check's function and use before deciding its future. This revision withdraws that proposed removal, its native-test cuts and the associated manifest changes. The separate tracker assessment supplies the evidence for that decision.

## Signals the change is wrong

A supported command still asks the generic question, a project loses its configured capture or approval route, or the edit changes tracker execution or a pruning safeguard.
