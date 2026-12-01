# Plan: archived plans retire at the release tag

**Source proposal**: [dev/proposals/archive/2026-11-20-claude-consumer-removal-pass.md](../proposals/archive/2026-11-20-claude-consumer-removal-pass.md) (part B only; A is built, C and D exist in `dev/modules/consumer.md`)
**Status**: archived
**Plan review**: required(Internal); done `0aa572f2`, REVISE answered below. No Security Review; the Maintainer (chat, 2026-12-01): "No Security Review is needed for the consumer propoosal"
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/planning-board.md`, `dev/rules/working-agreements.md`, `dev/agent_collaboration.md` > "Plans and records"

## Build summary

Before today's v0.9 tag, the Consumer gains a written, ready-to-run step that removes the archived plans no live document names.

## What exists

- `dev/plans/archive/` holds 307 tracked files in 287 entries (files and folders). Cairn's own tree has no README there; `templates/core/dev/plans/archive/README.md` ships to adopters and stays as it is (adopters have no Consumer).
- The Consumer module `dev/modules/consumer.md` and `release/RELEASE_PROCESS.md` > "After the tag" own the pass. `dev/release/consumer.md` is the record.
- `link_check` and `claim_check` skip `dev/**/archive/` sources, so links inside archived proposals rot by design; live documents are checked.
- The gate is retired (`dev/plans/archive/2026-12-01-retire-the-signed-test-gate.md`), so the proposal's clause on the two generators, their pins and the gate manifest is moot. Both generators (`tests/gen_legacy_passes.py`, `tests/gen_legacy_code_review_passes.py`) run only when typed, walk whatever `dev/plans` holds, and are tested on scratch trees; they need no change.
- Allow-list keys for removed plans (`dev/.cairn/claim-check-allow.json`) are read per checked document, so a key for a missing file is never read (by reading `claim_check.py:1084-1116, 1447`; not run). They stay.
- `CHANGELOG.md` has 122 lines (128 distinct links) of the form `https://github.com/MSUHydrogeology/cairn/blob/master/dev/plans/archive/<file>`.
- Measured today with the search below: 235 of the 287 entries have no live mention; 52 are named by a live document and would stay.

## The work

Maintainer directions, chat, 2026-12-01: "It should just search for the plan document by name"; "I think we should only remove plans that no live items cite"; "The consumer is removing dead content." No live citation is repointed.

1. **`dev/modules/consumer.md`**: a section "Retire archived plans" after "Start and make cuts"; Safeguards and the checks are unchanged. In substance:
   - `T` is the new tag, present locally; start on a clean tree. A unit is a file or folder directly under `dev/plans/archive/`, other than the README, that is in `git ls-tree -r --name-only T -- dev/plans/archive` and still in `HEAD`. A plan archived after `T` is not in the set.
   - **Search by name.** For each unit, take its name without `.md` and run `git grep -q -F <name>` over the tracked tree, leaving out `dev/**/archive/`, `CHANGELOG.md`, `dev/reflections/`, `dev/release/`, `dev/.cairn/` and `dev/intents.jsonl` (history, dated evidence and allow-list keys, none of which is a live use). The name alone finds full paths, relative links and bare names. A unit with any hit stays, whether the hit is in the board, an open proposal or plan, a live strategy note, a rule, a doc, a tool or a test. A name that is a substring of other text keeps its plan; the search errs toward keeping. The rest is the removal set.
   - Commit 1: append one line to each file under `dev/proposals/` and `dev/strategy/` (archive folders included) that names a unit in the removal set: "Plan removed at `T`; read it with `git show T:<path>`."
   - Commit 2: in `CHANGELOG.md`, change `blob/master/dev/plans/archive/<name>` to `blob/T/dev/plans/archive/<name>` for each unit in the set (exact replacement from a file list).
   - Commit 3, deletions only: `git rm` the set and rewrite `dev/plans/archive/README.md` to say plans at or before `T` that no live document named were removed, and are read with `git show T:dev/plans/archive/<file>`.
   - Then `python dev/tools/claim_check.py`, `link_check.py` and `board.py` pass over the tree. One dated line goes in `dev/release/consumer.md`: units removed, units kept, `T`. No list is shown to the Maintainer. A kept plan leaves at a later tag, once nothing live names it.
2. **`release/RELEASE_PROCESS.md`** > "After the tag": one sentence that the Consumer also removes archived plans no live document names.
3. **Prose**: `dev/rules/planning-board.md:15` and `docs/methodology/plans.md:73` say an archived plan stays until a later release tag removes it, unless a live document still names it. One `CHANGELOG.md` entry under Unreleased.
4. **Board**: remove row 28 of `dev/PLANNING.md` when this plan archives; the Consumer row (26) gains "also removes unnamed archived plans".
5. Create `dev/plans/archive/README.md` now (Cairn's tree only): plans move out after each tag when nothing live names them; read one with `git show <tag>:<path>`. The Consumer rewrites it with the tag. Check at closeout that `board.py` and the status-vocabulary advisory raise nothing for it.

Doctrine surface: `docs/methodology/plans.md` (one sentence).

Created at implementation (commit `dc11e199`):
- `dev/plans/archive/README.md`

## Scope check

Part B as accepted, with two differences. The generator and gate-manifest clause is dropped (the gate is retired). Removal is limited to plans no live document names, by the Maintainer's words quoted above; it narrows what leaves at the first pass and drops nothing else. Choice 1 (a), removal in one step at the first pass, and the deletions-only removal commit are kept.

## Shown working

- On a disposable worktree, with a local lightweight tag standing in for `T`, the steps run once: the removal set equals the 235 measured, and the three checks end clean. This tests the written commands, not the real removal.
- A plan named only by a bare name in a live document (planted) stays in the set; run once.
- `python tests/check_cairn.py`, `claim_check` and `link_check` on the changed prose. No test run, and no test-graph run on any host.

Not checked: the real pass, which runs after the tag; the tag must be pushed (the Maintainer's step) before `blob/T` links resolve.

## Plan review -- Claude (Sonnet 5.5) -- 2026-12-01

Verdict: REVISE. The design is sound; one check would pass falsely and three lists are short.

**Foundations**

1. **What already exists?** `link_check` already catches broken live links after removal; the plan leans on it correctly.
2. **Is the arc complete?** Not yet; see findings 1-3.
3. **Is there a simpler set of changes?** No; three commits with a deletions-only last commit is as simple as the accepted shape.

**Findings**

1. **The citation search misses relative links.** The pass and its final check use `git grep -F` on the full path `dev/plans/archive/<file>`. Most live citations are relative (`plans/archive/<file>`, `../plans/archive/<file>`); a full-path search over all 307 files found only 8 files outside the archives and missed `dev/PLANNING.md`, the 2026-11-05 budgeted-work proposal and the security strategy. The "finds nothing" check would pass with live links still broken, and archived proposals and strategies that cite by relative link (for example `dev/strategy/archive/2026-10-28-codex-v06-decision-master.md`) would get no "Plan removed" line. Fix: search for the suffix `plans/archive/<file>`, and make the planted test document in "Shown working" use a relative link.
2. **Item 1 is short.** `tests/test_install_time_onboarding.py:348` names an archived plan in a comment and the check covers `tests/`. `dev/architecture_review.md:21`, the budgeted-work proposal line 235 and the oversight-website strategy line 8 cite `dev/plans/<file>` without `archive/`. Fix: add them to item 1, or state that findings of the check are fixed in the same commit.
3. **Measurement is excluded without a reason.** `dev/measurement/README.md:52` cites `dev/plans/2026-11-04-metered-cost.md`, which is not in the tree. Fix: say why `dev/measurement/` is excluded, or repoint that line.
4. **README in the archive folder.** `board.py` and the status-vocabulary advisory read plan files for a Status line (`tests/test_board.py:62` walks the folder). Fix: confirm in the closeout that `board.py` raises nothing for the new README.
5. **Figure to recount.** `CHANGELOG.md` has 122 lines and 128 distinct URLs with `blob/master/dev/plans/archive/`, not 151. Fix: recount before item 3 depends on it.

Not checked: I ran no tests and no test graph (Maintainer order: no graph runs on any host until ship); I did not run `claim_check` or `link_check` to confirm the allow-list and generator claims, and I did not run the pass on a worktree.

## Revision -- Claude (Sonnet 5.5) -- 2026-12-01

Review findings 1 to 3 are answered by the Maintainer's direction: the search is by name (so relative links and bare names count), a plan any live file names stays (so `tests/`, `dev/architecture_review.md`, the `dev/plans/<file>` citations and `dev/measurement/` need no list or exclusion), and nothing is repointed. Finding 4 is a closeout check (item 5); finding 5 is recounted above (122 lines, 128 links).

## Implementation closeout -- Claude (Haiku 5.5) -- 2026-12-01

Works: yes, for the pre-tag steps. Commit `dc11e199` adds the Consumer section "Retire archived plans" (step 1), the post-tag sentence (step 2), the two prose sentences and the Unreleased entry (step 3), the Consumer row 26 change (step 4, row 28 kept), and `dev/plans/archive/README.md` (step 5). The removal itself waits for the tag and is not part of this plan.

Measured on HEAD, search by name with the plan's exclusions: 235 units with no live hit, 52 kept. Matches the plan.

Discrepancies found:
1. The plan says `dev/rules/planning-board.md:15` and `docs/methodology/plans.md:73` already say an archived plan stays until a later tag. They did not. I added that sentence as new wording.
2. The plan's "Shown working" disposable-worktree run of the steps was not done. The counts were measured on HEAD, not in a worktree with a local tag `T`.

Checks run: `dev/tools/link_check.py` OK (212 Markdown files); `dev/tools/board.py` rc 0; `dev/tools/claim_check.py` rc 0 on each changed file; `pytest tests/test_board.py` with `/Users/kendal30/conda_envs/cairn/bin/python` (Python 3.13.13): 11 passed. An earlier run used bare `python`; it was not the cairn environment and is superseded by this one.

Not checked: the disposable-worktree dry run (discrepancy 2); the real removal after the tag; the `blob/T` links, which resolve only after the Maintainer pushes the tag; the test graph (Maintainer order: none until ship).

Remaining: archive this plan and remove `dev/PLANNING.md` row 28. Home: the archive step after code review; that is the lifecycle step, not a Consumer job.

## Code review -- Claude (Sonnet 5.5) -- 2026-12-01

Verdict: ACCEPT, with two wording fixes and one risk to check. The pre-tag text matches the plan's steps 1-5; the removal itself runs after the tag and is not shown by this review.

**Findings**

1. **The search command is not written out.** `dev/modules/consumer.md` > "Search by name" says to leave out six paths but gives no pathspec. `dev/**/archive/` needs glob magic in git; a literal reading could miss it and keep far too many plans. Closes it: add one worked command to that bullet, e.g. `git grep -q -F -e <name> -- ':(top)' ':(top,exclude,glob)dev/**/archive/**' ':(top,exclude)CHANGELOG.md' ':(top,exclude)dev/reflections' ':(top,exclude)dev/release' ':(top,exclude)dev/.cairn' ':(top,exclude)dev/intents.jsonl'`. With these pathspecs I re-ran the search on HEAD: 52 kept, 235 in the removal set, matching the plan.
2. **`<name>` means two things.** In "Search by name" it has no `.md`; in Commit 2 the URL needs the full file name. Closes it: write `<file>` for the full entry name in Commits 2 and 3. A shorter name that is a substring of a kept plan's name is itself kept, so no wrong rewrite follows.
3. **The "Shown working" dry run was not done** (closeout discrepancy 2). Closes it: run it once on a disposable worktree with a local tag, with a planted relative-link case, or record the gap as accepted in the closeout.
4. **Commit 2 may trip the scanner check.** `dev/.cairn/scanner-check-allow.json:235` holds a `context` string for a CHANGELOG entry linking `2026-11-02-stray-finding-id`; Commit 2 rewrites that URL. The stored string uses a relative link, so it may already differ from the CHANGELOG line. Closes it: add "run the scanner check after Commit 2" to the module's Checks bullet, or run it in the dry run of finding 3.

Observation, no change owed: the plan's "What exists" says the two prose sentences already existed; the closeout correctly reports they were new wording.

Checked: full diff of `dc11e199`; the 235/52 count (above); `link_check.py` OK (212 files); `board.py` rc 0 with the new README.

Not checked: the real removal, the `blob/T` links before the tag is pushed, the scanner behavior in finding 4, tests that glob the real archive (`tests/audit_report.py:92` and `:360`, `tests/test_archive.py`, `tests/integration/test_verify_stems.py`), and any test or test-graph run (Maintainer order).

## Review-fix closeout -- Claude (Haiku 5.5) -- 2026-12-01

Works: yes, for the fixes to code review `e120c384`. Only `dev/modules/consumer.md` changed.

Changes, by review finding:
1. Search command: "Search by name" now searches the full entry name (`<file>`, or `<file>/` for a folder) and has one worked `git grep` command with the pathspecs.
2. `<name>` is now `<file>` in Commits 2 and 3.
3. Dry run done (below).
4. Checks: `link_check.py` runs again after Commit 2, and reads the scanner allow-list.

Found while testing, also fixed: `claim_check.py` takes one file, so the module now runs it per changed file. Commit 1 writes one line per removed unit a file names (not one per file).

Measured on `HEAD` `51f3ffff`: 287 units; 30 kept; 257 in the removal set. The earlier 235/52 figures used a different search and are superseded.

Dry run, on a disposable worktree at commit `51f3ffff` standing in for `T` (no tag created or moved; worktree removed after):
- The module's own command block, extracted and run: 30 kept, 257 removal set.
- Two planted live citations (a relative link and a bare name in `dev/strategy/`) on two units: both kept; 32 kept, 255 removal set.
- Commits 1 to 3 applied: 269 lines in 117 files (commit 1); 6 CHANGELOG replacements (commit 2); deletions plus README (commit 3). Archive has 33 entries left (32 kept plus README).
- Checks after the commits: `claim_check.py` exit 0 on all 120 changed files; `link_check.py` OK (212 files; this includes the scanner allow-list); `board.py` exit 0. The planted units survive; `git show <T>:dev/plans/archive/<file>` reads a removed plan.
- The removed unit `2026-11-02-stray-finding-id.md` is in the removal set and its CHANGELOG link was rewritten; the scanner check still passed.

Not checked: the real pass after the tag; `blob/T` links before the tag is pushed; any pytest or test-graph run (Maintainer order). The disposable commits warned that files were unclaimed; the warning is warn-only and the commits went through.

Remaining: none known in the module. Archive of this plan stays with the lifecycle step.

## Plan costs

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| code-review fixes | claude-haiku-5-5 | low | 16 | 84207.34 | unknown |
| code-review | claude-sonnet-5-5 | medium | 4 | 52417.7 | unknown |
| implement | claude-haiku-5-5 | low | 20 | 51569.685 | unknown |
| revise-plan | claude-sonnet-5-5 | medium | 5 | 150641.7 | unknown |
| plan-review | claude-sonnet-5-5 | medium | 4 | 62599.6 | unknown |

Commits: 12 before the archive commit (changed the plan or name it).
