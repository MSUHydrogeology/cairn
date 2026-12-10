# Organize the Meter's tests by component

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: none (light work has no plan)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`

## Decision summary

Regroup the tests that exercise `meter.py` into one test file per component of `_meter/`, moving them unchanged and repointing each file's `Guards:` list, the same way the `session.py` tests were done, and apply the testing rule's promise level (outward) while doing it.

Proposed paths: `tests/meter_support.py`, `tests/test_meter_launcher.py`.

## Context

The board row "Organize the tests by component" left the Meter's tests until the shared-helpers work was archived; group 3 is archived. The Maintainer, 2026-12-09: "the Meter's tests: ... as a light proposal: regroup them by component and apply the testing rule." The precedent is `dev/plans/archive/2026-12-08-organize-session-tests-by-component.md`.

Measured 2026-12-09 at `21d31fd33` with `grep` and `ast`; nothing run:

* `meter.py` is now a launcher over `templates/skills/_lib/_meter/` (nine files: `config`, `ledger`, `linereader`, `pricing`, `readers`, `report`, `scan`, `stages`, `__init__`; 6,389 lines).
* Two test files are about it: `tests/test_meter.py` (47 test functions, 1,295 lines) and `tests/test_meter_split.py` (15, 233 lines, launcher loading and package layout). Other files only name the Meter (`test_package_loader.py`, `test_scaffold.py` and similar) and are not in scope.
* `test_meter.py` mixes components: reader tests per provider, ledger schema and lock tests, stage tying, pricing, report output and config maps.
* Two other places name the files: `pyproject.toml` (lines 206-207) and a `win32` row for `tests/test_meter.py` in `tests/graph_accepted.txt`.

## Proposal

One step at a time, each commit by explicit path, no plan (light):

1. **Sort, move nothing.** With `ast`, assign each of the 47 tests to a `_meter/` component by what it calls, not by name. Keep the table outside the repo. Tests that go through the whole command, not one component, go to a `test_meter_launcher.py`; `test_meter_split.py` stays as it is.
2. **Move unchanged**, one commit per new file (`test_meter_<component>.py`), with a shared fixture or the `Setup` class going to `tests/meter_support.py` only if two new files need it. Bodies, decorators and parametrization are cut and pasted. The emptied `test_meter.py` is deleted; the `pyproject.toml` names and the `graph_accepted.txt` row follow the file they name.
3. **Repoint `Guards:`** to the component file in `_meter/` (function before file), keeping the installed twin under `dev/tools/_meter/` and installer files a test still runs; `Whole-file guard reasons:` follow.
4. **Apply the testing rule.** Where a moved test pins a private name, a count or wording the rule says not to, state the promise in the component's docstring and assert that instead. This is the only place test bodies change; each such edit is its own commit.
5. **Check once**: an `ast` before-and-after record (same tests, source equal except step 4); `test_graph.py select` for an edit in each component names its own file; `coverage --current` against a saved baseline shows nothing new.

Cost: a few small commits, no code under `_meter/` changes, and no new tests for prose. Risk: a tier or `native` mark lost in a move; step 1 records both per test and step 5 compares them.

## Rationale

The graph re-selects a test when a guarded path changes. A 1,295-line file guarding the whole package reruns for any Meter edit; one file per component reruns only what an edit can affect. It also makes the next Meter change easier to review.

## Alternatives considered

* Do nothing: the Meter tests keep rerunning as one block and keep guarding the launcher.
* Regroup only, skip step 4: cheaper, but leaves the testing rule unapplied; the Maintainer asked for both.

## Documentation / doctrine surface

No rule text changes. `tests/README.md` or `dev/modules/` pages naming `test_meter.py`, if any, are repointed. Routing per [`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md).

## Evidence / verification plan

Step 5 above. One recorded graph run of the new files (host, file count and time shown to the Maintainer first if over ten files). Not a scientific result, so no expected-value check.

## Signals the change is wrong

A moved test fails that passed before; an `ast` comparison shows a lost test, mark or tier; or the launcher file holds most of the tests, which would mean the component boundary does not fit them.

## Scope delta

**Scope delta**: preserved.

## Review -- claude-reviewer -- 2026-12-09

**Tier**: usual (light)

**Conclusion: REVISE.** The aim is sound: a 1,295-line file that guards the whole package reruns for every Meter edit. But the proposal's own "signal the change is wrong" fires on a count I took from `4173ae44c`, so the split by component has to be justified or reshaped before acceptance.

What I did. I read the proposal, the committed `tests/test_meter.py` and `tests/test_meter_split.py`, `pyproject.toml` lines 206-207 and the `graph_accepted.txt` row. With `ast` on a copy of that commit's file, I counted which tests reach the code only through the whole command. I did not run any test, the graph or `coverage`, and I did not read the session precedent plan.

Measured:
- `tests/test_meter.py` has 47 tests. 40 of them use `run_meter`, `read_export`, `refresh_after_work` or `runpy`, which all drive the whole command. The module docstring says the same ("exercised through its command line"). Only about 7 tests could be assigned to one component by what they call.
- The file's `Whole-file guard reasons` say each component is guarded because "every test" goes through it (`scan`, `ledger`, `stages`, `linereader`, `config`, and `readers` for every provider test).
- The `test_meter_split.py` count (15) and the pyproject and `graph_accepted.txt` details match the proposal.

**Foundations**

1. **Should this happen as framed?** Not as framed. Step 1 says tests that go through the whole command go to `test_meter_launcher.py`. By my count that is about 40 of 47, so the launcher file would hold most of the tests, which is the proposal's own "signals the change is wrong". The component files would be small (a handful of tests each) and the launcher file would still rerun for every Meter edit.
2. **How does it fit the project?** The promise level here is already outward (a person runs the command and reads its files). The session tests were different if their tests called `session.py` pieces directly; the proposal should say whether that is so here. Splitting end-to-end tests by "what they call" would also make the narrowed `Guards:` lists untrue: each of those tests really does depend on the other components, so a per-component guard would let an edit to `ledger.py` skip tests that read the ledger. That loses selection safety for a rerun saving.
3. **Best alternative.** Keep the end-to-end tests in one `test_meter_command.py` (or leave `test_meter.py`), with a full guard list. Move out only the roughly 7 tests that really reach one component, and give them component-specific guards. Or do nothing and add a short promise statement to the existing docstring. Either costs less and does not shrink any guard list.
4. **What would show it wrong.** The step 1 table: if the launcher bucket holds over half the tests, withdraw or reshape. My count already says it does.

**Findings**

1. **The signal is already met.** Satisfier: put the step 1 table (test, component, by what it calls) into the proposal now, before acceptance, or narrow the scope to the tests that reach one component.
2. **Guards would become false.** Satisfier: state that a test reaching a component only through `refresh` keeps that component in its `Guards:`, so the saving is smaller than the Rationale says. Say what rerun reduction is expected, in number of tests per edited component.
3. **Step 4 is vague.** Satisfier: name a few tests that pin a private name, count or wording, or say none do. Without that, "apply the testing rule" has no checkable scope.
4. **Shared setup.** `Setup`, `run_meter` and the log helpers (lines 65-206) are used by nearly every test, so `tests/meter_support.py` is certain, not conditional. Say so, and say whether the 40 tests in one file would then still need it.
5. **Tier.** Light fits: no code under `_meter/` changes and no input path is added.

Not run: tests, graph selection, coverage. Does any rule weaken or disappear? Not in prose; the risk is the narrowed guard lists in finding 2.
