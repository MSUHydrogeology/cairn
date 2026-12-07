# Remove redundant handoff closing steps

**Author**: Codex, Strategy (GPT-6.2-Astra)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-07
**Rules that apply**: [protected surfaces](../rules/protected-surfaces.md), [testing](../rules/testing.md), [certifying runs](../rules/certifying-runs.md).

## Decision summary

Remove the automatic incident-tracker check and the generic upstream-filing question from handoff preparation and pruning. Owners can use the installed tracker command when they need its result, and projects can choose whether their routine prompts for improvements.

## Context

The December 5 handoff read four trackers, found no reported incident in their windows and listed six other files as skipped (`a70acc9ce`). The command also advertises a backlog check that Cairn retired in `e0b83b939`. Preparation performs the check before the owner records incidents. The prune repeats it after the owner has committed the handoff. I traced both calls in the [session command](../../templates/skills/_lib/session.py). The [assessment](../strategy/2026-12-07-codex-handoff-closing-steps.md) found no filing attributable to the current question in the handoff commits examined. Neither finding measures use across adopters.

## Proposal

1. In `_do_handoff_preparation` and `_do_full_handoff`, remove the calls to `_run_evolution_infer`, their previews, output headings, obsolete backlog comments and the unconditional upstream question. Delete the unused wrapper in both session copies. Keep the preparation preview of actual prune operations and the only destructive path behind owner designation, the handoff lock, the active-intent read and the pre-prune Meter refresh. Keep the existing lock heartbeats around surviving operations, fallback behavior, safe interpreter selection and output handling.
2. Keep incident migration. A designated owner records qualifying incidents as the module directs. When the owner needs to evaluate recurrence, they can then run `python dev/tools/evolution_infer.py` once before the handoff commit. Preserve its installation, existing reports, reporting limitations and error behavior. This is an on-demand command. The proposal adds no automatic run, flag, report, ledger or tracking of lost reflections.
3. Keep optional capture in the project's Goodnight routine. A concrete Cairn or dependency problem still triggers a draft. Preserve private reflection handling and the [publication protocol](../upstream/foldback.md#publication-protocol), including approval of each report and destination. The local outstanding-reflections rule shipped separately in `ee9fb6bc7`.

## Rationale and alternatives

Projects can already choose what to capture and when to consult the tracker. Removing the two launches avoids running a child twice and leaves the useful read available after migration. A single automatic launch during initial preparation would still miss newly migrated rows. Keeping both steps preserves an unsolicited reminder for an unconfigured project, at the cost of repeating it after the owner can act. An owner might miss a recurrence or a shareable improvement without these reminders.

## Documentation and doctrine surface

Update [the shipped skill](../../templates/skills/session-end/SKILL.md), [its installed copy](../../.agents/skills/session-end/SKILL.md), the [shipped tracker module](../../templates/modules/default-on/incident-trackers.md) and its [local guidance](../modules/incident-trackers.md). Correct command help and both session copies where they promise the retired actions. Keep the session twins byte-identical. The [published method](../../docs/methodology/session-routines.md) already describes project-configured capture and incident migration. Its rule, the recurrence threshold, and the outward-draft duty still apply. Record the adopter-visible change at the normal changelog and board closeout.

## Evidence and verification plan

**Public behavior.** Adapt the existing [preparation and prune tests](../../tests/test_session_failsafe.py) and [session-mode tests](../../tests/test_session_routines.py). In a disposable checkout with a detectable stand-in for the tracker, verify that preparation and a successful guarded prune never launch it or promise either retired action. Check the actual prune preview and results, the reflection-only default and the marker refusal. Keep the earlier pre-prune Meter failure and ordering checks in [the containment tests](../../tests/test_session_writes_contained.py), removing their obsolete wrapper stub. Read the existing [standalone checker coverage](../../tests/integration/test_evolution_infer.py), including positive recurrence and incomplete reads.

**Security Review at plan stage.** Before removing any protected case, map it to the deleted executable route and show that every surviving route still has its original guard. At `bba3ad205` I counted 11 wrapper-specific POSIX IDs in [the native test roster](../../tests/security_manifest.py). They cover one launch error, two stream exit statuses, four line-break cases, strict decoding of malformed stdout and successful-child stderr, UTF-8 mode, and a deliberately bypassed encoder. Remove only those cases and corresponding branches from [the binding and terminal tests](../../tests/test_session_binding_gate_and_printing_hold.py) once cleared. Retain both intent-list and intent-prune variants, their native platform requirements, binding checks and the security-family registration.

Recompute the roster's `NATIVE_ONLY_POLICY_ID` from the exact surviving IDs. Compare the before/after set and exercise collection and the existing [release policy reader](../release/check_release_test_members.py). Preserve historical certification evidence and all independent triggers. A focused run on a native POSIX host must exercise the surviving real-child checks, including the planted raw-output case. Follow the normal graph and prose gates. I read source, tests and tracked records only for this proposal.

## Signals the change is wrong

Stop if an installed handoff can still launch the tracker, a removed native case also guards a surviving route, a surviving case can newly skip, or the roster accepts a stale ID. Reconsider the reminder if a project identifies a concrete filing or recurrence it would have missed and cannot cover through its existing routine.
