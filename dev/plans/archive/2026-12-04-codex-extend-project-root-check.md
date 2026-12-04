# Plan: Extend the project-root layout check

**Source proposal**: [Project-root check extension](../../proposals/archive/2026-12-03-codex-extend-project-root-check.md)
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-04
**Rules that apply**: dev/rules/conventions.md, dev/rules/protected-surfaces.md, dev/rules/testing.md

## Build summary

Extend the existing check for three forms of directory-depth counting and replace fragile lookups where an existing root is available.

## What exists

`tests/check_cairn.py` checks installed sources for literal `parents[N]`, chained `.parent.parent`, and nested `dirname`. Tests have `tests/_repo_root.py`. Installer and release tools also have explicit roots and verified entry points.

## The work

- After the release move, inventory those three forms in tracked tests, installer files and release tools at their final paths. Audit the callers against the snapshot cited in the proposal. Separate conventional checkout lookups from file-relative operations, test fixtures and independent trust checks.
- Reuse the test helper for conventional test lookups. Carry a root already established by the calling installer or release entry into its affected code. Keep protected proofs and standalone entry behavior intact. Record necessary path-specific exceptions in the existing allowlist with their reasons rather than changing a protected trust rule.
- Extend the existing scanner and its messages to the final folders. Describe the three recognized forms in the scanner promise and local conventions. Keep any additional detection change outside this scope unless the inventory exposes a material missed case.

## Scope check

Preserves the accepted proposal. This is a check for the three documented forms and a review of existing callers.

## Shown working

Reuse the existing root-count fixture and `tests/test_repo_root.py` to exercise all three forms and one valid lookup. In a disposable fixture, put a counted-parent example in each new scope and verify the public layout check reports all three paths. Apply one path-specific exception and verify that the other paths still fail. Run the layout check on the actual tree. Exercise one changed installer entry, one changed release entry, and the test helper from another working directory. Check corresponding standalone, staged or packaged paths when affected. Run only the named checks that prove a changed public behavior.

The real layout check passed. Seven focused cases passed, covering the three counted forms, the added scopes and exact exception, the audit's archive parent resolution, the board's archived-plan fixture, and the release membership command. The standalone installer body-coverage check used its own source by default and honored a supplied source when run elsewhere. The conventions passed claim, link and snippet checks.

Regular test lookups now use the existing test root helper or a known fixture path. Removed redundant import-path setup and kept twelve exact exceptions for existing standalone fallbacks, independent trust proofs, and the intentional fixture. The guarded installer engine and pinned Git reader were not changed by this plan.

## Plan review -- Codex (Reviewer) -- 2026-12-04

The plan needs a check that each newly covered folder reaches the scanner. I read the accepted proposal, plan, conventions, existing scanner, its allowlist and `tests/test_repo_root.py` at `09f0cfd66`. I did not run tests or audit all callers; the release move is still pending.

1. **Prove the extended scope through the layout check.** The named known-positive test copies the three-shape fixture only into `dev/tools/`, which is already scanned. It can pass even if tests, installer or relocated release code are omitted from the extended scope; a clean-tree layout check would also pass in that case. Add a focused check that puts a counted-parent example in each new scope and observes the public layout check reject it, then shows the applicable path-specific exception is honored. Evidence: `tests/test_repo_root.py::test_known_positive_shows_all_three_parent_counting_shapes` and `tests/check_cairn.py::root_count_errors`.

**Foundations**:

1. **What already exists?** The AST scanner recognizes the three named forms, the allowlist records exceptions, and tests have a marker-based root helper.
2. **Is the arc complete?** The plan preserves the separate trust proofs and names cross-directory and staged entry checks. The new-scope check above remains to be specified.
3. **Is there a simpler set of changes?** Extend the existing scanner and fixture rather than adding another root detector or universal helper.

## Code review -- Codex (Reviewer) -- 2026-12-04

The new helper imports break existing isolated-copy entry paths. I read commit `b2775e2b`, the changed callers and the recorded focused checks. I did not rerun tests.

1. **Preserve the copied and by-file routes.** `tests/test_check_cairn_content.py::_check_cairn_delivery` copies `tests/check_cairn.py` and `tests/measurements.py` into a disposable tree without `tests/_repo_root.py` or the repository marker. Its CLI runs from outside that tree with `PYTHONPATH` removed. The new top-level helper import therefore fails before the content check. `tests/test_verify_counts.py::_bound_member_run` likewise loads a copied `tests/measurements.py` by file path from outside, with no importable sibling helper, before testing its Git binding. Preserve both supported paths, including their isolated trust checks, and run the affected existing public cases. Evidence: the two fixtures, `tests/check_cairn.py`'s new import, and `tests/measurements.py`'s import fallback.

**Foundations**:

1. **What already exists?** The scanner and path-specific allowlist cover the three forms, and the new fixture checks all three added scopes.
2. **Is the arc complete?** The reported focused checks cover the ordinary routes, but the isolated-copy paths above are not covered by that report.
3. **Is there a simpler set of changes?** Reuse the existing root helper where its dependencies are present and retain a reasoned standalone path for the copied readers; no universal helper is needed.


## Code review response

The copied layout checker and measurement registry still run without the
test package or the checkout marker. Each uses one local root with an exact
exception. The isolated checker and registry fixtures and the scope check
passed on the correction, and the actual layout remains clean.

## Plan costs

Saved Meter report age 2289 min. Overall coverage is unknown. Recent attribution recovery was partial. 7952 project replies have no plan assignment. No measured rows match this plan.

Agent turnaround sums the observed dispatches and shows their count. Timing uses the requested model. Meter usage comes from separate observations.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| plan-review | gpt-6.1-terra | medium | unknown | unknown | unknown | 91.678 s (1 run) |

Commits: 8 before the archive commit (changed the plan or name it).
