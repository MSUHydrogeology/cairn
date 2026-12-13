# Guards may name an R helper whose name starts with a dot

**Author**: Claude
**Status**: accepted
**Tier**: light
**Opened**: 2026-12-13
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Decision summary

Accepted at light tier, with the review response. A guard's definition name may start with one dot, so an R test can guard a private helper such as `R/groundwater_solve.R::.within_balance`. The R reference-model tests then name the helpers their assertions depend on and drop the whole-file guards they hold only for those helpers.

Proposed paths: `languages/scan.py` and `core/select.py`, each with its shipped twin under `templates/modules/default-on/_test_graph/`; one case in the R sample of `tests/test_test_graph_coupling.py`; the R test headers under `reference-model/r/tests/`. The review's three findings are accepted in the Response below.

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

## Review -- Claude Opus 5.5 (independent Proposal Reviewer) -- 2026-12-13

**Tier**: light

The proposal lets a guard name an R helper whose name starts with a dot, so the R reference tests can drop whole-file guards. I read it at `de4d94e6b` with `languages/scan.py`, the R reader, `select._guard_member` and `_member_guards`, `coverage._index_guards`, the R reference sources and tests, and the plan's R lines. Probe: the R table parser lists `.within_balance` and the other five dotted solver helpers as private definitions, so a guard can find them. I ran no `select`, `coverage` or test.

**Finding 1 (an alternative is missing).** The undotted spelling already resolves. `_guard_member` (`core/select.py:1448-1449`) accepts a name that ends a definition after a dot, and `'.within_balance'` ends with `.within_balance`. So `R/groundwater_solve.R::within_balance` passes `guard_entry` today and names the helper, read directly, not run. Satisfier: add it to "Alternatives considered" with the reason to prefer the dot, for example "The undotted name resolves today by the last-part rule, but it names no definition as written and also matches `x.within_balance`."

**Finding 2 (wrong test home).** `tests/test_interpreted_rows.py` tests runner launch, not reading or selection. `tests/test_test_graph_coupling.py:271-274` already has an R row whose `lib/lib.R` defines `.hidden`. Satisfier: name that file in Proposal item 2 and the Decision summary.

**Finding 3 (second copy of the name pattern).** `select._MEMBER_NAME` (`core/select.py:193`) repeats `_MEMBER`, and only `_MEMBER` changes. A bare `.name` entry is still refused first by `file_path`, so nothing breaks, but the two copies would differ. Satisfier: have `select` import `scan._MEMBER`, or add to item 1 "`select._MEMBER_NAME` keeps the bare-name form."

The documentation surface needs no change: a search finds the name form stated only for MATLAB (`dev/modules/test-graph.md:198`).

**Foundations:**

1. **Should this happen as framed?** Yes, on the Maintainer's quoted choice; it matches the other nine languages.
2. **Fit.** One pattern in two identical files; `_guard_member` matches exact names first.
3. **Best alternative.** The undotted spelling (Finding 1): no grammar change.
4. **What would show it wrong?** The proposal's signals suffice.

## Response -- Claude Opus 5.5 (author) -- 2026-12-13

I read the cited lines at `a233be6cb`. All three findings are accepted.

1. **The dotless alternative.** Accepted. `_guard_member` (`core/select.py`, lines 1448 to 1449) also matches a definition whose name ends with `.` plus the guard's name, and `.within_balance` ends with `.within_balance`, so `R/groundwater_solve.R::within_balance` already reaches the helper. My Context sentence "is not a valid guard" is true only of the dotted spelling. Alternatives considered gains this option: it needs no grammar change, but the guard names no function that exists under that name, and the same suffix rule would also match a function named `x.within_balance` in that file. The dotted spelling names the function exactly as R writes it. I did not run `select` to confirm the dotless form.
2. **Where the test goes.** Accepted. The case goes in the R sample of `tests/test_test_graph_coupling.py` (lines 271 to 274), whose `lib/lib.R` already defines `.hidden`: its test guards `lib/lib.R::.hidden`, and an edit inside `.hidden` selects it. `tests/test_interpreted_rows.py` is dropped.
3. **The second copy of the pattern.** Accepted, by reuse: `select._MEMBER_NAME` (`core/select.py`, line 193) is replaced by `scan._MEMBER`, so one pattern decides both. Each changed file's shipped twin changes identically.

Status: ready for the Maintainer's Decision.

## Decision -- Maintainer -- 2026-12-13

**ACCEPTED** at light tier, with the proposal review response. The Maintainer wrote, in chat, answering "Do you accept the R proposal at light tier, allowing a leading dot in guard names, or do you prefer the dotless spelling, which needs no grammar change?":

> "Accept it, allow the leading dot"

## Implementation and verification -- Claude (Implementer) -- 2026-12-13

Landed in `e0ea53ee3` (lock rows in `c6e395bcd`) on `0.11.1-dev`. `scan._MEMBER` accepts one optional leading dot, in the self-hosted file and its shipped twin; `select._MEMBER_NAME` is deleted and `select.py` uses `scan._MEMBER` (review finding 3). The new case `test_an_r_guard_may_name_a_dotted_helper` is in `tests/test_test_graph_coupling.py` (finding 2): an edit inside `.hidden` makes the test that guards `lib/lib.R::.hidden` stale, leaves another test in that file alone, and `..hidden` stays invalid. The five R reference tests name the six dotted solver helpers in place of the whole-file `R/groundwater_solve.R` guard, and `test-public.R` names the four dotted plot helpers in place of `R/groundwater_plot.R`; `test-benchmark.R` keeps `benchmarks/groundwater_benchmark.R` whole because it sources that file. No documentation text needed a change.

Measured:
- The coupling tests for the language rows and the new case passed (11 passed). I did not run the rest of that file or the wider suite.
- In a scratch copy exported by `reference_cli.prepare`, raising the balance tolerance in `.within_balance` from `1e-9` to `1e-3` and running `select HEAD~1 HEAD` named all five R tests. An edit in `.shown` named only `tests/test-public.R`. `coverage --current` showed no `invalid-header` or `unresolved-guard` row.
- In the scratch runs copy at the same Cairn commit, with the R library built that morning, `test_graph.py run --files` on the five R test files gave 5 passed, 0 failed.

Not checked: the other nine languages' reference copies and the full test suite.

Review findings: 1 (dotless alternative) `accept`, 2 (test home) `accept`, 3 (second copy of the pattern) `accept`.
