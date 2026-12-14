# Refuse plain pytest on Cairn's permanent tests

**Author**: Claude (coordinator, claude-e4f56026)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: required(Internal)
**Opened**: 2026-12-13
**Reviews**: none yet
**Rules that apply**: [Testing](../rules/testing.md)

## Decision summary

Cairn's `tests/conftest.py` refuses a pytest run that the test graph did not start, before any test runs, with one line naming `python -B dev/tools/test_graph.py run --files <paths>`. The tests and documents that start plain pytest on Cairn's tests on purpose change with it.

## Context

On 2026-12-13, four agents in a row ran plain pytest on permanent test files: both plugin-boundary implementers, plan 2's code reviewer and the fold-reviews implementer. The runs covered several hundred tests each and more than 39 minutes on the release-only port file. Plain pytest records nothing, so the graph runs every one of those files again. The Maintainer called it "Profligate testing waste".

`dev/rules/testing.md` already forbade it. Commits `95119ddd9` and `cdda2d6e5` reworded the testing rule and the implementer and reviewer sentences in `dev/agent_collaboration.md` to say so plainly. Plan 2's reviewer ran its tests after the first of those commits, because it read the rule only afterwards. The Maintainer then asked: "Can we have test files refuse to be run by plain pytest somehow?" and "Yes write that light proposal for the plain-pytest refusal".

Every graph launch of pytest passes the plugin's `--graph-results` option (`languages/python/runner.py` line 312).

## Proposal

1. **The refusal.** A new `_refuse_plain_run(config)` in `tests/conftest.py`, called first in its `pytest_configure`, raises `pytest.UsageError` unless one of these holds:
   - `--graph-results` is set, which means the graph started the run;
   - `--collect-only` is set, which runs no test;
   - `--quality-gate-shuffle-seed` is set, which is `tests/quality_gate.py`'s own order-independence run.

   There is no environment variable or other override. The refusal covers only files under `tests/`. Temporary test code kept outside `tests/` still runs under plain pytest, as the testing rule allows.
2. **The tests that start plain pytest on Cairn's tests on purpose.** A search finds five:
   - `tests/test_broad_run_guard.py` (line 104);
   - `tests/test_native_marks_collection.py` (line 49);
   - `tests/release/test_security_check.py` (lines 404 and 509);
   - `tests/release/test_release_members_contract.py` (line 91);
   - `tests/run_windows_interpreter_binding.py` (line 48).

   The implementation reads each one. It either passes the graph's option, where the test exists to check `conftest.py` behaviour, or adds a case showing the refusal. Tests that start pytest in a temporary project without Cairn's `conftest.py` are unaffected.
3. **The broad-run guard in the same file.** It stays: graph launches still pass through it, with the graph's approved-files variable (`runner.py` line 350). Parts that only a plain run could reach are removed, with nothing left in their place. The implementation names each one it removes.
4. **Documents that tell people to run plain pytest on these tests.** Each gets the graph command instead:
   - `docs/methodology/runtime-contract.md` line 200;
   - `install/BOOTSTRAP.md` line 969;
   - `install/DEPENDENCY_BUDGET.md` line 170;
   - `dev/release/gitleaks-version-support.md` line 24.

  

This is Cairn's own suite only. Shipping a refusal to adopters, in the test-graph module, would be a separate change.

## Rationale

The rule was in front of each agent, and three of the four had read it. A one-line refusal at the moment of the mistake costs one wasted command, instead of minutes of runs that record nothing. There is nothing for an agent to iterate on: the message names the command to use.

## Alternatives considered

- **Rules only.** Already done twice today. The fourth breach came after the first rewording.
- **An environment-variable override.** It would become the next thing agents set.
- **Making the refusal hard to get around.** Testing is not a trust root (`dev/rules/testing.md`). The refusal stops habit and accident, not an agent set on getting past it.

It can be got around with `--noconftest`, a fake `--graph-results`, a copied test file, or an edit to `conftest.py`. Each of these shows plainly in the command or the diff.

## Documentation / doctrine surface

- `tests/README.md` gains one sentence under the testing rule's link.
- The four documents in item 4 change.
- No doctrine in `docs/methodology/` changes beyond the command on line 200 of `runtime-contract.md`.

## Evidence / verification plan

- **Measured.** In a throwaway worktree at `cdda2d6e5`, adding the hook to `tests/conftest.py` made `test_graph.py select HEAD~1 HEAD` select three files: `tests/test_broad_run_guard.py`, `tests/test_native_marks_collection.py` and `tests/unit/test_test_graph_select.py`. It also printed two "setup review" lines. The edit does not mark the suite stale.
- **Shown working.** The five tests in item 2 run through the graph, together with `tests/unit/test_test_graph_select.py`. A direct check shows that `python -m pytest tests/test_board.py` exits with the refusal and runs no test. That check runs a refusal, not a test.

## Signals the change is wrong

- A legitimate tool or person needs plain pytest on Cairn's tests often enough to want an override.
- Agents start passing `--noconftest` or a fake `--graph-results` routinely.

## Review -- Claude (Reviewer, light) -- 2026-12-13

**Tier**: usual

The idea is sound: a one-line refusal at the moment of the mistake is cheaper than a fifth round of rewording. I read the proposal against the tree at `f2dcd00f0`. I ran no test and did not repeat the throwaway-worktree measurement.

**Foundations**

1. **Should this happen as framed?** Yes. `--graph-results` is passed at `dev/tools/_test_graph/languages/python/runner.py` line 312 (twin under `templates/modules/default-on/`), and `pytest_configure` at `tests/conftest.py` line 638 already hosts the guard.
2. **How does it fit?** It makes the direct-pytest route in the broad-run guard dead (finding 2).
3. **Best alternative.** None better; the proposal's own list stands.
4. **What would show it wrong.** The two signals listed are enough.

**Findings**

1. **The document list is not set-wide.** Item 4 names four documents. About 40 test-module docstrings carry a "Run:" line with `python -m pytest tests/...` or `bootstrap/tests/...` (for example `tests/test_skills_onboarding.py:24`, `tests/test_content_scan.py:14`, `tests/test_python_floor.py:17`). `install/SAFETY.md` lines 669 and 675 and `install/DEPENDENCY_BUDGET.md` line 119 also say plain pytest. After the change each tells a reader to run a command that now refuses. Satisfier: add them to item 4, or name why they stay, and re-run the search.
2. **The README paragraph on direct pytest is missing.** `tests/README.md` lines 33 to 37 teach `CAIRN_APPROVED_TEST_FILES` and `CAIRN_FULL_SUITE` for direct pytest. Item 3 removes the guard code that only a plain run reaches, but "Documentation surface" says only one sentence is added to the README. Satisfier: list those lines and `testing.md`'s approval pointer as edited, and say which of `_approved_partial_files` and `_approved_whole_suite` are removed.
3. **"The implementation names each one it removes" leaves scope open.** This is a rule-weakening check, so the removal list belongs in the proposal. Satisfier: name the functions and env variables now.
4. **BOOTSTRAP and DEPENDENCY_BUDGET are install files.** If adopters receive them, the graph command for Cairn's own tests would reach them. Satisfier: state whether they ship, or confirm the edit is Cairn-only wording.

**Does any rule weaken?** The direct-pytest approval route is removed; the graph route keeps the same bound. Intended, but say so in the Decision summary.
