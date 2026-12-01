# Plan: archived plans retire at the release tag

**Source proposal**: [dev/proposals/archive/2026-11-20-claude-consumer-removal-pass.md](../proposals/archive/2026-11-20-claude-consumer-removal-pass.md) (part B only; A is built, C and D exist in `dev/modules/consumer.md`)
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/planning-board.md`, `dev/rules/working-agreements.md`, `dev/agent_collaboration.md` > "Plans and records"

## Build summary

Before today's v0.9 tag, the Consumer gains a written, ready-to-run step that removes every archived plan the tag holds, and live documents stop citing those plans.

## What exists

- `dev/plans/archive/` holds 307 tracked files (287 plans, seven or more nested folders, 17 non-Markdown). It has no README in Cairn's own tree; `templates/core/dev/plans/archive/README.md` ships to adopters and stays as it is (adopters have no Consumer).
- The Consumer module `dev/modules/consumer.md` and `release/RELEASE_PROCESS.md` > "After the tag" own the pass. `dev/release/consumer.md` is the record.
- Archived sources are skipped by `link_check` and `claim_check` (`dev/**/archive/`), so links inside archived proposals rot by design; live documents are checked.
- The gate, its manifest and the re-anchor runbook are gone (`dev/plans/archive/2026-12-01-retire-the-signed-test-gate.md`). The proposal's sentence about changing the two generators, their pins or the gate manifest is therefore moot. I read both generators (`tests/gen_legacy_passes.py`, `tests/gen_legacy_code_review_passes.py`): they run only when a person types them and walk whatever `dev/plans` holds; their tests use scratch trees. They need no change and no separate commit.
- Allow-list keys naming removed plans (`dev/.cairn/claim-check-allow.json`, by reading `claim_check.py:1084-1116, 1447`) are read per checked document, so a key for a missing file is never read. They stay. Not run.
- `CHANGELOG.md` has 151 links of the form `https://github.com/MSUHydrogeology/cairn/blob/master/dev/plans/archive/<file>`. They would break once `master` loses the files.

## The work

**Before the tag (this plan's commits).**

1. **Live citations.** Point each live (non-archive) mention of a plan at that plan's source proposal, per accepted part A ("live documents cite the proposal, not the plan"). Files: `dev/PLANNING.md` (lines 15, 25-27, 29, 51), `dev/architecture_review.md` (19, 84, 145-146, 151), `dev/proposals/2026-11-05-codex-budgeted-unattended-work.md` (29, 30, 36, 237), `dev/strategy/2026-08-05-codex-security-strategy.md` (42, 50, 67, 72), `dev/strategy/2026-11-10-claude-local-oversight-website.md` (55). Each plan's header names its source proposal. Where a plan has none, or the row needs the plan's own evidence, cite the CHANGELOG entry. Left alone: dated records (`dev/release/secrets-scan-review-2026-11-23.md`, `portable_security_policy.json`), the CHANGELOG (item 3), `examples/` and `docs/case-studies/` (they name their own folders, not Cairn's), and the three allow-list files.
2. **`dev/modules/consumer.md`**: a short section "Retire archived plans" after "Start and make cuts"; no change to Safeguards or the checks. It reads, in substance:
   - `T` is the new tag. Start on a clean tree with `T` present locally. The set is `git ls-tree -r --name-only T -- dev/plans/archive`, minus the README, limited to paths still in `HEAD`. A plan archived after `T` is not in the set.
   - Commit 1: append one line to each file under `dev/proposals/` and `dev/strategy/` (archive folders included) that names a path in the set: "Plan removed at `T`; read it with `git show T:<path>`." Find them with `git grep -l -F` per path.
   - Commit 2: in `CHANGELOG.md`, change `blob/master/dev/plans/archive/<file>` to `blob/T/dev/plans/archive/<file>` for each file in the set (exact replacement, set from a file list).
   - Check: `git grep -F` for each path in the set outside `dev/**/archive/`, `CHANGELOG.md`, `dev/release/`, `dev/.cairn/`, `dev/measurement/` and `dev/reflections/` finds nothing. Anything found is fixed as in item 1 before going on.
   - Commit 3, deletions only: `git rm` the set and rewrite `dev/plans/archive/README.md` to say plans at or before `T` were removed and are read with `git show T:dev/plans/archive/<file>`.
   - Then `python dev/tools/claim_check.py`, `python dev/tools/link_check.py` and `python dev/tools/board.py` pass over the tree. One dated line goes in `dev/release/consumer.md`: the count removed and `T`. No test list is shown to the Maintainer.
   The module's own rule that sweeps cannot edit it still holds; this edit is by this plan, before the tag.
3. **`release/RELEASE_PROCESS.md`** > "After the tag": one sentence that the Consumer also retires the archived plans the tag holds, per the module.
4. **Rules prose**: `dev/rules/planning-board.md:15` and `docs/methodology/plans.md:73` say an archived plan stays until the next release tag, then leaves; the changelog and the proposal keep the record. `CHANGELOG.md`: one entry under Unreleased.
5. **Board**: remove row 28 of `dev/PLANNING.md` when this plan archives; the Consumer row (26) gains "also retires plans".
6. Create `dev/plans/archive/README.md` now (Cairn's tree only), saying the folder's plans are removed after each tag and where to read them. The Consumer rewrites it with the tag.

Doctrine surface: `docs/methodology/plans.md` (one sentence).

Proposed paths:
- `dev/plans/archive/README.md`

## Scope check

Part B as accepted, with two differences, both from facts since 2026-11-21: the generator and gate-manifest clause is dropped (the gate is retired), and the live-document citations are repointed before the tag, not by the pass. No Maintainer quote is needed; nothing accepted is dropped. Choice 1 (a), removal in one step at the first pass, is kept. The removal commit holds only deletions and the README, as accepted.

## Shown working

- On a disposable worktree, with a local lightweight tag standing in for `T`, the pass steps run once; the three checks end clean. This tests the written commands and counts, not the real removal.
- A planted live document that still names a plan in the set makes the `git grep` check print it; run once.
- `python tests/check_cairn.py`, `claim_check` and `link_check` on the changed prose. No test run, and no test-graph run on any host.

Not checked: the real first pass, which runs after the tag; whether the tag is pushed (the Maintainer's step) before the `blob/T` links resolve.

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

## Implementation closeout -- <agent> -- <date>

Open.
