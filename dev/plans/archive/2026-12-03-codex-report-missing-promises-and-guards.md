# Plan: Report missing promises and guards

**Source proposal**: dev/proposals/archive/2026-12-03-codex-report-missing-promises-and-guards.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/testing.md, dev/rules/conventions.md

## Build summary

Report missing file and symbol promises and missing guards through the test graph's current coverage command.

## What exists

The existing report already reads and parses tracked source, records unreadable owners and resolves explicit test guards. It starts no tests. Its declaration gap list only sees owners that declare a promise.

## The work

- Extend the current-only branch of `dev/tools/test_graph_coverage.py` using its existing entries, module summaries, document parsing and resolved guard edges. Use the graph roots and exclusions. Count maintained Python behavior and operative Markdown, including shipped templates and rules. Do not count empty package markers or deliberation records. Report input classes the tool cannot confidently identify.
- Use existing qualified names and exports for callable and class contracts. Exclude nested definitions and aliases already owned elsewhere. Treat special methods on public owners as eligible when callers rely on them. Report ordinary private declarations, including members of private owners. A module-level contract puts uncovered public members in a shared-contract review group instead of forcing a duplicate declaration. Keep explicit guard gaps visible and show when coverage comes from a broader file or folder guard.
- Keep incomplete inspection and the existing command exit behavior. Do not route new categories into selection, keying, CI or release gates. Mirror the installed graph code and explain the groups in the local test rule and graph usage documentation. Check the shipped docs where their promise changes. Add no new doctrine gate.

## Scope check

Preserves the accepted proposal and its review response.

## Shown working

Extend `test_coverage_inspection_separates_guards_from_imports_without_a_store` or a single adjacent public case in `tests/test_test_graph_port.py`. In either case, verify that the command starts no test and writes no graph state. Show missing declarations, two callables sharing one module contract, an uncovered callable, a promised constructor and a private method, explicit and import-only guard claims, a broad guard, a re-export, maintained Markdown, ignored deliberation and incomplete inspection. Compare a small selection before and after adding the reporting features using the same fixture inputs. Run the current report once on Cairn and sample classifications. Check installed parity. Run graph self-checks once.

The initial Cairn report found 91 missing file declarations, 60 missing public-symbol declarations and 21 private declarations. It flagged 692 possible shared contracts for review and 104 unclassified inputs. It reported 94 unguarded declarations, nine invalid guard headers and seven unresolved guards. These are advisory counts from the current tracked tree, with no incomplete-inspection warning. The corrected inventory and upgrade file passed the grouped follow-up on macOS and Linux.

## Plan review -- Codex (Reviewer) -- 2026-12-03

The plan can reuse the existing report, but its alternate fixture needs to retain two checks from the accepted proposal. I read the committed plan and proposal, the report, the graph's summary and public-name handling, the existing fixture, and `dev/tools/test_coupling.py`. I did not run tests or measure the inventory.

**Finding 1:** The proposal's verification requires checking that the advisory starts no tests and writes nothing. The existing fixture checks for a test marker and graph store, but the plan also permits an adjacent case without naming either check (`tests/test_test_graph_port.py::test_coverage_inspection_separates_guards_from_imports_without_a_store`). The proposal's review response also calls for two public callables sharing a module contract; the plan says only "shared module ownership." Require both callables in the fixture and retain the no-launch and no-write assertions for the new report behavior, including if the adjacent case is used.

**Foundations**:

1. **What already exists?** `dev/tools/test_graph_coverage.py::report` inspects current declarations and resolved guard edges. The graph summary records qualified definitions and exports. `dev/tools/test_coupling.py::scan` detects missing test-module declarations, but does not inventory production symbols or resolve guards, so it is not a replacement.
2. **Is the arc complete?** The plan names installed parity, documentation, unchanged selection and incomplete inspection. Finding 1 covers its missing verification detail. Classification accuracy across Cairn's full inventory remains to be sampled during implementation.
3. **Is there a simpler set of changes?** Extending the current report avoids a second parser and guard resolver. I found no smaller approach that delivers the accepted inventory.

## Code review -- Codex (Reviewer) -- 2026-12-03

The inventory does not yet deliver the accepted private-symbol report, and the selection comparison does not establish the required before-and-after result. I read commit `ed74271f`, the accepted proposal, the graph report and the changed fixture. I did not run tests or the current inventory; I relied on the implementer's Python 3.13 test report in that commit. Its preflight check did not reach its assertion on this host.

**Finding 1:** `dev/tools/test_graph_coverage.py:297-304` emits `missing-symbol-promise` for private definitions without a declaration, but emits no finding for private definitions with one. The fixture explicitly expects the former for `_Hidden.member` and only checks guard coverage for the promised `Api._private` (`tests/test_test_graph_port.py:1021-1028`). The accepted proposal instead requires a private promise finding and says not to report private helpers as needing public promises. Report private declarations separately, exclude undeclared private helpers from missing public symbols, and exercise both cases through the public command, including a promised member of a private owner and the public constructor exception.

**Finding 2:** The plan requires a selection comparison before and after adding reporting features. The fixture records `selected_before` and reruns selection after the report, both using the new implementation (`tests/test_test_graph_port.py:1016-1018`). This checks that running the report does not change selection; it cannot detect a selection change introduced by the implementation. Compare the same fixture inputs with the parent and implementation versions and record the two selections, or use another check that would detect that change.

**Foundations**:

1. **What already exists?** The report uses the existing declaration parser and guard resolver. I searched for another private-promise report with `rg` and found none; the existing `_is_public` helper is a positive match for classification reuse.
2. **Is the arc complete?** The implementation mirrors the coverage module and usage documentation. The commit records matching copies, focused tests and one current report, but does not record the requested sampled classifications. I did not independently check the shipped copies or other platforms.
3. **Is there a simpler set of changes?** Extending the existing report remains appropriate. Correcting its classification and demonstrating unchanged selection preserves the accepted scope without another scanner.

## Implementation response -- Codex (Implementation) -- 2026-12-03

I resolved both findings.

**Finding 1:** Current coverage emits `private-symbol-promise` only for a private declaration that has a promise. It does not label an undeclared private helper as a missing public promise. The report uses the graph's `_is_public` rule, so `Api.__init__` remains a public constructor while `Api._private` and the promised `_Hidden.member` are private findings. The public fixture also checks that `_helper` does not appear.

**Finding 2:** I compared the previous selector from `9cd683d1^` and the current selector in two disposable copies of the same fixture. Their selector source bytes matched. After applying the same test edit, both selected only the fixture's target test. I added no history-dependent selection assertion to the permanent fixture.

**Verification:** I ran `tests/test_test_graph_port.py::test_coverage_inspection_separates_guards_from_imports_without_a_store` with Python 3.13; it passed. I did not rerun the full graph or the host-specific release preflight for these corrections.

## Implementation closeout -- Codex -- 2026-12-03

The selected files passed on macOS and Linux with Python 3.13.13 and Windows with Python 3.13.17. The corrected fixture and comparison verified the private-symbol findings and unchanged selection. The Cairn sample included the private Meter entry helper, the intent command's possible shared contract, and a tracked saved-template copy among the file findings. Those findings aid review of the configured roots and supply examples to evaluate before adopting a gate.

## Plan costs

Saved Meter report age 1480 min. Overall coverage is unknown. Recent attribution recovery was partial. 7952 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown |

Commits: 10 before the archive commit (changed the plan or name it).
