# Give every wholly guarded file in Cairn a promise block, and set Cairn's graph settings to the design

**Author**: Claude Fable 5.2 (`claude-fable-5-2`), Implementation
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: standard. It adds promise text to docstrings and comments and changes two graph settings. It changes no behavior of a high-risk surface. The one setting that could hide a dependency (`text_guards`) is defined, and security-reviewed, in the stored-hash proposal.
**Plan review**: required(Internal)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/conventions.md

## Decision summary

Cairn's tests should guard promises that are written down: every file that a test guards whole gets a promise block, and Cairn's graph settings stop watching pytest and stop reading path text as a guard.

**Terms.** The *graph* is Cairn's test tool (`dev/tools/test_graph.py`, `dev/tools/test_graph_run.py`). A *promise block* is a file's or function's stated promises: a `Promises:` section in a docstring, or a `promises:` comment in a Markdown file. A test *guards* something by naming it in its `Guards:` list. A *whole-file guard* names a file, not a function.

**Already decided.** The design is the strategy note `dev/strategy/2026-11-30-claude-the-promise-graph.md`. The Maintainer (chat, 2026-11-30): "In some instances an entire file can be guarded, but in that case that file needs a promise block." The Maintainer (2026-11-21, quoted in the note): a change to test tooling such as pytest has no effect on saved results.

**What people notice today.** The graph works in modflow_tools and not in Cairn. One measured cause is on Cairn's side: 122 of Cairn's 144 test files guard at least one file that states no promise, so the graph cannot tell a changed promise from any other edit.

**The change.** (1) Write a promise block in each of 96 files, or drop the guard where the test does not check that file. (2) Set `watched_distributions = []`. (3) Once the tool allows it, set `text_guards = false` and list real data reads in `Guards:`. (4) Then fill the graph's store on the Mac, Linux and Windows.

**Costs.** Thirty-six of the files are signed, so their new text joins the Maintainer's step 2 signing list. Forty-eight are shipped templates, so adopters see added text on upgrade. Every edited file's guarding tests rerun once.

## Context

Measured on the Mac on 2026-11-30 at `19972b9f`, from the selector's own index (`_build_index`); no test was run.

- **Whole-file guards without a block.** Tests guard 211 files by path. Of these, 54 Python files have no module `Promises:` section and 42 Markdown files have no `promises:` comment.

| Area | Python | Markdown |
|---|---|---|
| `templates/` (shipped) | 14 | 34 |
| `install/` | 13 | 0 |
| `tests/` helpers | 15 | 0 |
| `dev/tools/` | 8 | 0 |
| `release/` | 4 | 1 |
| `dev/` documents | 0 | 7 |

- **The most-guarded examples.** `install/_scaffold/install.py` (39 test files), `install/_scaffold/upgrade.py` (29), `templates/skills/_lib/session.py` (19): none has a module promise block.
- **An earlier plan already narrowed guards.** `dev/plans/2026-11-28-whole-file-guards-and-run-limit.md` replaced whole-file guards with function names where a test checks one function, and kept "genuine file inputs". The 96 are what it kept. This proposal does not repeat that audit.
- **Signed files.** Thirty-six of the 54 Python files appear in `tests/fixtures/gate_manifest.json`.
- **Settings.** `pyproject.toml` has `watched_distributions = ["pytest"]`. Changing the graph's settings changes the environment fingerprint, so each host runs its canary once.
- **Path text.** The graph treats a data file's name in a test's strings as a guard. Cairn has 827 such pairs of test file and data file; 690 are not in a `Guards:` list, over 158 data files. Examples: 47 test files name `dev/.cairn/profile.yml` and 40 name `dev/.cairn/cairn-lock.yml`. In the two I read, the name is a file in a fixture project the test builds, not Cairn's own file.

## Proposal

**1. Promise blocks.** For each of the 96 files, the implementer reads the tests that guard it and does one of two things.

- Writes a promise block that states, in plain words, the behavior those tests check. Each promise must map to at least one assertion; a promise no test checks is left out, not invented.
- Removes or replaces the guard, when the test does not check that file's behavior. Likely cases are `dev/PLANNING.md`, an archived proposal and the two lifecycle templates.

A Markdown block is the existing HTML comment form, invisible when rendered. `dev/rules/testing.md` gains one sentence: a whole-file guard needs a promise block in the guarded file. One assertion joins Cairn's existing guard-declaration test so the count stays at zero.

**2. Stop watching pytest.** Set `watched_distributions = []` in `[tool.test_graph]`. Cairn has no other runtime library to watch.

**3. Path text.** After the stored-hash proposal's part 5 exists, read the 158 files, add each real read to the reading test's `Guards:`, and set `text_guards = false`.

**4. Fill the store.** After 1 and 2, run the graph on each host for every test file that is not green. The Maintainer approved this run on 2026-11-30 (recorded at `c4e2023e`); the preview's file counts are shown before each run.

**Delivery.** One plan, at most five chunks: settings and rule; Python blocks; template blocks with the install lock refreshed; the store runs; then path text. Parts 1, 2 and 4 need no tool change. The eight Markdown files outside `templates/` count as promise owners only after the stored-hash proposal's part 4, so they and part 3 wait for it; revive them when that tool change is implemented.

**Timing.** The Python blocks change signed files. They should land before the Maintainer prepares the step 2 signing, or wait until after it.

## Rationale

The graph's rule is that a result is current while the promises it guards are unchanged. A file with no promise block gives that rule nothing to hold. Writing the block also shows, file by file, whether the guard is real.

## Alternatives considered

1. **Narrow every whole-file guard to functions.** The 2026-11-28 plan already did this where it fits; the rest are files used whole.
2. **Let the tool treat a block-less file as one implicit promise.** No writing, but it keeps today's behavior under a new name, and the Maintainer's rule asks for the block.
3. **Do nothing.** Cairn's graph keeps selecting by file edits, and its store stays unfilled.

## Documentation / doctrine surface

`dev/rules/testing.md` (one sentence); `pyproject.toml` settings; docstrings and comments in the 96 files; `CHANGELOG.md` if the project's rule records template text changes. No change under `docs/methodology/`.

## Evidence / verification plan

### Tests required

One assertion in the existing guard-declaration test: no test guards a whole file that has no promise block. No other new test; the blocks describe behavior that existing tests already check.

### Examples / smoke checks

`python tests/check_cairn.py`; the measurement script rerun, expecting 0 of 211; `python install/scaffold.py --dry-run` after template edits; `status` on each host after the runs.

#### Security preflight — five questions, answered in writing

N/A: no trust boundary added or widened. The `text_guards` setting's risk (a data file read but not listed) is answered in the stored-hash proposal, and part 3 here lists the reads before the setting changes.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

Promise blocks that restate file names without behavior; a reviewer's sample finding promises with no assertion behind them; selection for an ordinary commit no narrower than today after the blocks land.

## Scope delta

**Scope delta**: preserved. N/A: opening text.

## Assurance path

**Assurance path**: standard. Docstring and comment text and two graph settings; no security surface's behavior, trust root or install contract changes. Template text does ship to adopters.

**Not checked.** I ran no tests. I read two of the 158 path-text cases. I did not count how many install-lock entries the template edits change, or check whether the changelog rule records them.
