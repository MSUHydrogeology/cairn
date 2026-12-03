# Plan: freeze only the installer, shipped templates, release tools and the signing machinery

**Source proposal**: [dev/proposals/archive/2026-12-01-claude-freeze-only-installer-templates-security.md](../proposals/archive/2026-12-01-claude-freeze-only-installer-templates-security.md)
**Status**: archived
**Plan review**: required(Internal); done `349ae62e`. Security Review: the one for this work was at the proposal (`e816cd66`)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md`, `release/REANCHOR_RUNBOOK.md`, `dev/agent_collaboration.md` > "Plans and records"

## Build summary

A new freezing rule in `tests/_gate_manifest.py`, a repaired twin test and one rule sentence, signed in two ceremonies: the ordinary one already due for v0.9's frozen edits, then a transition carrying only this plan's rule change.

## What exists

- `_frozen_files` (`tests/_gate_manifest.py:449-495`). With a roster it globs `install/*.py`, `tests/**/*.py`, `tests/fixtures/**/*`, `release/*.py`, `dev/tools/*.py`, `templates/modules/**/*.py`, drops `CASCADE_MUTABLE`, `PHASE_SPLIT_TARGETS` and the manifest, and keeps a test file only when the roster names it. `_legacy_frozen_files` serves anchors made before the roster; it stays as it is.
- The roster (`tests/fixtures/protected_test_roster.json`) already names every signing helper except `tests/_repo_root.py` and `tests/_native_roster_inventory.py`, and both AST fixtures. It does not change.
- `tests/_gate_manifest.py` is one of the ten files in `LISTED` (`release/repin.py:78`), part of the twelve-file authority closure (`tests/_gate_preflight.py:646`). An ordinary `packet` refuses a changed authority file and names the route: "That is a transition ceremony" (`release/repin.py:1192`, `:2868`). The transition route (`transition-packet`, `prepare-reader`, `ceremony --transition --expected-fingerprint`) is the one the Maintainer ran as ceremony A on 2026-11-30. The header's "built by hand" sentence (`release/repin.py:10`) is stale; fixing it is an edit to `repin.py`, which needs a first-run ceremony, so it waits for the re-pin tool's own changes on the board.
- The twin test (`tests/test_notice_install.py:59-100`) searches `scripts/` and `tools/` and has compared 0 pairs since 0.8. In `dev/tools/` it would find 31 identical pairs.

## The work

1. **`tests/_gate_manifest.py`, roster branch of `_frozen_files`.** Replace the glob loop with: the roster's `protected_python_paths` and `protected_fixture_paths`; the roster file; `install/*.py`, `release/*.py` and `templates/modules/**/*.py` by folder; and a module constant `_NAMED_NON_TEST_FROZEN` holding `templates/skills/_lib/git_read.py`, `templates/skills/_lib/session.py`, `tests/_repo_root.py`, `tests/_native_roster_inventory.py`. The same exclusions apply (`CASCADE_MUTABLE`, `PHASE_SPLIT_TARGETS` except `tests/test_intents_tool.py`, the manifest). A named path that does not exist on disk is skipped: three roster tests are gone (the roster names test_loader_identity, test_lockfile_module and test_slotmerge_leaf under `tests/`), and `produce`, `verify` and `check_frozen_surface` would fail on them. Tracked regular files only, as now. The docstring and the long comment state the new rule in a few lines.
2. **`tests/test_gate_manifest.py`.** Rewrite `test_produce_freezes_future_non_test_files_and_a_roster_narrows_only_test_files` to the new rule: with a roster, a new file under `templates/modules/` is frozen and a new file under `dev/tools/` is not. Its roster dict gains `protected_fixture_paths` (the new rule reads it). In `test_frozen_set_boundary`, change the `tests/check_cairn.py` line to `not in frozen` and add `dev/tools/meter.py` not in and `templates/skills/_lib/git_read.py` in.
3. **`tests/test_notice_install.py`.** `_self_hosted_twins` looks in `dev/tools/` (recursively, so `_intent/` counts). The twin test fails when it finds no pairs, and asserts that `dev/tools/claim_check.py`, `dev/tools/intent.py`, `dev/tools/_intent/hooks.py`, `dev/tools/session.py` and `dev/tools/git_read.py` are among the pairs (the ceremony runs `session.py`).
4. **`dev/rules/protected-surfaces.md`.** One sentence after the high-risk list: frozen files are the installer, `release/`, the shipped Python templates, the files the signed roster names, and the Git reader and session binding in the shipped skill library; a `dev/tools/` copy of a template is held by the twin test, not by its own pin.
5. **Board** (`dev/PLANNING.md`): the step 6 "second signing" row names this transition; the re-pin row gains the stale header sentence.
6. **Ceremonies, in this order.** The ceremony refuses unless the anchor's scanner and the candidate report give the same scan digest (`release/repin.py:3441-3446`), and the digest counts changed files by class; a file that is frozen under the old rule and not under the new one changes class. So: (a) the ordinary ceremony first, at a commit before item 1 lands, signing every frozen edit then pending (at `4ce47d83`: `dev/tools/meter.py`, `dev/tools/test_graph_run.py`, `templates/modules/team-gated/_intent/identity.py`, `tests/test_intents_tool.py`, `tests/test_verify_ref.py`) and item 3's twin-test repair; (b) then the transition, whose range holds only items 1, 2, 4 and 5. No `dev/tools/` or other class-changing edit lands between (a) and (b). Rehearse (b) in a scratch clone of the real anchor-to-candidate range, with a throwaway key, before preparing the real packet and reader inputs; an independent reader commits the record alone on the read commit; the Maintainer gets the exact commands, the fingerprint prompt and the hashes to compare.

No doctrine surface: `dev/rules/` is the deliberation layer.

## Scope check

The same as the accepted proposal's revised design. Not in scope: trimming roster-named tests for unkept subjects (needs a baseline ceremony), and the stale `repin.py` header.

## Shown working

- `tests/test_gate_manifest.py::test_frozen_set_boundary` and the rewritten `test_produce_...` test.
- `tests/test_notice_install.py::test_every_self_hosted_twin_stays_byte_identical_to_its_source`, which finds 31 pairs; a one-off local check that it fails when one copy has a byte changed (not kept).
- The gate tests selected by these edits, through `python dev/tools/test_graph_run.py run` on the Mac.
- After the edits are committed: `python release/repin.py status` lists the authority-file change, and the frozen count is 141 (simulated at `40168361`: 57 leave, 2 join, the two skill-library files).
- The rehearsal transcript, and after the real ceremony, `release/repin.py status` showing no owed pins.

## Plan review -- Claude (fresh Reviewer) -- 2026-12-01

Findings only. I read the code and ran small read-only snippets; I ran no tests and no ceremony. Anything marked "by reading" is not run.

**What I checked and found true.** `_frozen_files` is at `tests/_gate_manifest.py:449-495`; `_legacy_frozen_files` (`:434`) is used by every test that builds a rosterless tree (`tests/test_repin.py:95`, `tests/test_gate_reanchor.py:76`, `tests/test_gate_preflight.py:156`), so leaving it alone breaks none of them. I simulated the new rule on the live tree: 144 names, 57 leave and 5 join, of which 3 are absent (finding 1), so 141 files, which matches the plan's 141. The twin test finds 31 pairs, all identical, and `claim_check`, `intent`, `_intent/hooks`, `session` and `git_read` are among them. The transition route does accept a changed authority file: `build_packet(transition=True)` (`release/repin.py:2867-2897`), `ceremony --transition` (`:3386-3390`) and `build_transaction` with `transition_pin` (`:1192`). Nothing in that route refuses ordinary frozen edits beside it.

**Which tree builds the new manifest: the candidate's.** `transition_packet_bytes` pins the candidate's copies of the authority members and the candidate's `release/reanchor_ceremony.py` (`repin.py:2810-2825`). Stage 1 then runs that candidate code (`:3418-3421`, comment "candidate code runs"), so the candidate's `_frozen_files` writes the manifest (`tests/_gate_manifest.py:565-566`) and the candidate's `rederive_static_manifest` checks it (`tests/_gate_preflight.py:2183-2184`). The anchor's tree is used only to verify the prior signature, to compare the authority list, and for the "prior scanner" (`repin.py:196`, `:3413`). That last one matters in finding 2.

1. **The new rule would freeze three files that do not exist; the plan must say "only files that exist".** The roster's `protected_python_paths` names three tests (test_lockfile_module, test_loader_identity and test_slotmerge_leaf, all under tests/), and none is in the tree. The old glob never listed them. If the new loop takes roster names without a file check, `produce` records them as untracked (`tests/_gate_manifest.py:571-580`), `verify` holds on them, and `check_frozen_surface` refuses them (`tests/_gate_preflight.py:813-817`). Fix: item 1 says the roster's names are kept only when the file exists in the tree, the same test the glob applied. The same check covers the four `_NAMED_NON_TEST_FROZEN` names in scratch trees (item 2's test repo has none of them). The plan's 141 holds only with this check.

2. **Step 6 will very likely stop at the scan-digest comparison, and the ordering should be chosen now, not found in the rehearsal.** The ceremony refuses unless the prior scanner's digest equals the candidate report's (`release/repin.py:3441-3446`). The digest includes a per-class count of changed files not line-scanned (`tests/_gate_preflight.py:1468-1470`, `:1536`). The prior scanner classes files by the anchor's manifest, so under the old rule `dev/tools/meter.py` and `dev/tools/test_graph_run.py` are "frozen" (`repin.py:196`, `:210`). The candidate report classes them with the new rule because the old manifest carries a roster (`tests/_gate_preflight.py:1651-1658`), so they become "outside-coverage". The two counts differ by two and the digests differ (by reading). The plan's fallback ("ordinary pin first, then the transition") is the fix, and I would make it the plan: run the ordinary signing at the current commit, before any edit to `tests/_gate_manifest.py`, so the transition range holds only this plan's edits, none of which leaves the frozen set. Also, only a rehearsal on the real anchor-to-HEAD range shows this; a toy clone with the 5 edits retyped would not.

3. **"Today 5" other frozen edits is out of date under the new rule.** Of the 5, `dev/tools/meter.py` and `dev/tools/test_graph_run.py` stop being frozen; `templates/modules/team-gated/_intent/identity.py`, `tests/test_intents_tool.py` and `tests/test_verify_ref.py` stay. The plan's own edits add three: `tests/_gate_manifest.py` (authority), and `tests/test_gate_manifest.py` and `tests/test_notice_install.py`, both roster-named, so frozen. Fix: step 6 lists the expected frozen changes as those six (or only the plan's three, if finding 2's order is taken), and expects the two flips noted above.

4. **Item 2's test builds a roster with no `protected_fixture_paths` key** (`tests/test_gate_manifest.py:92`, `:106-107`). The new branch reads that key, so the test would raise `KeyError`. Real rosters always carry it (`tests/_gate_manifest.py:361-377`). Fix: the rewritten test writes a roster with all three lists, and the code does not use `.get`, to stay fail-closed. The test also needs a scratch git_read.py under `templates/skills/_lib/` and a new script under `dev/tools/` to show one frozen and one not, and the old assertion that the two future files under tests/ (helpers.py and fixtures/new_fixture.py) stay frozen (`:62-69`, `_FUTURE_NON_TEST_FILES`) must be dropped or flipped. Item 2 lists only the two edits it knows of.

5. **Item 3 should also assert `dev/tools/session.py` and `dev/tools/git_read.py` by name.** The ceremony runs the anchor's `dev/tools/session.py` to display untrusted text (`release/repin.py:282-300`), and the frozen-template rule now freezes only the `templates/skills/_lib/` copy. After this change the dev copy is held by the twin test alone, and the plan names three pairs but not these two. Cost: two more strings in the assertion.

6. **Citation error.** "One of the twelve authority files in `LISTED` (`release/repin.py:78`)" (What exists, third bullet; also in the proposal Response): `LISTED` has 10 entries; twelve is the length of `declared_authority_closure()` (`tests/_gate_preflight.py:646-659`). Fix the count and the cited place; the argument is unchanged because `tests/_gate_manifest.py` is in both.

7. **The roster's `preserved_non_test_frozen_paths` field becomes untrue.** It lists 57 non-test paths as "preserved frozen", including 20 under `dev/tools/` that stop being frozen. No code reads it as policy (only `tests/_gate_manifest.py:362-377` copies it and `tests/test_gate_preflight.py:1066` builds a synthetic tree from it), so nothing breaks. Fix: one line under Scope check saying the field is a historical record that the new rule ignores, so a later reader does not take it for the frozen list.

8. **Process gap.** The proposal is heavy, and the review loop puts the Security Review at the plan stage when a plan follows (`dev/agent_collaboration.md`, "Review rules"). This plan is a high-risk edit (an authority file) and its header names only `required(Internal)`. The Security Review on the proposal (`e816cd66`) may be what the Maintainer meant; the plan should say so in one line, or say it is owed. I cannot decide this; only the Maintainer authorizes further review.

**Not covered.** I did not run the transition or the ordinary ceremony, the gate tests, or `produce` on the live tree. I did not check that the lockfile and AST pins owe nothing at the transition commit; `build_transaction` (`repin.py:1186-1230`) would refuse if they did.

## Closeout -- Claude (Developer) -- 2026-12-01

Superseded, not implemented. The Maintainer accepted the retirement of the signed gate the same day ([proposal](../proposals/archive/2026-12-01-claude-retire-the-signed-test-gate.md)), so there is no frozen set left to narrow. Of this plan's work, only item 3 landed, the twin-test repair (`a11b96d1`), which stands on its own. The new freezing rule stayed a patch and was never committed; no ceremony was run.

## Plan costs

checkout is not configured for Meter

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| implement | claude-opus-5-5 | high | 897 | 103183623.4 | unknown |
| implement | claude-haiku-5-5 | low | 122 | 685972.025 | unknown |
| implement | claude-sonnet-5-5 | medium | 402 | 11287401.1 | unknown |

Commits: 5 before the archive commit (changed the plan or name it).
