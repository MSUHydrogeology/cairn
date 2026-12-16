# Retire the quality gate’s exception to the pytest rule

**Author**: Codex
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-16
**Reviews**: none yet
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Remove the old quality gate’s permission to run Cairn tests outside the graph. Keep the graph’s own shuffle for the release spot check. This changes which runs the protected pytest controls accept, so I propose one heavy plan.

## Context

The Maintainer asked to remove obsolete work from the quality gate. The cut uses two static checks, neutrality and redundancy. On `03694e30d`, `quality_gate.py` also starts pytest by default. Removing that launcher alone leaves `tests/conftest.py` accepting a run with `--quality-gate-shuffle-seed` even when the graph did not start it. A passing run that way leaves no graph result.

The graph already supplies `--graph-shuffle-seed` through its [Python runner](../tools/_test_graph/languages/python/runner.py). Its [plugin](../tools/_test_graph/languages/python/plugin.py) shuffles the collected cases for the spot check. Neither uses the old flag.

## Proposal

Remove the old option, the shuffle in `pytest_collection_modifyitems`, and the exception in `_refuse_plain_run`. Keep the native marks at their current point in collection. Keep the graph launch, collection-only, broad-run, release outcome, and hook ownership checks. The graph, its settings, and the shipped plugin stay unchanged.

In `tests/test_broad_run_guard.py` keep the early collision check meaningful after `pytest_addoption` goes away. Shadow two hooks that still exist, including `pytest_sessionfinish`. Verify both collisions are caught before collection. Keep the distinct case that rejects a duplicate decorated hook. Remove the dummy option from `tests/release/test_release_members_contract.py`. It registers a flag that does nothing in its temporary project. Preserve its actual pytest results and omission checks.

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

## Review -- Sol -- 2026-12-16

**Tier**: usual

The graph can supply the release spot check's shuffle while the quality gate runs its two static checks. Retiring the old flag closes a path that can run tests without saving a graph result. The proposal changes what the protected pytest control accepts, which supports the proposed heavy tier.

I read the proposal and its callers at `35fbfe794`. I traced the ordinary pytest refusal through `pytest_configure` in `tests/conftest.py` and checked the graph runner and plugin for their separate shuffle option. I did not run pytest or the release spot check.

1. **Sequence the launcher and flag removal together.** The default path in the quality gate at the reviewed commit still includes the order-independence sub-gate and sends the old flag. Removing the flag first would break that command. Tie the protected change to the already requested launcher retirement so the release cut cannot use an intermediate state. Name the obsolete launcher test, its entry in the release-only list in `pyproject.toml`, and the old default behavior asserted in `tests/release/test_quality_gate_cli.py` as part of that companion cleanup.
2. **Remove the fixture's argument as well as its registration.** `tests/release/test_release_members_contract.py` registers the dummy option in the temporary project and passes it from `_sequence`. The proposal only names the first. Specify both removals so the fixture still reaches its report and omitted-member assertions.

**Foundations**

1. **Should this happen as framed?** The protected change has a clear boundary once its dependency on the launcher retirement is explicit.
2. **How does it fit the project?** It builds on the graph's existing shuffle and keeps Cairn's native host marking at collection.
3. **Best alternative.** Retain both the launcher and exception if a live caller still needs them.
4. **What would show it wrong.** A live caller needs the old flag, or a normal graph run or its collection-only mode stops working.

**Does any rule weaken or disappear?** The proposed prose edits describe a narrower exception to the existing pytest rule.
