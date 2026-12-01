# Plan: retire the signed gate over Cairn's own test machinery

**Source proposal**: [dev/proposals/archive/2026-12-01-claude-retire-the-signed-test-gate.md](../proposals/archive/2026-12-01-claude-retire-the-signed-test-gate.md)
**Status**: implementing
**Plan review**: required(Internal); done `ed838504`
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
2. **`dev/tools/graph_release.py`**: the protected set becomes the tracked files whose tier is `security` (`roster.load_tiers`), the half of today's union that does not come from the manifest; drop the manifest read and its `ValueError`. Update its tests. Accepted loosening, stated: formerly frozen tests outside the security tier (for example `tests/test_upgrade.py`, `tests/test_scaffold.py`) may then carry accepted platform skips (`:244`, `:273`); the review question in item 5 and the cut list in item 6 are what catch a new skip.
3. **`dev/tools/consumer.py`**: drop the two fixtures from `_PROTECTED`; same in `dev/modules/consumer.md:33`; Safeguard 2 (`:22`) reads "pushes, signs, merges and tags"; update `tests/test_consumer.py`.
4. **Other readers**: remove the gate entries from `release/security_check.py` (`_CEREMONY_CLOSURE_PY`, the `targets.update` call at `:828` and its comment `:822-827`, the comment at `:196-206`), `tests/security_manifest.py` (`:44`, `:108-114`, `:155`), `tests/test_security_marker.py` (`:119`, `:147-149`), `tests/gauge.py`, `pyproject.toml` (security-tier patterns `:90-94`, tier comment `:84-85`, release-only groups `:228-258`), all four path entries in `dev/.cairn/claim-check-allow.json`, `dev/tools/prose_roots.txt` and the list at `tests/test_test_graph_port.py:1772`.
5. **Code review** (`dev/agent_collaboration.md` > the "Code review tries to falsify the change" paragraph, and the same paragraph in `templates/core/dev/agent_collaboration.md`): one sentence. The reviewer compares each changed test, skip, allowlist, limit and refusal with its old version, whatever the commit calls it, and answers "what could now pass that would have failed before, and is that intended?"
6. **Release cut** (`release/RELEASE_PROCESS.md`, before the tag is signed): with `T` the previous tag and `P` = `tests/ release/ install/ templates/ dev/tools/ pyproject.toml`, an agent runs, with the six paths written out (an unquoted variable is not split in zsh and prints nothing), `git diff --no-renames --name-status --diff-filter=AD "$T"..HEAD -- tests/ release/ install/ templates/ dev/tools/ pyproject.toml` and `git diff --no-renames --diff-filter=M -U0 "$T"..HEAD -- tests/ release/ install/ templates/ dev/tools/ pyproject.toml | grep -E '^\+\+\+ |^-[^-].*(assert|skip|xfail|ignore|allow)'` (the `+++` lines name each file), reads both for anything unusual, and reports to the Maintainer. Remove the re-anchor sentence (`:274`) and the roster-fixture clause (`:263`).
7. **Prose**: `SECURITY.md` lines 71 to 240 (before this change) keeps the release-signing key, its two publication channels and tag verification, and loses the gate ceremony text; `README.md:249`; "re-anchors" leaves `AGENTS.md:46`, `dev/agent_collaboration.md:259`, `templates/core/AGENTS.md:57` and `templates/core/dev/agent_collaboration.md:259`; the gate-manifest clause leaves `templates/skills/session-start/SKILL.md:380` (and its installed copy); `templates/core/dev/plans/_template.md:104`; `docs/methodology/dual-review.md:83-84` (including its runbook link), `plans.md:404`, `:468`; `install/SAFETY.md` Rule 13 is marked retired with one line; `install/DEPENDENCY_BUDGET.md:255`; `dev/rules/protected-surfaces.md` (including the runbook links at `:20` and `:42-44`), `certifying-runs.md`, `development-environment.md:116-125` (the key-away prompt stays for release-tag signing; the runbook link at `:124` goes), `planning-board.md`, `working-agreements.md`. Twins stay byte-identical; mergeable templates keep their slots.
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

## Plan review -- Claude Sonnet 5.5 (fresh plan Reviewer) -- 2026-12-01

Read-only review of commit 6852fcdf. I ran no tests. I searched the whole tracked tree (`git grep`) for every name on the delete list, test and fixture names included. I ran both cut-list commands against `v0.8.1`. Most of the work list holds. The findings below are what it misses or states unclearly.

**1. The plan does not say that the stricter skip rule goes with the manifest (design completeness).** `dev/tools/graph_release.py:244` and `:273` make `accepts_skip` refuse a source-authored skip in any `protected` file unless the skip is on the reviewed list. Today `protected` is the 196 `frozen_files` plus the 90 roster paths, unioned with the security tier (`:347-355`). After item 2 it is the security-tier test files alone. Every other formerly frozen test file (for example `tests/test_scaffold.py`, `tests/test_upgrade.py`, `tests/test_board_json_contract.py`) can then carry an accepted skip. That is a real loosening, and the proposal review asked the plan to say so plainly. Item 2 says only "the half of today's union that does not come from the manifest". Fix: add one sentence to item 2: "Formerly frozen files outside the security tier lose the refuse-unreviewed-skip rule; this is intended (Decision)." Also name what to delete besides the read at `:347-353`: the `gate`, `frozen` and `protected_roster` locals and the `ValueError`. `json` stays imported (used at `:227`, `:637`). The `_REVIEWED_ROUTINE_SKIPS` rows name only `tests/security/test_git_read.py` and `tests/test_portable_security_sweeps.py`, so nothing on that list points at a deleted file. The `protected` replacement test at `tests/test_test_graph_port.py:659` builds its own set and does not read the manifest, so it needs no change. I found no test that expects the "could not be verified" error text.

**2. The prose list misses three live documents (consistency).**
- `SECURITY.md` lines 71 to 240 (before this change): the "Release security checklist" through "Residuals" sections describe the ceremony: line 75 "(the re-anchor ceremony)", the key-channel section at `:136`, "The ceremony key is dedicated" at `:185`, and the ceremony notes at `:208-237`. Item 7 does not name this file. Its key-handling text may still apply to signing the release tag, so the plan must say what stays and what is cut. This is a doctrine edit for the Maintainer's reading; do not leave it to the implementer's guess.
- `README.md:249`: "Release and re-anchor machinery." Change to "Release machinery."
- `dev/agent_collaboration.md:259` says "re-anchoring" in the same sentence as the template copy at `templates/core/dev/agent_collaboration.md:259`. Item 7 lists only the template. Edit both and keep the twins identical.
- Also in `release/RELEASE_PROCESS.md:263`: "an edit to ... the roster fixture gives exit 10". The roster fixture is deleted, so reword the clause. Item 6 names only `:274` of this file.
- `dev/rules/development-environment.md:124` links `release/REANCHOR_RUNBOOK.md`, and `dev/rules/protected-surfaces.md:20` and `:42-44` and `docs/methodology/dual-review.md:84` link the two runbooks. Item 7 names these files but not these links. A link check will fail on any left behind.

**3. `release/security_check.py` needs more than the tuple (item 4).** Remove the tuple at `:762-771`, the `targets.update(_CEREMONY_CLOSURE_PY)` call at `:828`, and the explaining comment at `:822-827`. The comment at `:196-206` also names `_gate_preflight` and `_gate_reanchor` and should be reworded to stand alone (the proposal review asked for this). The plan's item 4 says only "remove the gate entries". The "kept honest by a test" comparison against `declared_authority_closure` lives in a deleted test file; I found no other reader (`git grep CEREMONY_CLOSURE`). Add the three places to item 4.

**4. The cut-list commands fail in zsh and give an unreadable second list (item 6).**
- Command 1 relies on the shell splitting `$P` into six paths. zsh does not split an unquoted variable. I ran the commands in zsh with the plan's `P="tests/ release/ ..."` and both printed nothing at exit 0. The Maintainer's shell is zsh on macOS, so an agent following the line could read "no changes" and sign. In bash both ran. Fix: write the six paths out literally, with `-- tests/ release/ install/ templates/ dev/tools/ pyproject.toml`, in both commands.
- Command 1 against `v0.8.1` gave 24 lines (a few added and deleted tools and tests), which is readable. Add `--no-renames` so a moved file shows as a delete and an add; today a rename is hidden.
- Command 2 gave 1,159 lines (about 90 KB), and 994 of them come from modified files, not deleted ones. Lines carry no file name, because `-U0` and the `grep` drop the headers. An agent cannot place a hit,. Fix: keep the file header lines, `... | grep -E '^(\+\+\+ |-[^-].*(assert|skip|xfail|ignore|allow))'`, and add `--diff-filter=M` so wholly deleted files are covered by command 1 instead. Tell the agent to group hits by file and to read only files where the removed lines outnumber the added ones. Add `allow` to the "what to read" note, because it matches "allowed" in many variable names. Without narrowing, the "reads both for anything unusual" step will be done in name only.
- The "Shown working" line says the commands "print a readable list". It should be the narrowed command's measured count on `v0.8.1`, not a claim.

**5. Review-sentence location exists (item 5).** The paragraph "Code review tries to falsify the change" is at `dev/agent_collaboration.md:88` and `templates/core/dev/agent_collaboration.md:113`, and the two paragraphs are byte-identical (I compared lines 88-99 against 113-124). No other file holds the paragraph (`git grep`).

**6. Smaller points.**
- Item 4's `pyproject.toml` entries: the security-tier patterns at `:90-94` (`test_gate_*`, `test_oracle*`, `test_reanchor*`, `test_repin*`, `test_ceremony_*`, `test_ast_attest`), three release-only groups at `:228-258`, and the tier comment at `:84-85` that says "Trust anchor, gate, ceremony". List them, because a pattern that matches nothing may fail a roster test; I did not check that.
- `tests/test_security_marker.py:119` and `tests/security_manifest.py:44`, `:108-114` and `:155` list `test_ast_attest.py` in `_REVIEWED_MEMBERS` and an exemption. Both must change in the same commit as the delete.
- `tests/test_lockfile_provenance.py:29` has a docstring that says `test_upgrade.py` "is in the gate manifest's pinned `frozen_files`". It is only a comment. A one-line edit is optional.
- `dev/modules/consumer.md:33` and `dev/tools/consumer.py:35-38` are named correctly. `tests/test_consumer.py:58` and `:114` write a fake `gate_manifest.json` into a scratch repo; those lines go with the `_PROTECTED` change.
- `dev/.cairn/claim-check-allow.json` has entries at `:12-15`, `:91`, `:96`, `:115-117` that name deleted paths. Remove all four, not only the first.
- No import of any deleted module exists outside the delete list, the files named in item 4 and `release/repin.py` itself. I searched `tests/`, `dev/tools/`, `release/`, `install/`, `templates/`, `pyproject.toml`, `.github/` and `bootstrap/`. There is no hook configuration and no `tests/conftest.py` reference.
- `dev/release/portable_security_policy.json:6` and `:27` name the old `gate_manifest.json` path in history fingerprints. These are history-based and stay, as the plan says.

Not checked: the test graph's selection after the change, whether a roster test rejects a tier pattern that matches no file, and the SECURITY.md key-channel passages' relevance to release-tag signing.
