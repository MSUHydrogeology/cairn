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

**The problem.** Nothing remembers a pass, and tests are chosen by which file names a change touches. One paragraph edited in `AGENTS.md` selected 23 test files and 16 minutes; one pin change at the v0.8.1 cut selected 62 of 87 Linux files (36 minutes) and 63 of 88 Windows files (an hour); the Mac's whole suite takes about an hour.

**The change, in five parts.** (A) A **promise board**, offered in #103 from modflow_tools: per platform, a record of which test files are green on which content; a change makes stale only the tests that guard what changed, and nothing else reruns. Promises live with the code they describe. (B) **Parallel runs** with `pytest-xdist`. (C) A short **test ladder** in one rules file, `dev/rules/testing.md`: which tests are permanent, when each kind runs, and three guard rules. (D) **Promises for Markdown** that instructs an agent. (E) One re-check that Cairn's wording does not push testing too often.

**Choices.**

1. **Certification.** (a) The cut certifies from the board on each platform, with no whole-suite run: `certify` shows every test file green on its current content, or accepted for that platform, and a random sample of green files is rerun as a spot check (recommended). A spot-check failure sends that platform to a whole run. It changes the frozen release comparator, so it takes a Security Review and a signing. (b) Keep the Mac's whole-suite run at the cut for one release while the board builds history.
2. **Adopters.** (a) The board is Cairn's own in v0.9 and is offered to adopters as a default-off module after one release of use (recommended). (b) It ships as a module in v0.9.
3. **Schema owner.** Cairn owns the tool and its configuration schema once it ships; modflow_tools then takes Cairn's copy (recommended).

## Context

modflow_tools built the board under heavy review (two Security Review passes): three standard-library files of about 4,200 lines and about 7,500 lines of tests, configured by one table. Measured there: a change reruns a median 2.1% of the default run's seconds, against 56% for choosing tests by name; replayed over 52 past failures, the selector chose the failing test in 45 (86.5%). Cairn has 142 test files in five tiers (`tests/test_tiers.json`); its rule today is "the tests written for it, and at most five test files that can see it" (`dev/agent_collaboration.md` > "Verification"), and its runner refuses a run of more than 40 files (`tests/conftest.py`). On the Mac, the whole suite took 10 minutes with eight `xdist` workers against about an hour serially; 12 tests failed only in parallel. The [testing assessment](../strategy/2026-11-20-claude-peer-testing-assessment.md) found three ways a run looks green when it is not, and no Cairn rule against any of them.

## Proposal

**A. The promise board.** Cairn adopts modflow_tools' three files as `dev/tools/test_board.py` (the selector), `test_board_run.py` (the board) and `test_board_plugin.py` (the pytest plugin), with their configuration table; the plan settles where the table lives, since Cairn has no `pyproject.toml`.
- The selector only parses: it follows imports, the promises each test file names, and the data files a test names. It never imports or runs repository code.
- The board records, per platform and in the Git folder shared by all worktrees, which test files passed at which content. `run` starts only stale files; `run --retry` reruns failed and skipped ones; `board` shows the state; `certify` runs nothing and says whether every file is green or accepted. `run --full` needs the Maintainer's word.
- A change to a function reruns the tests that guard it. If the public promises are unaffected, the change does not cascade. A file green before that then fails is logged as a miss, and that file then names the changed function's promise.
- **Promises live with what makes them.** Each public entry point states its promises in its docstring, and each Markdown file a tool or agent relies on states its machine-read promises in the file; a test file names the promises it guards. modflow_tools lists promises in test files instead, but there a promise vanishes when its test is removed, the person changing the code does not see it, and a promise no test guards cannot be listed. So the selector is changed to read promises from the code, and the change is offered back to modflow_tools. Promises added to engine or frozen files join step 6's signing.
- An environment fingerprint guards the records; when it changes, a small canary set runs first.
- **Gate before the rules change.** Cairn's suite may gain least (97 of its 135 test files mentioned `subprocess` when the assessment counted). The plan's first step replays Cairn's own history through the selector. The board becomes the rule only if the median rerun after a change is at most 20% of a whole run and the selector catches at least 85% of past failures. If not, B, C and E still stand, and certification stays as it is today.

**B. Parallel runs.** `pytest-xdist` becomes a development dependency, opt-in with `-n N`, which the board passes through. The plan fixes the 12 parallel-only failures (in `test_git_read`, `test_git_read_routes`, `test_prose_tools`, `test_doc_drift_tools`, `test_oracle`, `test_portable_security_sweeps`, `test_repin`, `test_security_stack` and `test_session_kernel`). It makes the single-process hooks in `tests/conftest.py` (strict-run membership, the seeded shuffle, the broad-run guard) work under workers, or refuse plainly. One slice runs serial and parallel on each platform and must give the same pass, fail and skip sets. Worker counts follow each host: 8 on the Mac, fewer on the Windows VM (4 GB), little gain on the Linux VM (2 CPUs).

**C. The test ladder.** These rules go in a new `dev/rules/testing.md`, the one home of Cairn's testing rules, routed once from `RULES.md`. The testing words in `RULES.md`, `dev/agent_collaboration.md` > "Verification" and `dev/rules/working-agreements.md` shrink to pointers. `dev/rules/certifying-runs.md` keeps certification, and the shipped testing module stays the adopters' guidance, which `testing.md` cites for what they share. Rules 1, 2 and 4 use the board and take effect once A passes its gate; until then today's selection and certification stand.
1. Check a change with the board. If nothing a test file reads has changed, do not run it again, whether it passed, skipped or failed.
2. The whole suite runs only on the Maintainer's word. Certification is the board's record on each platform with a spot check (choice 1).
3. A permanent test guards a promise through a public entry point, and never pins text. A check written to get a change right is development work: run it in the scratch folder, record the result, and delete it before the work is archived.
4. Kinds of test run at fixed times: development runs are what the board selects; the release-only files and the security family are certified on the Mac, as `dev/rules/certifying-runs.md` says today, from the board's record.
5. Three guards. A run that executes no test, or fewer than were chosen, fails and says what it left out. A failure counts as a host failure only against a baseline at the starting commit. A run shows that the code under test came from the checkout it ran in.

**D. Promises in Markdown that instructs an agent.** Much of Cairn is Markdown that tells an agent what to do: `AGENTS.md`, skills, rules and templates. Changing it changes behavior, but no unit test checks what an agent will do. So its promises split in two. The parts a machine reads (markers, headings, paths, commands and word limits that a tool or another file relies on) are promises, tested through the tool that reads them, never by pinning sentences. The meaning of an instruction is checked by the prose gates and review when it changes, and, where a behavior matters enough, by a recorded agent trial at release, not by the suite. To the board, a Markdown file is a listed data file: an edit reruns only the tests that list it. These promise rules go in `dev/rules/testing.md` too.

**E. Wording.** The 2026-11-21 change replaced 675 sentences in 57 files that asked for tests, runs or controls, but its search was not run again afterwards. The plan runs it once over the governing texts, templates and shipped copies, and rewrites what still asks for more testing than C allows.

**Not covered.** The consumer, which removes tests after each release, follows the rules work. Science projects' own testing guidance is unchanged. LHM's record tool is the baseline to beat, not a part of this.

## Rationale

Testing time is spent rerunning tests whose inputs did not change. Remembering a pass per content removes most of it, and promises keep a change from cascading. Parallel runs cut what remains. The ladder stops the suite regrowing, and the gate means the rule changes only on Cairn's own evidence.

## Alternatives considered

- **Parallel runs alone.** Cheapest; over-selection by name stays.
- **LHM's per-file record tool.** Built, but a median 22% of its default tests rerun after a change (modflow_tools' board: a median 2.1% of default-run seconds), and it remembers files rather than promises.
- **Write Cairn's own tool.** It duplicates a reviewed tool and splits the schema.
- **Keep promises in test files, as modflow_tools does.** Simpler to port, harder to maintain (A).

## Documentation / doctrine surface

Proposed paths:
- `dev/tools/test_board.py`, `dev/tools/test_board_run.py`, `dev/tools/test_board_plugin.py` — the board, with the plan's configuration file.
- `dev/rules/testing.md` — the one home of Cairn's testing rules.

Edited in plans: `RULES.md` (one routing row), `dev/agent_collaboration.md` > "Verification" and `dev/rules/working-agreements.md` (to pointers), the shipped testing module where shared doctrine changes, `tests/conftest.py`, `tests/test_tiers.json`, `dev/rules/protected-surfaces.md`, `CHANGELOG.md`, and, under choice 1 (a), `dev/rules/certifying-runs.md`, `release/RELEASE_PROCESS.md` and `release/check_release_test_members.py`.

## Evidence / verification plan

### Tests required

The board brings its own promise tests, ported and not rewritten. The replay gate in A is recorded as one measurement. The serial-versus-parallel slice in B runs on each platform. Each guard in C is shown failing on a planted case: an empty run, an old failure reported as new, and code imported from another checkout.

### Examples / smoke checks

After a one-function change, `run` starts only that function's test files. After a wording edit to `AGENTS.md`, it starts only the tests that list `AGENTS.md`.

#### Security preflight

The board's store is untrusted input: a malformed path rejects the whole store. Results are accepted only from the expected plugin file. The pytest argument list is fixed, so no configuration value can add one, and `certify` runs nothing. The residual risk is a stale file left green by a dependency the selector does not see. The miss log makes it visible, and at the cut the spot check reruns a random sample of green files; a failure there sends that platform to a whole run.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

The replay gate fails. A defect reaches a release that a file left green would have caught, or the miss log grows each release. Serial and parallel runs disagree. Agents run whole suites anyway. Testing time at the next cut is not shorter.

## Scope delta

**Scope delta**: none yet; new work. It carries v0.9 step 2 of `dev/PLANNING.md`.

## Assurance path

**Assurance path**: high-assurance. It changes how every change and every release is verified.
