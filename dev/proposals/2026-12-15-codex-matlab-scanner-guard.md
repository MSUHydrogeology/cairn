# Select the MATLAB reader test when the scanner changes

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-15
**Reviews**: none yet
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Add one function guard to the existing MATLAB reader test so that an edit to the scanner selects it and changes its saved result key.

## Context

The [reader plan](../plans/archive/2026-12-12-function-promise-readers.md) reported that a scanner repair left a failed result current. In [Sweep G, item 3a](../release/evidence/v0.11.1-sweeps-2026-12-14.md#follow-up--december-15-2026), two disposable edits to blank-line handling changed the Promises the reader returned. Neither selected the test or changed its key.

## Proposal

Add `dev.tools._source_analysis.languages.matlab._scan` to the [existing Guards list](../../tests/test_test_graph_matlab_reader.py). Keep `_parsed` because it handles refusals. Keep exercising both through the public reader. The [scanner](../tools/_source_analysis/languages/matlab.py) stays private.

## Rationale

The test already checks the Promises returned by the reader. Naming the function that reads them gives the graph the missing connection. The one added guard must follow that function if it moves.

## Alternatives considered

Doing nothing can leave a stale result current. Guarding the whole file would also select the test for unrelated changes. Exposing the helper or calling it directly adds no evidence about the public result.

## Documentation / doctrine surface

Only Cairn's test declaration changes. No shipped file, rule, expected selection assertion or graph algorithm changes.

## Evidence / verification plan

Repeat both disposable scanner edits against the revised declaration. Check selection and result keys, including an unrelated edit as a control. Run coverage and the selector on the committed change. Use the graph for any selected development test. Add no test.

## Signals the change is wrong

Either scanner edit misses the test, the saved key remains unchanged, or an unrelated function edit reaches the test through this guard.

## Scope delta

Preserved.
