# Plan: Report and clear what an upgrade leaves behind

<!-- claim-check-allow: dev/tools/run_security_verification.py, dev/collaboration_agreement.md, dev/tools/pulse.py -->

**Source proposal**: [dev/proposals/archive/2026-12-11-claude-upgrade-leftovers.md](../../proposals/archive/2026-12-11-claude-upgrade-leftovers.md)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md`; `dev/rules/testing.md`; `dev/agent_collaboration.md`

## Build summary

After an upgrade, Cairn lists the project's own files that still name a moved or retired Cairn path, refreshes or removes its own unedited module entries from shipped digests instead of release tags, names the release in the optional-modules item, and tells the agent to present each new board item.

The work comes in three commits, A, B and C, matching the three parts below. Serialize them with the other plans that edit the same files. `#124` adds a `_RETIRED_INSTALLS` row; whichever plan lands second gives that row `replaced_by = None`.

## What exists

Measured at `92d0cdce2`:
- **Old paths.** There are 129: 68 moved, 61 retired, none of them installed today. The matching rules keep 35 base names and 24 stems. `repo_root` alone appears 183 times in current code.
- **Prototype scan.** A fresh install lists 0 files.
- **Inventory digests.** Tags from v0.7.0 on render 44 entries over 29 names. Two retired ids were never rendered.

**Planned symbols.**
- **New:** `_RELEASED_INVENTORY_DIGESTS` (in `config.py`), plus two private helpers in `upgrade.py`: `_old_path_names` (the pattern) and `_old_path_lines` (the report).
- **Extended:** `_RETIRED_INSTALLS`, `_render_module_inventory(table=)`, `_reconcile_generated_blocks(released_inventory=)` and `_optional_modules_block(version=)`. `_apply_board_offers` also returns its titles.
- **Moved and deleted:** the tag readers move to `tests/_release_tags.py`; `_rendered_inventory_entry` is deleted.

## The work

**A. Module entries.**
- **`config.py`** gets `_RELEASED_INVENTORY_DIGESTS`.
  - Each digest is the SHA-256 of an entry, from its opening marker through the end of its closing-marker line.
  - It covers every release from v0.7.0 on, plus today's text. The two never-rendered ids map to `()`.
  - A comment says: only exact matches act, a text change adds its digest, and released rows stay.
- **`_reconcile_generated_blocks`** (inventory only):
  - It removes a retired entry that matches.
  - It replaces a selected entry that matches an older digest with today's text.
  - It keeps any other entry byte for byte. One note per run names those entries, capped at 20, and mentions CRLF line endings as a likely cause.
  - Installs and deselected entries behave as before.
- **`_reconcile_upgrade_inventory`** reads the table for `--stage` and `--adopt-module`.
- **`_inventory_stage_bytes`** notes when a `review-only` or `directory-blocked` inventory goes unreconciled.
- **`tests/test_upgrade_inventory_digests.py`** (system-independent) checks:
  - today's renderings have digests, and a failure prints the line to add;
  - each retired id is a key;
  - the table and the tags agree both ways. Without tags it skips and says so.
- **`RELEASE_PROCESS.md`** gains one line: run the digest test before the cut.

**B. Replaced-by and the old-path list.**
- **`_RETIRED_INSTALLS`** rows gain `replaced_by`: a current path, optionally with a subcommand, or `None`. Update the two positional unpacks, the monkeypatched test row and the "Retired files" release rule.
- **Its values** come from each file's retiring commit; the 37 rows not listed are `None`. Paths are under `dev/tools/`:
  - `repo_root.py` (both): `tool_startup.py`
  - `content_scan_runner.py` (both): `content_scan.py`
  - `prune_intents.py` (both): `intent.py prune`
  - `prune_reflections.py` (both): `session.py session-end --handoff`
  - `skill_copy_receipts.py`: `_session/skill_copies.py`
  - `pulse.py`: `meter.py`
  - `test_coupling.py` (both): `test_graph.py coupling`
  - `test_graph_{run,certify,coverage,roster}.py`: `test_graph.py` with that subcommand
  - `test_graph_environment.py`: `_test_graph/languages/python/environment.py`
  - `test_graph_plugins.py`: `_test_graph/core/plugins.py`
  - `test_graph_plugin.py`: `_test_graph/languages/python/plugin.py`
  - `test_graph_matlab.py`: `_test_graph/languages/matlab/runner.py`
  - `test_graph_matlab_runner.m`: the file of the same name in `_test_graph/languages/matlab/`
  - Outside `dev/tools/`: `dev/collaboration_agreement.md` → `dev/agent_collaboration.md`, `coordination-tiers.md` → `work-intents.md`, `testing-discipline.md` → `test-graph.md` (both modules in `dev/modules/`).
- **`_old_path_names`** builds one escaped pattern from Cairn's tables. It matches:
  - full old paths, with path boundaries and an optional `./`;
  - changed base names that no current file uses and that contain `_` or `-`;
  - stems, only inside `import` lines (indented or not), `from <stem> import`, and `-m <stem>` after whitespace or a quote.

  Each match is labelled "moved to <path>", "retired" or "retired; replaced by <x>".
- **`_old_path_lines`** is read-only and never raises.
  - **Listing:** `_git_in_project` with `ls-files -z --cached --stage`, names decoded with `os.fsdecode`.
  - **Skipped:**
    - `dev/.cairn/`, the archives and the root `CHANGELOG.md`;
    - files the lock records, except hits inside their slots, using the new lock after `--apply`;
    - missing and binary files, silently;
    - links and non-UTF-8 files, which are named.
  - **Reads:** `_assert_safe_write`, then a size check, then `_read_regular_bytes` capped at 256 KiB per file. It stops at 20,000 files or 256 MiB and says so.
  - **Output:**
    - Skip reasons are fixed labels.
    - Errors print only the exception type.
    - Hits print the table's name, never the matched text.
    - File names print through `ascii()`.
    - The header says "may still name". Each group shows 20 names, then a count, and a cut list names `--plan --full-list`.
  - **Runs:** at the end of `--plan`, and last after a successful `--apply`.
- **Documentation:** update the `--full-list` help, `_cmd_upgrade`'s promises, `SAFETY.md:310` and `SECURITY_MUTATIONS.md`.

**C. Board and guide.**
- **Item title.** The decision item becomes "Decide on the optional modules listed by the upgrade to Cairn <version>." when the version matches `_SPAN_VERSION`, or "listed by this upgrade" otherwise.
- **`--apply`** ends by naming each added item and saying to present each to the Maintainer now.
- **`UPGRADE.md`** gains a last step: present those items and the available modules. Then "show the Maintainer the files `--apply` listed as still naming a moved or retired Cairn path, and fix the ones they choose".

No doctrine surface. Closeout: changelog, board row 5, close `#119`.

## Security Review inputs

- The scan reads hostile tracked files behind the guards in part B.
- An inventory entry changes only on an exact digest match, through the existing stage and apply checks; the lockfile cannot add digests.
- The version in the title must match `_SPAN_VERSION`.
- This plan adds no new refusal.

## Scope check

As accepted, with the Maintainer's addition: "Accept #119 at the heavy tier, with the optional "replaced by"". No outcome is removed. Three measured corrections:
- "current" means listed by `install_manifest()`;
- module stems match only in import and run forms, and a stem without `_` or `-` never matches;
- retired ids are checked as keys.

A project file that shares an old name is still listed, so the header says "may".

## Shown working

Run in the graph after each commit:
- **The digest test.**
- **`test_upgrade.py`:** install from `v0.10.1` using `_install_from_tag(tag=)`, as `#124` does. Commit a one-byte change to `claim-check` and a `notes.md` that names `dev/tools/run_security_verification.py`. Upgrade, then check:
  - `security-verification` is refreshed;
  - `claim-check` is kept, with a note;
  - text outside the markers is unchanged;
  - `notes.md` is listed as moved;
  - the titles of the new board items are printed.
- **`tests/test_upgrade_lists_old_paths.py`:** `--plan`, with and without `--full-list`.
  - Listed: an old path, an indented import, a Makefile `-m`, slot text, and more than 20 files.
  - Not listed: an untracked file, `dev/tools/board.py`, an archived file, `CHANGELOG.md`, and text outside a slot.
- **Hostile data:** a link out of the project whose name holds `\x1b`, an oversize file, a non-UTF-8 file and a `\x1b` name. Each is skipped with its name escaped.
- **Board offers:** two versions give two titles.
- **Retired files:** every `replaced_by` path is installed.

No test asserts the measured counts.

Temporary checks: the modflow_tools replay at `771fcf08^`, a fresh-install scan and an LHM scan. Then the prose gates.

## Plan review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-11

I read the plan at `da02403e3` against the tree. I ran no test and no upgrade. Read-only checks I did run: the 61 `_RETIRED_INSTALLS` rows, all 15 distinct `replaced_by` targets exist in `install_manifest()` (205 paths), the `_RETIRED_INSTALLS` readers (only `upgrade.py:857`, `upgrade.py:4154` and the monkeypatch at `tests/test_upgrade_removes_retired_files.py:1229` unpack by position; other tests index by `row[1]`), `tests/` is an importable package, and the cited call sites and helpers exist (`_git_in_project` 3987, `_SPAN_VERSION` 1528, `--full-list` check 5802).

**Foundations**

1. **What already exists?** The plan reuses `_git_in_project`, `_assert_safe_write`, `_read_regular_bytes`, `parse_slots`, `read_lockfile` and the reconciler; I found no existing helper that already lists files naming old paths. One gap: `_RETIRED_INVENTORY_IDS` lives in `upgrade.py`, not `config.py`, so "a key for every retired id" in `config.py` data cannot be enforced there; only the new test (which imports `upgrade`) can, and the Guards line for test 2 does not list it.
2. **Is the arc complete?** Mostly. Findings 1 to 4 below name what is missing.
3. **Is there a simpler set of changes, including fewer tests?** Not by much; the three commits are separable and each test guards a distinct harm. Finding 6 trims one thing.

**Findings**

1. **No total-bytes cap on a read-only `--plan`. (Answers Security question 1; recommend adding.)** 20,000 files x 256 KiB is a 5 GiB worst case, and the plan's own rate (2.3 s per 1,009 files) puts 20,000 files near 45 s on the cheap case, longer on a cold disk. A data repository of many 100 to 250 KiB files is exactly the adopter this reads. A second bound, say 256 MiB read in total, stopping with the same "search the rest by hand" line, costs a counter and removes the long-run harm the plan names. Add a test line to the hostile-data case for it, or state why not.
2. **The stem rule says "at the start of a line"; imports are often indented.** `import <stem>` inside a function or `try:` block, and `from <stem> import` after whitespace, are common in adopter scripts. Say whether leading whitespace is allowed (it should be: `^[ \t]*`), and add an indented case to the "Listed" test. Also say what `-m <stem>` needs on its left (a space, a quote or a line start), since `python -m test_graph_plugins` in a Makefile or a YAML step is the likeliest real hit.
3. **Base names without `_` or `-` are never matched alone, so `pulse.py` and `repo_root`-style single words slip through.** The plan's rule keeps only stems holding `_` or `-`; `pulse.py` (stem `pulse`) is therefore listed only as the full path `dev/tools/pulse.py`. An adopter script calling `python pulse.py` after `cd dev/tools` is missed. That is a defensible trade for a short generic word, but say so under "Choices" so the Maintainer sees the gap, and say the converse too: an adopter's own `repo_root.py` or `prune_intents.py` file is listed as a hit (a false positive the read-only output cannot tell apart). The text "old (retired)" is then slightly strong; consider the header "may still name".
4. **One "differs from every text" note per edited entry can print up to 29 lines on every `--stage` and `--adopt-module`.** An adopter on Windows with `core.autocrlf` has CRLF entries (Security question 3); every entry then fails the digest and gets its own note, every run, forever. Print one note listing the entry names (capped like the other groups), and say in the note that CRLF line endings are a cause. Keeping CRLF as non-matching is right: matching it would be a new write path for a platform the docs do not yet claim.
5. **Security questions 2 and 4.** (2) Name a tracked link as skipped, as planned: it is the one case where the reader can learn that a file was not checked, and the grouped cap keeps it quiet. (4) The planted one-byte selected-entry case in the upgrade test covers the overwrite harm for selected entries; the retired-entry case is covered by the existing `test_an_edited_retired_entry_is_kept_with_a_note`, but the plan changes that code (digest instead of text) so confirm that test still plants a one-byte edit and survives the change, or add a retired-entry planted case to the new test. Do not rely on it unchanged without reading it.
6. **Smaller points.**
   - `_release_entry` in `tests/test_upgrade.py` will import the tag readers from another test file. That works (`tests` is a package), but a test importing a test module is fragile under `--files` selection; consider a small `tests/_release_tags.py` helper instead, which the new digest test also imports. Moved, not copied, either way.
   - The `#124` plan adds a four-field `_RETIRED_INSTALLS` row. Whichever plan lands second must adjust that row; the plan says so for `#124` landing first but not for this plan landing first. Add one line to the `#124` coordination note, or state that this plan's implementer re-checks the table for four-field rows at commit B.
   - Part 4 hard-codes 129, 35 and 24 as "today" figures. They are marked as measured, which is fine, but no test should assert them; confirm none does.
   - `SAFETY.md:310` replacement text says the scan reads "the text files that Git tracks" but also skips lock-recorded files outside slots; say "tracked text files the lock does not own, plus the slots of those it does".

**Scope check (the reviewer's check the plan asks for).** Choice 2 (stems matched only in import and run forms, not as whole words) departs from the proposal's "module name as a whole word", on the strength of the 183-hit measurement. The measurement is sound for fresh installs; it does not measure adopter code. It still delivers the accepted outcome and the base-name rule covers the `.py` names, so I accept it as a correction, subject to finding 2 and finding 3 being stated plainly in the plan. Choices 1, 3 and 5 hold up against the code I read. Choice 6 (keep refusing a differing deselected entry) is the safe reading.

**Not checked.** I did not run the tag digests, the prototype scan, the replay, or any test, and did not read `_reconcile_generated_blocks` line by line, so the claim of 44 digests over 29 names and 0 listed on a fresh install rests on the author's probes.

## Security Review -- Claude Opus 5.5 (Security Reviewer, plan stage, heavy tier) -- 2026-12-11

```
Reviewed at: 089a8e401
```

**Tier**: heavy (the Maintainer's Decision: "Accept #119 at the heavy tier, with the optional "replaced by""); this is the one plan-stage Security Review.
**Findings**: raised

Conclusion first: the plan's guards are the right ones, and no change it makes can overwrite an entry the adopter edited or run a project program. Five findings tighten it. Two matter most: (1) a skip reason must never be an exception's own text, because `_assert_safe_write`'s messages carry the raw file name, and (2) the digest test checks only that every released text has a digest, not that every digest is a released text. A stray digest would widen what the upgrade overwrites, and no check would catch it. I agree with the Plan review's finding 1 (a total-bytes cap) and add a measurement. None needs a Maintainer decision.

**What I did.** I read the plan, `AGENTS.md` and the review rules. In the tree at `089a8e401` I read:
- `_reconcile_generated_blocks` and `_optional_modules_block` (`install.py:1383` to `1633`);
- `_release_module_tables`, `_reconcile_upgrade_inventory`, `_inventory_stage_bytes`, `_prepare_module_discovery` and `_apply_board_offers` (`upgrade.py:2574` to `2830`);
- `_run_git_sterile`, `_git_floor_met` and `_git_in_project` (`upgrade.py:3933` to `3991`);
- `_read_regular_bytes` and `_assert_safe_write` (`security.py:35` to `200`);
- `run_git`'s forms and the old-Git gate in `templates/skills/_lib/git_read.py`, lines 70 to 92 and 596 to 640;
- `test_an_edited_retired_entry_is_kept_with_a_note` and `test_an_uncommitted_inventory_edit_after_stage_stops_apply` (`tests/test_upgrade.py:3881`).

One probe ran in scratch on macOS with Python 3.12.9, then was discarded. It built one alternation from every old path and base name in `_LAYOUT_MOVES` and `_RETIRED_INSTALLS`: 227 names. That is more than the plan's filtered set, so it is a rough upper estimate. It used the plan's boundaries and timed one 256 KiB text:
- prose-like words: 28.5 ms;
- CSV numbers: 14.2 ms;
- repeated characters: about 2.5 ms.

I ran no test and no upgrade.

**Foundations**

1. **What already exists?** The plan reuses the reviewed guards: the sterile Git runner, `_assert_safe_write`, `_read_regular_bytes` with `O_NOFOLLOW` and its device/inode match, `ascii()` names, and the existing staged-bytes write with its dirty-tree check. `test_an_uncommitted_inventory_edit_after_stage_stops_apply` already guards that check for this file. Nothing else needs building.
2. **Is the arc complete?** Yes for the threats the plan names. Findings 1 to 3 close gaps in how the guards are used.
3. **Is there a simpler set of changes?** No. Moving from tags to shipped digests is itself a reduction: the engine no longer runs `git show` on the Cairn checkout during an upgrade.

**Findings** (each names what closes it)

1. **A skip reason or error text could print a raw file name (escaping).** `_assert_safe_write` raises with the path inside its message, for example `f"refusing to write through a symlinked destination: {dst}"` (`security.py`). If the scan prints `str(exc)` as a skip reason, or as the "<reason>" in "the old-path list could not be built (<reason>)", a file name holding `\x1b` reaches the terminal unescaped. The message also says "write" for a read. The same applies to the matched text: with an import form that allows leading whitespace, `match.group(0)` can hold a tab or another whitespace control character. The hostile-data cases test a link and an ESC name separately, so neither would catch this.
   - Closes it: in part 4, state that each skip reason is a fixed label the scanner chooses ("a link", "over 256 KiB", "refused by the safe read", "not UTF-8"), never exception text. The catch-all reason is `type(exc).__name__`. Each hit prints the table's name for the match, never `match.group(0)`.
   - In `test_old_path_list_reads_only_what_it_may`, give the link case a name holding `\x1b`. The existing assertion "no raw control character reaches the output" then tells the two designs apart.
2. **The digest test checks only one direction (overwrite guard).** The guard for Item 2 is "replace or remove only on an exact match with a digest Cairn ships". That guard is only as narrow as the digest set. Test 1 checks that today's renderings are in the data. Test 3 checks that every tag's renderings are in the data. Neither fails if the data holds a digest that no release and no current table ever rendered, for example one pasted from an adopter's file while debugging. The upgrade would then overwrite or remove an entry holding that text.
   - Closes it: test 3 also asserts the converse. For each name, every digest in the data is the rendering of that name by some tag from v0.7.0 on, or by today's `_MODULE_DISCOVERY`. The comment's "rows are never deleted" then means released rows. A digest for a text that was changed again before any release would fail this check and should be removed in that change.
   - This is about ten lines in a test the plan already writes. No new test file.
3. **No total-bytes bound (answers Security question 1; agrees with Plan review finding 1).** Measured above, the pattern alone takes about 14 to 28 ms per full 256 KiB text file. At the 20,000-file bound that is about 5 to 10 minutes on this Mac, before disk time, on every `--plan` and after every `--apply`. A science repository that tracks many CSV files near the cap is the likely case, and LHM is such an adopter. The harm is a stalled run that an agent may kill or retry, not a breach.
   - Closes it: count the bytes read and stop at 256 MiB in total (about 15 to 30 s at the measured rate), with the same "search the rest by hand" line as the file bound.
   - A direct read of the counter at code review settles it. No permanent test is needed, since a planted case would need more than 256 MiB of files.
4. **The Git form is not one the helper allows below Git 2.45 (robustness).** The plan calls `_git_in_project(target, ["ls-files", "-s", "-z"], ...)`. `run_git` refuses any form outside `_old_form_allowed` when Git is older than 2.45.0 (`git_read.py:606`). `("ls-files", "-s", "-z")` is not in that list, but `("ls-files", "-z", "--cached", "--stage")` is, and it gives the same output. With the planned form, an adopter on an older Git gets only "could not tell" in place of the list. That fails safe, but it fails for no reason.
   - Closes it: use `["ls-files", "-z", "--cached", "--stage"]`. `ls-files` reads only the index and fetches no object, so the lazy-fetch floor does not apply to it.
5. **The guide tells the agent to edit files whose names are project data (scope of action).** The new `install/UPGRADE.md` paragraph says "Then fix the files `--apply` listed". The list can name any tracked file: vendored code, a data set's notes, files someone else maintains. In a cloned repository the names themselves are chosen by whoever wrote the repository. An agent following the guide would edit adopter files outside Cairn's own, unasked.
   - Closes it, exact words for that sentence: "Then show the Maintainer the files `--apply` listed as still naming a moved or retired Cairn path, and fix the ones they choose: use the new path or the replacement it shows, or remove the reference."
   - The rest of the paragraph stands.

**Smaller points** (no finding; each settles by a direct read at code review)
- Decode names from `ls-files -z` with `os.fsdecode`, so a non-UTF-8 name still opens on POSIX and prints through `ascii()` as escapes.
- `_read_regular_bytes` returns `None` for a tracked file missing from the working tree (deleted, or excluded by a sparse checkout). Skip it silently. The plan lists refusals but not this case.
- The `--adopt-module` path (`_prepare_module_discovery`) gains the refresh too. It writes without a stage, but the exact-digest rule means an uncommitted edit inside an entry makes it differ, so the entry is kept. No new risk.

**Answers to "Questions for the Security Review"**

1. See finding 3: add a 256 MiB total. The "the adopter already cloned it" argument covers disk use, not the run time of every later `--plan`.
2. Name a tracked link as skipped, as planned. It tells the reader a file went unchecked. The index mode is only a hint, so `_assert_safe_write` must still run on every name, including mode `100644` entries that are links on disk. The plan already does this. Use finding 1's escaping for the link name.
3. Yes. Exact bytes from the opening marker to the end of the closing marker line is the right unit. It is exactly the `block` the reconciler already slices (`install.py`, `block = body[opener_start:block_end]`), so test and engine hash the same thing. A CRLF entry keeps its `\r` on every line but the last, never matches, and is kept with a note. That fails safe. Normalizing line endings would write LF text into a CRLF file. The Plan review's finding 4 (one combined note) is the right fix for the noise.
4. The planted one-byte change in the selected `claim-check` entry tells "refresh on exact digest" apart from "refresh any differing entry", so it covers the new overwrite path. For retired entries, `test_an_edited_retired_entry_is_kept_with_a_note` plants an edit through `--stage` and `--apply`. It asserts the note's prefix "the retired inventory entry coordination-tiers is kept", which the plan's rewording keeps, and the kept text. It reads no tag, so it survives the change unchanged and no second planted case is needed.

**Threat check for items 3 and 4.** The version in the title is the stage metadata's printable `new_version`, used only on a full `_SPAN_VERSION` match. The printed titles are Cairn's own text and module names from `_MODULE_DISCOVERY`. Neither takes project input.

**Not checked:** the planned code and tests (none exist yet), the digest figures, the modflow_tools replay, Windows and Linux, Git older than 2.45 (finding 4 rests on reading `git_read.py`, not on a run), and how an agent acts on the printed list.

## Response -- Claude Opus 5.5 (plan author) -- 2026-12-11

All findings in both reviews are accepted. The plan body above carries each disposition (shortened later to the template's length); nothing in the reviews is edited. I checked one claim against the code: `git_read.py:92` lists `("ls-files", "-z", "--cached", "--stage")` as an allowed old-Git form. I ran no test, no upgrade and no new probe.

**Plan review (`089a8e401`).**
1. **Total-bytes cap.** Accepted, with the Security Review's figure: reading stops at 256 MiB in total, as well as at 20,000 files (part B). No permanent test plants it, because that would need more than 256 MiB of files; the Security Review agrees a direct read of the counter at code review settles it.
2. **Indented imports and `-m`.** Accepted. Part B now allows indented `import` lines and whitespace or a quote before `-m`. The "Listed" test gains an indented import and a Makefile `python -m test_graph_plugins`.
3. **Single-word stems and same-named adopter files.** Accepted as a stated choice (Scope check). The header now reads "may still name".
4. **One note per edited entry.** Accepted. Part A now prints one note per run naming every kept entry, capped at 20, and naming CRLF line endings as a likely cause. CRLF entries still never match.
5. **Security questions 2 and 4.** Tracked links stay named as skipped. The Security Review read `test_an_edited_retired_entry_is_kept_with_a_note`: it plants an edit through `--stage` and `--apply`, reads no tag, and asserts a prefix the rewording keeps, so it survives unchanged and no second planted case is added.
6. **Smaller points.**
   - The tag readers move to a helper module, `tests/_release_tags.py`, imported by the digest test and `tests/test_upgrade.py` (planned symbols, part A, Proposed paths).
   - `#124` coordination now covers both landing orders, and Commit B re-reads the table for four-field rows.
   - No test asserts the 129, 35, 24, 44 or 29 figures; they are measurements in the plan only.
   - The `SAFETY.md` text now says it reads tracked files the lockfile does not record, plus the slots of those it does.
   - Foundation 1: test 2's Guards line now names `install._scaffold.upgrade._RETIRED_INVENTORY_IDS`, and the data row in the planned symbols says the test enforces the key rule.

**Security Review (`cebc31f2b`).**
1. **Escaping.** Accepted. Part B now says every skip reason is a fixed label, the catch-all names only `type(exc).__name__`, and each hit prints the table's name, never `match.group(0)`. The hostile-data link case now has a name holding `\x1b`.
2. **Digest test, both ways.** Accepted. Test 3 now also checks that every digest in the data is a rendering by some tag or by today's table, and the data comment's "never deleted" means released rows. Without tags the whole of test 3 skips and says so, so a checkout without tags does not run this converse check; certification runs from Cairn's checkout, which has them.
3. **Total bytes.** Accepted; see Plan review item 1.
4. **Git form.** Accepted: `["ls-files", "-z", "--cached", "--stage"]`.
5. **Scope of action in the guide.** Accepted, with the exact words given: the agent shows the Maintainer the listed files and fixes the ones they choose.
- **Smaller points.** Accepted: names are decoded with `os.fsdecode`; a tracked file missing from the working tree (`None` from the safe read) is skipped silently.

**Status.** No finding needs a Maintainer decision, and no accepted outcome is removed, so the plan moves to ready-to-implement.

## Implementation evidence — Codex — 2026-12-11

Commit `f0200893e` uses the shipped inventory digests. The first Mac graph run passed 207 tests and failed the new v0.10.1 integration case. That case tried to check inventory before applying the layout migration. Commit `d59e54ce6` fixed the fixture, and the corrected case passed in the next graph run.

The new digest file passed all three cases with no skips on Mac and Linux under Python 3.13.13 and on Windows ARM64 under Python 3.13.17. Each host had the release tags. The Linux and Windows runs used clean disposable copies at `2f0e4c3c9`, each with its normal environment check. Commit `05753de49` classified the file as system-independent. The roster check passed and the file remains required on Mac.

Commit `7d8fc959b` adds the old-path report. On Mac with Python 3.13.13, the graph recorded `tests/test_upgrade.py`, `tests/test_upgrade_lists_old_paths.py` and `tests/test_upgrade_removes_retired_files.py` green after 313 passes in 307.81 seconds. It reused the green digest file.

Three disposable public `--plan --full-list` checks used the report from Part B. A fresh solo-greenfield install listed no references. The modflow_tools copy at `771fcf08^1` listed 36 file rows, including both expected references. The LHM copy started at `6a25b1bc`. It needed four old files from its own index and the installer’s printed ancestry reconciliation. I committed only the updated lock in the disposable copy at `51c56555b`. The reconciled scan listed 19 file rows, including all four expected references. The adopter copies omitted files outside the replay fixture, including archives and measurement data. I did not change either adopter's source checkout.

Commit `03f54ba75` reports the Onboarding items actually added. On Mac with Python 3.13.13, the graph recorded `tests/test_upgrade.py`, `tests/test_module_board_offers.py` and `tests/test_onboarding_seed_roster.py` green after 247 passes in 291.36 seconds. It reused the green digest file. The coverage comparison `f0200893e^ 03f54ba75` exited 0. I ran no whole-graph update.

## Code review -- GPT-6.2 Sol (Reviewer) -- 2026-12-11

Two old-path report cases need correction. I reviewed `0feed7ea8` against
the accepted proposal and reproduced both through `upgrade --plan --full-list`
on macOS with Python 3.13.13.

**Foundations**

1. **What already exists?** The scan reuses the bounded Git and file readers
   and the slot parser from the earlier one-path scan. The inventory and
   Onboarding changes extend their existing renderers and writers.
2. **Is the arc complete?** With the findings below open, the recorded graph
   evidence covers an exact-match refresh, preservation of edited selected
   and retired entries, and agreement between the new board titles and output.
   I checked the 20,000-file and 256 MiB limits in the reader.
3. **Is there a simpler set of changes?** The historical tag reader moved to
   tests and the engine uses the shipped table directly. I found no existing
   scan that covers these catalogs. The focused plan test can cover both fixes.

**Findings**

1. **An old tool can be missed in a comma-separated import.** In the same
   tracked fixture, `import test_graph_plugins` was listed and
   `import os, test_graph_plugins` was omitted. The import branch in
   `install/_scaffold/upgrade.py` at line 5561 stops at the first module.
   Recognize later modules in the same import and add the example to
   `tests/test_upgrade_lists_old_paths.py`.
2. **A historical plan can point to a path it marks removed.**
   `--plan --to v0.10.1 --full-list` marked the installed
   `security_verification.py` as removed upstream and then told
   `notes.md` to use it. The scan uses the running manifest at line 5531.
   Qualify the advice by the selected source and check that a historical plan
   gives no replacement advice for a destination absent from that source.

**planned symbols checked:** `_RELEASED_INVENTORY_DIGESTS`,
`_RETIRED_INSTALLS`, `_old_path_names`, `_old_path_lines`,
`_render_module_inventory`, `reconcile_generated_blocks`,
`optional_modules_block`, `_apply_board_offers`, the moved tag readers,
and the deletion of `_rendered_inventory_entry`. The promoted functions and
`cmd_upgrade` have `Promises:` blocks. I found no changed function newly
called from another production module under a private name. I compared the
test fixtures with the existing upgrade fixtures and read the available
`code_map.py --recommend` leads. The map hit its analysis limit.

I read the saved graph evidence and the changed test guards. I did not rerun
the graph, repeat the adopter replays, or run a native check on another host.

## Evidence added during code revision — Codex — 2026-12-11

The modflow_tools inventory replay passed with Cairn at `03f54ba75` in a disposable checkout whose only tag was `v0.11.0`. I used the inventory and selected roster from `771fcf08^1`, with a one-byte edit to the `claim-check` entry. Reconciliation removed the retired `incident-trackers` entry, refreshed the `security-verification` path, and preserved the edited entry byte for byte with a note. I ran the reconciler directly. The tagged upgrade through the public command is recorded above.

The fixes for both code review findings first ran at disposable commit `9bfd6c5d1`. On macOS under Python 3.13.13, the graph recorded both cases in `tests/test_upgrade_lists_old_paths.py` green in 82.80 seconds. Both required environment check files also passed, with 10 cases in 2.51 seconds. Commit `6a692407b` brought the matching fixes into `0.11.1-dev` after the other session committed its edits to `install/_scaffold/upgrade.py`.

## Implementation closeout — Codex — 2026-12-11

Upgrades refresh entries whose bytes match a shipped digest and preserve edited entries. The upgrade reports old references in tracked project files and names the Onboarding items it added. The adopter replays and the three-host digest check are recorded above.

Commit `6a692407b` closes both code review findings. The report matches later names in a comma-separated import. It checks the selected Cairn catalog before suggesting a replacement, and withholds replacement claims when the staged symbolic reference cannot establish the source.

On the shared branch at `6a692407b`, the Mac graph recorded 244 passes, zero skips and zero failures in 355.87 seconds using Python 3.13.13. The three files were `tests/test_upgrade_lists_old_paths.py`, `tests/test_upgrade.py` and `tests/test_upgrade_layout_migration.py`. The coverage comparison `6a692407b^ 6a692407b` exited 0. I ran no whole-graph update.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| implement | gpt-6.2-sol | high | 411 | 9066400.4 | 932.9 s | unknown | none |
| plan revision | claude-opus-5-5 | high | 6 | 504564.2 | none | unknown | none |
| security review | claude-opus-5-5 | high | 36 | 4866906.6 | none | unknown | none |
| plan review | claude-opus-5-5 | high | 28 | 2300926.6 | none | unknown | none |
| plan authoring | claude-opus-5-5 | high | 128 | 12104058 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-11-claude-upgrade-leftovers.md&#58; proposal | claude-opus-5-5 | high | 45 | 3260891.4 | none | unknown | none |
| archive | gpt-6.2-sol | high | 6 | 178646.8 | none | unknown | none |
| closeout | gpt-6.2-sol | high | 3 | 92540 | none | unknown | none |
| revise-code | gpt-6.2-sol | high | 85 | 2357884 | 373.7 s | unknown | none |
| code-review | gpt-6.2-sol | high | 59 | 1230513.2 | none | unknown | none |
| plan authoring | claude-sonnet-5-5 | medium | 10 | 373058.4 | none | unknown | none |

Commits: 17 before the archive commit (changed the plan or name it).
