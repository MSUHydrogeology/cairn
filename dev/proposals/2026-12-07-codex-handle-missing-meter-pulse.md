# Make Meter report when its Pulse file is missing

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: light
**Plan review**: not required(light)
**Opened**: 2026-12-07
**Target**: v0.10.1
**Rules that apply**: [Testing](../rules/testing.md) and [working agreements](../rules/working-agreements.md)

## Decision summary

Make Meter return its existing unavailable response when its adjacent `pulse.py` is missing.

## Context

I copied the committed `meter.py` from `a38d9892b` to a temporary directory by itself and ran `python -IB meter.py --json` with Cairn's Python 3.13.13. It exited 1 with empty standard output and a traceback ending in `RuntimeError: pulse-module-unavailable`. The load happens during module startup, before `main` can return the promised path-free response. [Startup load](../tools/meter.py#L65) · [CLI promise](../tools/meter.py#L6208)

## Proposal

Bring the startup failure under the existing CLI error handling. With Pulse missing, normal status and explicit refresh or rebuild return exit 5 and the existing unavailable response for that command. Keep text or JSON according to the caller's request. Keep loading Pulse from the resolved Meter file's directory and apply the same fix to the shipped copy. This restores one CLI promise and fits a light review. The Meter and Pulse split is scheduled for v0.11 in `cc51ccdbb`. [Meter](../tools/meter.py) · [Shipped Meter](../../templates/skills/_lib/meter.py)

## Shown working

Use the isolated copy to check the JSON status response and one JSON refresh receipt, with no traceback or local path. Use the existing synthetic Meter report check for the normal Pulse path and confirm the shipped copy matches. The check uses no configured Meter or provider data. [Meter tests](../../tests/test_meter.py#L269)
