# Rerun a folder-listing test only when it lists that folder

**Author**: Claude (Strategy)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: none (light tier has no plan)
**Opened**: 2026-12-12
**Rules that apply**: `dev/rules/testing.md`; `dev/rules/protected-surfaces.md` (the shipped copies are Python templates)

## Decision summary

The test graph reruns a test for a change to a non-Markdown file under `docs/` only when that test calls a listing function on a path built from the folder name `docs`. Today any test that contains the text `docs` anywhere and calls any listing function on anything is rerun, so an edit to one picture in `docs/assets/` selects nine unrelated test files, including the two slowest.

## Context

`pyproject.toml` declares `docs` a `listed` root: the graph tracks its files as data, and no test guards most of them by name. One rule catches tests that scan such a folder. `_data_guards` in `dev/tools/_test_graph/core/select.py` (lines 1860 to 1861) selects every test whose `lists` set holds the changed file's top folder. The Python reader fills `lists` in `dev/tools/_test_graph/languages/python/reader.py` (lines 750 to 785). It sets one flag for the whole file when any call's name is in `_LISTING_CALLS` (`glob`, `rglob`, `iterdir`, `listdir`, `walk`, `scandir`). It then intersects the listed root names with every short string constant and argument name in the file. The string and the call need not be related.

The one-edit-per-file sweep at `2f14b50ca` (records in the Maintainer's local `dev/scratch/selection-sweep-2026-12-12/`) found that each of the 14 non-Markdown files under `docs/` selects the same nine tests. Markdown under `docs/` is exempt from this rule, so 30 of 31 Markdown files there select nothing. I read all nine tests at `3228b6099`. None lists Cairn's `docs/` folder:

- `test_presets.py` reads `docs/solo-legacy-recipe.md` and globs `install/profiles`.
- `test_module_roster.py` reads `docs/templates.md` and lists `templates/modules`.
- `test_claim_check_module.py` passes made-up document names under `docs` and globs an installed `dev/modules`.
- The other six (`security/test_prose_tools.py`, `test_security_stack.py`, `test_test_graph_port.py`, `test_upgrade.py`, `test_upgrade_lockfile_path_containment.py`, `test_upgrade_refuses_hostile_project_data.py`) build a `docs` folder or name inside a temporary fixture project and list some other folder.

The cost is large. By each file's last recorded pass in the Mac graph store, `test_test_graph_port.py` took 2,140 seconds and `test_upgrade.py` 1,032 seconds. The nine together come to about 3,430 seconds, so an edit to one picture selects about 57 minutes of tests. Those selections also count toward the ten-file routine limit in `dev/rules/testing.md`.

`docs` is the only `listed` root in Cairn's table. An adopter's table may declare others, and the same rule applies to them.

## Proposal

Change how the Python reader decides that a test lists a root. A test lists root `R` when a listing call takes a path built from the string `R`:

1. The call's receiver or any argument contains the constant `R`, or a constant starting `R/`: `Path("docs").iterdir()`, `(ROOT / "docs").rglob("*.svg")`, `os.listdir(os.path.join(ROOT, "docs"))`, `glob.glob("docs/*.svg")`.
2. Or the receiver or argument is a plain name assigned, in the same function or at module level, from an expression that meets rule 1: `assets = ROOT / "docs" / "assets"` and then `assets.glob("*")`. One assignment step is followed and no more.

Leave the rest unchanged:
- `_data_guards` and the `lists` field keep their shape.
- Markdown under a listed root keeps its exemption.
- Explicit `Guards:` entries for `docs/` files and folders still select as before.
- The other language readers set `lists` empty today, and that stays.

Update the docstring of `_select_for_data`, which describes the rule, in the same commit. Both shipped copies change byte for byte with their source: `templates/modules/default-on/_test_graph/languages/python/reader.py` and `templates/modules/default-on/_test_graph/core/select.py`, which are identical to the `dev/tools` copies today. Their `dev/.cairn/cairn-lock.yml` rows are refreshed in the same commit.

**What could now pass that failed before.** A test that scans `docs/` through a path built in a way the two rules do not follow would no longer rerun for a new or changed `docs/` file. Two examples are a path from a helper function's return value and a folder name assembled from pieces. At `3228b6099`, a scratch `ast` search of every listing call in `tests/` found none whose call text holds `docs`. Among the nine selected tests, the one `docs` path stored in a name (`test_upgrade_lockfile_path_containment.py` line 345) is never listed. So no current test loses a real route. A test that walks the whole repository root (`ROOT.rglob("*")`) never matched this rule unless it also held the text `docs`. It is not covered today, and this change leaves that as it is.

**Cost.** About 30 lines in one reader function, its twin, the docstring and one test. Nothing new to maintain beyond the narrower rule.

## Rationale

The rule exists to rerun tests that really scan a listed folder. Matching on the folder name and the listing call separately, anywhere in a file, cannot tell a scan of `docs/` from a fixture's `docs` folder. The fix ties the two together at the call, which is where the dependency is.

## Alternatives considered

- **Drop the rule.** Then a test that does scan `docs/` would never rerun for a new picture. That loses a real route.
- **Remove `docs` from the listed roots.** Its files would become unguarded data, with the same loss.
- **Add `Guards:` entries to the nine tests.** This doesn't help: the rule fires on a test's text whatever its guards say.
- **Honour `text_guards = false` here.** That would switch the rule off for Cairn entirely, the same loss as dropping it.
- **Do nothing.** Every picture or page-asset edit keeps costing about 57 minutes and nine files of the ten-file limit.

## Documentation / doctrine surface

Code docstrings only: `_select_for_data` in `select.py` and the reader's own description of `lists`. No rule, module page or `docs/` page describes this route. Doc tier: `dev/`, through the code.

## Evidence / verification plan

**Measured** (sweep at `2f14b50ca`, reads at `3228b6099`):
- 14 non-Markdown `docs/` files select the same nine tests;
- all nine reviewed by hand, and none lists Cairn's `docs/`;
- run times are from `.git/test-graph/graph-darwin.json`.

**Shown working:**
1. Extend the existing case in `tests/test_test_graph_port.py` (`test_markdown_edits_use_declared_inputs_and_keep_structural_discovery`, line 1121). Its fixture test lists `Path("docs").iterdir()` and must still be selected. Add one fixture test that holds a `docs` string and globs another folder, and assert it is not selected for the same data edit.
2. Add a check of rule 2 (a name assigned from a `docs` path, then listed) inside that same test function. This adds no new test file.
3. Repeat the sweep's edit on `docs/assets/cairn-banner.svg` and `docs/index.html` with `python -B dev/tools/test_graph.py select`. Before the fix they selected nine tests. After, each should select only its explicit guards: none for either. Of the 14 files, only `dual-review-independence.svg` has one, `tests/test_review_stance_in_shipped_files.py`.
4. Search `tests/` for listing calls whose path holds `docs`, and record the result in the commit message. This shows no real `docs/` scan is lost.
5. Refresh `test_test_graph_port.py` in the graph on the Mac. It is one file, but about 36 minutes.

## Signals the change is wrong

- A later edit under `docs/` breaks a test that the graph did not rerun.
- `select` names fewer tests for an edit to a `docs/` file than that test's own `Guards:` list gives.

## Scope delta

None. This repairs the selection rule. It does not touch guards, the ten-file limit or the selection audit.
