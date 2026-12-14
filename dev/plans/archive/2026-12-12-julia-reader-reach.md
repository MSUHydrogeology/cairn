# Plan: Keep known Julia test targets when module resolution is partial (#133, plan 4 of 5)

**Source proposal**: [Julia reader scope in the amended #133 decision](../../proposals/archive/2026-12-11-claude-matlab-reader-reach.md)
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Proposal costs**: omit
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md), and [Agent collaboration](../../agent_collaboration.md) under Review rules, Verification and Cairn Plain Language.

## Build summary

The Julia reader keeps links to known module owners and allows saved passes to remain current when readable source leaves an include or member unsettled.

## What exists

I read the Julia reader and its shipped copy at `09f84233e` and compared their committed bytes. `_module_facts`, `_visibility` and `summarize` keep a module as one scanner owner and attach qualified member names. `_masked` and `_includes` recognize literal paths and supported `joinpath(@__DIR__, ...)` expressions. `snapshot_sources` requests configured root-file targets and `snapshot_inputs` requests the setup folder's `Project.toml`. The recursive `_included` supplies visible names, definitions and dependency paths, but merges dynamic, cyclic, unsupported, missing and unreadable cases into one flag. `complete_snapshot` also uses that flag for competing owners, unsupported import clauses and nested chains.

[Plan 1](2026-12-11-matlab-reader-reach.md) shipped the four-part completion answer in `3bf98a01e`. The core already handles partial keys, null reach and the certification count. The existing Julia reader returns false for the partial flag.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `julia.reader._included` | Extend the existing recursive helper. Keep its visited paths, scope and definitions and return separate flags for unreadable required inputs and unsettled source. |
| `julia.reader.complete_owners` | Extend. Promises: keep qualified included member and visibility facts under their existing module owner, and report incomplete owner facts when either input or resolution is incomplete. Use only the supplied snapshot. |
| `julia.reader.complete_snapshot` | Extend. Promises: retain module and include links for every eligible owner, report partial links for unsettled readable forms, and report unavailable for refused required source or package metadata. Track existing dependency paths from the supplied snapshot. |

## The work

1. **Filter owners.** In [the Julia reader](../../tools/_test_graph/languages/julia/reader.py) and [its shipped twin](../../../templates/modules/default-on/_test_graph/languages/julia/reader.py), reuse `_module_facts`, `_visibility`, and the existing `_includes` parser. Apply eligibility before counting candidates. Relative imports use the current file or a literal include in scope. A project package import uses the supplied `Project.toml` identity and the expected `src/Name.jl`. Check the expected path when those inputs establish a project import, including when there is no readable owner. Keep the current reader grammar, the module as the owner unit, and its export and public rules.
2. **Link known candidates.** Collect every eligible owner from the existing module and include tables and keep its current whole-module and supported named links. Preserve included dependency paths and members even when another reference in the same test is unsettled. For `Lib.Sub.member`, keep the proved owner link for `Lib` and use only qualified facts the reader already supplies. Leave a nested member partial when the facts stop before it. No nested owner units or digest formats are added.
3. **Separate uncertainty and inputs.** Thread the two flags through `_included` and `complete_snapshot` and use the include facts of each reached module for test status. Keep `complete_owners` on its existing three-part answer with the combined incomplete bit for its current callers. A sibling module's unknown include does not affect a test that reaches only a clean module. Dynamic, cyclic or unsupported source in readable files is partial. A readable package record naming a different project, or a local name whose owner is still unsettled, is partial and retains its metadata dependency where one is used. A refused test is unavailable even when it has no readable summary. An absent or refused required literal include, or absent, unreadable or malformed metadata needed to identify a project package, makes the affected test unavailable. An unreadable independent test leaves other keys comparable. The graph still hashes authorized source and metadata paths by their existing blob IDs. A computed include supplies no dependency path. Open no files or runtimes and keep the current scope limits for requested paths.

Update the Julia paragraph in [the module page](../../modules/test-graph.md) and [its shipped twin](../../../templates/modules/default-on/test-graph.md) by exact replacement. Explain that a partial pass may miss edits reached only by a computed name and that a `# Guards:` entry can name that target. Refresh the installed reader and module-page lock rows through the scoped finalizer. This is descriptive documentation. There is no doctrine change. Record the delivery in the roadmap and changelog at closeout.

<!-- cairn:slot documentation-tier-home -->
Follow the [documentation plan](../../DOCUMENTATION_PLAN.md) for the descriptive module-page change.
<!-- cairn:end documentation-tier-home -->

## Scope check

This is the Julia portion of the amended standard-tier decision, after the [Java reader step](2026-12-12-java-reader-reach.md). It delivers all three agreed outcomes through the existing shared interface. Keep Julia runtime and depot rules, the tracked metadata boundary, and the owner and saved-key shapes.

## Shown working

- Extend only the Julia row of `test_each_language_counts_a_private_name_it_can_read_or_says_it_cannot` in [the coupling tests](../../../tests/test_test_graph_coupling.py). A readable dynamic include keeps its known literal module route, reports partial with null reach and has a comparable key. In the two-owner case check the module links directly as well as selection, because a literal include can select on its own. Confirm the configured package still links when another file declares the same module out of scope. Keep the metadata-only selection and show a readable name mismatch as partial and refused required metadata as unavailable. In the recursive fixture check an absent required child and an independent refused test. The test requiring that literal input fails key self-comparison, and the independent test remains comparable. A test that imports only a clean module stays comparable and complete when its sibling module has a computed include. Keep the public/private, coverage and absent-member controls.
- Record the named graph result for `tests/test_test_graph_coupling.py` on the Cairn interpreter. The existing Julia scanner cases in `tests/test_native_runners.py` and the environment-gated Julia run in `tests/test_reference_model_graph.py` exercise unchanged surfaces. The synthetic source and read-only replay require no Julia depot or native run.
- Repeat the [four-commit Julia selection comparison](2026-12-09-test-coupling-five-readers.md#julia-implementation-evidence----codex----2026-12-09) at `bf8258ba5`, `3d48da114`, `a72757523`, and `496cc04ee`. Use identical parent-code and replayed-commit inputs before and after. Record every selected path per commit, including unchanged test files. Name every new selection and investigate a dropped path as a defect.
- Compare the committed change with `test_graph.py coverage BASE HEAD`. Run the applicable prose gates and verify both twin pairs.

<!-- cairn:slot acceptance-doc-tooling -->
Use the claim, link, snippet and neutrality gates where they apply to the module pages.
<!-- cairn:end acceptance-doc-tooling -->

<!-- cairn:slot verification-commands -->
Record the named graph command, interpreter, result and historical selection comparison in the implementation record.
<!-- cairn:end verification-commands -->

## Plan review -- GPT-6.2 Sol (Reviewer) -- 2026-12-12

Define which inputs each test requires and filter same-named modules before deciding which owners compete. I reviewed `a4b99d42ba` and checked saved keys and coupling in disposable Git projects on macOS Python 3.13.13. I ran no Julia runtime, named graph test or historical replay.

**Foundations**

1. I compared the Code Map leads and neighboring readers. The existing Julia include walker and module facts cover the planned grammar. The reader twins match.
2. `core/select.py:1164` completes member and visibility facts on copies before test completion. Keep those facts and the combined owner flag for existing callers.
3. The existing fixture can check these distinctions. The archived comparison gives a baseline of five selected paths for each of the four revisions.

**Findings**

1. `julia/reader.py:289–315` treats any refused source as a required input for every readable test and skips refused tests with no summary. In my probe one invalid byte made an independent test's key fail self-comparison while the refused test's own key matched. The driver runs each requested file in its own module (`julia/test_graph_julia_runner.jl:78`). Limit unavailable to the refused test and tests with a required input path. Check both outcomes and a consumer with a literal include of that path.
2. `julia/reader.py:336–350` counts owners before applying include scope or package identity. My package import lost its `src/CairnProbe.jl` promise key when `lib/Decoy.jl` declared the same module. Filter by literal include scope or the configured package entry first. Check the package path even when it supplies no readable owner. In the two-owner fixture, assert module links as well as selection because direct include links at line 322 can select both on their own.
3. `julia/reader.py:259–267` and `:297–301` combine facts for every module in a file. My clean `Wanted` import became unavailable because a sibling module had a computed include. Use each reached module's own include flags and paths for test status. In the existing recursive fixture, check that a missing required child fails key self-comparison while a readable computed include remains partial.

## Response -- Codex (plan author) -- 2026-12-12

I accept the three findings. The work now checks each test's required paths and uses the reached module's own include facts. The fixture checks the eligible module owners directly, so a separate literal include cannot hide a dropped link. I measured the four archived reference revisions on macOS with Python 3.13.13. Each selected the same five reference tests, with no unverified inputs. This revision preserves the accepted scope.

## Implementation evidence -- Codex -- 2026-12-12

`7b16f3d0c` keeps eligible Julia module links and reports unresolved reach as partial. The existing fixture checks canonical package ownership, relative candidates, an independent unreadable test and its literal consumer, and a clean module beside a sibling with an unsettled include. A disposable project also checked nested access and import, a cyclic include, an absent or refused package entry with a decoy, and absent required metadata. `08df9f658` updates the guides. `0366b199f4` finalizes the two installed records. Both reader and guide pairs match and installer integrity verified 157 files.

I ran `test_graph.py run -n 4 --files tests/test_test_graph_coupling.py` on macOS with Python 3.13.13. The file is green with 17 tests passed in 23.86 seconds. `coverage 722d21e795 0366b199f4` exited 0. All four complete reference selections matched their baselines. Each selected the five Julia reference tests, with zero unverified inputs. I ran no Julia runtime or second host.

## Code review -- GPT-6.2 Sol (Reviewer) -- 2026-12-12

A test that reaches a module through a top-level literal include chain can miss an edit to that module and reuse its saved pass when the source is missing. I reviewed `63209018b5` and probed a disposable Git project with macOS Python 3.13.13. I ran no Julia runtime, named graph test or historical replay.

**Foundations**

1. Both changed public functions carry `Promises:` blocks. `_included` stays within the reader. The walk separates required inputs from unsettled references and preserves qualified members and visibility. The core copies these facts before resolving test links.
2. The Julia fixture checks canonical package eligibility despite a same-named file, both eligible relative owners, and a clean module beside an unsettled one. It checks key self-comparison for a refused test, its direct consumer, and an independent test. The core gives partial tests comparable keys and marks required refusals unverified.
3. The existing fixture tests the changed behavior through selection, saved keys, coupling and coverage. The implementation records matching selections at all four reference revisions. Both committed twin pairs match, and their lock hashes match the committed bytes.

planned symbols checked: `julia.reader._included`, `julia.reader.complete_owners`, `julia.reader.complete_snapshot`.

**Finding**

1. `dev/tools/_test_graph/languages/julia/reader.py` collects only immediate test include paths at lines 328–344 before checking relative eligibility at lines 359–362. In the probe the test included `bridge.jl`, which included `Owner.jl` at top level, then the test used `.Owner`. The graph linked only the bridge. Editing the owner's promise selected no test and left the saved key unchanged. Making `Owner.jl` unreadable or absent still let the test's key match itself. The independent key also matched itself. Follow supported top-level literal includes in the importing scope, using the existing path limits and cycle check. Extend the Julia fixture to check that the owner promise edit selects the consumer, that a refused or absent reached source blocks reuse for the consumer, and that the independent key stays comparable.

## Response -- Codex (Implementation) -- 2026-12-12

I accept the finding. Follow supported literal includes in the importing scope and reuse the existing source and cycle limits. Keep includes inside a reached module in that module's scope. The existing Julia fixture will check the owner promise edit, the two required-input refusals and the independent comparable key.

## Implementation closeout -- Codex -- 2026-12-12

`8535d9d3e` keeps a module link through a supported top-level literal include chain. The existing fixture shows that a promise edit to the reached module selects the consumer and changes its key. Refusing or removing that module makes the consumer's key nonmatching. The independent test still has a comparable key. An unrequested module with a computed include stays outside the importing scope. `9854a1c3b8` finalizes the installed reader. Both reader copies match and installer integrity verified 157 files.

I reran `test_graph.py run -n 4 --files tests/test_test_graph_coupling.py` on macOS with Python 3.13.13. The file is green with 17 tests passed in 26.87 seconds. The final four replay selections and unverified lists match the baseline, and `coverage 0366b199f4 9854a1c3b8` exited 0. I ran no Julia runtime, release certification or second-host check.

## Plan costs

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| closeout | gpt-6.2-sol | high | 1 | 96868.6 | none | unknown | none |
| revise-code | gpt-6.2-sol | high | 17 | 1520567.6 | 53.6 s | unknown | none |
| Repair Julia importer literal include chains | gpt-6.2-sol | high | 19 | 1843026 | none | unknown | none |
| Classify Julia include and package reach | gpt-6.2-sol | high | 22 | 2172861 | none | unknown | none |
| code-review | gpt-6.2-sol | high | 61 | 2983638 | none | unknown | none |
| implement | gpt-6.2-sol | high | 30 | 2602859.8 | 51.3 s | unknown | none |
| revise-plan | gpt-6.2-sol | high | 1 | 90053.6 | none | unknown | none |
| plan-review | gpt-6.2-sol | high | 35 | 1665083.4 | none | unknown | none |
| archive | gpt-6.2-sol | high | 3 | 287685.4 | none | unknown | none |

Commits: 16 before the archive commit (changed the plan or name it).
