# Plan 2: Persisted `facts.json` cache across test-graph commands (#130)

**Source proposal**: [dev/proposals/archive/2026-12-11-claude-graph-link-speed.md](../proposals/archive/2026-12-11-claude-graph-link-speed.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/testing.md`; `dev/agent_collaboration.md`

## Build summary

Persist per-file reader facts in `.git/test-graph/facts.json` keyed by file bytes hash, path, call and arguments (`needles`, `declarations`, `isTest`, `ownerName`, `blob`), interpreter version, active `_test_graph/` `core/`+`languages/` code digest, and frozen reader settings, failing closed on any mismatch or store hazard.

## What exists

- `templates/modules/default-on/_test_graph/languages/__init__.py` (and twin `dev/tools/_test_graph/languages/__init__.py`): Plan 1 (`4060a7f4e`) added command-wide `reuse_source_analysis` memoization and `languages.summarize`, freezing reader settings via `_READER_CONFIG_KEYS` (currently omitting `'pythonpath'`, read by `languages/python/reader.py:400`).
- `core/store.py`: already provides `find_store(root, create=False)`, `_store_is_plain`, `read_json(pathFile, limit)`, `_refuse_duplicates`, `_refuse_constant`, and `select.session_kernel().write_replacing(...)`.
- `core/select.py`: calls `reader.file_digest` (`_stable_hash`), `reader.definition_digests` (`_changed_definitions`, `select_tests`, `_plugin_calls`, `result_keys`), `reader.guard_declaration` (`_guard_edits`, `result_keys`), `reader.block_digests` (`_plugin_calls`, `result_keys`), `reader.source_layout` + `reader.test_hash` / `reader.owner_hash` (`result_keys`) directly on the reader without consulting command-wide or persistent storage.
- `core/cli.py`: `_selector_command` and `_store_command` dispatch inside `cli.main`'s `with languages.reuse_source_analysis():`. Profiling `status` on Cairn shows `definition_digests`, `summarize`, and `ast` parsing dominate the remaining CPU time once Plan 1 landed.
- Existing read-only tests (`tests/test_test_graph_port.py`) assert that `status`, `--preview`, `--release-spot-check`, and refused runs never create `.git/test-graph/` or mutate `graph-*.json`.

### Planned symbols

| Symbol | Job |
|---|---|
| `dev/tools/_test_graph/languages/__init__.py::FactCache` | New: keyed `facts.json` cache (`from_data`, `entry_key`, `lookup`, `store`, LRU `to_bytes`); fails closed on mismatch or error. |
| `dev/tools/_test_graph/languages/__init__.py::interpreter_version` | New: returns `sys.version_info` string (`major.minor.micro.releaselevel.serial`) to key AST/syntax facts. |
| `dev/tools/_test_graph/languages/__init__.py::graph_code_digest` | New: hashes all `.py` files under `core/` and `languages/` in active `_test_graph/` to invalidate on edits or upgrades. |
| `dev/tools/_test_graph/languages/__init__.py::attach_fact_cache` | New: binds `FactCache` to active `reuse_source_analysis` scope (`analysis['disk']`). |
| `dev/tools/_test_graph/languages/__init__.py::definition_digests` | New wrapper: checks command memo then `FactCache` before delegating to `reader.definition_digests(raw, promises=promises)`. |
| `dev/tools/_test_graph/languages/__init__.py::block_digests` | New wrapper: checks command memo then `FactCache` before delegating to `reader.block_digests(raw)`. |
| `dev/tools/_test_graph/languages/__init__.py::file_digest` | New wrapper: checks command memo then `FactCache` before delegating to `reader.file_digest(path, raw, blob)`. |
| `dev/tools/_test_graph/languages/__init__.py::guard_declaration` | New wrapper: checks command memo then `FactCache` before delegating to `reader.guard_declaration(raw, config)`. |
| `dev/tools/_test_graph/languages/__init__.py::test_hash` | New wrapper: checks command memo then `FactCache` before deriving `source_layout` and `reader.test_hash`. |
| `dev/tools/_test_graph/languages/__init__.py::owner_hash` | New wrapper: checks command memo then `FactCache` before deriving `source_layout` (reusing `layouts`) and `reader.owner_hash`. |
| `dev/tools/_test_graph/core/store.py::persisted_facts` | New context manager reusing `find_store`, `read_json`, `_store_is_plain`, `write_replacing`: loads/saves `facts.json`; never makes store dir. |

### `code_map.py --planned` leads

`python3.13 -I -B dev/tools/code_map.py --planned dev/plans/2026-12-11-graph-persisted-facts-cache.md` completed (`19,237` symbols scanned in `24.86s`, `0` diagnostics, no duplicate persisted-facts cache helper exists). Existing store helpers (`store.find_store`, `store.read_json`, `store._store_is_plain`, and `select.session_kernel().write_replacing`) are reused instead of adding new file/lock helpers.

## The work

- **`templates/modules/default-on/_test_graph/languages/__init__.py`** (and twin **`dev/tools/_test_graph/languages/__init__.py`**):
  - Extend `_READER_CONFIG_KEYS` with `'pythonpath'`.
  - Add `FACTS_FORMAT = 1`, `FACTS_LIMIT = 32 * 1024 * 1024`, `FACTS_MAX_ENTRIES = 20_000`, `interpreter_version()`, `graph_code_digest()`, tagged JSON helpers `_encode_fact` / `_decode_fact` (handling `None`, `bool`, `int`, `str`, `list`, `tuple`, `set`, `frozenset`, and escaping dicts containing literal `'__t'` keys via `{'__t': 'dict', 'v': ...}`), `_bytes_hash(raw)` (Git-form `sha1(f'blob {len(raw)}\0' + raw)`), `_settings_digest(config)`, `FactCache`, `attach_fact_cache(cache)`, and the six cached reader wrappers (`definition_digests`, `block_digests`, `file_digest`, `guard_declaration`, `test_hash`, `owner_hash`) plus disk lookup/store inside `summarize`.
- **`templates/modules/default-on/_test_graph/core/store.py`** (and twin **`dev/tools/_test_graph/core/store.py`**):
  - Add `_FACTS_NAME = 'facts.json'` and `persisted_facts(root, *, writable=True)` context manager using `find_store(root, create=False)`, `read_json(..., languages.FACTS_LIMIT)`, `_store_is_plain`, and `select.session_kernel().write_replacing` with link/dir guards in `before_replace` and exception suppression on cache read/write errors.
- **`templates/modules/default-on/_test_graph/core/select.py`** (and twin **`dev/tools/_test_graph/core/select.py`**):
  - Route per-file reader calls in `_stable_hash`, `_changed_definitions`, `_guard_edits`, `select_tests`, `_plugin_calls`, and `result_keys` through `languages.{file_digest, definition_digests, block_digests, guard_declaration, test_hash, owner_hash}`.
- **`templates/modules/default-on/_test_graph/core/cli.py`** (and twin **`dev/tools/_test_graph/core/cli.py`**):
  - Wrap `_selector_command` execution in `with store.persisted_facts(root):` and `_store_command` execution (excluding `roster`) in `with store.persisted_facts(root, writable=not (release_spot or getattr(args, 'preview', False))):`. Clarify `cli.main` docstring that `status` writes no test results or store folder (updating `facts.json` only when the store folder already exists).
- **Doctrine / documentation surface** (`templates/modules/default-on/test-graph.md` and `dev/modules/test-graph.md`): append one sentence under "Results live in the repository's Git folder" stating the store folder also keeps a `facts.json` cache that only makes commands faster and may be deleted at any time. No rule changes; `CHANGELOG.md` and `dev/PLANNING.md` update at archive.
- **`dev/.cairn/cairn-lock.yml`**: update SHA-256 digests for the 5 modified self-hosted files via scoped `--finalize`. No new file is added to `install/_scaffold/config.py`.
- **`tests/test_test_graph_port.py`**: add `test_facts_cache_hits_for_every_summarize_reader` and parameterized `test_facts_cache_invalidates_and_fails_closed` (`changed_bytes`, `changed_settings`, `changed_graph_code`, `changed_interpreter`, `changed_needles`, `corrupt_json`, `wrong_format`, `symlink_facts_file`).

## Scope check

Preserves every requirement of Plan 2 (repair 3) and Findings 2 and 5 from [dev/proposals/archive/2026-12-11-claude-graph-link-speed.md](../proposals/archive/2026-12-11-claude-graph-link-speed.md): keeps `facts.json` in `.git/test-graph/`, keys by bytes hash + path + call + arguments (`needles`, `declarations`, `isTest`, `ownerName`, `blob`) + interpreter version + `core/`+`languages/` code digest + settings digest, trims bounded LRU entries, handles corrupt/linked files fail-closed, verifies hits across all readers that implement `summarize`, checks the named invalidation cases plus a planted-fault run omitting `needles`, and updates the two `test-graph.md` docs. No scope delta.

## Shown working

- **Permanent tests** (`tests/test_test_graph_port.py`):
  1. `test_facts_cache_hits_for_every_summarize_reader`: verifies normal cold-to-warm `facts.json` cache hit (`0` reader `summarize` calls on the warm run and identical `summarize`, `select_tests`, and `result_keys` outputs) across all 10 code readers (`python`, `matlab`, `java`, `julia`, `c`, `cpp`, `fortran`, `javascript`, `r`, `rust`).
  2. `test_facts_cache_invalidates_and_fails_closed`: parameterized check covering changed bytes (including CRLF working copy vs committed blob ID), changed settings, changed graph code, changed interpreter, changed needles, corrupt JSON, wrong format, and symlinked `facts.json`, matching a no-cache run in every case.
- **Planted fault verification (one-time, recorded here)**: temporarily drop `needles` from `FactCache.entry_key`, run `pytest -k test_facts_cache_invalidates_and_fails_closed`, confirm `changed_needles` fails, restore, and re-run cleanly.
- **Speed and file-size measurement (one-time, recorded here)**: cold vs warm `status`, `select HEAD`, `certify` wall time and `.git/test-graph/facts.json` byte size on Cairn and on the generated `866`-file LHM MATLAB tree (`0` cold-vs-warm output diffs).
- **Twin parity, lockfile integrity, and graph batch**: `diff -u` empty across all 5 twin pairs; scoped `install/scaffold.py upgrade --target . --finalize`; `install/verify_integrity.py --target .` exits `0`; post-commit `test_graph.py run -n 2 --files tests/test_test_graph_port.py tests/test_test_graph_matlab_reader.py tests/test_test_graph_coupling.py` and `test_graph.py coverage <plan2-ready-commit> HEAD` exit `0`.

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates (`claim_check.py`, `link_check.py`, `tests/check_cairn.py`) on prose/board updates and `test_graph.py run -n 2 --files ...` on committed code/test changes.
