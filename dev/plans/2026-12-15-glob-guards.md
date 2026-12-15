# Plan: Let test guards match paths with globs

**Source proposal**: [Glob guards](../proposals/archive/2026-12-15-codex-glob-guards.md)
**Status**: ready-to-implement
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: plan usual a45505176 (Terra, 2026-12-15); plan security 500364a61 (Sol, 2026-12-15)
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md), [Working agreements](../rules/working-agreements.md)

## Build summary

Let one test guard name the collection of files a test checks, and use that collection consistently when selecting tests and reusing passes.

## What exists

The shared source reader in `dev/tools/_source_analysis/scan.py` already validates declarations from multiple languages. The graph's `core/guards.py` resolves guards and `core/index.py` already has a route for refusing inputs. The graph uses related but separate guard handling for coverage in `core/coverage.py` and content keys in `core/keys.py`. The MATLAB runner needs concrete paths and checks their origin. Reuse the existing graph inputs and whole-file behavior at each of those sites. Matching path components in the graph keeps filesystem walking and host-specific glob rules out of the decision.

**Planned symbols**

| Symbol | Job |
|---|---|
| `guard_entry` | Extend the shared parser to recognize a valid path pattern and keep the existing literal and member forms. |
| `_glob_path` | New helper in the shared parser to validate the spelling of a glob separately from literal file paths. |
| `_matches_glob` | New private graph helper to match slash-separated path components case-sensitively, including dot-prefixed names. |
| `resolve_guard_globs` | New graph entry shared by indexing and key construction. Promises: Resolve each distinct declared glob against the admitted paths for this view and retain sorted matches, including empty sets. |

## The work

1. In the shared reader, allow `*` within a component and `**` only as an entire component, with a literal first directory. Keep the 240-character and leading/trailing dot declaration limits. Reject absolute paths, traversal, malformed star runs, unsupported syntax and wildcards on symbol or Calls entries. Preserve literal files, dotted names and member guards. Preserve invalid declaration evidence, including the test and spelling, through reader facts so malformed or old declarations reach refusal. Bump the shared reader facts version where the version is owned.
2. In `dev/tools/_test_graph/core`, resolve patterns once per distinct spelling per graph view from the already admitted paths. Use those results for selection in `guards.py` and `select.py`, lookup and refusal in `index.py`, reporting in `coverage.py` and result inputs in `keys.py`. Use the existing whole-file rules for each member. Compare each side's membership independently so the first addition and last deletion are visible. Include the declaration in diagnostics, including zero matches. An unreadable admitted input keeps its existing refusal behavior. Refuse saving or reusing the affected test's pass for retired or malformed declarations. In `dev/tools/_test_graph/languages/matlab/runner.py`, connect concrete inputs to the same resolution and retain origin checks.
3. Migrate the 17 folder reasons across 15 modules found in the proposal. For `tests/contract/test_cairn_prefix_links.py` use `templates/**/*.md` with the document reason. For `tests/test_security_lint.py` use `templates/**/*.py` with the document reason because Bandit parses the templates as source. Correct the stale no-symlink check reference in the test and cite Step 5 of the release process in the migration evidence. Step 5 runs `python tests/check_cairn.py` independently after the graph verdict and checks both the checkout and Git index for links. Keep the separate release Bandit gate and the security-family roster entry. For `tests/test_module_roster.py` use `templates/modules/*/*.md` with the inventory reason. For the session, Meter, Git reader and scaffold package guards, trace the loaders and assertions before narrowing. Preserve full recursive coverage with `dir/**` where the check needs a complete collection. Apply the same assertion walk to skills, review stance, Python floor and install component checks, and to the graph fixture. Attach a before/after selection map to the implementation evidence for every affected test, including the protected tests, and name the assertions and independent triggers that remain. Search live docs, native sources and fixtures for trailing-slash entries, retaining deliberate examples of rejected syntax.
4. Update local and shipped testing rules, `tests/README.md`, `dev/modules/test-graph.md`, `templates/modules/default-on/test-graph.md`, Sweep C in `dev/release/RELEASE_PROCESS.md`, `docs/testing.md`, `install/UPGRADE.md` and Unreleased. Put rules in the testing layer and examples in the guides. Explain the diagnostic and give the old path, test and replacement, with both declaration and reason updated by the adopter. Use `inventory` for existence checks and the existing content reasons where the check reads contents. Remove the retired `folder` label from the listed vocabulary and live declarations. Reasons explain the test and remain outside selection and pass reuse. Update shipped reader and graph twins and their integrity records with the same change.

## Scope check

Preserves the accepted standard proposal. One ordinary plan review and one Security Review limited to protected guard changes. Use the current admitted inputs, caller depth and results format. Upgrade requires a declaration edit in adopter-owned tests and no blanket rerun.

## Shown working

Extend the folder selection case in `tests/unit/test_test_graph_select.py` with matching top-level and nested files and an unrelated edit. Use disposable trees to check first and last matches, rename, retirement and malformed declarations, and saved-pass reuse. Compare matching behavior and key changes with explicit guards where valid. Show that a dotfile and a file in a dot-prefixed directory change the saved key, while an excluded path changes neither membership nor the key. Check coverage and lookup for an empty glob and confirm the old spelling yields an actionable diagnostic even on a reuse route. Exercise one native route and use the existing reference models for language evidence.

Read affected protected assertions and verify the independent triggers in the migration evidence. For the Python scan guard, record selection and saved-key changes for top-level and nested Python additions and a Python deletion, plus an unrelated Markdown edit. Check coverage and run the selector's applicable files through the graph under the recorded project interpreter. Run the applicable prose checks, compare shipped twins and verify installed integrity. The plan stage runs prose gates only.

## Review outcomes

1. Not taken. Coverage has no reason validator. The testing rules and migration retire `folder` in favor of a reason that describes the assertion. A coverage refusal based on the label would add behavior outside the accepted scope.
2. Taken. Work step 3 corrects the stale layout reference, names the independent release layout check and preserves both the separate Bandit gate and the security-family roster entry.
3. Taken. Shown working adds Python addition and deletion cases and a Markdown comparison to the protected migration evidence.

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |
