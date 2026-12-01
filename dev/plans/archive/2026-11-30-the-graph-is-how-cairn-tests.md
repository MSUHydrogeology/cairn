# Plan: The graph is how Cairn tests

**Source proposal**: [accepted proposal](../proposals/archive/2026-11-30-claude-the-graph-is-how-cairn-tests.md)
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/conventions.md, dev/rules/development-environment.md
## Build summary

Cairn's testing rules will lead with the test graph as the one way to check a change, and the older `tier_inventory.py for` selector and its "five test files" wording will be gone.

Chunks 1, 2 and 4 are prose. Chunk 3 cuts pinned code and security tests and needs a Security Review. A separate proposal (`dev/proposals/2026-11-30-claude-fold-the-tier-roster-into-the-graph.md`, awaiting review) will later retire `tier_inventory.py` entirely; C3 removes only `for` and what only it uses, and moves no further toward that.

## Source proposal

The Maintainer accepted the proposal as revised (standard tier): choice 1(a) remove `for` now; 2(a) plain `pytest` while building and a graph run to close each plan; 3(b) reword the adopter copy with no mention of the graph.

## Scope

Surfaces: the rule and pointer files in C1 and C2, and the code and test files in C3. Result: `testing.md` gives one command that records a result, and no second method. Not touched: `dev/PLANNING.md`, `dev/rules/planning-board.md` (Maintainer-side), `tests/fixtures/gate_manifest.json` (changes only at the signing), the `check`, `cert-files` and `release-only` verbs.

**Reuse.** N/A: no code added; C3 only deletes.

### Documentation / doctrine surface

Governing layer (rules, `dev/agent_collaboration.md`) and the shipped template and methodology page; no new doctrine.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Prose, Sonnet. Rewrite the opening of `dev/rules/testing.md` (A). | none | new opening |
| C2 | Prose, Sonnet. Pointer collapse (B, choice 3b). | after C1 | five pointer edits |
| C3 | Code and protected tests, Sonnet writes; Security Review by a fresh agent on a larger model. Remove `for` (C). | plan review | the removal, left red until the signing |
| C4 | Prose, Sonnet. One search pass (D). | after C1, C2 | hit list below |
| C5 | Sonnet. Closing graph run. | after C1 to C4 | graph results on the Mac; the other hosts wait on a board row |

**C1.** In `dev/rules/testing.md`, replace the two opening paragraphs (from "Run the fewest checks" through "...shuffled release spot checks use serial execution.") with, exactly:

```text
Check a change with the test graph, from the `cairn` environment ([development environments](development-environment.md)): `python -B dev/tools/test_graph_run.py run --files <paths>`. Only a graph run records a result; plain `pytest` records nothing. Run the fewest checks that show a change is right, once. The [verification rules](../agent_collaboration.md#verification) govern run scope. The [certifying-run procedure](certifying-runs.md) governs release checks.

The runner applies the host's roster and its canary to the named files. More than ten distinct files on one host needs the Maintainer's approval ([approved named run guidance](../../tests/README.md#approve-a-larger-run)).

Plain `pytest` is for a developmental check (a test deleted before the plan archives) and while writing a test. Each plan then closes with a graph run of every permanent test it touched, on each required host. The runner's own test files, `dev/tools/test_graph*.py`, run with plain `pytest`, because the runner cannot check itself: the plan records the command and result. They still need release graph verdicts.

For a focused development run, `python -B dev/tools/test_graph_run.py run -n 2 --files` followed by the test paths uses pytest-xdist workers in load mode. Serial graph runs refuse worker settings inherited from pytest. Both release graph runs and shuffled release spot checks use serial execution.
```

Everything below keeps its place.

**C2.** By exact replacement only. (a) `dev/agent_collaboration.md` line 419: replace "once: the tests written for it, and at most five test files that can see it." with "once; `dev/rules/testing.md` says how." The override sentence stays. (b) `templates/core/dev/agent_collaboration.md` line 434 and `docs/methodology/plans.md` line 372: replace the same text with "once. Keep your project's own test guidance in `dev/rules/`." (c) `dev/rules/README.md` line 48: after "promises and test ownership" add "and how to check a change". (d) `tests/README.md`: add one sentence after its `promises` comment, `How to check a change is in [the testing rules](../dev/rules/testing.md).`; and delete the sentence on line 49 that starts "`python tests/tier_inventory.py for PATH...`" (read the whole sentence first). No lock edit: the lock records the installed `dev/agent_collaboration.md`, not the template, and the recorded check that no test pins the sentence (the review's six-word scan of `tests/`, `dev/tools/`, `install/`, `release/`, `templates/`, `docs/`, `dev/rules/` found none) is enough.

**C3.** One commit; the Security Review owns the cut. Take removed ids from `python -m pytest --collect-only -q` on `tests/contract/test_test_tiers.py`, `tests/test_security_marker.py` and `tests/test_security_stack.py` before and after (name the interpreter).
- `tests/tier_inventory.py` (pinned): delete `tests_for_paths`, `_resolve_reviewed_range`, `drop_unrelated_release_only`, `_requested_paths`, the verified `git_read` loader (lines 98-202) and its `exec` at import, the `for` parser entry, help line and `"for"` at ~757, and the docstring lines naming `for` or `hosts.release_paths`. `load_release_only` (~353) returns only the groups; its callers (~499, ~508, ~757) drop the `[0]`. Delete `_LIVING_FILES`, `_PATH_READERS`, `_REPO_ROOT`, and the imports `os`, `re`, `stat`, `types`, `hashlib` where the cut leaves them unused (check with `python -m pyflakes` or `ast`), and `main`'s `Promises` clause for `for`.
- `tests/test_tiers.json`: remove `hosts.release_paths`; drop `release_paths=` from `_config` in the tests.
- `release/security_check.py` ~140: remove `("tests/tier_inventory.py", "B102")` in the same commit.
- `tests/security_manifest.py` ~480: remove the native-only row. `tests/test_security_stack.py`: remove the `_FIRST_BINDING_MEMBERS` row (~2261) and the `_FIRST_BINDING_IDS` row (~2286). `tests/test_security_marker.py`: remove the `Guards:` line `tests/tier_inventory.py` (~15), and make `test_release_exclusions_select_each_file_from_its_subject` assert directly that each excluded file's source names its subject's repository path, keeping its id and taking over the check of the removed :593 test. Check `tests/test_verify_counts.py:456` (a "helper-ran" marker) and edit it only if it breaks.
- `tests/contract/test_test_tiers.py`: remove the 17 `test_for_*` functions (26 manifest ids), `test_tiers_governing_diff_refuses_target_local_path_git_route`, the :593 test `test_the_real_configuration_keeps_each_excluded_file_selectable_from_its_subject`, class `TestTestTiersPhysicalBinding` (9 security ids), helpers `_seed_tier_route_repo` and `_tier_route_driver`, and imports left unused.
- These are refusal and security tests, cut only through the Security Review (`protected-surfaces.md`). Counts are manifest entries, not live ids: `test_security_check.py` needs no edit (one stale manifest id); `test_security_stack.py` loses 3 live ids (6 manifest entries).
- `tests/README.md`: the `for` sentence (C2 d).

*Left red* means the committed files differ from the signed record in `gate_manifest.json`, so the checks that compare them (`tests/test_gate_manifest.py` and the whole-tree integrity check) report failures until the Maintainer signs. Measured by the plan review: 167 of 185 pinned files already differ at HEAD, so these checks are red now. No rule bars the commit (`AGENTS.md` reserves only signing; `dev/PLANNING.md` line 31 did the same), so C3 is committed. The *signing list* is what the Maintainer's step 2 signing must include: `tests/tier_inventory.py`, `tests/security_manifest.py`, `release/security_check.py`, `tests/test_security_stack.py`, `tests/test_security_marker.py`, `tests/contract/test_test_tiers.py` and every removed id from the before/after collection. If the Security Review or Maintainer reads the rules otherwise, only C3 waits.

**C4.** One pass, no further search: `git grep -n -i -F -e 'can see it' -e 'at most five' -e optional -e release-only -e 'tier_inventory.py for'` over `AGENTS.md`, `dev/agent_collaboration.md`, `dev/rules/`, `tests/README.md`. Dispositions:
- `dev/agent_collaboration.md:419`: replaced in C2.
- `dev/agent_collaboration.md:354` "at most five chunks": keep (plan size, not tests).
- `dev/rules/development-environment.md:116` "Optional parallel graph runs": rename "Parallel graph runs".
- `dev/rules/testing.md:10` "optional": rewritten in C1. `testing.md:43` and `tests/README.md:49` "release-only": keep; only the `for` text goes (C2 d).
- `dev/agent_collaboration.md:14`, `45`, `127`, `238`; `dev/rules/README.md:19`; `dev/rules/conventions.md:27`: optional modules, roles, preferences; keep.
- `dev/rules/planning-board.md:30`: matches no term; Maintainer-side file; handed over.
Re-run the pass; append any new hit with its disposition.

**C5.** Take the file list from `python -B dev/tools/test_graph.py coverage BASE HEAD` (BASE is the commit before C1), then run `python -B dev/tools/test_graph_run.py run --cross-platform --files <those files>` on the Mac (`testing.md` "Refresh graph evidence before archive"). Sixteen test files declare the touched files as guards, so the list is likely over ten and needs the Maintainer's approval of the exact host and files first. Linux and Windows are not reachable from the implementer's session: the implementer asks the Maintainer-side session to add a board row (owner: that session; evidence: graph results per host), and those hosts stay unpassed until it reports. That row is a separate wait, not a condition of finishing.

## Acceptance criteria

- **C1.** The new opening holds the command, what it records, the ten-file approval, the canary, the `cairn` environment, choice 2(a), and the sentences about serial runs, `-n 2` and both links; `git grep -n -i optional dev/rules/testing.md` finds no hit on the graph.
- **C2.** `git grep -n 'five test files\|can see it' -- dev/agent_collaboration.md templates/core/dev/agent_collaboration.md docs/methodology/plans.md` finds nothing; the override sentence remains; `git grep -w graph` on the two shipped files finds the same hits as before (none in the new sentence).
- **C3.** `git grep -n -e 'tier_inventory.py for' -e tests_for_paths -e _resolve_reviewed_range -e drop_unrelated_release_only -e _requested_paths -e release_paths -- . ':!dev/plans' ':!dev/proposals' ':!tests/fixtures/gate_manifest.json'` finds nothing; `python -B release/security_check.py --bandit <commit>` reports no stale allowlist entry; `check`, `cert-files` and `release-only` still work and their tests pass; the rewritten marker test fails when one row names the wrong subject (one planted case).
- **C4.** Every hit has a disposition here; no unlisted hit remains.
- **C5.** Each file in the coverage list has a recorded pass on the Mac, and the other hosts are named as waiting on the board row.

No new permanent test; one rewritten test keeps its id. Plain `pytest` while building leaves nothing behind.

## Scope delta

**Scope delta**: preserved

## Verification

Changed promises: the testing opening (owner `dev/rules/testing.md`), the pointer in `dev/agent_collaboration.md`, the shipped wording, and the `tier_inventory.py` command set. Prose chunks run the four prose gates only, no test selection: `python dev/tools/claim_check.py <file>` one file at a time, `python dev/tools/link_check.py`, `python dev/tools/sync_doc_snippets.py --check`, and the neutrality gate (`dev/tools/content_scan.py`). C3 and C5 use plain `pytest` while building and the graph run to close. Name the interpreter (the `cairn` environment's Python 3.13) with every figure. Not checked: gate-manifest verification (waits for the signing).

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

1. **Blocking. C3 misses nine security tests.** `tests/contract/test_test_tiers.py` `TestTestTiersPhysicalBinding` (at line 1060 before C3) (9 manifest ids: one positive, one linked-parent, seven mutations) asserts that `tests/tier_inventory.py` runs its pinned `git_read` helper (`tests/test_verify_counts.py:456` checks a "helper-ran" marker). They fail once the loader goes. They are refusal tests, so `protected-surfaces.md` allows the cut only through the Security Review. Also unnamed: `test_the_real_configuration_keeps_each_excluded_file_selectable_from_its_subject` (:593, calls `drop_unrelated_release_only`), helpers `_seed_tier_route_repo` and `_tier_route_driver`, the `_FIRST_BINDING_IDS` row (`test_security_stack.py:2286`) and the `Guards:` line `tests/tier_inventory.py` in `test_security_marker.py:15`. Closing words: "C3 also removes `TestTestTiersPhysicalBinding` (9 ids), the :593 test (its check moves to the rewritten marker test), the two route helpers and the imports they leave unused, the `_FIRST_BINDING_IDS` row and the marker `Guards:` line; the Security Review owns these cuts and the signing list names their ids."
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

## Response -- Claude Sonnet 5.5 -- 2026-11-30

All six findings are fixed; none is rejected or deferred. Cells are corrected in place (Scope, Sequence, Acceptance criteria, Verification).

- **1 (blocking), fixed.** C3 now names `TestTestTiersPhysicalBinding` (9 ids), the :593 test, both route helpers, the `_FIRST_BINDING_IDS` row, the marker `Guards:` line and the `test_verify_counts.py:456` check. It says these are refusal tests cut through the Security Review and adds `tests/contract/test_test_tiers.py` to the signing list. Removed ids come from `--collect-only` before and after.
- **2 (blocking), fixed.** C1 gives exact replacement words that keep the serial-run, `-n 2`, release-serial sentences and both links, and add that the runner's own tests still need release graph verdicts. "Optional" is dropped.
- **3, fixed.** Counts are manifest entries versus live ids; `test_security_check.py` leaves C3 and C5.
- **4, fixed.** `load_release_only`, the dead helpers and imports, the grep exclusions and the `security_check.py --bandit` command are named.
- **5, fixed.** C2 gives exact old and new strings, names the `tests/README.md` and `dev/rules/README.md` lines, uses `-w graph`, and drops the lock step.
- **6, fixed.** C5 takes its list from `test_graph.py coverage`, names a board wait with an owner for Linux and Windows, and the tiers and all four prose gates are named. The missing D hit (`agent_collaboration.md:354`) is added.

**Disposition**: ready-to-implement

## Security Review -- Claude Opus 5.5 -- 2026-11-30

```
Reviewed commit: 9e37688184921db24b716931d7336bcb4368cb86
```

**Obligation**: Security Review of C3
**Tier**: Security Review
**Findings**: raised (none blocking)
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

C3 deletes `for`, its `exec`-at-import `git_read` loader and the tests whose only subject was that code. The cut is exact and leaves the remaining verbs, the release readers and the security floors unchanged. Measured in a scratch clone at the commit, Python 3.13.13 (cairn env), plain `pytest`.

**Answers**

1. **Every removed test's subject is gone.** 40 ids (collect-only before/after: 272 to 232, none added): 26 `test_for_*` (`for`, `_resolve_reviewed_range`), the route test (`_resolve_reviewed_range` via `run_git`), 9 `TestTestTiersPhysicalBinding` and 3 `test_security_stack.py` `[tools/test_tiers.py]` ids (the loader), and the :593 test (`drop_unrelated_release_only`). New `tier_inventory.py` imports no `os`, `subprocess` or git reader and calls no `exec`. The shared helpers stay covered elsewhere: `_BINDING_MUTATIONS` in `test_verify_counts.py`, `test_replacement_tools.py` and `test_gauge.py`; route triplets in the latter two. `check`, `cert-files --host mac|linux|windows` (144/88/89) and `release-only` print the same bytes before and after. `list --json` differs only in line counts.
2. **No caller remains.** `git grep -n -F` over the asked names finds nothing outside plans and proposals. `graph_release.open_candidate` on the clean clone returns 144 files at both commits. `test_test_tiers.py`, `test_security_marker.py`, `test_test_graph_port.py`: 94 passed.
3. **Floors unchanged.** `SECURITY_FAMILY`, `RELEASE_EXCLUDED_TESTS` and `required_files` (15) are equal before and after. `validated_native_only_nodes()` accepts the new id. The only row removed is `test_tiers_governing_diff_refuses_target_local_path_git_route` (posix 335 to 334, nt 30).
4. **Bandit.** `security_check.py --bandit <full id>`: clean, 21 live entries (22 at parent). With the entry put back in a scratch commit, it fails closed and names `tests/tier_inventory.py B102`.
5. **Marker test.** It still catches a wrong subject: a planted `release/repin.py` row for `test_oracle.py` fails. Raw substring matching is as loose as the old selector, which also matched bare file names (finding 1).
6. **Signing list.** The commit leaves `gate_manifest.json` unedited. Changed files: frozen `release/security_check.py`, `tests/security_manifest.py`, `tests/test_security_marker.py`, `tests/test_security_stack.py` and `tests/tier_inventory.py`; ordinary `tests/contract/test_test_tiers.py`. Collection: 40 `node_ids`, 3 `skip_xfail_marked`. `tests/test_tiers.json` is unpinned.

**Findings**

1. **Non-blocking.** 8 of 16 excluded files contain another excluded file's subject outside their `Guards:` (e.g. `test_repin.py` names `tests/_oracle.py`), so a swapped subject could pass. Optional fix: assert against the parsed `Guards:` list, which the graph reads.
2. **Non-blocking.** The signing also drops two stale entries, `test_security_check.py::test_join_refuses_each_native_identity_missing_from_all_host_orders[posix-tests_contract_test_test_tiers.py-test_tiers_governing_diff_refuses_target_local_path_git_route]` (`gate_manifest.json:4299`, `:7276`; test retired in `91fe996e`). Name them in the signing list.

**Foundations.** (1) Yes: one fewer `exec` in a release reader. (2) No better alternative. (3) Would be wrong if a remaining verb changed output; it did not.

**Not covered**: `test_verify_counts.py`, Linux, Windows, graph runs. `test_security_stack.py` + `test_release_members_contract.py`: 6 `exact_replace.py` pin failures at both commits (306 passed vs 309 at parent). Over 300 words: six asked questions.

## Implementation record, C1 to C5 -- Claude Fable 5.2 (Implementation) -- 2026-11-30

- **C1** `059953d6`, **C2** `1d90ac0c`, **C4** `04eedeaf`: prose, by exact replacement; the four prose gates exited 0 at the time.
- **C3** `9e376881`: the `for` command, its 40 collection ids and its roster entries removed; Security Review above, ACCEPT.
- **C5, the closing run** (Mac, Python 3.13.13). `python -B dev/tools/test_graph.py coverage 059953d6^ HEAD` at `481cfa10` names 53 test files. Seven are release-only on the roster and are not part of ordinary runs: `tests/contract/test_release_members_contract.py`, `tests/test_gate_manifest.py`, `tests/test_gate_preflight.py`, `tests/test_gate_reanchor.py`, `tests/test_gate_transition.py`, `tests/test_repin.py` and `tests/test_repin_ceremony.py`. Of the other 46:
  - 26 have a recorded pass in the Mac store that is newer than any failure record for the file (from the 122-file run at `98709a05`, the six-file rerun, and the lock plan's closing run);
  - 20 passed in a 59-file run at `9634e9e1` that the Maintainer approved (3,010 tests passed, 33 minutes), but that run recorded nothing: "nothing recorded: this run would change evidence it must preserve".

**Departure from the acceptance criterion** ("each file in the coverage list has a recorded pass on the Mac"). The store could not record: saving needed a ninth stored tree state, and evicting the oldest would have flagged five release receipts, which an ordinary run may not change. The Maintainer's decision (chat, 2026-11-30): "This \"oldest tree state\" is not something that should exist", and, asked what to do meanwhile, "Leave it; verify with plain runs (Recommended)": nothing new is recorded on the Mac until the redesigned store lands, and changes are checked by runs reported in the plans. So for those 20 files this record, not the store, is the evidence. The account of the defect is in `dev/proposals/archive/2026-11-30-claude-ordinary-save-may-flag-an-evicted-failure.md`.

**Found by the closing runs and repaired** (each a test fault unless stated): `6accaa9c`, `9d0066ae` (`tests/test_skills_self_heal.py`), `b9dd5cac` (`tests/security/test_git_read.py`), `f4b419fc` (`tests/test_skills_security.py`), `fedc0a2b` (`tests/test_session_binding_gate_and_printing_hold.py`), `f19c25f6`, `a7180dce` (`tests/test_upgrade_refuses_hostile_project_data.py`), `57db1075` (a shipped comment the content scanner flagged), and the accepted linked-`.claude` change (`22d02abe`, `fc30bead`, `4df9a7d4`). A fresh Opus Security read of the test repairs accepted four and required the two fixes in `9d0066ae` and `a7180dce`; it reported to this session and wrote no review section. Still red by design until the step 2 signing: `tests/test_ast_attest.py`.

**Board waits (owner: this session).** Linux and Windows results; the step 2 signing.

**Not checked.** No Linux or Windows run. Elapsed: unknown. Tokens: unknown.

## Code review -- Claude Sonnet 5.5 (Reviewer) -- 2026-11-30

```
Reviewed commit: 0b749270
```

**Obligation**: Code review
**Tier**: Internal
**Findings**: raised (1 blocking)
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

The work makes the graph command the first thing the testing rules say and removes the `for` selector. C1 to C4 match the plan; the C5 record has a wrong count.

1. **Blocking. C5 names 7 release-only files; the roster has 12 among the 53.** `tier_inventory.py release-only --host mac` (20 files) overlaps the coverage list (53 files, confirmed at `481cfa10`, read-only) in 12. The five unnamed: `tests/security/test_check_release_publication.py`, `tests/test_ceremony_review_report.py`, `tests/test_portable_security_sweeps.py`, `tests/test_quality_gate_order_independence.py`, `tests/test_security_check.py`. Ordinary runs omit them, so the 26 + 20 split of "the other 46" cannot be right as written. Closing words: "Twelve are release-only on the Mac (the seven above and the five named in the code review). Of the other 41, N have a recorded pass and M passed in the 59-file run at `9634e9e1`; the five other release-only files were [run by ... / not run]." Also name the 20 files and where the run's log is.
2. **Non-blocking. Departure otherwise well evidenced**: the criterion, the reason (a ninth tree state would flag five receipts), both quoted Maintainer sentences and the proposal link are present.
3. **Non-blocking. Security findings not carried.** Both Security Review findings (parsed `Guards:` in the marker test; two stale ids at `gate_manifest.json:4299`, `:7276`) live only in that section. The roster plan's signing list points the two ids back to this plan, whose own signing list (Scope, C3) omits them. Add them to the Scope signing list; fix or defer the marker test by the Maintainer's words.
4. **Non-blocking. Board.** `dev/PLANNING.md` has no row for this plan's Linux and Windows results; the record says owner "this session", but the plan names the Maintainer-side session for the row.
5. **Non-blocking, for a later plan: `dev/rules/testing.md` sentences the design note now contradicts.** "Saved passes stay current across implementation edits when the declared promises and test inputs stay the same", and "If the graph would keep an old pass, use `python -B -m pytest`..." (note item 6: a body edit makes the owner's guards stale). A search for "void" and "changed tracked" found nothing.

**C1, C2, C4.** C1 matches the plan text exactly (diffed). C2 and C4 are exact, one concern each. No rule weakens, except by Decision: the "five test files" cap becomes the ten-file approval; the shipped copy loses all test-selection words (choice 3b). `testing.md` is unchanged since C1.

**C3.** Matches the plan list (command, 40 ids, B102 entry, native-only row, policy id, count 335 to 334, `release_paths`).

**Finished?** No: finding 1. Linux, Windows and signing are correctly board waits.

Not covered: the store, the 20 files' run, C3 code beyond the diff. Over target for six asked questions.

## Response to the code review -- Claude Fable 5.2 (Implementation) -- 2026-11-30

1. **Fixed (blocking): my release-only count was wrong.** I had inferred it from files with no store record. Measured now with `python -B tests/tier_inventory.py release-only --host mac` (20 files) against the 53 coverage files: **12** are release-only on the Mac, and 41 are ordinary. The implementation record's "seven" and "26 of 46" are superseded by this:
   - release-only, not part of ordinary runs (12): `tests/contract/test_release_members_contract.py`, `tests/security/test_check_release_publication.py`, `tests/test_ceremony_review_report.py`, `tests/test_gate_manifest.py`, `tests/test_gate_preflight.py`, `tests/test_gate_reanchor.py`, `tests/test_gate_transition.py`, `tests/test_portable_security_sweeps.py`, `tests/test_quality_gate_order_independence.py`, `tests/test_repin.py`, `tests/test_repin_ceremony.py`, `tests/test_security_check.py`;
   - ordinary with a recorded pass in the Mac store newer than any failure record for the file: **21**;
   - ordinary, passed in the 59-file run at `9634e9e1` that could not be recorded: **20**, namely `tests/contract/test_cairn_prefix_links.py`, `tests/integration/test_link_check_exclusions.py`, `tests/integration/test_meter.py`, `tests/security/test_git_interpreter_binding_portable.py`, `tests/security/test_git_read_routes.py`, `tests/test_board_json_contract.py`, `tests/test_engine_copy_fallback_contained.py`, `tests/test_module_roster.py`, `tests/test_next_session_local_note.py`, `tests/test_reference_scripts.py`, `tests/test_review_stance_in_shipped_files.py`, `tests/test_scaffold_substrate.py`, `tests/test_security_lint.py`, `tests/test_security_stack.py`, `tests/test_skills_install.py`, `tests/test_skills_matrix.py`, `tests/test_skills_self_heal.py`, `tests/test_skills_upgrade.py`, `tests/test_upgrade.py`, `tests/test_upgrade_module_additions.py`.
   Every one of the 41 ordinary files is in one of the two groups. The run's log is kept, uncommitted and ignored, at `dev/scratch/graph-run-59-files-2026-11-30.log` (the earlier 122-file run beside it); a scratch folder is not a durable record, so the counts above are the record.
2. **Fixed.** The two findings of the C3 Security Review are now on the board row for this plan, with the Linux and Windows waits, so they are not lost: the marker test should read the parsed `Guards:` list, and two stale ids remain in the signed manifest for the step 2 signing list.
3. **Noted for a later plan, not changed here.** Two sentences in `dev/rules/testing.md` now disagree with the Maintainer's 2026-11-30 decision that the graph carries body edits: "Saved passes stay current across implementation edits when the declared promises and test inputs stay the same." and "If the graph would keep an old pass, use `python -B -m pytest`...". They describe the tool as it is today; the first stored-hash plan changes the behavior and owns the rule text.

The plan's agent-owned scope, reviews and applicable checks are complete; Linux, Windows and the signing are board waits. Status: `ready-to-archive`.

**Not checked.** No Linux or Windows run. Elapsed: about 10 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

- "Seven are release-only" and "26 of 46" in the implementation record are replaced by 12 release-only, 21 recorded and 20 unrecorded (finding 1).

## Plan costs

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown |

Commits: 13 before the archive commit (changed the plan or name it).
