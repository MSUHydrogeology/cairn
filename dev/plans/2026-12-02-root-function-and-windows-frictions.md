# Plan: One root function, Windows symlink skips, archive.py leaves archives

**Source proposal**: dev/proposals/archive/2026-12-02-claude-root-marker-and-windows-frictions.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: `dev/rules/protected-surfaces.md` (install rows are added; nothing a listed surface accepts changes); `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Development lifecycle"

Proposed paths:
- `dev/tools/repo_root.py`
- `templates/skills/_lib/repo_root.py`
- `dev/.cairn/root-count-allow.json`
- `tests/test_repo_root.py`
- `tests/fixtures/root_count_shapes.py`

## Build summary

Give Cairn's installed tools one function that knows where it is installed and returns the project root, add a check that refuses new parent counting, make non-security symlink tests skip on Windows accounts without the privilege, and stop `archive.py` editing files already in `archive/` (issues #90 and #91).

## What exists

Nine tools each carry their own installed-or-template branch (`dev/tools/link_check.py:91-102`, `dev/tools/_intent/shared.py:26`). `archive.py` already loads `git_read` by file path (`_sibling`). `tests/_repo_root.py` finds the root for tests by a marker; tests keep it. `make_symlink` (`tests/_windows_programs.py:136`) skips on `WinError 1314`. Install rows follow `install/_scaffold/config.py:998` and `install/_scaffold/layout_catalog.py:109` (`git_read.py`). Maintainer's Decision: standard, release v0.9.1.

## The work

Five chunks, one commit each, in order.

1. **`repo_root.py`.** New `dev/tools/repo_root.py`, byte-identical to `templates/skills/_lib/repo_root.py`. `repo_root()` resolves its own file, knows two places (`dev/tools/`, `templates/skills/_lib/`), takes one fixed step up for that place, and requires `AGENTS.md` there; otherwise it raises `FileNotFoundError` naming the computed root and its own path. No search. Add the install row beside `config.py:998`, the catalog row beside `layout_catalog.py:109`, the lockfile entry, and the published-manifest line. Then the scoped re-attestation of the one new file, `python install/scaffold.py upgrade --target . --finalize <path>` (path: `dev/tools/repo_root.py`), and `python install/verify_integrity.py --target .`. The finalize step writes Cairn's own lockfile, so the Maintainer's hash comparison stays theirs; I only prepare it.
2. **Migrate the tools.** Each `dev/tools` file that counts parents, with its template copy named in `layout_catalog.py`: `_intent/shared.py`, `_intent/hooks.py`, `board.py`, `claim_check.py`, `content_scan_runner.py`, `exact_replace.py`, `link_check.py`, `prose_diff.py`, `prune_intents.py`, `prune_reflections.py`, `run_portable_security_sweeps.py`, `sync_doc_snippets.py`, `test_coupling.py`, `test_graph_roster.py`, `verify_stems.py`, `vm.py`, the two label bootstrappers. A tool loads `repo_root.py` by file path, as `archive.py` loads `git_read`; a tool in another template folder uses the fixed path it already uses for `git_read`. `install/`, `release/` and `tests/` also count parents; they are Cairn-source scripts, not installed tools, and stay out of scope (named gap). Byte-identity of each pair is checked with `cmp`; each lockfile hash is re-attested the same scoped way.
3. **The check.** A function in `tests/check_cairn.py` fails on `parents[N]`, `.parent.parent` and `dirname(dirname(` in tracked `.py` files under `dev/tools/` and the template tool copies, outside `dev/.cairn/root-count-allow.json` (which holds `repo_root.py` and anything genuinely location-relative). New `tests/fixtures/root_count_shapes.py` holds one of each shape and the new test must see all three fail. The scan uses `ast`, not a regex, and the test names a known positive.
4. **Part A, symlinks.** Add `target_is_directory=False` to `make_symlink`, passed to `symlink_to`. Route the 130 raw calls in 42 files outside `tests/security/` through it. The 16 calls in `tests/security/` (and the private `_link` at `tests/security/test_git_read_routes.py:748`) are left alone unless a Security Review covers them.
5. **`archive.py`.** `_repoint` skips tracked files with an `archive` segment under `dev/`, but still repoints the moved document's own references. Rewrite both promise texts: the header at `dev/tools/archive.py:16` and the `tests/test_archive.py` docstring, and copy to `templates/modules/default-on/archive.py` (byte-identical).

Doctrine surface: none. One sentence in `dev/rules/conventions.md`: ask `repo_root.py` for the root. Add a CHANGELOG line.

## Scope check

The same as the proposal. Maintainer's word: "Accept, standard (Recommended)" (Decision, 2026-12-02). Delta: the check covers installed tools and their copies only; `install/`, `release/` and `tests/` are named, not dropped.

## Shown working

Each chunk is guarded by named tests and ends with one recorded graph run of the changed test files: `/Users/kendal30/conda_envs/cairn/bin/python dev/tools/test_graph_run.py run --files <files>`. A run over ten files needs the host, count and time shown to the Maintainer first; I mark where.

1. New `tests/test_repo_root.py`: both known places return the right root; a wrong layout raises the error with both paths; a symlinked tool folder resolves to the real place. Also `tests/test_manifest.py`, `tests/test_lockfile_provenance.py`, `tests/test_scaffold.py`, `tests/test_verify_integrity.py`. 5 files; no approval needed.
2. Guards by tool: `tests/test_intents.py`, `tests/test_board.py`, `tests/test_claim_check_module.py`, `tests/test_content_scan.py`, `tests/test_doc_drift_tools.py`, `tests/test_portable_security_sweeps.py`, `tests/test_test_coupling.py`, `tests/test_test_graph_port.py`, `tests/integration/test_link_check_exclusions.py`, `tests/integration/test_prune_tools.py`, `tests/integration/test_verify_stems.py`, plus `tests/test_skills_upgrade.py`. That is 12 files, **over ten: show host, count and time to the Maintainer first.** `test_portable_security_sweeps.py` and `tests/test_security_stack.py`-family files are security-family; I run only those that import a migrated tool, not the whole family.
3. `tests/test_check_cairn_content.py` plus a new case in `tests/test_repo_root.py`: the fixture fails all three shapes. 2 files.
4. The 42 edited test files. Over ten: show host, count and time first; the 8 files that already use `make_symlink` are unaffected. **The Windows skips are not verified on this Mac.** Here the helper only passes on a host with the privilege; the skip path needs a Windows account without it, which I do not have. The plan ends with that stated, not claimed.
5. `tests/test_archive.py`: an archived file citing the moved plan stays byte-for-byte unchanged; the mirror, the moved document's own references and a same-run sibling are still repointed. The existing test at line 125 passes either way, so it is not evidence. 1 file.

Also `python tests/check_cairn.py` and `python dev/tools/claim_check.py` on each changed Markdown file. No scientific result is touched, so no independent scientific check applies. Remaining after the plan: the 16 security symlink sites; parent counting in `install/`, `release/` and `tests/`.
