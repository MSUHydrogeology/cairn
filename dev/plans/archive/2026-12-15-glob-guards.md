# Plan: Let test guards match paths with globs

**Source proposal**: [Glob guards](../../proposals/archive/2026-12-15-codex-glob-guards.md)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: plan usual a45505176 (Terra, 2026-12-15); plan security 500364a61 (Sol, 2026-12-15); code usual 4c9086ad2 (Astra, 2026-12-15)
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md), [Working agreements](../../rules/working-agreements.md)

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

## Migration evidence

I compared the declarations in `909b74f6a` with their previous folder guards. Each row below uses the former directory as the prefix. Only paths matching the listed suffixes still select the test through that guard. Other guards and independent triggers remain in force. A final `**` alone keeps every descendant.

| Test | Previous directory | New suffix | What the test checks |
|---|---|---|---|
| test_cairn_prefix_links | templates | `**/*.md` | Links in Markdown |
| test_security_lint | templates | `**/*.py` | Python files on disk against the manifest and Bandit targets |
| test_module_roster | templates/modules | `*/*.md` | Module names one directory down |
| test_python_floor | install/_scaffold | `**/*.py` | Minimum Python version from source |
| test_scaffold_loader_checks | install/_scaffold | `**/*.py` | Modules the launcher can import, including new owners |
| test_security_leaf | templates/skills/_lib/_session | `*.py` | Mutation sites in immediate source files |
| test_install_components | templates/modules/default-on/_source_analysis | `**/*.py` | Installed Python copies and manifest entries |
| test_review_stance_in_shipped_files | templates/core | `**/*.md`, `**/*.txt`, `**/*.yml` | Installer tokens in text |
| test_skills_security | templates/skills | `*/*.md`, `_lib/**` | Canonical Markdown and the loaded runtime tree |
| test_test_graph_select | tests | `**/*.py` | Declarations in Python tests |
| test_meter_split | templates/skills/_lib/_meter | `**` | Installed package layout and execution |
| test_git_read | templates/skills/_lib/_git_read | `**` | Isolated package loading and refusals |
| test_prose_tools | dev/tools/_git_read | `**` | Reader package loaded by the prose command |
| test_session_encoder | dev/tools/_session and templates/skills/_lib/_session | `**` | File-relative package loads and output limits |
| test_session_kernel | Same two directories | `**` | Source and installed package equality |

In a disposable tree with the real security lint and link tests, I tried top-level and nested Python additions, the last deletion, a rename, a hidden file and a hidden directory. Each selected only security lint and changed only its key. Editing Markdown selected only the link test and changed only its key. The independent Bandit check remains in Cut Step 3 and the checkout and Git index link checks in Step 5. No roster, skip, allowlist or assertion was relaxed.

The reader and graph agents used Cairn Python 3.13.13 on Mac. The reader compared 167 Python test headers. Existing literal dot paths still work. A disposable JavaScript groundwater run passed six cases with a data glob. MATLAB reached driver launch but Qt failed at startup with a NEON requirement. A separate request check bound the resolved source and refused changed or unresolved input. No live MATLAB result is claimed.

The graph agent checked first and last matches, renames, literal equivalence, empty lookup and coverage, excluded inputs and invalid passes. Both an empty set and a return to that same set kept the original key. Retired or malformed patterns could neither save nor reuse a pass. The core passes matches only to runners that request them. `2294483fe` records the 16 installed files. I compared all 14 code pairs and the guide pair and verified 239 installed files, with six living records excluded.

## Review outcomes

1. Not taken. Coverage has no reason validator. The testing rules and migration retire `folder` in favor of a reason that describes the assertion. A coverage refusal based on the label would add behavior outside the accepted scope.
2. Taken. Work step 3 corrects the stale layout reference, names the independent release layout check and preserves both the separate Bandit gate and the security-family roster entry.
3. Taken. Shown working adds Python addition and deletion cases and a Markdown comparison to the protected migration evidence.
4. Taken. In `9d8209f57` the Python reader keeps literal names separate from glob validation. Disposable edits to “docs/a b.md” and “docs/café.md” each selected the guarding test and changed its file and data keys. The ASCII control also passed.
5. Taken. The same commit preserves bad entries from a repeated list. In separate probes, a second list with `docs/` or `docs/***.md` named the rejected entry and blocked reuse even against an identical saved key. The first literal path stayed guarded. The four corrected twins matched and integrity passed after `becfcb4f6`.

## Implementation closeout -- Codex -- 2026-12-15

The graph now uses the same matched paths for selection, coverage and saved results. We replaced 17 folder declarations in 15 files with 20 patterns. Both code review corrections are included. No agreed outcome was dropped.

The Maintainer approved “Approve the 27 selected files on Mac”. The exact list is the development output of `test_graph.py select ba760d3c3 becfcb4f6`. The graph added the merge module, upgrade components and upgrade layout checks for environment admission. I verified saved passes for all 30 files at `0ceae8084` on Mac with Cairn Python 3.13.13. Of 1,334 cases, 1,319 passed and 15 required Windows. The run left 71 unrelated stale files alone. I ran no release-only suite or second host. JavaScript supplied the native check described above.

The coverage comparison completed with exit 1. It flagged the diagnostic and the selector's module contract as uncovered. The refusal probes and selector checks above exercise them. It reported 33 unresolved guards overall, no new unresolved guard and no missing Promise. I added no whole-file guard to clear an advisory.

## Plan costs

Project attribution on 2026-12-15 UTC was 64.5% (2,633 of 4,081 recorded replies assigned to a plan or proposal). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

Agent turnaround sums the observed dispatches and shows their count. Timing uses the requested model. Meter usage comes from separate observations.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | gpt-6.3-astra | frontier | 1 | 40739.2 | none | unknown | none |
| closeout | gpt-6.3-astra | frontier | 5 | 240393.2 | none | unknown | none |
| verification | gpt-6.3-astra | frontier | 50 | 2081318.8 | 1086.2 s | unknown | 30 |
| integration | gpt-6.3-astra | frontier | 28 | 3147174 | none | unknown | none |
| reader-correction | gpt-6.3-astra | frontier | 13 | 1382925.6 | none | unknown | none |
| Address reader code review findings | gpt-6.2-sol | high | 11 | 163935.1 | none | unknown | none |
| code-review | gpt-6.3-astra | frontier | 30 | 1998831.6 | none | 125.475 s (1 run) | none |
| 1 and language paths of 2 | gpt-6.2-sol | high | 51 | 592788.2 | none | unknown | none |
| 2 | gpt-6.3-astra | frontier | 34 | 1953074 | none | unknown | none |
| documentation | gpt-6.3-astra | frontier | 37 | 3310520.4 | none | unknown | none |
| 3 | gpt-6.2-sol | high | 49 | 541033.6 | none | unknown | none |
| migration | gpt-6.3-astra | frontier | 8 | 722224.4 | none | unknown | none |
| core | gpt-6.3-astra | frontier | 15 | 821250.4 | none | 343.28 s (1 run) | none |
| readers | gpt-6.2-sol | high | 11 | 110562.3 | none | 386.526 s (1 run) | none |
| migration | gpt-6.2-sol | high | 6 | 79334.4 | none | 293.322 s (1 run) | none |
| readers | gpt-6.3-astra | frontier | 2 | 124708.4 | none | unknown | none |
| implementation | gpt-6.3-astra | frontier | 2 | 142046.8 | none | unknown | none |
| revising-plan | gpt-6.3-astra | frontier | 3 | 150470 | none | unknown | none |
| plan | gpt-6.2-sol | high | 13 | 138747.1 | none | unknown | none |
| plan-security-review | gpt-6.3-astra | frontier | 17 | 824958.8 | none | unknown | none |
| plan-security-review | gpt-6.2-sol | high | 20 | 148665.2 | none | 95.582 s (1 run) | none |
| plan-review | gpt-6.1-terra | medium | 15 | 59469.05 | none | 50.998 s (1 run) | none |
| plan-review | gpt-6.3-astra | frontier | 2 | 82711.2 | none | unknown | none |
| revising-plan | gpt-6.2-sol | high | unknown | unknown | unknown | 51.218 s (1 run) | unknown |
| reader-correction | gpt-6.2-sol | high | unknown | unknown | unknown | 109.152 s (1 run) | unknown |
| dev&#47;proposals&#47;2026-12-15-codex-glob-guards.md&#58; decision | gpt-6.3-astra | frontier | 3 | 366969.2 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-15-codex-glob-guards.md&#58; revision | gpt-6.3-astra | frontier | 6 | 580504 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-15-codex-glob-guards.md&#58; proposal-review | gpt-6.1-terra | medium | 18 | 73217.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-15-codex-glob-guards.md&#58; proposal-review | gpt-6.3-astra | frontier | 14 | 1285099.2 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-15-codex-glob-guards.md&#58; proposal | gpt-6.3-astra | frontier | 11 | 1105924.8 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-15-codex-glob-guards.md&#58; proposal | gpt-6.1-terra | medium | 9 | 34725.3 | none | unknown | none |

Commits: 12 before the archive commit (changed the plan or name it).
