# Which closing steps belong in a full handoff?

**Author**: Codex, Strategy
**Model**: GPT-6.2-Astra, high reasoning
**Date**: 2026-12-07
**Status**: promoted
**Type**: design-exploration
**Surfaces this would feed**: [v0.10.1 step 3](https://github.com/MSUHydrogeology/cairn/blob/v0.10.1/dev/PLANNING.md#v0101) and the two accepted proposals below.

## Summary

The Maintainer accepted [removing the generic upstream question](../../proposals/archive/2026-12-07-codex-remove-redundant-handoff-steps.md) and then [retiring incident tracking](../../proposals/archive/2026-12-07-codex-retire-incident-tracking.md). The assessment below records the evidence and alternatives considered before those Decisions.

## What ran at the time

I traced the [session-end skill](../../../templates/skills/session-end/SKILL.md) through [the session command](../../../templates/skills/_lib/session.py) at `b066e76a1`. The skill translates a request for a full handoff into the owner's `--prepare-handoff`. During that initial command, `_do_handoff_preparation` prints the upstream question and calls `_run_evolution_infer`. The owner then reads reflections, performs the judgment steps and commits the handoff. The Maintainer's separate terminal command, `--handoff`, calls `_do_full_handoff`. On the successful path it repeats both outputs under the lock **after** pruning. Reflection-only runs reach neither. A guarded dry run previews the tracker check and returns before either output. Preparation with `--dry-run` still reaches both.

The wrapper calls its sibling checker if installed and reports its output as advisory. It does not read a backlog. Commit `e0b83b939` retired the local list of proposed improvements and the checker's backlog count. Both session headings still advertise that count. I compared committed Git blobs for the session code, checker and session-end skill. Each shipped file matches its copy in Cairn's own installation. The tracker module ships the standalone checker by default and documents direct use. Both were in the default-on module templates at `b066e76a1`.

## Evidence for the tracker check

The checker suggests considering a rule change when one event class has at least two reported `occurred` rows within the tracker's chosen window. It cannot verify the original evidence or detect missing reports. At the time of the assessment, the owner migrated qualifying incidents before reflections were pruned. The work-intents hook could also write rows for certain conflicts. The checker read rows from either source. The module guidance and published handoff method at `b066e76a1` describe those inputs.

The Maintainer's December 5 run recorded four trackers with no in-window incident and six other measurement files skipped (`a70acc9ce`). An earlier handoff also recorded a quiet check (`a26a180b2`). I counted three tracked Markdown files in the default discovery directory with an `## Incidents` heading at `b066e76a1`. They contain one `occurred` row dated June 12, two `historical` rows dated June 12, and no rows in the Maintainer-view tracker. Comparing a committed tree with a working-directory run cannot identify the fourth tracker or establish its history. The [historical snapshot](../../release/README.md#historical-snapshot) identifies the three files.

Issue 15 exposed a real cost of hiding detail. Discovery had silently skipped a file with an unexpected table shape and printed a clean result. Repairs `32c8be94a` and `2ea3f8697` distinguish evaluated trackers, skipped files, and trackers the reader could not evaluate. The checker integration tests at `b066e76a1` exercised a positive recurrence, exclusions, malformed inputs, empty discovery and an installed copy. Those examples establish intended behavior. The tracked handoffs I examined supply no case where this checker triggered a proposal.

## Evidence for the upstream prompt

The session command prints a question. It neither creates a draft nor files an issue. Cairn's August ledger-retirement commit records two adopting projects sending candidates to Cairn issues, including issues 9–13, 17 and 18. It explicitly retained the standing question. Those reports came from the former ledgers (`e0b83b939`). The later Maintainer direction requires using the drafts folder when a task finds a problem (`b5302442d`).

I checked the tracked contents and path history of [the drafts folder](../../upstream/README.md) through `b066e76a1`. It contains instructions, templates and an archive placeholder. I found no committed report draft there. I also searched subjects and bodies of the 23 reachable commits whose subjects begin with “Handoff” or “Goodnight” for the checker name, rate-limit gate, fold-back or upstream-filing language. The search found the known August 19 quiet result. I found no filing attributed to the current question. Private handoffs, external trackers and adopter repositories could contain other outcomes. I did not inspect those, run either handoff mode, or run tests.

## Recommendation and alternatives

1. **On-demand check.** At the time of the assessment, the owner could run the standalone command once before the handoff commit. Its output reported recurrence and incomplete reads. This alternative still depended on recording qualifying incidents. The retirement Decision closed it.
2. **Retire the unconditional question from both commands.** The published method already lets a project configure capture in its own Goodnight routine. Cairn's [custom routine](../../rules/custom_session_routines.md) specifies a usage report. It has no capture step. A project that wants the reminder can ask its owner to consider portable improvements before the handoff commit. An empty capture succeeds. A concrete Cairn or dependency problem still triggers the [outward-report duty](../../agent_collaboration.md#outward-reports). Keep the [publication protocol](../../upstream/foldback.md#publication-protocol), including duplicate checks, screening the full public payload and approval for the actual report and destination. Reflection-derived sharing still requires the Maintainer's request and leaves filing to the person. Other Cairn issues can be filed by an agent after individual approval. A human submits a Cairn pull request.

Leaving both steps alone repeats them after the owner has finished. On-demand use relies on the owner choosing to check for recurrence after migrating incidents. Retiring the generic question costs an unconfigured project its reminder. A real filing prompted by it would be grounds to reconsider that trade-off.

## What required a proposal

The accepted proposals cover the shipped routine, its instructions, previews and checks. [Preparation and prune tests](../../../tests/test_session_failsafe.py) · [Session-mode tests](../../../tests/test_session_routines.py)

The change would alter the behavior of a shipped Python template, which calls for heavy review under the [protected-surface rule](../../rules/protected-surfaces.md). Preserve owner designation, locking, the Meter refresh, pruning and encoded child diagnostics. Retain the independently triggered [binding and display checks](../../../tests/test_session_binding_gate_and_printing_hold.py). This note settles the assessment only.
