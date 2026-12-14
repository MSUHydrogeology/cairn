# Plan: Stop shipping RULES.md; run rules in an OPERATOR.md slot, the rule index in dev/rules/README.md

<!-- claim-check-allow: templates/core/RULES.md -->

**Source proposal**: [dev/proposals/archive/2026-12-11-claude-retire-rules-md.md](../../proposals/archive/2026-12-11-claude-retire-rules-md.md)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md`; `dev/rules/testing.md`; `dev/rules/conventions.md`; `dev/agent_collaboration.md` > "Working tree and commits"

## Build summary

Cairn stops installing `RULES.md`. Run rules go in a slot at the end of `OPERATOR.md`, every-turn rules in `AGENTS.md`'s `project-conventions` slot, and the list of rule files in a slot in `dev/rules/README.md`. The upgrade names any `RULES.md` left in a project.

The work lands in two commits before v0.11.1: A holds the engine, entry pages and tests, and B the other prose. Serialize commits with the other plans that edit `config.py`, `layout_catalog.py` and the two `dev/` templates.

## What exists

Measured at `31734895c`. Each `_RETIRED_INSTALLS` digest is (SHA-256, first-tag commit, blob):

| Tags | Commit | Blob | SHA-256 |
|---|---|---|---|
| v0.7.0 | `2f9fda2ba410077e2523547b8ef3c055257ea61d` | `3d57be53d334a5fc785474c231952468a6d49bff` | `4cbb2907677aa4f74a7706dc69181e356f7ad5274d896c6be247711f7a7830e8` |
| v0.8.x | `d59a4268ba287d02cabf404def9a5faa694dda61` | `38ca08491751a7ee18d7aa2b642fd9eee3bbf427` | `07796a1354440e3e894899d16c71c2333906dc472b083ce81838edd0192b2990` |
| v0.9.0–v0.11.0 | `fe661f18d16aa062d7b161d9e79ad5da3ae2bee8` | `3e073a97d817669df8b2486f43050a3f69a1af7b` | `6738a569477bd53d2d8ac2ed61588e0f4c216d6387c8f4427f68af20fb60c6e4` |

- Every non-starter install from v0.7.0 to v0.11.0 has a `living_state` record for `RULES.md`. `verify_integrity.py` fails that record unless `RULES.md` is in `_LIVING_STATE_DSTS`.
- The entry words (`AGENTS.md`, `VENDOR.md`, `OPERATOR.md`) total 1,279 in a scratch install.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `_rules_md_lines` (`upgrade.py`) | New private helper: the note if one `lstat` finds anything at root `RULES.md`, else `[]`; reads nothing, never raises. The existing move notes follow one record to one place. |
| `_install_07_from_tag` → `_install_from_tag` (`tests/test_upgrade.py`) | Gains a `tag` keyword, default `v0.7.0`. |

## The work

Read with proposal items 1 to 6 as amended by its Response; this section adds what the plan settles.

**Engine (A).**
- Remove the `RULES.md` rows in `config.py` and `layout_catalog.py`. Add the `_RETIRED_INSTALLS` row. Run `git rm templates/core/RULES.md`.
- Remove the two scientific-starter cases from `install.py` and the two `RULES.md` branches from `upgrade.py`'s `_compute_upgrade`.
- Print the note after `_architecture_review_move_lines` at its three call sites. The note is one fixed line. It says to move any rules before committing the upgrade, then delete the file, and that `--remove-retired` removes an unchanged copy.
- Keep `RULES.md` in `_LIVING_STATE_DSTS`, with a comment saying it is retired, and in both "never a vendor wrapper" lists.

**Entry pages (A)**, in each template and Cairn's own copy.
- `OPERATOR.md` ends with "## Project run rules". The section says these rules add limits to `AGENTS.md` and to this page and never relax either, that they ship whole, and that project text goes in the slot.
- The `project-run-rules` placeholder uses no token and no `dev/` path; Cairn writes N/A in it. The page carries the 1,500-word promise.
- `AGENTS.md`, the Developer entry and `token_budget.py` change as in proposal item 2 and Response items 2 and 7.
- `dev/rules/README.md` becomes the index: the three homes, `testing.md`, and a `project-rule-index` slot whose placeholder asks for extra files or N/A.

**Prose (B), by exact replacement.** Every other file `git grep -l -F "RULES.md"` lists outside the history paths (`CHANGELOG.md`, archives, `dev/strategy/`, `dev/measurement/`, `dev/.cairn/base/`, `dev/PLANNING.md`, this plan) names the new homes. The exceptions:
- **Content check.** `content-security.md` and `content_scan_roots.txt` keep `RULES.md` as an optional root and call it a v0.11.0-or-earlier leftover. `content-security.md` also adds `!OPERATOR.md`.
- **Release.** The `adopter-release.md` keep example lists `OPERATOR.md`; the guide calls its Cairn `dev/` lines expected findings.
- **Quickstart.** `docs/quickstart.md` uses the live count of unfilled slots.
- **Consumer.** The Consumer drops `RULES.md` without adding `OPERATOR.md`.

**Guide.** `install/UPGRADE.md` replaces its `RULES.md` section with "If your project still has `RULES.md`", which the note names. It:
- says to move the rules before committing;
- says that a bare `--finalize` leaves the cache;
- says that a copy with a migrated lock is deleted by hand;
- adds the table below.

**Cairn's own tree.** `git rm dev/.cairn/base/RULES.md`. Then run one scoped `--finalize` on the changed copies, after reading them.

**Tests (A).**
- **`test_upgrade.py`.** The migration sequence, from a real v0.11.0 install, recorded (`solo-greenfield`) and unrecorded (`scientific-starter`). `[new slot]` is checked on `--plan` and `--stage`, and the note on all three. Add a slot merge test: a Cairn edit beside the slot plus an adopter edit outside it.
- **`test_upgrade_removes_retired_files.py`.** One case per state in Response items 4 and 5, plus untouched v0.7, v0.8 and v0.9 copies (the digests) and the planted one-byte change.
- **`test_scaffold.py`.** No `RULES.md` is written, and the entry pages stay within 1,500 words.
- **Other tests.**
  - Drop or retarget the `RULES.md` cases in `test_upgrade.py`, `test_upgrade_module_additions.py` (to `CHANGELOG.md`), `test_scientific_starter.py` and `test_test_graph_port.py`.
  - `test_verify_counts.py` lists `OPERATOR.md`.
  - The counts in `test_install_report_slots.py` rise.
  - The `Guards:` headers change to match.

**Closeout.** Add a `CHANGELOG.md` entry with an upgrade note, and update `dev/PLANNING.md` row 6.

## Heavy editing of `OPERATOR.md`

The Decision requires this. The slot is the last block on the page, so project text grows below Cairn's text with no size limit. The fresh-install test checks the combined 1,500-word limit on shipped entry pages. The token budget command can warn against a token cap you choose.

| Edit | verify | `--finalize` | Upgrade merge |
|---|---|---|---|
| In the slot | modified; note points to "Recording an edit you made" | records the file | kept as written |
| Outside the slot | modified | records the file | three-way merge; neighbouring edits conflict |
| Markers broken | modified | records the file | prose merge, or a slot error |

## Security Review inputs

The inputs are in proposal Response item 9. Only an `untouched` copy is removed. The planted one-byte change must survive.

## Choices inside the accepted proposal

- `RULES.md` stays in `_LIVING_STATE_DSTS`. Proposal item 1 said to remove it, but removing it would make the integrity check fail every project that still has a record for the file.
- The `scientific-operator` wording is checked once by reading it, not by a permanent test.
- The Consumer's word count stays comparable with earlier runs.

## Scope check

As accepted, with the Decision's `OPERATOR.md` slot. No outcome is dropped.

## Shown working

- **Tests:** the tests above, plus `test_quickstart_sequence.py`, `test_rules_folder_offer.py`, `test_core_dev_folders.py` and `test_documentation_plan_module.py`, once.
- **Negative search:** `git grep -l -F "RULES.md" -- templates/` lists only `content_scan_roots.txt` and `content-security.md`; at `31734895c` it listed 18 files. Outside the history paths, only the engine lines kept above, `UPGRADE.md`, those two templates and their copies, and tests may name `RULES.md`.
- **Gates:** the prose gates, `check_cairn.py`, `verify_integrity.py`, `content_scan.py --audit` and the 2,000-word check, followed by one graph batch.

## Plan review -- Claude (Reviewer, subagent) -- 2026-12-11

Role: Reviewer. Verdict: REVISE, one small blocking fix. The design is sound and I would accept it once item 1 is added. I read the plan and the live files at `b99aa01e2`; I ran no test, install or upgrade.

**What I measured.**
- The three digests and blobs in the table match the tags. I hashed `templates/core/RULES.md` at v0.7.0, v0.8.0, v0.8.1, v0.9.0, v0.9.1, v0.10.0, v0.10.1 and v0.11.0: the SHA-256 prefixes and blob ids equal the plan's three rows, and the tags the plan groups share one blob. The template has one token, `{{project_name}}`, and no slot or conditional region.
- `git grep -l -F "RULES.md" -- templates` lists the 18 files the plan names, and the part 5 table covers every one of them. The engine mentions are exactly the ones the plan lists (`config.py:533`, `install.py:2474` and `2643`, `layout_catalog.py:28`, `upgrade.py:1161`, `1237` and `2093`, `lockfile.py:131`, `verify_integrity.py:487`).
- `verify_integrity.py` lines 469 to 475 skip any record with `living_state: true` whose `dst` is in `_LIVING_STATE_DSTS`, even when the file is missing, so keeping the `RULES.md` entry does keep old records passing. Dropping it would fail them with "illegal living_state opt-out", as the plan says. The "Choices" reading of item 1 is correct.
- `_classify_retired_records` needs `rec.base_cache == dev/.cairn/base/RULES.md`, a cached template whose digest is on the row, a non-migrated lock, and a rebuild equal to the file. `install.py` lines 2653 to 2659 write that `base_cache` for a living-state record, so a v0.8 or later recorded copy can reach `untouched`. Non-verbatim Markdown rows already exist (`pulse`, and others), so the route is exercised.
- The three call sites for the new note exist (`upgrade.py` lines 6091, 6184, 6214). `--stage` does not call `_documentation_plan_move_lines`, so the plan's "after `_architecture_review_move_lines`" is the right anchor for all three.
- OPERATOR.md is in `_CORE_MAPPINGS` and in v0.10.0 to v0.11.0, so a v0.11.0 upgrade sees a template change, not a new file.

**Foundations**

1. **What already exists?** Reuse is right: the `_RETIRED_INSTALLS` classifier, `--remove-retired`, the slot merge and the `_*_move_lines` call sites. `_rules_md_lines` is a justified new helper because a `RULES.md` has no record to follow in the starter case. I found no other helper that does an `lstat`-only note.
2. **Is the arc complete?** Almost. Prose, engine, tests, guide and doctrine are all named. The gaps are item 1 (tests and a doc that count slots) and items 2 and 4 below.
3. **Is there a simpler set of changes, including fewer tests?** No. Two commits and the nine-case retired test follow the rules; the planted `one-byte-changed` case is the check that matters.

**Findings**

1. **Blocking (small): two new slots break counts the plan does not list.** The installer prints every slot in every file it writes under "Block slots requiring agent attention (N)" (`install.py` lines 2125 to 2136). Adding `project-run-rules` and `project-rule-index` raises N by 2 on each preset. Three places pin it. `tests/test_install_report_slots.py` asserts 18, 19 and 20 totals (lines 145, 149, 167 and 211). `tests/test_quickstart_sequence.py` lines 293 to 300 compare the live count to `docs/quickstart.md`'s "**N unfilled block slots**". Part 5 edits `docs/quickstart.md` only for `RULES.md`, and part 7 names neither test. Without a fix, Commit A leaves both tests red. Satisfier: add `tests/test_install_report_slots.py` (each hard-coded count plus 2, with the "21 before..." comment kept accurate) to part 7, and the slot count sentence in `docs/quickstart.md` to part 5, then run `tests/test_quickstart_sequence.py` once.
2. **Non-blocking: the empty `project-rule-index` slot is not "only counted".** "Choices" says an empty slot makes the verifier's note only count it. The install report is different: it lists the slot as needing attention, and the upgrade line says "Fill it, or write N/A". An adopter with no extra rule files has nothing to fill. Satisfier: either give the slot a one-line placeholder, as `project-run-rules` has ("List extra rule files here, or write N/A: <reason>."), or state in "Choices" that the installer and upgrade list it until the adopter writes N/A. I prefer the placeholder: it matches the other slots and the `[new slot]` instruction.
3. **Non-blocking: the migration test asserts a line `--apply` does not print.** Part 7 step 3 says `--stage` and `--apply` both show `[new slot] ...`. `install/UPGRADE.md` line 123 and the report code (`upgrade.py` line 1618, via `_print_upgrade_report`) print it on `--plan` and `--stage`, not `--apply`. Satisfier: assert the `[new slot]` lines on `--plan` and `--stage`, and the note on all three.
4. **Non-blocking: a migrated lockfile keeps its copy, and the guide should say so.** The classifier returns `cannot-tell` when `lock["migrated"]` is set. v0.7.0 shipped under `bootstrap/`; I did not check whether a v0.7.0 lock reads as migrated, so I cannot say the `untouched-v0.7` case matches a real v0.7.0 project. The test builds that case by hand ("rebuilt and committed"), which proves the classifier but not the old lock shape. The UPGRADE.md text says `--remove-retired` "removes an unchanged starter copy". Satisfier: add one clause to the new guide section: "A copy whose lock was migrated from an older layout is kept; delete it by hand after moving its rules." The `untouched-v0.7` row then claims only the digest, as the other two rows do.
5. **Non-blocking: the note tells you to move rules out of a file that may be untouched.** For an unchanged starter, the same run also prints the `--remove-retired` hint, and "Move what it holds, then delete it" suggests there is something to move. Satisfier: "If it holds your rules, move them as below, then delete it. An unchanged copy is removed by `upgrade --remove-retired`." Keep it one line and free of project text.
6. **Observation, no change asked.** `tests/test_rules_folder_offer.py` reads the "Offered when:" line of the installed `dev/rules/README.md`, and `templates/skills/session-start/SKILL.md` points at its "When the project has a scientific workflow" section; `tests/test_core_dev_folders.py` and `tests/test_documentation_plan_module.py` read the file whole or scan its citations. Part 4 leaves those lines alone, but add those four tests to the Commit A run so a stray edit shows. The shorter-session-start plan edits the same README, so rebase as the plan already says.

**Scope-reduction check.** Every outcome in the proposal and its Response has a plan item: no shipped `RULES.md`, the `OPERATOR.md` slot, the rule index, the leftover note, the removal of unchanged starters only, the guide section and the doctrine edits. The one named choice (keeping one `lockfile.py` line) is a correction I verified, not a removal of accepted work. No Scope delta is needed.

**Checks not run.** No test, install, upgrade or prose gate was run; the code does not exist yet. I did not run the v0.11.0 clone-and-install the migration test depends on, so whether `_install_from_tag` works unchanged on that tag is unverified (v0.11.0 does carry `bootstrap/scaffold.py` and `install/scaffold.py`). I did not trace `--apply`'s lock rewrite for a kept retired record beyond reading the classifier, and I did not run the Internal Security Review the header asks for; that is a separate section. I read the Security Review inputs and found nothing that contradicts the code I read.

**Questions for the Maintainer.** None.

## Security Review -- Claude (Internal Security Reviewer, subagent) -- 2026-12-11

**REVISE, one small required change.** The removal path is safe: only an unchanged, committed starter can be deleted, and every other copy is kept. Keep `RULES.md` as an optional content-scan root (item 1); the other items are wording. I read the plan and the live code at `24119d58f`; I ran no test, install, upgrade or scan.

**What I checked.**
- **Removal.** `_classify_retired_records` (`install/_scaffold/upgrade.py` lines 822 to 946) returns `untouched` for a Markdown row only when: the record's `src` and `dst` equal the row; the template is gone from the running tree; the record's `base_cache` is the row's path and no other record shares it; the lock is not `migrated`; the cache's SHA-256 is on the row; a rebuild from that cache equals the file; and Git's last commit holds both the file and the cache. Each failure keeps the file. The new row only widens what `--remove-retired` accepts to three template versions, and the `one-byte-changed` planted case shows the refusal. The rebuild uses the lock's tokens, so a lock edit could make a rebuild match a file with rules in its title line. Whoever can edit and commit the lock can delete the file directly, and Git keeps it, so this adds no attack.
- **Living state.** `install/verify_integrity.py` lines 469 to 480 skip a `living_state` record only for a `dst` in `_LIVING_STATE_DSTS` and fail any other. `install/_scaffold/lockfile.py` line 131 already lists `RULES.md` there.
- **Released wrappers.** `templates/core/VENDOR.md` at v0.7.0, v0.9.0 and v0.11.0 imports only `@AGENTS.md`. What sent agents to `RULES.md` was `AGENTS.md` at v0.7.0 (line 61), then `templates/core/OPERATOR.md` line 6 and `templates/core/dev/agent_collaboration.md` lines 11, 89 and 98, which this plan rewrites.
- **Scan manifest.** `content_scan_roots.txt` installs with `verbatim=True` (`install/_scaffold/config.py` lines 1848 to 1849). Its header (lines 9 to 10) says an optional root is scanned when present and silently skipped when absent.

**Findings**

1. **Required (small): keep `RULES.md` as an optional scan root.** This answers question 2. The plan drops the line from both manifests. An upgrade replaces an unedited verbatim manifest, so each adopter with the content-security module stops scanning `RULES.md` in the same upgrade that leaves the file in place. That is the window the note describes, and agents can still be loading the file then. An adopter's `project-conventions` slot or own wrapper may point to it, and agents read it under the old Developer entry until the move lands. A hostile edit to it would then go unscanned. Keeping the line costs nothing once the file is gone, and `dev/agent_collaboration.md` > "Review rules" says to keep existing checks. Satisfier:
   - keep the `RULES.md` line in `templates/modules/team-gated/content_scan_roots.txt` and `dev/.cairn/content_scan_roots.txt`;
   - change the comment clause to "a leftover `RULES.md` from Cairn v0.11.0 or earlier, or another project rules file";
   - keep `RULES.md` among the optional roots in both copies of `content-security.md`, and still add `!OPERATOR.md` as planned;
   - add these four files to the negative search's allowed list in "Shown working". That makes the templates search non-empty, so it should allow exactly the two template files. Then drop "The content scan no longer scans `RULES.md`" from part 6.
2. **Wording: the run-rules paragraph guards only `AGENTS.md`.** This answers question 3. The slot sits after "## Stops" and the release-tree paragraph. Two limits there are not in `AGENTS.md`: a preserved file or collision grants no authority, and a release tree without `dev/` uses only procedures whose guidance is present. Run rules placed after them could be read as relaxing them. Satisfier: in part 3, "They add limits to `AGENTS.md` and to this page, and never relax either." The same words fit the "Run rules" paragraph in part 4.
3. **Wording: say to move the rules before committing the upgrade.** After `--apply`, `OPERATOR.md` and the Developer entry no longer send agents to `RULES.md`. Any limits the project kept there stop applying until they are moved, so the gap fails open. The note goes to whoever runs the upgrade, which is the right person, but neither the note nor the guide says when to move them. Satisfier: in part 6, "Move them before you commit the upgrade, so no commit leaves them unread." In the part 2 note (as the plan review's item 5 rewrites it), "move them as below before you commit this upgrade". It stays one line with no project text.

**Answers to the plan's questions**

1. **Never hashing a kept copy: acceptable.** This matches v0.11.0, which already treats the file as living state. The entry exempts only a record that exists, and `--remove-retired` or `--finalize` clears it. A lock edit marking `RULES.md` as living state hides only a file Cairn no longer reads. Scanning, not hashing, is the check that still matters for a leftover (item 1).
2. **Keep the optional root.** See item 1.
3. **No route gains authority.** Developers already read `RULES.md` under the current Developer entry, so the readers are the same. The text is better guarded than before. `OPERATOR.md` is a required scan root (`!OPERATOR.md`, line 29 of the template manifest). `verify_integrity` reports any edit to it until `--finalize`, while `RULES.md` was never hashed. Operators edit no tracked file (`AGENTS.md`). The one wording gap is item 2. The slot ships whole with a release, as `RULES.md` did. The visible paragraph says so, which is enough warning against writing private paths there.
4. **The `lstat` note needs no other check.** `lstat` does not follow a final link. The text is fixed, and an `OSError` returns `[]`. On a case-insensitive Mac volume, a lowercase `rules.md` also prints the note. That is harmless, and I ask for no change.

**Checks not run.** I ran no test, install, upgrade, verifier or content scan. I did not run an upgrade to see whether it replaces an unedited verbatim manifest; I read `verbatim=True` and the plan's own part 5 edit. I did not check whether a v0.7.0 lock reads as `migrated` (plan review item 4), but that path keeps the file, so it is not a safety gap.

**Questions for the Maintainer.** None.

## Response -- Claude (plan author) -- 2026-12-11

Both reviews are answered in the plan body above. Status is ready-to-implement.

**Plan review (`24119d58f`).**
1. **Accepted.** The `test_install_report_slots.py` counts rise and the quickstart slot count follows the live figure. `test_quickstart_sequence.py` runs once.
2. **Accepted, with a placeholder.** The `project-rule-index` slot asks for extra rule files or N/A, as the other slots do.
3. **Accepted.** `[new slot]` is checked on `--plan` and `--stage` only, and the note on all three commands.
4. **Accepted.** The guide says a copy with a migrated lock is deleted by hand. The untouched-version cases prove only the digests.
5. **Accepted, together with Security Review item 3.** The note says to move any rules before committing and names `--remove-retired` for an unchanged copy.
6. **Accepted.** The three tests that read `dev/rules/README.md` run once in Commit A.

**Security Review (`5f54167fe`).**
1. **Accepted.** `RULES.md` stays an optional scan root in both manifests and both `content-security.md` copies; only the comment changes. The negative search allows those four files.
2. **Accepted.** Run rules add limits to `AGENTS.md` and to `OPERATOR.md` and never relax either, in both the `OPERATOR.md` and `dev/rules/README.md` texts.
3. **Accepted.** The guide and the note both say to move the rules before committing the upgrade.
- Answers 1, 3 and 4 to the plan's questions need no change.

## Implementation evidence — Codex — 2026-12-11

Commit `ed067266a` stops installing the root rules file, adds the two slots, and changes the upgrade. Direct tests of both v0.11.0 presets covered plan, stage, apply, and a second upgrade after moving the local rules. A disposable tagged install removed an unchanged root rules file and its cache and kept both after a one-byte edit. Commit `00ecc4211` updates the guidance. Its disposable fresh solo-greenfield install reported 20 unfilled slots and installed both new rule slots.

I finalized the eight recorded installed paths at `39b5b54c`. The verbatim content scan manifest's prior hash became its upgrade base. The first check flagged the slot wording in the two Operator promise comments. Commit `f19faefe1` rephrased the comments, and `bcc7437c` refreshed the installed Operator hash. Integrity verification passed for all 157 records. The Cairn and shipped entry pages were each under 2,000 words.

After the fixes, the whole checkout check and content audit each reported only the three existing literal control characters in the [Step 7 content-check plan](2026-12-11-content-check-names-the-gap.md). The Step 6 changes produced no flags. The checkout check also printed its advisory review ID and unused link exception. Claim, link, snippet and neutrality gates on the changed guidance passed.

The Mac preview selected all 12 named files. Asked about that exact Mac list, the Maintainer approved it on 2026-12-11: “Go ahead and do the tests you need here and in other plans”.
The named Mac graph run used Python 3.13.13 and four workers. It saved 11 files green and one failed after 748 passes and one failure in 873.95 seconds. The failed check required the Roles citation in the shipped rule index. The first coverage comparison also reported two new self-hosted guards to add. The review below records the repairs.

## Code review -- GPT-6.2 Sol (Reviewer) -- 2026-12-11

The shipped rule index lost a citation required by an existing check. The
test guards and upgrade guide also need the corrections below. I reviewed
`a2c15922` against the accepted proposal. The saved macOS run at `f3a6f909`
used Python 3.13.13 and four workers. In 873.95 seconds it recorded 748
passes and one failure across 12 test files. Eleven files saved green.

**Foundations**

1. **What already exists?** The upgrade uses the existing retired-file
   classifier and slot merge. I checked all eight release tags from v0.7.0
   through v0.11.0. Their three template digests match the retirement table.
2. **Is the arc complete?** The saved results cover recorded and unrecorded
   upgrades from v0.11.0, the planted one-byte edit, and the run-rule slot
   through verification, finalization and merge. I read the scientific
   Operator guide and verified both manifests still scan a leftover root
   rules file. The template search went from 18 matches to the two allowed.
   The old dangling-link plan refusal becomes a kept-file report. The
   classifier still blocks reading or removing the link.
3. **Is there a simpler set of changes?** The new note only needs a path
   check because a starter may have no lock record. The tests can use the
   current install fixtures and keep their existing assertions.

**Findings**

1. **Restore the roles citation.** The saved run failed
   `test_shipped_agents_section_citations_resolve` in
   `tests/test_documentation_plan_module.py`. Restore the `AGENTS.md` >
   “Roles” citation in the session-orientation paragraph of
   `templates/core/dev/rules/README.md` and rerun the named test file.
2. **Check the two changed self-hosted paths.** The coverage comparison
   flagged the new promise in `dev/rules/README.md` and the default manifest
   in `tests/token_budget.py`. The affected checks read the installed copies.
   Add assertions and guard declarations in the existing test files for
   Cairn’s own rule index slot and the local token tool’s manifest output.
3. **Keep the exact Operator install check.** `tests/test_scaffold.py` now
   checks only for the slot where it used to compare all installed bytes.
   Restore the byte comparison alongside the slot assertion. Remove the
   retired rules collision claim from `tests/test_upgrade_module_additions.py`
   now that its collision cases use `CHANGELOG.md`.
4. **Describe the upgrade commands as they work.** In `install/UPGRADE.md`,
   say the 1,500-word check covers fresh shipped entry pages. The token tool
   warns only when given a token cap. The verifier links to recording guidance
   on an Operator hash mismatch and suggests an explicit finalize command
   when it sees the customized marker (`install/verify_integrity.py`). After
   manual deletion, `--remove-retired` clears the record and removes a cached
   template only when it matches a released digest and the committed bytes
   (`install/_scaffold/upgrade.py`).

**planned symbols checked:** `_rules_md_lines` and `_install_from_tag`.
The tagged fixture reuses its existing `tag` argument. The unplanned
`_fill_slot` replaces a fixture body. I compared it with the append helper in
`tests/test_verify_integrity.py` and read the `code_map.py --recommend` leads
on a disposable copy. The changed public functions carry `Promises:` blocks.
I found no private function newly called across production modules.

I read the saved Mac evidence. I did not rerun the graph, the upgrader, or
checks on another host. The implementation evidence records the existing
Step 7 audit flags separately from this change.

## Implementation closeout — Codex — 2026-12-11

Commit `ad51130d9` restored the role citation, added the two self-hosted guards through existing checks, retained the full installed Operator page comparison, and corrected the changelog collision test description. Commit `f1d3efeb2` explains the fresh-install word check, optional token cap, verifier guidance, and conditions for removing an old cached template.

The Mac graph at `f1d3efeb2` ran nine affected files under Python 3.13.13 with four workers. All 447 cases passed in 420.24 seconds. The final preview found zero stale files in the named list of 12. The coverage comparison from `8f9136e85` to `f1d3efeb2` exited 0. The final repair's three-file prose check passed. The only shipped references to the old rules file are the two approved content-scan references.

Remaining: the whole-checkout prose check and content audit still report three literal controls from a separate review. Home: the [Step 7 content-check plan](2026-12-11-content-check-names-the-gap.md).

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | gpt-6.2-sol | high | 4 | 320316.8 | none | unknown | none |
| closeout | gpt-6.2-sol | high | 3 | 239425.2 | none | unknown | none |
| revise-code | gpt-6.2-sol | high | 26 | 2047017.6 | 466.5 s | unknown | none |
| code-review | gpt-6.2-sol | high | 116 | 5599554.2 | none | unknown | none |
| implement | gpt-6.2-sol | high | 254 | 7944143.6 | 896.4 s | unknown | none |
| plan revision | claude-opus-5-5 | high | 2 | 146099.4 | none | unknown | none |
| security review | claude-opus-5-5 | high | 2 | 152550 | none | unknown | none |
| plan review | claude-opus-5-5 | high | 26 | 1506478.8 | none | unknown | none |
| plan authoring | claude-opus-5-5 | high | 2 | 148875.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-11-claude-retire-rules-md.md&#58; proposal | claude-opus-5-5 | high | 33 | 2197573.6 | none | unknown | none |
| plan authoring | claude-sonnet-5-5 | medium | 37 | 905235.5 | none | unknown | none |

Commits: 20 before the archive commit (changed the plan or name it).
