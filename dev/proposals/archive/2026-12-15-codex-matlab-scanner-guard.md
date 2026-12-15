# Select the MATLAB reader test when the scanner changes

**Author**: Codex (Strategy)
**Status**: accepted
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-15
**Reviews**: proposal usual 4e1e5eda0 (Sol, 2026-12-15)
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Decision summary

Add one function guard to the existing MATLAB reader test so that an edit to the scanner selects it and changes its saved result key.

## Context

The [reader plan](../../plans/archive/2026-12-12-function-promise-readers.md) reported that a scanner repair left a failed result current. In [Sweep G, item 3a](../../release/evidence/v0.11.1-sweeps-2026-12-14.md#follow-up--december-15-2026), two disposable edits to blank-line handling changed the Promises the reader returned. Neither selected the test or changed its key.

## Proposal

Add `dev.tools._source_analysis.languages.matlab._scan` to the [existing Guards list](../../../tests/test_test_graph_matlab_reader.py). Keep `_parsed` because it handles refusals. Keep exercising both through the public reader. The [scanner](../../tools/_source_analysis/languages/matlab.py) stays private.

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

## Review -- Sol -- 2026-12-15

**Tier**: usual

The existing MATLAB reader test should become due again when the scanner changes how it reads Promises. I read the proposal at `b49267199`, the public reader path and assertions, and the recorded Sweep G probes. I ran no tests or probes.

1. **Should this happen as framed?** The public test asserts which comments become Promises. Its current guard names `_parsed`, which calls `_scan` and handles refusals. Sweep G 3a records that the two scanner changes reached neither selection nor the saved result key with that guard alone.
2. **How does it fit the project?** The testing rule calls for naming a function whose behavior an assertion depends on, including through a public entry point. Adding `_scan` preserves the refusal guard and the existing assertions. The protected-surface rule requires a Maintainer Decision for the selection change.
3. **Best alternative.** A whole-file guard would also catch the scanner changes, at the cost of selecting this test for unrelated edits in the MATLAB reader module.
4. **What would show it wrong.** Either recorded scanner change fails to select the test or leaves its key unchanged, or an edit to a function outside the existing guards selects this test through the new declaration. The proposed replay and unrelated-function control cover those cases.

## Decision -- Maintainer -- 2026-12-15

**Tier**: light

**ACCEPTED.** The Maintainer approved the narrow guard proposed for Sweep G item 3a.

> "Go ahead and handle 3a how you think is best."

## Implementation verification -- Codex -- 2026-12-15

I added one guard in `dd919af53`. In disposable in-memory trees using the committed files, each blank-line fault selected only the MATLAB reader test and changed its saved result key. Editing the refusal wrapper also selected the test and changed its key. Editing the unrelated package-name helper did neither.

With Cairn Python 3.13.13 on Mac, `test_graph.py coverage df7abddb8 dd919af53` exited 0 and reported the changed test. For that same range, `select` chose the two files below. The first launch could not create a private checkout and recorded nothing. With checkout access, I ran

```sh
python -B dev/tools/test_graph.py run --files tests/test_test_graph_matlab_reader.py tests/unit/test_test_graph_select.py
```

The graph recorded both files green. All 124 cases passed. No MATLAB executable was needed. I ran no other host or release suite.
