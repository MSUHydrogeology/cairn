# Fold the tier roster into the graph

**Author**: Claude Opus (`claude-opus-5-5`), Implementation
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy — it changes what the release reader (`dev/tools/graph_release.py`) accepts as its roster source, moves a file pinned in `tests/fixtures/gate_manifest.json`, edits the Consumer checker (a named high-risk surface) and moves refusal tests, which only a Security Review may cut.
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md, dev/rules/conventions.md

## Decision summary

Retire `tests/tier_inventory.py` and `tests/test_tiers.json` by moving their roster, together with the graph's own settings, into one config file in the test folder, `tests/test_graph.toml`, and their logic into one small pinned graph module. Cairn's `pyproject.toml` holds only the graph's settings, so it goes away.

**Terms.** The *roster* is the list that says, for each test file, its *tier* (security, contract, unit, workflow, integration) and which hosts run it at certification: `system_independent` (Mac only) and `release_only` groups (release cut only, on named hosts). The *graph* is `dev/tools/test_graph.py` and `test_graph_run.py`, configured today by the `[tool.test_graph]` table in `pyproject.toml`, a file for Cairn's own tests that the installer does not give adopters. A *pinned* file has its hash in the gate manifest's `frozen_files`; changing it needs the Maintainer's signing.

**What changes.** The graph's settings table and the roster move into one file, `tests/test_graph.toml`, so there is one config. The shared loader (`load_config` in `dev/tools/test_graph.py`) reads that file instead of `pyproject.toml`. The code that reads and checks it (today 926 lines; I estimate about 350 once the `for` plan lands) moves to `dev/tools/test_graph_roster.py`, which takes `tier_inventory.py`'s place in `frozen_files`. Its commands become `test_graph_run.py roster check | cert-files | release-only | list --json`. Both old files are deleted.

**Costs.** One signing (the pin moves). About 40 test IDs move from `tests/contract/test_test_tiers.py` to a renamed file. Five live documents change wording. The loader change reaches modflow_tools, which shares the tool; it must change the same way (your direction of 2026-11-30). I assume the settings hash that the environment fingerprint includes covers the settings only, so a roster edit does not rerun the canary; the plan must confirm.

**Choices** (recommendations first):

1. **Roster home.** (a) One file in the test folder, `tests/test_graph.toml`, holding the graph's settings and the roster (recommended; your direction of 2026-11-30). (b) A `roster` sub-table of `[tool.test_graph]` in `pyproject.toml`, which leaves the loader alone and modflow_tools untouched, but needs a larger list cap.
2. **Code home.** (a) The new pinned module. (b) Inside `test_graph.py` and `graph_release.py`, unpinned. That is one fewer file, but the logic that picks each host's certification files could then change without a signing.
3. **Signing.** (a) It rides the v0.9 close signing. (b) Its own signing, sooner.
4. **`list --json`.** (a) Keep it with the same output format, so the pinned and shipped `pulse.py` needs no change. (b) Drop it, and the tier counts in pulse become `unknown`.

## Context

What I read (2026-11-30, at `59fee029`):

- **`tests/tier_inventory.py`** has seven commands: `check`, `list`, `list --json`, `files`, `for`, `cert-files` and `release-only`. `check` refuses a test file that no tier places, a pattern that places nothing, and overlapping or malformed host entries (`classify`, `host_problems`, `release_only_problems`). The plan `dev/plans/2026-11-30-the-graph-is-how-cairn-tests.md` (C3) removes `for` and its `git_read` loader. This proposal starts from what that plan leaves.
- **`tests/test_tiers.json`** holds 5 tiers of file-name patterns, `hosts.system_independent` (37 patterns), `hosts.release_only` (7 groups) and `hosts.release_paths`, which the `for` plan removes. Measured with Python 3.12: `check` reports 144 files, each in one tier; `cert-files --host linux` reports 88 of 144; `release-only` reports 20.
- **Consumers**:
  - `graph_release.open_candidate` imports the module, verifies it as a committed reader, and calls `find_test_files`, `certification_files(require_tracked=True)`, `classify` and `load_tiers`. The security tier decides which files are "protected".
  - `test_graph_run._tier_files` runs `cert-files` and `release-only` as a subprocess.
  - `dev/tools/consumer.py` (`_TIERS`, `_security_entry`) refuses a sweep that changes the security tier entry.
  - `pulse.py` and `gauge.py` (both pinned; `pulse.py` also ships to adopters) parse the `list --json` format.
  - Tests: `tests/contract/test_test_tiers.py` (69 IDs, about 40 after `for`), a fixture in `tests/test_test_graph_port.py`, fixtures in `tests/test_consumer.py`, and a guard line in `tests/test_gate_manifest.py`.
  - Text: `tests/README.md`, `dev/rules/certifying-runs.md`, `dev/modules/consumer.md`, `dev/measurement/README.md` and `docs/methodology/coordination.md`, whose line 384 already names a stale `tools/test_tiers.json`.
- **The graph's table today** knows roots, canary and broad folders, and programs. It has no per-file host, tier or release roster, and its lists are capped at 32 entries (`_CONFIG_LIST`), while the roster needs up to 37. Putting the roster in that table would need a larger cap and a new key. One new file avoids that, at the price of changing where the shared loader looks. `pyproject.toml` holds only this table in Cairn, so no other file configures the graph; `pytest_config = "pyproject.toml"` names that file and needs a new value (the plan decides it; no pytest config file exists in Cairn's root).
- **Pins** (gate manifest, measured): `tests/tier_inventory.py` is in `frozen_files`. `tests/test_tiers.json`, `pyproject.toml` and every `dev/tools/test_graph*.py` file and `graph_release.py` are not.

## Proposal

1. **Config home.** Create `tests/test_graph.toml` with the existing settings unchanged, plus `tiers`, `system_independent` and `release_only`. Change `load_config` and every place that names `pyproject.toml` for the graph to read it, delete `pyproject.toml`, and keep modflow_tools in step (their side). modflow_tools has no roster and keeps its own `pyproject.toml` minus the table, so `load_config` accepts a file with no roster section, and its error for a missing `tests/test_graph.toml` names the old `[tool.test_graph]` table (modflow_tools' request, relayed 2026-11-30; no fallback to the old place). The roster part: Comments replace the JSON `about` strings. It is read with `tomllib` (Python 3.11 is the floor) and, for a release, from the candidate commit, as `test_tiers.json` is today. It is not shipped to adopters.
2. **Module.** `dev/tools/test_graph_roster.py` keeps `find_test_files`, `classify`, `certification_files`, the `release_only` checks and the reading of `RELEASE_EXCLUDED_TESTS` (as data, never imported). It reads `tests/test_graph.toml`. `graph_release.py` imports it in place of `tier_inventory` (its required reader set and `_module_at` list). `test_graph_run.py` calls it in the same process instead of starting a subprocess.
3. **Guarantee kept.** Every test file is placed exactly once, by three routes: the `roster check` command; certification, which still refuses an invalid placement; and the one test that runs the check on the real repository. `files` is dropped because nothing uses it.
4. **Removed.** `tests/tier_inventory.py`, `tests/test_tiers.json`, the `frozen_files` row for `tier_inventory.py`, and the old test IDs, which move under the new file name.
5. **Consumer.** `_TIERS` reads the security tier from `tests/test_graph.toml`. The checker still refuses any change to that entry. The Safeguards list does not change.
6. **Signing.** Add the new module to `frozen_files`, drop the old row, and update `collection` and `ordinary_test_files`. The Maintainer signs.

Proposed paths:
- `dev/tools/test_graph_roster.py`
- `tests/test_graph.toml`

## Rationale

Two configurations for one test suite drift; one file in the test folder, read by the graph, is the single place, so the graph's settings and the roster do not drift. Once `for` is gone, `tier_inventory.py` only feeds the graph, the release reader, the Consumer checker and the pulse's tier counts. Keeping the code in a pinned module of its own keeps today's protection without pinning the 2,865-line graph.

## Alternatives considered

- **A thin read-only shim** at `tests/tier_inventory.py`. It keeps a pinned file and two ways to run the same commands. You asked for removal.
- **Doing nothing.** Two configurations remain, and a subprocess call remains in the runner.

## Documentation / doctrine surface

Descriptive: `tests/README.md`, `dev/measurement/README.md`, and every text naming `pyproject.toml` as the graph's configuration (the plan finds them with one search). `docs/methodology/runtime-contract.md` line 28 says Cairn carries no `pyproject.toml`, which this change makes true again. Rules: `dev/rules/certifying-runs.md`, `dev/modules/consumer.md` (a path only). Doctrine: `docs/methodology/coordination.md` line 384, where an exact replacement names "the graph's configuration". This proposal does not edit the board (`dev/PLANNING.md`).

## Evidence / verification plan

### Tests required

The moved `test_test_tiers.py` tests keep one test per refusal class. A new test checks that `roster cert-files` gives the same lists for each host as today's `cert-files` on one recorded commit (the 88 / 144 / 20 counts). The graph runs them to close.

### Examples / smoke checks

`roster check` and the three host lists, compared with today's output.

#### Security preflight

- **S1.** The candidate supplies its own roster, today and after. Independent floors stay pinned: `SECURITY_FAMILY` and `RELEASE_EXCLUDED_TESTS` (`tests/security_manifest.py`), which `check_release_test_members.required_files` reads.
- **S2.** The existing refusal tests move with their code. Planted case: a `system_independent` pattern that matches a security file must fail.
- **S3.** `graph_release.open_candidate` runs the check over the tracked test files of the release commit.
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

**Not checked:** I ran no test, and ran the roster commands only under Python 3.12. I did not check whether removing the target of `install/_scaffold/layout_catalog.py`'s historical `('tools/test_tiers.py', 'tests/tier_inventory.py')` move row breaks anything. Not checked either: the doctrine rate-limit gate for the methodology line; the Windows and Linux stores; modflow_tools' copy of the graph beyond its table.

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
