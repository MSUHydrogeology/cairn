# Plan: Link known targets from the five per-file readers (#133)

**Source proposal**: [#133, accepted with the amended Decision](../../proposals/archive/2026-12-11-claude-matlab-reader-reach.md)
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Proposal costs**: omit
**Rules that apply**: [Testing](../../rules/testing.md), [protected surfaces](../../rules/protected-surfaces.md), and [review and verification](../../agent_collaboration.md#verification)

## Build summary

Python, C, C++, JavaScript and R will link the project targets their readers can name, report unsettled reach as partial, and withhold passes when the graph cannot read a required input.

## What exists

[Plan 1](2026-12-11-matlab-reader-reach.md) landed the four-part completion answer at `3bf98a01e`. Partial tests can use saved passes. Coupling reports unknown reach and `certify` counts partial tests. The five readers here already supply facts one file at a time. Python walks its syntax tree. C, C++, JavaScript and R use the shared scanner. `build_index` resolves their imports. Its opaque-file branch skips a refused test before any completion answer, and `result_keys` can give that test two `opaque:` entries that compare equal to themselves.

In a temporary committed fixture at `ff17c2fc1` on macOS with Python 3.13.13, all five NUL-byte tests were reported unreadable and had self-matching keys. An opaque imported file left each test's reach unknown and its key self-matching. An exact `path::member` guard made the key nonmatching in all five. A whole-file guard did so for the four native readers, but the Python guard still self-matched. The probes ran no tests in the five languages.

**Planned symbols.** Extend these existing entries. The three shared selector calls take public names because the coverage module calls them.

| Symbol | Job |
|---|---|
| `scan.Reader.summarize` and Python's `summarize` | Publish known links and whether the file contains a recognizable reference the reader cannot settle. Keep alternatives for each project reference together. |
| `select.read_worktree`, `select.build_trees` | Preserve refused path information already in the listing, beside the existing snapshot values and IDs. |
| `select.build_index` | Combine per-file and completion answers using the supplied snapshot. A required input the reader could not read makes the test unavailable. |
| `select.result_keys` | Bind known whole-file inputs by snapshot ID and keep a partial answer eligible for reuse. |
| `select.resolve_member`, selector caller and re-export lookup, and `coupling.scan` | Carry known alternative bindings through re-exports, selection and the coupling report. Keep ordinary lookup precedence when it settles the owner. |
| `select.guards`, `select.test_import_entities`, `select.users` | Rename the existing underscore-prefixed callables used by coverage. Declare their existing selection and caller promises. Update the selector, coverage and any tests that call these names. |
| `store._unverified_inputs` | Rename and extend `_unverified_native_inputs` to withhold a pass for an explicit reader refusal on any backend. Keep the other native checks. |

## The work

Edit [the reader contract](../../tools/_test_graph/core/facts.py), [scanner](../../tools/_test_graph/languages/scan.py) and [selector](../../tools/_test_graph/core/select.py) together. Readers describe a project reference and its candidate owners, files or members. Where search order settles it, the reader supplies the order. Otherwise link every eligible owner in the known set. One absent alternative does not make a resolved reference partial. When the reader recognizes a project reference and cannot settle it, keep the links it found and report partial. Leave ordinary external imports outside this check. The shared code looks up supplied facts and paths. Each plugin owns its language syntax and lookup rules.

Read the facts in `build_index`'s existing test walk after owner completion, with status available when `infer=False`. Reuse the per-file parse and snapshot indexes without a second snapshot read or a `complete_snapshot` hook for each reader. Mark refused tests in the existing opaque branch. Use already indexed refusal facts for exact required inputs, including an explicit whole-file source guard and a literal path the reader has established as required. Unavailable takes precedence over partial. An optional candidate alone does not make the test unavailable. Preserve the existing setup, exact guard and metadata checks.

Keep the listing's existing file-type and refusal facts in worktree and revision snapshots without opening paths again. A present but refused file chosen by lookup order makes the test unavailable. Honor that choice when a later candidate is readable. Preserve a change in file type even when both sides have the same content ID.

Use the snapshot's path and ID for a known header or other whole-file input. Feed that inferred path into `_data_guards` and result keys without giving it explicit coverage credit. [`coverage.report`](../../tools/_test_graph/core/coverage.py) currently turns `readerDependencies` into guard edges, so keep inferred paths out of that conversion. Keep the direct-source versus header distinction for private reach in the reader's facts.

Give the three shared selector calls public names in both copies of the selector and coverage. This closes the naming finding from the [MATLAB plan's code review](2026-12-11-matlab-reader-reach.md) while preserving the existing call behavior.

| Reader | Changes and examples |
|---|---|
| [Python](../../tools/_test_graph/languages/python/reader.py) | Keep both reachable owners when different conditional imports bind the same alias, including through a facade that re-exports it. Carry the set through member resolution, caller and export lookup, `test_import_entities`, `_reaches_name` and coupling. Resolve a literal project name passed to `import_module`. Mark a computed target or a missing locally rooted import partial when its target cannot be established. |
| [C](../../tools/_test_graph/languages/c/reader.py) | Use the compiler wrapper's known include roots. A quoted include settles at a valid source-directory match before later roots. With that match absent, find a present `helper.c` in the configured include root. Keep actual headers as inputs and flag unsettled macro includes. |
| [C++](../../tools/_test_graph/languages/cpp/reader.py) | Use the same include handling. A tracked `thing.hpp` in a configured include root is an input for `<thing.hpp>`. Retain existing implementation links where eligible. A system header with no project match contributes no partial finding. |
| [JavaScript](../../tools/_test_graph/languages/javascript/reader.py) | Recognize a literal side-effect import and preserve loader precedence when it settles extensionless CommonJS lookup. A computed relative `require` stays partial while its known imports remain linked. |
| [R](../../tools/_test_graph/languages/r/reader.py) | Recognize both positional `source` and `source(file = ...)`. Keep test-relative and checkout-relative candidates where the working directory remains unsettled. A computed path stays partial. |

In [the store](../../tools/_test_graph/core/store.py), adapt `_unverified_native_inputs`, used by both `_save_run` and `run_command`. Check the explicit `plugin:reader:<test>` entry for every backend before the native-only gate, including in a pytest-only project. Leave other pytest key mismatches under their current policy. `coupling.scan` and `certify` consume the shared status and need no new output format.

Refresh the corresponding `templates/modules/default-on/_test_graph/` copies and lock rows. Update both [test graph guide](../../modules/test-graph.md) copies with supported forms and when a test needs an explicit `Guards:` entry. No doctrine surface.

<!-- cairn:slot documentation-tier-home -->
Follow the [documentation plan](../../DOCUMENTATION_PLAN.md) for the test graph guide.
<!-- cairn:end documentation-tier-home -->

## Scope check

This is the per-file-reader plan under the amended all-language Decision. The shared handling for unreadable inputs applies to all ten readers. The [MATLAB and interface plan](2026-12-11-matlab-reader-reach.md) and the individual completion-reader plans own their grammar. A partial pass can miss a change reached only through an unsettled reference. Coupling reports that gap and the existing certification count includes it.

## Shown working

- Extend [the coupling fixture](../../../tests/test_test_graph_coupling.py) for Python, C, C++, JavaScript and R. Include a known reference, an unsettled project reference and an external or settled lookup control where applicable. Through coupling, `select_tests` and `result_keys`, show that a known target still selects the partial test, coupling leaves reach unknown and the partial key self-matches. In the Python fixture, edit each owner's promise behind one conditional re-export and require selection in both cases. For a header, check that a content edit selects the test and changes its key without explicit coverage credit. Check that a refused earlier include blocks reuse even with a readable later candidate. Use the existing ten language rows and cases to check that partial keys remain comparable, that opaque tests and unreadable required inputs do not, and that independent tests can still reuse their keys.
- Add one focused publication case to [the port tests](../../../tests/test_test_graph_port.py). Give a passing pytest test an unreadable source in its exact whole-file guard. Exercise the normal save path without configuring a native plugin and show that the pass is withheld.
- Compare each twin pair, run the applicable prose gates, and record the focused graph files and `coverage BASE HEAD` with the series' grouped graph refresh. The existing MATLAB reader fixture also calls the renamed `guards` entry. Refresh that file along with the coupling and port files. No language runtime is needed for the reader fixtures.

<!-- cairn:slot acceptance-doc-tooling -->
Use the claim, link, snippet and neutrality gates for the guide changes.
<!-- cairn:end acceptance-doc-tooling -->

<!-- cairn:slot verification-commands -->
Record the named graph command, interpreter, results and limits in the implementation record.
<!-- cairn:end verification-commands -->

## Plan review -- GPT-6.2 Sol (Reviewer) -- 2026-12-12

Preserve alternative owners through re-exports and carry refusal evidence for whole-file inputs. I reviewed `7212b4ec0` and used disposable Git projects on macOS Python 3.13.13. I ran no named graph test and executed none of the fixture source.

**Foundations**

1. The per-file summaries already carry links. The core can resolve candidate groups from the supplied snapshot while each reader owns its syntax and search order.
2. `build_index` already supplies both status sets to coupling and saved keys. Both publication paths use the same input gate. The three selector renames close the coverage call-site finding.
3. The existing nine-reader parameterization and Python case can exercise the shared classification. The proposed pytest publication case can show that a passing result is withheld in a project with no native plugin.

**Findings**

1. `dev/tools/_test_graph/core/select.py` flattens re-exported aliases in `resolve_member`, `_users` and `_export_aliases`, beyond the planned test lookups. My Python facade conditionally re-exported one name from two owners. A promise edit selected its consumer for the first owner and selected nothing for the second. Carry both candidates through re-export, caller and coupling lookup. Check selection for an edit to each owner in the existing Python fixture.
2. A required header can appear to be readable data. In both snapshot routes, a tracked C header symlink appeared as a bare blob ID, like a regular header. `dev/tools/_test_graph/core/select.py` lines 786–789, 900–907 and 953–959 drop that distinction for non-code data. Preserve the listing's file-type or refusal facts for required whole-file inputs, without reopening paths. Test a refused earlier include with a readable later candidate. The earlier match should block reuse. For a regular inferred header, check selection and a changed key after a content edit while coverage gives it no explicit guard credit.
3. The verification names five per-file readers and one completion reader, while the new opaque-test branch and exact-path classification apply to all ten. Use the existing reader rows in `tests/test_test_graph_coupling.py` to check a comparable partial key and a refused required input across both parser routes. Keep an independent test comparable. This needs only the scoped fixture and publication run.

## Response -- Codex (plan author) -- 2026-12-12

I accept all three findings. The plan follows alternative bindings through re-exports, keeps the file-type facts each listing already supplies, and uses the existing language cases to check the shared result rules. I found three calls to the renamed `guards` entry in the existing MATLAB reader fixture. The focused graph run includes that file because its calls change. No language-specific lookup moves into the core.

## Implementation evidence -- Codex -- 2026-12-12

`a0ca40c5e` applies shared reader facts to selection, coupling, saved keys and publication. `44e674ec8` and `e0080ba97` implement the C and C++ include rules and document their shared callables. `aa3e574ae` implements the Python, JavaScript and R rules. The coupling fixture checks unreadable inputs across all ten languages, both owners of a conditional Python re-export, loader precedence and the effect of a header content or type change. The port fixture verifies withholding a pass with an unreadable required input in a pytest-only project. `5ac80ce4d` updates the guides, and `bf50fc9a4` finalizes the twelve installed records.

The first three-file graph run passed 238 tests and failed eight in the port file. The new public `guards` name collided with a local variable when a run handled failures. An oversized plain file also lost its existing whole-file hash path. `23ed4fd22` fixes both. All eight cases passed in focused reruns, and the unreadable-input and C/C++ include checks still passed. `110b26da2` adds two exact guards for scanner promises the coupling file already checks. `0e5a75ced` finalizes the repaired selector. The twelve shipped pairs match and installer integrity verified 157 records.

I ran `test_graph.py run -n 6 --retry --files tests/test_test_graph_coupling.py tests/test_test_graph_port.py tests/test_test_graph_matlab_reader.py` on macOS with Python 3.13.13. All three files are green, with 246 tests passed in 520.47 seconds. `coverage a291c18bd 0e5a75ced` exited 0. I ran no native language runtime, second host or full graph refresh.

## Code review -- GPT-6.2 Sol (Reviewer) -- 2026-12-12

I reviewed `e15a324ff`, compared all twelve installed pairs, and probed selection, saved keys and coupling in disposable Git projects on macOS with Python 3.13.13. I read the 246-test and coverage results. I ran no named graph tests, native language runtimes, second host or full graph refresh.

**Foundations**

1. **Planned symbols checked:** both `summarize` entries, `read_worktree`, `build_trees`, `build_index`, `result_keys`, `resolve_member`, caller and export lookup, `coupling.scan`, `guards`, `test_import_entities`, `users` and `_unverified_inputs`.
2. The three renamed calls and the C helpers shared with C++ carry `Promises:` blocks. Code Map and the source show the new helpers reuse indexed facts and one shared C-family lookup.
3. Direct probes confirmed that a Python facade keeps a conditional override and preserves the last unconditional import. The scoped cases exercise refusal keys and publication without a native backend.

**Findings**

1. `javascript/reader.py` stops a directory `require()` at `package.json`. With an empty manifest and a real `index.js`, editing the index promise selected nothing and left the saved key unchanged and comparable. Without the manifest the same edit selected the test and changed the key. Keep the eligible index link if the manifest leaves the entry unsettled. Assert selection and key changes in that case.
2. `select._list_tracked` copies HEAD's symlink marker into the worktree even when the earlier header is now regular or absent. Both changes still withheld the C and C++ passes. Use the worktree entry's current type without following links. Check that replacing the link restores comparability and removing it selects the later header.
3. `python/reader.py` adds the child module as another binding for the package name in `import lib.first`. Coupling counted `lib._secret()` as private when only `lib.first` defines it. Keep the exact child dependency and bind `lib` to the package. Check that only `lib.first._secret()` counts.
4. `coverage.report` adds a production call to private `select._refused_source`. Give the shared predicate a public name and promise, or use an existing public snapshot fact for the cache key.

## Response to code review -- Codex -- 2026-12-12

I accept all four findings. Keep a known CommonJS index when a manifest leaves its entry unsettled. Use the present header's type without following links, so a later include can supply a deleted earlier header. Keep a dotted Python import's exact dependency and its actual binding. Give the coverage call an explicit public contract or use a public snapshot fact already available. Check these cases directly and refresh the existing coupling file and coverage comparison. The three-file run above covers the broader changes. This preserves the accepted scope.

## Implementation closeout -- Codex -- 2026-12-12

`a616e6135` keeps the exact Python child dependency and the parent name's correct binding. `51602b268` keeps the directory index eligible after an unsettled CommonJS manifest, uses the current worktree's header type without following links, and gives coverage distinct cache keys for distinct source inputs without calling the private predicate. `1cdb3f61` updates the existing C and C++ controls for a link, its regular replacement and a later header after deletion. Disposable public-path checks verified each correction on macOS with Python 3.13.13. Editing the index or later header selected its dependent test and changed its key. Coupling counted private reach only for the actual Python child reference.

I reran `test_graph.py run -n 4 --files tests/test_test_graph_coupling.py` on macOS with Python 3.13.13. The file is green with 18 tests passed in 32.96 seconds. `coverage db0ddda9 2d53761c` exited 0. `2d53761c` refreshes the five repaired install records. Their shipped copies match, and installer integrity verified 157 records. The earlier three-file run covers the broader changes. I ran no second host, native language runtime or adopter repository for these final repairs. The four findings are closed.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| closeout | gpt-6.2-sol | high | 5 | 142194.4 | none | unknown | none |
| revise-code | gpt-6.2-sol | high | 50 | 1354309.6 | 62.6 s | unknown | none |
| Resolve current worktree file types and declare the coverage predicate | gpt-6.2-sol | high | 26 | 688645.6 | none | unknown | none |
| implement | gpt-6.2-sol | high | 210 | 5140220.4 | 1191.5 s | unknown | none |
| Repair shared reader publication checks | gpt-6.2-sol | high | 24 | 563608 | none | unknown | none |
| code-review | gpt-6.2-sol | high | 51 | 1159239.2 | none | unknown | none |
| Resolve shared per-file reader reach | gpt-6.2-sol | high | 58 | 1224161.6 | none | unknown | none |
| revise-plan | gpt-6.2-sol | high | 6 | 128396.4 | none | unknown | none |
| plan-review | gpt-6.2-sol | high | 27 | 563280.8 | none | unknown | none |
| archive | gpt-6.2-sol | high | 4 | 127594 | none | unknown | none |

Commits: 24 before the archive commit (changed the plan or name it).
