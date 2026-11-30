# Plan: The graph is how Cairn tests

**Source proposal**: [accepted proposal](../proposals/archive/2026-11-30-claude-the-graph-is-how-cairn-tests.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/conventions.md, dev/rules/development-environment.md
## Build summary

Cairn's testing rules will lead with the test graph as the one way to check a change, and the older `tier_inventory.py for` selector and its "five test files" wording will be gone.

Chunks 1, 2 and 4 are prose. Chunk 3 touches pinned code and tests and is the only one that needs a Security Review.

## Source proposal

The Maintainer accepted the proposal as revised (standard tier), with choice 1(a) remove `for` now, choice 2(a) plain `pytest` while building and a graph run to close each plan, and choice 3(b) reword the adopter copy with no mention of the graph. A separate proposal will retire `tier_inventory.py` entirely; this plan removes only `for`.

## Scope

Surfaces: the rule and pointer files named in C1 and C2, and the code and test files named in C3. Result: an agent reading `testing.md` finds one command that records a result, and no second method.

Not touched: `dev/PLANNING.md`, `dev/rules/planning-board.md` (Maintainer-side), `tests/fixtures/gate_manifest.json` (changes only at the signing), and the `check`, `cert-files` and `release-only` verbs.

**Reuse.** N/A: no code added. Chunk 3 only deletes.

### Documentation / doctrine surface

Governing layer (rules, `dev/agent_collaboration.md`) and the shipped template and methodology page; no new doctrine.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Prose (cheap tier). Rewrite the opening of `dev/rules/testing.md` (A). | none | the new opening |
| C2 | Prose (cheap tier, with one shipped file). Pointer collapse (B, choice 3b). | after C1 | four pointer edits |
| C3 | Code and protected files (reviewed, Security Review owns the cut). Remove `for` (C). | plan review; Security Review | the removal, left red until the step 2 signing |
| C4 | Prose (cheap tier). One search pass and dispositions (D). | after C1 and C2 | the hit list below |
| C5 | Closing graph run and Security Review. | after C1 to C4 | graph results on each required host |

**C1.** In `dev/rules/testing.md`, replace the two opening paragraphs (from "Run the fewest checks" through "Both release graph runs and shuffled release spot checks use serial execution.") by exact replacement. The new opening states: the command `python -B dev/tools/test_graph_run.py run --files <paths>` from the `cairn` environment (`dev/rules/development-environment.md`); that it records a result and plain `pytest` does not; the ten-file approval and the canary the runner applies; and choice 2(a): plain `pytest` only for a test deleted before archive and while writing a test, each plan closes with a graph run of every permanent test it touched on each required host, and a plan that changes `dev/tools/test_graph*.py` runs its own tests with plain `pytest` and records the command and result. Check: prose gates; the code reviewer reads it.

**C2.** By exact replacement only. (a) `dev/agent_collaboration.md` > "Verification" (line 419): replace only "the tests written for it, and at most five test files that can see it" with a pointer to `dev/rules/testing.md`; keep the sentence that it does not override the security modules and the protected-surfaces rule. (b) `templates/core/dev/agent_collaboration.md` (line 434) and `docs/methodology/plans.md` (line 372): drop the "five test files" sentence; say the fewest tests that show the change is right run once and that a project's own test guidance lives in `dev/rules/`; no mention of the graph. (c) `tests/README.md` and `dev/rules/README.md`: one pointer each to the `testing.md` opening. Before editing, record one check that no test asserts those sentences (the proposal found none; `dev/.cairn/cairn-lock.yml` records the shipped file's hash). Update the lock and any `dev/.cairn/scanner-check-allow.json` entry by the project's own command; a pinned one joins the C3 signing list.

**C3.** Pinned files: `tests/tier_inventory.py` is pinned in `tests/fixtures/gate_manifest.json` `frozen_files`; `tests/security_manifest.py`, `release/security_check.py`, `tests/test_security_stack.py` and `tests/test_security_marker.py` are protected. One commit:
- `tests/tier_inventory.py`: delete `tests_for_paths`, `_resolve_reviewed_range`, `drop_unrelated_release_only`, `_requested_paths`, the verified `git_read` loader (lines 98-202) and its `exec` at import, the `for` parser entry and help line, and the module text naming `hosts.release_paths`; `check`, `cert-files` and `release-only` stay.
- `tests/test_tiers.json`: remove `hosts.release_paths`.
- `release/security_check.py` (~line 140): remove the `("tests/tier_inventory.py", "B102")` entry in the same commit; the check refuses an entry that suppresses nothing.
- `tests/security_manifest.py`: remove the native-only row (~line 480) and the `_FIRST_BINDING_MEMBERS` row for `tests/tier_inventory.py` (in `tests/test_security_stack.py` ~line 2261).
- Tests: remove `test_tiers_governing_diff_refuses_target_local_path_git_route`, the 17 `test_for_*` functions (with their parametrized ids) in `tests/contract/test_test_tiers.py`, two `test_security_check.py` ids and six `test_security_stack.py` ids (exact ids found by reading those files and the `collection` list in the gate manifest). `test_release_exclusions_select_each_file_from_its_subject` keeps its id and asserts directly that each excluded file's source names its subject's repository path, with no selector.
- Also edit the `tests/README.md` mention of `for`.

Pinned files. I found no rule that bars committing an edit to a pinned file before the signing; the board already carries earlier frozen-file edits that await it (`dev/PLANNING.md` line 31), and AGENTS.md reserves signing to the Maintainer. So C3 is committed and left red. Until the step 2 signing, the checks that compare file bytes and the `collection` list with `gate_manifest.json` (`tests/test_gate_manifest.py` and the whole-tree integrity check) fail; the implementer records the exact failing ids from one run. Signing list: the five files above plus every removed collection id. If the reviewer or Maintainer reads the rules otherwise, C3 stays a ready-to-apply patch in a worktree and only C3 waits.

**C4.** One pass, no further search: `git grep -n -i -F -e 'can see it' -e 'at most five' -e optional -e release-only -e 'tier_inventory.py for'` over `AGENTS.md`, `dev/agent_collaboration.md`, `dev/rules/`, `tests/README.md`. Hits at planning time and their disposition:
- `dev/agent_collaboration.md:419` "can see it", "at most five": replaced in C2.
- `dev/rules/development-environment.md:116` heading "Optional parallel graph runs": rename to a plain "Parallel graph runs" and say it is the way to run the graph on the Mac.
- `dev/rules/testing.md:10` "optional pytest-xdist workers": rewritten in C1.
- `dev/rules/testing.md:43` and `tests/README.md:49` "release-only": keep (real release machinery); only the `for` mention goes (C3).
- `dev/agent_collaboration.md:14`, `45`, `127`, `238`; `dev/rules/README.md:19`; `dev/rules/conventions.md:27`: optional modules, roles, preferences; keep.
- `dev/rules/planning-board.md:30` ("Run the fewest tests ... the whole suite only at certification") does not match the five terms. It restates the principle without the graph; it is the Maintainer-side session's file, so the plan hands it over and does not edit it.
Re-run the one pass at C4; append any new hit with its disposition.

**C5.** Graph run of each permanent test file the plan touched: `tests/contract/test_test_tiers.py`, `tests/test_security_marker.py`, `tests/test_security_check.py`, `tests/test_security_stack.py`, run with `python -B dev/tools/test_graph_run.py run --cross-platform --files <paths>` on each host the roster requires (read "Which test files run on each host" in `tests/README.md`); four files, under the ten-file approval. Security Review reads C3 (usual + Security Review per the proposal).

## Acceptance criteria

- **C1.** The opening of `testing.md` names the command, what it records, the ten-file approval, the canary, the `cairn` environment and choice 2(a), and no sentence there calls the graph optional. Fails if any of those is missing.
- **C2.** `git grep -n 'five test files' -- dev/agent_collaboration.md templates docs/methodology/plans.md` finds nothing; the override sentence is still in `dev/agent_collaboration.md`; the shipped copy and the methodology page do not contain "graph". Fails if either file still says "five".
- **C3.** `git grep -n 'tier_inventory.py for\|tests_for_paths\|_resolve_reviewed_range\|drop_unrelated_release_only\|_requested_paths\|release_paths'` finds only archived records; `python tests/tier_inventory.py check` and the `cert-files` and `release-only` tests still pass; `release/security_check.py` raises no stale-entry refusal; `test_release_exclusions_select_each_file_from_its_subject` passes, and fails when a row names the wrong subject (one planted case).
- **C4.** Every hit has a disposition in this plan and no unlisted hit remains.
- **C5.** Each file shows a recorded pass in the graph store on each required host; any host gap is named.

Permanent test added: none new. The one rewritten test keeps its id. Developmental checks: plain `pytest` on the touched files while building, none kept.

## Scope delta

**Scope delta**: preserved

## Verification

Changed promises: the testing opening (owner `dev/rules/testing.md`), the pointer in `dev/agent_collaboration.md`, the shipped wording, and the `tier_inventory.py` command set (`for` gone). Prose chunks run the prose gates only (`python dev/tools/claim_check.py <file>` one file at a time, `python dev/tools/link_check.py`); no test selection for prose. C3 and C5 use plain `pytest` while building and the graph run to close. Name the interpreter (the `cairn` environment's Python 3.13) with every figure. Not checked: gate-manifest verification (waits for the signing).

## Plan review -- Claude Sonnet 5.5 -- 2026-11-30

```
Reviewed commit: 86be83e75bb8a952ab800944aa15c2c452e7ab06
```

**Obligation**: Internal
**Tier**: Internal
**Findings**: raised (1 and 2 blocking)
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

The plan makes the graph command the one written way to check a change and deletes the old selector with what only it uses; it is faithful to the accepted proposal, including choice 3(b), but its removal list is short and one rewrite drops two rules. (The plan file is unchanged since `48f8b183`.)

**Findings**

1. **Blocking. C3 misses nine security tests.** `tests/contract/test_test_tiers.py:1060` `TestTestTiersPhysicalBinding` (9 manifest ids: one positive, one linked-parent, seven mutations) asserts that `tests/tier_inventory.py` runs its pinned `git_read` helper (`tests/test_verify_counts.py:456` checks a "helper-ran" marker). They fail once the loader goes. They are refusal tests, so `protected-surfaces.md` allows the cut only through the Security Review. Also unnamed: `test_the_real_configuration_keeps_each_excluded_file_selectable_from_its_subject` (:593, calls `drop_unrelated_release_only`), helpers `_seed_tier_route_repo` and `_tier_route_driver`, the `_FIRST_BINDING_IDS` row (`test_security_stack.py:2286`) and the `Guards:` line `tests/tier_inventory.py` in `test_security_marker.py:15`. Closing words: "C3 also removes `TestTestTiersPhysicalBinding` (9 ids), the :593 test (its check moves to the rewritten marker test), the two route helpers and the imports they leave unused, the `_FIRST_BINDING_IDS` row and the marker `Guards:` line; the Security Review owns these cuts and the signing list names their ids."
2. **Blocking. C1 drops rules.** The two paragraphs it replaces also say that serial graph runs refuse worker settings inherited from pytest, that release graph runs and shuffled spot checks are serial, and the `-n 2` option, and they link the verification rules and the certifying-run procedure. The new opening lists none, and it omits choice 2(a)'s clause that the runner's own test files still need release graph verdicts. Closing words: "After the new opening keep those sentences and both links verbatim, minus the word 'optional', and add 'The runner's own test files still need release graph verdicts.'"
3. **Non-blocking. The counts are manifest entries.** The live `test_security_check.py` has no id to remove (the join test went in `91fe996e`; the manifest lists one stale id); `test_security_stack.py` has 3 live ids, each listed in `node_ids` and `skip_xfail_marked` (6 entries). Say "one stale and three live ids". The 17 `test_for_*` functions are 26 manifest ids. `test_security_check.py` leaves C5.
4. **Non-blocking. `load_release_only` is unspecified** (`tier_inventory.py:353`, returns groups and paths; callers at 499, 508, 757 and `test_test_tiers.py` :582, :595, :616, `_config(release_paths=)`). Closing words: "It returns only the groups; callers drop `[0]`; delete `_LIVING_FILES`, `_PATH_READERS`, `_REPO_ROOT`, the imports `os`, `re`, `stat`, `types`, `hashlib`, the docstring lines naming `for`, `main`'s `Promises` clause and `\"for\"` at :757." The C3 `git grep` also finds this plan and two live proposals (`2026-11-21-claude-three-host-certification.md`, `2026-11-30-claude-fold-the-tier-roster-into-the-graph.md`), not only archives: exclude `dev/plans` and `dev/proposals`. "No stale-entry refusal" names no command; it is `python -B release/security_check.py --bandit <commit>` (`release/RELEASE_PROCESS.md:277`).
5. **Non-blocking. C2 gives no new words.** Name old and new strings: new clause "see `dev/rules/testing.md`" in Cairn's file; in the shipped copy and `plans.md` "Run the fewest tests that show the change is right, once. Keep your project's own test guidance in `dev/rules/`." Also name the `tests/README.md` line receiving its pointer. `grep graph` in the shipped file matches "paragraph" (`templates/core/dev/agent_collaboration.md:198`); use `-w`. Drop the plan's lock step: the lock records the installed `dev/agent_collaboration.md`, not the template, and `verify_integrity.py` already reports 39 violations at HEAD; `upgrade --finalize` would accept them all.
6. **Non-blocking. C5.** Sixteen test files declare `tier_inventory.py`, `test_tiers.json`, `security_manifest.py` or `security_check.py` as guards; the four-file list misses most. `testing.md:18` asks for `test_graph.py coverage BASE HEAD`; take the list from it, with approval above ten. Linux and Windows are not reachable here: name a board wait with owner. Name the tier for C3 and C5. Name the snippet and neutrality gates besides claim and link.

**Foundations**

1. **Should this happen as framed?** Yes. `testing.md:10` calls the graph "optional" and `agent_collaboration.md:419` still carries "five test files", as the Decision found.
2. **Best alternative.** Keep the plan; add findings 1 and 2 to C3 and C1.
3. **What would show it wrong.** C3 fails on the nine binding tests, or a serial-run rule is lost without notice.

**Does any rule weaken or disappear?** Yes, finding 2.

**Pinned files (asked).** The plan may commit C3 before the signing. `AGENTS.md` reserves only signing and re-anchoring to the Maintainer; `agent_collaboration.md` > "Plans and records" keeps a routine human trust operation out of completion; `PLANNING.md:31` and the archived 2026-11-16 plan did the same. Measured: the gate manifest (last committed `fd6a4388`) already differs from the tree on 167 of 185 frozen files, all six C3 files included, so those checks are red at HEAD. Add `tests/contract/test_test_tiers.py` (`ordinary_test_files`) to the signing list, and derive removed ids from `pytest --collect-only` before and after, not from a failing run.

**Template pins (asked).** Confirmed: no test pins the sentence. A six-word-run scan of the three paragraphs over `tests/`, `dev/tools/`, `install/`, `release/`, `templates/`, `docs/` and `dev/rules/` found no hit. `scanner-check-allow.json` keys on link pairs, so it is unaffected unless a methodology link changes.

**D pass.** One missing hit: `dev/agent_collaboration.md:354` ("at most five chunks"; keep). Other dispositions are right, and `planning-board.md:30` matches no term (checked). `lifecycle.md:54` and both `session-start/SKILL.md:346` say "at most five files" for the defect-fix lane, a different rule.

**Coverage.** Over the 300-word target because eight areas were asked. Read the plan, proposal, rules, and by `git grep -n -F`, `pytest --collect-only` (Python 3.12.9) and `python3` scripts the files above. Did not run: any test, `security_check.py`, `test_graph.py coverage`, a Windows or Linux host, or the Security Review. Length: plan is 1,385 words against a 1,000 target, acceptable.
