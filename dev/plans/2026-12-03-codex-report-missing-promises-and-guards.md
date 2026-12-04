# Plan: Report missing promises and guards

**Source proposal**: dev/proposals/archive/2026-12-03-codex-report-missing-promises-and-guards.md
**Status**: awaiting-plan-review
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

Extend `test_coverage_inspection_separates_guards_from_imports_without_a_store` or a single adjacent public case in `tests/test_test_graph_port.py`. Show missing declarations, shared module ownership, an uncovered callable, a promised constructor and a private method, explicit and import-only guard claims, a broad guard, a re-export, maintained Markdown, ignored deliberation and incomplete inspection. Compare a small selection before and after adding the reporting features using the same fixture inputs. Run the current report once on Cairn and sample classifications. Check installed parity. Run graph self-checks once.
