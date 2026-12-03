# Plan: Fold the tier roster into the graph

**Source proposal**: [accepted proposal](../proposals/archive/2026-11-30-claude-fold-the-tier-roster-into-the-graph.md)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md, dev/rules/conventions.md

## Build summary

Cairn's test roster will live in `pyproject.toml` beside the graph's settings, read by one new pinned module, and `tests/tier_inventory.py` and `tests/test_tiers.json` will be gone.

The *roster* says each test file's tier and which hosts run it at certification. The change is heavy (it touches the release reader and the Consumer checker) and must be finished and reviewed before the Maintainer prepares the step 2 signing, which carries it.

## Source proposal

The Maintainer accepted it (heavy; Decision 2026-11-30): roster in a sibling table `[tool.test_graph_roster]`, new module `dev/tools/test_graph_roster.py`, signed with step 2, `list --json` kept with the same output, `cert-files --write` cut (with its two tests, Security Review finding 6), and residual risk S5 accepted. This plan does not extend `SECURITY_FAMILY`.

## Scope

Surfaces: `pyproject.toml` (new table only; `[tool.test_graph]`, its hash and `load_config`'s rules unchanged), the new module, `test_graph.py`, `test_graph_run.py`, `graph_release.py`, `consumer.py`, their tests, five documents. Left alone: `pulse.py`, `gauge.py`, `install/_scaffold/layout_catalog.py:151` (a historical move row), `_origin_path_config`.

**Reuse.** The new module is `tests/tier_inventory.py` moved (`git mv`) and edited by exact replacement. The `pyproject.toml` read is split out of `load_config`, not copied.

### Documentation / doctrine surface

Files named in C3, including one methodology line.

## Sequence

**Start condition.** Implementation begins only after `2026-11-30-the-graph-is-how-cairn-tests.md` has finished its C5 and the other agents' commits settle (`git log` and claims checked first). Three other open plans touch the same files and must be settled or sequenced first: `2026-11-30-bring-modflow-tools-graph-features-into-cairn.md` (`test_graph_run.py`, `test_test_graph_port.py`, `certifying-runs.md`), `2026-11-28-whole-file-guards-and-run-limit.md` (the same two files) and `2026-11-24-graph-release-certification.md` (`graph_release.py`). Nobody runs the whole graph while a chunk is edited. C1 deletes what the runner, the release reader and Consumer still read until C2, so C1 and C2 are committed back to back with no graph run between. Each chunk is one commit, by explicit paths. Interpreter: the `cairn` environment's Python 3.13.

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Module, data and their tests. Sonnet. | start condition | roster in TOML; new module |
| C2 | Callers: runner, release reader, Consumer. Sonnet. | C1 | no caller reads the old files |
| C3 | Documents and one changelog entry. Sonnet; prose gates only. | C1 | wording |
| C4 | One-time comparison, real `open_candidate` call, closing run. Sonnet. | C1 to C3 | recorded results |
| C5 | Security Review of the C1 to C3 diff. A fresh agent on a larger model; it edits nothing. | C4 | appended review |

**C1.** (a) `test_graph.py`: split the read of one folder's `pyproject.toml` (regular non-link file, 64 KiB, UTF-8, TOML) out of `load_config` as `read_pyproject(folder)`, which returns the parsed dict or None when there is no file; `load_config` calls it and accepts and refuses exactly as before. (b) `pyproject.toml`: after `[tool.test_graph]`, last in the file, add `[tool.test_graph_roster]` with `system_independent` (37 patterns), `[[tool.test_graph_roster.tiers]]` (5, today's order) and `[[tool.test_graph_roster.release_only]]` (7). Comments replace the `about` strings. One pattern changes: `test_test_tiers` becomes `test_test_graph_roster`. (c) `git mv tests/tier_inventory.py dev/tools/test_graph_roster.py`, then edit: the loaders read the table through `read_pyproject`; a missing table or malformed entry refuses in every entry point (never "all hosts"); the keys `system_independent`, `tiers` and `release_only` are each required, and a table without one refuses; the duplicate tier-name check stays. Add `files_for_host(root, host)` and `release_only_paths(root)`, each returning a set. Verbs: `check`, `list [TIER] [--json]`, `cert-files [--host]`, `release-only [--host]`. `files` and `--write` go; `list --json` bytes are unchanged. `git rm tests/test_tiers.json`. (d) `git mv tests/contract/test_test_tiers.py tests/contract/test_test_graph_roster.py`: import `from dev.tools import test_graph_roster`, write the `_config` helper's TOML by hand with inline values only (`release_only = [...]`, so the `not-a-list` and `not-an-object` ids keep their cases), and pass `config` as a file named `pyproject.toml` (the loaders call `read_pyproject(config.parent)`). Point `Guards:` at the moved files. Add `test_a_duplicate_tier_name_is_refused`. (e) `tests/check_cairn.py`: add the new module to the owned-tool set at line 900 (it flags unowned `dev/tools` files). `tests/test_gate_manifest.py`: delete the `tests/test_tiers.json` Guards line (the file never read it).

**C2.** (a) `test_graph_run.py`: replace `_tier_files` with `_roster(root)`. It reads `read_pyproject(root)`. It returns None only when the `test_graph_roster` key is absent, and refuses any other value that is not a table. With None: `_release_only_files` gives no files, `_platform_files` raises "this check requires Cairn's test roster". With the table it imports `test_graph_roster` at that moment (the lazy pattern of `_release_support`) and calls the two functions. Add verb `roster ...`, which passes its arguments to the module's `main` and refuses without the table. A project with no roster table never loads the module, so modflow_tools can adopt the file unchanged. (b) `graph_release.py`: `required` (line 88) swaps `tests/tier_inventory.py` for `dev/tools/test_graph_roster.py`; `_import_roster(root)` repeats the `test_graph_certify` steps (remove from `sys.modules` and the package after `_verify_readers`, import again, `_module_at`); `_import_roster` also requires `roster.test_graph is test_graph`, the object `graph_release` itself uses, and checks `_module_at(root, roster.test_graph, 'dev/tools/test_graph.py')`. The roster module imports `test_graph` the way `graph_release` does and calls `test_graph.read_pyproject`, never a name imported from it, because the roster module reads the candidate's `pyproject.toml` through whichever `test_graph` the process imported. `open_candidate` uses it, calls `certification_files(..., config=root/'pyproject.toml', require_tracked=True)` and `classify`. (c) `consumer.py`: `_TIERS = "pyproject.toml"`; `_security_entry` parses TOML and takes `tool.test_graph_roster.tiers` in file order, with today's missing and duplicate refusals; a TOML error becomes the fixed text "protected tier configuration is not valid TOML". (d) Tests: in `graph_root` (`test_test_graph_port.py:73`) cut the copied `pyproject.toml` at `[tool.test_graph_roster]`; the cross-platform test (`:982`) writes a fake `dev/tools/test_graph_roster.py` and a one-line table instead of the fake selector. `test_consumer.py`: fixture carries `pyproject.toml` with the security tier; the `bad-tier` case becomes a duplicate TOML key; add case `no-tier-table`: a missing `tool.test_graph_roster.tiers`, or one that is not a list of tables, raises 'missing or duplicate security tier'. Add to `tests/contract/test_test_graph_roster.py`: `test_certification_loads_the_roster_module_from_the_candidate` (a decoy `test_graph_roster` placed in `sys.modules` is replaced when `graph_release._import_roster(ROOT)` runs; with a scratch root the foreign copy raises "foreign origin"; a separate stand-in module with a foreign `__file__`, set in `sys.modules` and as the package attribute before `_import_roster` runs, is refused) and `test_a_missing_roster_table_refuses_certification` (the module already imported; a scratch `pyproject.toml` with the table deleted makes `certification_files(..., require_tracked=True)` raise). The fingerprint test appends a roster table to the `graph_root` copy, computes `hash`, `nativeHash` and the whole `environment_fingerprint`, changes one roster value, recomputes, and asserts all equal.

**C3.** By exact replacement. `tests/README.md` lines 47, 49, 51 and `dev/measurement/README.md:35`: commands become `python -B dev/tools/test_graph_run.py roster cert-files|check|release-only|list --json`; "`hosts.system_independent` in `tests/test_tiers.json`" becomes "`system_independent` in `[tool.test_graph_roster]` of `pyproject.toml`" (likewise `release_only`; `hosts.` also appears at `tests/README.md` 49 and 51). `dev/rules/certifying-runs.md` lines 21, 22 and 24: same, with the link to `../../pyproject.toml`. `dev/modules/consumer.md:15`: path only. `docs/methodology/coordination.md:384`: "`tools/test_tiers.json`" becomes "the graph's configuration". Read `docs/methodology/rationale.md` > "How the doctrine evolves under evidence" (line 460) and record whether this one-clause line triggers its rate-limit gate. `CHANGELOG.md`: one Minor `Changed` entry under Unreleased (a Cairn-only development tool), in plain words, linking this plan.

**C5.** Reads the committed diff against S1 to S5 (Acceptance criteria). It runs each planted case with its check removed and shows the test failing. It confirms from the diff and the planted `test_graph` stand-in that the roster module's reader of the candidate's `pyproject.toml` comes from the candidate's own `dev/tools/test_graph.py`.

## Acceptance criteria

- **C1.** `roster check` passes on the converted table; a `pyproject.toml` with the table removed refuses; the moved tests pass under plain `pytest`. The old-versus-new comparison is C4.
- **C2.** The release reader loads the roster module from the candidate commit like `test_graph_certify`; the two C2(d) tests hold, and a real `open_candidate` call refuses a candidate with no roster table (C4). Consumer compares the security entry's position and content from `pyproject.toml`; a sweep whose base lacks the table refuses, so the first sweep starts after this change.
- **C3.** `git grep -n -F -e tier_inventory.py -e test_tiers.json -e hosts.system_independent -e hosts.release_only -- . ':!dev/plans' ':!dev/proposals' ':!dev/release' ':!dev/strategy' ':!dev/PLANNING.md' ':!tests/fixtures/gate_manifest.json' ':!install/_scaffold/layout_catalog.py'` finds nothing.
- **C4.** Comparison, `open_candidate` results, collection lists, prose gates and the Mac graph run recorded; Linux and Windows named as waiting.
- **C5.** One Security Review record with ACCEPT, or findings to fix.

Tests (ids from `python -B -m pytest --collect-only -q` on the C1 parent and on HEAD). The roster file keeps 31 of the 33 ids in `tests/contract/test_test_tiers.py`, same names and parameters, new path (one test per refusal class). Cut, Security Review finding 6: `test_cert_files_write_refuses_an_existing_path_and_leaves_it_alone`, `test_cert_files_write_saves_the_printed_lines_to_a_new_absolute_path`. No other refusal test is cut. New in `tests/contract/test_test_graph_roster.py`: `test_a_duplicate_tier_name_is_refused` (C1), `test_a_missing_roster_table_refuses_certification` and `test_certification_loads_the_roster_module_from_the_candidate` (C2). New in `tests/test_test_graph_port.py`: `test_a_roster_edit_changes_neither_the_settings_hash_nor_the_environment_fingerprint`. In `tests/test_consumer.py`, `bad-tier` keeps its name but its message changes, so its id changes; `no-tier-table` is new. The proposal's "Tests required" line asks for a test that `roster cert-files` gives today's lists. This plan departs from it: a permanent list would go stale with each new test file and the old tool is deleted, so C4 records a one-time comparison instead, and the moved per-host tests stay as the permanent guard.

## Scope delta

**Scope delta**: preserved

## Verification

**Changed promises.** The roster's home, the `roster` commands, the release reader's and Consumer's roster source. Owners: the new module and the documents.

**C4 steps.** (1) One-time comparison on one tree: in a scratch worktree at C1's parent, copy in the new module, `test_graph.py` and the roster table (generated from `tests/test_tiers.json` by a scratch script, never by hand), and restore the one pattern to `test_test_tiers`. `check`, `cert-files` for `mac`, `linux` and `windows`, `release-only` and `list --json` must equal the old tool's output byte for byte. Record the commit, the per-host counts (the reviewer measured Linux 88, Windows 89, release-only on the Mac 20) and a digest of each list. (2) Collection lists before and after for four test files: the roster test file (old name before, new after), `tests/test_test_graph_port.py`, `tests/test_consumer.py` and `tests/test_gate_manifest.py`; the difference must equal the lists above. (3) Prose gates on the C3 files: `python dev/tools/claim_check.py <file>` one file at a time (capture the exit code), `python dev/tools/link_check.py`, `python dev/tools/sync_doc_snippets.py --check`, `dev/tools/content_scan.py`. (4) One real `open_candidate` call, `python -B` under Python 3.13, in a clean detached clone of the C3 commit outside the repo: once with the table, once after a scratch commit deletes it. Record both results; the second must refuse. (5) Closing runs in a clean detached worktree at the reviewed commit, outside the repo (`git worktree add --detach <path> <sha>`; the store is shared through the git common directory, and a run is voided if tracked files change during it). Take the list from `python -B dev/tools/test_graph.py coverage BASE HEAD`, then `python -B dev/tools/test_graph_run.py run --cross-platform --files <list>` on the Mac. Include the canary file `tests/unit/test_merge_module.py` in the list: a named run with a stale canary stops with status 4, and `--files` filters the canary to the named list. A list over ten files needs the Maintainer's approval in chat of the exact wording "host: Mac; files: <the list>" before the run. The runner's own test files run with plain `pytest`, and the plan records the command and result.

**Signing list (the Maintainer's step 2 signing).** Pinned file removed: `tests/tier_inventory.py`. Pinned file added: `dev/tools/test_graph_roster.py`. Pinned files whose hash changes: `tests/check_cairn.py`, `tests/test_gate_manifest.py`. Files the signing pins for the first time and this plan edits: `test_graph.py`, `test_graph_run.py`, `graph_release.py`, `consumer.py`; with the new module, 12 first-time pins in all (the 11 the glob already adds, plus it). Not pinned, no action: `pyproject.toml`, `tests/test_consumer.py`, `tests/test_test_graph_port.py`, the documents. Ids: the signed manifest holds 69 ids under `tests/contract/test_test_tiers.py`; the graph plan already retired 36 of them, and 33 exist now. All 69 leave, and 34 appear under `tests/contract/test_test_graph_roster.py` (31 renamed, 3 new). The signed manifest holds no id from `tests/test_test_graph_port.py` or `tests/test_consumer.py`. `ordinary_test_files` maps a file name to its hash: the old name leaves and the new name enters with its hash. The two stale ids at `tests/fixtures/gate_manifest.json:4299` and `:7276` belong to the graph plan's list, not this one. This plan edits no manifest.

**Board waits (owner: the Maintainer-side Cairn Developer session, which also owns VM sync and signing preparation; none is a condition of finishing).** (1) Linux and Windows graph results for the C4 file list: that session syncs the hosts and returns each host's graph results. (2) The step 2 signing, which waits for this plan's code review. (3) The first Consumer sweep, which starts after this change. This follows the graph plan's accepted precedent, though `testing.md` asks for green results on required platforms before archive.

**Not checked.** No run on Windows or Linux; no `repin` or signing; S5 stays as accepted (9 of 51 security-tier files protected only by the roster). I ran no check while writing this plan; its commands name Python 3.13.

Proposed paths: `dev/tools/test_graph_roster.py`, `tests/contract/test_test_graph_roster.py`

## Plan review -- Claude Sonnet 5.5 (Reviewer) -- 2026-11-30

```
Reviewed commit: ac0b934172496c61fb6ca6dfbd89f9627eb86bc3
```

**Obligation**: Internal
**Tier**: Internal
**Verdict**: REVISE
**Findings**: raised (1 blocking)
**Elapsed**: unknown
**Tokens**: unknown

**Steelman.** Two configurations and a subprocess for one roster become one table in `pyproject.toml` and one small pinned module, with the split between signed code and candidate data unchanged. The plan carries every accepted item (sibling table, new module, step 2 signing, `list --json` kept, `--write` and its two tests cut, S5 accepted) and drops none. It adds only consequences: the `roster` verb, `read_pyproject`, the renamed test file, and the C5 review.

**Foundations**

1. **Should this happen as framed?** Yes. Every cited line and count exists: 554 lines, 33 ids (collect-only, Python 3.13.13), `required` at `graph_release.py:88`, `_tier_files` at `test_graph_run.py:1895`, `_TIERS` at `consumer.py:28`, `check_cairn.py:897-903`, `test_gate_manifest.py:13`, `graph_root` at `:73`, the cross-platform test at `:982`, `consumer.md:15`, 5 tiers, 37 patterns, 7 groups. A whole-repo `git grep -n -F` finds no consumer the plan misses (pulse and gauge read a saved JSON file).
2. **Best alternative.** Keep the plan. A one-time host-list comparison is right; a permanent one would be a copy of the roster that goes stale with each new test file (finding 2).
3. **What would show it wrong.** A slipped pattern in the 37 (neither `check` nor the moved tests catch a dropped one), or C1 left red (finding 1).

**Findings**

1. **Blocking. Two new tests sit in C1 but test C2 code, and no route to `open_candidate` is given.** `test_a_missing_roster_table_refuses_certification` and `test_certification_loads_the_roster_module_from_the_candidate` need `_import_roster`, which C2(b) writes. The unit suite never runs the real `open_candidate` (it needs 3.13, `-B` and committed readers; `test_test_graph_port.py:294` replaces it). Closing words: "Move both tests to C2(d). The first calls `graph_release._import_roster(scratch)`: a decoy `test_graph_roster` in `sys.modules` is replaced, and a copy from another folder raises 'foreign origin'. The second deletes the table from a scratch `pyproject.toml` and asserts `certification_files(..., require_tracked=True)` raises, after the module was already imported. C4 adds one real `open_candidate` call on a clean detached clone of the C3 commit, once with the table and once without (scratch commit), and records both results."
2. **Non-blocking. The C1 comparison cannot hold literally.** `list --json` reports line counts, and C1 edits three test files, so it differs from the parent; `cert-files` also re-sorts the renamed file. Closing words: "C4 step 1 runs old and new on one tree: at C1's parent, copy in the new module, `test_graph.py` and the TOML table, restore the one pattern to `test_test_tiers`, and require byte-identical output for all three hosts and `list --json`." Also say the TOML is generated from the JSON by a scratch script (hand copying 37 patterns risks the slip above), and record the commit, per-host counts (measured: Linux 88, Windows 89, release-only Mac 20) and a digest of each list in the plan. The proposal's "gives today's lists ... on one recorded commit" is then met by a record, not a test; say so.
3. **Non-blocking. The moved-test rule needs two sentences.** (a) `_config` must emit inline values only (`release_only = [...]`), or the `not-an-object` and `not-a-list` ids cannot be written and the "same parameters" claim fails. (b) Loaders keep `config: Path`; it must be a file named `pyproject.toml`, since `read_pyproject(folder)` takes `config.parent`. No duplicate-tier test exists today, so that test is new, as stated.
4. **Non-blocking. The settings-hash test is right in aim, thin in text.** Read: `hash` and `nativeHash` cover `tool.test_graph` only (`test_graph.py:2623-2626`); the fingerprint uses `[project]`, `tool.pytest` (`pytest_config` is `pyproject.toml`; `test_graph_run.py:1269-1274`), `environment.yml`, python, programs and that hash (`:1415-1420`). A sibling table changes none. Closing words: "The test appends a table to the fixture (which cuts it), computes `hash`, `nativeHash` and the whole `environment_fingerprint`, changes a roster value, recomputes, and asserts all equal."
5. **Non-blocking. Signing list.** (a) The signed manifest holds 69 ids under the old file (the `for` plan retired 36); "all 33 leave" is measured against HEAD. (b) It holds 0 ids from `test_test_graph_port.py` and `test_consumer.py`, so the line adding one id there changes nothing; drop it. (c) `ordinary_test_files` maps name to hash: "swaps the name and hash". (d) Name the two stale ids (`gate_manifest.json:4299`, `:7276`, retired in `91fe996e`) by pointer to the graph plan's list, so they are not read as this plan's. (e) The 11 first-time pins number 12 with the new module; say so.
6. **Non-blocking. C3.** `certifying-runs.md` carries `hosts.system_independent` at 21 and `hosts.release_only` at 24, not only line 22; `tests/README.md` 49 and 51 likewise. The C3 `git grep` would miss them: add `-e 'hosts.system_independent' -e 'hosts.release_only'`. State whether `CHANGELOG.md` gets an entry (it says each change adds one under Unreleased). The cited anchor "Adaptive-doctrine rate-limit gate" is not a heading in `rationale.md`; the section is "How the doctrine evolves under evidence" (line 460).
7. **Non-blocking. Start condition.** "The graph plan" is ambiguous. Four in-flight plans touch the same files: `2026-11-30-the-graph-is-how-cairn-tests.md` (its C5 is the named start), `2026-11-30-bring-modflow-tools-graph-features-into-cairn.md` (`test_graph_run.py`, `test_test_graph_port.py`, `certifying-runs.md`), `2026-11-28-whole-file-guards-and-run-limit.md` (implementing; the same two files) and `2026-11-24-graph-release-certification.md` (`graph_release.py`). Name them. C1 also deletes what `graph_release`, `_tier_files` and Consumer still import until C2; say C1 and C2 are committed back to back with no run between.
8. **Non-blocking. C4 and waits.** Step 2's "four test files" is unnamed. Step 4 does not name the canary: a named run with a stale canary stops with status 4 (`test_test_graph_port.py:1019-1030`), and `--files` filters the canary to the named list (`test_graph_run.py:2687-2695`). The board waits follow the graph plan's accepted precedent, though `testing.md:26-29` asks for green on required platforms before archive; "Maintainer-side session" is not an owner, so name one.
9. **Plain language and length.** Top and terms are clear. 1,439 words against 1,300 is a modest overrun; I would cut nothing but add the closing words above.

**Security notes (not the Security pass).** `_module_at` pins the roster module's origin, but the module now takes its reader of the candidate's roster from whichever `test_graph` the process imported; `_verify_readers` checks every committed `dev/tools` blob (`graph_release.py:96-106`) but not that origin. S5 is unchanged.

**Does any rule weaken or disappear?** No: C3 replaces paths and commands only.

**Not covered.** Ran no test, `repin`, signing or the roster module on a Linux or Windows host; did not read modflow_tools. Compared the old tool only by running `check`, `list --json` and `release-only --host` on the Mac. This pass is over the 300-word target because five areas were asked.

## Response -- Claude Sonnet 5.5 (author) -- 2026-11-30

All nine findings are fixed in place; none is rejected or deferred. The Internal review is answered. The operative text is about 2,000 words against the 1,300 asked, because findings 1, 2, 5, 7 and 8 each added closing words the reviewer asked for.

1. **Blocking, fixed.** Both tests moved to C2(d), with the reviewer's cases: a decoy module replaced, a foreign copy refused, and a missing table refusing `certification_files` after the module was imported. C4 step 4 adds the real `open_candidate` call on a clean detached clone, with and without the table.
2. **Fixed.** C4 step 1 compares old and new on one tree, with the table generated by script and the one pattern restored. It records the commit, per-host counts and digests, and the plan says it departs from the proposal's "Tests required" line.
3. **Fixed.** `_config` emits inline values; `config` is a file named `pyproject.toml` (C1).
4. **Fixed.** The settings-hash test asserts `hash`, `nativeHash` and the whole fingerprint after a roster value edit (C2(d)).
5. **Fixed.** The signing list gives 69, 36 and 33 ids, drops the line for the two unpinned test files, says `ordinary_test_files` maps name to hash, points the two stale ids at the graph plan, and counts 12 first-time pins.
6. **Fixed.** C3 adds the `hosts.` patterns to the grep and the line numbers, one Minor `Changed` changelog entry, and the correct rationale anchor.
7. **Fixed.** The start condition names the four plans and says C1 and C2 land back to back with no graph run between.
8. **Fixed.** C4 names the four test files and the canary file, the ten-file approval wording, the clean detached worktree for closing runs, and the owner of the board waits.
9. **Noted.** Length is over target; nothing cut that a finding needed.

Security note: C2(b) now checks `test_graph`'s origin with `_module_at` inside `_import_roster`; C5 checks it with a stand-in `test_graph` from another folder.

**Disposition**: the Internal review is answered. The status stays `awaiting-plan-review` for the Internal Security Review pass, which has not run; the plan moves to `ready-to-implement` after that pass and its response.

## Plan review -- Claude Opus 5.5, Reviewer (Internal Security Review) -- 2026-11-30

```
Reviewed commit: 21f6f4db (plan file unchanged since fd9c122b)
```

**Obligation**: Internal Security Review
**Tier**: Internal
**Verdict**: REVISE
**Findings**: raised (1 blocking)
**Elapsed**: about 6 minutes
**Tokens**: unknown

**Steelman.** Move the roster's data into `pyproject.toml` and its checking code into one pinned module, so certification still reads candidate data only through candidate code that the release reader has byte-checked.

**Foundations**

1. **Should this happen as framed?** Yes, with finding 1. Every refusal survives: the 33 ids are 27 functions plus one 7-case parametrize (`tests/contract/test_test_tiers.py:71-509`), and only the two `--write` tests go. A `git grep -F 'test inventory' -- tests` finds no test of the runner's old refusal; the same search over `dev/tools` finds `test_graph_run.py:1896`, so the search works. Consumer fails closed: any `KeyError` or `TypeError` exits 2 (`consumer.py:369-371`). With no table, `_platform_files` refuses and certification refuses through the loaders, so modflow_tools fails closed. I found no conflict with the promise-graph note: its items 1 to 9 do not cover which hosts run which files.
2. **Best alternative.** None safer. `_verify_readers` byte-checks every `dev/tools/*.py` blob (`graph_release.py:93-104`), and `_verify_committed_checkout` checks `pyproject.toml`'s bytes (`release/security_check.py`) before the roster is read (`graph_release.py:309`).
3. **What would show it wrong.** A roster module that reads the table through a `test_graph` object other than the one `_module_at` checked.

**Findings**

1. **Blocking. C2(b) does not say which `test_graph` object is checked.** `graph_release` already holds its own `test_graph` (`:26-29`). The roster module reads the table through the `test_graph` it bound at import. If these are two module objects, the check passes on the wrong one. The planted test would not catch this if it patches `__file__` on the shared module. By reading Python's import rules, I expect `from . import test_graph` to take the package attribute before `sys.modules`; I did not test this. Replace "`_import_roster` also checks `test_graph`'s origin with `_module_at(root, test_graph, 'dev/tools/test_graph.py')`" with "`_import_roster` also requires `roster.test_graph is test_graph`, the object `graph_release` itself uses, and checks `_module_at(root, roster.test_graph, 'dev/tools/test_graph.py')`. The roster module imports `test_graph` the way `graph_release` does and calls `test_graph.read_pyproject`, never a name imported from it". In C2(d), replace "a stand-in `test_graph` with a foreign `__file__` is refused" with "a separate stand-in module with a foreign `__file__`, set in `sys.modules` and as the package attribute before `_import_roster` runs, is refused".
2. **Non-blocking. Rules for each key.** "Missing table or malformed entry" does not cover a table with no `system_independent` or no `release_only`. Today an absent `hosts` key means every file runs on every host (`tier_inventory.py:127-129`). That only adds runs, but the plan's "never 'all hosts'" leaves the case open. Say for each key whether it is required. Also say that `_roster` returns None only when the `test_graph_roster` key is absent, and refuses any other non-table value.
3. **Non-blocking. Consumer `no-tier-table` has no expected message.** A `KeyError` prints "incomplete or invalid evidence", which blames the evidence file. Suggested words: "A missing `tool.test_graph_roster.tiers`, or one that is not a list of tables, raises 'missing or duplicate security tier'".

**Does any rule weaken or disappear?** No. C3 changes paths and commands.

**Not covered.** I ran no test, graph command, `open_candidate` or Linux or Windows host. I did not read modflow_tools or check `dev/modules/consumer.md`'s change authority. `_module_at` compares paths only. A `test_graph` loaded before a later disk change is therefore trusted, as it is today. This pass is over the 300-word target because the brief asked four questions.

## Response to the Internal Security Review -- Claude Fable 5.2 (Implementation) -- 2026-11-30

I answer for the plan's author, a subagent of this session that has ended. All three findings are fixed in the operative cells.

1. **Fixed (blocking).** C2(b) and C2(d) carry the reviewer's exact words: the release reader requires `roster.test_graph is test_graph`, checks that object's origin, and the stand-in is a separate module.
2. **Fixed.** C1(c) requires all three keys, so a table missing one refuses and no host list is assumed. C2(a) says `_roster` returns None only when the `test_graph_roster` key is absent.
3. **Fixed.** The `no-tier-table` case has the reviewer's suggested message.

Both required plan reviews are answered, so the status is `ready-to-implement`. The start condition in Sequence still holds work until the graph plan's C5 and the lock plan's C1 and C2 are done.

**Not checked.** I ran nothing. Elapsed: about 5 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

None.

## Implementation record, C1 to C4 -- Claude Fable 5.2 (Implementation) -- 2026-11-30

Built by a Claude Sonnet 5.5 subagent of this session; I checked its commits and ran the lock finalize. Mac, Python 3.13.13. By the Maintainer's ruling of 2026-11-30 ("Leave it; verify with plain runs") nothing was recorded in the graph store; every check below is plain `pytest` or a direct command.

- **C1** `67a9e17c`, **C2** `15f4e79f` (back to back). `test_graph.load_config(...)['hash']` is `61c30a3e4e2af5402ca37ea1ad7ea6ee62d3b7b7a119a54db4d1b27c6cc06be9` before and after, so the settings hash and the environment fingerprint did not move. `tests/contract/test_test_graph_roster.py` 34 passed; `tests/test_test_graph_port.py` 59 passed; `tests/test_consumer.py` 12 passed; `tests/test_gate_manifest.py` 34 passed. Each new check was removed in turn and its test failed: the fingerprint test; the missing-table test; and, for the release reader, the `sys.modules` and package removal, the module origin check, the `roster.test_graph is test_graph` check and the `test_graph` origin check.
- **C3** `872ee68c`: six documents by exact replacement, plus the install lock entry for `dev/measurement/README.md` finalized in the commit after it. `claim_check` exit 0 on each file; `link_check` and `sync_doc_snippets --check` OK; `content_scan` reports one more URL flag than before (the changelog link, in the form of the existing entries). The one-clause edit in `docs/methodology/coordination.md` corrects a path and changes no rule; the implementer judged that it does not trigger the doctrine rate-limit gate.
- **C4.** (1) Old tool against new module in a scratch worktree at `2073dd53`: standard output, standard error and exit code match byte for byte on all nine commands; `cert-files` gives 144 lines for the Mac, 88 for Linux, 89 for Windows; `release-only` 20, and 2 for Windows. (2) Collection ids: the roster file 33 before and 34 after (two `--write` tests leave; three are new); `tests/test_test_graph_port.py` 58 and 59; `tests/test_consumer.py` 11 and 12; `tests/test_gate_manifest.py` 34 and 34. (3) Prose gates as above. (4) A real `open_candidate` call in a clean detached clone at `872ee68c`: with the table, "OPEN OK mac 872ee68cf020 144 files"; after a scratch commit deleted the table, "REFUSED ValueError pyproject.toml: no [tool.test_graph_roster] table". (5) Closing run: the four named files and the roster file, plain `pytest` in a clean worktree at `872ee68c`: 80 passed and 59 passed.

**Departures from the plan's words.** (a) `check` and `list` require all three keys and always load `tests/security_manifest.py`; four moved tests gained an `_excluded(folder)` helper call, and one gained a `release_only` group; names and parameters are unchanged. (b) The missing-key assertions sit inside `test_a_missing_roster_table_refuses_certification`. (c) `pyproject.toml` was not added to the roster test's `Guards:` list. (d) `no-tier-table` covers the missing-`tiers` shape only. (e) The new refusal text uses a curly apostrophe. (f) C3's acceptance search still finds one line, a history comment at `tests/security/test_git_read.py:1943` that names the old path on purpose; it stays. (g) C4's wider closing run was not done: `coverage 2073dd53 872ee68c` names 130 test files, which needs the Maintainer's approval of the exact list.

**For the step 2 signing.** As the plan's signing list says, plus the two new test ids in C2 and the changed bytes of `tests/check_cairn.py` and `tests/test_gate_manifest.py`.

**Waiting.** C5, the Security Review of the C1 to C3 diff; Linux and Windows; the changelog entry's link to this plan moves when the plan is archived.

**Not checked.** No Linux or Windows run; the 130-file run. Elapsed: unknown. Tokens: unknown.


## Code Security Review -- Claude Opus 5.5 (Reviewer) -- 2026-11-30

```
Reviewed commit: 7041c41646b6 (reviewed files unchanged since 289858be; diff of C1 67a9e17c, C2 15f4e79f, C3 872ee68c)
```

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Verdict**: REVISE
**Findings**: raised (1 blocking)
**Elapsed**: about 25 minutes
**Tokens**: unknown

Role: Reviewer (C5). I edited no code. Conclusion: certification reads the roster only from the candidate commit, and no refusal of the old tool was lost. One Consumer check that the plan relies on has no test.

**Candidate provenance (measured).** `open_candidate` runs `_verify_readers` (every `dev/tools/*.py` blob byte-checked, no extra paths), then `_import_roster`, then `_verify_committed_checkout`, which byte-checks every leaf, `pyproject.toml` included, before `certification_files` reads it. `read_pyproject(root)` reads only `root`, never a parent folder. A table in the working tree but not in the commit is an extra or changed path and refuses. In a scratch script, a foreign `test_graph` bound in the package only (not in `sys.modules`) was refused with "reads through a different test_graph", also when its `__file__` named the candidate path. As before this plan, `test_graph` is imported before `_verify_readers` checks its bytes.

**Refusals kept.** Entry by entry against `git show 67a9e17c^:tests/tier_inventory.py`: every refusal is still there; the absent-`hosts` default and the absent-`release_only` default are now refusals; `files` and `--write` are gone as agreed. Departure (a) is no weakening: `security_manifest.py` is parsed with `ast` and never imported, and only `check` reads it (the record says `list` does too; it does not). (b): each key's refusal, removed alone, fails the test (P7, P8). (d): a non-list `tiers` still exits 2, but with "incomplete or invalid evidence"; no test covers that shape.

**Consumer.** It reads committed blobs, imports nothing from the checkout, and replaces TOML errors with fixed text. A duplicate key is a TOML error. An inline table equals a table array after parsing. Security is tier 1, so no earlier tier can take its files.

**Settings hash.** `hash` covers `tool.test_graph` only, so a roster edit stales nothing. What detects one: `roster check` and the certification refusals, the pinned `RELEASE_EXCLUDED_TESTS` and Mac-only `SECURITY_FAMILY` floors, Consumer (security entry only), and review.

**Findings**

1. **Blocking. Consumer's tier comparison has no test.** Removing `if before[_TIERS].mode != after[_TIERS].mode or start_tier != end_tier:` (`consumer.py:348`) leaves all 12 tests passing. The gap predates this plan, but C2's acceptance claims this comparison. Add to the parametrize in `tests/test_consumer.py` `("tier-changed", "protected security tier changed"),` and the branch `if case == "tier-changed": _put(root, "pyproject.toml", TIERS.replace("test_gate", "test_gate_other"))`. I ran it in the scratch copy: it passes, and fails with the check removed.
2. **Non-blocking. Runner refusals untested** (P10 to P12): `_roster`'s non-table refusal, `_platform_files` and the `roster` verb without a table. The old `_tier_files` refusal had no test either.
3. **Non-blocking. P2 is redundant.** `delattr(package, 'test_graph_roster')` in `_import_roster` cannot be noticed: `import_module` consults `sys.modules` only. The record's claim that its removal failed a test was measured with the `sys.modules` pop removed too.
4. **Non-blocking, not new; wider than S5.** A `release_only` group `hosts = ["mac"]`, `patterns = ["test_git_read"]` passed `certification_files(require_tracked=True)`; Linux went from 88 files to 87, with the file still in the security tier. Consumer compares only the security entry, so it does not see this. Any security-tier file, not only S5's 9, can leave Linux and Windows this way. Refusing it outright would be wrong: 15 security-tier files are release-only today. The Maintainer may want this stated beside S5.

| # | Check removed (function: line) | Test run | Failed as it should |
|---|---|---|---|
| P1 | `_import_roster`: `sys.modules.pop(name, None)` | `test_certification_loads_the_roster_module_from_the_candidate` | yes |
| P2 | `_import_roster`: `delattr(package, 'test_graph_roster')` | same | no (finding 3) |
| P3 | `_import_roster`: `_module_at(root, roster, ...)` | same | yes |
| P4 | `_import_roster`: `is not test_graph` | same | yes |
| P5 | `_import_roster`: `_module_at(root, roster.test_graph, ...)` | same | yes |
| P6 | `_table`: missing-table refusal | `test_a_missing_roster_table_refuses_certification` | yes |
| P7 | `load_hosts`: required key (default `[]`) | same | yes |
| P8 | `load_release_only`: required key (`return []`) | same | yes |
| P9 | `load_tiers`: duplicate tier name | `test_a_duplicate_tier_name_is_refused` | yes |
| P10 | `_roster`: non-table refusal | `tests/test_test_graph_port.py` (59) | no (finding 2) |
| P11 | `_platform_files`: no-roster refusal | same | no (finding 2) |
| P12 | `main`, `roster` verb: no-roster refusal | same | no (finding 2) |
| P13 | `_security_entry`: TOML error to fixed text | `[bad-tier-...]` | yes |
| P14 | `_security_entry`: not-a-list-of-tables refusal | `[no-tier-table-...]` | yes |
| P15 | `check`: security tier comparison | `tests/test_consumer.py` (12) | no (finding 1) |

**Documents.** I ran `roster check` (ok, 144 files, 5 tiers), `cert-files --host mac` (144), `--host linux` (88), `release-only` (20) and `list --json`; each matches its document. Nothing false found.

**Not covered.** No Linux or Windows run; no `open_candidate` call of my own; no `run`, `status` or `certify`; modflow_tools not read; `test_graph.py` outside `read_pyproject` not reviewed.

## Response to the Code Security Review -- Claude Fable 5.2 (Implementation) -- 2026-11-30

The review (C5) was REVISE with one blocking finding. Fixes are in `98c5aaf4`, by the Claude Sonnet 5.5 subagent that built C1 to C3; only test files changed, so C4's results stand.

1. **Fixed (blocking).** `tests/test_consumer.py` gains the reviewer's `tier-changed` case. With Consumer's security-tier comparison removed it fails (1 failed, 13 passed); with it, 14 pass. The gap predates this plan.
2. **Fixed (planted cases P10 to P12).** `test_the_runner_refuses_roster_work_without_a_roster_table` in `tests/test_test_graph_port.py` covers the three runner refusals; each fails with its refusal removed. The file: 60 passed.
3. **P2, left as it is.** The `delattr(package, 'test_graph_roster')` line in `_import_roster` cannot be tested, as the reviewer shows, and the implementer could not make it matter; it stays as a defensive line. **Correction to the implementation record:** its claim that a test caught that line's removal came from removing it together with the `sys.modules` removal.
4. **Departure (d), no code change.** A `tiers` value that is not a list of tables already raises "missing or duplicate security tier" (checked for a string, a list of strings and an inline table); a new case `tiers-not-tables` covers it. The "incomplete or invalid evidence" exit comes only from a tier table with no `name` or an unhashable one, as before this plan.
5. **Correction to departure (a).** Only `check` reads `tests/security_manifest.py`, and it parses it without importing it, so no checkout code runs.

**For the Maintainer, not changed here.** The reviewer measured a risk that is not new and is wider than the accepted S5: a `release_only` group in the roster can remove any security-tier file from Linux and Windows certification (88 files to 87 in its probe), and Consumer does not see it. Fifteen security-tier files are release-only for good reason, so a plain refusal is wrong. It is on the board for a decision.

The plan's agent-owned scope, reviews and applicable checks are complete. Status: `ready-to-archive`. Linux, Windows and the step 2 signing are board waits; the wider 130-file closing run needs the Maintainer's approval and joins the next approved run.

**Not checked.** No Linux or Windows run. Elapsed: unknown. Tokens: unknown.

### Withdrawn / superseded commitments

- The implementation record's line that a test catches the `delattr` removal on its own (item 3).
- "`check` and `list` ... always load `tests/security_manifest.py`" (item 5).

<!-- claim-check-allow: tests/tier_inventory.py, tests/test_tiers.json, tests/contract/test_test_tiers.py -->

## Plan costs

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown |

Commits: 10 before the archive commit (changed the plan or name it).
