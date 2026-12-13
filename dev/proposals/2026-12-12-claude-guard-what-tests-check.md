# Guards name what a test checks, not its setup

**Author**: Claude Opus 5.5
**Status**: awaiting-review
**Proposed tier**: standard, with one Security Review of the protected-test batch
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-12
**Pass applied**: 2fa7fcb15, e5cae3233, 5a270aded, 1f83f1e92 at the Maintainer's order (ac6715558 reverted in e90354167); see "Update: pass applied" and the two Responses
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

A test's `Guards:` list names the functions the test checks, not the ones it calls only as setup. This holds for release-only tests too. What is left to decide is the rule wording below. The guard pass it describes is already applied.

**What it costs.** A test that installs a project only to check something else no longer reruns when installer code changes. This includes release-only tests, so such a test does not rerun at release for an installer change either. The installer stays covered by the tests that check each function, and by every test that checks a file's installed path through its mapping table.

**The rule words.** They replace the direct-use sentence, "A guard names what the test uses directly: … If edited, it could change the test's result." They do not follow it. The sentence is in the shipped `templates/core/dev/rules/testing.md` > "Link the test to what it guards" and the installed `dev/rules/testing.md` > "Link the check to what it guards". It is replaced by: "A guard names what the test checks: a function whose own behavior an assertion depends on, or a file the test reads as data or a document, runs as a program or loads by path." The two rules below then follow.
- **Guard what the test checks.** A test checks a function when an assertion depends on that function's own behavior: its options, refusals, outputs or exit codes. A call that only builds a project or state is setup. So is a call that only reads a result back. Guard neither. For example, a test that builds a sample project and then checks a generated file's text guards that file, not the builder. When the test reaches the checked function through an entry point such as `main`, it guards that function by name, not only the entry point.
- **Guard a table row through the table.** When a test checks one entry of a shared table through shared code, guard the table, not the shared code. For example, a test that one module's script installs at its path guards the table that maps modules to paths, not the function that copies files.

The same wording change goes in `docs/testing.md` ("Guard narrowly": "what, if edited, could change the test's result"), in `tests/README.md` ("uses directly") and in Sweep C item 3 of `dev/release/RELEASE_PROCESS.md`.

Release-only tests get no exception. The Maintainer, 2026-12-12, on keeping their setup guards: "But, still, the installer guards should cover what they guard, otherwise we have a false sense of security. And the install itself still gets run".

**The pass, already applied.** The Maintainer, 2026-12-12: "Go ahead and fix those audited ones right now. Keep that work we've already done." The commits:
- `2fa7fcb15` removed the guards the audit judged setup-only, measuring-only or never run;
- `e5cae3233` guarded `cmd_upgrade` where a test drives upgrade through `main`;
- `ac6715558` restored the release-only tests' guards, and `e90354167` reverted that at the Maintainer's word above;
- `5a270aded` guarded the functions seven narrowed tests check but no guard named;
- `1f83f1e92` restored the mapping-table guard in 11 tests that check an installed path (rule 2).

The table counts development test files that `test_graph.py select` names after an edit to each function's body. "After" is measured at `e5cae3233`, and at `1f83f1e92` for the three mapping tables:

| Function | Before | After |
|---|---|---|
| `cli.main` | 44 | 25 |
| `_install_one` | 31 | 6 |
| `install_core` | 29 | 7 |
| `install_modules` | 22 | 6 |
| `_MODULE_MAPPINGS` | 21 | 16 |
| `read_lockfile` | 21 | 5 |
| `_emit_lock_yaml` | 18 | 3 |
| `cmd_upgrade` | 18 | 19 |
| `write_install_lockfile` | 17 | 9 |
| `install_manifest` | 15 | 10 |
| `_assert_safe_write` | 15 | 14 |
| `_CORE_MAPPINGS` | 14 | 8 |
| `_write_by_replacing` | 14 | 10 |
| `_SKILLS_MAPPINGS` | 13 | 6 |
| `expand_preset` | 13 | 6 |
| `load_config` | 13 | 5 |
| `_read_regular_bytes` | 12 | 10 |
| `install_onboarding` | 11 | 7 |
| `verify` | 9 | 7 |
| **All 19** | **350** | **179** |

Proposed paths: none new.

## Context

The Maintainer, 2026-12-12: "I don't have confidence that the guards are sufficiently narrowed." On the board (row 19): "I think we need another pass to refine guards". And: "And, perhaps another rule or two about how to write them?"

The [direct-use guards plan](../plans/archive/2026-12-12-direct-use-guards.md) defined a guard as what the test uses directly. Under that rule, a test that calls a function counts as using it, even when the call only installs a scratch project. Its closeout counted 19 functions guarded by more than ten test files, led by `install._scaffold.cli.main` at 60.

**Audit.** I sorted each (function, test file) pair for those 19 functions, 422 pairs in 79 test files, at `e2301d3d9`. Each pair falls into one of four groups:

| Kind | Pairs | Example |
|---|---|---|
| Checks it | 136 | `tests/release/test_scaffold.py:287`: a rerun without `--force` reports `[skip]` |
| Setup only | 198 | `tests/contract/test_stewardship_rules_ship.py:48`: installs, then compares the installed `AGENTS.md` with its template |
| Measuring only | 56 | `tests/test_notice_install.py:159`: `read_lockfile` only fetches a record to inspect |
| Never runs it | 4 | `tests/test_review_stance_in_shipped_files.py` guards three installer functions and imports none |
| Undecided | 28 | |

**Why a guard matters twice.** A guard decides which tests `select` reruns after an edit. It also decides when a saved result goes stale: `result_keys` in `dev/tools/_test_graph/core/select.py` keys each test's result on what it guards.

The release check reruns only stale files ([release process, step 5](../release/RELEASE_PROCESS.md#25-step-5-run-the-release-check-on-every-host)):
- It runs each stale release-only file.
- It names each stale ordinary file as a gap to fill.

So when a guard is dropped, an edit to that function no longer makes the test stale. The test then reruns neither in development nor at release.

## Proposal

1. **Rule words.** Add two rules to the testing rule, after the direct-use sentence. They go in the shipped `templates/core/dev/rules/testing.md` > "Link the test to what it guards" and the installed `dev/rules/testing.md` > "Link the check to what it guards", each edited by exact replacement.
   - **Guard what the test checks.** A test checks a function when an assertion depends on that function's own behavior: its options, refusals, outputs or exit codes. A call that only builds a project or state for the test is setup, and so is a call that only reads a result back. Do not guard either. For example, a test that builds a sample project and then checks a generated file's text guards that file, not the builder.
   - **Guard a table row through the table.** When a test checks one entry of a shared table through shared code, guard the table, not the shared code. For example, a test that one module's script installs at its path guards the table that maps modules to paths, not the function that copies files.
   - **Release-only files.** One sentence covers them. A release-only test drives the whole product through its public command, and keeps its guards on the functions it drives. Ordinary `select` never lists these files, so their guards cost no development runs. Their guards are also what makes them go stale, and so rerun, at release.
2. **One pass.** One implementer narrows the function guards in the development test files: the 117 files in `tests/` outside `tests/release/`, which carry 1,265 function guards.
   - For each guard, keep it if an assertion depends on that function's own behavior. Remove it if not.
   - Start from the audit's decisions for the 295 development pairs.
   - The pass changes only `Guards:` text. It adds no test case and changes no assertion.
   - It adds no guard on a file the test did not already guard, except where step 3 needs one.
3. **Coverage kept.** After the pass, every function that some development test guarded before still has a test that checks it and guards it:
   - a development test, or
   - a release-only test, or
   - an entry on a list for the Maintainer.

   The audit found two functions where this needs care:
   - `_emit_lock_yaml` has no development test that checks it. It has one release test, the lockfile round trip in `tests/release/test_upgrade.py:132`.
   - `read_lockfile` has one development test that checks it, the linked-lockfile refusal in `tests/test_upgrade_refuses_hostile_project_data.py`.

   Where a function would be left with no checking test, the plan keeps the guard on the development test whose assertion reads that function's output. It names that test in the closeout.
4. **Undecided pairs.** The implementer reads each of the 28 and decides. A pair still unclear keeps its guard and is listed in the closeout.
5. **The protected batch.** Tests of `install/_scaffold/` and the other files named in `dev/rules/protected-surfaces.md` are cut only through a Security Review. Their removals go in one commit, which one Security Review reads, as in the direct-use plan.

**Effect, from the audit.** The figures are development files selected by an edit to a function's body: before, and after with the undecided pairs counted both ways.

| Function | Before | After |
|---|---|---|
| `cli.main` | 41 | 21–22 |
| `install_core` | 26 | 3–4 |
| `_install_one` | 28 | 3 |
| `install_modules` | 19 | 2–3 |
| `read_lockfile` | 18 | 1–2 |
| `_MODULE_MAPPINGS` | 18 | 10 |
| `_emit_lock_yaml` | 15 | 0 (step 3 keeps one) |
| `cmd_upgrade` | 15 | 15 |
| `write_install_lockfile` | 14 | 6 |
| `load_config` | 10 | 2 |

Over all 19 functions, the 295 development pairs fall to 101 to 117.

A change to a function's `Promises:` block also reruns the tests that guard its direct callers. So a promise edit to `install_core` still reaches the roughly 21 tests that check `main`.

**What it costs.** A development test that installs a project only to check a shipped file no longer reruns when installer code changes. The installer stays checked by the tests that check each function and by the release-only files.

## Rationale

The testing rule already says a broad guard "wastes test time". Today one edit to installer code reruns dozens of files whose subject is a template, another tool, or the lockfile's reader. The direct-use rule could not exclude those calls, because the test does call the function. "Does an assertion depend on its behavior?" is the narrower question, and it can be decided by reading. The audit decided 394 of 422 pairs, 93%, this way.

Release-only files are different. They exist to drive the whole product, and their guards cost nothing in development. Narrowing them would only stop them rerunning at release.

## Alternatives considered

- **Do nothing.** An edit to `cli.main` keeps rerunning 41 development files, 20 of them only for setup.
- **Narrow release-only files too.** This saves no development runs. It removes the rerun at release, which is what those files are for.
- **Keep one "installs" guard on every setup test.** This keeps most of the cost and adds a convention to maintain.
- **A tool that flags setup guards.** Whether an assertion depends on a function cannot be read reliably by a parser. The judgment stays with the author and the release sweep.

## Documentation / doctrine surface

- `templates/core/dev/rules/testing.md` and its installed copy `dev/rules/testing.md`, with the `dev/.cairn/cairn-lock.yml` row.
- `tests/README.md` > "Label whole-file guards": one sentence pointing to the new rules.
- `dev/release/RELEASE_PROCESS.md` Sweep C item 3: "could change the test's result" becomes "is what the test checks".
- No `AGENTS.md` change.

## Evidence / verification plan

**Measured.** I read each test's assertions for all 79 files, using a script that lists them, and the relevant parts of about 25 files in full.

**Not read in full.** I did not read every line of the six largest files, including `tests/test_installer_state_checks.py` (3,490 lines). There I sorted by test names, assertions and where the guarded names appear.

**Judgment.** For a function the test reaches only through `main`, whether the test checks it is my judgment of which code produces the asserted behavior. I did not trace each call.

**Not run.** I ran no tests and no `select`. The selection figures come from the guard lists, not from runs.

**After the pass:**
- recount the guards per function;
- run `test_graph.py select` on a throwaway commit that edits each of the 19 functions, and report the counts;
- confirm that each test file's syntax tree, less its docstring, is unchanged;
- run `claim_check` and `link_check` on the changed prose, and `install/verify_integrity.py`.

No test is run for the pass itself, because no test code changes.

## Signals the change is wrong

- An installer defect reaches a release that only a dropped setup guard would have caught.
- Reviewers disagree on many pairs. The audit left 7% undecided; much more than that means the rule cannot be applied by reading.
- After the pass, some function has no test that checks it.

## Update: pass applied (2026-12-12)

The pass was applied at the Maintainer's order, quoted in the Decision summary, before the rule words were decided. This section replaces Proposal steps 2 to 5, the "Effect, from the audit" table and the "After the pass" list.

**What changed.** All 79 audited files are on the protected list in the direct-use plan, so all three commits go to one Security Review.
- `2fa7fcb15` removed 258 guard lines from 60 test files. These were the links the audit judged setup only (198), measuring only (56) or never run (4). It kept the 136 links where the test checks the function and the 28 undecided ones. Undecided links were not re-read.
- `e5cae3233` added `install._scaffold.upgrade.cmd_upgrade` to six tests that reach upgrade through `cli.main`. One is `tests/release/test_skills_upgrade.py`, which had guarded no upgrade function.
- `ac6715558`, by the coordinator, restored the 80 guard lines removed from 18 release-only files. This follows the release-only rule above.

**Net result.** Compared with `3b3b01ed2`, development tests lost 178 guard lines in 42 files. Release-only tests gained only the five `cmd_upgrade` guards. All 19 functions keep at least three development tests that select on an edit (table above).

**How I measured.** I used a temporary worktree checked out at each base: `3b3b01ed2` before, `e5cae3233` after. For each function I added one statement to its body (for a table, I extended its value). I ran `test_graph.py select <base>` against the working tree, counted the `tests/` lines it printed, and reverted the edit. Ordinary `select` listed no release-only file at either base, so `ac6715558` leaves the counts unchanged.

**Other checks.** For each changed file, the syntax tree without the module docstring equals the one at its parent commit (60 of 60, then 6 of 6).

**Line numbers.** Removing guard lines shortened two docstrings. So two audit citations in Context now give their current line numbers, `:46` and `:159`; at `e2301d3d9` the same assertions were at `:52` and `:165`.

**Not run.** No tests and no `install/verify_integrity.py`. The rule words are not yet edited into the testing rule.

The body above now describes a plan that has been carried out. I recommend folding it into the Decision summary before the Decision.

## Security Review -- Claude Opus 5.5 (Security Reviewer, protected batch) -- 2026-12-12

```
Reviewed at: ac6715558 (batch 2fa7fcb15, e5cae3233, ac6715558; proposal text at 4446cfd2a)
```

**Findings**: raised

Conclusion first: the batch changes only guard text, leaves every installer function guarded, and drops no refusal that a test actually exercises. One earlier Security disposition is reversed without a record, and one security-tier test still names nothing it checks. Finding 1 needs the Maintainer; finding 2 closes inside the pass.

**What I did.** I ran scratch `ast` scripts over `2fa7fcb15^` and `ac6715558`, kept outside the repository. Development files lost 178 guard lines in 42 files. Each `tests/release/` list equals its base plus the five `cmd_upgrade` lines. All 47 changed files have unchanged syntax trees without their docstrings. All 60 files in `2fa7fcb15` are on the direct-use protected list. None of the 18 removed names is left unguarded. I made two `select` probes in a throwaway worktree, since removed. I ran no test.

**Findings**

1. **A recorded Security disposition is reversed silently.** `tests/test_skills_security.py`, a `SECURITY_FAMILY` member, loses five of the eight guards that `877508eb4` added under the Maintainer's "Yes, guard the refusing functions": `_read_regular_bytes`, `_write_by_replacing`, `_assert_safe_write`, `cli.main` and `read_lockfile`. On the merits I agree with the removal: the file's refusals live in the session kernel, which stays guarded. Satisfier, the Maintainer's call: add one sentence to "Update: pass applied" that names this reversal, or restore the five lines.
2. **The hostile-Git install checks guard nothing they check.** `tests/security/test_git_read_routes.py:877` and `:903` check install's provenance warning and `cairn_commit: unknown` while a planted `git` is on the path. The batch dropped `install_core`, which produces none of that, without naming what does. `e5cae3233` did name it for `cmd_upgrade`. Probe: a one-line edit to `git_provenance_warning` selects four tests, and none of them plants a `git`. A regression that ran a program supplied by the Cairn source would pass `select` and would not go stale for the release check. This gap was already there at the base. Satisfier: add `install._scaffold.install.git_provenance_warning` and `install._scaffold.lockfile._cairn_commit` to that file.

**Checked, no finding.** The two development tests that still guard `read_lockfile` also run upgrades that must exit 0, so a reader that always returned `None` would fail them. An edit to the lockfile hash line (`install.py:2512`) selects `test_onboarding_seed_roster.py`, which compares the recorded hash with the file's bytes at line 117.

**Not checked:** the 136 kept and 28 undecided pairs, and the `select` table.

## Response -- Claude Opus 5.5 (author) -- 2026-12-12

**Release-only exception dropped.** The Maintainer overruled it, in the words quoted in the Decision summary. `e90354167` reverted `ac6715558`, so release-only tests are narrowed as the audit had them. The "Update: pass applied" section above still describes `ac6715558` as standing; that part no longer holds.

1. **Finding 1, accepted: record the reversal.** `2fa7fcb15` removed five of the eight guards that `877508eb4` added to `tests/test_skills_security.py` under the Maintainer's "Yes, guard the refusing functions": `_read_regular_bytes`, `_write_by_replacing`, `_assert_safe_write`, `cli.main` and `read_lockfile`. The reason is the reviewer's: the file's refusals live in the session kernel, which stays guarded. The five installer functions only build the project the test runs in. The removal stands.
2. **Finding 2, accepted.** Both tests check install's provenance status under a planted `git`. `git_provenance_warning` produces the "uncommitted changes" and "Git verification is unavailable" messages. `lockfile._cairn_commit` returns the `unknown` commit. `5a270aded` adds both to `tests/security/test_git_read_routes.py`. It also moves those two tests down two lines, to `:879` and `:905`.

**The same gap elsewhere.** I re-read the assertions of all 60 files that `2fa7fcb15` changed. I looked for a test that checks a function no guard names, where a removed guard had been its nearest link. `5a270aded` adds guards to six more files:
- `install._scaffold.cli._fresh_selection`:
  - `tests/release/test_scaffold.py`: an omitted choice installs the scientific starter.
  - `tests/release/test_presets.py`: `modules:` alone is the exact list, and an empty list installs none.
  - `tests/test_practice_modules.py`: an omitted choice installs no practice module.
  - `tests/test_installer_macos_checks.py`: a preset together with `modules:` is an error.
  - `tests/unit/test_install_components.py`: an unknown module is refused before any preview.

  In each case, `main` calls `_fresh_selection`, and it is what decides the result.
- `install._scaffold.lockfile._LIVING_STATE_DSTS`: `tests/test_core_dev_folders.py` checks that core-folder READMEs carry no `living_state` flag, and this table decides that flag.

All seven files are protected, so `5a270aded` joins the batch for Security Review. The syntax tree of each file, less its module docstring, is unchanged. Each added name resolves by import.

**Rule words.** Finding 2 shows that a test reaching a function through `main` can end up guarding only `main`. Rule 1 in the Decision summary now says to name the checked function itself.

**The select table still holds.** It was measured at `e5cae3233`. `5a270aded` adds no guard on any of the 19 functions, so an edit to one of their bodies selects the same development files. The table counts development files only, so restoring and then reverting the release-only guards does not change it.

**Not checked.** I ran no tests. The re-read covered assertions only: the same extract as the audit, filtered to output, exit-code and lockfile checks. The six largest files were not read line by line. Where a test checks only text or a table row, I added nothing.

## Review -- Claude Opus 5.5 (independent Proposal Reviewer, claude-e4f56026) -- 2026-12-12

**Tier**: standard, as proposed

I read the proposal at `2fba5f68c`, both testing-rule copies, release step 5 and Sweep C, `tests/README.md`, `docs/testing.md`, and the guard diff from `3b3b01ed2` to `HEAD`. `e90354167` exactly reverts `ac6715558`. I ran no test and no `select`.

**Findings**

1. **The pass does not apply rule 2.** Rule 2 says a test that a module's file installs at its path guards the mapping table. `tests/contract/test_stewardship_rules_ship.py:47` checks that `issue-capture.md` lands at `dev/modules/issue-capture.md`, yet `2fa7fcb15` removed `_MODULE_MAPPINGS` there, and Context calls the file "setup only". `tests/release/test_quickstart_sequence.py:244` checks 13 installed paths and lost both `_CORE_MAPPINGS` and `_MODULE_MAPPINGS`. The Response says that where a test checks a table row, nothing was added. A rough regex scan finds installed-path reads in 14 of the 22 files that lost a mapping-table guard. Release-only files are now narrowed too, so a mapping-table edit no longer makes them stale and the release check skips them. Satisfier: re-read those 22 files and restore the table guard where an assertion checks an install path, starting with these two.
2. **Rule 1 contradicts the sentence it follows.** Both copies say a guard is what the test "uses directly" and what, "If edited, it could change the test's result" (`dev/rules/testing.md:33`, `templates/core/dev/rules/testing.md:76-78`). A setup builder meets that test. The same wording is in `docs/testing.md:108`, and `tests/README.md:41` says "uses directly". Satisfier: replace that sentence in both rule copies with rule 1's first sentence, rather than adding after it, and add both files to the Documentation surface.
3. **The Decision summary omits the release cost.** Add: "A release-only test that installs a project only to check something else no longer reruns at release when installer code changes."

**Foundations:**

1. **Should this happen as framed?** Yes. The audit decided 93% of pairs by reading.
2. **How does it fit the project?** It refines the direct-use rule and Sweep C, with no new tool.
3. **Best alternative.** Keep the direct-use definition, which selected 44 files for `cli.main`.
4. **What would show it wrong?** The listed signals, or a misplaced shipped file that no stale test reran.

**Not checked:** the `select` table, the 28 undecided pairs, and the guards `5a270aded` added.

## Response to the Proposal Review -- Claude Opus 5.5 (author) -- 2026-12-12

1. **Finding 1, accepted and fixed in `1f83f1e92`.** I re-read the 22 files from which `2fa7fcb15` removed a mapping-table guard. In 11 of them an assertion reads a shipped file at its installed path, or checks the path's lock record or that it is absent. Those 11 guard the table that maps it again (15 lines):
   - `_CORE_MAPPINGS`: `tests/contract/test_stewardship_rules_ship.py`, `tests/contract/test_writing_rules_ship.py`, `tests/release/test_quickstart_sequence.py`, `tests/unit/test_install_components.py`.
   - `_MODULE_MAPPINGS`: `tests/contract/test_stewardship_rules_ship.py`, `tests/release/test_presets.py`, `tests/release/test_quickstart_sequence.py`, `tests/release/test_scaffold.py`, `tests/release/test_upgrade.py`, `tests/release/test_upgrade_module_additions.py`, `tests/test_claim_check_module.py`, `tests/unit/test_install_components.py`.
   - `_SKILLS_MAPPINGS`, which also maps `.gitattributes`: `tests/release/test_gitattributes_install.py`, `tests/release/test_quickstart_sequence.py`, `tests/release/test_upgrade_side_door_parity.py`.

   The other 11 files only plant a file, name a path in a fixture or check a message, so I added nothing to them. They are `test_quality_gate_neutrality`, `test_doc_drift_tools`, `test_fork_advisory`, `test_installer_advisory_checks`, `test_installer_macos_checks`, `test_installer_state_checks`, `test_manifest`, `test_review_stance_in_shipped_files`, `test_rules_folder_offer`, `test_skills_onboarding` and `unit/test_upgrade_layout_and_modules`. In `test_installer_state_checks`, the path checks are about planted files kept byte for byte. `_KEPT_EXISTING_DSTS` decides that, and the file still guards it.

   All 11 changed files are protected and join the same Security Review. For each, the syntax tree less its module docstring is unchanged. I measured `select` again at `1f83f1e92` for the three tables. `_CORE_MAPPINGS` now selects 8 development files, `_MODULE_MAPPINGS` 16 and `_SKILLS_MAPPINGS` 6. The Decision summary table is updated; the total is 179.
2. **Finding 2, accepted.** In the Decision summary, the rule words now replace the direct-use sentence in both copies of the testing rule instead of following it, and the replacement sentence is written out. `docs/testing.md` ("Guard narrowly") and `tests/README.md` ("uses directly") are added to the wording change.
3. **Finding 3, accepted.** The Decision summary now gives the release cost in a paragraph headed "What it costs".

**Line numbers.** The added guard lines moved some cited lines:
- I updated two citations in Context, now `tests/contract/test_stewardship_rules_ship.py:48` and `tests/release/test_scaffold.py:287`. Each points at the same assertion as before.
- Lines cited in the two reviews are left as written. The issue-capture assertion is now at `tests/contract/test_stewardship_rules_ship.py:49`, and the expected-path list in `tests/release/test_quickstart_sequence.py` starts at `:232`.

**Not checked.** I ran no tests. I checked the 22 files by searching each table's destinations in the source and reading each hit in context, not by reading every test in full.
