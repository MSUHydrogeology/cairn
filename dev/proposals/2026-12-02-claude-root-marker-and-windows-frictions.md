# Find the repository root by a marker, and close two Windows frictions

**Author**: Claude (Developer)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: `dev/rules/protected-surfaces.md` (a new installed tool file changes the install set; no listed high-risk surface changes what it accepts); `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Development lifecycle"
Proposed paths: `dev/tools/repo_root.py`, `templates/modules/default-on/repo_root.py`, `dev/.cairn/root-count-allow.json`

## Decision summary

Cairn's installed tools stop counting parent folders to find the project root: one small helper, `repo_root.py`, walks up to `AGENTS.md` beside `dev/.cairn/` and fails with a clear message when it finds neither, and a check refuses new `parents[N]`-style counting outside a named allowlist. The same proposal makes tests that need a symlink skip, with the reason, on a Windows account without the symlink privilege, and stops `archive.py` from editing files already in `archive/` folders when it repoints links.

## Context

Issues #90 and #91 (read as data, with their comments). Of nine items between them, four are already fixed or cannot be found in Cairn, and five remain; the cheap fixes are listed at the end of this section, not made here.

**Already fixed on 0.9.1-dev.**

* #91 item 1, ship a `.gitattributes`: shipped since v0.8.0 (`CHANGELOG.md:174`, plan `2026-11-16-git-attributes-file`). `templates/core/gitattributes.txt` installs to `.gitattributes` and is never replaced (`install/_scaffold/config.py:1008`); Cairn's own root `.gitattributes` came with `68dc7726e` (v0.8.1). It has `* text=auto eol=lf`, CRLF for `*.bat` and `*.cmd`, a binary list and commented `-text` examples. `tests/test_gitattributes_install.py` covers it. The area-map catch: no test named `test_code_evolution_area_map` exists now (`git grep area_map -- tests` finds nothing), so I cannot confirm it.
* #91 comment, execute bit: `dev/tools/_intent/conflict.py:568` now reads `os.name != "nt" and not (... & 0o111)`, from `c68cc6bef` (v0.8.1). The issue's line 643 was the v0.8.0 copy. The same guard is in `_intent/hooks.py:595`.

**Not found in Cairn.**

* The `0o755` and `C:/` assertions (`test_foreign`, `test_installs_into_absent_hook`, `test_install_creates_executable_hook`, `test_absolute_path_outside_repo_preserved`): none of those names exists in tags v0.8.0, v0.8.1, v0.9.0 or the current tree (`git grep` per tag; `git log --all -S` on each name). The only `0o755` in tests are `chmod` calls. They look like the adopter's own tests. I would ask the filer which suite holds them rather than guess.
* #91 item 2 names `test_prune_reflections.py` and `test_sync_doc_snippets.py`; neither exists. The need is real, though: a count of unguarded symlink creations (`symlink_to(` and `os.symlink(` in `tests/`, run 2026-12-02) found about 60 calls in about 30 files. Only 10 calls use the existing skip helper `make_symlink` (`tests/_windows_programs.py:136`, skips on `WinError 1314`), and `tests/security/test_git_read_routes.py:753` has its own copy. The separate `git-read-binding-failed` observation was filed with "cause not investigated"; it needs a Windows reproduction and is not in this proposal.

**#91 item 3, archive.py.** Confirmed. `_repoint` (`dev/tools/archive.py:315`) walks every tracked regular file, archived or not, and rewrites both bare paths and Markdown links. This session's commit `a3effee19` shows the result: two archived plans edited after the move. The tool's header promises this ("in tracked text files", `archive.py:16`), so it is not a defect; changing it changes a promise. `link_check.py:814` already treats archives as "historical records; links rot by design" and skips them as link sources, and `tests/test_archive.py:125` asserts the current repointing. Rewriting a bare path in an archived plan also changes what the record said at the time.

**#90, parent counting.** Measured with the recorded command below, on 261 tracked `.py` files outside `archive/`: 112 `.parent.parent` nodes, 47 `parents[N]`, 8 `dirname(dirname(`; 88 files; by area: `tests/` 80, `templates/` 40, `dev/tools/` 35, `install/` 7, `release/` 5. Each `dev/tools` tool has a byte-identical copy under `templates/`, so the real count is about 20 lower than the sum. A chain such as `.parent.parent.parent` counts twice. Tests already have a marker helper, `tests/_repo_root.py` (marker `.zenodo.json`, Cairn's own repository only), used by 121 test files. Nine tools spell out the template-or-installed special case, for example `link_check.py:92-102` and `_intent/shared.py:26`.

Command (`/private/tmp/claude-501/-Users-kendal30-Code-cairn/79ada448-b159-4255-b0ea-444b74328be1/scratchpad/count_parents.py`; kept outside the repository, so rerun by recreating it from this description; it uses `ast` over `git ls-files '*.py'` and skips paths with `/archive/`). Its `selftest` argument feeds one line each of `parents[2]`, `.parent.parent` and `dirname(dirname(` and must print all three kinds; it did. Not run: any search over non-Python files, or on a Windows checkout.

## Proposal

1. **Helper.** `dev/tools/repo_root.py`, byte-identical to `templates/modules/default-on/repo_root.py`, with `find_root(start)`: walk up from `start` to the first folder holding both `AGENTS.md` and `dev/.cairn/`; raise `FileNotFoundError` naming `start` when none. `AGENTS.md` alone would match a stray copy; `.zenodo.json` does not exist in adopters. Tools load it by file path beside themselves, as `archive.py` already loads `git_read` (`_sibling`), because they run before any package is importable. That answers open question 2: a tool needs no parent count to find a file beside it. The template-tree special cases then need only say where `git_read` lives, not where the root is.
2. **Migrate** the tools, one plan chunk each for `dev/tools` plus its template copy, and leave `tests/` for a later plan (they have their own helper and its marker stays).
3. **Check.** A function in `tests/check_cairn.py` fails on the three counting shapes in tracked `.py` files outside `archive/`, with an allowlist file `dev/.cairn/root-count-allow.json` (answers question 3: adopters' list lives in the lock folder). It ships with a fixture holding one of each shape that must fail it, so it cannot pass vacuously.
4. **Symlink tests.** Route the unguarded creation sites through the existing `make_symlink`, whose skip text names the reason, and have `tests/security/test_git_read_routes.py:753` use it too. Release mode already refuses skips, so a privilege-less host still cannot certify.
5. **archive.py.** `_repoint` skips any tracked file whose path has an `archive` segment under `dev/`, except the document just moved. Update the header promise, `tests/test_archive.py`, and the template copy together.

## Rationale

A marker survives a move; a count does not, and v0.8 moved many files. Skipping a test that cannot run, with the reason, shows an adopter real failures only. Leaving archives alone matches `link_check`'s rule and keeps records as written; the cost is that an archive's link to a plan archived later stops resolving, which `link_check` already tolerates.

## Alternatives considered

Do nothing on #90: each future move repeats the breakage. Make `tests/_repo_root.py` the helper: it is not installed, and `.zenodo.json` is absent in adopters. A conftest hook that turns `WinError 1314` into a skip for every test: one place, but it hides the 10 sites that already skip and cannot say which tests did not run. Keep archive repointing and just commit it separately: that is today's habit and the filer's complaint.

## Documentation / doctrine surface

`dev/tools/archive.py` and its template copy (header promise); `tests/check_cairn.py`; `tests/test_archive.py`; `dev/rules/conventions.md` (one sentence: find the root by marker); `CHANGELOG.md`. No doctrine or `docs/methodology/` change.

## Evidence / verification plan

Measured: the counts above, from the recorded command. Planned: the check's fixture; a `test_archive.py` case with an archived file linking the moved plan, which must stay unedited; a Windows (non-privileged) run of the changed symlink tests, which I have not done and cannot do on this Mac. No scientific result is touched.

## Signals the change is wrong

A migrated tool failing from a copied-out folder with no `AGENTS.md`; an allowlist that grows past the tools it was meant to cover; archived links that someone needs repointed.

## Cheap defect fixes, not in this proposal

None remain open on the evidence. The `.gitattributes` and execute-bit items are already closed by `68dc7726e` and `c68cc6bef`; I suggest answering #91 with those commits, and #90's comment (#75) is the same marker question.
