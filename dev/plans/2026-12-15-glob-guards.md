# Plan: Let test guards match paths with globs

**Source proposal**: [Glob guards](../proposals/archive/2026-12-15-codex-glob-guards.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: none yet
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
3. Migrate the 17 folder reasons across 15 modules found in the proposal. For `tests/contract/test_cairn_prefix_links.py` use `templates/**/*.md` with the document reason. For `tests/test_security_lint.py` use `templates/**/*.py` with the program reason, keeping independent scan triggers. For `tests/test_module_roster.py` use `templates/modules/*/*.md` with the inventory reason. For the session, Meter, Git reader and scaffold package guards, trace the loaders and assertions before narrowing. Preserve full recursive coverage with `dir/**` where the check needs a complete collection. Apply the same assertion walk to skills, review stance, Python floor and install component checks, and to the graph fixture. Attach a before/after selection map to the implementation evidence for every affected test, including the protected tests, and name the assertions and independent triggers that remain. Search live docs, native sources and fixtures for trailing-slash entries, retaining deliberate examples of rejected syntax.
4. Update local and shipped testing rules, `tests/README.md`, `dev/modules/test-graph.md`, `templates/modules/default-on/test-graph.md`, Sweep C in `dev/release/RELEASE_PROCESS.md`, `docs/testing.md`, `install/UPGRADE.md` and Unreleased. Put rules in the testing layer and examples in the guides. Explain the diagnostic and give the old path, test and replacement, with both declaration and reason updated by the adopter. Use `inventory` for existence checks and the existing content reasons where the check reads contents. A reason never changes selection. Update shipped reader and graph twins and their integrity records with the same change.

## Scope check

Preserves the accepted standard proposal. One ordinary plan review and one Security Review limited to protected guard changes. Use the current admitted inputs, caller depth and results format. Upgrade requires a declaration edit in adopter-owned tests and no blanket rerun.

## Shown working

Extend the folder selection case in `tests/unit/test_test_graph_select.py` with matching top-level and nested files and an unrelated edit. Use disposable trees to check first and last matches, rename, retirement and malformed declarations, and saved-pass reuse. Compare matching behavior and key changes with explicit guards where valid. Show that a dotfile and a file in a dot-prefixed directory change the saved key, while an excluded path changes neither membership nor the key. Check coverage and lookup for an empty glob and confirm the old spelling yields an actionable diagnostic even on a reuse route. Exercise one native route and use the existing reference models for language evidence.

Read affected protected assertions and verify the independent triggers in the migration evidence. Check coverage and run the selector's applicable files through the graph under the recorded project interpreter. Run the applicable prose checks, compare shipped twins and verify installed integrity. The plan stage runs prose gates only.

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Terra (ordinary Reviewer) -- 2026-12-15

1. **Retire the `folder` reason in validation as well as migration.** The accepted proposal replaces `folder` with `inventory`, but the plan names migration and documentation without directing the reason validator to reject the old label. `dev/tools/_test_graph/core/coverage.py` reports whole-file guard reasons, so leaving its accepted vocabulary unchanged can silently retain the retired label in adopter tests. Specify the validator change and a public coverage check showing that `folder` is refused and `inventory` is accepted.

**Coverage.** I compared the plan with the accepted proposal and inspected the shared reader and graph guard, coverage and key references. I searched the graph and shared reader for existing glob matching and found `fnmatch` uses in roster and launch, but those match names for other purposes rather than slash-separated guard paths. I did not run permanent tests or verify every migration assertion; the plan requires that evidence during implementation.

## Plan Security Review -- Sol -- 2026-12-15

1. **Name the independent layout check that supports the Python scan.** In `tests/test_security_lint.py`, `_templates_py_on_disk` uses `rglob("*.py")`, which skips symlinked directories. Its docstring credits `test_templates_tree_contains_no_symlink`, but the reviewed commit has no live test by that name. The release procedure's Step 5 runs `python tests/check_cairn.py` independently after the graph verdict. Its `check_layout` checks both local checkout entries and Git index entries for links. The development environment rule points to `python tests/check_cairn.py --layout-only` for the same local check. Correct the stale pointer and name the release trigger in the migration evidence. Keep the separate release Bandit gate and the security-family roster entry for this file.

2. **Show the protected Python oracle still gets selected.** The on-disk check exists to catch a Python template that the delivery registry and Bandit target list omit. Record graph selection and saved-key changes for an added top-level Python template, an added nested Python template and a deleted Python template. Include an unrelated Markdown edit to show the expected narrower selection through this guard. The plan already covers general matching, so these can be rows in the protected migration map.

I reviewed commit `d0e73c806` and read the scan oracle, security-family roster, layout entry point and release triggers. I ran no permanent tests or release gates at the plan stage.
