# Faster testing: a promise board, parallel runs and a test ladder

**Author**: Claude Opus 5.5 (`claude-opus-5-5`), Strategy
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy — it changes how every change is checked and may change how a release is certified; it adds a tool and a pytest plugin, and edits the run guards in `tests/conftest.py`.
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-23
**Rules that apply**: dev/rules/certifying-runs.md, dev/rules/protected-surfaces.md, dev/rules/conventions.md, dev/rules/working-agreements.md
**In brief**: Cairn reruns far more tests than a change can affect; this keeps, on each platform, a record of which test files passed on which content, reruns only what a change made stale, runs that in parallel, and keeps only tests that guard a promise.


## Decision summary

**The problem.** Nothing remembers a passing test, and tests are chosen by which file names a change touches. One paragraph edited in `AGENTS.md` selected 23 test files and 16 minutes; one pin change at the v0.8.1 cut selected 62 of 87 Linux files and 63 of 88 Windows files; the Mac's whole suite takes about an hour.

**The change.** (A) A **promise board** (#103, from modflow_tools): per platform, a record of which test files passed on which content; a change reruns only the tests that guard what changed. Promises live with the code they describe. (B) **Parallel runs** with `pytest-xdist`. (C) A **test ladder** in one rules file, `dev/rules/testing.md`. (D) **Promises for Markdown** that instructs an agent. (E) One re-check that Cairn's wording does not push testing too often.

**Choices.**

1. **Certification.** (a) Each platform certifies from the board: `certify` shows every test file green on its current content, or accepted for that platform, and a random sample of green files is rerun; a failed sample sends that platform to a whole run (recommended). It changes the frozen release comparator, so it takes a Security Review and a signing. (b) Keep the Mac's whole-suite run for one more release.
2. **Adopters.** (a) Cairn's own first, offered to adopters as a default-off module after one release of use (recommended). (b) A module in v0.9.
3. **Schema owner.** Cairn owns the tool and its configuration schema once it ships (recommended).

## Context

modflow_tools built the board under heavy review; #103 holds its design, measurements and reviews. There, a change reruns a median 2.1% of the default run's seconds, against 56% when tests are chosen by name. Cairn's testing rules are spread over `RULES.md`, `dev/agent_collaboration.md`, three rule files and the shipped testing module, and the [testing assessment](../strategy/2026-11-20-claude-peer-testing-assessment.md) found three ways a run looks green when it is not, with no Cairn rule against any.

## Proposal

**A. The promise board.** Cairn adopts modflow_tools' board (a selector, a runner and a pytest plugin: `dev/tools/test_board.py`, `test_board_run.py` and `test_board_plugin.py`) once modflow_tools has moved promises out of test files, which the Maintainer is doing there now. Each public entry point states its promises in its docstring; each Markdown file a tool or agent relies on states its machine-read promises in the file; each test file names the promises it guards. The selector only parses (imports, named promises, named data files) and never runs repository code. The board keeps, per platform and in the Git folder all worktrees share, which test files passed on which content. It runs only stale files, logs a green file that later fails as a miss, and runs a canary set when the environment changes. A full run needs the Maintainer's word. Once the board is built, a signing and a first green run on each platform give later work a green board to start from; promises added to engine or frozen files join that signing.

**Gate.** The plan first replays Cairn's history through the selector. The board becomes the rule only if the median rerun after a change is at most 20% of a whole run and the selector catches at least 85% of past failures. Otherwise B, C and E still stand, and selection and certification stay as they are.

**B. Parallel runs.** `pytest-xdist` becomes an opt-in development dependency (`-n N`). The plan fixes the 12 tests that fail only in parallel and makes the single-process hooks in `tests/conftest.py` work under workers or refuse plainly. Serial and parallel runs must give the same results on each platform. On the Mac the whole suite took 10 minutes with eight workers, against about an hour.

**C. The test ladder.** A new `dev/rules/testing.md` becomes the one home of Cairn's testing rules, routed once from `RULES.md`. The testing words elsewhere shrink to pointers; `dev/rules/certifying-runs.md` keeps certification, and the shipped testing module stays the adopters' guidance.

1. Check a change with the board. Do not rerun a file whose inputs have not changed, whatever its last result.
2. The whole suite runs only on the Maintainer's word.
3. A permanent test guards a promise through a public entry point and never pins text. A check written to get a change right runs in the scratch folder and is deleted before the work is archived.
4. Development runs are what the board selects; the release-only files and the security family are certified on the Mac.
5. Three guards: a run that executes fewer tests than were chosen fails and says what it left out; a failure counts as a host failure only against a baseline at the starting commit; a run shows that the code under test came from its own checkout.

Rules 1, 2 and 4 wait for the gate.

**D. Markdown that instructs an agent.** Changing it changes behavior, but no unit test checks what an agent will do. Its machine-read parts (markers, headings, paths, commands, word limits) are promises, tested through the tool that reads them, never by pinning sentences. An instruction's meaning is checked by review and the prose gates and, where a behavior matters enough, by a recorded agent trial at release. To the board, a Markdown file is a listed data file: an edit reruns only the tests that list it.

**E. Wording.** The plan reruns, once, the search behind the 2026-11-21 change that removed sentences asking for tests, and rewrites what still asks for more than C allows.

**Not covered.** The consumer follows the rules work. Science projects' own testing guidance is unchanged.

## Rationale

Most testing time reruns tests whose inputs did not change. Remembering a pass per content removes it, promises keep a change from cascading, parallel runs cut what remains, and the gate changes the rules only on Cairn's own evidence.

## Alternatives considered

- **Parallel runs alone.** Selection by name still over-selects.
- **LHM's record tool.** Built, but it remembers files, not promises, and reruns more.
- **Cairn's own tool.** It duplicates a reviewed tool and splits the schema.

## Documentation / doctrine surface

Proposed paths:
- `dev/tools/test_board.py`, `dev/tools/test_board_run.py`, `dev/tools/test_board_plugin.py` — the board and its configuration file.
- `dev/rules/testing.md` — Cairn's testing rules.

Edited in plans: `RULES.md`, `dev/agent_collaboration.md`, `dev/rules/working-agreements.md`, the shipped testing module, `tests/conftest.py`, `tests/test_tiers.json`, `dev/rules/protected-surfaces.md`, `CHANGELOG.md`, the docstrings of public entry points, and under choice 1 (a) `dev/rules/certifying-runs.md`, `release/RELEASE_PROCESS.md` and `release/check_release_test_members.py`.

## Evidence / verification plan

### Tests required

The board keeps only the tests that guard its own promises. The gate is one recorded replay. B's serial-versus-parallel comparison runs once per platform. Each guard in C is shown failing on a planted case.

### Examples / smoke checks

After a one-function change, the board starts only the test files that guard that function's promises. After a wording edit to `AGENTS.md`, it starts only the tests that list `AGENTS.md`.

#### Security preflight

The board's store is untrusted input; results are accepted only from the expected plugin; no configuration value can add a pytest argument; `certify` runs nothing. Residual: a dependency the selector cannot see leaves a file green. The miss log shows it, and the certification sample catches some before a release.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

The gate fails. A defect reaches a release that a stale green file would have caught. Serial and parallel runs disagree. Agents run whole suites anyway. The next cut is not shorter.

## Scope delta

**Scope delta**: none; new work, carrying v0.9 step 2 of `dev/PLANNING.md`.

## Assurance path

**Assurance path**: high-assurance. It changes how every change and every release is verified.
