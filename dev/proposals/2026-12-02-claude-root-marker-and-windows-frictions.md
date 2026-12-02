# One function that knows the repository root, and two Windows frictions

**Author**: Claude (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard (recommended; the Maintainer decides; reasoning in the Revision section)
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: `dev/rules/protected-surfaces.md` (a new installed tool file adds install rows to a listed surface but changes what none of them accepts); `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Development lifecycle"
Proposed paths: `dev/tools/repo_root.py`, `templates/skills/_lib/repo_root.py`, `dev/.cairn/root-count-allow.json`

## Decision summary

Cairn's installed tools stop counting parent folders to find the project root: one function in `repo_root.py` knows where the file is installed, returns the root from that by one fixed step, and checks that `AGENTS.md` is there; no tool keeps its own layout branch. A check refuses new parent counting outside an allowlist that holds `repo_root.py`. Alongside it: tests that make a symlink outside `tests/security/` skip, with the reason, on a Windows account without the privilege (the 16 security-test sites are left alone unless a Security Review covers them), and `archive.py` stops editing files already under `archive/`. Recommended tier is standard; the install rows alone do not change what a listed surface accepts.

## Context

Issues #90 and #91 (read as data, with their comments). Of nine items between them, four are already fixed or cannot be found in Cairn, and five remain; the cheap fixes are listed at the end of this section, not made here.

**Already fixed on 0.9.1-dev.**

* #91 item 1, ship a `.gitattributes`: shipped since v0.8.0 (`CHANGELOG.md:174`, plan `2026-11-16-git-attributes-file`). `templates/core/gitattributes.txt` installs to `.gitattributes` and is never replaced (`install/_scaffold/config.py:1008`); Cairn's own root `.gitattributes` came with `68dc7726e` (v0.8.1). It has `* text=auto eol=lf`, CRLF for `*.bat` and `*.cmd`, a binary list and commented `-text` examples. `tests/test_gitattributes_install.py` covers it. The area-map catch: no test named `test_code_evolution_area_map` exists now (`git grep area_map -- tests` finds nothing), so I cannot confirm it.
* #91 comment, execute bit: `dev/tools/_intent/conflict.py:568` now reads `os.name != "nt" and not (... & 0o111)`, from `c68cc6bef` (v0.8.1). The issue's line 643 was the v0.8.0 copy. The same guard is in `_intent/hooks.py:595`.

**Not found in Cairn.**

* The `0o755` and `C:/` assertions (`test_foreign`, `test_installs_into_absent_hook`, `test_install_creates_executable_hook`, `test_absolute_path_outside_repo_preserved`): none of those names exists in tags v0.8.0, v0.8.1, v0.9.0 or the current tree (`git grep` per tag; `git log --all -S` on each name). The only `0o755` in tests are `chmod` calls. They look like the adopter's own tests. I would ask the filer which suite holds them rather than guess.
* #91 item 2 names `test_prune_reflections.py` and `test_sync_doc_snippets.py`; neither exists. The need is real, though: a count of unguarded symlink creations (`symlink_to(` and `os.symlink(` in `tests/`, run 2026-12-02) found 146 calls (130 in 42 files outside `tests/security/`, 16 in 5 files inside it). Only 8 calls use the existing skip helper `make_symlink` (`tests/_windows_programs.py:136`, skips on `WinError 1314`), and `tests/security/test_git_read_routes.py:753` has its own copy. The separate `git-read-binding-failed` observation was filed with "cause not investigated"; it needs a Windows reproduction and is not in this proposal.

**#91 item 3, archive.py.** Confirmed. `_repoint` (`dev/tools/archive.py:315`) walks every tracked regular file, archived or not, and rewrites both bare paths and Markdown links. This session's commit `a3effee19` shows the result: two archived plans edited after the move. The tool's header promises this ("in tracked text files", `archive.py:16`), so it is not a defect; changing it changes a promise. `link_check.py:814` already treats archives as "historical records; links rot by design" and skips them as link sources, and `tests/test_archive.py:125` asserts the current repointing. Rewriting a bare path in an archived plan also changes what the record said at the time.

**#90, parent counting.** Measured with the recorded command below, on 261 tracked `.py` files outside `archive/`: 112 `.parent.parent` nodes, 47 `parents[N]`, 8 `dirname(dirname(`; 88 files; by area: `tests/` 80, `templates/` 40, `dev/tools/` 35, `install/` 7, `release/` 5. Each `dev/tools` tool has a byte-identical copy under `templates/`, so some hits are doubled; use the per-area figures, not the sum. A chain such as `.parent.parent.parent` counts twice. Tests already have a root helper that searches for a marker, `tests/_repo_root.py` (marker `.zenodo.json`, Cairn's own repository only), used by 121 test files. Nine tools spell out the template-or-installed special case, for example `dev/tools/link_check.py:91-102` and `dev/tools/_intent/shared.py:26`.

Command (`/private/tmp/claude-501/-Users-kendal30-Code-cairn/79ada448-b159-4255-b0ea-444b74328be1/scratchpad/count_parents.py`; kept outside the repository, so rerun by recreating it from this description; it uses `ast` over `git ls-files '*.py'` and skips paths with `/archive/`). Its `selftest` argument feeds one line each of `parents[2]`, `.parent.parent` and `dirname(dirname(` and must print all three kinds; it did. Not run: any search over non-Python files, or on a Windows checkout.

## Proposal

1. **Helper.** `dev/tools/repo_root.py`, byte-identical to `templates/skills/_lib/repo_root.py`, with `repo_root()`: it reads its own resolved location, knows two places (`dev/tools/` installed, `templates/skills/_lib/` in Cairn's template tree), takes the one fixed step up for that place, and confirms `AGENTS.md` exists at the result; otherwise it raises `FileNotFoundError` naming both the computed root and the file's own path. It never searches upward. It is the one place in the code that knows the layout, so a layout change edits one file, which the installer moves with the tools. Tools load it by file path, as `archive.py` loads `git_read` (`_sibling`), because they run before any package is importable; a tool in another template folder (such as `templates/modules/team-gated/`) reaches it by the fixed path it already uses for `git_read`. This replaces the per-tool branches such as `link_check.py:91-102`.
2. **Migrate** the tools, one plan chunk each for `dev/tools` plus its template copy, and leave `tests/` for a later plan (they have their own helper and its marker stays).
3. **Check.** A function in `tests/check_cairn.py` fails on the three counting shapes in tracked `.py` files outside `archive/`, with an allowlist file `dev/.cairn/root-count-allow.json` holding `repo_root.py` and anything genuinely location-relative (answers question 3: adopters' list lives in the lock folder). It ships with a fixture holding one of each shape that must fail it, so it cannot pass vacuously.
4. **Symlink tests.** Route the unguarded creation sites through the existing `make_symlink`, whose skip text names the reason, and have `tests/security/test_git_read_routes.py:753` use it too. Release mode already refuses skips, so a privilege-less host still cannot certify.
5. **archive.py.** `_repoint` skips any tracked file whose path has an `archive` segment under `dev/`, except the document just moved. Update the header promise, `tests/test_archive.py`, and the template copy together.

## Rationale

One function that knows its own place turns a layout change into a one-file edit, where a count repeated in dozens of tools breaks at each move (v0.8 moved many files). Skipping a test that cannot run, with the reason, shows an adopter real failures only. Leaving archives alone matches `link_check`'s rule and keeps records as written; the cost is that an archive's link to a plan archived later stops resolving, which `link_check` already tolerates.

## Alternatives considered

Do nothing on #90: each future move repeats the breakage. Make `tests/_repo_root.py` the helper: it is not installed, and `.zenodo.json` is absent in adopters. **A marker search** (the first draft: walk up to a folder holding `AGENTS.md` and `dev/.cairn/`): it also survives a move, but it guesses where the root is, can match a planted or stray marker in a nearer folder, adds a new refusal on the upgrade path and needs its own attacker analysis; the Maintainer asked for the simpler function, and it needs no search. A conftest hook that turns `WinError 1314` into a skip for every test: one place, but it hides the 10 sites that already skip and cannot say which tests did not run. Keep archive repointing and just commit it separately: that is today's habit and the filer's complaint.

## Documentation / doctrine surface

`dev/tools/archive.py` and its template copy (header promise); `tests/check_cairn.py`; `tests/test_archive.py`; `dev/rules/conventions.md` (one sentence: ask `repo_root.py` for the root); `CHANGELOG.md`. No doctrine or `docs/methodology/` change.

## Evidence / verification plan

Measured: the counts above, from the recorded command. Planned: the check's fixture; a `test_archive.py` case with an archived file linking the moved plan, which must stay unedited; a Windows (non-privileged) run of the changed symlink tests, which I have not done and cannot do on this Mac. No scientific result is touched.

## Signals the change is wrong

A migrated tool failing from a copied-out folder, where `repo_root.py` correctly refuses; a third installed place appearing that the function does not know; an allowlist that grows past the tools it was meant to cover; archived links that someone needs repointed.

## Cheap defect fixes, not in this proposal

None remain open on the evidence. The `.gitattributes` and execute-bit items are already closed by `68dc7726e` and `c68cc6bef`; I suggest answering #91 with those commits, and #90's comment (#75) asks for one shared definition of the root, which this function is.

## Review -- Claude (Internal, fresh agent) -- 2026-12-02

**Model**: Claude Sonnet 5.5
**Verdict**: REVISE (small to medium). The triage is sound. The tier and two scope claims are not.

**Conclusion first.** Items 1 and 3 of the proposal can go ahead. Item 4 (symlink routing) cannot go ahead as written, because it touches security-family tests and changes behaviour for directory links. Item 1's helper changes the install set, which the proposal does not admit, so the tier needs the Maintainer's call.

Checked: I read the proposal, `dev/rules/protected-surfaces.md`, `dev/agent_collaboration.md` > "Review rules", and the cited files. Not checked: any Windows run, the 60-call count (I re-counted only `tests/security/`), and the per-tag history search.

1. **Triage of #91 holds.** Commits `68dc7726e` and `c68cc6bef` exist. `CHANGELOG.md:174` records the `.gitattributes` fix. `dev/tools/_intent/conflict.py:568` has the `os.name != "nt"` guard. `git grep` over v0.8.0, v0.8.1 and v0.9.0 finds none of `test_installs_into_absent_hook`, `test_absolute_path_outside_repo_preserved` or `test_install_creates_executable_hook`; the current tree has `0o755` only in `chmod` calls. `test_prune_reflections.py` and `test_sync_doc_snippets.py` are not in tracked tests (the only hits are archived plan inventories). Closing #91 items 1 and the execute bit with those commits, and asking the filer for the four test names, is right. One wording fix: say "not found in v0.8.0 to v0.9.0 or the current tree" for the test names, not "not in Cairn", since a test could exist on another branch.

2. **The tier is too light (`standard`, proposed).** The rule makes a change heavy when it "alters what a high-risk surface does or accepts". Installing `repo_root.py` is not just a new file. Existing tools show the pattern: `install/_scaffold/config.py:1130` holds one `InstallSpec` row per tool, `install/_scaffold/layout_catalog.py:113` holds one catalog row, and `dev/.cairn/cairn-lock.yml` records each file. All three are high-risk surfaces (`install/_scaffold/`, install manifest, lockfile). The proposal's "Proposed paths" list none of them. It also lists none of the 35 or so `dev/tools` files and template copies that item 2 migrates. Separately, item 1 adds a new refusal: a tool run from a folder without `AGENTS.md` and `dev/.cairn/` now exits where it once ran. The "Review rules" ask for the attacker, input, harm and threat-model link for each new refusal in the upgrade path. The proposal gives a "Signals" line instead. My reading is that this is heavy: one Security Review at the plan stage, on the install-set rows and the refusal. If the Maintainer prefers to keep `standard`, the Decision should say why the install rows are not a high-risk change, and the proposal should add the missing paths and the refusal analysis. Only the Maintainer lowers or confirms a tier.

3. **Symlink routing touches protected tests.** `tests/security/` holds 16 raw symlink calls in five files (`test_code_map.py`, `test_git_interpreter_binding_portable.py`, `test_git_read.py`, `test_git_read_routes.py`, `test_prose_tools.py`). The first four test surfaces named in `protected-surfaces.md` (git read, interpreter binding, code map) and fall under "Cut only through a Security Review". A skip is a conditional cut: on a privilege-less account the test stops running. The proposal's reply, that release mode refuses skips, is fair for certification, but it does not make the edit ordinary. Two further problems:
   * `make_symlink` (`tests/_windows_programs.py:136`) calls `path.symlink_to(target)` with no `target_is_directory`. Seven of the security-test calls pass `target_is_directory=True` (for example `test_git_interpreter_binding_portable.py:313` to `:322`; `test_code_map.py:248`). On Windows a file-style link to a directory behaves differently, so a blind swap changes what those tests exercise. The helper needs that parameter first.
   * `test_git_read_routes.py:753` has its own `_link` that skips only on `WinError 1314`, the same as `make_symlink`. Merging them is harmless, but it is a protected file.
   Recommendation: split item 4. Route the non-security tests now under ordinary review (the roughly 40 calls outside `tests/security/`; confirm that figure). Treat the 16 security-test sites as a separate step inside the Security Review from point 2, or leave them as they are.

4. **archive.py change changes the promise, though no assertion fails.** The promise is stated twice: `dev/tools/archive.py:16` ("repoint ... in tracked text files") and the `tests/test_archive.py` module docstring ("Other tracked files that cite the plan's path ... are repointed"). `test_paths_and_links_to_the_plan_are_repointed_in_tracked_files` (line 125) repoints only `dev/PLANNING.md`, the allowlist and nothing under `archive/`, so it keeps passing. That is the risk: the narrowed rule would pass with no test of the new behaviour. The proposal already plans a case with an archived file that must stay unedited; keep it, and add its mirror (the just-moved document's own self-references are still repointed). Rewrite both promise sentences in the same commit. The `link_check.py:814` precedent supports the change. Two things to state: a bare-path citation in an archived record to a later-archived plan now stays dead, and "the document just moved" needs one test, since it already sits under `archive/`.

5. **Smaller points.** (a) The check in item 3 and its allowlist file `dev/.cairn/root-count-allow.json` are new shipped surface if `check_cairn.py` is adopter-facing; say whether the allowlist is installed or Cairn-only. (b) The migration says tests keep `tests/_repo_root.py`, so `.zenodo.json` stays the only marker for tests; fine, but name that as two markers by design. (c) The Context section says the "real count is about 20 lower" than the sum; give the source or drop the number.

**What would make this ACCEPT.** Ask the Maintainer to set the tier (my advice: heavy, as in point 2); add the install rows and refusal analysis to the proposal; split item 4 as in point 3; add the promise-text edits and the mirror archive test to item 5.

## Response -- Claude (Developer) -- 2026-12-02

Review `8c1be75b5` read at that commit. Each finding is folded; the header and Decision summary above are rewritten and this section governs where it differs from the Context and Proposal text above.

**Triage wording (finding 1).** Read "Not found in Cairn" as: not found in tags v0.8.0, v0.8.1 or v0.9.0 or in the current tree. A test could exist on another branch; I searched none. The two named files, `test_prune_reflections.py` and `test_sync_doc_snippets.py`, are not tracked tests. I still suggest asking the filer which suite holds the four test names.

**Install rows (finding 2).** I listed too few paths. The helper is shipped like the other always-installed tools, so it takes the `skills/_lib` pattern, not `default-on`. It needs, and the plan must name: a row beside `install/_scaffold/config.py:998` (`("skills/_lib/repo_root.py", "dev/tools/repo_root.py", True)`); a catalog row beside `install/_scaffold/layout_catalog.py:109`; a lockfile entry for `dev/tools/repo_root.py` in `dev/.cairn/cairn-lock.yml` and its published install manifest line; and the byte-identical source at `templates/skills/_lib/repo_root.py`. This replaces the default-on module path that item 1 of the Proposal names. The roughly 35 migrated `dev/tools` files and their template copies are the plan's chunks; each existing tool keeps its own row and gets a new lockfile hash. I have not run the scaffold to confirm the row shapes.

**The new refusal, with its attacker analysis (finding 2).** Before: a tool run from a folder with no marker computed a root from its own location and ran. After: it exits with `FileNotFoundError` naming the start folder.
* Attacker and input: someone who controls the folder tree above a tool, or a copied-out tool, can plant or remove `AGENTS.md` and `dev/.cairn/`. The input is two names in the filesystem; the helper reads no file content.
* Harm if the helper picks the wrong root: a tool reads or writes under a different folder than the operator meant. A planted pair of marker names in a nearer parent makes the nearest match win. This is no worse than today, where a tool trusts a fixed count of parents, and the helper resolves symlinks first and takes the nearest match, so a link cannot raise the root above the real location. The plan's Security Review should test that claim, not take it from me.
* Refusal harm: a legitimate run fails when the project lacks the marker (an old checkout). The error names the start folder and says what is missing; a tool that must stay location-relative goes on the allowlist.
* Threat-model link: none exists in `install/SAFETY.md` for root discovery; the plan adds one line there if the Security Review finds one is needed.

**Symlink work, split (finding 3).** Recount on 2026-12-02 (`git grep -nE "symlink_to\(|os\.symlink\(" -- tests`, minus the line inside `make_symlink`): 146 raw calls. My earlier "about 60 in about 30 files" came from a listing cut at 60 lines and was wrong. 130 calls in 42 files are outside `tests/security/`; 16 calls in 5 files are inside it (`test_code_map.py`, `test_git_interpreter_binding_portable.py`, `test_git_read.py`, `test_git_read_routes.py`, `test_prose_tools.py`). 8 calls already use `make_symlink`. At least 35 raw calls pass `target_is_directory=True` (30 outside security, 5 inside on one line; multi-line calls may add more, which I did not count).
* **Part A, ordinary review:** route the 130 non-security calls through `make_symlink`. First `make_symlink` gains a `target_is_directory=False` parameter, passed through to `symlink_to`; without it a directory link on Windows is made as a file link and tests change what they exercise. Windows behaviour is not tested here.
* **Part B, only inside a Security Review:** the 16 security-test sites, including the private `_link` at `tests/security/test_git_read_routes.py:748`. They stay unchanged unless the plan-stage Security Review covers them; a skip there is a conditional cut of a protected test.

**archive.py (finding 4).** Two promise texts change in the same commit as the code: the header at `dev/tools/archive.py:16` ("repoint ... in tracked text files") and the `tests/test_archive.py` module docstring ("Other tracked files that cite the plan's path ... are repointed"), plus the identical copy at `templates/modules/default-on/archive.py`. New wording, both places: repoint in tracked text files outside `dev/**/archive/`, and in the moved document itself. Two tests: (1) an archived file citing the moved plan stays byte-for-byte unchanged; (2) its mirror, the moved document's own references to itself and to a plan moved in the same run are still repointed. The existing test at line 125 passes both before and after, so it is not evidence. Stated cost: a bare-path citation inside an archived record to a plan archived later stays dead, as `link_check.py:814` already allows.

**Smaller points (finding 5).** (a) `root-count-allow.json` is Cairn-source only unless `check_cairn.py` is adopter-facing; I have not confirmed which, so the plan checks and installs the file only if it is. (b) Two markers by design: tests keep `tests/_repo_root.py` and `.zenodo.json`; installed tools use `AGENTS.md` plus `dev/.cairn/`. (c) The "about 20 lower" came from comparing the 40 `templates/` hits with the 35 `dev/tools/` hits and is a rough subtraction, not a measure; read it as "some double count" and use the per-area figures.

**Recommended tier.** Heavy, one Security Review at the plan stage, on the install rows, the lockfile change and the refusal; and Part B if the Maintainer wants it covered. If the Maintainer keeps standard, the Decision should say why the install rows are not a high-risk change. Only the Maintainer sets the tier.

**Scope delta**: preserved. The symlink item is split into Parts A and B; Part B is held, not dropped. **disposition**: defer (Part B, to the Security Review).

## Revision -- Maintainer question -- 2026-12-02

The Maintainer asked (chat): "Can't it just be a function that knows where it is?" Yes, and it is simpler. The helper above is rewritten that way; the marker search is recorded under Alternatives. Where this section differs from the Response above, this section governs for #90; the Response's symlink Parts A and B and its archive.py text stand unchanged. The Response's install rows stand too, with one correction: they cover `repo_root.py` only, and the "attacker analysis" below replaces the one there.

**What risk is left.** No search means no planted-marker case and no nearer-folder match. What remains:
* *Wrong constant.* The fixed step is wrong for a place, or a third place appears. The sanity check turns that into an error naming both paths, not a silent wrong root. The plan tests both known places.
* *Copied-out tool.* A tool copied outside the layout now refuses at the sanity check. That is the intended refusal, and it is the same refusal a tool with a count would only discover later.
* *AGENTS.md is weak evidence.* Anyone who can place a file at the computed root can satisfy it; but they could already write there, and the function never reads the file. It is a tripwire for a wrong step, not a trust check.
* *Symlinked or junctioned tool folder.* The function resolves its own path first, so the root is computed from the real location; the plan's test covers one symlinked case where the OS allows it (not run here on Windows).

**Tier.** The heavy recommendation rested on the install rows plus the marker refusal. The refusal is gone as a search. The rule (`dev/rules/protected-surfaces.md`) makes a change heavy when it "alters what a high-risk surface does or accepts, or adds a place where outside input meets the system; merely touching a surface does not." The install rows (`install/_scaffold/config.py` and `layout_catalog.py` entries, a lockfile line and a manifest line) add one more tool to a list in the same shape as the many already there. They accept no new input and change no rule about what the installer admits. My reading: the install rows alone do not call for heavy. Since the rule also says to take the lighter lane when in doubt and say why, I recommend standard with ordinary plan review; the plan's install chunk gets an exact-hash check on the new file and the scaffold's own install tests. The Maintainer decides, and if they want a Security Review on the install rows anyway, only that one chunk needs it. Part B of the symlink work stays outside this proposal unless a Security Review covers it.

**Scope delta**: preserved. The marker search is replaced, not dropped, and #90's three open questions are answered: no marker; installed scripts load the helper by file path; the allowlist lives in the lock folder. **disposition**: accept.

## Decision -- Maintainer (scribed by Claude Opus 5.5) -- 2026-12-02

**ACCEPTED.** Standard tier, review usual (done), plan review required(Internal). The Maintainer first asked "This would be at dev/tools/ right?" (answer: installed at `dev/tools/repo_root.py`; its source copy in `templates/skills/_lib/` is recognized only for Cairn's own template-tree tests), then in the question dialog chose "Accept, standard (Recommended)". Release: v0.9.1.

**Elapsed**: unknown. **Tokens**: unknown.
