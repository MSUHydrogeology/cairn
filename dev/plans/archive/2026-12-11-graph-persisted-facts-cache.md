# Plan 2: Persisted `facts.json` cache across test-graph commands (#130)

**Source proposal**: [dev/proposals/archive/2026-12-11-claude-graph-link-speed.md](../../proposals/archive/2026-12-11-claude-graph-link-speed.md)
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/testing.md`; `dev/agent_collaboration.md`

## Build summary

Persist per-file reader facts in `.git/test-graph/facts.json` keyed by file bytes hash, path, call and arguments (`needles`, `declarations`, `isTest`, `ownerName`, `blob`), interpreter version, active `_test_graph/` `core/`+`languages/` code digest, and frozen reader settings, failing closed on any mismatch or store hazard.

## What exists

- `templates/modules/default-on/_test_graph/languages/__init__.py` (and twin `dev/tools/_test_graph/languages/__init__.py`): Plan 1 (`4060a7f4e`) added command-wide `reuse_source_analysis` memoization and `languages.summarize`, freezing reader settings via `_READER_CONFIG_KEYS` (currently omitting `'pythonpath'`, read by `languages/python/reader.py:400`).
- `core/store.py`: already provides `find_store(root, create=False)`, `_store_is_plain`, `read_json(pathFile, limit)`, `_refuse_duplicates`, `_refuse_constant`, and `select.session_kernel().write_replacing(...)`.
- `core/select.py`: calls `reader.file_digest` (`_stable_hash`), `reader.definition_digests` (`_changed_definitions`, `select_tests`, `_add_plugin_keys`, `result_keys`), `reader.guard_declaration` (`_select_guard_edits`, `result_keys`), `reader.block_digests` (`_add_plugin_keys`, `result_keys`), `reader.source_layout` + `reader.test_hash` / `reader.owner_hash` (`result_keys`) directly on the reader without consulting command-wide or persistent storage.
- `core/cli.py`: `_selector_command` and `_store_command` dispatch inside `cli.main`'s `with languages.reuse_source_analysis():`. `core/coupling.py:18` promises "write no graph state or file", and `core/store.py:11-12, 22` states that `status` "writes nothing" and `status` and `certify` are "read-only". Profiling `status` on Cairn shows `definition_digests`, `summarize`, and `ast` parsing dominate the remaining CPU time once Plan 1 landed.
- Existing read-only tests (`tests/test_test_graph_port.py`) assert that `status`, `--preview`, `--release-spot-check`, and refused runs never create `.git/test-graph/` or mutate `graph-*.json`.

### Planned symbols

| Symbol | Job |
|---|---|
| `dev/tools/_test_graph/languages/__init__.py::FactCache` | New: `facts.json` store; `Promises:` fail closed to empty on mismatch/shape error; drop foreign code entries and trim LRU within cap; isolate mutable values. |
| `dev/tools/_test_graph/languages/__init__.py::interpreter_version` | New: `Promises:` return `major.minor.micro.releaselevel.serial` string from `sys.version_info` so AST/syntax cache keys follow interpreter upgrades. |
| `dev/tools/_test_graph/languages/__init__.py::graph_code_digest` | New: `Promises:` return SHA-256 of sorted `.py` files under `_test_graph/{core,languages}` so edits or upgrades invalidate cached facts. |
| `dev/tools/_test_graph/languages/__init__.py::attach_fact_cache` | New: `Promises:` bind a `FactCache` instance to the active `reuse_source_analysis` scope (`analysis['disk']`). |
| `dev/tools/_test_graph/languages/__init__.py::definition_digests` | New wrapper (`raw is None` fast-path): `Promises:` return the same result as `reader.definition_digests(raw, promises=promises)` via memo/cache. |
| `dev/tools/_test_graph/languages/__init__.py::block_digests` | New wrapper (`raw is None` fast-path): `Promises:` return the same result as `reader.block_digests(raw)` via memo/cache. |
| `dev/tools/_test_graph/languages/__init__.py::file_digest` | New wrapper (`raw is None` fast-path): `Promises:` return the same result as `reader.file_digest(path, raw, blob)` via memo/cache. |
| `dev/tools/_test_graph/languages/__init__.py::guard_declaration` | New wrapper (`raw is None` fast-path): `Promises:` return the same result as `reader.guard_declaration(raw, config)` via memo/cache. |
| `dev/tools/_test_graph/languages/__init__.py::test_hash` | New wrapper (`opaque` or `raw is None` -> `None`): `Promises:` return `None` when opaque else `reader.test_hash(raw, layout)` via memo/cache. |
| `dev/tools/_test_graph/languages/__init__.py::owner_hash` | New wrapper (`raw is None` -> `None`): `Promises:` return `None` when missing/opaque else `reader.owner_hash(layout, ownerName)` (reusing `layouts`). |
| `dev/tools/_test_graph/languages/__init__.py::_encode_fact` | New private helper: encode JSON values and tagged `tuple`/`set`/`frozenset`/escaped-`dict` structures deterministically. |
| `dev/tools/_test_graph/languages/__init__.py::_decode_fact` | New private helper: decode tagged JSON structures back to native Python types, raising `ValueError`/`TypeError` on malformed tags. |
| `dev/tools/_test_graph/languages/__init__.py::_bytes_hash` | New private helper: compute Git-form SHA-1 blob digest from exact `raw` source bytes. |
| `dev/tools/_test_graph/languages/__init__.py::_settings_digest` | New private helper: compute SHA-256 over canonicalized `_reader_config_key(config)` for cache keys. |
| `dev/tools/_test_graph/languages/__init__.py::_entries_digest` | New private helper: checksum the saved cache entries in canonical JSON. |
| `dev/tools/_test_graph/core/store.py::persisted_facts` | New context manager reusing `find_store`, `read_json`, `_store_is_plain`, `write_replacing`: `Promises:` never create store dir; fail closed on errors. |
| `dev/tools/_test_graph/core/store.py::_save_facts` | New private helper: publish the encoded cache to the existing store after rechecking the paths. |

### `code_map.py --planned` leads

`python3.13 -I -B dev/tools/code_map.py --planned dev/plans/archive/2026-12-11-graph-persisted-facts-cache.md` completed (`19,237` symbols scanned in `24.86s`, `0` diagnostics, no duplicate persisted-facts cache helper exists). Existing store helpers (`store.find_store`, `store.read_json`, `store._store_is_plain`, and `select.session_kernel().write_replacing`) are reused instead of adding new file/lock helpers.

## The work

- **`templates/modules/default-on/_test_graph/languages/__init__.py`** (and twin **`dev/tools/_test_graph/languages/__init__.py`**):
  - Extend `_READER_CONFIG_KEYS` with `'pythonpath'`.
  - Add `FACTS_FORMAT = 2`, `FACTS_LIMIT = 32 * 1024 * 1024`, `FACTS_MAX_ENTRIES = 20_000`, `interpreter_version()`, `graph_code_digest()`, tagged JSON helpers `_encode_fact` / `_decode_fact` (handling `None`, `bool`, `int`, `str`, `list`, `tuple`, `set`, `frozenset`, and escaping dicts containing literal `'__t'` keys via `{'__t': 'dict', 'v': ...}`), `_bytes_hash(raw)` (Git-form `sha1(f'blob {len(raw)}\0' + raw)`), `_settings_digest(config)`, `FactCache`, `attach_fact_cache(cache)`, and the six cached reader wrappers (`definition_digests`, `block_digests`, `file_digest`, `guard_declaration`, `test_hash` taking `opaque=False`, `owner_hash`) plus disk lookup/store inside `summarize`. The format requires a checksum over the entries.
  - All wrappers (and `summarize`) fast-path `raw is None` directly to the underlying reader/`None` without calling `_bytes_hash` or storing persistent entries. `FactCache.entry_key` includes `reader.__name__` alongside `(python_version, settings_digest, call, path, bytes_hash, args_payload)`. `FactCache.from_data` and `to_bytes` drop entries from any foreign `graph_code_digest` (storing current `'code': self.code_digest` at top level and validating `'c' == self.code_digest` if present), and `to_bytes` trims oldest LRU entries by `'g'` until both `len(entries) <= FACTS_MAX_ENTRIES` and `len(raw_bytes) <= FACTS_LIMIT`.
- **`templates/modules/default-on/_test_graph/core/store.py`** (and twin **`dev/tools/_test_graph/core/store.py`**):
  - Add `_FACTS_NAME = 'facts.json'` and `persisted_facts(root, *, writable=True)` context manager using `find_store(root, create=False)`, `read_json(..., languages.FACTS_LIMIT)`, `_store_is_plain`, and `select.session_kernel().write_replacing` with link/dir guards in `before_replace` and exception suppression on cache read/write errors.
  - Clarify `store.py` docstring lines 11–12 and 22 consistently with `cli.main`: `status` and `certify` write no test results or store folder, updating `facts.json` only when `.git/test-graph/` already exists.
- **`templates/modules/default-on/_test_graph/core/select.py`** (and twin **`dev/tools/_test_graph/core/select.py`**):
  - Route per-file reader calls in `_stable_hash` (`select.py:133`), `_changed_definitions` (`select.py:163-164`), `_select_guard_edits` (`select.py:1914-1915`), `select_tests` (`select.py:2083, 2123, 2218`), `_add_plugin_keys` (`select.py:2448, 2450`), and `result_keys` (`select.py:2481, 2500-2508, 2516, 2530, 2612-2616`) through `languages.{file_digest, definition_digests, block_digests, guard_declaration, test_hash, owner_hash}`.
  - In `result_keys` (`select.py:2500-2508`), call `testDigest = languages.test_hash(reader, path, raw, config, opaque=path in opaque)` first, then compute `declaration = None if testDigest is None else languages.guard_declaration(reader, path, raw, config)` so warm runs do not invoke `reader.source_layout(raw)`.
- **`templates/modules/default-on/_test_graph/core/cli.py`** (and twin **`dev/tools/_test_graph/core/cli.py`**):
  - Wrap `_selector_command` after `root = config['root']`. Coupling, coverage and lookup can read cached facts and leave the file untouched.
  - Wrap `_store_command` right after the `roster` block (`cli.py:240`, after `root = config['root']` and excluding `roster`) in `with store.persisted_facts(root, writable=not (release_spot or getattr(args, 'preview', False))):`.
  - Clarify `cli.main` docstring that `status` writes no test results or store folder (updating `facts.json` only when `.git/test-graph/` already exists).
- **Doctrine / documentation surface** (`templates/modules/default-on/test-graph.md` and `dev/modules/test-graph.md`): append one sentence under "Results live in the repository's Git folder" stating the store folder also keeps a `facts.json` cache that only makes commands faster and may be deleted at any time. No rule changes; `CHANGELOG.md` and `dev/PLANNING.md` update at archive.
- **`dev/.cairn/cairn-lock.yml`**: update SHA-256 digests for the 5 modified self-hosted files via scoped `--finalize`. No new file is added to `install/_scaffold/config.py`.
- **`tests/test_test_graph_port.py`**: add `test_facts_cache_hits_for_every_summarize_reader` and parameterized `test_facts_cache_invalidates_and_fails_closed` (`changed_bytes`, `changed_settings`, `changed_graph_code`, `changed_interpreter`, `changed_needles`, `corrupt_json`, `wrong_format`, `symlink_facts_file`).

## Scope check

Preserves every requirement of Plan 2 (repair 3) and Findings 2 and 5 from [dev/proposals/archive/2026-12-11-claude-graph-link-speed.md](../../proposals/archive/2026-12-11-claude-graph-link-speed.md): keeps `facts.json` in `.git/test-graph/`, keys by bytes hash + path + call + arguments (`needles`, `declarations`, `isTest`, `ownerName`, `blob`) + interpreter version + `core/`+`languages/` code digest + settings digest, trims bounded LRU entries, handles corrupt/linked files fail-closed, verifies hits across all readers that implement `summarize`, checks the named invalidation cases plus a planted-fault run omitting `needles`, and updates the two `test-graph.md` docs. No scope delta.

## Shown working

- **Permanent tests** (`tests/test_test_graph_port.py`):
  1. `test_facts_cache_hits_for_every_summarize_reader`: verifies normal cold-to-warm `facts.json` cache hit (`0` reader `summarize` calls on the warm run and identical `summarize`, `select_tests`, and `result_keys` outputs) across all 10 code readers (`python`, `matlab`, `java`, `julia`, `c`, `cpp`, `fortran`, `javascript`, `r`, `rust`).
  2. `test_facts_cache_invalidates_and_fails_closed`: parameterized check covering changed bytes (including CRLF working copy vs committed blob ID), changed settings, changed graph code, changed interpreter, changed needles, corrupt JSON, wrong format, and symlinked `facts.json`, matching a no-cache run in every case.
- **Planted fault verification (one-time, recorded here)**: temporarily drop `needles` from `FactCache.entry_key`, run `pytest -k test_facts_cache_invalidates_and_fails_closed`, confirm `changed_needles` fails, restore, and re-run cleanly.
- **Speed and file-size measurement (one-time, recorded here)**: cold vs warm `status`, `select HEAD`, `certify` wall time and `.git/test-graph/facts.json` byte size on Cairn and on the generated `866`-file LHM MATLAB tree (`0` cold-vs-warm output diffs).
- **Twin parity, lockfile integrity, and graph batch**: `diff -u` empty across all 5 twin pairs; scoped `install/scaffold.py upgrade --target . --finalize`; `install/verify_integrity.py --target .` exits `0`; post-commit `test_graph.py run -n 2 --files tests/test_test_graph_port.py tests/test_test_graph_matlab_reader.py tests/test_test_graph_coupling.py` and `test_graph.py coverage <plan2-ready-commit> HEAD` exit `0`.

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates (`claim_check.py`, `link_check.py`, `tests/check_cairn.py`) on prose/board updates and `test_graph.py run -n 2 --files ...` on committed code/test changes.

## Plan review -- Neon (Reviewer, medium tier) -- 2026-12-11

I read `dev/plans/archive/2026-12-11-graph-persisted-facts-cache.md` (committed at `d80d3b1ae`), the accepted source proposal, `dev/tools/_test_graph/languages/__init__.py`, `dev/tools/_test_graph/languages/scan.py`, `dev/tools/_test_graph/languages/python/reader.py`, `dev/tools/_test_graph/core/{select.py,store.py,cli.py,coupling.py,coverage.py,facts.py}`, `dev/tools/_session/contained.py`, `tests/test_test_graph_port.py`, and `tests/test_test_graph_coupling.py`. I ran `diff -u` across the five twin pairs and `python dev/tools/claim_check.py dev/plans/archive/2026-12-11-graph-persisted-facts-cache.md`. I ran no test suite, benchmark, or `code_map.py`.

**Foundations** (one line each):

1. **What already exists?** Reuses `store.find_store(root, create=False)`, `store.read_json`, `store._store_is_plain`, `select.session_kernel().write_replacing`, and `languages.{reuse_source_analysis,_freeze_config_value,_READER_CONFIG_KEYS}`; the new `FactCache`, tagged JSON helpers, and six reader wrappers do not duplicate existing store or reader helpers.
2. **Is the arc complete?** Almost: all five twin pairs (`dev/tools/_test_graph/{languages/__init__.py,core/store.py,core/select.py,core/cli.py}` and `dev/modules/test-graph.md`) and `dev/.cairn/cairn-lock.yml` are listed, but `_add_plugin_keys` (`core/select.py:2448, 2450`) is omitted from `## The work` and `core/store.py` / `core/coupling.py` docstrings need alignment with `cli.main`.
3. **Is there a simpler set of changes, including fewer tests?** No: wrapping only `summarize` would leave `definition_digests`, `block_digests`, `guard_declaration`, `file_digest`, `test_hash`, and `owner_hash` uncached on warm `status` and `select` runs, and the two planned tests directly implement the accepted proposal's hit and fail-closed requirements.

**Findings** (evidence, then satisfier):

1. **`core/select.py` call sites in `## What exists` and `## The work` misname `_select_guard_edits` and miss `_add_plugin_keys`.** Plan lines 17 and 49 name `_guard_edits` (does not exist; the function is `_select_guard_edits` at `core/select.py:1904-1921`) and `_plugin_calls` (`core/select.py:1931-1947`, which already calls `languages.summarize` at line 1940 and makes no `definition_digests` or `block_digests` calls). Meanwhile, `_add_plugin_keys` (`core/select.py:2427-2455`) calls `reader.definition_digests` at line 2448 and `reader.block_digests` at line 2450 and is absent from `## The work`. **Satisfier**: replace `_guard_edits` with `_select_guard_edits` and replace `_plugin_calls` with `_add_plugin_keys` in `## What exists` and `## The work`.
2. **Cache eviction omits `graph_code_digest` pruning and `FACTS_LIMIT` byte cap, and `entry_key` needs `reader.__name__` and `raw is None` guards.** Accepted proposal item 6 (`dev/proposals/archive/2026-12-11-claude-graph-link-speed.md:56`) requires: "Each write drops entries from another graph-code digest." The plan bounds entries by `FACTS_MAX_ENTRIES = 20_000` and `FACTS_LIMIT = 32 * 1024 * 1024`, but does not state dropping entries from other `graph_code_digest` values on write or trimming oldest LRU entries in `to_bytes` so serialized output never exceeds `FACTS_LIMIT` (otherwise `store.read_json(..., FACTS_LIMIT)` would drop the whole cache on the next command). In addition, `core/select.py:163-164, 2123, 2516, 2608, 2614` pass `oldTree.get(path)` / `codeTree.get(ownerPath)`, which can be `None` (so `_bytes_hash(raw)` must not run when `raw is None`), and `definition_digests` / `block_digests` / `guard_declaration` wrappers need `reader.__name__` in `entry_key` (matching `languages/__init__.py:151`) alongside `path`. **Satisfier**: state in `## The work` under `languages/__init__.py` that (a) all wrappers fast-path `raw is None` without calling `_bytes_hash`, (b) `entry_key` includes `reader.__name__`, and (c) `FactCache.to_bytes` drops entries whose `graph_code_digest` differs from the running code and trims oldest LRU entries until both `len(entries) <= FACTS_MAX_ENTRIES` and `len(raw_bytes) <= FACTS_LIMIT`.
3. **`core/select.py:2502-2505` must gate `guard_declaration` on `test_hash` rather than calling `source_layout` eagerly.** Currently `layout = None if path in opaque else reader.source_layout(raw)` runs before `guard_declaration` (`:2503`) and `test_hash` (`:2505`). Calling `reader.source_layout(raw)` first would defeat caching `test_hash` on warm runs. **Satisfier**: state in `## The work` (`core/select.py`) that `languages.test_hash(reader, path, raw, opaque=path in opaque)` returns `None` when `opaque` is true or `reader.source_layout(raw)` returns `None`, and `result_keys` (`core/select.py:2502-2505`) checks `testDigest is None` to set `'opaque:' + blob` and skip `languages.guard_declaration`.
4. **Placement of `persisted_facts` in `core/cli.py` and read-only promise alignment in `core/coupling.py` and `core/store.py`.** In `core/cli.py`, `root = config['root']` is not set until line 132 (after `init` returns at line 126) in `_selector_command` and line 227 (before `roster` at lines 228-239) in `_store_command`. Furthermore, `core/coupling.py:18` promises "write no graph state or file", and `core/store.py:11-12, 22` states that `status` "writes nothing" and `status` and `certify` are "read-only". **Satisfier**: state in `## The work` (`core/cli.py` / `core/store.py`) that (a) `with store.persisted_facts(...)` starts after `root = config['root']` in `_selector_command` (with `writable=args.verb != 'coupling'`, or update `coupling.py:18`) and after the `roster` branch in `_store_command`, and (b) clarify `core/store.py` docstring lines 11-12 and 22 consistently with `cli.main` (no test results or store folder created; `facts.json` updated only when `.git/test-graph/` already exists).
5. **`Planned symbols` omits `Promises:` text and the new private helpers (`dev/plans/_template.md:55-63`).** The plan template requires each new public function or class to list its `Promises:` text and each new private helper (`_encode_fact`, `_decode_fact`, `_bytes_hash`, `_settings_digest`) to have one plain job line. **Satisfier**: add `Promises:` text for the 11 public entries and one-line rows for `_encode_fact`, `_decode_fact`, `_bytes_hash`, and `_settings_digest` in `### Planned symbols`.

**What I checked and found sound**:
- Extending `_READER_CONFIG_KEYS` with `'pythonpath'` (`languages/python/reader.py:400`) covers all remaining config keys read by `summarize` and `guard_declaration` across all 10 code readers (`languages/{python,matlab,java,julia,rust,fortran,c,cpp,javascript,r}/reader.py` and `languages/scan.py`).
- Keying `FactCache` by `_bytes_hash(raw)` rather than the Git listing blob ID preserves CRLF working-copy semantics (`tests/test_test_graph_port.py:2941-2993`), and escaping dicts containing literal `'__t'` keys avoids collisions with source identifiers.
- Reusing `store.find_store(root, create=False)`, `store.read_json`, `store._store_is_plain`, and `select.session_kernel().write_replacing` with link/dir checks in `before_replace` preserves existing read-only and symlink-refusal invariants (`tests/test_test_graph_port.py:322, 1460, 1820, 3016`).
- All five twin pairs (`dev/tools/_test_graph/{languages/__init__.py,core/store.py,core/select.py,core/cli.py}` and `dev/modules/test-graph.md`) are currently byte-identical to their `templates/modules/default-on/` counterparts (`templates/modules/default-on/_test_graph/{languages/__init__.py,core/store.py,core/select.py,core/cli.py}` and `templates/modules/default-on/test-graph.md`).

### Plan review disposition -- Antigravity -- 2026-12-11

Folded all 5 findings from Neon (`5d95fb08`):
1. Corrected `core/select.py` site names to `_select_guard_edits` and `_add_plugin_keys` in `## What exists` and `## The work`.
2. Added `raw is None` fast-paths, `reader.__name__` in `FactCache.entry_key`, foreign-code pruning, and LRU byte-cap trimming under `FACTS_LIMIT` in `FactCache.to_bytes`.
3. Gated `result_keys` (`core/select.py:2500-2508`) on `languages.test_hash(..., opaque=path in opaque)` before `languages.guard_declaration` so warm runs skip `reader.source_layout`.
4. Placed `with store.persisted_facts(...)` after `root = config['root']` in `_selector_command` (with `writable=args.verb != 'coupling'` preserving `core/coupling.py:18`) and after `roster` in `_store_command`, and aligned `core/store.py` docstring lines 11–12 and 22 with `cli.main`.
5. Added `Promises:` text for the 11 public symbols and rows for `_encode_fact`, `_decode_fact`, `_bytes_hash`, and `_settings_digest` in `### Planned symbols`. Status set to `ready-to-implement`.

## Implementation evidence -- Antigravity -- 2026-12-11

- **Implementation commit**: `ee9a39abf` (12 files: 5 template/dev twin pairs, `dev/.cairn/cairn-lock.yml`, `tests/test_test_graph_port.py`). Rule commit `3d466c7fc` (plain `pytest` only for temporary uncommitted checks) landed between plan and implementation at the Maintainer's direction.
- **Planted fault (one-time, plain `pytest` on uncommitted code)**: with `needles` left out of the `summarize` cache key, `pytest -B -q -rfsE tests/test_test_graph_port.py -k "changed_needles"` failed: `AssertionError: assert [] == ['tests/test_needle.py']`, `1 failed, 184 deselected in 7.64s`, exit 1. I restored the key from `templates/` and `diff -u` was empty across all 5 twin pairs.
- **Speed (Cairn, Mac, Python 3.13, scratch script `bench_step2_plan2.py`)**: cold to warm `status` `16.59s` to `6.99s`; `select HEAD` `13.43s` to `5.58s`; `certify` `16.90s` to `6.95s` (exit codes and output matched cold and warm). Plan 1 left `status` near `14.4s`, so the cache cuts about 7 s more.
- **LHM-sized tree (866 `.m` files, 243 tests, generated)**: cold `3.93s`, warm `3.28s`, `result_keys` and `select_tests` identical (0 diffs). The gain is small here because Plan 1 already removed the linking cost.
- **Size of `facts.json`**: Cairn `19,368,813` B (`18.47 MiB`, `2,936` entries; `summarize` rows are `15.83 MiB`, held once per `needles` variant, about 3 per file); reading and parsing it takes `0.115s`. LHM `4,564,631` B (`4.35 MiB`, `4,200` entries). This is above the roughly 10 MiB I expected and below the `32 MiB` cap; I kept it because parse time is small and `needles` must stay in the key.
- **Twin parity and lockfile**: `diff -u` empty across all 5 twin pairs; `install/verify_integrity.py --target .` exit 0 (`157` files match); `tests/check_cairn.py` exit 0. A `.parent.parent` finding in `languages/__init__.py` was fixed before commit.
- **Graph verification (after commit, once)**: `python -B dev/tools/test_graph.py run -n 2 --files tests/test_test_graph_port.py tests/test_test_graph_matlab_reader.py tests/test_test_graph_coupling.py` gave `226 passed in 831.15s`, `3 passed, 0 skipped, 0 failed`; `test_graph.py coverage f19d59257 HEAD` exit 0.
- **Not run**: Windows, native MATLAB/Java/Julia compilers, or the 33 other stale test files (release certification covers them).

## Code review -- GPT-6.2 Sol (Reviewer) -- 2026-12-11

The cache can change a command's answer when a stored reader result is corrupt, and cache setup or serialization can stop a command. Coverage also writes the cache despite its read-only promise.

**Foundations**

1. **What already exists?** The implementation reuses command-scoped reader analysis, the bounded JSON reader, the store path checks, and the session kernel's atomic replacement. Those helpers serve the relevant callers already.
2. **Is the arc complete?** The selector and store entry points attach the cache, the five shipped and self-hosted pairs match, and the permanent tests exercise the normal hit across ten readers. The fallback and coverage paths below still need work.
3. **Is there a simpler set of changes, including fewer tests?** Keep the single cache and the current reader wrappers. One integrity check for the saved entries can detect accidental changes across all reader result types, with an additional case in the existing parameterized fallback test.

**Findings**

1. **Readable JSON can contain a corrupt fact that changes the command.** `dev/tools/_test_graph/languages/__init__.py:270-329` checks the outer row and decodes its value. A valid JSON integer is accepted where a source summary must be a mapping. In a disposable copy of `ee9a39abf`, `coverage --current` returned 0 with the normal cache. Replacing just one saved summary value with `0` made it return 2 with `internal error: TypeError`. Deleting `facts.json` restored the exact exit code, stdout, and stderr. The `corrupt_json` case in `tests/test_test_graph_port.py` plants a syntax error, so it misses this failure. **Satisfier** — verify a checksum over the saved entries before using them and rebuild on mismatch. This detects accidental edits and valid-JSON corruption without maintaining a separate schema for each reader. Add one case that changes a saved value while leaving the checksum alone and checks the same selection and result keys as a run with no cache.
2. **Exceptions outside the atomic write can escape the optional cache.** At `dev/tools/_test_graph/core/store.py:902-934`, code digest calculation and JSON serialization sit outside the error handler. On the same fixture, injecting `PermissionError` during code digest calculation escaped `cli.main`. An unused cached row containing the JSON number `1e999` was read as a non-finite value and escaped as `ValueError` during a later cache rewrite after a source change. At `dev/tools/_test_graph/languages/__init__.py:384-395`, key calculation and encoding also have no fallback. **Satisfier** — treat cache setup or lookup errors as a miss, skip values that cannot be encoded, and handle expected serialization and publication failures together. Keep the command body and the uncached reader call outside those handlers so their own failures still surface. Exercise one setup failure and one write failure through a command and compare the result with the no-cache run.
3. **Coverage writes a file despite its no-graph-state promise.** `dev/rules/testing.md` and `dev/tools/_test_graph/core/coverage.py:3-7` describe coverage as read-only. The implementation follows the plan's coupling-only exclusion at `dev/tools/_test_graph/core/cli.py:133`. On the disposable fixture, a successful `coverage --current` created `facts.json` in an existing store. `lookup` reaches the same declaration report and uses the same writable scope. **Satisfier** — make both routes read any available facts without publishing them. Verify that a missing facts file stays absent and that an existing file keeps its bytes on a cache miss.

**planned symbols checked:** `FactCache`, `interpreter_version`, `graph_code_digest`, `attach_fact_cache`, `definition_digests`, `block_digests`, `file_digest`, `guard_declaration`, `test_hash`, `owner_hash`, `_encode_fact`, `_decode_fact`, `_bytes_hash`, `_settings_digest`, and `persisted_facts`. The changed `summarize` and the new public entry points carry `Promises:` blocks. The module and `FactCache` class blocks describe the cache methods' shared contract. The unplanned `_sort_encoded` centralizes the tagged encoder's sort key, and `_cached_call` centralizes lookup around the existing reader memo. The existing `source_fact` decorator handles hashable inputs and cannot supply disk fallback or frozen settings for these calls. A name search in `dev/tools` found the cache implementation and callers, and confirmed `store.read_json` and the session kernel's `write_replacing` as the reusable primitives. No new private name is called from outside its owner.

**Checks and limits.** I read the implementation at `ee9a39abf` and its recorded evidence. The permanent test diff adds cases and does not remove or loosen earlier assertions. The three failure probes and the coverage write observation used the committed code and a disposable repository with Python 3.13.13. I did not repeat the recorded 226-test batch, run a full graph, test other hosts, or remeasure speed. The recorded LHM-size evidence compares `result_keys` and `select_tests` with one cold and warm timing. It does not give separate `status`, `select HEAD`, and `certify` timings for that tree as the plan names.

## Response to code review — Codex — 2026-12-11

1. **Fixed in `2a8d0da69`.** The cache verifies a checksum over its entries before using them. The existing fallback test now changes a saved value without changing its checksum. The cache format changed because the checksum is required. The saved test results use the same format and keys.
2. **Fixed in the same commit.** Cache setup, decoding, encoding and publication can fail without stopping the command. A disposable fixture injected a permission error during setup and a serialization error during publication. Both selections matched the no-cache exit code and output. The reader call and command body stay outside the cache error handlers.
3. **Fixed in the same commit.** On a cache miss, coverage and lookup leave an existing file's bytes alone. Both also leave a missing file absent. A disposable CLI fixture checked both cases.

On macOS with Python 3.13.13, the three changed shipped copies match and installer verification passed for all 157 recorded files. The scoped graph coverage comparison exited 0. A full prose check found three existing control characters in the separate content-check plan. This change did not edit that plan.

## Implementation closeout — Codex — 2026-12-11

The committed Step 2 revision `2a8d0da69` passed `test_graph.py run -n 2 --files tests/test_test_graph_port.py tests/test_test_graph_matlab_reader.py tests/test_test_graph_coupling.py`. On Mac with Cairn Python 3.13.13, 227 tests passed in 842.36 seconds. All three graph files are green. The lockfile hash rows are checked by installer verification. No whole-suite or Windows run was made.

Cold and warm commands gave identical output and exit codes. Here are the measured seconds on Mac with Python 3.13.13. Each generated language tree had 623 source files and 243 test files. Its saved results were synthetic and neither native nor Python tests ran during these benchmarks.

| Tree | Status, cold to warm | Select, cold to warm | Certify, cold to warm | Cache size after status |
|---|---:|---:|---:|---:|
| Cairn at `2a8d0da69` | 17.36 to 7.70 | 15.90 to 5.68 | 18.49 to 7.72 | 18,768,133 bytes |
| Generated MATLAB | 2.06 to 1.74 | 2.61 to 2.38 | 2.09 to 1.77 | 1,327,062 bytes |
| Generated Python | 2.04 to 1.53 | 2.46 to 1.96 | 2.10 to 1.55 | 902,405 bytes |

Cairn selection compared `HEAD` and `HEAD^`. Each generated tree used `select HEAD` with one edited source file. Certify returned 1 with both cache states on all three trees. These runs measured command speed and output equality.

Remaining: 33 stale graph files outside the scoped run. Home: [release verification](../../release/RELEASE_PROCESS.md).

Remaining: the repo-wide prose check flagged three literal control characters in the [content-check plan](2026-12-11-content-check-names-the-gap.md) and one path citation in the [adopter environment plan](2026-12-11-adopter-environment-record.md). The Step 2 plan's own checks passed. Home: those Step 7 and Step 4 plans.

## Plan costs

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | gpt-6.2-sol | high | 6 | 365995.8 | none | unknown | none |
| closeout | gpt-6.2-sol | high | 6 | 367932.8 | none | unknown | none |
| revise-code | gpt-6.2-sol | high | 75 | 2685004.6 | 892.7 s | unknown | none |
| code-review | gpt-6.2-sol | high | 72 | 1513976 | 1281.4 s | unknown | none |
| implement | claude-sonnet-5-5-medium | medium | 8 | unknown | 858.6 s | unknown | none |
| implement | gemini-4-neon-high | medium | 12 | unknown | 858.6 s | unknown | none |
| implement | gemini-4-hydrogen-high | low | 59 | unknown | 858.6 s | unknown | none |
| plan-review | gemini-4-hydrogen-high | low | 9 | unknown | none | unknown | none |
| plan-review | gemini-4-neon-high | medium | 1 | unknown | none | unknown | none |
| plan-review | gemini-4-hydrogen-tiered-high | low | 33 | 1110066.9 | none | unknown | none |
| plan | gemini-4-hydrogen-high | low | 11 | unknown | none | unknown | none |
| dev&#47;proposals&#47;2026-12-11-claude-graph-link-speed.md&#58; proposal review | claude-opus-5-5 | high | 44 | 2659077.2 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-11-claude-graph-link-speed.md&#58; proposal | claude-opus-5-5 | high | 73 | 3902770.8 | none | unknown | none |
| code-review | gemini-4-hydrogen-high | low | 1 | 682555.5 | 1281.4 s | unknown | none |
| code-review | gemini-4-neon-high | medium | 8 | 2104179.45 | 1281.4 s | unknown | none |
| code-review | claude-sonnet-5-5-medium | medium | 13 | unknown | 1281.4 s | unknown | none |

Commits: 9 before the archive commit (changed the plan or name it).
