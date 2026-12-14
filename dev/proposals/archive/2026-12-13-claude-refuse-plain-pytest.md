# Refuse plain pytest on Cairn's permanent tests

**Author**: Claude (coordinator, claude-e4f56026)
**Status**: accepted
**Proposed tier**: light
**Plan review**: required(Internal)
**Opened**: 2026-12-13
**Reviews**: proposal usual dfe6136b7 (Claude (Reviewer, light), 2026-12-13)
**Rules that apply**: [Testing](../../rules/testing.md)

## Decision summary

Accepted at light tier. Cairn's `tests/conftest.py` refuses a pytest run that the test graph did not start, before any test runs, with one line naming `python -B dev/tools/test_graph.py run --files <paths>`. The tests and documents that start or teach plain pytest on Cairn's tests change with it. The direct-pytest approval route (`CAIRN_APPROVED_TEST_FILES` set by hand) goes away with plain runs; the graph's own approval of a larger run keeps the same bound.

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
3. **The broad-run guard in the same file stays whole.** Graph launches still pass through it: the runner drops `CAIRN_FULL_SUITE` and sets `CAIRN_APPROVED_TEST_FILES` itself for an approved larger run (`runner.py` lines 342 and 350), so `_approved_partial_files` stays in use. `_full_suite_override` and `_approved_whole_suite` stay for the quality gate's order-independence run, which sets `CAIRN_FULL_SUITE=1` (`tests/quality_gate.py` line 172). No guard code is removed.
4. **Text that tells people to run plain pytest on these tests.** One search, `git grep -n -E "python3? -m pytest"` outside archives, evidence and subprocess calls, finds it all. Each gets the graph command, `python -B dev/tools/test_graph.py run --files <path>`, or is deleted where it only repeats that:
   - the "Run:" lines in the docstrings of 46 test files under `tests/`, such as `tests/test_python_floor.py` line 17; these are deleted, because a test file is run through the graph like every other;
   - `docs/methodology/runtime-contract.md` line 200 and `dev/release/gitleaks-version-support.md` line 24;
   - `install/BOOTSTRAP.md` line 969, `install/DEPENDENCY_BUDGET.md` lines 119 and 170, and `install/SAFETY.md` lines 669 and 675. Three of these name an install tests folder that no longer exists, and they get the test file they mean;
   - `tests/README.md` lines 33 to 37, which teach `CAIRN_APPROVED_TEST_FILES` and `CAIRN_FULL_SUITE` for direct pytest. They are rewritten to say the graph sets the first and only the quality gate sets the second.

None of these files ships to adopters: `install/` has no row in the lock file, `docs/methodology/` and `dev/release/` stay in Cairn, and adopters do not receive Cairn's `tests/`.

  

This is Cairn's own suite only. Shipping a refusal to adopters, in the test-graph module, would be a separate change.

## Rationale

The rule was in front of each agent, and three of the four had read it. A one-line refusal at the moment of the mistake costs one wasted command, instead of minutes of runs that record nothing. There is nothing for an agent to iterate on: the message names the command to use.

## Alternatives considered

- **Rules only.** Already done twice today. The fourth breach came after the first rewording.
- **An environment-variable override.** It would become the next thing agents set.
- **Making the refusal hard to get around.** Testing is not a trust root (`dev/rules/testing.md`). The refusal stops habit and accident, not an agent set on getting past it.

It can be got around with `--noconftest`, a fake `--graph-results`, a copied test file, or an edit to `conftest.py`. Each of these shows plainly in the command or the diff.

## Documentation / doctrine surface

- `tests/README.md` lines 33 to 37 change, as item 4 says.
- The other text in item 4 changes.
- No doctrine in `docs/methodology/` changes beyond the command on line 200 of `runtime-contract.md`.

## Evidence / verification plan

- **Measured.** In a throwaway worktree at `cdda2d6e5`, adding the hook to `tests/conftest.py` made `test_graph.py select HEAD~1 HEAD` select three files: `tests/test_broad_run_guard.py`, `tests/test_native_marks_collection.py` and `tests/unit/test_test_graph_select.py`. It also printed two "setup review" lines. The edit does not mark the suite stale.
- **Shown working.** The five tests in item 2 run through the graph, together with `tests/unit/test_test_graph_select.py`. A direct check shows that `python -m pytest tests/test_board.py` exits with the refusal and runs no test. That check runs a refusal, not a test.

## Signals the change is wrong

- A legitimate tool or person needs plain pytest on Cairn's tests often enough to want an override.
- Agents start passing `--noconftest` or a fake `--graph-results` routinely.

## Review outcomes

Review `dfe6136b7` (Claude (Reviewer, light), 2026-12-13):

1. Taken: item 4 now covers everything one search finds, including the 46 docstring "Run:" lines and three `install/` lines.
2. Taken: item 4 rewrites `tests/README.md` lines 33 to 37.
3. Taken: item 3 names each part of the guard and why it stays; nothing is removed.
4. Taken: item 4 states that none of these files ships to adopters.
Rule-weakening answer taken: the Decision summary says the hand-set approval route goes away and the graph's bound stays.

## Decision -- Maintainer -- 2026-12-13

**Tier**: light

**ACCEPTED.** The Maintainer wrote:

> "Yes, I accept the plain-pytest refusal proposal at light"

## Implementation verification -- Claude (claude-e4f56026) -- 2026-12-13

Built in `0e078f3d4` (the refusal, the five tests, 45 test docstrings, `tests/README.md` and the five documents) and `a8c6781f8` (Cairn's `test_command` in `dev/.cairn/profile.yml` and the lockfile now gives the graph command).

- **Direct check.** `python -m pytest tests/test_board.py` exits with the refusal and runs no test (implementer's report).
- **Graph run,** Mac, Python 3.13.13: the six files in Evidence ran once, 252 passed and 1 failed. The saved graph shows `tests/test_broad_run_guard.py`, `tests/test_native_marks_collection.py`, `tests/release/test_release_members_contract.py` and `tests/test_python_floor.py` green. `tests/unit/test_test_graph_select.py` was green and is now stale because a later plan edited it.
- **The one failure is not from this change.** `test_run_bandit_clean_with_bandit_present` in `tests/release/test_security_check.py` fails because Bandit reports B113, "requests without timeout", at `templates/skills/_lib/_meter/launches.py` lines 64 and 141 and `readers.py` line 1287. I read those lines: each is a lookup in a Meter dictionary parameter named `requests`, not a web request. The Maintainer said: "Failing tests elsewhere don't prevent that".
- **Not run.** `tests/run_windows_interpreter_binding.py` is Windows-only.
- **Left open.** The new helper `tests/_graph_started.py` and `main` in `tests/run_windows_interpreter_binding.py` have no guard entries, so the graph lists them as unguarded.
