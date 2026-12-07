# Which closing steps belong in a full handoff?

**Author**: Codex, Strategy
**Model**: GPT-6.2-Astra, high reasoning
**Date**: 2026-12-07
**Status**: settled
**Type**: design-exploration
**Surfaces this would feed**: [v0.10.1 step 3](../PLANNING.md) and a possible proposal on the full-handoff routine.

## Summary

**Change the tracker check.** The designated owner should check for repeated incidents once, after recording incidents from the reflections and before committing the handoff. Give the owner a short result on a quiet day and the details needed to act on a finding or a read failure.

**Retire the unconditional upstream prompt.** Keep drafting when someone finds a problem and keep the optional project practice of looking for improvements worth sharing. The Maintainer can adopt either recommendation separately.

## What runs today

I traced the [session-end skill](../../templates/skills/session-end/SKILL.md) through [the session command](../../templates/skills/_lib/session.py) at `b066e76a1`. The skill translates a request for a full handoff into the owner's `--prepare-handoff`. During that initial command, `_do_handoff_preparation` prints the upstream question and calls `_run_evolution_infer`. The owner then reads reflections, performs the judgment steps and commits the handoff. The Maintainer's separate terminal command, `--handoff`, calls `_do_full_handoff`. On the successful path it repeats both outputs under the lock **after** pruning. Reflection-only runs reach neither. A guarded dry run previews the tracker check and returns before either output. Preparation with `--dry-run` still reaches both.

The wrapper calls its sibling checker if installed and reports its output as advisory. It does not read a backlog. Commit `e0b83b939` retired the local list of proposed improvements and the checker's backlog count. Both session headings still advertise that count. I compared committed Git blobs for the session code, checker and session-end skill. Each shipped file matches its copy in Cairn's own installation. The tracker module ships the [standalone checker](../../templates/modules/default-on/evolution_infer.py) by default and also documents direct use. [Module contract](../../templates/modules/default-on/incident-trackers.md)

## Evidence for the tracker check

The checker suggests considering a rule change when one event class has at least two reported `occurred` rows within the tracker's chosen window. It cannot verify the original evidence or detect missing reports. The owner still migrates qualifying incidents before reflections are pruned. The work-intents hook can also write rows for certain claim conflicts. The checker reads rows from either source. [Module guidance](../modules/incident-trackers.md) · [Published handoff method](../../docs/methodology/session-routines.md)

The Maintainer's December 5 run recorded four trackers with no in-window incident and six other measurement files skipped (`a70acc9ce`). An earlier handoff also recorded a quiet check (`a26a180b2`). I counted three tracked Markdown files in the default discovery directory with an `## Incidents` heading at `b066e76a1`. They contain one `occurred` row dated June 12, two `historical` rows dated June 12, and no rows in the Maintainer-view tracker. Comparing a committed tree with a working-directory run cannot identify the fourth tracker or establish its history. [Attestation failures](../measurement/attestation-replay-failures.md) · [Review deviations](../measurement/review-floor-deviations.md) · [Maintainer-view misses](../measurement/maintainer-view-misses.md)

Issue 15 exposed a real cost of hiding detail. Discovery had silently skipped a file with an unexpected table shape and printed a clean result. Repairs `32c8be94a` and `2ea3f8697` distinguish evaluated trackers, skipped files, and trackers the reader could not evaluate. The [integration tests](../../tests/integration/test_evolution_infer.py) exercise a positive recurrence, exclusions, malformed inputs, empty discovery and an installed copy. Those examples establish intended behavior. The tracked handoffs I examined supply no case where this checker triggered a proposal.

## Evidence for the upstream prompt

The session command prints a question. It neither creates a draft nor files an issue. Cairn's August ledger-retirement commit records two adopting projects sending candidates to Cairn issues, including issues 9–13, 17 and 18. It explicitly retained the standing question. Those reports came from the former ledgers (`e0b83b939`). The later Maintainer direction requires using the drafts folder when a task finds a problem (`b5302442d`).

I checked the tracked contents and path history of [the drafts folder](../upstream/README.md) through `b066e76a1`. It contains instructions, templates and an archive placeholder. I found no committed report draft there. I also searched subjects and bodies of the 23 reachable commits whose subjects begin with “Handoff” or “Goodnight” for the checker name, rate-limit gate, fold-back or upstream-filing language. The search found the known August 19 quiet result. I found no filing attributed to the current question. Private handoffs, external trackers and adopter repositories could contain other outcomes. I did not inspect those, run either handoff mode, or run tests.

## Recommendation and alternatives

1. **Run the tracker check once during the owner's work.** The initial preparation command should gather the reflection list and prune preview. After the owner reads the reflections and migrates qualifying incidents, have the owner invoke the installed checker once before the handoff commit. This puts a newly entered second occurrence in front of the person who can act. Remove both current automatic calls and the obsolete backlog heading. Preserve safe interpreter selection and display of project-controlled output. A quiet owner summary should give counts read and skipped and say it covers reported rows. Distinguish a missing checker, zero evaluated, an unreadable tracker and a recurrence. Keep reasons, tracker names for findings or failures, and the full standalone report including skipped filenames. Direct use remains available between handoffs. A project that runs only the prune would need the standalone check to get the same advice.
2. **Retire the unconditional question from both commands.** The published method already lets a project configure capture in its own Goodnight routine. Cairn's [custom routine](../rules/custom_session_routines.md) specifies a usage report. It has no capture step. A project that wants the reminder can ask its owner to consider portable improvements before the handoff commit. An empty capture succeeds. A concrete Cairn or dependency problem still triggers the [outward-report duty](../agent_collaboration.md#outward-reports). Keep the [publication protocol](../upstream/foldback.md#publication-protocol), including duplicate checks, screening the full public payload and approval for the actual report and destination. Reflection-derived sharing still requires the Maintainer's request and leaves filing to the person. Other Cairn issues can be filed by an agent after individual approval. A human submits a Cairn pull request.

Leaving both steps alone preserves the tested routine but repeats them after the owner has finished. Running the checker only on demand saves even the one read but relies on someone remembering a recorded recurrence. Retiring the generic question costs an unconfigured project its reminder. A real filing prompted by it would be grounds to reconsider that trade-off.

## What needs a proposal

A separately accepted proposal must change the shipped routine and its earlier handoff contract. Coordinate with step 3's unread-reflections proposal on when the owner has received the list and migrated incidents. The closing-step change can follow that ordering without granting authority to implement either proposal. Cover the session twins, installed skill and module guidance, CLI manifests, published method and the tests that require both prompts today. [Preparation and prune tests](../../tests/test_session_failsafe.py) · [Session-mode tests](../../tests/test_session_routines.py)

The change would alter the behavior of a shipped Python template, which calls for heavy review under the [protected-surface rule](../rules/protected-surfaces.md). Preserve owner designation, locking, the Meter refresh, pruning and encoded child diagnostics. Retain the independently triggered [binding and display checks](../../tests/test_session_binding_gate_and_printing_hold.py). This note settles the assessment only.
