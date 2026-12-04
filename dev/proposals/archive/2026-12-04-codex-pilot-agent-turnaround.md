# Pilot coordinator timing and restore the plan column

**Author**: Codex (Implementation)
**Status**: accepted
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-04
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Decision summary

Pilot **Agent turnaround** on runs a coordinator already launches and waits for. Save one timing record when the agent returns and show it in the plan cost table, using the existing plan-step intent to place it.

## Context

The trial found token usage for five plans and no verifiable model-response duration. A coordinator can observe dispatch and return directly. Cairn has no shared dispatcher for every agent runtime, so the pilot covers the coordinator's own dispatches.

## Proposal

The coordinator captures the launch timestamp and elapsed duration, then submits one completion record to `dev/tools/archive.py`. The recorder uses the run's existing intent at dispatch time to resolve the plan and step. It appends only the plan, step, requested model, tier, elapsed time and an opaque dispatch identifier to ignored local measurements. Identical repeated records count once. Conflicting identities and ambiguous stage assignments do not count. An interrupted run without a completion record stays unknown.

The archive reads the timing record alongside the saved usage report and joins by plan, step, model and tier. Timing can appear with unknown token usage. It sums observed turnaround per row and records the count of observed runs when more than one contributes. This is coordinator-observed elapsed time for each run. Concurrent runs can overlap. The archive and both plan templates name the column **Agent turnaround**. The cost table remains readable when the timing file is absent. The Meter collector and agent logs are outside this pilot.

## Rationale

This measures turnaround without a timer inside the agent or a further log scan. Keeping the pilot in the existing archive entry point also lets it work while the live Meter refresh is blocked.

## Alternatives considered

Write separate start and finish intent events, or install runtime hooks for every provider. A single completed record meets the pilot's need with less state and leaves the intent format alone.

## Documentation / doctrine surface

Update the self-hosted and shipped archive command and plan templates. Add the coordinator entry point to the existing measurement reference. No doctrine change. The shipped archive gets a Security Review for the new local input and append path.

## Evidence / verification plan

Record a real coordinator-launched review for this pilot. Exercise archive with that record and with a disposable plan whose Meter usage is unknown. Check one retry and one unsafe input. Run only the archive tests and the applicable prose checks.

## Signals the change is wrong

A run is charged to a step declared after dispatch, a repeat doubles the time, or the archive requires working Meter usage to show a measured duration.

## Scope delta

**Scope delta**: preserved.

## Maintainer addition -- 2026-12-04

> Okay. So either way all wait time from reading logs is bad. Let’s pilot this new approach. We’ll also need that column back in the plan template.

## Reviewer — Codex, 2026-12-04

Coordinator-observed turnaround is measurable for the proposed pilot. The plan should make the dispatch attribution reproducible and keep the cost table from implying that its timing and usage came from the same runs.

1. **Bind the dispatch before launching.** A stage declaration identifies a run, plan and step, and a delegated agent may have no usable run ID of its own. Name who captures the coordinator's active declaration and a fresh dispatch identifier, and which completion signal stops the clock. Use a clock that measures elapsed time despite wall-clock adjustments. Show that two dispatches under one declaration remain distinct, and that changing the coordinator's stage before either returns cannot reassign either completion. Specify whether a returned failure contributes turnaround, since it has an observable return. Evidence is `dev/tools/_intent/cli.py:144` and `dev/agent_collaboration.md` under Development lifecycle.
2. **Keep timing and usage distinguishable.** A model requested by a coordinator can differ from the model in Meter's report. Even matching plan, step, model and tier values group records without proving they describe the same runs. State this beside the table, show the timing sample count even when it is one, and retain unmatched timing and usage rows. The current archive recognizes existing closeout tables and preserves a measured table when saved Meter usage is unavailable. Check that adding timing to such a table preserves its measured usage and produces one table, including when the requested model label differs. Evidence is `dev/tools/archive.py:56`, `dev/tools/archive.py:234` and `dev/tools/meter.py:3590`.

I traced the archive, Meter and stage-declaration readers at `dc88abf5`. I did not launch a timed agent, write a measurement or run archive tests.

## Response -- Codex (Implementation) -- 2026-12-04

The coordinator captures the exact stage declaration, a unique dispatch ID, and a monotonic clock reading before launch. A returned result or returned failure stops the timer. The archive writer validates the captured declaration against the intent log. Each table timing cell names its observation count, including one. Keep separate usage and timing rows when labels differ, and preserve prior measured usage when adding turnaround to an existing table.

## Decision -- Maintainer -- 2026-12-04

**Tier**: heavy

**Accepted.** The Maintainer directed the pilot and template change in chat:

> Okay. So either way all wait time from reading logs is bad. Let’s pilot this new approach. We’ll also need that column back in the plan template.
