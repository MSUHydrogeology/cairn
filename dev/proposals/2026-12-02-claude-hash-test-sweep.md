# Proposal: Sweep the tests that pin a file's hash or exact bytes

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-02
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md

## Decision summary

Three non-protected tests should lose a pin of a file's exact bytes or hash, and one protected script needs its own Security Review; every other flagged test is allowed. The three: the key-fixture digest in `tests/test_test_graph_port.py`, the inline copy of the `.gitattributes` template in `tests/test_gitattributes_install.py`, and the dead stance replay script tests/replay_default_security_stance_mutants.py. The follow-up: replay_ordinary_c2_mutants.py (protected; stale fixture path plus a self-checked fixture digest), named as its own item and routed through a Security Review before any cut or fix. This is v0.9.1 board row 7.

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

- tests/replay_default_security_stance_mutants.py points at bootstrap/tests/fixtures/default_security_stance_promise_mutants.json, which does not exist, and no file calls the script. It looks dead; removing it is a separate small cleanup.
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

## Review -- Claude Sonnet 5.5 (Reviewer, ordinary pass) -- 2026-12-02

Reviewed commit: `e060cf90` (guard text re-checked at `a01e1b79`)

**Tier**: usual (light proposed)
**Findings**: raised
**Verdict**: REVISE (small, no redesign)
**Tokens**: unknown

The Maintainer's worry that 41 of 42 allowed is too lenient is mostly wrong: I sampled 21 allowed cases and 18 hold up. Three do not. The proposal under-counts by one test (`tests/test_gitattributes_install.py`), mis-explains one dead script, and leaves one fixture-seal pin unexamined. I would move 2 of the 41 to remove-or-replace and put 1 more on a watch list, which makes 3 of 42 non-allowed in total, counting the key-digest line.

**Foundations**

1. **Should this happen as framed?** Yes. A read-only sweep before any cut is right, given that most hits are protected.
2. **How does it fit the project?** It follows the new rule in `dev/rules/testing.md` > "Where promises live" and `templates/core/dev/rules/testing.md`: keep a hash only where code verifies that digest, and keep a byte check only for installed twins.
3. **Best alternative.** None better. The cheap safeguard is the one the proposal already offers: protected files go to a Security Review before a cut.
4. **What would show it wrong.** A stored hex literal or a stored copy of a shipped file in a test. I found one (finding 1).

**How I tested the leniency**

I read the flagged lines and their surrounding test, not only the grep hit, for 21 of the 41 allowed cases (both groups). For each I asked three things. Does shipped code verify this digest? Must these two files really stay identical? Would a check through the file's reader say the same? I did not run the scans, pytest or the graph. The scratch scan scripts are not committed, so I could not re-run them; I re-grepped the flagged files with my own patterns instead.

Twin or fresh-install-equals-source group (11 read):

| File and line | Verdict | Why |
|---|---|---|
| `contract/test_board_closeout_warning.py:113` | keep | `dev/tools/board.py` against its shipped `templates/skills/_lib/board.py`; the adopter runs the template. |
| `test_session_kernel.py:115` | keep | Same; its docstring says why. |
| `test_content_scan.py:170,184` | keep | Fresh install equals source. |
| `test_content_scan.py:652` | keep, soften | Hashes a file before and after a scan to prove no write. Not a pin; comparing `read_bytes()` would say the same with less machinery. Optional. |
| `test_scaffold.py:346,673,725` | keep | "Unchanged after install" checks on a project's own file. These are not shipped bytes. |
| `contract/test_stewardship_rules_ship.py:41` | keep | Installed `AGENTS.md` equals source with the project name filled in. |
| `integration/test_prune_tools.py:84,93,204` | keep | Twin, and no-write checks. |
| `test_reference_scripts.py:259,398-426` | keep | Installed and cached copies equal source. |
| `test_model_selection_stub.py:120,891` | keep | Checker twin; a filled mapping survives a second install. |
| `test_engine_copy_fallback_contained.py:116` | keep | The copy equals the canonical file. |
| `test_security_verification.py:989` | keep | Doctrine twin. |

Digest that code verifies or records group (10 read):

| File and line | Verdict | Why |
|---|---|---|
| `test_upgrade.py:126,273,349,529` | keep | The lockfile record equals the digest of the file on disk. The upgrade code writes it, and `verify_integrity` reads it. |
| `test_upgrade.py:481` | keep | `classify_verbatim` takes a digest; the test makes one from its own bytes. |
| `test_gitattributes_install.py:114` | keep | The lock row's digest of the installed file. |
| `test_onboarding_seed_roster.py:118-124` | keep | Lock `hash` and `base_hash` against the installed and cached files. |
| `test_skills_self_heal.py:154` and `test_skills_fanout.py:109` | keep | The receipt digest is written by the skills installer. |
| `test_security_stack.py:372` | keep | Writes the `git_read.py.sha256` sidecar that the verifier checks. It is fixture setup, not a pin. |
| `security/test_prose_tools.py:33` | keep | Digest of the real `git_read.py` is fed to the reader that verifies it. |
| `security/test_git_read.py:306` | keep | `selected.digest` is the digest the helper computes and checks. |
| `test_fork_advisory.py`, `test_verify_integrity.py`, `test_agreement_retired.py`, `test_next_session_local_note.py` | keep | `_sha` builds lock rows for the readers to verify. |
| `tests/security_manifest.py:532` and `:563` | keep | A stored digest of the policy rows. The reader at `:563` recomputes it and refuses a mismatch. It is repasted when the roster changes, but it is code-verified, which the rule allows. |

**Findings**

1. **`tests/test_gitattributes_install.py` pins a shipped file's exact bytes, and the proposal missed it. Move to replace (not protected).** The test keeps the whole `.gitattributes` template as an inline literal, `EXPECTED_TEMPLATE` (line 46), and asserts `content == EXPECTED_TEMPLATE` at line 105. That is the failure the rule names: every edit to `templates/core/gitattributes.txt`, a comment included, fails it, and the fix is to paste the new bytes. Its own guard reason (committed in `839e4302`) says it "compares every byte of the installed copy with an expected template". A reader-based check for the same promise already sits in the same file: `test_no_crlf_rule_matches_an_installed_path` (line 223) runs `git check-attr eol` on installed paths. Replace by deleting line 105 and keeping the `ATTRS.read_bytes()` comparison on the next line (installed equals source, an allowed twin). `EXPECTED_TEMPLATE` is also used for the CRLF case (line 120) and the stderr lines (134); derive both from `ATTRS` instead of a second copy. The proposal's own Method pass 2 should have flagged this; line 114 on the same file is on its allowed list, so the file was seen and the pin beside it was not.
2. **The stance replay script is dead for a different reason than stated.** The proposal says tests/replay_default_security_stance_mutants.py points at a fixture that "does not exist". The fixture does exist, at `tests/fixtures/default_security_stance_promise_mutants.json`; the script looks in bootstrap/tests/fixtures/, and no bootstrap/tests folder exists (`bootstrap/` holds only `scaffold.py`). The same stale path is in replay_ordinary_c2_mutants.py (`DATA`, line 31; fixture at ordinary_c2_promise_mutants.json), which the proposal leaves on its protected list as live. Both scripts also carry a stored digest of their own fixture (`DATA_SHA256` line 19; `FIXTURE_SHA256` line 32, `DESCRIPTION_SHA256` line 33), and only the script itself verifies it. So the two replay scripts pin a fixture file's bytes and the pin has never run since the path went stale. I would move the stance script to remove (nothing calls it, and the pin cannot be exercised). The c2 script is protected: do not cut it here. Say so, and give it either a Security Review or a path fix as its own item. Whichever way it goes, the claim "replay_ordinary_c2 ... checked in their own code" in the Results cannot stand, since the code that checks it cannot reach its file.
3. **Wrong cause is a count problem, not a verdict problem.** With findings 1 and 2, the proposal's headline "all but one are allowed" becomes "all but three". The Decision summary, the Proposal list and the Scope delta need that number, and the Signals-the-change-is-wrong test the proposal itself sets ("another test compares a stored digest of a shipped file that my patterns missed") has fired once already.
4. **The key-digest cut is right.** I read `tests/test_test_graph_port.py:2404-2417`. The line just above the final assertion (`result_keys(tree, ids, config) == keys` after `ast.dump` is patched to return `""`) is the real promise and stays. `_KEY_FIXTURE_DIGEST` carries a comment saying it was repasted when the key algorithm changed, which is the rule's failure. The file is not named by `tests/security_manifest.py`. Agreed as written; the implementer must still wait for the uncommitted edit to that file the proposal names.
5. **The "protected among the allowed" list is correct in kind but unchecked in count.** It says "counted by `grep -c`" but gives no counts. Not a blocker: none of the protected files I read pin more than a verified digest or a twin.

**Evidence limits**

I did not read the 20 remaining allowed cases (the rest of the twin list, `test_upgrade_*` variants, `test_portable_security_sweeps.py`, `test_skills_security.py`, the release-members contract). They are the same shape as the ones I sampled (a lock row or a receipt against the file on disk, or an installed copy against source). I did not run pytest or the graph. I did not check the Maintainer's "nearly all instances" wording against anything but this rule text.

**Answer to the question asked**

Leniency holds for 18 of 21 sampled cases and the twin and verified-digest groups hold on shape. Moves to remove-or-replace among the 41 allowed: **2** (`tests/test_gitattributes_install.py` line 105 and its `EXPECTED_TEMPLATE` copy, and tests/replay_default_security_stance_mutants.py). Watch list, not a move: replay_ordinary_c2_mutants.py (protected; stale path plus a self-checked fixture pin). Optional softening: `tests/test_content_scan.py:652`.

**Requested revisions (small)**

1. Add the gitattributes pin to "Remove or replace" with the replacement above; no Security Review (not protected).
2. Correct the stance-script side finding (path, not absence) and either list it as a removal or keep it a side finding; name the c2 script's stale path and pin as its own follow-up.
3. Update the count in the Decision summary, Proposal and Scope delta.

## Response -- Claude Sonnet 5.5 (Developer) -- 2026-12-02

The review at `8c3b9fe3` is right on all three requested revisions. I re-checked its facts before accepting: `tests/fixtures/default_security_stance_promise_mutants.json` and ordinary_c2_promise_mutants.json both exist, `bootstrap/` holds only `scaffold.py`, both replay scripts read bootstrap/tests/fixtures/... (stance script line 18, c2 script line 31), and `tests/test_gitattributes_install.py` keeps the template as `EXPECTED_TEMPLATE` (line 46) and asserts against it at line 105.

**Corrections to the Results above** (the header and Decision summary carry the current counts; the sections above stay as first written):

1. **Gitattributes pin, added to remove-or-replace (not protected).** Delete line 105 (`content == EXPECTED_TEMPLATE`) and keep the next comparison against `ATTRS.read_bytes()`, an allowed twin; derive the CRLF case (line 120) and the stderr lines (line 134) from `ATTRS` instead of a second copy. The reader-based check for the same promise already exists (`test_no_crlf_rule_matches_an_installed_path`, line 223). My pass 2 missed it because the comparison is against a bytes literal, not a hash-named value; pass 3 only flagged comparisons of `read_bytes()` itself, not a variable assigned from a literal.
2. **Stance replay script, corrected and moved to remove.** My side finding said the fixture does not exist. It does exist, under `tests/fixtures/`; the script looks in bootstrap/tests/fixtures/, which does not. Nothing calls the script, so its stored digest (`DATA_SHA256`) cannot have run since the path went stale. Remove the script (not in `tests/security_manifest.py`, not named by the two security documents). The sealed fixture stays; only the dead script goes.
3. **The c2 replay script is a named follow-up, not a cut here.** replay_ordinary_c2_mutants.py and its test test_replay_ordinary_c2_mutants.py are in the security manifest. It has the same stale path and the same kind of self-checked pin (`FIXTURE_SHA256`, `DESCRIPTION_SHA256`). My earlier statement that the code checks its digest in place was wrong, since that code cannot reach its file. Follow-up item: "fix or retire `replay_ordinary_c2_mutants.py`'s stale fixture path and fixture digest", reviewed through a Security Review before any edit; the Maintainer decides whether it enters v0.9.1.
4. **Counts.** Remove or replace: 3 (was 1). Allowed: the remaining flagged files, less the stance script and gitattributes test moved out. Protected and kept: unchanged, minus none; the c2 script is on the follow-up, not cut. Sample size: the reviewer read 21 allowed cases and 18 held; with findings 1 and 2 the headline is "all but three", not "all but one".
5. **Optional, left alone.** `tests/test_content_scan.py:652` hashes a file before and after a scan to show no write; it is not a pin, and I make no change.

**Scope delta**: preserved, enlarged by two. The proposal now cuts or replaces three tests instead of one and names one follow-up. No removed unit; **disposition**: the c2 item is `defer` to its own Security Review.

The Tier stays light: all three cuts are test-only and none is protected.

## Decision -- Maintainer (scribed by Claude Opus 5.5) -- 2026-12-02

**ACCEPTED.** Light tier, review usual (done). The three cuts proceed; the protected replay script replay_ordinary_c2_mutants.py becomes its own v0.9.1 row with a Security Review. Asked in the question dialog, the Maintainer chose "Accept; c2 script in v0.9.1 (Recommended)".

**Elapsed**: unknown. **Tokens**: unknown.

## Implementation closeout -- Claude Haiku 5.5 (Implementer) -- 2026-12-02

Role: Implementer, under the parent's temporary orders (no `intent.py stage`; claims taken on exact files).

**Outcome.** All three cuts landed, each in its own commit. Nothing else changed. replay_ordinary_c2_mutants.py (protected) is untouched.

**Commits (branch 0.9.1-dev)**

1. `efa22bc1`: removes `_KEY_FIXTURE_DIGEST` and its final `sha256` assertion from `test_keys_are_independent_of_the_python_version` in `tests/test_test_graph_port.py`. The `ast.dump` independence check stays. 5 deletions.
2. `09964c5c`: removes the inline `EXPECTED_TEMPLATE` literal from `tests/test_gitattributes_install.py`. The `content == EXPECTED_TEMPLATE` assertion goes; the installed-equals-source check stays; the CRLF case and the stderr lines now read `templates/core/gitattributes.txt`. The lock-row digest check stays (code verifies it). 2 insertions, 34 deletions.
3. `04126f4d`: deletes tests/replay_default_security_stance_mutants.py (dead: stale bootstrap path, no caller, no test collects it). 175 deletions.

**What I ran (conda_envs/cairn/bin/python, pytest):**
- `tests/test_gitattributes_install.py` (whole file) and `tests/test_test_graph_port.py::test_keys_are_independent_of_the_python_version`: 11 passed, 30.36 s, run after commit 1 and 2 edits and before commit 3.
- Grep of the repo for the stance script's name: only the archived plan and this proposal mention it.

**What I did not run.** No graph run. No other test file in `tests/test_test_graph_port.py` (the file has many tests; only the touched one ran). No lint beyond the test run. No Security Review, which the protected c2 script still needs.

**Process note.** The first commit auto-released my claim on all three files (intent.py said so). Commits 2 and 3 went through with a "staged path(s) with no active claim" warning. Their content is limited to the named files, so no harm to the repo, but the claim discipline slipped; I re-claimed the proposal file for this closeout.

**Follow-up still open (not done here).** replay_ordinary_c2_mutants.py and test_replay_ordinary_c2_mutants.py (protected): stale fixture path and self-checked digests. Needs its own Security Review as the Response says.

**Closing run (2026-12-02).** Recorded on the Mac graph: 121 test files, 120 green in the approved run plus the one fixed in b0b674902, so every ordinary test file is green at b0b674902; the eight release-only files and the Linux and Windows hosts run at certify.
