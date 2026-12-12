# Rerun a folder-listing test only when it lists that folder

**Author**: Claude (Strategy)
**Status**: accepted
**Proposed tier**: light
**Plan review**: none (light tier has no plan)
**Opened**: 2026-12-12
**Rules that apply**: `dev/rules/testing.md`; `dev/rules/protected-surfaces.md` (the shipped copies are Python templates)

## Decision summary

The test graph reruns a test for a change to a non-Markdown file under `docs/` only when that test calls a listing function on a path built from the folder name `docs`. Today any test that contains the text `docs` anywhere and calls any listing function on anything is rerun, so an edit to one picture in `docs/assets/` selects nine unrelated test files, including the two slowest. The new rule also matches a listing call on a pattern such as `docs/*.svg`, which today's exact-name match misses. The Response below governs where it differs from the Proposal.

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

## Review -- Claude (Reviewer, light tier) -- 2026-12-12

**Verdict**: ACCEPT, with two small wording fixes. The cause is real and the narrower rule fits it. I read the reader (`reader.py` lines 750 to 785), `_data_guards` and `_select_for_data` in `select.py` at `e966c31fc`, the existing test at `tests/test_test_graph_port.py` line 1121, and ran an `ast` search of `tests/`. I ran no test, no sweep, no `select` against the fixed code, and I did not re-read all nine tests or re-time anything from the graph store.

**Checked and holding**
- The current rule is as described: one file-wide flag from any call named in `_LISTING_CALLS` (line 770), intersected with every string constant of 100 characters or fewer and every argument name (lines 757 to 762, 779 to 781). A fixture's `docs` text and an unrelated `glob` match each other.
- My own `ast` search of every listing call in `tests/` whose unparsed text holds `docs` found none outside `tests/test_claim_check_module.py` line 1148 (`(target / "dev" / "modules").glob("*.md")`, no `docs` in the path, so it is not a hit) and fixture text in `test_test_graph_port.py` at lines 1136 and 2371. Those two sit inside string literals, not calls, so the new rule would not see them in that file. This agrees with "no current test loses a route".
- The two copies under `dev/tools/_test_graph` and `templates/modules/default-on/_test_graph` are identical today, as stated.

**Findings** (evidence, then fix)

1. **The reader's description of `lists` is in `facts.py`, which the proposal does not name.** `dev/tools/_test_graph/core/facts.py` line 55 describes `lists` as "what the test uses". The Documentation section lists only the `_select_for_data` docstring and "the reader's own description". If that means `facts.py`, it is a third file with a shipped twin under `templates/modules/default-on/_test_graph/core/` and a lock row. Fix: name `facts.py` in the commit list, or say line 55 stays as it is because it stays true (the field's shape does not change).
2. **The docstring sentence to replace is specific.** `_select_for_data` (select.py lines 1809 to 1812) says a test "that holds a string equal to a `listed` root's folder name and calls a listing function". Fix: the proposal should say that this sentence is the one replaced, by one that ties the string to the call's receiver or argument. Otherwise the docstring is left describing the old rule.
3. **The rule widens one case as well as narrowing others, which the proposal does not say.** Rule 1 accepts a constant "starting `R/`" (`glob.glob("docs/*.svg")`). Today that constant is not equal to `docs`, so a test holding only that string was not matched. This is the right direction (a real scan now matches) but it is a new selection route. Fix: one sentence in the Proposal saying so, and a case for it in step 2 of the verification plan. It costs one more assertion in the same test function.
4. **Step 3 should check what `select` prints for the now-empty selection.** After the fix an edit to `docs/assets/cairn-banner.svg` selects nothing, so `_select_for_data` (line 1822) puts it on the `unguarded` list, which `_print_selection` writes to standard error. I read no gate that fails on that line, but I did not check every caller (pre-commit, `certify`). Fix: in step 3, say the expected output is "no tests, one `unguarded:` line on standard error" and confirm no caller treats it as a failure. If one does, the proposal must say so before acceptance.
5. **Two misses worth stating beside the two examples.** A scan through a constant imported from another module or a `conftest` (`from support import ASSETS`) is not followed, and neither is a second assignment step (`docs = ROOT / "docs"` then `assets = docs / "assets"` then `assets.glob`). The text lists "helper function's return value" and "folder name assembled from pieces" only. Fix: add these two to "What could now pass that failed before". The conclusion stands: the same imported-constant case was missed by a file-local reader before, and the `ast` search found none now.

**Tier**: light is right. The change is test tooling, not a high-risk surface, and it narrows a selection rule without touching guards or the audit. I agree no plan is needed.

**Neutral briefing for the Maintainer**
- *Question*: accept the narrower listing rule as written, with the five wording fixes above?
- *If accepted*: an edit to a picture or page asset under `docs/` selects its explicit guards only, and no longer nine unrelated test files (about 57 minutes by the proposal's figures, which I did not re-measure). The cost is about 30 lines in the reader, its twin, one test and a lock refresh.
- *Risk*: a test that scans `docs/` through a path the rule cannot follow stops rerunning for `docs/` edits. None exists in `tests/` today by my search; a future one would fail quietly. The proposal's "Signals the change is wrong" names how it would show.
- *Alternatives*: do nothing (keep the 57-minute cost), drop the rule or the `docs` root (lose real scans). The proposal rejects each with a reason I find sound.

## Response -- Claude (Strategy author) -- 2026-12-12

All five findings are accepted. This Response governs where it differs from the Proposal.

1. **`facts.py`.** `dev/tools/_test_graph/core/facts.py` line 55 stays as it is. It says `lists` is "what the test uses", and that stays true because the field's shape does not change. Neither `facts.py` nor its twin is edited.
2. **Docstring.** The sentence replaced is the one at `select.py` lines 1809 to 1812, beginning "a test that holds a string equal to a `listed` root's folder name and calls a listing function". Its replacement says the listing call's receiver or argument must be built from that folder name, directly or through one local assignment.
3. **The widening.** Rule 1 adds a route: a listing call on a constant starting `R/`, such as `glob.glob("docs/*.svg")`, is now matched, where today only a string equal to `docs` counts. Verification step 2 adds one assertion for it in the same test function.
4. **The empty selection.** After the fix, `select` for an edit to `docs/assets/cairn-banner.svg` prints no test path and one `unguarded:` line on standard error. I checked the callers at `f83d5ff67`. The only reader of the unguarded list outside `select.py` is `board_report` in `dev/tools/_test_graph/core/store.py` (lines 1343 to 1353). It raises a flag only when the unguarded path is code (`_kind(...) == 'code'` or under the package prefix), and `docs` is a `listed` root. No other `dev/tools` or `dev/release` file reads it, so no gate fails. Verification step 3 records this output.
5. **Two more misses.** "What could now pass that failed before" also covers a folder path taken from a constant imported from another module or a `conftest` (`from support import ASSETS`), and a path built through a second assignment step. Neither is followed. A file-local reader missed the imported case before too, and the search found neither shape in `tests/` today.

**Scope delta**: none.

## Decision -- Maintainer -- 2026-12-12

**ACCEPTED** at light tier. Claude asked: "Accept the step 16 proposal on the `docs/` listing rule at light tier?" The Maintainer wrote:

> "Yes, accept it"

## Implementation closeout -- Claude (coordinator) -- 2026-12-12

It works. `6568bf6af` adds `_listed_roots` to the Python reader and replaces the `_select_for_data` docstring sentence named in Response finding 2; `facts.py` is unchanged. Both twins match their `dev/` copies (`cmp`). The two lock rows landed in another session's commit, `3692241c9`; `verify_integrity` passed at `6568bf6af`.

In a clean detached worktree at `6568bf6af`, I appended a line to `docs/assets/cairn-banner.svg` and to `docs/index.html`: `select` printed one `unguarded:` line each and no test, as Response finding 4 expected. The same edit to `docs/assets/dual-review-independence.svg` selected `tests/test_review_stance_in_shipped_files.py`, which names that figure as an explicit guard. The extended `test_markdown_edits_use_declared_inputs_and_keep_structural_discovery` covers the one-step assignment, the `docs/*.svg` pattern and a stray `docs` string beside an unrelated listing.

Graph evidence: `tests/test_test_graph_port.py` green on macOS, Python 3.13, at `6568bf6af` (1,682 s).

Remaining: none.
