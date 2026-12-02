# Proposal: Sweep the tests that pin a file's hash or exact bytes

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-02
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md

## Decision summary

Almost no test under `tests/` needs cutting under the new hash rule: of the 42 files my second scan flagged (plus a few more found by the first scan and the grep), all are allowed except one test (the key-fixture digest in `tests/test_test_graph_port.py`) should lose its digest line. No protected test is cut, so no Security Review is needed unless the reviewer disagrees with the "allowed" ruling on a protected file listed below. This is v0.9.1 board row 7.

## Context

The rule accepted on 2026-12-02 (`dev/proposals/archive/2026-12-02-claude-no-file-hash-tests.md`, now in `dev/rules/testing.md` > "Where promises live" and `templates/core/dev/rules/testing.md` > "What to keep") says not to test a file by its hash or exact bytes, and to keep a hash only where code verifies the digest or two files must stay byte-identical. The Maintainer asked for the existing tests to be listed and the offending ones removed, protected ones only through a Security Review.

Protected, per `dev/rules/protected-surfaces.md`: `tests/security_manifest.py`, the security-family and native-only tests it names, tests that `install/SAFETY.md` or `install/_scaffold/SECURITY_MUTATIONS.md` name as guards. I did not edit anything; this is a read-only sweep.

## Method (what was measured)

Scratch scripts in the session scratchpad (not committed), both using `ast`:

1. `scan.py tests`: every `.py` under `tests/` whose AST has an attribute or name matching `sha256|sha1|sha512|md5|blake2|hashlib|hexdigest|read_bytes|git_blob|file_hash|_sha|digest`. It found 79 files. Known positives it caught: `tests/test_test_graph_port.py` and `tests/security/test_git_read.py`. Most hits are only `read_bytes` (noise).
2. `scan2.py`: every `Compare` with `==` or `!=` where one side is hash-like (`sha256`, `hexdigest`, `digest`, `_sha`, `blob`) or both sides call `read_bytes`; every 40- or 64-hex string literal. It found 42 files. Then I read each flagged line.
3. A third `ast` pass for `read_bytes()` or `read_text()` compared with a constant of 40 or more characters, or `st_size` compared with a number over 50. One hit, `tests/security/test_prose_tools.py:711`: the file is a fixture the test wrote itself, so it checks a tool's output, not a shipped file.
4. `grep -rnE '"[0-9a-f]{40}"|"[0-9a-f]{64}"|sha256:[0-9a-f]{20}' tests --include='*.py'` found the literal digests: three sealed-fixture digests in two replay scripts, `NATIVE_ONLY_POLICY_ID` in `tests/security_manifest.py`, `_KEY_FIXTURE_DIGEST`, and a few commit ids that are not pins.

Not run: pytest and the graph (ordered). A pin hidden behind a helper name my patterns miss would not show; the three passes use different patterns to reduce that risk.

## Results

**Allowed, byte-identical twins or a fresh install equal to its source (22 test files, 1 script).** `installed.read_bytes() == source.read_bytes()` and twin-to-source checks: `contract/test_board_closeout_warning.py`, `contract/test_stewardship_rules_ship.py`, `integration/test_evolution_infer.py`, `integration/test_prune_tools.py`, `integration/test_verify_stems.py`, `security/test_code_map.py`, `security/test_git_read.py` (line 620), `test_content_scan.py`, `test_doc_drift_tools.py`, `test_engine_copy_fallback_contained.py`, `test_issue_capture_bootstrap.py`, `test_model_selection_stub.py`, `test_portable_security_sweeps.py`, `test_reference_scripts.py`, `test_scaffold.py`, `test_security_verification.py`, `test_session_kernel.py`, `test_session_writes_contained.py`, `test_skills_fanout.py`, `test_skills_install.py`, `test_skills_self_heal.py`, `test_skills_upgrade.py`; script `replay_upgrade_promise_mutants.py`. These compare two files with each other, never against a stored value, so an edit to either side passes if the twin is updated.

**Allowed, a digest that code verifies or records (19 more files, some also above).** The test recomputes the digest and compares it with what the lockfile, receipt or policy code wrote or checks: `test_upgrade.py`, `test_upgrade_layout_migration.py`, `test_upgrade_module_additions.py`, `test_upgrade_side_door_parity.py`, `test_upgrade_refuses_hostile_project_data.py`, `test_upgrade_removes_retired_files.py`, `test_upgrade_lockfile_path_containment.py`, `test_upgrade_added_slots.py`, `test_finalize_retired_living_state.py`, `test_fork_advisory.py`, `test_gitattributes_install.py`, `test_onboarding_seed_roster.py`, `test_agreement_retired.py`, `test_next_session_local_note.py`, `test_verify_integrity.py`, `test_skills_security.py`, `test_security_stack.py`, `security/test_prose_tools.py`, `contract/test_release_members_contract.py` (recomputes the native-only policy ID). Also here: the sealed-fixture digests that `replay_ordinary_c2_mutants.py` and `replay_default_security_stance_mutants.py` check in their own code, and the blob names in `test_test_graph_port.py` (storage file names, not a pin).

**Protected among the allowed (no cut proposed).** `tests/security_manifest.py` (`NATIVE_ONLY_POLICY_ID`, recomputed by its reader), `security/test_code_map.py`, `security/test_git_read.py`, `security/test_prose_tools.py`, `test_security_verification.py`, `test_portable_security_sweeps.py`, `test_security_stack.py`, `test_skills_security.py`, `test_verify_integrity.py`, `test_session_writes_contained.py`, `test_upgrade_refuses_hostile_project_data.py`, `test_upgrade_lockfile_path_containment.py`, `contract/test_release_members_contract.py`, `replay_ordinary_c2_mutants.py` and its test. (Source: the manifest and the two docs name them; counted by `grep -c` of each file name.) Because none is cut, none needs a Security Review.

**Remove or replace (1).** `tests/test_test_graph_port.py`: `_KEY_FIXTURE_DIGEST` and its last assertion in `test_keys_are_independent_of_the_python_version`. It pins the SHA-256 of the graph's result keys for a fixture. It is not a file's bytes, but it has the failure the rule names: its own comment (`v0.9.1: comment-free hashes`) shows the digest was pasted anew when the key algorithm changed. Replace it by deleting the constant and the final line, keeping the check just above it (keys are unchanged when `ast.dump` is replaced), which is the actual promise through the reader. The test is not protected (`tests/security_manifest.py` does not name it).

## Side findings (not cuts)

- `tests/replay_default_security_stance_mutants.py` points at `bootstrap/tests/fixtures/default_security_stance_promise_mutants.json`, which does not exist, and no file calls the script. It looks dead; removing it is a separate small cleanup.
- `tests/test_test_graph_port.py`, `dev/tools/test_graph_run.py` and `templates/modules/default-on/test_graph_run.py` carry uncommitted edits from another writer today. The implementer must wait for those to land.

## Proposal

1. Delete `_KEY_FIXTURE_DIGEST` and its assertion as described. This is a light change: one test file, no protected surface.
2. Leave every other flagged file alone. If the reviewer thinks an "allowed" protected file pins more than a verified digest or a twin, that one goes to a Security Review before any cut.

## Rationale

The rule is about tests that are updated rather than read. The sweep finds that Cairn's hash use is almost all verification of lockfile digests and installed-copy checks, which the rule keeps; the one real offender is the one that visibly was updated by pasting.

## Alternatives considered

- Cut every `read_bytes() == read_bytes()` check. Rejected: the rule keeps byte-identical twins, and the installed-copy checks are the only guard that the scaffold copies verbatim.
- Do nothing. Rejected: one pin remains that has already been repasted.

## Documentation / doctrine surface

None. The rule text already exists; no rule or shipped file changes. Board row 7 is updated at close.

## Evidence / verification plan

The counts above come from the three `ast` passes and the grep, run on commit `be7978c0` plus the three dirty files named. After the cut, the implementer runs only the graph command for that one test file, with the Maintainer's usual file-count approval rules (one file needs none).

## Signals the change is wrong

A reviewer shows that another test compares a stored digest of a shipped file that my patterns missed, or that the key-digest line catches cross-version drift the equality check does not.

## Scope delta

**Scope delta**: preserved. The row asked for a list and a cut; the list is complete under the stated patterns and the cut is one item.
