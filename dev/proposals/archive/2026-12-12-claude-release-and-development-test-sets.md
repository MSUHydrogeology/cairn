# Split the test suite into a release set and a development set

**Author**: Claude (Strategy)
**Status**: accepted
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/certifying-runs.md`

## Decision summary

Every test file belongs to one of two sets. The release set holds tests that drive a whole product through its public command. They run at the release cut and when named, never on routine changes. The development set holds everything else, and the graph reruns it on changes. Each release file is read test by test. A test that checks one step rather than the whole product moves to a new development file, rewritten to call that step directly. Release files move to `tests/release/`, so a file's set is visible from where it lives. Routine runs fall from about 100 to about 33 minutes before the new development tests are added. The Response below governs where it differs from the Proposal.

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

## Review -- Claude (Reviewer) -- 2026-12-12

**Verdict**: REVISE, with five findings to fix before acceptance. The split is sound and the direction matches the Maintainer's words. Checked at `934265e66`: `pyproject.toml` lines 39 to 300, `dev/tools/_test_graph/core/roster.py` (`classify`, `release_only_files`, `release_only_problems`, `find_test_files`), `.git/test-graph/graph-darwin.json`, `tests/README.md` line 54, `dev/release/portable_security_policy.json`. I ran a read-only script over the roster and the store. I ran no test and no `select`, and I did not read the 795 tests.

**Checked and holding**
- The 22 workflow files and their 31.7 minutes are right (script over `classify`). The nine `release_only` files are 6.9 minutes. Together with `test_test_graph_port.py` that is 32 files and 74.3 minutes. The 53-minute figure for the port test and `test_upgrade.py` is right (2,140 s plus 1,032 s).
- A file under `tests/` in a subfolder is already found and classified by stem (`find_test_files` uses `rglob`; `tests/security/` and `tests/contract/` exist), and `repository_root` walks up from `__file__`, so a move to `tests/release/` breaks no path lookup that I could find.

**Findings**

1. **The saving is overstated by the nine files that already do not run.** Ordinary graph runs already omit the nine `release_only` files (`tests/README.md` line 54), yet "falls from 101.8 to about 27.5 minutes" subtracts all 32 files. What new marking removes from routine runs is 22 workflow files plus the port test, 67.4 minutes, not 74.3. My own sum over the 154 current files from the store is 106.9 minutes, not 101.8, so the baseline also needs its method stated. Satisfier: exact words giving the routine total (release-only files excluded) and the new removal, with the commands that produce them. The "Signals" threshold of 40 minutes then needs re-reading against that baseline.

2. **The roster cannot take "one group" as written, and it refuses the Mac-only files as proposed.** `release_only_problems` refuses any file on both `release_only` and `system_independent`. Four of the 22 workflow files are on `system_independent`: `test_first_session_report`, `test_presets`, `test_profiles_smoke`, `test_retire_wrapper` (and `test_upgrade_inventory_digests`, five in all). They run on the Mac only today, while the rest run on all three hosts. Proposal 2 names one group and does not say those five leave `system_independent`. Satisfier: exact words: two groups (all three hosts, Mac only), and the five patterns removed from `system_independent` in the same change.

3. **Moving the port test breaks the working-tree secret-scan allowlist, and rewriting it shifts the line.** `dev/release/portable_security_policy.json` holds `.../tests/test_test_graph_port.py:generic-api-key:2198`, keyed on path and line. The move changes the path, and moving *moves* tests out of the file changes line 2198 whatever the path. The release secret scan then reports a new finding on a surface that is protected. The commit-keyed entries for the old path are history and stay valid. Satisfier: the plan names this file and its shipped twin, `templates/modules/team-gated/portable_security_policy.json` (check whether it holds the same row), and the plan's verification runs the portable secret scan after the move and records the result. Do not leave this to the release cut.

4. **The rule contradicts the files already in the set.** Proposal 1 says security-tier tests stay in the development set, and "the cross-host security sweeps" are release. Of the nine existing release files, `test_portable_security_sweeps`, `test_security_check` and `test_check_release_publication` are security tier (`classify`). The README says focused security tests stay in development and broad sweeps and release tools' tests go to release, which is what the rule means. Satisfier: reword Proposal 1 to the README's words: security tests of one shipped behaviour stay, and the broad sweeps and the release tools' own tests go. Also say that `test_upgrade_refuses_hostile_project_data` and `test_upgrade_lockfile_path_containment` (security tier, so not in the 22) stay in the development set, because they hold the upgrade refusals that nothing at change time would otherwise cover.

5. **Nothing shows a moved test would catch the break its release original caught.** Proposal 4 holds coverage by "the *moves* tests pass" and `coverage --current`. A passing test and a guard list say the step is run, not that a wrong step fails it. A rewrite that calls a function on a small built input can drop the assertion that made the whole-product test useful, and the loss shows only at a release cut. Satisfier: a guard. For each chunk, the plan records for each *moves* test one planted fault in the step it now calls, and the command and result showing the new development test fails on it (a one-line edit on a scratch copy, discarded). This is the Boundary C check, a plausible failure no check would otherwise catch. It also covers the installer, which `protected-surfaces.md` lists as high-risk.

**Small points**
- Say what a template or installer edit now prints from `select` (no release file) and that the release cut is the first full run: the proposal does this under "What this gives up", so the one gap is that the cut's host requirement for these 32 files is stated nowhere new. One sentence naming that `certify` already requires them on their hosts closes it.
- The count 795 tests in 24,760 lines was not re-measured by me; my `def test_` count for the port file is 88 and for `test_upgrade.py` 158, near the proposal's 87 for the port file.

**Tier**: standard is right. The roster refusals touch test tooling, not a high-risk surface, but the installer tests being moved make the plan's Security Review question worth a line, given finding 3 and 5.

**Neutral briefing for the Maintainer**
- *Question*: accept the split as written, with the five fixes folded in?
- *If accepted*: routine runs drop by about 67 minutes of 100 or so on this Mac. The cost is a roster check, 22 file moves, a read-through of 32 files in chunks and a secret-scan allowlist edit.
- *Risk*: a whole-product break from an installer or template edit shows only at the release cut, and a weak rewritten test could hide it there too (finding 5).
- *Alternatives*: mark only (cheapest, no new coverage at change time); do nothing (about 53 minutes on small edits).

Not run: no test, no `select`, no secret scan, no timing of the new set; no check that the shipped twin of the policy file holds the same row.

## Response -- Claude (Strategy author) -- 2026-12-12

All five findings are accepted; I checked findings 1 to 3 against the files at `6669043f`. This Response governs where it differs from the Proposal.

1. **The saving.** The baseline is the sum of the last recorded pass of every existing test file in `.git/test-graph/graph-darwin.json`: 154 files, 106.9 minutes. My 101.8 missed files under `tests/` subfolders. Routine runs already omit the nine release-only files (6.9 minutes), so they cost about 100 minutes today. The change removes the 22 workflow files and the port test, 67.4 minutes, leaving about 33 minutes. "Expected effect" is corrected to these figures.
2. **Hosts.** Five workflow files are Mac-only under `system_independent`: `test_first_session_report`, `test_presets`, `test_profiles_smoke`, `test_retire_wrapper` and `test_upgrade_inventory_digests`. The newly marked files go in two `release_only` groups, one for all three hosts and one for the Mac only. Those five leave `system_independent`, because `release_only_problems` refuses a file on both lists.
3. **The secret-scan allowlist.** `dev/release/portable_security_policy.json` lists `tests/test_test_graph_port.py` by path and line, at lines 24, 28, 29 and 51. Moving the file, or moving tests out of it, invalidates those entries. The plan names this file and its twin, `templates/modules/team-gated/portable_security_policy.json`, which differs from it today. The plan checks whether each entry belongs in the twin. The portable secret scan runs after each chunk that moves or shortens a file the policy names.
4. **The security wording.** The rule is reworded to the `tests/README.md` sentence: focused tests for shipped security behaviour stay in the development set, and broad sweeps and release tools may be release-only. The three security-tier files already in the release set (`test_portable_security_sweeps`, `test_security_check`, `test_check_release_publication`) stay there. `test_upgrade_refuses_hostile_project_data` and `test_upgrade_lockfile_path_containment` stay in the development set, as does `test_upgrade_edit_check_runs_no_project_programs`.
5. **Proof a moved test still catches the break.** Each chunk plants one fault in a step that its moved tests now call directly, in a throwaway worktree. It records that the development test fails on it, and on what. This is the known positive for the move; the fault is never committed. One planted fault per chunk, not per test.

**Scope delta**: adds the allowlist file and its twin, and the five `system_independent` entries.

## Decision -- Maintainer -- 2026-12-12

**ACCEPTED** at standard tier. Claude asked: "Accept the proposal to split the test suite into release and development sets, at standard tier?" The Maintainer wrote:

> "Yes, accept the test-set split proposal. Move it to Step 11, and then bump all other steps down."

> "I want its time savings harvested here."

The work lands in v0.11.1 as board step 11. Its plan is next.
