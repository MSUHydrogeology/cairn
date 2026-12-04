# Pilot coordinator timing and restore the plan column

**Author**: Codex (Implementation)
**Status**: awaiting-review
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
