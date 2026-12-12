# Split the test suite into a release set and a development set

**Author**: Claude (Strategy)
**Status**: awaiting-review
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/certifying-runs.md`

## Decision summary

Every test file belongs to one of two sets. The release set holds tests that drive a whole product through its public command. They run at the release cut and when named, never on routine changes. The development set holds everything else, and the graph reruns it on changes. Each release file is read test by test. A test that checks one step rather than the whole product moves to a new development file, rewritten to call that step directly. Release files move to `tests/release/`, so a file's set is visible from where it lives.

Proposed paths: `tests/release/`

## Context

On this Mac the suite is 154 test files and 101.8 minutes, summed from each file's last recorded pass in `.git/test-graph/graph-darwin.json`. Two files take 53 minutes of that: `test_test_graph_port.py` (2,140 s, 87 tests) and `test_upgrade.py` (1,032 s, 27 tests). A one-line change to a template or a graph file routinely reruns them. The Maintainer, 2026-12-12: "Anything that adds this much test time for tiny changes is clearly a problem".

Two pieces exist today:
- **The workflow tier.** `[tool.test_graph_roster]` in `pyproject.toml` defines it as "End to end through a public command against a small installed fixture: install, upgrade, profiles and first-use flows". It holds 22 files and 31.7 minutes.
- **Release-only groups.** Nine files are listed under `release_only` (6.9 minutes), and `tests/README.md` > "Which test files run on each host" describes them. Ordinary graph runs omit them, and certification runs them on their named hosts.

The selection sweep at `2f14b50ca` (`dev/scratch/selection-sweep-2026-12-12/`) found that 165 of 582 one-file edits selected at least one workflow test. Of those 165, 128 were template edits.

The Maintainer's direction, 2026-12-12: marking files is "simple and cheap", but the work "should include a read through the tests and moving part of them into a new development set ... for any file marked 'release'".

## Proposal

**1. The rule.** A test belongs to the release set when it drives a whole product through its public command:
- installing or upgrading a fixture project with `install/scaffold.py`;
- running `dev/tools/test_graph.py` end to end in a fixture project;
- the cross-host security sweeps;
- the reference-model graph;
- the release tools' own checks.

A test belongs to the development set when it checks one piece with inputs it builds itself. Security-tier tests stay in the development set, as `tests/README.md` already requires for focused tests of shipped security behaviour. The rule is written once in `tests/README.md`, where a new test's author reads it.

**2. The release set.** It has 32 files: the 22 workflow files, `test_test_graph_port.py` and the nine already listed. They move to `tests/release/`. Their stems stay the same, so the roster's name patterns keep matching. One `release_only` group lists the newly marked files on the hosts they run on today. The roster's `check` gains two refusals:
- a file under `tests/release/` that no `release_only` group lists;
- a listed file outside that folder.

This touches `dev/tools/_test_graph/core/roster.py`, its shipped twin under `templates/modules/default-on/_test_graph/core/` and its lock row. An adopter's roster without that folder is unaffected.

**3. The read-through.** Every release file is read test by test. Each test is sorted one of two ways:
- *stays:* its claim needs the whole product. Examples: an upgrade from a tagged older install keeps local slot edits, or the graph records a run and reuses it.
- *moves:* its claim is about one step. Examples: plan, stage, finalize, a refusal, the lockfile reader, the selector's handling of one guard type, or the store's run log. It is rewritten in a development file to call that step's function directly on a small built input, not by running the whole installer or graph.

The record is a table in the plan: each test, *stays* or *moves*, and where it moved. Files that turn out to be all *stays*, such as the release tools' own checks, are recorded as such and left alone. The order is by cost: the port test and `test_upgrade.py` first, then the other files over a minute, then the rest.

**4. Coverage held during the work.** A file is marked release only after its *moves* tests pass in their development files. At the end, every code file a release file guards is also guarded by at least one development file. The graph's `coverage --current` report checks this.

**Cost.** Marking is a config change, file moves and about 20 roster lines. The read-through is the larger part. The 32 files hold 795 test functions in 24,760 lines, counted at `47407da94`. The plan will split it into chunks of a few files each.

**What this gives up.** A whole-product break, such as a template edit that upgrade mishandles, is found at the release cut and not at the change. Bugfix releases come every few days. A *moves* test still catches a break in its step at change time.

**Expected effect.** The development set falls from 101.8 to about 27.5 minutes before the new development files are added. Their time is measured at the end.

## Rationale

The expensive tests are expensive because they build a whole project to check one step. Testing a step directly is faster and points at the broken step. Keeping a smaller whole-product set at release still shows the pieces work together. The folder makes the split readable without opening `pyproject.toml`.

## Alternatives considered

- **Mark only.** This is cheapest, but installer and graph-command changes would get no check until release. The installer is a high-risk surface (`dev/rules/protected-surfaces.md`).
- **A second guard heading** (`Release guards:`), timing per guarded file. This needs a new test state in the store, status and certification, and a parser change in every language reader. It is a shipped graph feature, too large for the gain.
- **A selection rule by path** (workflow tests rerun only for `install/` edits). This hides the split in the selector, and port-test cost is untouched.
- **Do nothing.** About 53 minutes for many small changes, and over-ten approvals on most plans.

## Documentation / doctrine surface

- `tests/README.md`: the rule, the folder, and the release-only paragraph.
- `dev/rules/testing.md`: one sentence on which set a new test joins.
- `dev/modules/test-graph.md` and its shipped twin, only if the roster `check` refusals are described there.
- Doc tier: `dev/` and the maintainer-only part of `tests/`. No methodology change.

## Evidence / verification plan

**Measured:** times and counts above, from `.git/test-graph/graph-darwin.json` at `47407da94` and from the sweep's `results.jsonl`.

**Shown working:**
- each moved test passes in its development file through the graph;
- the roster `check` refuses both misplacements, each in a fixture with a known positive;
- `select` for a template edit at the end selects no release file;
- `coverage --current` shows every release-guarded code file also guarded by a development file;
- one certification-style run of the release set on the Mac passes.

Runs over ten files need the Maintainer's approval of the count per chunk.

## Signals the change is wrong

- A defect reaches a release cut that a *moves* test should have caught at change time.
- The development set's time climbs back past about 40 minutes.
- Agents name release files in routine runs to get coverage the development set lacks.

## Scope delta

Replaces board step 18 (the port test), which is in the release set here.
