# Retire the quality gate’s exception to the pytest rule

**Author**: Codex
**Status**: accepted
**Tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-16
**Reviews**: proposal usual 9cadf7604 (Sol, 2026-12-16)
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Decision summary

Remove the old quality gate’s permission to run Cairn tests outside the graph. Keep the graph’s own shuffle for the release spot check. This changes which runs the protected pytest controls accept, so I propose one heavy plan.

## Context

The Maintainer asked to remove obsolete work from the quality gate. The cut uses two static checks, neutrality and redundancy. On `03694e30d`, `quality_gate.py` also starts pytest by default. Removing that launcher alone leaves `tests/conftest.py` accepting a run with `--quality-gate-shuffle-seed` even when the graph did not start it. A passing run that way leaves no graph result.

The graph already supplies `--graph-shuffle-seed` through its [Python runner](../../tools/_test_graph/languages/python/runner.py). Its [plugin](../../tools/_test_graph/languages/python/plugin.py) shuffles the collected cases for the spot check. Neither uses the old flag.

## Proposal

Remove the old option, the shuffle in `pytest_collection_modifyitems`, and the exception in `_refuse_plain_run`. Keep the native marks at their current point in collection. Keep the graph launch, collection-only, broad-run, release outcome, and hook ownership checks. The graph, its settings, and the shipped plugin stay unchanged.

Remove the launcher first. Its default becomes the same two checks the cut already runs. Retire `test_quality_gate_order_independence.py` and its release-only entry in `pyproject.toml`. Update the default in `test_verification_boundaries.py` and retain the report check from `test_quality_gate_cli.py` using static findings. Finish both changes before any return to the cut.

In `tests/test_broad_run_guard.py` keep the early collision check meaningful after `pytest_addoption` goes away. Shadow two hooks that still exist, including `pytest_sessionfinish`. Verify both collisions are caught before collection. Keep the distinct case that rejects a duplicate decorated hook. Remove both the dummy option registration and the argument passed by `_sequence` in `tests/release/test_release_members_contract.py`. Preserve its actual pytest results and omission checks.

## Rationale

One component already owns the shuffle that Cairn uses. Removing the second path also removes a way to lose test results. The cost is a common pytest setup change, which can make many saved test results stale.

## Alternatives considered

Leaving a hidden flag keeps the exception indefinitely. Sending the quality gate through the graph would create a second command for work the existing spot check already does.

## Documentation / doctrine surface

Correct the description in `tests/README.md` and the hook promises. No change to the rules for adopters or the release procedure. This is a developer control in Cairn.

## Evidence / verification plan

Use the existing broad-run and native-mark checks through the selector. On a disposable suite, pass the old flag and confirm that no test body runs. Check a normal graph launch and collection only. Inspect the release fixture for unchanged checks and leave release-only suites to the cut. Do not run a spot check. No scientific result changes.

## Signals the change is wrong

A plain pytest run starts a test, a normal graph run fails, host marks change, a shadowed hook escapes detection, or a release omission is accepted.

## Scope delta

Preserved. This proposal covers the protected control and its fixtures. Removing the separate launcher and converting the quality gate’s exception list to data are already requested.

## Review outcomes

1. Taken. Remove the launcher and its obsolete test first. Keep the report and default-command checks. The protected change follows before resuming the cut.
2. Taken. Remove both uses of the dummy option in the temporary release project.

## Decision -- Maintainer -- 2026-12-16

**Tier**: heavy

**ACCEPTED.** The Maintainer's words, verbatim:

> "Accept at heavy tier and remove the exception"
