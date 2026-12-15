# Plan: Remove wording dependencies from Cairn's tests

**Source proposal**: dev/proposals/archive/2026-12-15-codex-markdown-guards.md
**Status**: ready-to-implement
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: plan usual 256b582cf (GPT-6.1 Terra, 2026-12-15), plan security d62d615b8 (GPT-6.2 Sol, 2026-12-15)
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

**Work assignments.** The coordinator owns `tests/unit/`, the tests outside `tests/`, non-test-prefixed files directly in `tests/`, guidance, and verification. Three implementers divide the other tests.

- A through P covers `test_*.py` directly in `tests/` whose first letter after the prefix is a through p. Include the Markdown citation test and both fork warnings.
- Q through Z covers the other `test_*.py` directly in `tests/`, plus `tests/contract/` and `tests/integration/`.
- Release and security covers `tests/release/` and `tests/security/`.

Each implementer searches their own files, checks actual output and source, names the surviving checks in commit bodies, and reports any gaps. The coordinator runs the graph. Search leads from the disposable read are in the coordinator’s private scratch directory. Commit only owned paths and release claims. No edits to graph code.

**Protected distinctions.** In the fork fixture require the confirmed finding for the supplied facade and engine, the trusted comparison, and the escaped version independently. Probe the loss of the finding and of escaping separately. Keep the forged-line control. For missing, empty, and incomplete review metadata first apply with the tracked path still regular. Keep the original directory and preservation checks too. Confirm that complete observations reach the live collision. In the reference models keep the overflow input, case refusal, and absence of outputs in each native suite.

## Scope check

The Maintainer added, “One modification: removing wording pins that might exist in other files as well.” Follow the evidence across the repository. No doctrine surface. No changes to graph machinery, configuration, release requirements, or production behavior. Agent evaluations belong to v0.13. Keep the existing code review and one plan-stage Security Review for protected checks.

## Shown working

Use disposable comparisons with `test_graph.py select` for an ordinary sentence change to the shipped agent guide and a real upgrade edit. Confirm only the former leaves the expensive file out and still reaches the component file. Check broken substitution, lost project content, a missing citation, and a forged diagnostic using disposable inputs or the kept negative controls. Compare the guard changes and read the final diff for losses. Run `test_graph.py coverage`, inspect the selected development files and affected release files, and preview before running permanent tests through the graph. Obtain the required count approval above ten. Record timings, environment checks, host, interpreter, and gaps. Run claims, links, snippets, neutrality, board, and integrity checks. Archive with Meter.

## Review outcomes

1. Ordinary review found no defect. I included the additional loader checks in the inventory.
2. Security, fork advisory — taken under Protected distinctions. Check the finding and the version independently.
3. Security, directory observations — taken under Protected distinctions. Separate invalid metadata from an actual directory collision.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |
