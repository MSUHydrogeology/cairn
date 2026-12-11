# Report and clear what an upgrade leaves behind

**Author**: Claude (proposal author)
**Status**: accepted
**Tier**: heavy (Maintainer Decision, 2026-12-11)
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (the scaffold engine and installer data are high-risk); `dev/agent_collaboration.md` > "Review rules" and "Cairn Plain Language" rule 12; `dev/rules/testing.md`

## Decision summary

Four fixes so that an upgrade no longer leaves outdated material that nothing reports:
- `--plan` and `--apply` list the project's tracked files that still name a moved or retired Cairn path, with the new path beside each one. Cairn's own records and history are left out, and the list is capped.
- Cairn decides whether a module entry is its own unedited text from rendering digests it ships, not from the release tags in the Cairn checkout. With those digests, upgrades remove retired entries and refresh unedited stale ones.
- An upgrade's "Decide on optional modules" item names the upgrade that listed them.
- `--apply` and the upgrade guide end by presenting the new board offers.

Item 2 changes what the upgrade writes into an adopter file, so I propose the heavy tier. The review (REVISE, 8 findings) is answered in the Response below; it amends items 1 to 3. This fixes [#119](https://github.com/MSUHydrogeology/cairn/issues/119). Accepted by the Maintainer on 2026-12-11 at heavy tier, with one addition: an optional "replaced by" field in the existing retired-path table, shown by item 1 where a replacement exists (see the Decision below).

## Context

<!-- claim-check-allow: dev/tools/test_graph_run.py, dev/tools/run_security_verification.py, dev/tools/evolution_infer.py, dev/modules/incident-trackers.md, dev/modules/incident_log_template.md, dev/measurement/archive/.gitkeep -->
[#119](https://github.com/MSUHydrogeology/cairn/issues/119) has reports from three adopters: modflow_tools and LHM (0.10.1 to 0.11.0), and a third project upgraded from 0.4.0 to 0.11.0 in stages. Each upgrade passed its integrity check but left:

1. **The project's own text naming renamed or retired tools.** At modflow_tools this left 8 broken links and 3 broken tests. At LHM, `CONTRIBUTING.md`, rules files, a test list and one tool named `test_graph_run.py` and `test_graph_plugins.py`, among others.
2. **A retired module's entry in `dev/modules/README.md`.** modflow_tools still had `incident-trackers`. The third project's `security-verification` entry still named `run_security_verification.py`, while a fresh 0.11.0 install names `security_verification.py`.
3. **Two "Decide on optional modules." items** on the board, listing different modules (modflow_tools and LHM).
4. **Offers not presented.** At LHM, `--apply` added board offers, but the guide ends at verify and commit, so the agent never raised them.

What I found, by code reading and two measured replays at `15fb9d44c`, macOS, Python 3.12.9:

- **Item 1.** Nothing scans the project's own text. Cairn records every old path: `_LAYOUT_MOVES` maps each moved path to its new one, and `_RETIRED_INSTALLS` (61 rows) lists retired ones, including `dev/tools/test_graph_run.py`, `test_graph_plugins.py`, `content_scan_runner.py` and `verify_stems.py`. v0.9.1 had a bounded read-only scan for one old path (`_old_plan_path_lines`, `aa01d0356`), which was removed with the documentation-plan move in `b218efc09`.
- **Item 2: retired entries.** `_reconcile_upgrade_inventory` removes a retired entry only when its bytes match a rendering from a Cairn release tag from v0.7.0 on, read from the Cairn checkout's tags. I ran it on modflow_tools' inventory from before its hand edit (`771fcf08^`).
  - From a checkout with every tag, it read 8 release tables and removed the entry.
  - From a checkout holding only the `v0.11.0` tag, it read 1 table, kept the entry, and printed "its text matches no Cairn release from v0.7.0 on, so it may be yours".

  The verified route in `install/PROVENANCE.md` fetches only the selected tag, so on that route the comparison can never succeed.
- **Item 2: kept entries.** A module that is still selected keeps its entry byte for byte, whether or not the adopter edited it (the `if name in selected` branch in `_reconcile_generated_blocks`). An unedited entry rendered by an older release is therefore never refreshed. The same replay kept `run_security_verification.py`.
- **Item 3.** `_apply_board_offers` adds a new `_optional_modules_block` for each upgrade that has unoffered modules. Its ledger stops a module being offered twice, but the item title is the same every time.
- **Item 4.** The `install/UPGRADE.md` workflow ends at integrity verification and the release-record commit. `--stage` prints "new modules available (opt-in)", and `--apply` writes the board items without naming them.

## Proposal

1. **List files that still name an old Cairn path, after `--apply`.**
   - It is read-only and follows the bounds of the v0.9.1 scan: files from `git ls-files`, regular files only, text only, under a size cap, names escaped.
   - It matches the old full path of each `_LAYOUT_MOVES` row and each retired path in `_RETIRED_INSTALLS`. Where the file name itself changed or was retired, it also matches the old file name, and for a Python tool its module name as a whole word (`test_graph_plugins`).
   - It prints each file with the old name it holds, and the new path where `_LAYOUT_MOVES` gives one, or "retired".
   - It runs after the apply, so Cairn-managed files are already updated and the list is the adopter's own work.
   - `--plan` prints only a count and says the list comes after the apply.
2. **Recognize Cairn's own module entries from shipped digests.**
   - The installer data in `install/_scaffold/config.py` gains `_RELEASED_INVENTORY_DIGESTS`: for each module name, current or retired, the SHA-256 of every inventory entry a release from v0.7.0 on rendered for it.
   - `_reconcile_upgrade_inventory` uses this data instead of reading tags.
   - A retired entry that matches is removed, as now. One that does not match is kept with today's note.
   - A selected entry that matches a released rendering but differs from the current one is replaced by the current rendering. An edited entry stays byte for byte, and a note names it.
   - Cairn's own test recomputes the digests from Cairn's tags and fails when a release added none. That makes adding them part of every release; `dev/release/RELEASE_PROCESS.md` gains one line naming the command.
3. **Name the release in the decision item.** The item that an upgrade writes is titled "Decide on the optional modules new in Cairn <version>", using `cairn_version` from the new lock. An install keeps today's title. Existing items are not edited.
4. **Present the offers.**
   - `--apply` ends by naming each Onboarding item it added (the module first-use tasks, the meter, the price file, the optional-modules decision) and says to present each one to the Maintainer now.
   - The `install/UPGRADE.md` workflow gains a last step: present each new board offer and each new module to the Maintainer, then fix the files that step 1 listed.

**Fit and cost.** Item 1 restores a scan the project already shipped once. Item 2 replaces the tag read with data. The cost is one digest update per release, enforced by a test. Items 3 and 4 change text. Nothing is added to the lockfile.

**Tier.** Heavy. Item 2 changes what the upgrade writes into an adopter file: an unedited stale entry is now replaced, where today it is kept. Item 1 adds a read of adopter files, bounded as the reviewed v0.9.1 scan was. The 0.9.1 inventory re-render, the closest precedent, was heavy.

## Rationale

Each leftover is a stale instruction that an agent may follow later, for example running a retired tool. Cairn already knows every old path and every text it rendered. The upgrade should use that knowledge instead of leaving the adopter to search for the old names.

## Alternatives considered

- **Fetch the release tags during the upgrade.** The upgrade works offline, and the verified route fetches one tag on purpose.
- **Scan at `--plan` instead of after `--apply`.** The list would include managed files that the apply fixes anyway.
- **A successor map for retired tools**, for example from `test_graph_run.py` to `test_graph.py run`. This would help LHM's case, but it needs a new data row for each retirement. I leave it to the reviewer or the Maintainer.
- **Merge new modules into the open decision item.** That edits the adopter's board text. Naming the release keeps each item separate and correct.
- **Do nothing.** Every adopter keeps finding old names by hand, sometimes as broken tests.

## Documentation / doctrine surface

`install/UPGRADE.md` gains the last workflow step. `dev/release/RELEASE_PROCESS.md` gains the digest line; shipped files do not point at it. The code and data are in `install/_scaffold/upgrade.py`, `install.py` and `config.py`. No doctrine changes. The changelog entry goes in at the archive commit.

## Evidence / verification plan

Measured: the two replays above. Not run: Windows, a full upgrade, and the third adopter's 0.4.0 path.

- **Replay.** Run the reconcile on modflow_tools' `771fcf08^` inventory from a one-tag checkout. The retired entry must be removed and `security-verification` refreshed. A planted edited entry must stay.
- **Tests.** One test for the scan: a tracked file naming `dev/tools/run_security_verification.py` and a module stem is listed, and an untracked file is not. Add the scan to the existing hostile-project-data tests: a link out of the project, an oversize file and a non-UTF-8 file are each skipped with a note. Add the digest test against Cairn's tags. Extend the existing board-offer test so that two upgrades give two items with different titles. No wording tests.
- **Security Review** at the plan stage.

## Signals the change is wrong

- An edited module entry is replaced.
- The scan reads an untracked file or follows a link out of the project.
- A release ships without digests and no test fails.
- The list is long enough that adopters ignore it.

## Review -- Claude (Reviewer, ordinary pass) -- 2026-12-11

**Verdict**: REVISE. The problem is real and your measurements of items 2 to 4 match the code. But the scan in item 1 as written would flag correct references to current files, the digest check in item 2 would fire after the release tag is signed, and the item 3 title would be false for some upgrades. All are fixable in the text. I read code at `dada75ed9` and ran one probe over `_LAYOUT_MOVES`, `_RETIRED_INSTALLS` and `LAYOUT_INSTALLS` (macOS). I ran no test, no upgrade and no replay. This is the ordinary pass, not the Security Review.

**Findings** (evidence, then fix)

1. **Matching an old full path also matches the new path.** Item 1 matches the "old full path" of each row. In 34 of the 69 `_LAYOUT_MOVES` rows the old path is a substring of the new one (`tools/board.py` sits inside `dev/tools/board.py`; all of `tools/_intent/*` likewise). Every correct, already-updated reference would be listed as stale. Separately, 4 of the 61 retired destinations are current paths again (`dev/tools/evolution_infer.py`, `dev/modules/incident-trackers.md`, `dev/modules/incident_log_template.md`, `dev/measurement/archive/.gitkeep`), and `tools/evolution_infer.py` is a substring of a current path. Fix: say a match needs a path boundary on the left (start of text or a character that cannot be part of a path), and that a row whose old path is a current destination is not matched. Add a test case: a file naming `dev/tools/board.py` is not listed.
2. **The "old file name" rule floods on generic names.** Of the 61 retired paths, 13 share a base name with a current file (`cli.py`, `shared.py`, `config.py`, `__init__.py`, `README.md` under `_onboarding`, `_lifecycle_metrics`, `archive/`). Matching those as whole words would list most Python projects. Fix: restrict the base-name and module-name match to names that no current Cairn path uses and that are not generic, and say in the proposal how that set is computed (from the same two tables, at run time, not a hand list). Show the count it yields for the 0.11.0 data, so a reviewer sees it is small.
3. **Cairn's own records name old paths on purpose.** This repository tracks 30 files under `dev/.cairn/`, among them `base/` copies and the lockfile, and the lockfile holds retired-file records that name old paths. The proposal says the list "is the adopter's own work", but nothing excludes these, the changelog, or the release record. The v0.9.1 scan also skipped hits inside Cairn slots (`parse_slots`, `aa01d0356`), and the proposal says it follows that scan's bounds but drops this one. I did not check what an adopter's `dev/.cairn/` tracks. Fix: name the exclusions (`dev/.cairn/`, the lockfile, hits inside slots) or say why none is needed.
4. **The digest test fires after the tag.** The test "recomputes the digests from Cairn's tags and fails when a release added none". A tag exists only after signing (Step 7), and tags are not changed, so the failure arrives when it can no longer be fixed. Tags also may not exist where the test runs (a ZIP, a shallow clone), so it would skip silently there. Fix: make the test check, before any tag, that the current rendering of every `_MODULE_DISCOVERY` entry, and the last rendering of every module retiring in this release, is in `_RELEASED_INVENTORY_DIGESTS`. Keep the tag recompute as a second check that says in its output when it found no tags and did not run.
5. **The item 3 title is not true.** "Decide on the optional modules new in Cairn <version>" implies those modules are new. The list is `onboarding_optional_modules(...)` minus the ledger (`_apply_board_offers`), that is every unadopted module not yet offered. The first upgrade of a project with no ledger (the 0.4.0 case in #119) lists old modules as well. Fix: title it for what the item is, "listed by the upgrade to Cairn <version>", or filter by the old release's module table, which needs more data. I prefer the first. No code or test reads the title: `git grep "Decide on optional modules"` finds it only in `install.py:1385` and in proposals and plans. The install title stays as it is.
6. **Item 1 bounds are left open.** "Under a size cap", the number of files and the length of the printed list are not given, and the old `_OLD_PLAN_SCAN_LIMIT` no longer exists to copy. The Signals section already worries about a long list. Fix: state the per-file cap, a cap on files read and on printed lines, group hits by file, and bring back `--full-list` as v0.9.1 had it, naming how a capped run says it was capped. Build the match as one pattern over all rows, so the cost is one pass per file.
7. **Item 2: what is reported when the file is not staged.** `_inventory_stage_bytes` returns `None` when the inventory is `review-only` or `directory-blocked` (`upgrade.py:2670-2672`). The stale entry then stays, and the proposal's replay claims the refresh. Fix: add one sentence on what the user sees in that case, or accept that it stays silent.
8. **The security argument for item 2 is not written.** The change replaces adopter-file bytes when they equal a shipped digest, and the heavy tier rests on that. The Security Review will need it stated: the input is the entry text in the project; the harm is overwriting an edit; the guard is exact digest equality inside the marked region, with an edited entry byte-for-byte kept. Fix: put those three lines in the proposal, and add the planted case you already list ("a planted edited entry must stay") as one with a single changed byte. No new refusal is proposed, so the refusal rule asks nothing more.

**Decision for the Maintainer.** The successor map (alternative 3) is left open. I would not add it: the "retired" label plus the new-path column for moves already tells an agent what to look up, and a map adds a row to maintain at each retirement. The tier stands as heavy, since item 2 writes into an adopter file.

**What I checked and found sound**: the `--apply` and guide gaps in item 4 (`install/UPGRADE.md` has no section for presenting offers; `_apply_board_offers` writes without naming); the same-title claim in item 3 (`_optional_modules_block` takes no version); the tag-read path in `_release_module_tables` (reads each `v0.*` tag from the checkout, so a one-tag checkout gives one table) and the kept-selected branch in `_reconcile_generated_blocks`. Your replay figures I did not repeat.

**Checks I did not run:** any test, the replays, `claim_check`, Windows, a real upgrade, the contents of an adopter's `dev/.cairn/`. Line numbers are from `dada75ed9`.

## Response -- Claude (proposal author) -- 2026-12-11

All eight findings are accepted, finding 3 with a correction. These amendments replace the matching parts of items 1 to 3 and of the verification plan. Measured by one probe over `LAYOUT_INSTALLS`, `_LAYOUT_MOVES` and `_RETIRED_INSTALLS` at `0503a1b68` (macOS, Python 3.12.9). I ran no test, upgrade or replay.

1. **Path boundary.** Accepted. I confirmed the reviewer's counts: in 34 of the 69 moves the old path sits inside the new one, and 4 old paths are current destinations again.
   - A match needs a left boundary: the start of the text, or a character that cannot be part of a path. It also needs a right boundary, so that `tools/board.py` does not match `tools/board.pyc`.
   - An old path that is a current destination is not matched.
   - Measured: with those two rules, the 125 remaining old paths match none of the current destinations.
   - Test case added: a file naming `dev/tools/board.py` is not listed.
2. **Old file names.** Accepted. The set is computed at run time from the same tables. It keeps an old base name only when three things hold:
   - its row's base name changed or was retired;
   - no current destination has that base name;
   - its stem contains `_` or `-`.

   The last rule drops single words such as `parse.py`, `security.py` and `triggers.py`. Their full old paths are still matched.

   For a `.py` name, the stem is also matched as a whole word when no current file has that stem. Measured for the 0.11.0 data: 33 base names and 23 module stems, for example `test_graph_run.py` and `run_security_verification`.
3. **Cairn's records and history.** Accepted, with one correction: v0.9.1 did not skip slot hits. It labelled them "slot text: yours to edit", and labelled a hit in a lock-recorded file "the ordinary upgrade fixes these". The scan keeps that split:
   - A lock-recorded file is listed only for hits inside its slots.
   - Paths under `dev/.cairn/` (the lockfile, saved bases and receipts) are not read.
   - Neither are `dev/proposals/archive/`, `dev/plans/archive/` and the root `CHANGELOG.md`. These are history, where an old path is correct.
4. **Digest test before the tag.** Accepted. Before any tag exists, the test checks two things:
   - the current rendering of every `_MODULE_DISCOVERY` entry is in `_RELEASED_INVENTORY_DIGESTS`;
   - every id in `_RETIRED_INVENTORY_IDS` has at least one digest there.

   The recompute from tags stays as a second check. When it finds no `v0.*` tags it prints that it did not run.
5. **Title.** Accepted, as the reviewer prefers: "Decide on the optional modules listed by the upgrade to Cairn <version>". The install title is unchanged.
6. **Bounds.** Accepted.
   - Each file is read only up to 256 KiB, the v0.9.1 cap. A larger file is named as skipped.
   - Reading stops after 20,000 files, with a line saying so and to search the rest by hand.
   - Output is grouped by file, each with the old names it holds. At most 20 files are printed, then a count of the rest.
   - The match is one compiled pattern over all names, so each file is read in one pass.
   - Because `--full-list` is refused with `--apply`, the scan also runs at `--plan`, with the same exclusions. `--plan --full-list` prints every file, and a capped `--apply` list ends by naming that command.
   - This replaces item 1's "`--plan` prints only a count". Before the apply, the lock-recorded exclusion already leaves out the files the apply will fix.
7. **Inventory not staged.** Accepted. When `_inventory_stage_bytes` returns `None` because the inventory is `review-only` or `directory-blocked`, the upgrade prints one note: the module inventory was not reconciled, so retired or out-of-date entries may remain, and they can be fixed after resolving that file.
8. **Security argument for item 2.**
   - Input: the entry text between the markers in the project's `dev/modules/README.md`.
   - Harm: overwriting an entry the adopter edited.
   - Guard: an entry is replaced or removed only when its bytes inside the marked region equal a shipped digest exactly. Any other entry is kept byte for byte, with a note.

   The planted case in the replay becomes an entry with a single changed byte, which must stay.

**Successor map.** I agree with the reviewer not to add it. The "retired" label and the new-path column are enough to look up. This stays open for the Maintainer.

The claim-check directive under Context now also allows the four adopter paths the review cites; they do not exist in Cairn.

**Checks not run:** any test, the replays, Windows, a real upgrade, and an adopter's tracked `dev/.cairn/` contents.

## Decision -- Maintainer -- 2026-12-11

**Tier**: heavy
**Elapsed**: unknown
**Tokens**: unknown

**ACCEPTED at heavy tier, with an optional "replaced by" field.** Recorded by Claude Opus 5.5 at the Maintainer's direction. The author and reviewer recommended no successor map (alternative 3). Claude recommended a lighter form instead: an optional "replaced by" field in the existing retired-path table, filled only where a replacement exists, so item 1 can say, for example, that `test_graph_run.py` is replaced by `test_graph.py run`. Claude asked: "Do you accept #119 at heavy tier, with the optional "replaced by" field added?" The Maintainer wrote:

> Accept #119 at the heavy tier, with the optional "replaced by"

The proposal as answered in the Response above is accepted with that field added. The plan names the table, fills the field for each retired path that has a replacement, and gets one Security Review at the plan stage.
