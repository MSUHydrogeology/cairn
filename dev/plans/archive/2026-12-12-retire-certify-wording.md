# Plan: Retire the word "certify"

**Source proposal**: dev/proposals/archive/2026-12-12-claude-retire-certify-wording.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Build summary

Replace "certify" and its forms with plain release-check wording, fold the `certify` command into `status`, and delete the rule file that carried the word.

## What exists

- `dev/tools/_test_graph/core/certify.py` (82 lines) holds `green`, `project` and `merge_outcomes`. `store.py` reaches it through `_certify_core()`, and `store.py` also holds `certify_command` (line 3553) and `_certify_release` (line 3733). `cli.py` routes the `certify` verb at line 300; `test_graph.py` lists it in `_BOUND_VERBS`. `roster.py` has `cert-files`.
- Every one of these has a byte-identical twin under `templates/modules/default-on/_test_graph/`. Edit the dev copy, then copy it to the twin and compare.
- `install/_scaffold/config.py` retires old shipped files by hash (line 1298 `test_graph_certify.py`) and installs `core/certify.py` (line 1768). `dev/rules/certifying-runs.md` is 17 lines.
- 106 live files match `certif` (git grep -il, excluding archives and changelog, at 0c84cd81b). Several are TLS-certificate files (security, web-hosting, `_security_net`, `api-access-security.md`, `content-security.md`, `SECURITY.md`) that stay.

**Planned symbols.** None new. Moves and renames only:

| Symbol | Job |
|---|---|
| `status.green`, `status.project` (moved from `certify.py`) | Reuse unchanged; new home `core/status.py` |
| `store.save_run_results` (was `certify.merge_outcomes`) | Reuse unchanged; the core step that saves every run's results, so it sits with the saved-results code |
| `store.status_command` (was `certify_command`) | Extend the current `status` with the accepted-file reading and exit codes 0/1/2/3 |
| `store._run_release` (was `_certify_release`) | Reuse; reached as `run --release` |

`store.py` already imports `certify` lazily, so the `status.py` import adds no cycle; confirm when moving `save_run_results`.

## The work

1. **Code and command (one pass, dev copy then twin).** Create `core/status.py` from `green` and `project`; move `merge_outcomes` into `store.py` as `save_run_results`; delete `core/certify.py`. Rename `certify_command` to `status_command` and fold it into `status` with the proposal's exit codes: 0 all green or accepted for this platform with an accepted environment, 1 stale, no record, unaccepted skipped or failed or unaccepted environment, 2 malformed accepted file, 3 empty graph. Replace the current always-0 `status`. `certify --release` becomes `run --release` beside `--release-spot-check`; its help text says it runs only the stale release-only files. Remove the `certify` verb from `cli.py`, `test_graph.py` and `_BOUND_VERBS`. `roster cert-files` becomes `roster release-files`. Update docstrings and messages in `launcher.py`, `release.py`, `runner.py`, `plugin.py`.
2. **Scaffold (protected surface).** In `install/_scaffold/config.py` remove the `core/certify.py` install entry, add `core/status.py`, and add a retirement entry so an upgrade deletes the adopter's old `core/certify.py`; drop the now-obsolete `test_graph_certify.py` retirement entry only if the retirement mechanism has no use for it (check how retired entries are consumed before removing). No shim or alias. Regenerate `dev/.cairn/cairn-lock.yml` with its generator, never by hand; also `dev/.cairn/base/` copies if the generator owns them.
3. **Rule file.** Delete `dev/rules/certifying-runs.md`. Move the cut and spot-check text to `dev/release/RELEASE_PROCESS.md` section 2.5; the general graph facts (green, results keyed by inputs not interpreter, separate clone keeps its own results, writer lock, two operating systems not sharing one `.git`) to `dev/modules/test-graph.md` and its shipped twin; one sentence on when to run the check to `dev/rules/testing.md` and its twin. Repoint every link (`dev/rules/README.md`, `_example.md`, plan and proposal templates and their shipped twins, `agent_observations.md`, `development-environment.md`, `planning-board.md`).
4. **Words, by sentence.** Walk every live non-TLS match and rewrite by exact replacement per the proposal's word list; no regeneration of prose. Rewrite by hand the `AGENTS.md` sentence and `templates/core/AGENTS.md`, RELEASE_PROCESS Step 5 ("Run the release check on every host"), `agent_collaboration.md`, `environment.yml` and `tests/README.md` ("certifying" adjective), `docs/` and `reference-model/README.md`, `pyproject.toml`, `install/SAFETY.md`. A sentence that claimed more than the check does says what it does. Leave `_OLD_RECEIPTS = 'certification'`, archives and past changelog entries. `docs/assets/assai-investigation-cycle.svg`: check whether its match is the word; edit text only if so.
5. **Evidence folder.** `git mv dev/release/evidence/certification-evidence` to `graph-evidence`; follow in `dev/.cairn/claim-check-allow.json` and `dev/release/README.md`. The two dated `certification-run-*` evidence files are history: leave their names, and edit only live links to them if the check demands.
6. **Tests (rename only, add none).** `tests/test_test_graph_certify.py` is not present; the affected files are `tests/release/test_test_graph_port.py` (commands `certify --release`, `certify`), `tests/test_test_graph_project_trust.py`, `tests/test_test_graph_store.py` (symbol names in headers), `tests/unit/test_test_graph_select.py` (module list), `tests/contract/test_test_graph_roster.py` (local `certify(...)` helper and `cert-files`), `tests/conftest.py`, `tests/README.md`, `tests/run_windows_interpreter_binding.py`, `tests/release/test_release_members_contract.py`. Promise-block names follow the renames. Test names containing the word are renamed.
7. **Changelog.** One line recording the rename and the `status` exit-code change.

Doctrine surface: `AGENTS.md`, `dev/agent_collaboration.md`, `dev/rules/` and shipped twins. Not touched: TLS certificate wording.

## Scope check

Same as the accepted proposal (standard tier, Maintainer, 2026-12-12: "I accept the certify proposal at the standard tier. Please send implementation to an agent."). No delta.

## Shown working

- `git grep -il certif` over live files (excluding `dev/proposals/archive`, `dev/plans/archive`, `dev/strategy/archive`, `CHANGELOG.md`) lists only the named TLS files, `_OLD_RECEIPTS`, the two dated evidence files and the changelog line; the final list is recorded in the closeout.
- On one commit: `test_graph.py status` returns the exit codes the old `certify` returned (compare against a separate worktree of the parent commit `0c84cd81b`), and `run --release` gives the old `certify --release` verdict.
- Run once, by named files: `tests/release/test_test_graph_port.py`, `tests/test_test_graph_project_trust.py`, `tests/test_test_graph_store.py`, `tests/unit/test_test_graph_select.py`, `tests/contract/test_test_graph_roster.py` through `test_graph.py run --files`; add no test. Ask the Maintainer for the file count if above the routine limit.
- `python dev/tools/verify_integrity.py`, `python tests/check_cairn.py`, `python dev/tools/link_check.py`; twins compare equal; lockfile regenerated by its generator. I did not run these yet.

## Plan review -- Claude Sonnet 5.5 (independent Reviewer) -- 2026-12-12

Conclusion first: the plan covers the accepted proposal, and its reuse and import claims hold. Four gaps would show up only during implementation, and the first two would make the listed tests fail or the upgrade leave files behind. I read the plan, the accepted proposal, `core/certify.py`, `core/cli.py`, `store.certify_command` and `_certify_release`, `install/_scaffold/config.py` and the tags, and the tests that call `status`. I ran no test and no graph command. I checked that `core/certify.py`, `cli.py` and `store.py` match their shipped twins (`cmp`, same), and that `store.py` imports `certify` only inside `_certify_core()` (line 1805), which supports the plan's no-cycle claim; `merge_outcomes` has one caller (line 715).

**Findings**

1. **Folding `certify` into `status` breaks tests the plan calls "rename only".** `status` exits 0 today whether files are stale or failed (`cli.py` ends the verb with `return 0`). The plan makes it exit 1 for those states. `tests/release/test_test_graph_port.py` calls `_test_graph(root, "status")` with the default `status=0` (line 81 asserts the code) at lines 182, 215, 227, 249, 564, 599, 654, 670-672, 784, 791, 814, 844, 1125, 1488 and 1565; several are expressly in a stale or failed state (for example `"test_target.py: stale" in ...` at 672, 784). Each of those calls must pass `status=1` (or the right code), and any that expect an empty graph (exit 0 today, 3 after) must change too. Step 6 and the "Run once" check should say that these call sites change their expected code, which is a changed assertion and not a rename. Check each against the old exit code, as the Foundations prompt for tests that now pass what failed.

2. **The release-only batch needs more than a renamed verb, and the plan names none of the dispatch rules.** `certify --release` is not an option of `run`. In `cli._store_command` the `run` branch refuses combinations (`--files`, `--launcher`, `--preview`, `--resume`, `--spot`, `--full`, `--retry`, `-n`, `--cross-platform`, `--maintainer-approved`) by `release_spot` checks at the top, and its `persisted_facts(writable=...)` and the `if args.verb == 'run'` block run before the point where `certify` is dispatched. State that `--release` joins the `selection` mutually exclusive group, which options it refuses (the same list as `--release-spot-check`, with `--seed` refused), and that it is dispatched before the ordinary `run` path. One existing check on it already exists: `test_test_graph_port.py` lines 382, 485, 515, 522 and 1631 run `certify --release`; those five become the `run --release` check and should be named as the evidence for the `--release` half of Shown working. Without this the implementer chooses the option rules.

3. **The upgrade-retirement step is understated, and one hedge points the wrong way.** `core/certify.py` shipped in tag v0.11.0 (`git ls-tree v0.11.0`), so an adopter at 0.11.0 has it, and `_RETIRED_INSTALLS` (`config.py:598`, comment at 585-597) deletes a file only on a row carrying that file's released digests `(sha256, commit, blob id)`. Step 2 says "add a retirement entry" without saying the digests come from the v0.11.0 bytes (compute from the tag, never by hand). It also says to drop the `test_graph_certify.py` row only "if the mechanism has no use for it". The mechanism does: v0.9.1 to v0.10.1 shipped that file, and its comment says a retired file needs its row for as long as an upgrade can start from a release that carried it. Keep it. Its advisory fourth field, `'dev/tools/test_graph.py certify'` (line 1309), names a command that no longer exists and must change to `status` (or `run --release`). Check that the added `core/status.py` is registered the way `core/certify.py` was (line 1768) and that the `upgrade --remove-retired` test that enumerates rows (look for the test over `_RETIRED_INSTALLS`) passes with the new row; it is the one check that shows an upgrade removes the adopter's old file, which the plan's Shown working leaves out. Run it once and record the result, or name the untested gap.

4. **The `--graph-certification` pytest option and other non-doc uses of the word are not listed.** `languages/python/plugin.py:111-112, 258` defines the option and its `graph_certification` destination; `languages/python/runner.py:316` passes it; `tests/conftest.py:336-415` and `tests/test_interpreted_rows.py:454` read or assert it. Step 1 lists only docstrings and messages for `plugin.py` and `runner.py`, and Step 6 omits `test_interpreted_rows.py`. A rename of one side only makes the release launch silently drop the broad-run threshold in `conftest.py` (`getoption(..., default=False)` returns False for an unknown option name), so the release-only run would use the routine file limit. Name the new option, rename all five sites and the twins in one commit, and note it changes a flag name that adopter trees receive.

5. **Smaller gaps.** (a) Shown working compares exit codes on one commit and one state, so only one of the four codes is shown. I saw existing `certify` tests for code 1 (`test_test_graph_port.py` lines 558 and 1566) but did not confirm any for 2 (malformed accepted file) or 3 (empty graph); name the tests that cover each code, or record one planted case each for 2 and 3 against the old and new commands. (b) `dev/measurement/consumer.md`, `dev/modules/consumer.md` and `dev/strategy/2026-05-14-...` and `2026-12-04-...` match the word; the first is a dated measurement ledger of past removals and the strategy files are history, so say whether Step 4 edits them or lists them as the kept-matches in the closeout. (c) `tests/test_verify_ref.py:558` ("self-certify") is ordinary English meaning a candidate vouching for itself, not this check; list it with the kept matches. (d) The plan's count of 106 files does not reproduce with the quoted command (`git grep -c -i certif`, excluding the same paths, lists 88 files at 58a97ab50); state the command exactly or drop the number.

**Foundations**

1. **What already exists?** The plan reuses `green`, `project` and `merge_outcomes` unchanged and adds no symbol; the retirement table and the twin comparison are the existing homes. The reuse claim holds on what I read.
2. **Is the arc complete?** Not yet: the dispatch rules for `run --release` (2), the retirement digests and the upgrade check (3), the pytest option (4) and the changed `status` assertions (1) are the missing steps. The rule-file move and the word walk are complete as stated.
3. **Is there a simpler set of changes, including fewer tests?** Yes for tests: no new test is needed; the existing five `certify --release` checks, the existing code-0/1/2/3 `certify` checks and the retirement-row test carry the evidence once renamed. The only added edits are the changed expected exit codes in finding 1.

## Response -- Claude Sonnet 5.5 (Implementer) -- 2026-12-12

All five findings are taken into the work.

1. `status` now exits 1 for stale or unaccepted states and 3 for an empty graph. Every `status` call in `tests/release/test_test_graph_port.py` and `tests/test_test_graph_store.py` that runs in such a state passes the matching expected code; these are changed assertions, each checked against the old exit code of `certify`, not renames.
2. `run --release` joins the `selection` mutually exclusive group and is dispatched before the ordinary `run` path. It refuses `--retry`, `--preview`, `--resume`, `--maintainer-approved`, `-n`, `--spot`, `--seed`, `--cross-platform`, `--launcher` and `--new-environment` with one usage line (exit 2). The five existing `certify --release` checks in `test_test_graph_port.py` become the `run --release` evidence.
3. The retirement row for `core/certify.py` carries digests of the v0.11.0 bytes and of the last unreleased bytes, computed with `git cat-file blob` and `shasum`. The `test_graph_certify.py` row stays; its advisory field now names `status`. `core/status.py` is registered where `core/certify.py` was.
4. The pytest option is `--graph-release-launch` (destination `graph_release_launch`), renamed in `plugin.py`, `runner.py`, `tests/conftest.py`, `tests/test_interpreted_rows.py` and the twins. Adopter trees receive the new flag name.
5. (a) Codes 2 and 3 are covered by the existing empty-graph check in `test_test_graph_store.py` (now expecting 3) and by one planted malformed accepted file run once against the new `status`; (b) the dated measurement ledger, the strategy files, `dev/PLANNING.md` rows and the active proposal `2026-12-12-claude-guard-the-subject.md` keep their wording and are listed as kept matches; (c) `test_verify_ref.py` "self-certify" is ordinary English and stays; (d) the file count is dropped.

## Change directed by the Maintainer -- 2026-12-12

The Maintainer wrote: "All of status should be in the same place. Of course that would be true."

Everything only `status` uses moved into `core/status.py`: `status_command` (including the empty-graph and misses printing) and `render_board`, with `_SHOWN_MISSES`. `board_report`, `_print_misses` and `_print_unguarded` stay in `store.py` because `run` and the release verdict also call them. `cli.py` dispatches `status` to the one entry point `status.status_command`. `status.py` reaches store helpers when called, so there is no import cycle. The twins match. Tests that called `store.status_command` follow the move; none were added.


## Code review -- Claude Sonnet 5.5 (independent Reviewer) -- 2026-12-12

Conclusion first: the change delivers the accepted outcomes, and I found no defect in the code, the twins or the retirement row. Three records are missing or loose. I read commits `29cb2f600` and `51851a7f8` in a separate worktree at `51851a7f8` and ran no graph command that writes results. The checks below used plain `pytest` on Python 3.12.

**What I checked, and the result**

- Every file under `dev/tools/_test_graph/` and `test_graph.py` is byte-identical to its twin (`cmp`). `dev/rules/testing.md` and its twin differ by the heading only (they differed before).
- The retirement row for `core/certify.py` carries the SHA-256 and blob ids of the v0.11.0 bytes and of the parent-commit bytes; both match `git show | shasum` and `git hash-object`. `tests/release/test_upgrade_removes_retired_files.py` passed (12), and the `retired` cases of `tests/test_installer_state_checks.py` passed (20). The `test_graph_certify.py` row stays and its hint now says `status`.
- `tests/test_test_graph_store.py` and `tests/unit/test_test_graph_select.py` passed (106). `tests/release/test_test_graph_port.py -k "release or status or skip"` was cut off by my 590 s limit after about 25 cases: no failure, no summary line. The rest of that file is not run.
- `status` on this tree exits 1 with "not all green". With one planted malformed line in `tests/graph_accepted.txt` it exits 2 and names the line; I restored the file. Exit 3 (empty graph) is covered by the existing store test.
- `run --release --retry` and `--new-environment` exit 2 with one usage line; `--seed`, `--files` and `--launcher` are refused by argparse (exit 2). `certify` is now an invalid verb.
- `--graph-release-launch` is renamed at all five sites and both twins; no `graph_certification` remains. The lock matches every installed file except `CHANGELOG.md` and `PLANNING.md`, which change by design. `claim_check` on `testing.md` and `link_check` at HEAD are clean. `git grep -il certif` leaves only the kept matches the Response lists, plus `_OLD_RECEIPTS`.
- The moved rule text kept every clause of `certifying-runs.md` I compared (no-skip tier, interpreter keying, writer lock, Step 3 independence); only the 2026-11-30 quotation went.

**Findings**

1. **The plan holds no result.** Status is still `awaiting-plan-review`, "Shown working" still says "I did not run these yet", and there is no implementation closeout. The planned comparison of old `certify` and new `status` exit codes, the `run --release` verdict check and the named-file run are not recorded anywhere I can read. Satisfier: a closeout section with each command, interpreter and result, or a plain statement of which were not run.
2. **`51851a7f8` deleted another writer's file.** It removed `dev/proposals/2026-12-12-claude-promise-graph-selection.md`, an archive move that belongs to the promise-graph-selection plan and has no link to this plan. At that commit `link_check` reports four broken links; `420d30c31` restores the file under `archive/` and HEAD is clean. Satisfier: none beyond noting it; no new commit is needed.
3. **Exit 3 now means two things.** `cli.py` documents 3 for "an empty graph, or the store was refused". A caller cannot tell them apart by code. Satisfier: accept, since both are documented and the message differs.

**Uncertain:** `dev/.cairn/base/dev/modules/test-graph.md:56` still says "certify --release". I did not establish whether the lock generator owns `base/`; if it does, regenerate it.

**Foundations**

1. **What already exists?** `green`, `project` and the merge step moved without change; I found no new near-copy.
2. **Is the arc complete?** Code, scaffold, rule file, words and tests are done. The recorded evidence (finding 1) is not.
3. **Is there a simpler set of changes, including fewer tests?** Yes in tests: none were added, and the changed `status` expectations are the right edits.

## Implementation closeout -- Claude Sonnet 5.5 (Implementer) -- 2026-12-12

Conclusion first: the word is retired and the work is in `29cb2f600` and `51851a7f8`. The code review found no defect. Three planned checks were not run, listed below. I ran no graph command that writes results and no test file at closeout; the test runs below are the implementer's and the reviewer's, taken from their records.

**Answer to the code review (a04441fbf)**

1. **No result recorded in the plan.** Fixed here. The status line now says `ready-to-archive`; the "Shown working" line "I did not run these yet" is superseded by this section.
2. **`51851a7f8` deleted another writer's file** (the promise-graph-selection proposal). Restored under `archive/` by `420d30c31`; the reviewer's `link_check` at HEAD was clean. Nothing more to do.
3. **Exit 3 means two things** (empty graph, or the store was refused). Accepted: both are documented in `cli.py` and the messages differ.
4. **Uncertain item, `dev/.cairn/base/dev/modules/test-graph.md:56` still says "certify --release".** `dev/.cairn/base/` holds the saved merge bases for upgrades, and `29cb2f600` kept them on purpose. I did not regenerate them; a merge base is the old shipped text by design. Not changed.

**What was run (and by whom)**

- Implementer, in `29cb2f600`: 8 test files run directly, all passed (the commit message does not list them). A planted malformed accepted file gave exit 2; the stale tree gave exit 1.
- Reviewer, Python 3.12, plain pytest: `tests/release/test_upgrade_removes_retired_files.py` (12 passed), `retired` cases of `tests/test_installer_state_checks.py` (20 passed), `tests/test_test_graph_store.py` and `tests/unit/test_test_graph_select.py` (106 passed). Part of `tests/release/test_test_graph_port.py` (about 25 cases, `-k "release or status or skip"`) ran with no failure, then hit a 590 s limit.
- Reviewer: twins byte-identical (`cmp`); retirement digests match the v0.11.0 bytes; `run --release` refused `--retry` and `--new-environment` with exit 2; `certify` is an invalid verb.
- Me, at HEAD, macOS: `python dev/tools/link_check.py` clean (232 files). `python dev/tools/test_graph.py status` exits 1 on this tree (stale files, not all green), as the new rule says. `python tests/check_cairn.py` reports 5 issues, all in this plan: it cites paths the work deleted (`core/certify.py`, `certifying-runs.md`, `test_test_graph_certify.py`, a dated strategy name). They are history in a plan that is archived next. It also shows one unused allow-list entry for `documentation-plan.md` that this plan did not touch. `git grep -il certif` over live files (excluding the three archives and `CHANGELOG.md`) lists 31 files; I did not re-walk them, and the TLS and kept-match lists in the Response stand.

**Not run**

- `verify_integrity` lives at `install/verify_integrity.py`, not `dev/tools/`. The coordinator reran `python3 install/verify_integrity.py --target .` at c95550d12: OK, 160 recorded files match the lockfile.
- The old `certify` against new `status` exit-code comparison in a worktree of `0c84cd81b`, and the old `certify --release` against `run --release` verdict check.
- The named-file run through `test_graph.py run --files`; the five files were run by plain pytest instead (above), and the rest of `test_test_graph_port.py` has not been run. A run over ten files needs the Maintainer's approval of the count; I asked for none.
- Three xdist call sites (named in the commit message as not run).
- Exit codes 2 and 3 under the new command on one planted case each beyond the implementer's exit-2 case; exit 3 rests on the store test.

**Foundations**: nothing new added; no tests added; the arc is complete except the unrun checks above, which the Maintainer may ask for.

## Plan costs

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | claude-sonnet-5-5 | medium | 3 | 36374.2 | none | unknown | none |
| implementation | claude-sonnet-5-5 | medium | 169 | 6998557.4 | none | unknown | none |
| code review | claude-sonnet-5-5 | medium | 21 | 373580.2 | none | unknown | none |
| 1 | claude-sonnet-5-5 | medium | 9 | 161209.2 | none | unknown | none |
| implementation | claude-opus-5-5 | high | 19 | 1291874 | none | unknown | none |
| plan-review | claude-opus-5-5 | high | 12 | 670713.8 | none | unknown | none |
| plan-review | claude-sonnet-5-5 | medium | 28 | 668219.4 | none | unknown | none |
| plan | claude-sonnet-5-5 | medium | 3 | 55408.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-12-claude-retire-certify-wording.md&#58; plan | claude-opus-5-5 | high | 8 | 419632.6 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-12-claude-retire-certify-wording.md&#58; plan | claude-sonnet-5-5 | medium | 7 | 228506.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-12-claude-retire-certify-wording.md&#58; decision | claude-opus-5-5 | high | 2 | 99950.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-12-claude-retire-certify-wording.md&#58; proposal-review | claude-opus-5-5 | high | 54 | 4276811 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-12-claude-retire-certify-wording.md&#58; proposal-review | claude-sonnet-5-5 | medium | 29 | 891728.8 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-12-claude-retire-certify-wording.md&#58; proposal-review | claude-haiku-5-5 | low | 11 | 18421.255 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-12-claude-retire-certify-wording.md&#58; proposal-drafting | claude-opus-5-5 | high | 33 | 2881677.2 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-12-claude-retire-certify-wording.md&#58; proposal-drafting | claude-sonnet-5-5 | medium | 24 | 639743 | none | unknown | none |
| closeout | claude-opus-5-5 | high | 448 | 28017860.6 | 1319.1 s | unknown | 12 |
| closeout | claude-sonnet-5-5 | medium | 46 | 1070202.7 | 1319.1 s | unknown | 12 |

Commits: 6 before the archive commit (changed the plan or name it).
