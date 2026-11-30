# Fold the tier roster into the graph

**Author**: Claude Opus (`claude-opus-5-5`), Implementation
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy — it changes what the release reader (`dev/tools/graph_release.py`) accepts as its roster source, moves a file pinned in `tests/fixtures/gate_manifest.json`, edits the Consumer checker (a named high-risk surface) and moves refusal tests, which only a Security Review may cut.
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md, dev/rules/conventions.md

## Decision summary

Retire `tests/tier_inventory.py` and `tests/test_tiers.json` by moving their roster, together with the graph's own settings, into one config file in the test folder, `tests/test_graph.toml`, and their logic into one small pinned graph module. Cairn's `pyproject.toml` holds only the graph's settings, so it goes away; pytest still needs a root settings file, so a one-line root `pytest.ini` takes its place for pytest alone.

**Terms.** The *roster* is the list that says, for each test file, its *tier* (security, contract, unit, workflow, integration) and which hosts run it at certification: `system_independent` (Mac only) and `release_only` groups (release cut only, on named hosts). The *graph* is `dev/tools/test_graph.py` and `test_graph_run.py`, configured today by the `[tool.test_graph]` table in `pyproject.toml`, a file for Cairn's own tests that the installer does not give adopters. A *pinned* file has its hash in the gate manifest's `frozen_files`; changing it needs the Maintainer's signing.

**What changes.** The graph's settings table and the roster move into one file, `tests/test_graph.toml`, so there is one config. The shared loader (`load_config` in `dev/tools/test_graph.py`) reads that file instead of `pyproject.toml`. The code that reads and checks it (today 554 lines, measured after the `for` removal landed in `9e376881`; most of it moves) moves to `dev/tools/test_graph_roster.py`, which takes `tier_inventory.py`'s place in `frozen_files`. Its commands become `test_graph_run.py roster check | cert-files | release-only | list --json`. The module ships with the graph's tool files, and the runner imports it only when the config has a roster, so a project with none (modflow_tools) never loads it. Both old files are deleted.

**Costs.** One signing (the pin moves). The 33 tests of `tests/contract/test_test_tiers.py` move to a renamed file. Five live documents change wording. The loader change reaches modflow_tools, which adopts the tool as Cairn ships it (your direction of 2026-11-30). The graph's environment fingerprint changes once (the dependency part becomes `absent`, and the pytest settings hash now covers `pytest.ini`), so the next graph run reruns the canary, which is one test file (`tests/unit/test_merge_module.py`). The settings hash covers the `[graph]` table only, so later roster edits rerun nothing.

**Choices** (recommendations first):

1. **Config home: decided.** You directed one file in the test folder, `tests/test_graph.toml`, for both the graph's settings and the roster, with `pyproject.toml` deleted ("Consolidate, we don't want scattered configs", chat, 2026-11-30). **One part is open: pytest's own settings file.** The graph passes a root settings file to pytest as `-c` (`test_graph_run.py:1679`) and requires it to exist (`test_graph.py:2485`, `:2631`). (a) A new root `pytest.ini` holding only `[pytest]`, with `pytest_config = "pytest.ini"` in `tests/test_graph.toml` (recommended). Today's `pyproject.toml` has no `[tool.pytest]` table, so pytest's settings stay empty, as now. Its bytes feed the fingerprint's pytest hash (`:1276`), so the roster must never go in it. (b) Change the shared loader so the graph can run with no pytest settings file. That is a larger change to a tool modflow_tools will adopt.
2. **Code home.** (a) The new pinned module. (b) Inside `test_graph.py` and `graph_release.py`, unpinned. That is one fewer file, but the logic that picks each host's certification files could then change without a signing.
3. **Signing.** (a) It rides the v0.9 close signing. (b) Its own signing, sooner.
4. **`list --json`.** (a) Keep it with the same output format, so the pinned and shipped `pulse.py` needs no change. (b) Drop it, and the tier counts in pulse become `unknown`.

## Context

What I read (2026-11-30, at `59fee029`; numbers rechecked against the review at `e1010c2e`):

- **`tests/tier_inventory.py`** has seven commands: `check`, `list`, `list --json`, `files`, `for`, `cert-files` and `release-only`. `check` refuses a test file that no tier places, a pattern that places nothing, and overlapping or malformed host entries (`classify`, `host_problems`, `release_only_problems`). The plan `dev/plans/2026-11-30-the-graph-is-how-cairn-tests.md` (C3) removes `for` and its `git_read` loader. That removal landed in `9e376881`; the file is now 554 lines, and this proposal starts from it.
- **`tests/test_tiers.json`** holds 5 tiers of file-name patterns, `hosts.system_independent` (37 patterns), `hosts.release_only` (7 groups) and `hosts.release_paths`, which the `for` plan removes. Measured with Python 3.12: `check` reports 144 files, each in one tier; `cert-files --host linux` reports 88 of 144; `release-only` reports 20.
- **Consumers**:
  - `graph_release.open_candidate` imports the module, verifies it as a committed reader, and calls `find_test_files`, `certification_files(require_tracked=True)`, `classify` and `load_tiers`. The security tier decides which files are "protected".
  - `test_graph_run._tier_files` runs `cert-files` and `release-only` as a subprocess.
  - `dev/tools/consumer.py` (`_TIERS`, `_security_entry`) refuses a sweep that changes the security tier entry.
  - `pulse.py` and `gauge.py` (both pinned; `pulse.py` also ships to adopters) parse the `list --json` format.
  - Tests: `tests/contract/test_test_tiers.py` (33 tests), a guard line in `tests/test_gate_manifest.py`, and `tests/test_consumer.py`, whose malformed-tiers case (line 112) tests a JSON duplicate key and must become a TOML one.
  - Readers of `pyproject.toml` as the graph's config (review finding 2): `load_config` and its walk-up rule (`test_graph.py:18`, `:2550-2600`); `graph_release._origin_path_config` (`:497`), which reads a past commit's config by path and so must accept `pyproject.toml` before the change and `tests/test_graph.toml` after; the fingerprint's dependency and pytest parts (`test_graph_run.py:1264-1276`, `:1351`); 10 sites in `tests/test_test_graph_port.py`; a comment in `environment.yml` (line 10).
  - Text: `tests/README.md`, `dev/rules/certifying-runs.md`, `dev/modules/consumer.md`, `dev/measurement/README.md` and `docs/methodology/coordination.md`, whose line 384 already names a stale `tools/test_tiers.json`.
- **The graph's table today** knows roots, canary and broad folders, and programs. It has no per-file host, tier or release roster, and its lists are capped at 32 entries (`_CONFIG_LIST`), while the roster needs up to 37. Putting the roster in that table would need a larger cap and a new key. One new file avoids that, at the price of changing where the shared loader looks. `pyproject.toml` holds only this table in Cairn, but it is also the file the graph hands to pytest (`pytest_config = "pyproject.toml"`). No other pytest settings file exists in Cairn's root, so deleting it needs the `pytest.ini` swap in choice 1.
- **Pins** (gate manifest, measured): `tests/tier_inventory.py` is in `frozen_files`. `tests/test_tiers.json`, `pyproject.toml` and every `dev/tools/test_graph*.py` file and `graph_release.py` are not.

## Proposal

1. **Config home.** Create `tests/test_graph.toml` with a `[graph]` table holding the existing settings (with `pytest_config = "pytest.ini"`), and a `[roster]` table holding `tiers`, `system_independent` and `release_only`. Create the root `pytest.ini` (`[pytest]` only; never the roster). `config['hash']`, which the fingerprint uses, covers `[graph]` only. Change `load_config` and every place that names `pyproject.toml` for the graph to read it, delete `pyproject.toml`, and keep modflow_tools in step (their side). modflow_tools has no roster and keeps its own `pyproject.toml` minus the table, so `load_config` accepts a file with no roster section, and its error for a missing `tests/test_graph.toml` names the old `[tool.test_graph]` table (modflow_tools' request, relayed 2026-11-30; no fallback to the old place). The roster part: Comments replace the JSON `about` strings. It is read with `tomllib` (Python 3.11 is the floor) and, for a release, from the candidate commit, as `test_tiers.json` is today. It is not shipped to adopters.
2. **Module.** `dev/tools/test_graph_roster.py` keeps `find_test_files`, `classify`, `certification_files`, the `release_only` checks and the reading of `RELEASE_EXCLUDED_TESTS` (as data, never imported). It reads `tests/test_graph.toml`. `graph_release.py` imports it in place of `tier_inventory` (its required reader set and `_module_at` list). `test_graph_run.py` calls it in the same process instead of starting a subprocess, importing it only when `[roster]` exists. It ships beside the other graph tool files.
3. **Guarantee kept.** Every test file is placed exactly once, by three routes: the `roster check` command; certification, which still refuses an invalid placement; and the one test that runs the check on the real repository. `files` is dropped because nothing uses it.
4. **Removed.** `tests/tier_inventory.py`, `tests/test_tiers.json`, the `frozen_files` row for `tier_inventory.py`, and the old test IDs, which move under the new file name.
5. **Consumer.** `_TIERS` reads the security tier from `tests/test_graph.toml`. The checker still refuses any change to that entry. The Safeguards list does not change. `consumer.py` and `consumer.md` are on the checker's own protected list, so a sweep whose starting commit predates this change refuses; the first sweep starts after it.
6. **Left alone.** The historical row `('tools/test_tiers.py', 'tests/tier_inventory.py')` in `install/_scaffold/layout_catalog.py:151` stays. It maps paths in past trees (`release/repin.py:1950-1990`), and editing it would change a pinned AST entry.
7. **Order.** This lands after the `for` removal (done) and before item 4 of the graph-features proposal (`2026-11-30-claude-bring-modflow-tools-graph-features-into-cairn.md`), which that proposal already sequences after this one. Its items 1 to 3 are independent of this change.
8. **Signing.** Add the new module to `frozen_files`, drop the old row, and update `collection` and `ordinary_test_files`. The Maintainer signs.

Proposed paths:
- `dev/tools/test_graph_roster.py`
- `tests/test_graph.toml`

## Rationale

Two configurations for one test suite drift; one file in the test folder, read by the graph, is the single place, so the graph's settings and the roster do not drift. Once `for` is gone, `tier_inventory.py` only feeds the graph, the release reader, the Consumer checker and the pulse's tier counts. Keeping the code in a pinned module of its own keeps today's protection without pinning the 2,865-line graph.

## Alternatives considered

- **A thin read-only shim** at `tests/tier_inventory.py`. It keeps a pinned file and two ways to run the same commands. You asked for removal.
- **Doing nothing.** Two configurations remain, and a subprocess call remains in the runner.
- **Keep `pyproject.toml` with a sibling roster table** (review finding 1's alternative). It needs no loader change, but it goes against your direction of one config file in `tests/`.

## Documentation / doctrine surface

Descriptive: `tests/README.md`, `dev/measurement/README.md`, and every text naming `pyproject.toml` as the graph's configuration (the plan finds them with one search). `docs/methodology/runtime-contract.md` line 28 says Cairn carries no `pyproject.toml`, which this change makes true again. Rules: `dev/rules/certifying-runs.md`, `dev/modules/consumer.md` (a path only). Doctrine: `docs/methodology/coordination.md` line 384, where an exact replacement names "the graph's configuration". This proposal does not edit the board (`dev/PLANNING.md`).

## Evidence / verification plan

### Tests required

The moved `test_test_tiers.py` tests keep one test per refusal class. A new test checks that `roster cert-files` gives the same lists for each host as today's `cert-files` on one recorded commit (144 files, 88 on Linux, 20 release-only; rechecked by the review). A graph run after the move must start pytest with `pytest.ini`, and a past commit's config must still load through `_origin_path_config`. The graph runs them to close.

### Examples / smoke checks

`roster check` and the three host lists, compared with today's output.

#### Security preflight

- **S1.** The candidate supplies its own roster, today and after. Independent floors stay pinned: `SECURITY_FAMILY` and `RELEASE_EXCLUDED_TESTS` (`tests/security_manifest.py`), which `check_release_test_members.required_files` reads.
- **S2.** The existing refusal tests move with their code. Planted case: a `system_independent` pattern that matches a security file must fail.
- **S3.** `graph_release.open_candidate` runs the full check over the tracked test files of the release commit (today only in the `require_tracked` branch, `tier_inventory.py:336-358`). Ordinary runs read the roster without that check, as today.
- **Trust path.** Today `_tier_files` runs the checked-out `tests/tier_inventory.py` as a separate process. After the change, the runner imports `test_graph_roster.py` into its own process. In both cases the code comes from the same checkout. The pin guards the module, not its unpinned caller. At certification, `graph_release` checks the module against the commit (`_module_at`). The Security Review owns this change.
- **S4.** A missing or malformed roster refuses, as `load_tiers` does today. It never falls back to "all hosts".
- **S5.** An author who edits the security tier patterns can still remove a file's "protected" status, as today. That is closed only by review and the Consumer check, so it is closed by enumeration.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

Host lists differ from today's for the same commit. A roster edit quietly needs a signing, or never needs one when the code changes. modflow_tools breaks on the shared graph tool, or a changed loader reads the wrong file in a worktree.

## Scope delta

**Scope delta**: none. New work, after the `for` plan.

## Assurance path

**Assurance path**: high-assurance. It moves a pinned file and edits the release reader.

**Not checked:** I ran no test, and ran the roster commands only under Python 3.12. I have not run pytest with a root `pytest.ini` holding only `[pytest]`; I assume the root folder pytest picks is unchanged, and the plan must confirm it. Not checked either: the doctrine rate-limit gate for the methodology line; the Windows and Linux stores; modflow_tools' copy of the graph beyond its table.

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
