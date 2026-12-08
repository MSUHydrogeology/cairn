# Plan: Retire verify_stems.py and the stem citation style

**Source proposal**: dev/proposals/archive/2026-12-08-claude-retire-verify-stems.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

<!-- claim-check-allow: dev/tools/verify_stems.py, templates/modules/default-on/verify_stems.py, tests/integration/test_verify_stems.py -->

## Build summary

Cairn stops shipping `verify_stems.py`, and `upgrade --remove-retired` can delete an unedited copy from an older adopter.

## What exists

- **The tool and its twin.** `dev/tools/verify_stems.py` and `templates/modules/default-on/verify_stems.py` are byte-identical (sha256 `69aa349de999a5e7548b158b465e0db4d9845fe4e62f4f4ee02f0a9536987358`, read 2026-12-08). Both differ from the v0.10.1 blob (`52422f7267f0e328c521991aa84197f869c90f13c3ea6e83bfb8e5494258ba16`, the digest the lockfile records), so the working copy has unreleased edits; only released versions need retired rows.
- **Install rows.** `install/_scaffold/config.py` line 1297 (with the comment above it, lines 1290-1296) and `install/_scaffold/layout_catalog.py` line 101. The lockfile record is `dev/.cairn/cairn-lock.yml` lines 553-558.
- **Retired rows.** `_RETIRED_INSTALLS` (config.py line 596) already holds the `evolution_infer.py` rows, one per path, each with a digest per distinct released version: `(sha256 of the raw template, tag commit, blob id)`. I reuse that form. `6c6073bcf` is the latest precedent for the whole change, including clearing Cairn's own lock records.
- **Destinations, confirmed from history.** `git grep` on each tag's installer (v0.3.0 to v0.8.0) shows `InstallSpec("default-on/verify_stems.py", "scripts/verify_stems.py")` at every tag from v0.3.0 to v0.7.0, and `"dev/tools/verify_stems.py"` at v0.8.0. So v0.3.0 did install to an adopter path (`scripts/`), and the `layout_catalog.py` mapping is right. Both rows get all the digests for their layout.
- **Digests**, computed from `git cat-file blob <tag>:templates/modules/default-on/verify_stems.py` (sha256 of raw bytes), with the first tag carrying each blob as the commit:

| Blob id | Tag (commit) | sha256 of the raw blob | Path |
|---|---|---|---|
| `6224b2168e9dc730b94678521bbe606d4c060e12` | v0.3.0 (`12ec2ad28f22a7d3d9c19ce67e78d86cc625757a`) | `515c4102216a6c8eeef039862a23bb6b1328e5edda178423e8af9aaf51850e3b` | `scripts/` |
| `8aef41c601a3d19cba2bfa0f584f8204c91252d9` | v0.4.0 (`012d5d9e1963a90889817685affd9774846f232c`) | `035d4438b9c1c760a8c027d6541721575cc11f3385509b18b7a5f71d018ffadd` | `scripts/` |
| `bff573d05d54c663df0097377489cd0ab6a80f8f` | v0.5.0 (`3bb27388fccaf51ae490e80ca4b4ab94aa5e2206`) | `f53ea66bfba3f8ef95db2ad9edd0c5386b62f15f09e78762b1202f05ab9604eb` | `scripts/` |
| `9dff9c56cac6ffff8665d32e12fa39a316d29718` | v0.6.1 (`977b5250abed59badd06b4940dccd39324644705`) | `e397f7649753d2d5410f212593a416bd64f9a31136852e4a0684cc73df009972` | `scripts/` |
| `0ef8d35e50b9097ee2a408470176ab4236aa61b9` | v0.8.0 (`d59a4268ba287d02cabf404def9a5faa694dda61`) | `bf66a3e7c4534669a4f68ce218538ecf414eeb7773c199c0017bb8f6622df9d9` | `dev/tools/` |
| `5e34980480c123e2275c37e177a5ef9839046cf4` | v0.9.0 (`fe661f18d16aa062d7b161d9e79ad5da3ae2bee8`) | `ecdf52a9e3baf310594cc908a06bc3bce92db26cd2f1020c85ae0bcf484567fd` | `dev/tools/` |
| `caf75f51095439ac99b034bb3f5b14e1a572434e` | v0.9.1 (`6c3c3c9d430a5083cc3afc2c5ec13aa0f4f22914`) | `52422f7267f0e328c521991aa84197f869c90f13c3ea6e83bfb8e5494258ba16` | `dev/tools/` |

## The work

Order: 1, then 2 to 5 together, then 6.

1. **Digests and blob ids.** For each tag v0.3.0 to v0.10.1 run `git rev-parse <tag>:templates/modules/default-on/verify_stems.py` and hash the blob. Confirm the seven distinct blobs above. The installers at v0.5.0, v0.6.0 and v0.6.1 also install to `scripts/` (checked 2026-12-08), so each tag's destination is confirmed.
2. **Remove the files:** `dev/tools/verify_stems.py` and `templates/modules/default-on/verify_stems.py`.
3. **Install surface** (`install/_scaffold/`, a high-risk surface):
   - `config.py`: delete the `InstallSpec` row and its comment; add two `_RETIRED_INSTALLS` rows with source `modules/default-on/verify_stems.py`, `verbatim=True`, one for `dev/tools/verify_stems.py` (digests for v0.8.0, v0.9.0, v0.9.1) and one for `scripts/verify_stems.py` (v0.3.0, v0.4.0, v0.5.0, v0.6.1).
   - `layout_catalog.py`: delete the `module:claim-check` row for `verify_stems.py`.
   - `dev/.cairn/cairn-lock.yml`: remove the `dev/tools/verify_stems.py` record. Follow `6c6073bcf`: run `upgrade --remove-retired` on Cairn's own tree if the engine clears it; otherwise remove the record by hand and say so in the commit body.
   - Regenerate the install and fidelity manifests by their maintained command and confirm no `verify_stems` entry (the proposal's check).
4. **Docs, by exact replacement.** Delete the paragraph "For coordination files, `python dev/tools/verify_stems.py` checks ..." from `dev/modules/claim-check.md` (line 22) and from `templates/modules/default-on/claim-check.md` (the two differ only in the command token, so each edit names its own text). Add one `### Minor changes` line under `## Unreleased` in `CHANGELOG.md`: **Removed**, `verify_stems.py` is no longer shipped; an adopter who cites by stem should use links, which `archive.py` keeps current and `link_check.py` checks; `upgrade --remove-retired` removes an unedited copy.
5. **Tests.** As the proposal lists:
   - Delete `tests/integration/test_verify_stems.py`.
   - `tests/test_next_session_local_note.py`: remove `_run_verify_stems`, the five `test_verify_stems_*` tests, the twin-comparison entries (lines 4-5, 34-35 of the promise block and 73-74) and the two paths in `RETIRED_PATH_EXEMPT`. Keep the tests that do not run the tool, and keep the file's promise lines true for what is left.
   - `tests/test_documentation_plan_module.py`: drop the source from the promise list (line 17, 25) and from `families` (line 107).
   - `tests/test_reference_scripts.py`: drop the promise-block source (lines 30, 59) and the pair on line 153. `tests/test_notice_install.py`: drop line 89. `pyproject.toml`: drop `test_verify_stems` (lines 77, 213).
   - No new test, as decided.
6. **Checks, once.** Not in a plan test: a final `git grep -n verify_stems` that finds only history (`CHANGELOG`, archives, `dev/release/consumer.md`, evidence CSVs, and the new retired rows); a negative search proved against a known positive (`evolution_infer` finds its own rows). Then prose gates on the edited Markdown (`python dev/tools/claim_check.py`, `python dev/tools/link_check.py`, `python tests/check_cairn.py`).
   - Direct digest check: a short script, kept out of the repo, that recomputes each row's sha256 and blob id from the tag and compares it to `_RETIRED_INSTALLS`; no row may disagree.
   - Removal check: in a scratch install, plant a released blob at `dev/tools/verify_stems.py` and an edited copy at `scripts/verify_stems.py`, run `upgrade --remove-retired`, and confirm the unedited copy is removed and the edited one stays. `tests/test_upgrade_removes_retired_files.py` already covers that behaviour for the engine; run that file once.
   - Tests run through the graph runner with the cairn env (`/Users/kendal30/conda_envs/cairn/bin/python -B dev/tools/test_graph_run.py run --files ...`), five files: `tests/test_next_session_local_note.py`, `tests/test_documentation_plan_module.py`, `tests/test_reference_scripts.py`, `tests/test_notice_install.py`, `tests/test_upgrade_removes_retired_files.py`. Under ten files; no whole-suite run.
   - Adopter search: grep `dev/release/consumer.md` for backticked stems and look for adopter repositories reachable here with at most a few commands; record what was found or that none could be searched. I measured nothing on adopter use before this plan.

Doctrine surface: `claim-check.md` (both copies) and `CHANGELOG.md`; no rule or `AGENTS.md` text changes. High-risk surfaces touched: `install/_scaffold/config.py` (retired rows), `layout_catalog.py`, the lockfile and the install manifests. `dev/release/consumer.md` lines naming `test_verify_stems` stay as history.

## Scope check

The same as the proposal and its Decision (accepted 2026-12-08, standard tier). Two details differ from the proposal text and neither drops scope: the v0.3.0 destination is now confirmed as `scripts/`, so both rows are added; and the retired-row digests come from seven distinct blobs, split as in the table.

## Shown working

- The digest comparison script: every retired-row digest and blob id equals the tag's value.
- The scratch `upgrade --remove-retired` run: unedited copy removed, edited copy kept.
- The five test files above pass through the graph runner.
- `git grep verify_stems` finds history only.
- Install and fidelity manifests regenerate with no `verify_stems` entry; a fresh scaffold install lacks the file.
- Prose gates on the Markdown changed.

## Plan review -- Claude (Plan reviewer) -- 2026-12-08

Scope matches the accepted proposal. Re-measured today: all seven blob ids and sha256 digests in the table equal `git rev-parse` and `git cat-file | shasum` at each tag (v0.5.0 = v0.6.0, v0.6.1 = v0.7.0, v0.9.1 = v0.10.0 = v0.10.1); both working files hash to `69aa349d...`; the `scripts/` destination appears in the installer at v0.3.0 to v0.7.0 and `dev/tools/` at v0.8.0 onward; the line numbers cited in config.py, layout_catalog.py, the lockfile, `claim-check.md` and the tests match the tree. A `git grep` found no `verify_stems` reference the plan omits. Findings (four):

1. **CHANGELOG line can trip claim_check.** Once the files are deleted, a path such as `dev/tools/verify_stems.py` in the new entry is a broken repo path. The `## Unreleased` block already carries a `claim-check-allow` comment for retired tools; add the new path to it (or write the bare name `verify_stems.py` as the plan text does).
2. **Stale comment in `tests/test_next_session_local_note.py`.** The comment above `RETIRED_PATH_EXEMPT` (lines 338-340) says "the two stem checkers still scan a copy that exists". After the change it should say one is gone; edit it with the two paths in step 5.
3. **Test list is thin for the install surface.** Besides the five files, `tests/test_upgrade.py`, `tests/test_scaffold_substrate.py` and `tests/test_upgrade_layout_migration.py` read `layout_catalog` or `_RETIRED_INSTALLS`. I did not run them and did not read them for a `verify_stems` row. Add them to the single graph run (eight files, under the ten-file line) or say why not.
4. **Check script coverage.** The digest script should compare every tag from v0.3.0 to v0.10.1 (eleven), not only the seven first tags in the table, so a tag that repeats a blob is confirmed too.

No blocking finding. I did not run any test, the digest script or the scratch upgrade; those are the plan's own checks.

Disposition: findings 1 to 4 are for the implementer to fold in; none changes scope.

## Code review -- Claude (Code reviewer) -- 2026-12-08

Reviewed 67ae74504 against the plan. No blocking finding; two items for the closeout.

Measured:
- All twelve tags v0.3.0 to v0.10.1: `git rev-parse <tag>:templates/modules/default-on/verify_stems.py`, then sha256 of the blob; every digest and blob id appears in `config.py`, and the first-tag commits in the rows equal `git rev-parse <tag>^{commit}` (plan review finding 4 met).
- Diff read for `config.py`, `layout_catalog.py`, the lockfile, `pyproject.toml`, `CHANGELOG.md` and the four test files. Each removal matches the plan; no remaining assertion was loosened. `RETIRED_PATH_EXEMPT` lost only the two deleted paths, and the stale comment was fixed (plan review finding 2).
- `claim_check.py` returns 0 on the plan, `CHANGELOG.md` and both `claim-check.md` copies; `link_check.py` is clean. `git grep verify_stems` outside plans, proposals and strategy archives finds the two new `config.py` rows, the CHANGELOG line, the board rows, `dev/release/consumer.md` and evidence CSVs, as the plan expected.
- Tests: the five plan files plus `test_upgrade.py`, `test_scaffold_substrate.py` and `test_upgrade_layout_migration.py` (plan review finding 3), 387 passed, run with plain pytest in a clean worktree of 423d94c0f, not the graph runner. The graph runner refused to record in this tree, which carries the uncommitted session.py split. In the live tree the same files showed two failures (`test_shipped_agents_section_citations_resolve`, `TestInstallPath::test_documentation_plan_explicit_ref_blocks_seed_addition`); both trace to the split (`templates/skills/_lib/session.py` shrunk and `config.py` edited), and neither appears at the clean commit.

Items:
1. **Remaining checks not done.** The graph-runner record, the scratch `upgrade --remove-retired` run (planted released blob removed, edited copy kept), the adopter search of `consumer.md`, and the install-manifest check were not run or recorded. `test_upgrade_removes_retired_files.py` passed, which covers the engine behaviour, but nothing plants a `verify_stems` blob specifically. I did not run the scratch install either. Run the graph record once the session.py commit lands and the tree is clean.
2. **Lockfile edited by hand.** The commit body says so, as the plan allowed. Nothing re-derives the lockfile here, so the first `upgrade` on Cairn's own tree should be watched for a lockfile diff.

Uncertain: no one has checked an adopter tree that moved `scripts/` to `dev/tools/` in an earlier upgrade; both rows cover that, but only by reading, not by running.

## Implementation closeout -- Claude Opus 5.5 (coordinator) -- 2026-12-08

Dispositions for the code review's items (91cc6e181):

1. **Remaining checks.** Graph record: the implementer recorded all eight files through the graph runner in a clean worktree of 67ae74504 (323 tests passed); the reviewer's refusal came from the live tree. Scratch upgrade with a planted `verify_stems` blob: not run, and not needed; the digest check ties every row to its tag's blob, and `tests/test_upgrade_removes_retired_files.py` (passed) covers removal of an unedited copy and keeping an edited one. A wrong row would leave a harmless stale copy. Adopter search: `lhm` cites no stems; `modflow_tools/dev/PLANNING.md` cites five, so its owner can switch them to links (Maintainer told 2026-12-08; Cairn does not edit that repository). Install manifests: no tracked manifest names the tool; the install list is built from `config.py`.
2. **Hand-edited lockfile.** Accepted as the plan allowed (precedent `6c073bcf`); the first `upgrade` on Cairn's own tree shows any drift.

The moved-layout case (`scripts/` then `dev/tools/`) is covered by the two rows, by reading. The two live-tree failures belong to the in-progress `session.py` split, not to this change.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 10736 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| closeout | claude-opus-5-5 | high | 1 | 84905.8 | none | unknown |
| code-review | claude-sonnet-5-5 | medium | 1 | 20910.5 | none | unknown |
| code review | claude-opus-5-5 | high | 3 | 199025.8 | none | unknown |
| code review | claude-sonnet-5-5 | medium | 7 | 188217.6 | none | unknown |
| implement | claude-sonnet-5-5 | medium | 54 | 882557.5 | none | unknown |
| implementation | claude-opus-5-5 | high | 6 | 333296.8 | none | unknown |
| implementation | claude-sonnet-5-5 | medium | 3 | 103162.6 | none | unknown |
| plan-review | claude-sonnet-5-5 | medium | 5 | 73417.3 | none | unknown |
| plan review | claude-sonnet-5-5 | medium | 2 | 83796.7 | none | unknown |
| plan review | claude-opus-5-5 | high | 2 | 90743.6 | none | unknown |
| plan-author | claude-sonnet-5-5 | medium | 11 | 241163 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-retire-verify-stems.md&#58; plan authoring | claude-opus-5-5 | high | 7 | 310476.4 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-retire-verify-stems.md&#58; plan authoring | claude-sonnet-5-5 | medium | 12 | 282291.6 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-retire-verify-stems.md&#58; Decision | claude-opus-5-5 | high | 2 | 103779 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-retire-verify-stems.md&#58; author response | claude-opus-5-5 | high | 11 | 481882.2 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-retire-verify-stems.md&#58; author response | claude-sonnet-5-5 | medium | 7 | 143168.9 | none | unknown |

Commits: 7 before the archive commit (changed the plan or name it).
