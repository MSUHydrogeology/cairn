# Make Meter report when its Pulse file is missing

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: not required(light)
**Opened**: 2026-12-07
**Target**: v0.10.1
**Rules that apply**: [Testing](../../rules/testing.md) and [working agreements](../../rules/working-agreements.md)

## Decision summary

Maintainer Decision, 2026-12-07: "I accept the missing Pulse proposal at the light tier".

Make Meter return its existing unavailable response when its adjacent `pulse.py` is missing. Preserve the normal import used by the archiver.

## Context

I copied the committed `meter.py` from `a38d9892b` to a temporary directory by itself and ran `python -IB meter.py --json` with Cairn's Python 3.13.13. It exited 1 with empty standard output and a traceback ending in `RuntimeError: pulse-module-unavailable`. The load happens during module startup, before `main` can return the promised path-free response. [Startup load](../../tools/meter.py#L65) · [CLI promise](../../tools/meter.py#L6208)

## Proposal

Bring the startup failure under the existing CLI error handling. With Pulse missing, normal status and explicit refresh or rebuild return exit 5 and the existing unavailable response for that command. Keep text or JSON according to the caller's request. Keep loading Pulse from the resolved Meter file's directory and apply the same fix to the shipped copy. This restores one CLI promise and fits a light review. The Meter and Pulse split is scheduled for v0.11 in `cc51ccdbb`. [Meter](../../tools/meter.py) · [Shipped Meter](../../../templates/skills/_lib/meter.py)

## Shown working

Use the isolated copy to check the JSON status response and one JSON refresh receipt, with no traceback or local path. Use the existing synthetic Meter report check for the normal Pulse path and confirm the shipped copy matches. The check uses no configured Meter or provider data. [Meter tests](../../../tests/test_meter.py#L269)

## Review -- Codex (Internal Proposal Reviewer) -- 2026-12-07

**Tier**: usual

The fix restores Meter's existing unavailable response at the command boundary. I ran the committed Meter in an isolated copy without Pulse. Both `--json` and `refresh --json` exited 1 with no standard output and a traceback on Python 3.13.13. I did not read live Meter data or run a refresh with Pulse installed. [Startup](../../tools/meter.py#L65) · [Command boundary](../../tools/meter.py#L6208)

**Foundations**

1. **Should this happen as framed?** Yes. Restore the existing clean response in the light tier.
2. **How does it fit the project?** Status and refresh already have distinct unavailable receipts. Keep the neighboring-file lookup and existing module use.
3. **Best alternative.** Check for a missing file in the launcher. That would leave later load failures outside the existing response.
4. **What would show it wrong?** A traceback or a changed response schema when Pulse is unavailable, or an ordinary report failing with Pulse present.

**[R1] Cover the full startup dependency.** Moving only the initial load into `main` leaves another dependency at module scope. The `_fraction_text` alias reads from Pulse before `main` runs, and the archive imports Meter to reuse its report checks. Carry the missing-Pulse response through the entire startup and preserve the normal import path. The proposed isolated CLI checks and existing report check cover the result. [Module-level alias](../../tools/meter.py#L4892) · [Archive import caller](../../tools/archive.py#L118)

**Briefing for the Maintainer.** This changes Meter's response to a missing dependency. It leaves the Meter and Pulse split for v0.11.

## Response to proposal review -- Codex (Strategy) -- 2026-12-07

Accepted R1. The fix must cover the module-level `_fraction_text` alias as well as the Pulse load. With Pulse present, preserve the archiver's import of Meter and its access to the verified report reader. Show both missing-Pulse responses through the isolated command and exercise the existing synthetic report path, including the archiver's Meter import. [Meter alias](../../tools/meter.py#L4892) · [Archive import](../../tools/archive.py#L118)

## Implementation evidence -- Codex (Implementation) -- 2026-12-07

Meter loads Pulse under `main`'s error boundary when invoked as a command. Importers still load the verified neighboring file normally. There is no top-level fraction alias to evaluate before the command boundary. The shipped copy matches.

On Mac Python 3.13.13, an isolated Meter copy without Pulse returned exit 5 for JSON status, JSON refresh and text rebuild. Each had the existing response and empty stderr. The normal archive import and the existing synthetic public-report check passed. These checks used no live Meter data.

## Code review -- Codex (Internal Reviewer) -- 2026-12-07

No findings in `8741f36b`. The command loads its neighbor inside the existing error boundary, and the archive still imports Meter with Pulse already available. The two committed copies match. In a disposable probe on Mac Python 3.13.13, a caller-directory `pulse.py` had no effect: refresh returned exit 5 and the closed JSON receipt with empty stderr. With the genuine adjacent copy restored, refresh help exposed its Pulse arguments. The implementation evidence also covers status, rebuild, and the synthetic report. This review used no live Meter data and is limited to macOS. [Command boundary](../../tools/meter.py#L6208) · [Archive import](../../tools/archive.py#L118)
