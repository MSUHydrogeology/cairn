# Plan: Remove wording dependencies from Cairn's tests

**Source proposal**: dev/proposals/archive/2026-12-15-codex-markdown-guards.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: none yet
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md), [Verification](../agent_collaboration.md#verification)

## Build summary

Let authors reword instructions and diagnostics while keeping tests sensitive to the failures users care about.

## What exists

The graph selects whole test files. The template checks in `tests/unit/test_upgrade_layout_and_modules.py` share a file with recovery, migration, and collision tests. `TestOptionalContributing` and `TestInstallCore` in `tests/unit/test_install_components.py` already exercise the optional-file decision and rendering. Both files belong to the same tier and environment check. The other checks already have public readers, real temporary repositories, and captured command results.

**Planned symbols.** None. Reuse existing cases and fixtures. Record any necessary local helpers here as the work proceeds.

## The work

1. **Inventory.** Read the 31 files with explicit Markdown guards, including glob guards. Trace broad patterns, test data, and helpers. Search tracked tests, support code, and executable verification outside `tests/`, including the examples, reference models, release scripts, and embedded test programs. Look for phrases in assertions, regexes, exception matches, captured output, expected results, and parametrized inputs. A disposable Python search at `a72cea744` found both messages at `tests/test_engine_copy_fallback_contained.py:220` and 221. Read the matches in context. Exclude sample inputs, test failure explanations, historical records, and syntax actually consumed as data. Check renamed or indirectly constructed expectations separately. Ship no scanner.
2. **Installer and Markdown.** Fold the three `TestTemplateGatingSafety` cases into the component checks. Keep exact solo and team choices, both preset results, marker removal, supplied project name and absence of the raw token, and integrity. Keep those checks independent of the large file. Build the old merge base and local edits from fixture data and check that upstream differs. Keep the directory and no-write controls. Transfer the guide guard and reason only when the large file uses that template solely for setup. Guard the contributor template too. Resolve actual citations in `tests/test_documentation_plan_module.py` and retain the known citation sources. Keep copy, path, inventory, and reader checks. Remove a guard only with its last dependency, checking overlapping globs.
3. **Other assertions.** Work by test family across the inventory. For each removed phrase identify the remaining observation in the plan or its linked commit. For refusals retain the input, exact refusal class or return status, distinguishing facts, path or offending identifier, and promised effects. Check unchanged files, absence of writes or launches, redaction, and escaped untrusted output where applicable. Verify the two installer warnings independently and keep the forged-line control. For the operator case in `tests/release/test_upgrade.py`, keep the mismatch and affected path, successful finalize, and exact preservation of both parties’ inputs. Keep machine interfaces, numeric limits, security controls, and fixture content. Avoid substituting a shorter phrase, a generic exception, or mere nonempty output. If behavior cannot be distinguished, resolve it before cutting the assertion. Preserve host marks, skip rules, and scientific controls. Add no permanent cases.
4. **Guidance.** In `dev/rules/testing.md` and `templates/core/dev/rules/testing.md`, replace the wording exception with the accepted rule. Explain what property of a generated document justifies a guard. Ask about harmless rephrasing once in Sweep C of `dev/release/RELEASE_PROCESS.md`. Keep the collaboration rule. Refresh affected install records through the existing release procedure.

## Scope check

The Maintainer added, “One modification: removing wording pins that might exist in other files as well.” Follow the evidence across the repository. No doctrine surface. No changes to graph machinery, configuration, release requirements, or production behavior. Agent evaluations belong to v0.13. Keep the existing code review and one plan-stage Security Review for protected checks.

## Shown working

Use disposable comparisons with `test_graph.py select` for an ordinary sentence change to the shipped agent guide and a real upgrade edit. Confirm only the former leaves the expensive file out and still reaches the component file. Check broken substitution, lost project content, a missing citation, and a forged diagnostic using disposable inputs or the kept negative controls. Compare the guard changes and read the final diff for losses. Run `test_graph.py coverage`, inspect the selected development files and affected release files, and preview before running permanent tests through the graph. Obtain the required count approval above ten. Record timings, environment checks, host, interpreter, and gaps. Run claims, links, snippets, neutrality, board, and integrity checks. Archive with Meter.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- GPT-6.1 Terra (Reviewer) -- 2026-12-15

**Findings:** None.

**Coverage:** I compared the plan at `2f80db63f` with the accepted proposal and its Maintainer modification. I read the citation reader and its nonempty-source controls in `tests/test_documentation_plan_module.py`, the component test locations, and the guide-dependent upgrade fixtures in `tests/unit/test_upgrade_layout_and_modules.py`. I repeated the plan's warning search against `tests/test_engine_copy_fallback_contained.py` and searched assertions on command output across tests and examples; the latter found wording in `tests/test_scaffold_loader_checks.py`. The inventory step includes those surfaces. I checked that the plan retains the citation controls, fixture independence, and the two warning conditions, and that it calls for the graph selection comparisons and negative controls in the accepted proposal.

I did not run tests or exhaustively classify the repository's assertions. The scope of the inventory and the adequacy of each replacement remain to be established during implementation; a search alone cannot prove the absence of indirectly constructed wording pins. The independent Security Review covers the protected checks.

## Plan Security Review -- GPT-6.2 Sol (Internal Security Reviewer) -- 2026-12-15

I read the accepted proposal and plan at `2f80db63f`, checked the two installer files against the test roster, and traced the advisory and directory refusals from the CLI to their checks. I ran no tests or planted faults.

1. **Anchor each advisory assertion in a separate fact.** The project lockfile supplies the hostile version. The running checkout supplies the trusted comparison. The renderer attaches version skew to an existing fork finding. The protected test therefore needs positive evidence that the CLI emits the confirmed fork for the fixture’s facade and engine, and separate evidence that it emits the version comparison with the escaped recorded value. The escaped value alone could remain even if the fork verdict disappears or becomes unconfirmed. Specify both observations, retain the forbidden standalone line check, and exercise the existing case against independent loss of the fork verdict and of escaping. See `tests/test_engine_copy_fallback_contained.py:192`, `install/_scaffold/lockfile.py:674`, and `install/_scaffold/upgrade.py:6942`.
2. **Isolate malformed review data from a live directory.** The existing parameterized apply test creates a directory even for missing, empty, and incomplete `directory_observed` metadata. An unrelated refusal can share the same status and leave the same bytes intact. Before cutting the diagnostic checks, require evidence that those metadata variants refuse with the tracked path still regular and that complete metadata then reaches the independent live-directory refusal. Reuse the existing fixture and a disposable paired comparison. Keep the lock, cache, directory contents and stage preservation checks. See `tests/unit/test_upgrade_layout_and_modules.py:1939` and `install/_scaffold/upgrade.py:4652`, `:4692`, and `:5054`.

The existing installer component and apply fixtures cover these observations. The checks need no production interface or permanent test case.
