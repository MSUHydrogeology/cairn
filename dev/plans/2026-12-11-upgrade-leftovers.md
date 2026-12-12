# Plan: Report and clear what an upgrade leaves behind

<!-- claim-check-allow: dev/tools/test_graph_run.py, dev/tools/run_security_verification.py, dev/tools/test_graph_plugins.py, dev/tools/evolution_infer.py, dev/tools/repo_root.py, dev/tools/content_scan_runner.py, dev/tools/prune_intents.py, dev/tools/prune_reflections.py, dev/tools/skill_copy_receipts.py, dev/tools/pulse.py, dev/tools/test_coupling.py, dev/tools/test_graph_matlab_runner.m, dev/collaboration_agreement.md, dev/modules/coordination-tiers.md, dev/modules/testing-discipline.md, dev/measurement/archive/.gitkeep, dev/tools/security_verification.py, dev/tools/test_graph_certify.py, dev/tools/test_graph_coverage.py, dev/tools/test_graph_roster.py, dev/tools/test_graph_environment.py, dev/tools/test_graph_plugin.py, dev/tools/test_graph_matlab.py, dev/NEXT_SESSION.md -->

**Source proposal**: [dev/proposals/archive/2026-12-11-claude-upgrade-leftovers.md](../proposals/archive/2026-12-11-claude-upgrade-leftovers.md)
**Status**: ready-to-implement
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (the scaffold engine and installer data are high-risk); `dev/agent_collaboration.md` > "Review rules" (a new refusal needs its threat named; this plan adds none), "Working tree and commits" (functional prose by exact replacement), "Verification" and "Cairn Plain Language"; `dev/rules/testing.md`

## Build summary

After an upgrade, Cairn lists the project's own files that still name a moved or retired Cairn path, refreshes or removes its own unedited module entries from shipped digests instead of release tags, names the release in the optional-modules item, and tells the agent to present each new board item.

**In short.**
- **Item 1, the old-path list.** `upgrade --plan` and a successful `--apply` print the tracked files that still name an old Cairn path, with the new path, or "retired" and what replaced it. The list is read-only. It reads no untracked file, follows no link, and skips Cairn's own records and history. It stops after 20,000 files or 256 MiB read. At most 20 files are printed; `--plan --full-list` prints all of them.
- **The "replaced by" field (the Maintainer's addition).** `_RETIRED_INSTALLS` rows gain a fifth field. It is filled for the 24 of 61 retired paths that have a replacement, for example `dev/tools/test_graph.py run` for `dev/tools/test_graph_run.py`.
- **Item 2, module entries.** `install/_scaffold/config.py` gains `_RELEASED_INVENTORY_DIGESTS`: 44 SHA-256 digests over 29 module names, one for each entry text a release from v0.7.0 on rendered. The upgrade stops reading tags. A retired entry that matches a digest is removed. A selected entry that matches an older digest is replaced by today's text. Any other entry is kept byte for byte, with a note.
- **Item 3, the decision title.** An upgrade's item reads "Decide on the optional modules listed by the upgrade to Cairn <version>." An install keeps "Decide on optional modules."
- **Item 4, presenting offers.** `--apply` ends by naming each Onboarding item it added and saying to present each one to the Maintainer now. `install/UPGRADE.md` gains that as the last workflow step, followed by fixing the listed files.
- **Tests.** One new data test for the digests. One new upgrade test for the list, and one parameterized case in the hostile-data tests. One real upgrade from a v0.10.1 install for the refresh, including a planted one-byte edit. One extended board-offer test.

## What exists

Read at `92d0cdce2` on macOS with Python 3.12. I ran three read-only probes:
- one over the installer tables;
- one over the Cairn tags;
- one scan prototype in scratch, run over a fresh `collaborative-team` install from this tree and over Cairn's own tree.

I ran no test and no upgrade.

**Item 1: old paths.**
- `_LAYOUT_MOVES` in `upgrade.py` holds 69 rows `(owner, old_src, old_dst, verbatim, new_src, new_dst)`. `_RETIRED_INSTALLS` in `config.py` holds 61 rows `(src, dst, verbatim, digests)`.
- Together they name 129 distinct old paths: 68 moved and 61 retired. The one move whose new path is itself retired is `tools/evolution_infer.py`, which therefore reads as retired.
- **Current destinations.** These come from `install_manifest()`, the whole published catalog, plus `_OPTIONAL_TEMPLATES`. That gives 205 + 1 paths. No old path is a current destination.
  - The review's figure of 4 came from `LAYOUT_INSTALLS`. That table keeps rows for retired modules (`dev/tools/evolution_infer.py`, the incident pages, `dev/measurement/archive/.gitkeep`) and lacks the test-graph package files.
  - Because of that gap, `test_graph_matlab_runner.m` looked like a retired base name, though a current file has that name.
- **Name sets under the Response's rules.** 35 old base names and 24 module stems. Examples: `test_graph_run.py`, `run_security_verification.py`, `repo_root.py`; `test_graph_plugins`, `verify_stems`.
- **Module stems as bare words flood (measured).** In the current `templates/` and `install/_scaffold/`, `repo_root` appears 183 times as a bare word: it is a current function, `from tool_startup import repo_root`. `prune_intents` is a current function in `_session/handoff.py`, and `test_graph_roster` is a current `pyproject.toml` key.
  - With bare-word stems, a fresh install's `dev/tools/claim_check.py` was a hit, and so would be any adopter script that calls `repo_root()`.
  - With stems matched only as `import <stem>`, `from <stem> import` or `-m <stem>`, nothing in a fresh install is listed.
- **Prototype figures.**
  - Fresh `collaborative-team` install, 226 tracked files: 162 read, **0 listed**.
  - Cairn's own tree: 1,009 read, 75 listed (open proposals, evidence and strategy notes that cite old paths on purpose), in 2.3 s.
- **The v0.9.1 scan** (`_old_plan_path_lines`, `aa01d0356`, removed in `b218efc09`) had the same bounds:
  - files from `git ls-files` (it also read untracked ones);
  - `_assert_safe_write` before `_read_regular_bytes(limit=256 KiB)`, so a link out of the project or an oversize file is named and never read;
  - NUL bytes treated as binary;
  - names through `ascii()`;
  - slot hits labelled with `parse_slots`.

  Its Git call used `_git_read_helper().run_git`. Today `_git_in_project` (`upgrade.py:3987`) is the sterile form: it overrides `core.fsmonitor` and `core.hooksPath`, so no project program runs. The new scan uses it.
- **Advisory call sites.** `--plan` and a successful `--apply` already end with `_documentation_plan_move_lines` and `_architecture_review_move_lines` (`upgrade.py:6089`, `6212`). The `#124` plan adds `_rules_md_lines` at the same places.
- **`--full-list`** is accepted by `--plan` and `--stage` and refused with `--apply` (`upgrade.py:5802`). The guide does not mention it.
- **`install/SAFETY.md:310`** still describes the removed documentation-plan scan in its second sentence.

**Item 2: module entries.**
- `_reconcile_upgrade_inventory` (`upgrade.py:2639`) passes `_reconcile_generated_blocks` (`install.py:1453`) a map from each retired name to the entry texts rendered by each tag's table. `_release_module_tables` reads that table from every `v0.*` tag at or after v0.7.0 with `git show`.
- A selected entry is kept whatever it holds (the `if name in selected` branch). A deselected entry that differs from today's text refuses the whole stage. This plan does not change that branch.
- Its callers are `_inventory_stage_bytes` (`--stage`) and `_prepare_module_discovery` (`--adopt-module`). Both get the new behaviour.
- **Tag measurements.** This checkout has 8 tags from v0.7.0 on. Every release rendered the inventory line the same way: `install.py` at v0.7.0, v0.8.0, v0.9.0, v0.10.0 and v0.11.0 holds the identical f-strings.
  - Distinct renderings: 44 over 29 names, for example 4 for `security-verification`, 3 each for `python-security` and `portable-security-sweeps`, 2 for `coordination-tiers` and 2 for `testing-discipline`.
  - Today's rendering of every current module is among them. Nothing is unreleased at `92d0cdce2`.
- **Two retired ids have no digest at all.** `fold-back-ledger` and `lifecycle-metrics` are in `_RETIRED_INVENTORY_IDS`, but neither is in the table of any tag from v0.6.0 on. The Response's check "every retired id has at least one digest" would therefore fail on today's data (see Scope check).
- `security-verification` names `dev/tools/run_security_verification.py` from v0.9.1 to v0.10.1, and `dev/tools/security_verification.py` at v0.11.0.
- The modflow_tools replay input exists locally: `771fcf08^:dev/modules/README.md` holds 16 entries with lock version 0.11.0, and its `security-verification` entry still names the old tool.
- **Tests that read tags today.** `tests/test_upgrade.py` `_release_entry` uses `u._release_module_tables` and `u._rendered_inventory_entry`, and the 0.7 tests install from the `v0.7.0` tag.

**Items 3 and 4: the board.**
- `_optional_modules_block(names)` (`install.py:1383`) has one fixed title. `_apply_board_offers` (`upgrade.py:2787`) writes blocks and returns ledger tokens, including tokens for items it found already on the board and did not write.
- `new_lock["cairn_version"]` comes from the stage metadata's `new_version`, which `--apply` already requires to be printable (`upgrade.py:4129`). `_SPAN_VERSION` (`upgrade.py:1528`) is the existing `major.minor[.patch]` pattern.
- `_apply_upgrade` ends with "Applied N file(s)..." and `BOARD_POINTER` (`upgrade.py:4733`).

**Planned symbols.**

| Symbol | Job |
|---|---|
| `_RELEASED_INVENTORY_DIGESTS` (`install/_scaffold/config.py`) | New data: `dict[str, tuple[str, ...]]`, module name to the SHA-256 hex of each inventory entry a release from v0.7.0 on rendered, oldest first. A key for every id in `upgrade.py`'s `_RETIRED_INVENTORY_IDS` (checked by the test, which imports both); empty only for the two no release rendered. New, because no table holds rendered text today. |
| `_RETIRED_INSTALLS` (`install/_scaffold/config.py`) | Extended: each row gains a fifth field, `replaced_by`, a current path with an optional subcommand, or `None`. Extends the existing table, as the Decision asks. |
| `_render_module_inventory` (`install/_scaffold/install.py`) | Extended with a keyword `table` (default `_MODULE_DISCOVERY`), so the digest test renders an old tag's table with the installer's own renderer. Replaces `upgrade.py`'s `_rendered_inventory_entry`, a second copy of the same four lines, which is deleted. |
| `_reconcile_generated_blocks` (`install/_scaffold/install.py`) | Extended: the values of `retired_inventory` become digests rather than texts, and a new keyword `released_inventory` (digests by name) turns on the refresh of a selected entry. With neither keyword, as at install, nothing changes. |
| `_reconcile_upgrade_inventory` (`install/_scaffold/upgrade.py`) | Changed: drops its `cairn_root` argument and passes the digests from `_RELEASED_INVENTORY_DIGESTS`. |
| `_release_module_tables`, `_module_table_from_source` | Moved out of `upgrade.py` into a new test helper, `tests/_release_tags.py`, which the digest test and `tests/test_upgrade.py` both import. Only the tag check needs them now. Moved, not copied. |
| `_optional_modules_block` (`install/_scaffold/install.py`) | Extended with a keyword `version`. When it fully matches `_SPAN_VERSION`, the title names the upgrade. Otherwise it reads "listed by this upgrade". With no version (install) it is unchanged. |
| `_apply_board_offers` (`install/_scaffold/upgrade.py`) | Changed return: `(tokens, titles)`, where `titles` are the bold titles of the blocks it wrote, in order. Its one caller prints them last. |
| `_old_path_names` (`install/_scaffold/upgrade.py`) | New private helper: build one compiled pattern and a label for each name from `_LAYOUT_MOVES`, `_RETIRED_INSTALLS`, `install_manifest()` and `_OPTIONAL_TEMPLATES`. Reads no file. |
| `_old_path_lines` (`install/_scaffold/upgrade.py`) | New private helper: return the report lines for the project's tracked files that still name an old Cairn path. Read-only; never raises. |

`_install_07_from_tag` in `tests/test_upgrade.py` becomes `_install_from_tag(tmp_path, tag="v0.7.0")`. That is the same change the `#124` plan makes, so whichever plan lands second reuses it.

No new public function or class.

## The work

Three commits, in this order. Each leaves its named tests passing.

- **Commit A, module entries:** parts 1 and 2, the digest test and the release line.
- **Commit B, the old-path list:** parts 3 and 4 and their tests.
- **Commit C, the board and the guide:** parts 5 and 6 and the board-offer test.

The implementer claims each commit's paths before editing.
- The `#124` plan (`2026-12-11-retire-rules-md.md`) edits `config.py` (it adds a `_RETIRED_INSTALLS` row), `upgrade.py` (the same three advisory call sites), `install/UPGRADE.md` and `tests/test_upgrade.py` (`_install_from_tag`).
- The `shorter-session-start` and `graph-persisted-facts-cache` plans edit `config.py`.
- Read `intent.py list` and `git log` on each shared file first, and serialize commits.
- If `#124` lands first, its `RULES.md` row gets `None` as its fifth field: its own note names the three new homes. If this plan lands first, the `#124` implementer adds that `None`. Either way, the implementer of Commit B re-reads the table for four-field rows before committing.

### 1. Shipped digests replace the tag read (Commit A, engine and data)

- **`install/_scaffold/config.py`.** Add `_RELEASED_INVENTORY_DIGESTS` after `_MODULE_DISCOVERY`.
  - Fill it from the tag check in part 2: for each tag from v0.7.0 on, render each name with `_render_module_inventory([name], table=tag_table)` and hash the UTF-8 bytes.
  - That gives 44 digests over 29 names. `fold-back-ledger` and `lifecycle-metrics` get `()`.
  - A comment says:
    - what a digest is: the SHA-256 of one entry from its opening marker to its closing marker, with no line ending after it;
    - that the upgrade replaces or removes an entry only on an exact match;
    - that a change to a `_MODULE_DISCOVERY` text needs its new digest added in the same change, and the test names the line to add;
    - that rows are never deleted.
- **`install/_scaffold/install.py`.**
  - **`_render_module_inventory(modules, *, table=None)`** reads `table or _MODULE_DISCOVERY`.
  - **`_reconcile_generated_blocks`**, for `kind == "inventory"` only:
    - a retired entry leaves when `sha256(block)` is in `retired_inventory[name]`. Otherwise it is kept, with today's note, reworded to "matches no Cairn release's text";
    - a selected entry equal to today's text stays;
    - a selected entry whose digest is in `released_inventory[name]` is marked for refresh, and the rebuild loop writes today's text in its place;
    - any other selected entry stays byte for byte. One note per run names all of them, at most 20 names, then a count: "these inventory entries differ from every text Cairn rendered for them, so they are kept as they are: <names>. If you did not edit them, CRLF line endings are a likely cause."
  - The note prints only when `released_inventory` is given, that is, on the upgrade and adoption paths, never at install. Docstring and promise lines change to match.
- **`install/_scaffold/upgrade.py`.**
  - `_reconcile_upgrade_inventory(text, modules)` builds both maps from `_RELEASED_INVENTORY_DIGESTS` and calls the reconciler. Its two callers drop the `cairn_root` argument.
  - Delete `_release_module_tables`, `_module_table_from_source`, `_rendered_inventory_entry` and `_RELEASE_TAG` (used only by the tag reader).
- **Inventory not staged (Response item 7).** When `_inventory_stage_bytes` returns early because the planned kind is `review-only` or `directory-blocked`, it first prints one note to stderr:

  > note: dev/modules/README.md was not reconciled, so retired or out-of-date module entries may remain; resolve that file, then re-run --stage.

- **Docstrings.** `_inventory_stage_bytes` says retired entries match shipped digests, not tags, and that an unedited older entry is refreshed.

### 2. The digest test and the release line (Commit A)

- **`tests/test_upgrade_inventory_digests.py`** (new; matches the `test_upgrade_*` workflow tier).
  - The two moved tag readers go in `tests/_release_tags.py`, a helper module, not a test file. They use plain `git` through `subprocess` on Cairn's checkout, since a test needs no engine launcher.
  - Guards: `install._scaffold.config._RELEASED_INVENTORY_DIGESTS`, `install._scaffold.config._MODULE_DISCOVERY`, `install._scaffold.upgrade._RETIRED_INVENTORY_IDS` and `install._scaffold.install._render_module_inventory`.
  - Three tests:
    1. **Every current entry has its digest.** For each name in `_MODULE_DISCOVERY`, the digest of `_render_module_inventory([name])` is in the data. On failure the message prints `"<name>": (..., "<digest>")`, the line to add. This check fails in the commit that changes the text, before any tag.
    2. **Every retired id is a key.** Each id in `_RETIRED_INVENTORY_IDS` is in the data, and the values are 64-character lowercase hex.
    3. **The tags agree, both ways.** For each tag from v0.7.0 on, every rendered entry's digest is in the data, and an empty value belongs to a name no tag rendered. Conversely, every digest in the data is the rendering of that name by some tag from v0.7.0 on or by today's `_MODULE_DISCOVERY`, so no stray digest widens what the upgrade overwrites. "Rows are never deleted" in the data comment then means released rows: a digest for a text changed again before any release is removed in that change. With no `v0.*` tags (a ZIP or shallow clone) it calls `pytest.skip("no v0.* release tags in this checkout; the tag check did not run")`, so the skip and its reason show in the run.
- **`tests/test_upgrade.py`**: `_release_entry` imports the tag reader from `tests/_release_tags.py` and renders with `_render_module_inventory(..., table=...)`.
- **`pyproject.toml`**: add `test_upgrade_inventory_digests` to `system_independent` (pure data; no other host adds anything). Run `test_graph.py roster check`.
- **`dev/release/RELEASE_PROCESS.md`**, one line after the "Retired files" paragraph:

  > **Module inventory digests.** Before the cut, run `python -B dev/tools/test_graph.py run --files tests/test_upgrade_inventory_digests.py`; if it names a module, add the digest it prints to `_RELEASED_INVENTORY_DIGESTS` in `install/_scaffold/config.py`.

  No shipped file points at it.

### 3. Retired paths name their replacement (Commit B, data)

`_RETIRED_INSTALLS` rows become `(src, dst, verbatim, digests, replaced_by)`. The comment above the table describes the field: a current path, optionally followed by a subcommand, that does the retired file's job; `None` when nothing does. The two unpack sites (`upgrade.py:857`, `upgrade.py:4154`) and the monkeypatched row in `tests/test_upgrade_removes_retired_files.py:1229` gain the field. Index-based readers are unaffected.

Values, from each retiring commit (every path checked to be in `install_manifest()` today):

| Retired `dst` | `replaced_by` | Basis |
|---|---|---|
| `dev/tools/repo_root.py`, `tools/repo_root.py` | `dev/tools/tool_startup.py` | `915c7025a` renamed it |
| `dev/tools/content_scan_runner.py`, `scripts/content_scan_runner.py` | `dev/tools/content_scan.py` | `60a0c9680`, one content-scan tool |
| `dev/collaboration_agreement.md` | `dev/agent_collaboration.md` | `2cc6b260f`; its roster slot moved there |
| `dev/modules/coordination-tiers.md` | `dev/modules/work-intents.md` | `_MODULE_SUCCESSORS` |
| `dev/modules/testing-discipline.md` | `dev/modules/test-graph.md` | `_MODULE_SUCCESSORS` |
| `dev/tools/prune_intents.py`, `tools/prune_intents.py` | `dev/tools/intent.py prune` | `6c6073bcf` |
| `dev/tools/prune_reflections.py`, `tools/prune_reflections.py` | `dev/tools/session.py session-end --handoff` | `6c6073bcf` |
| `dev/tools/skill_copy_receipts.py` | `dev/tools/_session/skill_copies.py` | `1502f7851` |
| `dev/tools/test_graph_run.py` | `dev/tools/test_graph.py run` | `b5a93ad02` |
| `dev/tools/test_graph_certify.py` | `dev/tools/test_graph.py certify` | `b5a93ad02` |
| `dev/tools/test_graph_coverage.py` | `dev/tools/test_graph.py coverage` | `b5a93ad02` |
| `dev/tools/test_graph_roster.py` | `dev/tools/test_graph.py roster` | `b5a93ad02` |
| `dev/tools/test_graph_environment.py` | `dev/tools/_test_graph/languages/python/environment.py` | `b5a93ad02` |
| `dev/tools/test_graph_plugins.py` | `dev/tools/_test_graph/core/plugins.py` | `b5a93ad02` |
| `dev/tools/test_graph_plugin.py` | `dev/tools/_test_graph/languages/python/plugin.py` | `eb0ec6071`, a `git mv` |
| `dev/tools/test_graph_matlab.py` | `dev/tools/_test_graph/languages/matlab/runner.py` | `85b47b156`, a `git mv` |
| `dev/tools/test_graph_matlab_runner.m` | `dev/tools/_test_graph/languages/matlab/test_graph_matlab_runner.m` | `85b47b156` |
| `dev/tools/pulse.py` | `dev/tools/meter.py` | `d552c2801` |
| `scripts/test_coupling.py`, `dev/tools/test_coupling.py` | `dev/tools/test_graph.py coupling` | `b13495cda` |

That is 24 rows. The other 37 are `None`: the incident-tracking files and `evolution_infer.py`, `verify_stems.py`, the fold-back files, `dev/NEXT_SESSION.md`, the lifecycle-metrics files and the onboarding helper. Their retiring commits name no replacement.

**`dev/release/RELEASE_PROCESS.md`**, in the "Retired files" paragraph: "Add a row for each template..." gains "and its replacement, or `None`". This is a change to a release-procedure rule and is listed in the commit body.

### 4. The old-path list (Commit B, engine)

**`_old_path_names()`** builds three kinds of name from the tables at run time. Current destinations are `install_manifest()` plus `_OPTIONAL_TEMPLATES`.

1. **Full old paths.** Each `old_dst` of `_LAYOUT_MOVES` and each `dst` of `_RETIRED_INSTALLS` that is not a current destination (129 today).
   - Left boundary: the start of the text, or a character that is not a letter, digit, `_`, `.`, `/` or `-`, with an optional `./` before the path.
   - Right boundary: not followed by a letter, digit, `_`, `/` or `-`.
   - So `tools/board.py` matches in "see tools/board.py." and "./tools/board.py", but not inside `dev/tools/board.py` or `tools/board.pyc`.
2. **Old base names** (35 today). A name is kept only when:
   - its row's base name changed or was retired;
   - no current destination has that base name;
   - its stem holds `_` or `-`.

   It matches with the same right boundary, and may follow a `/`.
3. **Old module stems** (24 today). The stem of each such `.py` name that no current `.py` destination has. It is matched only in three forms, for the reason measured under What exists:
   - `import <stem>` after only spaces or tabs on its line (`^[ \t]*`, so an indented import counts);
   - `from <stem> import`, with the start of a line or a space or tab before `from`;
   - `-m <stem>`, with the start of a line, a space, a tab or a quote before `-m` (a Makefile or YAML step counts).

   A stem with no `_` or `-`, such as `pulse`, is never matched alone (see Choices).

The pattern is one compiled alternation, longest names first. A full path therefore wins over its own base name at the same place, and each file is read in one pass. Every name passes through `re.escape`, and no project text enters the pattern.

Each name maps to one label:
- `moved to <new_dst>`, when `_LAYOUT_MOVES` gives a new path that is current;
- otherwise `retired`, or `retired; replaced by <replaced_by>` when any row for it has one.

A base name or stem takes its rows' label. If rows sharing a base name ever disagree, their labels are joined with " or ". None do today.

**`_old_path_lines(target, *, full_list=False)`**, read-only. It never raises: any unexpected error gives one line, "the old-path list could not be built (<type(exc).__name__>); search by hand", and the exit code does not change. No exception's own text is ever printed, since `_assert_safe_write`'s messages carry the raw path.

- **Listing.** `_git_in_project(target, ["ls-files", "-z", "--cached", "--stage"], 32 MiB)`, the form `git_read.py` also allows below Git 2.45. A result that cannot tell gives one line with a fixed reason. Names are decoded with `os.fsdecode`, so a non-UTF-8 name still opens and prints escaped.
  - Tracked files only. A gitlink (`160000`) is skipped silently.
  - A tracked link (`120000`) is named as skipped.
- **Not read:**
  - anything under `dev/.cairn/` (the lockfile, saved bases and receipts);
  - anything under `dev/proposals/archive/` or `dev/plans/archive/`;
  - the root `CHANGELOG.md`.
- **Lock-recorded files.** The lock is re-read through `read_lockfile`, so after `--apply` it is the new lock. A file the lock records is listed only for hits inside its slots (`parse_slots`; a file whose slots do not parse counts as having none), and is marked "(slot text)".
- **Each other file:**
  - `_assert_safe_write`: a link at the name or above it is named as skipped and never read.
  - An `lstat` size over 256 KiB is named as skipped.
  - `_read_regular_bytes(limit=256 KiB)`: any refusal is named as skipped; `None` (the file is missing from the working tree, as in a sparse checkout) is skipped silently.
  - Every skip reason is a fixed label the scanner chooses: "a link", "over 256 KiB", "refused by the safe read", "not UTF-8".
  - NUL bytes mean binary: skipped silently.
  - Strict UTF-8 decode: a failure is named as skipped ("not UTF-8").
- **Bounds.** Reading stops after 20,000 files or 256 MiB read in total, whichever comes first. One line says which and says to search the rest by hand. At the measured 14 to 28 ms per full 256 KiB file, 256 MiB takes about 15 to 30 s.
- **Output.**
  - Header: "Files that may still name a moved or retired Cairn path (read-only; names escaped):".
  - Then one line per file, grouped by file: `  <ascii(name)>: <old name> (<label>); ...`. The old name printed is the table's name for the match, never `match.group(0)`.
  - Then the skipped files, grouped by reason.
  - Each group prints at most 20 names, then "and N more". With `full_list`, every name prints.
  - A capped list ends with "Run upgrade --plan --full-list to see every file."
  - Only escaped file names and Cairn's own table strings are printed, never file text.
  - Nothing prints when there is no hit and no skip.
- **Call sites.**
  - At the end of `--plan`, after the advisory lines, with `full_list=args.full_list`.
  - After a successful `--apply`, as its last lines.
  - `--stage` does not run it.
- **`--full-list` help:** "With --plan or --stage: print every file name, not six; with --plan, also every file that still names an old Cairn path."
- **Promise lines in `_cmd_upgrade`:** "`--plan` and a successful `--apply` list the tracked files, outside Cairn's records and archives, that still name a moved or retired Cairn path; the list reads no untracked file, follows no link and prints no file text."
- **`install/SAFETY.md:310`.** Replace the second sentence, by exact replacement, with:

  > `--plan` and a successful `--apply` also read the tracked text files the lockfile does not record, and the slots of those it does, apart from `dev/.cairn/`, the two archives and `CHANGELOG.md`, under a 256 KiB cap per file, a 20,000-file and 256 MiB bound, and without following links, to name the files that still hold a moved or retired Cairn path; they print each file name escaped and never the file's text.

- **`install/_scaffold/SECURITY_MUTATIONS.md`**: one row in the read table for `_old_path_lines`:
  - Guard: `_git_in_project` for the list; `_assert_safe_write`, then `_read_regular_bytes` with the cap, before every read.
  - Reads: the project's tracked text files.

### 5. The decision item names its upgrade (Commit C)

- `_optional_modules_block(names, *, version=None)`:
  - `version` given and fully matching `_SPAN_VERSION`: "**Decide on the optional modules listed by the upgrade to Cairn <version>.**"
  - `version` given and not matching: "**Decide on the optional modules listed by this upgrade.**"
  - No version: today's title. The rest of the block is unchanged.
- `_apply_board_offers` passes `str(new_lock.get("cairn_version") or "")`. `install_board_extras` passes nothing.
- Existing board items are not edited.

### 6. `--apply` and the guide present the offers (Commit C)

- **`_apply_board_offers`** collects the bold title of each block it writes, in order, and returns `(handled, titles)`. The skip path returns `(set(), [])`. Its caller in `_apply_upgrade` unpacks both.
- **End of `--apply`.** After "Applied N file(s)..." and before `BOARD_POINTER`, when `titles` is not empty, print:

  > This upgrade added these items to the Onboarding section of dev/PLANNING.md. Present each one to the Maintainer now:

  and then `  - <title>` for each. The titles are Cairn's own text: a module name, or a fixed sentence.
- **`install/UPGRADE.md`**, after the paragraph that records the selected release in the commit message, a new paragraph:

  > **Last, finish with the Maintainer.** Present each item `--apply` named as added to the Onboarding section of `dev/PLANNING.md`, and each module the plan listed as available, and ask for a decision on each. Then show the Maintainer the files `--apply` listed as still naming a moved or retired Cairn path, and fix the ones they choose: use the new path or the replacement it shows, or remove the reference. `upgrade --plan --full-list` lists them again.

  The `--plan` bullet under "What each command does" gains: "It also lists the tracked files that still name a moved or retired Cairn path, read-only; `--full-list` prints every one." The page's promise comment gains "and ends with presenting new board items and fixing old Cairn paths".

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
plan's *Scope* must name the doctrine-surface touched (or an explicit
"no doctrine surface").
<!-- cairn:end documentation-tier-home -->

**Doctrine surface.** None.
- `install/UPGRADE.md` and `install/SAFETY.md` describe the software.
- `install/_scaffold/SECURITY_MUTATIONS.md` is the read inventory.
- `dev/release/RELEASE_PROCESS.md` gains one release step.

The changelog entry goes in at the archive commit.

### At closeout

- Update the board row for `#119`.
- Write the `CHANGELOG.md` Unreleased entry: what the upgrade now lists, refreshes and names, and that `_RETIRED_INSTALLS` rows carry a replacement.
- Close `#119` at the fixing commit.

## Security Review inputs

**Item 1, a new read of adopter files.**
- **Attacker and input:** a repository the adopter cloned can carry any tracked file, a tracked link, a link swapped in after checkout, an oversize or non-UTF-8 file, and a file name with control characters.
- **Harm:**
  - reading outside the project;
  - printing hostile text to the terminal;
  - running a project program through Git;
  - an unbounded run.
- **Guards:**
  - the listing goes through the sterile `_git_in_project`;
  - each read is preceded by `_assert_safe_write`, and `_read_regular_bytes` uses `O_NOFOLLOW` with the 256 KiB cap;
  - only `ascii()` file names and Cairn's own table strings are printed;
  - the 20,000-file and 256 MiB bounds;
  - the pattern is built only from Cairn's tables.

  This follows the reviewed v0.9.1 scan, minus untracked files.

**Item 2, a changed write into an adopter file.**
- **Input:** the entry text between the markers in the project's `dev/modules/README.md`.
- **Harm:** overwriting or removing an entry the adopter edited.
- **Guard:** an entry is replaced or removed only when its bytes inside the markers equal a digest Cairn ships. Any other entry is kept byte for byte, with a note.
- **Write path:** the replacement travels the existing path: staged bytes, the `--apply` dirty-tree check, and the lock hash. No new write path is added.
- **Digests:** computed from Cairn's own release tables and checked against the tags by part 2's test. The lockfile cannot add one.

**Item 3.** The version in the title is the stage metadata's printable `new_version`, used only when it fully matches `_SPAN_VERSION`.

**No new refusal** is proposed, so the refusal rule asks nothing more.

**Questions for the Security Review:**

1. Is the 20,000-file × 256 KiB bound enough, or should a total-bytes cap be added? The worst case reads about 5 GiB. A repository that large has already been cloned by the adopter. Cairn's own tree took 2.3 s for 1,009 files.
2. Should a tracked link (`120000`) be named as skipped (as planned) or skipped silently like a gitlink?
3. Is digest equality over the entry text, excluding the line ending after it, the right unit? A CRLF entry never matches and is kept with a note.
4. Does the planted case below (one changed byte in a selected entry, committed) cover the overwrite harm, or is a retired-entry one-byte case also needed? Today's `test_an_edited_retired_entry_is_kept_with_a_note` already covers that one.

## Choices this plan makes inside the accepted proposal

1. **Current destinations come from `install_manifest()`**, not `LAYOUT_INSTALLS`. The latter keeps retired modules' rows and lacks the test-graph package (measured above). The Response's rules then hold as written, on a correct set.
2. **Module stems match only in import and run forms.** The Response matched them as whole words. Measured: `repo_root`, `prune_intents` and `test_graph_roster` are current names, so bare words would list correct references. Every `.py` name is still matched as a base name, which covers the LHM case.
3. **The retired-id check is "is a key", not "has a digest".** Two retired ids were never rendered by any release, so "at least one digest" would fail on today's data. Test 3 checks the empty values against the tags.
4. **Skipped files are named in groups capped at 20.** A data repository may track many files over 256 KiB.
5. **The tag readers move to the test.** The engine no longer reads tags, so no engine code is kept for a test.
6. **Single-word stems are not matched alone, and a same-named adopter file is listed.** `pulse.py` (stem `pulse`) is matched only as the full path `dev/tools/pulse.py`, so `python pulse.py` run from inside `dev/tools/` is missed: a short generic word would flood. Conversely, an adopter's own file named, say, `repo_root.py` or `prune_intents.py` is listed, and the read-only output cannot tell it apart; the header therefore says "may still name".
7. **A deselected entry that differs from today's text still refuses**, as now. The proposal did not ask to change it. Using the digests there would be a further removal of adopter-file text.

## Scope check

The same as the proposal and its Response, with the Maintainer's addition: "Accept #119 at the heavy tier, with the optional "replaced by"". Choices 1 to 3 above are corrections measured against the data. Each still delivers the accepted outcome: the list of old names, the "is a key" check before any tag, and the tag recompute. None removes accepted work, so no Scope delta is needed. The plan reviewer should check choice 2 against the proposal's "module name as a whole word".

## Shown working

**Permanent tests**, run through `python -B dev/tools/test_graph.py run --files <files>` after each commit:

- **`tests/test_upgrade_inventory_digests.py`** (new): the three tests in part 2.
- **`tests/test_upgrade.py`**:
  - **New: `test_an_older_entry_is_refreshed_and_an_edited_one_kept`.** Install from the `v0.10.1` tag with `collaborative-team` and commit, then make two committed changes:
    - one byte changed in the `claim-check` entry (the Security Review's planted case);
    - a tracked `notes.md` naming `dev/tools/run_security_verification.py`.

    Then `--stage` and `--apply` from this tree; when `--stage` prints a layout receipt, apply the layout move first, as `_layout_07_applied` does. It asserts:
    - the `security-verification` entry equals today's rendering;
    - the `claim-check` entry is byte-for-byte as planted, and `--stage` named it;
    - text outside the markers is unchanged;
    - the `--apply` output lists `notes.md` with `moved to dev/tools/security_verification.py`;
    - every bold title the apply added to the board is in its output.
  - Updated: `_release_entry`; `_install_07_from_tag` → `_install_from_tag`.
- **`tests/test_upgrade_lists_old_paths.py`** (new): one install from this tree, committed, then `--plan`, parameterized on `--full-list`.
  - **Listed:**
    - a tracked file naming `dev/tools/run_security_verification.py`;
    - a tracked file with an indented `    import test_graph_plugins`;
    - a tracked Makefile with `python -m test_graph_plugins`;
    - the `project-conventions` slot of `AGENTS.md` naming `dev/tools/test_graph_run.py`, marked "(slot text)";
    - 18 more filler files, so the list passes 20.
  - **Not listed:**
    - an untracked file;
    - a tracked file naming `dev/tools/board.py`;
    - a file under `dev/plans/archive/`;
    - `CHANGELOG.md`;
    - `AGENTS.md` text outside its slots naming an old path.
  - Without `--full-list`, 20 files print, then "and 1 more" and the `--full-list` line. With it, all 21 print.
- **`tests/test_upgrade_refuses_hostile_project_data.py`**: one parameterized `test_old_path_list_reads_only_what_it_may`. The cases:
  - a tracked file replaced by a link to a file outside the project that names an old path, the link's name holding `\x1b` (so a skip reason that printed exception text would fail);
  - a tracked file over 256 KiB;
  - a non-UTF-8 file;
  - a file name holding `\x1b`.

  Each case: `--plan` exits 0; the file is named as skipped, escaped; the outside file is never listed as a hit; no raw control character reaches the output.
- **`tests/test_module_board_offers.py`**:
  - extended: two applies with different `cairn_version` values, the second with one module missing from the ledger, write two decision items with different titles;
  - the returned titles name each written item;
  - existing tests unpack the new return.
- **`tests/test_upgrade_removes_retired_files.py`**, one test: each `replaced_by` is `None` or starts with a path `install_manifest()` lists.

**Temporary checks** (not committed; results go in the closeout):
- **The modflow_tools replay.** Run `_reconcile_upgrade_inventory` on `771fcf08^:dev/modules/README.md` with that lock's modules. `incident-trackers` must leave, `security-verification` must be refreshed, and a copy with one changed byte in another entry must stay.
- **Fresh install.** The scan over a fresh `collaborative-team` install lists nothing.
- **LHM.** The scan over `~/Code/lhm`'s tracked tree, read-only: count the files listed and the time taken.

**Prose gates:** `python dev/tools/claim_check.py`, `python dev/tools/link_check.py`, `python tests/check_cairn.py` on the edited Markdown. Also `test_graph.py roster check` and `test_graph.py coverage BASE HEAD` at handoff.

**Not planned:** Windows, the third adopter's 0.4.0 path, and a whole suite.

<!-- cairn:slot acceptance-doc-tooling -->
  Cairn's doc surface is mostly hand-authored Markdown read on GitHub;
  the doc tooling is drift-prevention, not generation:
  - **Snippet-sync** — `python dev/tools/sync_doc_snippets.py` pulls
    fenced blocks from runnable example sources into docs; update the
    source, then run the sync (never hand-edit a synced block).
  - **Prose-integrity gate** — `python tests/check_cairn.py` resolves
    every internal Markdown link / anchor and every claim-path; it is
    the doc smoke for any Markdown change.
  - **Link check** — `python dev/tools/link_check.py` for the broader
    cross-reference sweep.
  There is no schema-render generator; a plan that introduces one names
  its source + render command here.
  <!-- cairn:end acceptance-doc-tooling -->

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates for prose. Keep canonical runtimes and standing project checks in their
existing homes.


<!-- cairn:end verification-commands -->

Proposed paths:
- `tests/test_upgrade_inventory_digests.py`
- `tests/test_upgrade_lists_old_paths.py`
- `tests/_release_tags.py`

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

All findings in both reviews are accepted. The plan body above is revised in place to match; nothing in the reviews is edited. I checked one claim against the code: `git_read.py:92` lists `("ls-files", "-z", "--cached", "--stage")` as an allowed old-Git form. I ran no test, no upgrade and no new probe.

**Plan review (`089a8e401`).**
1. **Total-bytes cap.** Accepted, with the Security Review's figure: reading stops at 256 MiB in total, as well as at 20,000 files (part 4, the `SAFETY.md` text and the Security Review inputs). No permanent test plants it, because that would need more than 256 MiB of files; the Security Review agrees a direct read of the counter at code review settles it.
2. **Indented imports and `-m`.** Accepted. Part 4 now allows leading spaces or tabs before `import`, a line start, space or tab before `from`, and a line start, space, tab or quote before `-m`. The "Listed" test gains an indented import and a Makefile `python -m test_graph_plugins`.
3. **Single-word stems and same-named adopter files.** Accepted as a stated choice (Choices item 6). The header now reads "may still name".
4. **One note per edited entry.** Accepted. Part 1 now prints one note per run naming every kept entry, capped at 20, and naming CRLF line endings as a likely cause. CRLF entries still never match.
5. **Security questions 2 and 4.** Tracked links stay named as skipped. The Security Review read `test_an_edited_retired_entry_is_kept_with_a_note`: it plants an edit through `--stage` and `--apply`, reads no tag, and asserts a prefix the rewording keeps, so it survives unchanged and no second planted case is added.
6. **Smaller points.**
   - The tag readers move to a helper module, `tests/_release_tags.py`, imported by the digest test and `tests/test_upgrade.py` (planned symbols, part 2, Proposed paths).
   - `#124` coordination now covers both landing orders, and Commit B re-reads the table for four-field rows.
   - No test asserts the 129, 35, 24, 44 or 29 figures; they are measurements in the plan only.
   - The `SAFETY.md` text now says it reads tracked files the lockfile does not record, plus the slots of those it does.
   - Foundation 1: test 2's Guards line now names `install._scaffold.upgrade._RETIRED_INVENTORY_IDS`, and the data row in the planned symbols says the test enforces the key rule.

**Security Review (`cebc31f2b`).**
1. **Escaping.** Accepted. Part 4 now says every skip reason is a fixed label, the catch-all names only `type(exc).__name__`, and each hit prints the table's name, never `match.group(0)`. The hostile-data link case now has a name holding `\x1b`.
2. **Digest test, both ways.** Accepted. Test 3 now also checks that every digest in the data is a rendering by some tag or by today's table, and the data comment's "never deleted" means released rows. Without tags the whole of test 3 skips and says so, so a checkout without tags does not run this converse check; certification runs from Cairn's checkout, which has them.
3. **Total bytes.** Accepted; see Plan review item 1.
4. **Git form.** Accepted: `["ls-files", "-z", "--cached", "--stage"]`.
5. **Scope of action in the guide.** Accepted, with the exact words given: the agent shows the Maintainer the listed files and fixes the ones they choose.
- **Smaller points.** Accepted: names are decoded with `os.fsdecode`; a tracked file missing from the working tree (`None` from the safe read) is skipped silently.

**Status.** No finding needs a Maintainer decision, and no accepted outcome is removed, so the plan moves to ready-to-implement.

## Code review -- <reviewer> -- <YYYY-MM-DD>

One review of the code, in the same form. Does every new or changed public function carry a `Promises:` block, and is any function or method called from outside its module, file or class (not counting tests) still named private?

Compare the symbols actually added with the planned symbols list. For each
unplanned symbol, make the same comparison using shared words and, where the
architecture-review module is installed, code-shape leads from `--recommend`.
Record "planned symbols checked:" followed by the entries found, or "none".

## Implementation closeout -- <agent> -- <YYYY-MM-DD>

Whether it works, what was not done, and where each leftover went. Write each
leftover as `Remaining: <what>`, ending `Home: <issue, board row, proposal or
the Maintainer's quoted word>`. What changed and the checks run go in the commit
messages.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
