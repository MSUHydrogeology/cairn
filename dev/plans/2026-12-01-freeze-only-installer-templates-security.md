# Plan: freeze only the installer, shipped templates, release tools and the signing machinery

**Source proposal**: [dev/proposals/archive/2026-12-01-claude-freeze-only-installer-templates-security.md](../proposals/archive/2026-12-01-claude-freeze-only-installer-templates-security.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md`, `release/REANCHOR_RUNBOOK.md`, `dev/agent_collaboration.md` > "Plans and records"

## Build summary

A new freezing rule in `tests/_gate_manifest.py`, a repaired twin test, one rule sentence, and one transition ceremony that signs them together with v0.9's other frozen-file edits.

## What exists

- `_frozen_files` (`tests/_gate_manifest.py:449-495`). With a roster it globs `install/*.py`, `tests/**/*.py`, `tests/fixtures/**/*`, `release/*.py`, `dev/tools/*.py`, `templates/modules/**/*.py`, drops `CASCADE_MUTABLE`, `PHASE_SPLIT_TARGETS` and the manifest, and keeps a test file only when the roster names it. `_legacy_frozen_files` serves anchors made before the roster; it stays as it is.
- The roster (`tests/fixtures/protected_test_roster.json`) already names every signing helper except `tests/_repo_root.py` and `tests/_native_roster_inventory.py`, and both AST fixtures. It does not change.
- `tests/_gate_manifest.py` is one of the twelve authority files in `LISTED` (`release/repin.py:78`). An ordinary `packet` refuses a changed authority file and names the route: "That is a transition ceremony" (`release/repin.py:1192`, `:2868`). The transition route (`transition-packet`, `prepare-reader`, `ceremony --transition --expected-fingerprint`) is the one the Maintainer ran as ceremony A on 2026-11-30. The header's "built by hand" sentence (`release/repin.py:10`) is stale; fixing it is an edit to `repin.py`, which needs a first-run ceremony, so it waits for the re-pin tool's own changes on the board.
- The twin test (`tests/test_notice_install.py:59-100`) searches `scripts/` and `tools/` and has compared 0 pairs since 0.8. In `dev/tools/` it would find 31 identical pairs.

## The work

1. **`tests/_gate_manifest.py`, roster branch of `_frozen_files`.** Replace the glob loop with: the roster's `protected_python_paths` and `protected_fixture_paths`; the roster file; `install/*.py`, `release/*.py` and `templates/modules/**/*.py` by folder; and a module constant `_NAMED_NON_TEST_FROZEN` holding `templates/skills/_lib/git_read.py`, `templates/skills/_lib/session.py`, `tests/_repo_root.py`, `tests/_native_roster_inventory.py`. The same exclusions apply (`CASCADE_MUTABLE`, `PHASE_SPLIT_TARGETS` except `tests/test_intents_tool.py`, the manifest). Only tracked regular files count, as now through `check_frozen_surface`. The docstring and the long comment state the new rule in a few lines.
2. **`tests/test_gate_manifest.py`.** Rewrite `test_produce_freezes_future_non_test_files_and_a_roster_narrows_only_test_files` to the new rule: with a roster, a new file under `templates/modules/` is frozen and a new file under `dev/tools/` is not. In `test_frozen_set_boundary`, change the `tests/check_cairn.py` line to `not in frozen` and add `dev/tools/meter.py` not in and `templates/skills/_lib/git_read.py` in.
3. **`tests/test_notice_install.py`.** `_self_hosted_twins` looks in `dev/tools/` (recursively, so `_intent/` counts). The twin test fails when it finds no pairs, and asserts that `dev/tools/claim_check.py`, `dev/tools/intent.py` and `dev/tools/_intent/hooks.py` are among the pairs.
4. **`dev/rules/protected-surfaces.md`.** One sentence after the high-risk list: frozen files are the installer, `release/`, the shipped Python templates, the files the signed roster names, and the Git reader and session binding in the shipped skill library; a `dev/tools/` copy of a template is held by the twin test, not by its own pin.
5. **Board** (`dev/PLANNING.md`): the step 6 "second signing" row names this transition; the re-pin row gains the stale header sentence.
6. **Ceremony.** Rehearse first in a scratch clone with a throwaway key, as on 2026-11-30: confirm that one `--transition` run accepts the changed authority file together with the other frozen edits (today 5: `dev/tools/meter.py`, `dev/tools/test_graph_run.py`, `templates/modules/team-gated/_intent/identity.py`, `tests/test_intents_tool.py`, `tests/test_verify_ref.py`) and writes a manifest built by the new rule. If it cannot take both, run the ordinary pin first, then the transition. Then prepare the real packet and reader inputs, have an independent reader commit the record alone on the read commit, and hand the Maintainer the exact commands, the fingerprint prompt and the hashes to compare.

No doctrine surface: `dev/rules/` is the deliberation layer.

## Scope check

The same as the accepted proposal's revised design. Not in scope: trimming roster-named tests for unkept subjects (needs a baseline ceremony), and the stale `repin.py` header.

## Shown working

- `tests/test_gate_manifest.py::test_frozen_set_boundary` and the rewritten `test_produce_...` test.
- `tests/test_notice_install.py::test_every_self_hosted_twin_stays_byte_identical_to_its_source`, which finds 31 pairs; a one-off local check that it fails when one copy has a byte changed (not kept).
- The gate tests selected by these edits, through `python dev/tools/test_graph_run.py run` on the Mac.
- After the edits are committed: `python release/repin.py status` lists the authority-file change, and the frozen count is 141 (simulated at `40168361`: 57 leave, 2 join, the two skill-library files).
- The rehearsal transcript, and after the real ceremony, `release/repin.py status` showing no owed pins.

## Plan review -- <reviewer> -- <YYYY-MM-DD>
