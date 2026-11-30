# Plan: Fold the tier roster into the graph

**Source proposal**: [accepted proposal](../proposals/archive/2026-11-30-claude-fold-the-tier-roster-into-the-graph.md)
**Status**: awaiting-plan-review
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

**Start condition.** Implementation begins only after the graph plan's C5 and the other agents' commits settle (`git log` and claims checked first). Nobody runs the whole graph while a chunk is edited. Each chunk is one commit, by explicit paths. Interpreter: the `cairn` environment's Python 3.13.

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Module, data and their tests. Sonnet. | start condition | roster in TOML; new module |
| C2 | Callers: runner, release reader, Consumer. Sonnet. | C1 | no caller reads the old files |
| C3 | Five documents. Sonnet; prose gates only. | C1 | wording |
| C4 | Before/after comparison and closing run. Sonnet. | C1 to C3 | recorded results |
| C5 | Security Review of the C1 to C3 diff. A fresh agent on a larger model; it edits nothing. | C4 | appended review |

**C1.** (a) `test_graph.py`: split the read of one folder's `pyproject.toml` (regular non-link file, 64 KiB, UTF-8, TOML) out of `load_config` as `read_pyproject(folder)`, which returns the parsed dict or None when there is no file; `load_config` calls it and accepts and refuses exactly as before. (b) `pyproject.toml`: after `[tool.test_graph]`, last in the file, add `[tool.test_graph_roster]` with `system_independent` (37 patterns), `[[tool.test_graph_roster.tiers]]` (5, today's order) and `[[tool.test_graph_roster.release_only]]` (7). Comments replace the `about` strings. One pattern changes: `test_test_tiers` becomes `test_test_graph_roster`. (c) `git mv tests/tier_inventory.py dev/tools/test_graph_roster.py`, then edit: the loaders read the table through `read_pyproject`; a missing table or malformed entry refuses in every entry point (never "all hosts"); the duplicate tier-name check stays. Add `files_for_host(root, host)` and `release_only_paths(root)`, each returning a set. Verbs: `check`, `list [TIER] [--json]`, `cert-files [--host]`, `release-only [--host]`. `files` and `--write` go; `list --json` bytes are unchanged. `git rm tests/test_tiers.json`. (d) `git mv tests/contract/test_test_tiers.py tests/contract/test_test_graph_roster.py`: import `from dev.tools import test_graph_roster`, write the `_config` helper's TOML by hand, point `Guards:` at the moved files. Add three tests (below). (e) `tests/check_cairn.py`: add the new module to the owned-tool set at line 900 (it flags unowned `dev/tools` files). `tests/test_gate_manifest.py`: delete the `tests/test_tiers.json` Guards line (the file never read it).

**C2.** (a) `test_graph_run.py`: replace `_tier_files` with `_roster(root)`. It reads `read_pyproject(root)`. With no roster table it returns None: `_release_only_files` gives no files, `_platform_files` raises "this check requires Cairn's test roster". With the table it imports `test_graph_roster` at that moment (the lazy pattern of `_release_support`) and calls the two functions. Add verb `roster ...`, which passes its arguments to the module's `main` and refuses without the table. A project with no roster table never loads the module, so modflow_tools can adopt the file unchanged. (b) `graph_release.py`: `required` (line 88) swaps `tests/tier_inventory.py` for `dev/tools/test_graph_roster.py`; `_import_roster(root)` repeats the `test_graph_certify` steps (remove from `sys.modules` and the package after `_verify_readers`, import again, `_module_at`); `open_candidate` uses it, calls `certification_files(..., config=root/'pyproject.toml', require_tracked=True)` and `classify`. (c) `consumer.py`: `_TIERS = "pyproject.toml"`; `_security_entry` parses TOML and takes `tool.test_graph_roster.tiers` in file order, with today's missing and duplicate refusals; a TOML error becomes the fixed text "protected tier configuration is not valid TOML". (d) Tests: in `graph_root` (`test_test_graph_port.py:73`) cut the copied `pyproject.toml` at `[tool.test_graph_roster]`; the cross-platform test (`:982`) writes a fake `dev/tools/test_graph_roster.py` and a one-line table instead of the fake selector. `test_consumer.py`: fixture carries `pyproject.toml` with the security tier; the `bad-tier` case becomes a duplicate TOML key; add case `no-tier-table`.

**C3.** By exact replacement. `tests/README.md` lines 47, 49, 51 and `dev/measurement/README.md:35`: commands become `python -B dev/tools/test_graph_run.py roster cert-files|check|release-only|list --json`; "`hosts.system_independent` in `tests/test_tiers.json`" becomes "`system_independent` in `[tool.test_graph_roster]` of `pyproject.toml`" (likewise `release_only`). `dev/rules/certifying-runs.md:22`: same, with the link to `../../pyproject.toml`. `dev/modules/consumer.md:15`: path only. `docs/methodology/coordination.md:384`: "`tools/test_tiers.json`" becomes "the graph's configuration". Also read `rationale.md` > "Adaptive-doctrine rate-limit gate" and record whether this one-clause line triggers it.

**C5.** Reads the committed diff against S1 to S5 (Acceptance criteria). It runs each planted case with its check removed and shows the test failing.

## Acceptance criteria

- **C1.** `roster check` passes; per host (`mac`, `linux`, `windows`), `cert-files`, `release-only` and `list --json` equal the old tool's output at C1's parent, except the one renamed file name. A roster with the table removed refuses.
- **C2.** The roster is loaded by the release reader from the candidate commit like `test_graph_certify`: a decoy `test_graph_roster` already in `sys.modules` is replaced, and one from another path is refused. `open_candidate` refuses a candidate with no roster table whether or not the runner imported the module. Consumer compares the security entry's position and content from `pyproject.toml`; a sweep whose base lacks the table refuses, so the first sweep starts after this change.
- **C3.** `git grep -n -F -e tier_inventory.py -e test_tiers.json -- . ':!dev/plans' ':!dev/proposals' ':!dev/release' ':!dev/strategy' ':!dev/PLANNING.md' ':!tests/fixtures/gate_manifest.json' ':!install/_scaffold/layout_catalog.py'` finds nothing.
- **C4.** Comparison, collection lists, prose gates and the Mac graph run recorded; Linux and Windows named as waiting.
- **C5.** One Security Review record with ACCEPT, or findings to fix.

Tests (ids from `python -B -m pytest --collect-only -q` on the C1 parent and on HEAD). The roster file keeps 31 of the 33 ids in `tests/contract/test_test_tiers.py`, same names and parameters, new path (one test per refusal class). Cut, Security Review finding 6: `test_cert_files_write_refuses_an_existing_path_and_leaves_it_alone`, `test_cert_files_write_saves_the_printed_lines_to_a_new_absolute_path`. No other refusal test is cut. New in `tests/contract/test_test_graph_roster.py`: `test_a_missing_roster_table_refuses_certification`, `test_a_duplicate_tier_name_is_refused`, `test_certification_loads_the_roster_module_from_the_candidate`. New in `tests/test_test_graph_port.py`: `test_a_roster_edit_changes_neither_the_settings_hash_nor_the_environment_fingerprint`. In `tests/test_consumer.py`, `bad-tier` keeps its name but its message changes, so its id changes; `no-tier-table` is new. The old-versus-new host lists are a one-time check (C4), not a test: the old tool is deleted, and the moved per-host tests stay as the permanent guard.

## Scope delta

**Scope delta**: preserved

## Verification

**Changed promises.** The roster's home, the `roster` commands, the release reader's and Consumer's roster source. Owners: the new module and the documents.

**C4 steps.** (1) Scratch worktrees at C1's parent and at C1: run the old and new commands for all three hosts; diff the output. (2) Collection lists before and after for the four test files; the difference must equal the lists above. (3) Prose gates on C3 files: `python dev/tools/claim_check.py <file>` one file at a time (capture the exit code), `python dev/tools/link_check.py`, `python dev/tools/sync_doc_snippets.py --check`, `dev/tools/content_scan.py`. (4) `python -B dev/tools/test_graph.py coverage BASE HEAD`, then `python -B dev/tools/test_graph_run.py run --cross-platform --files <list>` on the Mac; a list over ten files needs the Maintainer's approval of the exact host and files first. The runner's own test files run with plain `pytest` and the plan records the command and result.

**Signing list (the Maintainer's step 2 signing).** Pinned file removed: `tests/tier_inventory.py`. Pinned file added: `dev/tools/test_graph_roster.py`. Pinned files whose hash changes: `tests/check_cairn.py`, `tests/test_gate_manifest.py`. Files the signing pins for the first time and this plan edits: `test_graph.py`, `test_graph_run.py`, `graph_release.py`, `consumer.py`. Not pinned, no action: `pyproject.toml`, `tests/test_consumer.py`, `tests/test_test_graph_port.py`, the documents. Ids that move: all 33 under `tests/contract/test_test_tiers.py` leave; 34 appear under `tests/contract/test_test_graph_roster.py` (31 renamed, 3 new); one id is added in `tests/test_test_graph_port.py`; `ordinary_test_files` swaps the file name. This plan edits no manifest.

**Board waits (owner: the Maintainer-side session; not conditions of finishing).** (1) Linux and Windows graph results for the C4 file list. (2) The step 2 signing, which waits for this plan's code review. (3) The first Consumer sweep, which starts after this change.

**Not checked.** No run on Windows or Linux; no `repin` or signing; S5 stays as accepted (9 of 51 security-tier files protected only by the roster). I ran no check while writing this plan; its commands name Python 3.13.

Proposed paths: `dev/tools/test_graph_roster.py`, `tests/contract/test_test_graph_roster.py`
