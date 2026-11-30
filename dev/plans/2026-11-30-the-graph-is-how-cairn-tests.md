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
