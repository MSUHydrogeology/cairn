# Guards may name an R helper whose name starts with a dot

**Author**: Claude
**Status**: proposed
**Tier**: light
**Opened**: 2026-12-13
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Proposed at light tier. A guard's definition name may start with one dot, so an R test can guard a private helper such as `R/groundwater_solve.R::.within_balance`. The R reference-model tests then name the helpers their assertions depend on and drop the whole-file guards they hold only for those helpers.

Proposed paths: `dev/tools/_test_graph/languages/scan.py` and its shipped twin `templates/modules/default-on/_test_graph/languages/scan.py`; one case in an existing R reader test (for example `tests/test_interpreted_rows.py`); the R test headers under `reference-model/r/tests/`.

## Context

R marks a function private by starting its name with a dot. The R reader follows that rule: "A name that starts with a dot is private" (`templates/modules/default-on/_test_graph/languages/r/reader.py`, line 10; `_visible`, line 32). The reference model's R copy has ten such helpers, among them `.within_balance`, `.field`, `.number` and `.boundary` in `R/groundwater_solve.R`, and `.profiles` and `.shown` in `R/groundwater_plot.R`.

A guard names a file, a folder, or one definition as `path::name`. The name must match `_MEMBER` in `languages/scan.py` (line 63), `[A-Za-z_]\w*!?(?:\.[A-Za-z_]\w*!?)*`, which refuses a leading dot. `guard_entry` (line 100) applies it, so `R/groundwater_solve.R::.within_balance` is not a valid guard.

So the R tests guard `R/groundwater_solve.R` and `R/groundwater_plot.R` whole, with a `computed-load` reason, and any edit in either file reruns every R test that holds that guard. The other nine reference-model languages name their private helpers where an assertion depends on one. This is the reference-model plan's open `Remaining:` line (`dev/plans/2026-12-13-reference-model-function-promises.md`, line 170).

The Maintainer chose this in chat, 2026-12-13, answering "Do you want choice (A), a proposal to allow a leading dot in guard names, or choice (B), keeping R's whole-file guards?": "A, allow the leading dot".

## Proposal

1. **The grammar.** Let a guard's definition name start with one optional dot: `\.?[A-Za-z_]\w*!?(?:\.[A-Za-z_]\w*!?)*`. The rest of the pattern is unchanged, so `Class.method` and Julia's `name!` read as before. A path part still may not start with a dot (`file_path`, line 95); only the name after `::` changes. Change the self-hosted file and its shipped twin identically.
2. **One test case.** No test checks `guard_entry` directly (a search of `tests/` finds none), so the case goes beside the existing R reader cases: an R test whose list names `R/x.R::.helper` is selected by an edit inside `.helper`, and `..helper` stays an invalid entry.
3. **The R reference tests.** Each R test that holds a whole-file guard only to reach a dotted helper names that helper instead, and drops the file guard and its reason line. A whole-file guard stays where the test reads or loads the file for another reason.

This is a change to which tests a change selects, which `dev/rules/protected-surfaces.md` says needs a proposal and a Maintainer Decision.

## Rationale

Every other language can guard a private helper by name, and the testing rule asks a test to guard what its assertions depend on. A dot is R's only marker of privacy, so without it an R project must choose between whole-file guards, which rerun every test, and making a helper public to guard it. No existing guard changes meaning: the new form was refused before.

## Alternatives considered

Keep the file guards (the Maintainer's option B): no change, and any edit in an R helper file keeps rerunning all its tests. Rename R helpers without the dot: they would become public under the reader's rule and need promises of their own. Allow a leading dot only for R: the grammar is shared and language-blind, and no other language's names start with a dot, so a per-language rule adds a branch with no benefit.

## Documentation / doctrine surface

If `dev/rules/testing.md` or the graph's module page states the guard name form, one sentence there gains "may start with a dot". No rule changes meaning.

## Evidence / verification plan

- The new case passes, and the existing reader and selection tests still pass (`test_graph.py run --files` on the changed test files).
- In a scratch copy that `reference_cli.prepare` exports, commit an edit inside `.within_balance` and run `select HEAD~1 HEAD`: it names exactly the R tests that now guard that helper, where before it named every test with the file guard. `coverage --current` in that copy shows no new `unresolved-guard` or `invalid-header` row.
- The R reference tests pass once in that copy.

## Signals the change is wrong

A guard with a leading dot resolves to the wrong definition or to none. An entry that was invalid before, other than a single leading dot on the name, becomes valid. An R edit inside a dotted helper selects no test after the change.
