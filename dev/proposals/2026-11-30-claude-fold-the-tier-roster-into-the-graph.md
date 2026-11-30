# Fold the tier roster into the graph

**Author**: Claude Opus (`claude-opus-5-5`), Implementation
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy — it changes what the release reader (`dev/tools/graph_release.py`) accepts as its roster source, moves a file pinned in `tests/fixtures/gate_manifest.json`, edits the Consumer checker (a named high-risk surface) and moves refusal tests, which only a Security Review may cut.
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md, dev/rules/conventions.md

## Decision summary

Retire `tests/tier_inventory.py` and `tests/test_tiers.json`: the roster moves into `pyproject.toml` as a table beside the graph's settings, and the code that reads and checks it moves into one small pinned graph module.

**Terms.** The *roster* says, for each test file, its *tier* (security, contract, unit, workflow, integration) and which hosts run it at certification: `system_independent` files run on the Mac only, and `release_only` groups run only at the release cut, on named hosts. The *graph* is `dev/tools/test_graph.py` and `test_graph_run.py`, configured by the `[tool.test_graph]` table in `pyproject.toml`. A *pinned* file has its hash in the gate manifest's `frozen_files`; changing it needs the Maintainer's signing.

**What changes.** A new table `[tool.test_graph_roster]` in `pyproject.toml` holds the roster. `[tool.test_graph]`, its loader (`load_config`) and `pytest_config` do not change. The checking code (today 554 lines, after the `for` removal in `9e376881`) moves to `dev/tools/test_graph_roster.py`. Its commands become `test_graph_run.py roster check | cert-files | release-only | list --json`; `files` and `cert-files --write` go, since nothing uses them. Both old files are deleted.

**Costs.** One signing, which also pins 11 `dev/tools` files the signed manifest lacks today (Security Review finding 1). 31 of the 33 tests in `tests/contract/test_test_tiers.py` move to a renamed file, and the 2 `--write` tests are cut. Five live documents change wording. No fingerprint change: a roster edit reruns nothing.

**Choices** (recommendations first):

1. **Roster home: decided.** You chose a sibling table in `pyproject.toml` (chat, 2026-11-30), after seeing the side effects of `tests/test_graph.toml`: a second root file (`pytest.ini`), a loader change that modflow_tools would inherit, and two file names in `graph_release.py:497`. Alternatives, for the record: a separate roster file (two configs, which you wanted to avoid); a nested `[tool.test_graph.roster]` (needs a new loader key and a list cap above 32, and puts the roster in the settings hash, so each roster edit would rerun the canary).
2. **Code home.** (a) The new module (recommended). (b) Inside `test_graph.py` and `graph_release.py`. Either way it is pinned by the `dev/tools/*.py` glob at the next signing, so this is a choice about file size and modflow_tools adoption, not protection.
3. **Signing.** (a) It rides the v0.9 close signing. (b) Its own signing, sooner.
4. **`list --json`.** (a) Keep it with the same output format, so the pinned and shipped `pulse.py` needs no change. (b) Drop it, and the tier counts in pulse become `unknown`.

## Context

What I read (2026-11-30; rechecked after `9e376881` and both reviews):

- **`tests/tier_inventory.py`** keeps `check`, `list`, `list --json`, `files`, `cert-files` and `release-only`. `check` refuses an unplaced test file, a pattern that places nothing, and overlapping or malformed host entries. **`tests/test_tiers.json`** holds 5 tiers (51 security-tier files), 37 `system_independent` patterns and 7 `release_only` groups. Counts (Python 3.12, rechecked by the review): 144 files; 88 on Linux; 20 release-only.
- **Consumers.** `graph_release.open_candidate` imports the module and calls `certification_files(require_tracked=True)` and `classify`; the security tier decides which files are "protected". `test_graph_run._tier_files` runs it as a subprocess. `dev/tools/consumer.py` (`_TIERS`) refuses a sweep that changes the security tier entry. `pulse.py` and `gauge.py` parse `list --json`. Tests: `test_test_tiers.py` (33), one fixture in `tests/test_test_graph_port.py` (line 974), `tests/test_consumer.py`, and a guard line in `tests/test_gate_manifest.py`.
- **The settings hash.** `load_config` hashes `tool.get('test_graph')` only (`test_graph.py:2595`, `:2619`). The fingerprint's other parts read `[project]` (`_deps_part`) and `[tool.pytest]` (`pytest_hash`) only. A sibling table therefore changes none of them. Checked by reading; the roster reader must not feed any of them either.
- **Pins.** `frozen_files` comes from a glob over non-test `dev/tools/*.py` (`tests/_gate_manifest.py:466-489`); the review measured 196 files against 185 signed. `tests/tier_inventory.py` is pinned; `tests/test_tiers.json` and `pyproject.toml` are not.

## Proposal

1. **Roster table.** `[tool.test_graph_roster]` in `pyproject.toml`: `[[tool.test_graph_roster.tiers]]` (an ordered array of tables, since the first matching tier wins and Consumer compares the security entry's position), `system_independent`, and `[[tool.test_graph_roster.release_only]]`. The name groups it with the graph without entering the graph's table. Comments replace the JSON `about` strings. The duplicate-tier-name check stays (`tomllib` accepts two tables with the same `name`).
2. **Module.** `dev/tools/test_graph_roster.py` keeps `find_test_files`, `classify`, `certification_files`, the `release_only` checks and the literal reading of `RELEASE_EXCLUDED_TESTS`. It reads `pyproject.toml` under `load_config`'s rules (a regular, non-link file of at most 64 KiB), through a helper split out of `load_config` with no change to what `load_config` accepts. It ships beside the other graph files. The runner imports it only when the roster table exists, so a project with none (modflow_tools) never loads it; an ordinary run with no roster treats it as "no release-only files", as today.
3. **Certification.** `graph_release` loads the module the way it loads `test_graph_certify`. It is added to the required readers (`graph_release.py:88-90`), removed from `sys.modules` after `_verify_readers`, imported again, and checked with `_module_at`. `open_candidate` refuses a candidate with no roster table, whether or not the runner already imported the module.
4. **Guarantee kept.** Every test file is placed exactly once: `roster check`, certification (`require_tracked`), and one test that runs the check on the real repository.
5. **Removed.** `tests/tier_inventory.py`, `tests/test_tiers.json`, its `frozen_files` row, `files`, `cert-files --write` and its two tests (`test_test_tiers.py:261`, `:277`, cut with the Security Review's acceptance).
6. **Consumer.** `_TIERS` reads the security entry from `pyproject.toml`. The Safeguards list does not change. A sweep whose starting commit predates this change refuses, so the first sweep starts after it.
7. **Left alone.** `install/_scaffold/layout_catalog.py:151` (a historical move row). `graph_release._origin_path_config` (`:497`) keeps its single name.
8. **Order.** After the `for` removal (done); before item 4 of `2026-11-30-claude-bring-modflow-tools-graph-features-into-cairn.md`.
9. **Signing.** `frozen_files` drops `tests/tier_inventory.py` and gains the new module and the 11 pending files; `collection` and `ordinary_test_files` follow the moved tests. The Maintainer signs.

Proposed paths:
- `dev/tools/test_graph_roster.py`

<!-- claim-check-allow: tests/test_graph.toml -->

## Rationale

Two configurations for one suite drift. One `pyproject.toml`, already the graph's and pytest's settings file, keeps the roster beside the settings without changing the shared loader or the settings hash.

## Alternatives considered

- **A thin shim** at `tests/tier_inventory.py`: two ways to run the same commands; you asked for removal.
- **`tests/test_graph.toml`** for settings and roster: decided against (choice 1).
- **Doing nothing:** two configurations and a subprocess call remain.

## Documentation / doctrine surface

Descriptive: `tests/README.md`, `dev/measurement/README.md`. Rules: `dev/rules/certifying-runs.md`, `dev/modules/consumer.md` (a path only). Doctrine: `docs/methodology/coordination.md` line 384, by exact replacement naming "the graph's configuration". `docs/methodology/runtime-contract.md` line 28 ("carries no `pyproject.toml`") is already stale and stays out of scope. This proposal does not edit the board (`dev/PLANNING.md`).

## Evidence / verification plan

### Tests required

The moved tests keep one test per refusal class. New: `roster cert-files` gives today's lists for each host on one recorded commit; certification refuses a candidate with the roster table removed (planted case); a roster-only edit leaves the environment fingerprint unchanged.

### Examples / smoke checks

`roster check` and the three host lists, compared with today's output.

#### Security preflight

- **S1.** The candidate supplies its own roster, today and after. Pinned floors: `SECURITY_FAMILY` and `RELEASE_EXCLUDED_TESTS` (`tests/security_manifest.py`).
- **S2.** Refusal tests move with their code. Planted cases: a `system_independent` pattern matching a security file fails; a missing roster table fails certification.
- **S3.** `open_candidate` runs the full check over the release commit's tracked test files; ordinary runs read the roster without it, as today.
- **S4.** A missing or malformed roster refuses at certification and never falls back to "all hosts".
- **S5.** Residual risk, not new (Security Review finding 3): 9 of the 51 security-tier files are protected only by the roster. An author can move one out of the security tier and onto `system_independent`, and certification still passes (the review's scratch test: Linux 88 to 87 files). The `SECURITY_FAMILY` floor covers 14 files, on the Mac only. Closed by review and the Consumer check, so by enumeration.
- **Trust path.** `_tier_files` today runs the checkout's `tests/tier_inventory.py` as a subprocess; after, the runner imports the module from the same checkout. Both are pinned after the next signing; certification re-imports and checks the bytes (item 3).

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

Host lists differ from today's for the same commit. A roster edit reruns the canary. modflow_tools, which has no roster table, loads the module.

## Scope delta

**Scope delta**: none. New work, after the `for` plan.

## Assurance path

**Assurance path**: high-assurance. It moves a pinned file and edits the release reader.

**Not checked:** I ran no test; the roster commands ran only under Python 3.12. Not checked either: the doctrine rate-limit gate for the methodology line; the Windows and Linux stores; modflow_tools beyond its table.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-11-30

```
Reviewed commit: e1010c2e
```

**Tier**: heavy (ordinary pass only; Security Review separate)
**Findings**: raised
**Verdict**: REVISE

**Elapsed**: unknown
**Tokens**: unknown

**Steelman.** Two configs for one suite drift. One roster module, pinned as before, read by the graph and release reader, removes a subprocess and a pinned file with its own CLI.

**Foundations**

1. **Should this happen as framed?** The goal yes; "pyproject.toml goes away" no, see finding 1. Context says the roster, not the graph settings, drifts.
2. **Best alternative.** Keep `pyproject.toml`, add a sibling table (for example `[tool.test_roster]`) that only the new module reads. `load_config` takes only `tool.test_graph` (`test_graph.py:2619`), `pytest_hash` only `tool.pytest` (`test_graph_run.py:1269-1274`), `_deps_part` only `[project]` (`:1351-1369`). No loader, modflow_tools, fingerprint or historical-config change. The file is 0.8 KB plus the 9.2 KB roster, under the 64 KiB cap (`test_graph.py:2354`).
3. **What would show it wrong.** A graph run after the move that cannot start pytest, or an old origin head that cannot load its config (findings 1, 2).

**Findings**

1. **Blocking. The graph needs a root pytest config file; "no other file configures the graph" is wrong.** `pytest_config` must be a root file name (`test_graph.py:2485`), exist (`:2631`), is passed to pytest as `-c` (`test_graph_run.py:1679`) and read for startup refusals (`:2580`). Deleting `pyproject.toml` therefore needs a new root `pytest.ini` (a swap, not a removal) or a shared-loader change. Bytes of that file feed `pytestIni` (`:1276`), so it must not carry the roster. Closing: name the value and the swap in Choice 1, or add the sibling-table alternative as 1(c).
2. **Non-blocking. Consumers of `pyproject.toml` the proposal leaves to "one search".** `graph_release.py:497` (`_origin_path_config` reads historical blobs by path; needs both names across the move), `test_graph_run.py:1264-1276, 1351` (deps hash becomes `absent`: one canary rerun), `test_graph.py:18, 2550-2600` (also the walk-up that refuses a table below the root), `tests/test_test_graph_port.py` (10 sites), `environment.yml:10`. The hash claim holds: `config['hash']` covers the `tool.test_graph` table only, if the roster sits outside it and `pytest_config` is not the roster file.
3. **Non-blocking. Stale numbers.** The `for` removal landed (`9e376881`). Measured now: `tier_inventory.py` 554 lines (not 926), `test_test_tiers.py` collects 33 (not 69 or about 40). 144 files, 88 on Linux and 20 release-only match. Rewrite Sequencing and Costs.
4. **Non-blocking. Sequencing with the graph-features proposal.** It targets byte-identical copies for modflow_tools; `test_graph_run.py` importing Cairn-only `test_graph_roster` breaks that unless the import is lazy or the module travels. Its item 4 changes host applicability near `_platform_files` (`:1897-1935`). State which lands first.
5. **Non-blocking. Consumer.** `consumer.py` and `consumer.md` are in `_PROTECTED` (`consumer.py:30-33`): a sweep whose base predates this change refuses (`:335`), and JSON-to-TOML changes the duplicate-key test (`tests/test_consumer.py:112`). Say the first sweep starts after it.
6. **Non-blocking, for the Security Review.** `_tier_files` today runs the checked-out file as a subprocess (`test_graph_run.py:1897-1904`); in-process import changes that trust path, and the pin guards the module, not its unpinned caller. S3 matches today only inside `require_tracked` (`tier_inventory.py:336-358`).
7. **Non-blocking. `layout_catalog.py:151`.** Leave the row. It maps prior-tree paths (`release/repin.py:1950-1990`) and editing it changes the pinned AST entry (`scaffold_ast_known_new.json:32`). Read, not run.
8. **Non-blocking. Plain language.** Top is clear. Choice 1 is recorded as already directed; ask only the part finding 1 reopens.

Placed-once guarantee: `check`, the `require_tracked` branch, and `tests/contract/test_test_tiers.py:71`, which moves with the renamed file and `gate_manifest.json`. Tier heavy and review lines are right (release reader, Consumer files).

**Not covered.** I ran no tests or signing steps, no Windows or Linux, no modflow_tools. Copying `tests/test_tiers.json` into a scratch worktree, `select` fell back to four test files. Not run: `repin`, the roster module, pytest with a new root file.

## Response -- Claude Opus (`claude-opus-5-5`) -- 2026-11-30

The review asked for revisions, with one blocking finding. I accept its point and fold it in above. I reject only the alternative it offered. The Security Review pass is still owed, so the status stays `awaiting-review`.

1. **Blocking: accepted in part.** The graph does need a root pytest settings file. Choice 1 and Proposal item 1 now name the swap: a root `pytest.ini` holding only `[pytest]`, `pytest_config = "pytest.ini"`, and never the roster in that file. I reject alternative 1(c), keeping `pyproject.toml` with a sibling table. The Maintainer directed one config file in `tests/` and the deletion of `pyproject.toml` ("Consolidate, we don't want scattered configs", chat, 2026-11-30). It is listed under Alternatives with that reason. Only the pytest-file question is left open for the Decision.
2. **Fixed.** Context names each reader: `_origin_path_config` needs both names across the move; the dependency hash becomes `absent` and, with the pytest hash, costs one canary rerun of one file; `test_graph.py:18` and `:2550-2600`; 10 sites in `test_test_graph_port.py`; `environment.yml:10`. The settings hash covers `[graph]` only. This is now a requirement, not an assumption.
3. **Fixed.** The numbers are now 554 lines and 33 tests, after `9e376881`.
4. **Fixed.** Proposal item 7 places this change before item 4 of the graph-features proposal. The roster module ships with the tool files and is imported only when `[roster]` exists.
5. **Fixed.** The first Consumer sweep starts after this change, and the TOML duplicate-key test is named.
6. **Fixed.** The Security preflight states the trust-path change from a subprocess to an in-process import, and that S3 holds only at certification.
7. **Fixed.** The `layout_catalog.py:151` row stays (Proposal item 6).
8. **Fixed.** Choice 1 is recorded as directed, and asks only the part finding 1 reopens.

**Elapsed**: unknown. **Tokens**: unknown.

## Security Review -- Claude Opus (`claude-opus-5-5`, Reviewer) -- 2026-11-30

```
Reviewed commit: af075acb
```

**Tier**: heavy (Security Review pass)
**Findings**: raised
**Verdict**: ACCEPT

**Elapsed**: unknown
**Tokens**: unknown

**Steelman.** Move the roster data and its pinned checking code to new homes, so the split between signed code and candidate-supplied data stays the same.

**Foundations**

1. **Should this happen as framed?** Yes. The trust split does not change. Today the code is pinned (`tests/tier_inventory.py`, sha256 `ce6d6375…` in `frozen_files`), and the data is not (`tests/test_tiers.json` is absent from `frozen_files`, measured). After the change, the new module is pinned and `tests/test_graph.toml` is not. The release reader reads both from the candidate commit, as it does today.
2. **Best alternative.** None safer. The runner finds its root by walking up from its own folder (`test_graph_run.py:3562`, `load_config`). So the subprocess and the import run the same checkout's bytes, and the runner already computes the verdict itself.
3. **What would show it wrong.** A candidate that changes host lists while certification still passes. That is already possible today (finding 3).

**Findings** (all non-blocking)

1. **Choice 2(b)'s premise is wrong.** `frozen_files` comes from a glob that pins every non-test `dev/tools/*.py` file (`tests/_gate_manifest.py:466-489`). Measured at `af075acb`, the glob finds 196 files and the signed manifest lists 185. The 11 extra files include `test_graph.py`, `test_graph_run.py`, `graph_release.py`, `test_graph_certify.py` and `consumer.py`. So the next signing pins the graph either way. The new module needs no change to `protected_test_roster.json`. Review finding 6's "unpinned caller" closes at that signing. Replace "unpinned" in 2(b) and "without pinning the 2,865-line graph" (Rationale) with "pinned by the `dev/tools/*.py` glob at the next signing either way".
2. **Load the module at certification the way `test_graph_certify` is loaded.** Add it to `required` (`graph_release.py:88-90`). Remove it from `sys.modules` after `_verify_readers`, then import it and check it with `_module_at` (`:282-308`). A copy the runner imported earlier in the same process must not skip the bytes check. `open_candidate` must refuse a missing `[roster]` whether or not the lazy import ran. Ordinary runs today treat a missing roster as "no release-only files" (`test_graph_run.py:1919-1921`), and that leniency must not reach certification. Planted case: drop `[roster]` and run certification. It must refuse.
3. **The S1 and S5 floor is narrower than stated. This is not new.** In a scratch copy, I moved `test_git_read` from the security tier to `unit` and added it to `system_independent`. `certification_files(require_tracked=True)` still passed on Linux, and the Linux list fell from 88 files to 87. Nine of the 51 security-tier files have no pinned floor. For example, `tests/security/test_git_read.py`, `test_code_map.py` and `test_prose_tools.py` are protected only by the roster. The `SECURITY_FAMILY` floor covers 14 files, which are already pinned, and it applies on the Mac only. State this as a residual risk.
4. **TOML parsing.** `tomllib` refuses duplicate keys. Today's `load_tiers` does not: in my scratch test, a duplicate `"tiers"` key was accepted and the last copy won. `tomllib` does accept two tables with the same `name` (tested), so keep the name check (`tier_inventory.py:83-85`). Write tiers as an ordered array of tables (`[[roster.tiers]]`). Two things depend on that order: the first matching tier wins (`classify`), and Consumer compares the security entry's position. Read the file with `load_config`'s reader, which refuses anything but a regular, non-link file of at most 64 KiB (`test_graph.py:2568-2588`).
5. **`pytest.ini`.** In a scratch copy, collecting `tests/unit/test_merge_module.py` gave the same rootdir and 4 tests with either file as `-c`. A bare `pytest` run also found the same rootdir. Nothing in `release/`, `install/` or `.github/` reads `pyproject.toml`. One change: the startup check now imports `iniconfig` in the runner's own process (`test_graph_run.py:2540-2548`). The pinned pytest 9.0.3 accepts `pytest.toml`, which the graph reads with the standard library's `tomllib` (`:2527-2529`). Advice only.
6. **`cert-files --write`.** The new command list leaves it out, and the proposal does not say whether it goes. I found no user of it in `release/`, `dev/rules/` or `install/`. If it goes, this review accepts cutting its two tests (`test_test_tiers.py:261`, `:277`).

**Signing.** `frozen_files` loses `tests/tier_inventory.py` and gains the new module, plus the 11 pending `dev/tools` files. The 33 moved test IDs change in `collection`. `ordinary_test_files` renames the test file. All of these are part of the Maintainer's signing. The roster file and `pytest.ini` stay unpinned, as their predecessors are today.

**Not covered.** This pass runs over the 300-word target because it answers six security questions. I ran no repository tests, signing or `repin`. I did not run Windows or Linux, and I did not check modflow_tools. I did not check the Consumer change against `dev/modules/consumer.md`'s change authority beyond its `_PROTECTED` list.

## Response to the Security Review -- Claude Opus (`claude-opus-5-5`) -- 2026-11-30

The review said ACCEPT, with six non-blocking findings. I fixed four, retired one, and accepted one cut. Separately, the Maintainer decided (chat, 2026-11-30) to keep `pyproject.toml` as the graph's config. The operative text is revised in place for that decision: the roster is the sibling table `[tool.test_graph_roster]`, and there is no `tests/test_graph.toml` and no `pytest.ini`. Because of that, my earlier response's `pytest.ini` swap and fingerprint cost no longer apply. Both reviews are in, so the status is `awaiting-decision`.

1. **Fixed.** Choice 2(b) now uses the review's wording: "pinned by the `dev/tools/*.py` glob at the next signing either way". The Rationale no longer claims the graph stays unpinned, and the signing gains the 11 pending files.
2. **Fixed.** Proposal item 3 loads the module at certification the way `test_graph_certify` is loaded: added to the required readers, re-imported after `_verify_readers`, and checked with `_module_at`. `open_candidate` refuses a missing roster table, with a planted test for that case.
3. **Fixed.** S5 states the residual risk: 9 of the 51 security-tier files are protected only by the roster, and the `SECURITY_FAMILY` floor covers 14 files, on the Mac only.
4. **Fixed.** Tiers are an ordered array of tables, the duplicate-name check is kept, and the file is read under `load_config`'s rules.
5. **Moot.** No `pytest.ini` is added.
6. **Cut.** `cert-files --write` goes, since no user was found. Its two tests (`test_test_tiers.py:261`, `:277`) are cut under this review's acceptance.

**Checked by reading:** `load_config` hashes `tool.test_graph` only (`test_graph.py:2595`, `:2619`), so a roster edit reruns nothing. A planned test keeps this true.

**Elapsed**: unknown. **Tokens**: unknown.

## Decision -- Maintainer (scribed by Claude Sonnet 5.5) -- 2026-11-30

**ACCEPTED.** Heavy tier, `usual + Security Review` done, plan review `required(Internal + Internal Security Review)`. Asked the choices one at a time (chat, 2026-11-30), the Maintainer answered:

1. **Roster home** (decided earlier): a sibling table in `pyproject.toml`, `[tool.test_graph_roster]`, with `pyproject.toml` kept and no `tests/test_graph.toml` or `pytest.ini`.
2. **Code home**: (a), the new small module `dev/tools/test_graph_roster.py`.
3. **Signing**: (b), its own signing, sooner. It rides the step 2 signing, so the change must land before that signing is prepared (the earlier of the two v0.9 signings), not at the close signing.
4. **`list --json`**: (a), keep it with the same output format.

Asked whether to accept the proposal with those choices and the stated residual risk (S5: 9 of the 51 security-tier files are protected only by the roster; the pinned `SECURITY_FAMILY` floor covers 14 files, on the Mac only), the Maintainer chose "Accept, with the risk". The plan does not extend the floor.

**Elapsed**: unknown. **Tokens**: unknown.
