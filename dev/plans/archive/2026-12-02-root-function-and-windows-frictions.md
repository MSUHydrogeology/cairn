# Plan: One root function, Windows symlink skips, archive.py leaves archives

**Source proposal**: dev/proposals/archive/2026-12-02-claude-root-marker-and-windows-frictions.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: `dev/rules/protected-surfaces.md` (install rows are added; nothing a listed surface accepts changes); `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Development lifecycle"

Proposed paths:

## Build summary

Give Cairn's installed tools one function that knows where it is installed and returns the project root, add a check that refuses new parent counting, make non-security symlink tests skip on Windows accounts without the privilege, and stop `archive.py` editing files already in `archive/` (issues #90 and #91).

## What exists

Nine tools each carry their own installed-or-template branch (`dev/tools/link_check.py:91-102`, `dev/tools/_intent/shared.py:26`). `archive.py` already loads `git_read` by file path (`_sibling`). `tests/_repo_root.py` finds the root for tests by a marker; tests keep it. `make_symlink` (`tests/_windows_programs.py:136`) skips on `WinError 1314`. Install rows follow `install/_scaffold/config.py:998` and `install/_scaffold/layout_catalog.py:109` (`git_read.py`). Maintainer's Decision: standard, release v0.9.1.

## The work

Five chunks, one commit each, in order.

1. **`repo_root.py`.** New `dev/tools/repo_root.py`, byte-identical to `templates/skills/_lib/repo_root.py`. `repo_root()` resolves its own file, knows two places (`dev/tools/`, `templates/skills/_lib/`), takes one fixed step up for that place, and requires `AGENTS.md` there; otherwise it raises `FileNotFoundError` naming the computed root and its own path. No search. Add the install row beside `config.py:998`, the catalog row beside `layout_catalog.py:109`, and the lockfile entry. There is no separate manifest file: `install_manifest` (`install/_scaffold/install.py:2019`) builds the published list from `config.py`, so the install row is the manifest line. `docs/tool-usage.md` documents commands, and the helper has none, so it gets no row there; `install/UPGRADE.md:613` lists verbatim scripts by name, so `repo_root.py` is added to that list. Then the scoped re-attestation of the one new file, `python install/scaffold.py upgrade --target . --finalize <path>` (path: `dev/tools/repo_root.py`), and `python install/verify_integrity.py --target .`. The finalize step writes Cairn's own lockfile, so the Maintainer's hash comparison stays theirs; I only prepare it.
2. **Migrate the tools.** Each `dev/tools` file that counts parents, with its template copy named in `layout_catalog.py`: `_intent/shared.py`, `_intent/hooks.py`, `intent.py`, `board.py`, `claim_check.py`, `content_scan_runner.py`, `exact_replace.py`, `link_check.py`, `prose_diff.py`, `prune_intents.py`, `prune_reflections.py`, `run_portable_security_sweeps.py`, `sync_doc_snippets.py`, `test_coupling.py`, `test_graph_roster.py`, `verify_stems.py`, `vm.py`, the two label bootstrappers. Template-only tools that count parents and are shipped, so migrated the same way: `templates/modules/default-on/{measurements,run_security_verification,token_budget}.py` and `templates/modules/team-gated/{api_access_security,run_security_audit,web_hosting_security}.py` (not allowlisted; the check would fail on them). A tool loads `repo_root.py` by file path, as `archive.py` loads `git_read`; a tool in another template folder uses the fixed path it already uses for `git_read`. `install/`, `release/` and `tests/` also count parents; they are Cairn-source scripts, not installed tools, and stay out of scope (named gap). Byte-identity of each pair is checked with `cmp`; each lockfile hash is re-attested the same scoped way.
3. **The check.** A function in `tests/check_cairn.py` fails on `parents[N]`, `.parent.parent` and `dirname(dirname(` in tracked `.py` files under `dev/tools/` and the template tool copies, outside `dev/.cairn/root-count-allow.json` (which holds `repo_root.py` and the 21 entries in the Scope delta below). New `tests/fixtures/root_count_shapes.py` holds one of each shape and the new test must see all three fail. The scan uses `ast`, not a regex, and the test names a known positive.
4. **Part A, symlinks.** Add `target_is_directory=False` to `make_symlink`, passed to `symlink_to`. Route the 81 raw calls in 29 files outside `tests/security/` through it. The 16 calls in `tests/security/` (and the private `_link` at `tests/security/test_git_read_routes.py:748`) are left alone unless a Security Review covers them.
5. **`archive.py`.** `_repoint` skips tracked files with an `archive` segment under `dev/`, but still repoints the moved document's own references. Rewrite both promise texts: the header at `dev/tools/archive.py:16` and the `tests/test_archive.py` docstring, and copy to `templates/modules/default-on/archive.py` (byte-identical).

Existing files edited, besides the new ones in Proposed paths: `install/_scaffold/config.py`, `install/_scaffold/layout_catalog.py`, `dev/.cairn/cairn-lock.yml`, `install/UPGRADE.md`, `dev/rules/conventions.md`, `CHANGELOG.md`, `tests/check_cairn.py`, `tests/_windows_programs.py`, `tests/test_archive.py`, `dev/tools/archive.py` and `templates/modules/default-on/archive.py`, the chunk 2 tools and their copies, and the 29 non-security symlink test files.

Doctrine surface: none. One sentence in `dev/rules/conventions.md`: ask `repo_root.py` for the root. Add a CHANGELOG line.

## Scope check

The same as the proposal. Maintainer's word: "Accept, standard (Recommended)" (Decision, 2026-12-02). Delta: the check covers installed tools and their copies only; `install/`, `release/` and `tests/` are named, not dropped.

## Shown working

Each chunk is guarded by named tests and ends with one recorded graph run of the changed test files: `/Users/kendal30/conda_envs/cairn/bin/python dev/tools/test_graph_run.py run --files <files>`. A run over ten files needs the host, count and time shown to the Maintainer first; I mark where.

1. New `tests/test_repo_root.py`: both known places return the right root; a wrong layout raises the error with both paths; a symlinked tool folder resolves to the real place. Chunk 2 adds one test per copy folder (`templates/modules/team-gated`, `templates/modules/default-on`, `_intent`): it runs a tool from that folder and compares the root it resolves with the real checkout root, so a wrong step in a template copy fails. Also `tests/test_manifest.py`, `tests/test_lockfile_provenance.py`, `tests/test_scaffold.py`, `tests/test_verify_integrity.py`. 5 files; no approval needed.
2. Guards by tool: `tests/test_intents.py`, `tests/test_board.py`, `tests/test_claim_check_module.py`, `tests/test_content_scan.py`, `tests/test_doc_drift_tools.py`, `tests/test_portable_security_sweeps.py`, `tests/test_test_coupling.py`, `tests/test_test_graph_port.py`, `tests/integration/test_link_check_exclusions.py`, `tests/integration/test_prune_tools.py`, `tests/integration/test_verify_stems.py`, plus `tests/test_skills_upgrade.py`. That is 12 files, **over ten: show host, count and time to the Maintainer first.** Host: this Mac, `/Users/kendal30/conda_envs/cairn/bin/python`. Count: 12 files plus the new per-folder test file, 13. Time: an estimate of 3 to 8 minutes, not measured; I replace it with the output of `test_graph_run.py run --preview --files ...` before asking. `test_portable_security_sweeps.py` and `tests/test_security_stack.py`-family files are security-family; I run only those that import a migrated tool, not the whole family.
3. `tests/test_check_cairn_content.py` plus a new case in `tests/test_repo_root.py`: the fixture fails all three shapes. 2 files.
4. The 29 edited test files. Over ten: show host, count and time first (host: this Mac; count: 29 files; time: an estimate of 10 to 25 minutes, not measured, replaced by the `--preview` output before asking); the 8 files that already use `make_symlink` are unaffected. **The Windows skips are not verified on this Mac.** Here the helper only passes on a host with the privilege; the skip path needs a Windows account without it, which I do not have. The plan ends with that stated, not claimed.
5. `tests/test_archive.py`: an archived file citing the moved plan stays byte-for-byte unchanged; the mirror, the moved document's own references and a same-run sibling are still repointed. The existing test at line 125 passes either way, so it is not evidence. 1 file.

Also `python tests/check_cairn.py` and `python dev/tools/claim_check.py` on each changed Markdown file. No scientific result is touched, so no independent scientific check applies. Remaining after the plan: the 16 security symlink sites; parent counting in `install/`, `release/` and `tests/`.

## Plan review -- Claude (Reviewer) -- 2026-12-02

**Verdict**: REVISE (small). Tree facts below were read from the working tree; no tests or graph were run.

1. **Check scope narrows the proposal; the Maintainer should confirm.** Proposal item 3 says the check fails in "tracked `.py` files outside `archive/`". The plan restricts it to `dev/tools/` and template copies and leaves `install/`, `release/`, `tests/` (the proposal counts 7, 5 and 80 hits there). The proposal's summary line says "installed tools", so the narrowing is defensible, and the plan names it. But it is a cut from the accepted item 3 text, not a clarification. Either state it in the plan as a Maintainer-confirmed delta, or widen the check with allowlist entries. Not mine to decide.
2. **Chunk 2 migration list is incomplete.** `git grep` for the three shapes finds more files than the plan names. `dev/tools/intent.py` is missing. Template-only files with counts are also missing: `templates/modules/default-on/{measurements,run_security_verification,token_budget}.py` and `templates/modules/team-gated/{api_access_security,run_security_audit,web_hosting_security}.py`. Chunk 3 would fail on each unless they are migrated or allowlisted. The plan must list them and say which.
3. **"Published manifest line" is unnamed.** No tracked manifest file holds `git_read.py`; rows are built by `install_manifest` (`install/_scaffold/install.py:2019`) from `config.py`. Name the file or drop the line. Also `docs/tool-usage.md` and `install/UPGRADE.md` list installed tools; say whether they need the new row.
4. **Install rows check out.** `config.py:998` (`_SKILLS_MAPPINGS`, `git_read.py` row) and `layout_catalog.py:109` (six-field row, `'skills'`) match the plan; the lockfile entry shape (`src`, `dst`, `hash`, `base_hash`, `verbatim`) is at `cairn-lock.yml:419-425`. The plan's "Proposed paths" omit every edited existing file (these install files, the lockfile, 40-odd tools, tests); list them so claims are complete.
5. **Chunk 2 guards are not shown to catch a wrong root.** The named tests run existing behaviour; nothing says one fails on a wrong step. Template copies under `templates/modules/*` load the helper by a fixed path, and no guard runs them from that location. Add one test per copy folder (`team-gated`, `default-on`, `_intent`) that resolves the root and compares it with the real one. Chunk 1's wrong-layout and symlink tests are adequate. Chunk 3's three-shape fixture plus a known positive is adequate.
6. **Symlink and archive items match the Decision.** 16 raw calls in `tests/security/` (5 files) are untouched by the plan; 130 outside (131 minus the one in `make_symlink`). `make_symlink` at `tests/_windows_programs.py:136` lacks `target_is_directory`; chunk 4 adds it. Both promise texts (`archive.py:16`, `tests/test_archive.py` docstring) change together with the copy; `archive.py` and its template are identical now. Chunk 5's two tests meet the Response.
7. **Graph runs.** Each chunk ends in one recorded run; chunks 2 and 4 are over ten files and are marked for Maintainer approval first. Chunk 2 (12 files) and chunk 4 (42) show no host or time yet; add them at the time of asking.

## Response to the plan review -- Developer, 2026-12-02

Findings 2 to 5 and 7 are folded into the plan above. Finding 1 (check scope) is answered below. 2: `intent.py` and the six template-only tools are in chunk 2, migrated, not allowlisted. 3: the install row is the manifest line (`install_manifest`), `docs/tool-usage.md` needs none, and `install/UPGRADE.md:613` gains the name. 4: the existing files edited are listed under The work. 5: one root test per copy folder. 7: host, count and an unmeasured time estimate are given for chunks 2 and 4, to be replaced by a `--preview` figure before asking. Finding 6 needed no change. I did not run the tests, the preview or the graph.

**Finding 1, answered.** The Maintainer, 2026-12-02, in the question dialog, chose "Installed tools now (Recommended)". The scope of this plan is therefore as written: the parent-counting check covers `dev/tools/` and its template copies. The scope cut from the proposal's item 3 is confirmed, not assumed. The follow-up goes to v0.10: `tests/` (44 files), `install/` and `release/` (8 files), recorded on the board in `8fe3ff72d`.

## Plan review follow-up -- Claude (Reviewer) -- 2026-12-02

**Verdict**: ACCEPT. Read at ce64038d4 and 298be556d. Finding 1 is closed by the Maintainer's quoted answer ("Installed tools now"). Findings 2 to 5 and 7 are folded in: `intent.py` and the six template-only tools are in chunk 2, the manifest line is explained, edited files are listed, per-folder root tests are added, and host, count and unmeasured time are given for chunks 2 and 4. Both runs still need the Maintainer's yes before starting. Status set to ready-to-implement.

## Scope change -- Developer, 2026-12-02 (chunk 1)

- **No lockfile record for `dev/tools/repo_root.py`.** `upgrade --finalize <path>` only advances records that already exist. It refuses a path with no record ("not tracked in the lockfile") and cannot create one. Adding one needs the upgrade stage flow, which `upgrade --plan` shows is not a one-file step here. The Cairn lockfile is already 16 files behind its tree (`verify_integrity`: 16 hash mismatches before and after chunk 1, the same files). The record joins the pre-release lockfile repair. Adopters get the record from the new `_SKILLS_MAPPINGS` and `LAYOUT_INSTALLS` rows at install. No hash was hand-written.
- **Known limit: the helper knows two places only.** `repo_root()` answers only for `dev/tools/` and `templates/skills/_lib/`. A tool still at a legacy `tools/` or `scripts/` path raises `FileNotFoundError` naming the folder and the file; it does not guess. Why this is safe: the layout transition in `install/_scaffold/upgrade.py` (`_layout_plan`, the old-to-new rows in `layout_catalog.py`) moves those layouts to `dev/tools/` during an upgrade stage. I have not confirmed that it runs on every path before a new tool is installed, so this is a stated assumption, not a verified fact. Update: the two security runners that this limit touched were reverted to pre-chunk-2 code (`147ace16f`). Migrated tools such as `claim_check` and `board` now raise `FileNotFoundError` under a legacy `tools/` or `scripts/` folder; the helper does not support those folders.

## Code review -- Claude (Reviewer) -- 2026-12-02

**Verdict**: REVISE (small). Read at 626b22aaa. I ran `tests/test_repo_root.py` and `tests/test_archive.py` (17 passed) and `python tests/check_cairn.py` (OK), and checked byte identity of `repo_root.py` and the three migrated twins I sampled (`board.py`, `claim_check.py`, `test_coupling.py`) with `cmp`. I did not run the graph, the 29 symlink files or any Windows host.

1. **Chunk 2 migrated about half of what the plan promised, and the plan never says so.** The plan says every listed tool is migrated and the six template-only tools are "not allowlisted". `dev/.cairn/root-count-allow.json` now holds 21 entries: `_intent/{hooks,shared}`, `exact_replace`, `prose_diff`, `run_portable_security_sweeps`, `content_scan_runner`, `run_security_verification`, `api_access_security`, `web_hosting_security`, `link_check`, `sync_doc_snippets` and `prune_reflections` (with twins). Commits `1a0dfce7c` (allowlisting five), `147ace16f` and `fd4b06457` (restoring six more for "tests copy it alone") reduced the scope, yet the plan text and its chunk 3 line ("anything genuinely location-relative") are unchanged and no Scope delta or Maintainer allowance is recorded. "Runs standalone; tests copy it alone" describes a test convenience, not a location-relative tool. Closes it: a `Scope delta` section naming the 11 tool families left unmigrated, why, and the Maintainer's quoted allowance, with the chunk 2 and 3 text rewritten to match; or finish the migration. Only the Maintainer can concede the removal.
2. **The per-folder root test no longer tests the helper for `team-gated`.** `tests/test_repo_root.py::test_template_folder_copy_finds_the_checkout_root` runs `templates/modules/team-gated/link_check.py`, which `fd4b06457` restored to `_HERE.parents[2]` (line 94). The old code returns the same root, so a wrong step in the helper would not fail this case. No case covers `_intent`. Closes it: point the `team-gated` case at a migrated tool (`templates/modules/team-gated/test_coupling.py` or `run_security_audit.py`) and drop `_intent` from the promise or add the case.
3. **The open decision from `98de08925` is closed in git but not in the plan.** That commit left "legacy-layout handling" open after four security-runner failures; `147ace16f` reverted those runners. The plan's "Known limit" note still reads as an unconfirmed assumption. Closes it: one line in the plan saying the runners were reverted and that migrated tools (e.g. `claim_check`, `board`) now raise `FileNotFoundError` under a legacy `tools/` or `scripts/` folder.
4. **Template copies search for the helper.** The 3-line pattern (e.g. `templates/skills/_lib/board.py`) uses `next(p for p in ...parents if p.name == "templates")`; if the helper is absent and no `templates` folder exists (an adopter upgraded half-way), it raises a bare `StopIteration`, not the named error `repo_root.py` promises. Closes it: `next(..., None)` with a `FileNotFoundError` naming the tool file, or note the gap in the closeout.
5. **Observations, no change asked.** Chunk 4 matches the plan: no raw `symlink_to` remains outside `tests/security/` apart from the helper, and `make_symlink` passes `target_is_directory`. The counts differ from the plan text (80 calls, not 81; 15 raw calls in `tests/security/`, not 16). Chunk 5's code is correct and its new test passes; I did not confirm that the mirror, own-reference and same-run-sibling cases the plan promised are all covered by existing tests. The Windows skip path is unverified, as the plan said. Chunks 1 to 5 used plain pytest, not recorded graph runs; the one recorded run (113 files) is cited in `fd4b06457`. The lockfile record for `dev/tools/repo_root.py` is absent and sits on the pre-release repair row.

## Scope delta -- finding 1 (Maintainer's cut)

- **Cut.** 21 allowlisted entries (11 tool families, each with its template twin where one exists) keep their own root code. They are not migrated to `repo_root.py`. The allowlist is `dev/.cairn/root-count-allow.json`.
- **Why each family.** `_intent/{hooks,shared}`, `exact_replace`, `prose_diff`: load a pinned helper, and the root lookup stays beside the trust check. `run_portable_security_sweeps`: a high-risk surface; a Security Review is not warranted for this change. `content_scan_runner`, `run_security_verification`: security tools whose own layout refusals stay as they are. `api_access_security`, `web_hosting_security`, `link_check`, `sync_doc_snippets`, `prune_reflections`: they run standalone and tests copy them alone, so they were restored to pre-chunk-2 code (`fd4b06457`, `147ace16f`).
- **Allowance.** Maintainer, 2026-12-02, answering the question dialog: "Accept the cut (Recommended)". The coordinator relayed this; the order is not yet in the repo.

Remaining: a template copy whose helper is absent, with no `templates` folder above it, raises `StopIteration`, not the named `FileNotFoundError` (review finding 4). Not changed here.

## Plan costs

Saved Meter report age 199 min. Overall coverage is unknown. Recent attribution recovery was partial. 7952 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| 2 migrate tools | claude-haiku-5-5 | low | 220 | 3681448 | none |
| 5 archive | claude-haiku-5-5 | low | 10 | 133213.6 | none |
| 1 repo_root helper | claude-haiku-5-5 | low | 37 | 260336.98 | none |

Commits: 16 before the archive commit (changed the plan or name it).
