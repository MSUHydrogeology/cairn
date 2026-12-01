# Plan: retire the signed gate over Cairn's own test machinery

**Source proposal**: [dev/proposals/archive/2026-12-01-claude-retire-the-signed-test-gate.md](../proposals/archive/2026-12-01-claude-retire-the-signed-test-gate.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`, `release/RELEASE_PROCESS.md`, `dev/agent_collaboration.md` > "Review rules"

## Build summary

The gate's files go, its readers stop reading it, code review gains the loosening question, and the release cut gains an agent-read change list.

## What exists

- The gate: `tests/_gate_manifest.py`, `_gate_preflight.py`, `_gate_reanchor.py`, `_gate_transition.py`, `_ast_attest.py`, `_oracle.py`, `_oracle_activation.py`, `_oracle_trust.py`, `_loader_proto.py`, `_native_roster_inventory.py`; `release/repin.py`, `reanchor_ceremony.py`, `reanchor.sh`, `reanchor-launcher.template.sh`, `reanchor-values.example`; `release/REANCHOR_RUNBOOK.md`, `release/AST_BASELINE_RUNBOOK.md`; `dev/ceremony-record.md`; fixtures `tests/fixtures/gate_manifest.json`, `protected_test_roster.json`, `scaffold_ast_baseline.json`, `scaffold_ast_known_new.json`.
- Its tests: `tests/test_gate_manifest.py`, `test_gate_preflight.py`, `test_gate_reanchor.py`, `test_gate_transition.py`, `test_ast_attest.py`, `test_oracle.py`, `test_oracle_activation.py`, `test_oracle_trust.py`, `test_repin.py`, `test_repin_ceremony.py`, `test_reanchor.py`, `test_reanchor_driver_disclosures.py`, `test_ceremony_review_report.py`.
- Readers outside the gate: `dev/tools/graph_release.py:347-354` (the certifying run's protected set, from the manifest's frozen list and roster, unioned with the `security` tier); `dev/tools/consumer.py:35-38` (protected controls, two of them gate fixtures; also `dev/modules/consumer.md:33`, `tests/test_consumer.py`); `release/security_check.py` (`_CEREMONY_CLOSURE_PY` and gate entries); `tests/security_manifest.py`, `tests/test_security_marker.py`, `tests/gauge.py`; `pyproject.toml` (gate test files in the security tier and the release-only groups); `dev/.cairn/claim-check-allow.json`; `dev/tools/prose_roots.txt`; `tests/test_test_graph_port.py:1772`.
- Kept as they are: `refs/cairn/gate-anchor` (history; nothing reads it after this); `dev/.cairn/allowed_signers` (`tests/test_verify_ref.py:1452` checks it exists); the dead `install/_scaffold/layout_catalog.py` rows; the history-based entries in `dev/release/portable_security_policy.json`; dated evidence under `dev/release/`.

## The work

1. **Delete** the gate files and their tests listed above, with `git rm` by explicit path.
2. **`dev/tools/graph_release.py`**: the protected set becomes the tracked files whose tier is `security` (`roster.load_tiers`), the half of today's union that does not come from the manifest; drop the manifest read and its `ValueError`. Update its tests.
3. **`dev/tools/consumer.py`**: drop the two fixtures from `_PROTECTED`; same in `dev/modules/consumer.md:33`; Safeguard 2 (`:22`) reads "pushes, signs, merges and tags"; update `tests/test_consumer.py`.
4. **Other readers**: remove the gate entries from `release/security_check.py` (including `_CEREMONY_CLOSURE_PY`), `tests/security_manifest.py`, `tests/test_security_marker.py`, `tests/gauge.py`, `pyproject.toml`, `dev/.cairn/claim-check-allow.json`, `dev/tools/prose_roots.txt` and the list at `tests/test_test_graph_port.py:1772`.
5. **Code review** (`dev/agent_collaboration.md` > the "Code review tries to falsify the change" paragraph, and the same paragraph in `templates/core/dev/agent_collaboration.md`): one sentence. The reviewer compares each changed test, skip, allowlist, limit and refusal with its old version, whatever the commit calls it, and answers "what could now pass that would have failed before, and is that intended?"
6. **Release cut** (`release/RELEASE_PROCESS.md`, before the tag is signed): with `T` the previous tag and `P` = `tests/ release/ install/ templates/ dev/tools/ pyproject.toml`, an agent runs `git diff --name-status --diff-filter=AD "$T"..HEAD -- $P` and `git diff -U0 "$T"..HEAD -- $P | grep -E '^-[^-].*(assert|skip|xfail|ignore|allow)'`, reads both for anything unusual, and reports to the Maintainer. Remove the re-anchor sentence (`:274`).
7. **Prose**: "re-anchors" leaves `AGENTS.md:46`, `templates/core/AGENTS.md:57` and `templates/core/dev/agent_collaboration.md:259`; the gate-manifest clause leaves `templates/skills/session-start/SKILL.md:380` (and its installed copy); `templates/core/dev/plans/_template.md:104`; `docs/methodology/dual-review.md:83-84`, `plans.md:404`, `:468`; `install/SAFETY.md` Rule 13 is marked retired with one line; `install/DEPENDENCY_BUDGET.md:255`; `dev/rules/protected-surfaces.md`, `certifying-runs.md`, `development-environment.md:116-125` (the key-away prompt stays for release-tag signing), `planning-board.md`, `working-agreements.md`. Twins stay byte-identical; mergeable templates keep their slots.
8. **Records**: `CHANGELOG.md` entry; board rows for the second signing, the re-pin tool and the ceremony record removed; the helper-pin plan's item 8 loses its ceremony step.
9. **Lock**: finalize the changed installed copies with `install/scaffold.py upgrade --target . --finalize <paths>`.

Doctrine surface: `docs/methodology/dual-review.md` and `plans.md`.

## Scope check

The same as the accepted proposal, with the Maintainer's addition that an agent reads the cut list.

## Shown working

- `git grep` for the deleted file names and `gate-anchor` finds only archived and dated records.
- The tests of `graph_release.py` and `consumer.py`, and `release/security_check.py` run on the Mac.
- `python tests/check_cairn.py` and `claim_check` on the changed prose.
- The test graph's selection on Mac, Linux and Windows, with the Maintainer's approval for any run over ten files.
- The cut-list commands run once against `v0.8.1` and print a readable list (temporary check).

## Plan review -- <reviewer> -- <YYYY-MM-DD>
