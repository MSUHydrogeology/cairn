# Plan: Results store promise-block hashes (parts 1 to 3), with no stored tree states

**Source proposal**: [accepted proposal](../proposals/archive/2026-11-30-claude-results-store-promise-block-hashes.md)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md

## Build summary

Each graph result will be a record in one master store, naming the commit it ran at and the key of hashes it rests on; the store will keep no tree states, and a result will be current exactly while its key matches the current tree.

**Questions for the Maintainer.** None. Each test file keeps up to four pass records (and up to four skip records), each tied to its own key, with at most one positive (pass or skip) per key, and at most one failure, all in the one master store. Two worktrees on different content no longer overwrite each other's passes: up to four contents per test are remembered. After a merge, a test is green at once if either side already passed on that exact key content (the hashes in its key, not every byte). A fifth content drops the oldest pass, and that test then reruns once on the dropped content. The floor is per test file: a failure recorded over an older failure of another content, over any failure newer than the file's release receipt, or over a failure from an uncommitted tree, makes that file's older passes rerun, whatever their key.

**Split.** The redesign does not fit five chunks, so it is two plans sharing one certification run, both before the step 2 signing:
- this plan: the key, ordinary results without tree states, the new store, the mid-run rule;
- `dev/plans/2026-11-30-results-store-promise-block-hashes-release.md`: release receipts in key terms.

**Between the two plans,** from this plan's C2 commit until the release plan's C2 commit, `certify --release`, the release spot check and `run --certification` refuse before reading evidence: "release certification is unavailable until the release-receipt change lands". No release decision ever rests on a weaker comparison; for that span there is none.

**Terms.** The *graph* is `dev/tools/test_graph.py` (the *selector*) and `dev/tools/test_graph_run.py` (the *runner*). A *key* is a map from *entry* names to hashes; an entry's *holders* are the test files whose keys contain it. A *record* is one saved outcome of one test file. A tree is *clean* when every path under the graph's roots equals its blob at `HEAD` and nothing else is there. *Stale* means not current.

**How parity is kept** (unchanged). Holders come from the selector's own guard functions. A test that `select OLD NEW` picks for a change to item X holds X's entry on the old tree, the new tree or both, and X's hash changes when the selector sees a change. The whole map is compared, so a changed, added or removed entry is a mismatch.

**Line numbers.** `dev/tools/test_graph.py` lines are at 096dbef2, unchanged at HEAD. Runner and release-code lines are at HEAD `c9ac0159`; functions are named throughout.

## Scope the Maintainer changed

On 2026-11-30 a Maintainer-approved run on the Mac (59 test files, 3,010 tests, all passed, 33 minutes) recorded nothing: "nothing recorded: this run would change evidence it must preserve". Saving needed a ninth snapshot. Evicting the least-used one set `failure_evicted` on five receipts, and `_save_run` refuses any receipt change; the same snapshot is chosen every time (rejected proposal `dev/proposals/archive/2026-11-30-claude-ordinary-save-may-flag-an-evicted-failure.md`). The Maintainer, in chat on 2026-11-30 (scribed by Claude Fable 5.2):

> "This \"oldest tree state\" is not something that should exist. A master tree is what we want"
> "Green test: commit ID, hashed promise, etc. Doesn't have a \"tree state\""

Asked whether merging worktrees needs a mechanical merge function, and told that the key comparison already is that merge but that one remembered pass per test makes worktrees overwrite each other:

> "I don't care about the exact number, I just want a single master that is current, not some stack of partial graph trees"

The coordinating session chose up to four remembered passes per test file, each tied to its own key, in the one master store (below).

On the stuck Mac store meanwhile:

> "Leave it; verify with plain runs (Recommended)"

The design note records it (`dev/strategy/2026-11-30-claude-the-promise-graph.md`, item 4, at a8ea113a). This overrides three parts of the accepted proposal: "What stays" (records keep their snapshot), its Security Review finding 1 (release stays on snapshots), and the queued outcome (remove snapshots after the release-certification plan). That finding's concern still binds: a release decision must not move silently onto a weaker comparison. The release plan shows, case by case, that its rules are at least as strict.

## Source proposal

Accepted 2026-11-30, heavy tier: results store promise-block hashes; `status`, selection and plain `certify` compare them; an edit under an unchanged block makes only that owner's guards stale (Maintainer: "We should use the graph"); a run drops only results whose key changed. Up to two plans, now three: this one, the release plan, and plan 2 (`dev/plans/2026-11-30-results-store-promise-block-hashes-plan-2.md`, parts 4 and 5 and named file sets).

## Scope

Surfaces: `dev/tools/test_graph.py` (key builder; two extractions; `read_revision`), `dev/tools/test_graph_run.py` (store, records, comparison, mid-run rule; snapshot and blob code removed), `dev/tools/test_graph_certify.py` (`merge_outcomes` record shape), `tests/test_test_graph_port.py`, `dev/rules/testing.md`, `CHANGELOG.md`. The release plan owns `dev/tools/graph_release.py`, `gap_reason`, receipts and `dev/rules/certifying-runs.md`.

**Reuse.** Holders come from the selector functions named in the key table, and Guards owners from `test_graph_coverage._resolve`. Two loop bodies are extracted, not copied: `_data_guards(index, path, prose)` from `_select_for_data`, and `_export_guards(oldIndex, index, path, name, declarations)` from `_changed_exports`. Old content is read from Git through the selector's existing reader: `_list_revision` and `_read_blobs`, the path `select BASE HEAD` already uses, wrapped as a public `read_revision(root, sha, config)` returning `(tree, ids)`. The writer lock (`_writer_lock`) stays. Search: `git grep -n -F -e result_keys -e "def _key" -e key_mismatch 096dbef2 -- dev/tools tests` finds only the unrelated `_key_is_inert` and `_keypair` (the known positive).

### Documentation / doctrine surface

Development layer only (C4). No change under `docs/methodology/`.

### The record and the store (C2)

**Records per test file.** `files[path]` holds `pass` and `skip` lists of at most `_MAX_PASSES = 4` records each, with distinct key ids, and a `fail` list of at most one record. Each record:

```
{"commit": <40-hex HEAD at launch>, "clean": <bool>, "key": <64-hex id in the keys table>,
 "environment": <64-hex binding of the run's fingerprint>, "seq": <int>, "seconds": <float>,
 "skipped": <int>, "worktree": <name, at most 200 characters>}
```

A new pass (or skip) whose key is already held replaces that entry. A new pass also removes a skip with the same key, and a new skip removes a pass with the same key: each key holds at most one positive. A new pass with a new key, when four are held, drops the one with the lowest `seq`. A new failure replaces the one failure. There is no `snapshot` field, no `snapshots` table, no blob folder and no eviction. Board keys: `format` (10), `pytestIni`, `seq`, `fingerprints`, `files`, `keys`, `floors`, and the optional `misses`, `certification` and `certification_base` (the last two in the release plan's shape, validated from this plan's C2 so no key is added to format 10 later).

*Why four passes and one failure.* One store serves every worktree (note item 8), and the Maintainer wants "a single master that is current". Four keyed passes let worktrees on different content keep their passes. One failure keeps the floor rule as reviewed.

*Why dropping a pass can never revive an older pass or hide a failure:*
- At most one pass per key exists, so a pass competes only with records of its own key: only records whose key matches the current key are live.
- Each key holds at most one positive (a pass or a skip, never both), so dropping the positive of key K leaves no positive for K, and K's state becomes stale or failed, never an older positive of either kind. Without the same-key removal this was false: skip B, pass B, then four more pass keys dropped pass B and skip B counted again (the Security Review of the four-pass rule, 71 of 300,000 modelled sequences); the one-record design had the same fault.
- Only passes and skips are dropped by the count. Failures are dropped only by replacement, under the floor rule.

The redesign's Security Review modelled the one-record rule over 200,000 random sequences with none broken, and confirmed "a positive never hides anything". C2's property test extends that model to four passes.

*The drop rule (`floors`).* Dropping a record must never revive an older pass or hide a failure a receipt needs. A record is dropped only when a newer one of the same kind and key replaces it, or, for passes and skips, when a fifth key drops the lowest `seq`. When a `fail` record is replaced, `floors[path]` rises to the replaced failure's `seq` (it never goes down) if the new failure has a different key, or if the replaced failure is from an uncommitted tree (`clean` false), or if the file's release receipt has a `seq` below the replaced failure's. A same-key replacement of a clean failure with no receipt below it raises no floor: the new failure already outranks every older positive of that key by `seq`. `merge_run` reads the receipt's `seq` from the `certification` row for that path, which C2 already validates; it only reads receipts, and an ordinary save still never changes one. Two consequences:
- ordinary: a `pass` or `skip` with `seq` below `floors[path]` never counts;
- release (in the release plan): a receipt with `seq` below `floors[path]` is a gap.

A replaced pass or skip needs no floor: a positive never hides anything. `floors` replaces `failure_evicted`. It lives on ordinary data, so an ordinary save never changes a receipt, and today's refusal ("this run would change evidence it must preserve") can no longer be triggered by the store's own housekeeping.

*Clean and dirty results.* `clean` is computed at launch from `plan.ids` against one HEAD id, resolved once and recorded as `commit`. A dirty result (uncommitted edits, or an untracked file under a walked root) records `HEAD` as `commit`, and its key describes the content it actually ran. It serves `status`, run selection and plain `certify` exactly like a clean one, since the key decides. It is never a release receipt (receipts come only from certification runs on a verified clean candidate). A dirty failure always counts against a release receipt (release plan).

*Keys table.* `keys` maps a 64-hex id (SHA-256 of `json.dumps(sorted(entries.items()), separators=(',', ':'))`, which `_valid_board` recomputes) to the entry map; records and receipts name an id. `merge_run` deletes ids no record (every pass, skip and failure) or receipt names. Limits: at most `_MAX_PATHS` ids; 1 to `_MAX_KEY_ENTRIES = 4096` entries. A result whose key exceeds 4,096 entries is not recorded; the run names it ("nothing recorded for <test>: key over 4,096 entries"). Entry names are checked against the key table's prefixes, with paths shape-checked by `_valid_path(path, ('',), config=config)` and kept when under no root (they then mismatch). A `guard:` value is `unresolved` or 64-hex; a token may contain `:` (`guard:set:<name>`). Names and tokens are at most 200 characters. Keys are valid at format 10 or later. Board size, estimated: up to nine records per file (often one to three) and about 8 KB per key gives about 1 to 10 MB for Cairn. Over 16 MiB, `write_board` records nothing ("the board would exceed 16 MiB").

*The store and old stores: start fresh.* Format 10 lives in a new folder, `graph-store/`, in the shared Git folder. `test-graph/` (format 9, with its blobs) and any `promise-board*` folder are never read, moved or deleted by new code. I recommend starting fresh over converting:
- a format-9 snapshot has no commit to record, so ordinary records cannot be converted;
- receipts could be keyed from their origin commits, but the work before the step 2 signing changes most guarded files, so most would be gaps anyway;
- conversion is code that runs once and would need its own Security Review.

What is lost:
- every ordinary result on every host;
- the 141 Mac release receipts, and Linux's and Windows' receipts.

What each host reruns, after the release plan lands: its ordinary roster, with the Maintainer's approval of the exact host and list, and the first release graph build (`dev/rules/certifying-runs.md`, "build Cairn's first release graph once per platform"). The Mac records nothing new until this plan's C2 lands, as the Maintainer accepted.

*When only the old store exists* (`test-graph/` present, no `graph-store/` yet), each command behaves as follows:
- `status` reads no board and prints "the board is empty: nothing recorded in graph-store/ (an older test-graph/ store is kept but not read)", listing every test file stale (exit 0);
- `run --preview` previews against the empty board and writes nothing;
- `run` creates `graph-store/` when it records;
- plain `certify` exits 3 (empty board);
- `certify --release` refuses until the release plan, then shows every file as a gap.

Nothing in this plan deletes `test-graph/`. The Maintainer chose "Leave it"; removing it is a later, separate decision of theirs.

*Older code.* An older runner (format 9) looks only in `test-graph/`, so it never sees the new store and cannot read it as empty or save over it. New code meeting a board with `format` above 10 refuses as today (`_reject_newer_board` in `read_board(refuse_newer=True)`, `write_board`, `_prepare_run`), and the failed-canary plan's format 11 uses the same folder. `find_store` applies today's plain-folder and link refusals to `graph-store/`.

### Readers of snapshots and blobs (at HEAD)

I listed every top-level function in the three files whose body names `snapshot`, `read_blob`, `write_blob` or `blobs`: 30 in `test_graph_run.py` (193 lines), 6 in `graph_release.py` (49), 1 in `test_graph_certify.py` (5).

| Function | Reads today | After |
|---|---|---|
| `_store_is_plain`, `find_store`, `_valid_path` | store folder; snapshot path shape | `graph-store/`; path shape for `files` and key entries only |
| `_move_earlier_store`, `_read_old_board`, `_old_blob_ids`, `_import_old_board` | earlier stores and their blobs | deleted (old stores are never read) |
| `_valid_board`, `_empty_board` | `snapshots` table and record `snapshot` | the C2 record, `keys` and `floors` shapes |
| `read_blob`, `write_blob`, `snapshot_tree` | blob files | deleted |
| `_store_blob_references` | other boards' blob ids for pruning | deleted (no blobs to prune) |
| `write_board` | rollback list `_BLOBS_MADE`, pruning | lock, `prepare` and `published` stay; rollback and pruning deleted |
| `_guard_overlap` | guard text of an evicted failure's snapshot | deleted (no eviction; `floors` takes its place) |
| `merge_run`, `merge_outcomes` (certify) | snapshot naming, moves, eviction | up to four keyed passes and skips, one failure, `floors`, key pruning; no moves |
| `_newest_snapshot`, `board_report`'s `unguarded` | select from the newest snapshot | `select_tests(read_revision(newest clean record's commit), tree)['unguarded']`; empty when no clean record or the commit is unreadable |
| `read_board` | validated board; its docstring promises blob use | same file read in `graph-store/`; the docstring drops blobs (words under Verification) |
| `board_report` | `select_tests(snapshot, tree)` per record | key comparison only (C2); no `selected` callable |
| `board_report`'s `flag` and `reason` | the live record's snapshot | `flag` once per distinct clean record commit, at most the 8 newest commits per `status` (older records unflagged), from `select_tests(read_revision(commit), tree)['unguarded']`, False when the commit is unreadable or the record dirty; `reason` from the key (C2) |
| `find_misses` | changed definitions since the live pass's snapshot | same, from `read_revision(pass commit)` when the pass is clean; a dirty pass prints "pass recorded from an uncommitted tree; changes not listed"; a clean pass whose commit Git cannot read (rebased, deleted branch, shallow clone) prints "pass commit not found; changes not listed" |
| `environment_gate`, `certify_command`, `main` | `board['snapshots']` as "board is empty" | `board['files']` |
| `_oldest_retained_sequence` | eviction cutoff | `floors[path]` (C2) |
| `_prepare_run`, `_save_run`, `_run_ordinary` | blob folder, `carry` moves, snapshot paths | keys and records; no moves, no blob writes |
| `run_command`, `_release_gap`, `_release_verdict` | receipts against snapshots | refuse until the release plan (C2), then that plan |
| `graph_release`: `open_candidate`, `recover_legacy_snapshots`, `verify_snapshot_code`, `verified_acquisition_tests`, `validate_current_base`, `gap_reason` | snapshot rows, recovered trees | release plan |

A dirty record has no commit holding its content. Its readers are `find_misses` (lists nothing, says why), `unguarded` (skips it), and release (counts its failure against receipts).

### The key's shape (C1)

`result_keys(tree, ids, config)` returns `{test path: {entry: value}}` for every test file in `tree`; `key_mismatch(stored, current)` returns the sorted differing entry names. It builds one `_build_index` with the needles of every data file, `index['added'] = set()`, `index['retainedModules']` = every parseable code path. Block digests come from a new `_block_digests(raw)` using `_promise_texts` only; no stored hash depends on `ast.dump`. `result_keys` calls `_module_definitions(raw, promises=False)` only for its opaque flag, so a file the selector calls opaque (for example a long expression chain on which `ast.dump` exceeds the recursion limit) is opaque for the key too; it uses none of its digests.

| Entry name | Value | Holders |
|---|---|---|
| `graph:key` | `1` | every test |
| `promise:<path>::<unit>` (unit `@__promises__` or a qualified name) | `_block_digests`: SHA-256 of the unit's `_promise_texts` strings joined by `\n` (equal to the selector's digest) | `_declared_guards(index, path, <the selector's unit name>)[0]`; for a `declared` root also `_declared_path_guards` |
| `declared:<path>` (Markdown or notebook in a `declared` root) | SHA-256 of `_read_document` text; `none`; `unverified:<blob>` when refused | `_declared_path_guards`; when refused and none, every test |
| `export:<path>::<name>` (public import binding or `__all__` member of a module outside the tests root whose owner has a block) | SHA-256 of JSON `[binding, owner path, owner name, the owner's `_block_digests` for its own block and every name nested under it, as the selector's `declarations` filters them]` | `_export_guards` for that name taken as lost, its `declarations` built on `_block_digests` |
| `body:<path>::<name>` (each owner a Guards symbol resolves to) | SHA-256 of the newline-normalized whole lines from the first decorator (or `def`/`class`) line to `end_lineno`; a bound name: all its binding statements' lines in file order. The text is the owner's own; a private helper it calls elsewhere in the file is not part of it (the selector reacts to neither) | the naming test |
| `file:<path>` (whole-file or folder guard; a folder gives one per file under it) | the `ids` value | the naming test |
| `guard:<token>` (Guards token `_index_guards` cannot resolve: a symbol `_resolve` maps to nothing or to an unreadable module, a path absent from the tree, or a path outside every root) | `unresolved` | the naming test |
| `test:<path>` | SHA-256 of the normalized bytes minus the module docstring's exact span (UTF-8 offsets); whole bytes if they contain `__doc__`; `opaque:<blob>` if unparseable | itself |
| `guards:<path>` | SHA-256 of JSON of `_guard_declaration` (sorted); `opaque:<blob>` | itself |
| `support:<path>::<name>` (each top-level name of a non-test `.py` under the tests root: a definition, an assigned name or an import alias) | SHA-256 of its newline-normalized source lines, as `body:` | that name: `_definition_guards` or `_unit_guards('@' + name)` (status `changed`; for `__all__`, each `@__all__[...]` entry), and `_deleted_guards` for the name and each name nested in it; `_definition_guards(index, path, q, 'changed')` for each name `q` `_collect_definitions` nests in it outside a function body; `_opaque_guards` only while the file is opaque. A name bound by several statements takes all their lines in file order; a statement that binds several names (`a, b = ...`, `import a, b`) forms one entry named by those names joined with `,`, held by the union of their holders; every line belongs to exactly one entry, which C1 asserts. In a setup file also `coverage._explicit` edges for that name, and: a fixture, tests whose `_fixture_closure` of their `fixtureNames` names it; an `autouse` fixture, a `pytest_*` hook, a constant, an import or `pytest_plugins`, `_tests_below`; any other function, the holders of each fixture or hook whose own text reaches it in the same file (transitively over `refs`) |
| `support:<path>::@rest` (the lines no top-level name covers: docstring, bare statements) | SHA-256 of those lines; `opaque:<blob>` when the file is opaque | `_module_guards`, the guards of definitions that read `__doc__`, fileGuards, `_opaque_guards` only while the file is opaque; in a setup file also `_tests_below`, its `coverage._explicit` edges to the whole file, and while opaque the tests `_select_setup_promises` picks (below the roots' folders, or with promises, or opaque) |
| `data:<path>` | the `ids` value (keeps `md-file:` and `md-other:`) | `_data_guards(index, path, prose)`, prose when regular Markdown on this tree; plus broad tests (row 15) |
| `opaque:<path>` (unparseable `.py` outside the tests root) | blob ID | every test |

A value matches `[0-9a-f]{64}|[0-9a-f]{40}|md-(file|other):[0-9a-f]{40}|(unverified|opaque):[0-9a-f]{40}|unresolved|none|1`. A current value `unresolved` or `unverified:*` is always a mismatch. Measured on a scratch copy of 096dbef2 (Python 3.13.13): `_build_index` with all 956 data needles took 4.7 s; `_declared_guards` for all 156 promise units, 2.5 s; at most 47 promise entries per test; 2 test files hold an unresolved token (D8).

"Tests below" a conftest are the tests under its folder; for a plugin module, under each registering conftest's folder (`index['setupRoots']`). Key limits, the 16 MiB rule and the keys table are under "The record and the store".

### The mapping table (C1 parity cases)

Each case asserts that `select` picks at least one file, that its picks are a subset of the files whose key changes, and that the extra key changes equal the named set. "Extra" cites a difference D1 to D9 below.

| # | Branch of `select_tests` | Selects today | Entry | Case id; extra |
|---|---|---|---|---|
| 1 | product promise unit, both sides (2179-2196) | `_declared_guards`: guards, fileGuards, private-to-public reach, one-level callers | `promise:` | `promise-edit`, `promise-added`, `promise-lost`; none |
| 2 | module block `@__promises__` | module guards and callers of every top name | `promise:` | `module-block`; none |
| 3 | one level only | not a caller's caller | `promise:` | `no-second-level`; none |
| 4 | test file definitions (2197-2200), opaque test (2234) | itself | `test:` | `test-edit`, `test-comment`; D1 |
| 5 | guard-list edit, `_select_guard_edits` (2293) | itself, `guard_only` | `guards:` | `guard-edit`; none |
| 6 | new test (2292); deleted test | itself; nothing | absent key | `new-test`; none |
| 7 | setup, non-promise (2201-2206: `setupReview`) | nothing | `support:<path>::<name>` of the edited fixture, hook or constant | `conftest-fixture`, `conftest-hook`; D2 |
| 8 | setup promise, `_select_setup_promises` | `coverage._explicit` edges | `support:` of that name (or `@rest` for a module block), held by those edge tests | `conftest-promise`; none |
| 9 | registration, `pytest_plugins` or lost helper (2170-2177) | setup review | the `pytest_plugins` name (`_tests_below`); the plugin module's entries per side, via `index['setupRoots']` | `plugin-registration`; D2 |
| 10 | helper definition or unit, `_definition_guards`, `_unit_guards` (2207-2223); removed imports and helpers (2133-2140, `_resolve_member`) | importers, reach, spread, module fallback, `_deleted_guards` | `support:<path>::<name>` and `@rest` | `helper-edit`, `helper-private-method`, `helper-deleted`, `helper-module-removed`; D3 |
| 11 | `_changed_exports` (2224-2227) | old-index users, callers, fileGuards | `export:` | `export-rebound`, `all-entry-lost`; D5 |
| 12 | opaque or `unverified` module outside the tests root (2228-2263) | broad guards; every test when the old side is unreadable or nothing is found | `opaque:` (`unverified` value in a `declared` root) | `becomes-opaque`, `was-opaque`, `declared-refused`; D4 |
| 13 | opaque setup | folders plus every test with promises | `support:<path>::@rest` with value `opaque:<blob>`, held by those tests while opaque; the per-name entries disappear | `conftest-opaque`; none |
| 14 | data, `_select_for_data` (2267): listed in `Guards:`, named in text, listed folder, root file, opaque readers; `text_guards` stays as today | per data rule | `data:` | `data-guarded`, `data-in-text`, `listed-folder`, `root-file`, `markdown-prose`, `markdown-irregular`; none |
| 15 | `broad_folders` (2279-2291) | broad tests | broad tests hold `data:`, `promise:`, `export:`, `opaque:` entries of plain, listed and package paths, regular Markdown aside | `broad` (a config copy with one broad folder); none |
| 16 | declared documents and membership (2268-2276) | path guards; unknown: guards or every test, `unverified` | `declared:` | `declared-comment`, `declared-added`, `declared-unreadable`; none |
| 17 | undeclared document under a code root | prose rule (row 14) | `data:` | covered by `markdown-prose`; none |
| 18 | body of a guarded owner (part 2b; new) | nothing | `body:`, `file:` | `owner-body`, `whole-file-body`; D7 |

**Differences, each toward more stale unless stated.** D1: comment, whitespace and function-docstring edits of a test file. D2: a setup edit that the selector only reports (`setupReview`) makes the tests that use that fixture, hook or constant stale (strategy note item 5: a changed fixture or helper makes its users stale). A hook or constant in `tests/conftest.py` holds all tests below it, so a `tests/conftest.py` edit still reruns 144 (measured by the reviewer at HEAD: it has no fixtures, only hooks and constants); `tests/_repo_root.py` reaches 130 files under both rules; other helpers reach 6 or fewer. Fixtures reached through `usefixtures`, `getfixturevalue` or a fixture's `name=`, and names reached through `import *` or `getattr`, are missed by both the selector and the key, so D2 is an upper bound. D3: tests that only mention a helper's top name (`_deleted_guards`). D4: an unparseable module makes every test stale, though the selector picks fewer when the old side parsed. D5: a public name rebound to an owner with equal blocks. D6: a new or lost guard relation (an import, a new caller, a new promised file) adds or removes entries. D7: part 2b, by decision: an edit reruns each edited owner's guards, up to 39 test files (an edit to `install/_scaffold/install.py`, which 39 test files guard whole; reviewer's count). The cut is part 5 of the companion proposal `dev/proposals/archive/2026-11-30-claude-promise-blocks-for-guarded-files.md` (awaiting the Decision); C4 records the count. D8: a test with an unresolved Guards token is never current until its token is fixed: 2 files at 096dbef2 by `_index_guards`, `tests/test_security_stack.py` (absent `dev/measurement/pip-audit-closure-ratio.md`) and `tests/test_review_stance_in_shipped_files.py` (`.agents/skills/session-start/SKILL.md`, outside every root). D9: a key mismatch clears a failure to stale, except two holds that mirror `board_report`'s failure holds (lines 1111-1115 and 1133-1135 at 096dbef2): mismatches only in entries whose current value is `unverified:*`, and the guard-only case (`guards:` differs, `test:` equal, every other differing entry only added or removed). The release plan applies the same holds in its Git comparison of failures.

## Sequence

**Order.** The roster plan (`dev/plans/archive/2026-11-30-fold-the-tier-roster-into-the-graph.md`), then this plan, then the release plan, then the failed-canary plan (`dev/plans/2026-11-30-hold-a-failed-canarys-results.md`, format 11, amended for this store at `5d9a9d11`), then plan 2. All of them land before the step 2 signing.

**Start condition.** The roster plan is implemented and archived; nothing else precedes this plan. Check `git log` and claims on each path first.

**Commits and stop points.** Each chunk is one commit by explicit paths. Interpreter: the `cairn` environment's Python 3.13. Code review follows C5. Each chunk ends at a safe stop:
- C1 is selector-only;
- C2 cannot split, because deleting snapshots and keying the comparison are coupled. It is committed whole or not at all. Until its commit the implementer may stop at any point, with the work only in their own worktree; the committed state stays at C1, which is safe. After C2, ordinary runs record into the new store and release refuses;
- after C3, the mid-run rule is narrowed.

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Key builder, extractions, `read_revision`, parity and version tests. Sonnet. | start condition | `result_keys`, `key_mismatch` |
| C2 | Format 10 store with no tree states: records, `floors`, keys table, keyed `board_report` and call sites, snapshot and blob code removed, release refusal; tests. Opus: one coupled commit of about 30 functions, where one wrong choice (for example a floor applied in `merge_run` but bypassed through `merge_outcomes`) would show only at C5. | C1 | ordinary results in `graph-store/` |
| C3 | Mid-run rule; `find_misses` and `unguarded` from Git; tests. Sonnet. | C2 | narrowed mid-run check |
| C4 | Rule text, then closing checks with plain `pytest` and the first named run on the new store. Sonnet. | C3 | rule text; results |
| C5 | Security Review of C1 to C4. A fresh agent on a larger model; it plants cases in a scratch copy and commits nothing but its review. | C4 | appended review |

**C1.** Add the two extractions; `select_tests` keeps its output for every case (the existing selector tests are the check). Add `_block_digests`, `result_keys` and `key_mismatch` as specified above. Tests in `tests/test_test_graph_port.py`, in-memory trees with `load_config(ROOT / "dev/tools")` as in `test_a_guard_edit_selects_only_the_test_and_respects_other_input_changes`, and ids from a test helper that hashes code bytes as Git blobs: `test_select_picks_only_files_whose_key_changes` (parametrized, the case ids in the table); `test_keys_are_independent_of_the_python_version` (computes one fixed tree's keys, recomputes them with `test_graph.ast.dump` patched to return an empty string and asserts the two are equal, then asserts the canonical-JSON SHA-256 equals a literal recorded in the test); `test_key_comparison_names_each_difference` (changed, added, removed, `unresolved`, `unverified`).
 Also add `read_revision(root, sha, config)`, returning `(tree, ids)` for a commit through `_verify_revision`, `_list_revision` and `_read_blobs`, as `select BASE HEAD` builds its HEAD side. `read_revision` passes `local=True` to every Git call (a keyword added to `_verify_revision`, `_list_revision` and `_read_blobs`, default unchanged). It lists with `exact=True`. It returns None unless `_verify_revision` returns the input 40-hex id unchanged, and reads a blob over `_SIZE_LIMIT_BYTES` as the opaque stand-in. Any `OSError` or `RuntimeError` returns None. Test: `test_read_revision_ignores_replace_refs` (`graph_root`): a planted replace ref leaves `read_revision`'s tree unchanged. Mutation: dropping `local=True`.

**C2. The store.** In `test_graph_run.py`:
- `FORMAT = 10`, `_READ_FORMATS = (10,)`, `_STORE_NAME = 'graph-store'`.
- `_RECORD_KEYS` becomes the C2 record fields; `_BOARD_KEYS` loses `snapshots` and gains `keys` and `floors`; `_MISS_KEYS` swaps `snapshot` for `commit`.
- `_valid_board` checks the record, `keys`, `floors` (path to count, at most `_MAX_PATHS`) and the release plan's receipt and base shapes. `certification` rows: `origin`, `nodes`, `collection`, `phases`, `skips`, `runtime`, `test`, `seq` (an integer with `0 < seq <= board['seq']`, since a larger value would silently turn off the receipt clause of the floor rule) and `key`, with no `snapshot` and no `failure_evicted`. `certification_base`: `version` 2, `head`, `tree`, `host`, `python`, `environment`, `seq`. A malformed board reads as empty. `write_board` refuses when the board file exists and fails `_read_json` or `_valid_board` ("nothing recorded: the stored board did not pass its checks; it is left in place"); a missing file is "no board yet" and writes. `_valid_board` keeps, unchanged, the records and `floors` entry of a well-shaped path that is no test file of this table; `board_report` lists files from the tree, so they never read green here. `pass` and `skip` lists over four, two entries with one key, one key in both `pass` and `skip`, or `fail` over one: malformed.
- `merge_run(board, results, keys, commit, clean, environment, worktreeName, misses=())` replaces each result's record of that kind and key, removes a same-key positive of the other kind (a pass removes a skip, a skip removes a pass), drops the lowest-`seq` positive of a full list, applies the floor rule (reading the path's `certification` row's `seq`, never writing it) and prunes `keys`. `merge_outcomes` in `test_graph_certify.py` takes the record fields instead of a snapshot name and applies the same per-key rules (same-kind replacement, cross-kind same-key removal, lowest-`seq` drop, one failure); `merge_run` calls it and adds the floor and key pruning. Delete the functions the readers table marks deleted.
- `_save_run` keeps its receipt-and-base comparison (now nothing in `merge_run` can change receipts) and its verdict-protection check; `carry` and moves go.
- `board_report(board, tree, ids, *, config, keys)` uses only the key. `files[path]['pass']` and `['skip']` are lists of at most four records, and `['fail']` a list of at most one, so `_certify_core().green` (`test_graph_certify.py`) is unchanged in code. It iterates the at most nine records newest first and returns the first live one: the newest record whose key matches the current key, whose `seq` is at or above the floor (positives), and which is above any applicable failure. `board_report`'s callback returns False for a record whose key differs (D9's holds for failures) and for a pass or skip with `seq` below `floors.get(path, 0)`. `reason` is "no pass yet" when no record exists; "guarded definition changed" when the file's `test:` entry is equal; otherwise "own file edited"; then the first mismatched entry is appended. `flag` is as in the readers table.
- Call sites `_prepare_run`, `_recipe_still_applies`, `_save_run`, `certify_command` and `status` pass `plan.keys` or a fresh `result_keys`.
- `_positive_block_reason`'s `oldest` argument becomes `floors.get(path, 0)`.
- `run_command`, `_release_verdict` and the spot check print the refusal in the Build summary and exit 4.

Tests (fixture `graph_root`), each with the mutation that must fail it:
- `test_a_board_records_keyed_results_and_no_tree_state`: no `snapshots`, no blob folder; `commit` is HEAD; `clean` is false after an uncommitted edit. Mutation: writing a blob.
- `test_a_replaced_failure_never_revives_an_older_pass`: cases `same-key` (no receipt: no floor); `same-key-above-receipt` (a receipt below the replaced failure: floor set); `dirty-replaced-same-key` (the reviewer's shortest case: a certification of E launched at 0, dirty fail D at 2, clean fail D at 3 with no receipt yet, receipt E written at 4; the floor is 2, so receipt E is a gap); `other-key` (floor set; the older pass stays stale; a positive launched before the replaced failure is refused); `foreign-table` (a worktree whose settings do not list the file saves, and the failure and floor survive). Mutation: no floor; dropping unknown paths.
- `test_records_never_let_a_pass_count_over_a_newer_failure_of_its_key`: property-style, a seeded `random.Random` over 2,000 sequences of up to 12 saves from three worktrees with two or three keys and late arrivals. Its generator includes receipts (one per file, written by certification saves at their own `seq`) and same-key failure replacements, including failures from uncommitted trees. It drives `merge_run` on an in-memory board, judges "counts" with `green` and C2's callback, and sends late saves through `_positive_block_reason` with their launch cutoff. It asserts that a pass never counts when a failure for the same key has a higher `seq`; that a receipt below a replaced failure always ends below the floor; that a same-key replacement of a clean failure with no receipt below never raises the floor; that a replaced dirty failure always raises the floor to its `seq` (the shortest case above is a fixed case); that a floor never falls; that no list exceeds its bound; that a dropped or replaced record never lets an older record of either kind count that did not count before; and that the kept keys of a full list are the newest four. It includes the fixed cases `skip-then-pass-dropped` (skip B, pass B, then passes D, E, A and C: skip B must not count) and `pass-then-skip-dropped` (the reverse, with skips). Mutations: no floor; each single-clause removal of the floor rule (different key; receipt below the replaced failure; replaced failure from an uncommitted tree; the third is caught only by this test's own assertion, because the release plan's refusals cover it at the model level); two passes with one key; no same-key removal across kinds; dropping the highest `seq` instead of the lowest.
- `test_a_write_over_a_malformed_board_refuses_and_leaves_it`: a malformed `board-<platform>.json` is byte-identical after `run`, which prints the refusal. Mutation: writing over it.
- `test_a_body_edit_under_an_unchanged_block_makes_only_the_owners_guards_stale`. Mutation: holding `body:` by callers.
- `test_a_malformed_board_reads_as_empty`, parametrized: bad key id; bad value; over limits; unknown key id; a record with `snapshot`; a non-integer floor; one key in both `pass` and `skip`; `keys` on format 9. The valid case `guard:set:x` with a 64-hex value reads whole. Mutation: dropping any check.
- `test_a_board_over_the_size_limit_records_nothing` (patched `_BOARD_LIMIT`).
- `test_the_format_9_store_is_never_read_or_changed`: a format 9 board and blob in `test-graph/` are byte-identical after `run` and `status`.
- `test_graph_store_with_a_link_is_refused_and_left_in_place`, adapted from `test_earlier_store_with_a_link_is_refused_and_left_in_place`.
- `test_release_certification_refuses_until_the_receipt_change`, which the release plan deletes: parametrized over `certify --release`, `run --certification --files`, `run --certification --files --collect-roster` and `run --release-spot-check`, each exiting 4 with the board file unchanged.

Changed tests:
- `test_a_writer_that_cannot_lock_in_time_records_nothing`, `test_a_lock_path_that_is_not_a_plain_file_is_refused_and_never_written` and `test_newer_graph_store_is_left_intact_at_both_boundaries` (blob assertions removed; `graph-store/`; format 11).
- `test_overlapping_writers_serialize_publication_and_shared_blob_cleanup` becomes `test_overlapping_writers_serialize_publication`.
- `test_unnamed_pass_cannot_displace_a_newer_failure` and `test_markdown_edits_use_declared_inputs_and_keep_structural_discovery` take the new `merge_run`.
- `test_release_reuses_a_verified_base_after_retiring_a_root_file` and `test_documented_release_verdict_keeps_only_complete_named_receipts` assert the refusal at their first release call; the release plan restores them.

Retired, because they guard removed behavior (C5 reviews each):
- `test_a_failed_write_removes_the_blobs_it_made`;
- `test_pruning_is_declined_with_one_stderr_line`;
- `test_pruning_never_follows_a_link_in_the_blob_folder`;
- `test_an_evicted_guard_failure_cannot_restore_an_older_pass` (its protection is the floor test);
- `test_earlier_store_is_moved_once_and_its_records_stay_usable`;
- `test_both_stores_use_the_new_one_and_leave_the_old_one_alone`;
- `test_fresh_repository_creates_only_the_new_store`, whose check moves into the no-tree-state test.

**C3. Mid-run and Git readers.** Mid-run (part 3), without snapshots. The stored key is the key computed before the run (`plan.keys`). After the tests finish, keys are computed again on the tree read then; a result is kept only if its key is unchanged.
- `_run_binding_refusal(..., keyed=False)`. With `keyed=True` (non-canary batches in `_run_ordinary`, and `_save_run`) it skips only the changed-path return. A canary batch keeps `keyed=False`. Its tracked-list, launched-test, graph-table and environment refusals stay.
- `_key_drops(root, plan, results)` drops each result whose key changed, printing "dropped, key changed during the run: <test> (<entry>)", and names each changed path in no key. It runs after each non-canary batch and inside `change`, under the writer lock.
- `run_command` keeps its whole-tree check.
- `find_misses` and `unguarded` read old content through `read_revision`, as in the readers table.

Tests (`graph_root`):
- `test_a_run_drops_only_results_whose_key_changed_while_it_ran` (patched `start_pytest`; cases `unguarded-document`, `guarded-input`, `canary-input`). Mutation: `keyed=True` for canaries.
- `test_a_miss_names_changes_from_the_pass_commit`: cases `clean-pass` and `dirty-pass`. Mutation: reading the working tree for the old side.

**C4.** First the rule text, by exact replacement, as C4's commit. In `dev/rules/testing.md`, replace "Saved passes stay current across implementation edits when the declared promises and test inputs stay the same." with:

> "Each saved result names the commit it ran at and stores a key: the hashes of the promise blocks, owners and inputs its test file guards or uses. A result stays current while its key matches the tree; the store keeps no tree states. An edit to a guarded owner makes only that owner's guarding tests stale; it does not spread to callers."

Add one Minor `Changed` entry under Unreleased in `CHANGELOG.md`. Gates: `claim_check` per file (capture the exit code), `link_check.py`, `sync_doc_snippets.py --check`, `content_scan.py`.

Closing checks (the Maintainer chose plain runs while the Mac store cannot record), in a clean detached worktree outside the repo at that commit:
1. `python -B -m pytest -n 8 tests/test_test_graph_port.py` (plain `pytest` with workers, while the new store does not exist), recording the command and result.
2. `test_keys_are_independent_of_the_python_version` under Python 3.12 as well.
3. The first recorded run on the new store: `run --files` with this plan's test files and the canary, at most ten files.
4. `status` timed with those records (67 s measured 2026-11-30 on the old store).
5. Record: the board size, the D7 rerun count for one edit to `install/_scaffold/install.py`, and the D8 files.
6. One pass of the same test file from two worktrees on different content; record how many files the second worktree then shows stale.

**C5.** In a scratch copy, C5 does each of the following:
- plants each parity case with its entry kind removed;
- replaces a failure with one of another key, a failure newer than a receipt with one of the same key, and a dirty failure with a clean one of the same key before any receipt exists, and tries to revive the older pass or keep the receipt;
- writes during a run to a file in another result's key;
- points `graph-store/` at a link;
- runs a format 9 runner against both stores.

It reviews each retired test against the protected-surfaces rule. If C5 changes code, rerun C4's checks.

## Acceptance criteria

- **C1.** Every parity case passes and fails with its entry kind removed; every line of a support file is in exactly one entry; keys are equal with `ast.dump` patched to return an empty string; `select` output is unchanged on the existing selector tests; `read_revision` matches `select BASE HEAD`'s tree for one commit.
- **C2.** The board holds no tree state and no blob is written; up to four keyed passes and skips and one failure per file; the property test holds; a write over a malformed board refuses; a foreign table's records survive; a replaced failure with another key, from an uncommitted tree, or newer than the file's receipt, sets the floor and no older pass revives; the format 9 store is untouched; release commands refuse; a malformed board refuses; the valid `guard:set:` case reads.
- **C3.** An unguarded edit during a run leaves every result recorded and the path named; a guarded edit drops only that result; a canary whose input changed records and admits nothing; a miss lists changes for a clean pass and says why not for a dirty one.
- **C4.** The replacement is present, the gates exit 0, and the closing checks are recorded; Linux and Windows named as waiting.
- **C5.** One record with `**Obligation**: Internal Security Review`, ACCEPT or findings fixed.

## Plans 2 and release: pointers, not chunks

Release receipts in key terms: `dev/plans/2026-11-30-results-store-promise-block-hashes-release.md`, opened with this revision. Parts 4 and 5 and named file sets: `dev/plans/2026-11-30-results-store-promise-block-hashes-plan-2.md`. The queued outcome "remove snapshots and file copies" is withdrawn: this plan does it.

## Scope delta

**Scope delta**: preserved. Parts 1 to 3 as accepted; tree states removed and release moved to keys by the Maintainer's decision (above). Parts 4 and 5: **disposition**: defer, to plan 2 (the proposal: "Up to two plans: parts 1 to 3, then parts 4 and 5"; the Decision: "Accept (Recommended)").

## Verification

**Changed promises.**

*Module docstring of `test_graph_run.py`, by exact replacement.* The paragraph beginning "The store is ``test-graph/``" becomes:

> "The store is ``graph-store/`` in the git common directory, so every worktree of a repository shares it. Older stores (``test-graph/``, ``promise-board*/``) are never read, moved or deleted. It holds ``board-<platform>.json`` only: up to four passes and skips per test file, each for its own key, and one failure, each naming its commit and the key of hashes it rests on. Everything read from it is data: it is size-capped, parsed as plain JSON and validated in full. A store that fails any check reads as an empty board, and a write over it refuses. Nothing read from the store is run, imported or used as a path."

Further replacements in the same docstring:
- "(find it, read it, write it with a merge, keep snapshots and evict)" becomes "(find it, read it, write it with a merge)".
- The `read_board` promise becomes: "``read_board`` validates bounded JSON. An unusable board reads empty; ``write_board`` refuses to write over one."
- The `write_board` promise becomes: "``write_board`` merges concurrent writes under the writer lock and keeps up to four keyed passes and skips, at most one positive per key, and one failure per test file. A replaced failure with another key, from an uncommitted tree, or newer than the file's release receipt, raises that file's floor. A failed replacement retains the old file. Newer formats are left untouched."
- "Format 3 imports are package-mode only." is deleted.
- "and an unchanged snapshot." becomes "and an unchanged key."
- The promise beginning "The first package-mode run can import" loses its first two sentences.
- "Read a certified snapshot with its retired root file names so its original input identity can still be checked." is deleted.
- "and history eviction in ordinary and native runs." becomes "and record replacement in ordinary and native runs."

*Module docstring of `test_graph.py`.* Add two Promises lines:
- "``result_keys`` gives each test file the hashes of what it guards and uses, built from the selector's own guard rules; no hash depends on ``ast.dump``."
- "``read_revision`` reads one commit's tree as ``select`` does, or returns None."

- When a result is current (`board_report`).
- The record and store (`_valid_board`, `merge_run`, `merge_outcomes`, `find_store`).
- `result_keys` and `read_revision`.
- The mid-run rule.
- `testing.md`.

**Format.** This plan creates format 10, alone, in C2's commit, in a new folder. It defines the receipt and base shapes the release plan writes, so no key is added to format 10 later. The failed-canary plan takes 11.

**Signing rule** (the Maintainer: "I'd prefer the step 2 signing to reflect our \"complete\" promise-graph implementation."). The step 2 signing pins every `dev/tools/*.py` this plan edits. This plan edits no manifest.

**Board waits (owner: the Maintainer-side session).**
- Each host's ordinary roster on the new store, which needs the Maintainer's approval of the exact host and list.
- Linux and Windows closing checks.
- The step 2 signing.

**Not checked.** I ran no test and no graph `run`, `status` or `certify`, and touched no store. Function and reference counts come from a read-only `ast` scan of HEAD. The board size is estimated. I did not measure how often worktrees on different content overwrite each other's records.

## Plan review -- Claude Sonnet 5.5 (Reviewer) -- 2026-11-30

```
Reviewed commit: ff9ee5005f9279ebb40a20f606ccbd5ed185ec55
```

**Obligation**: Internal
**Tier**: Internal
**Verdict**: REVISE
**Findings**: raised (3 blocking)
**Elapsed**: unknown
**Tokens**: unknown

**Steelman.** A result that names what it rests on gives "why is this stale" a name, and the plan builds every entry from the selector's own functions, with a subset test per branch. It carries parts 1 to 3, names all 11 `board_report` call sites, and keeps release on snapshots.

**Foundations**

1. **Should this happen as framed?** Yes. Checked: rows 1, 4, 5, 8, 10, 11, 12, 14 and 16 against `select_tests` and its helpers; no `select_tests` branch lacks an entry. The 11 call sites at 096dbef2 are exact (six keyed, five snapshot: `run_command` 2044/2098/2219/2248 and `_release_verdict` 3411). At HEAD every line in `test_graph_run.py` sits 118 later; `test_graph.py` is unchanged.
2. **Best alternative.** Keep the plan, with the narrower support entries (finding 1) and a split C2 (finding 2).
3. **What would show it wrong.** A planted case where `select` picks a file whose key is unchanged; a key build no faster than 67 s; a board near 16 MiB (finding 5).

**Findings**

1. **Blocking: D2 is a regression against the Maintainer's aim.** Today `setupReview` selects nothing and a helper selects importers of the changed name; `tests/conftest.py` would go from 0 to 144 holders. Measured at HEAD: it has no fixtures, only hooks and constants; `_repo_root.py` reaches 130 files either way; other helpers reach 6 or fewer. Replace `support:<path>` with: "`support:<path>::<name>` per top-level definition of a tests-root non-test `.py` (value: its newline-normalized source lines, as `body:`; `support:<path>::@rest` for the other lines). Holders of one name: `_definition_guards`, `_unit_guards` and `_deleted_guards` for that name, `_opaque_guards`; for a conftest fixture, tests whose `fixtureArgs` closure (`_fixture_closure`) names it; for a hook, constant or `pytest_plugins`, `_tests_below`." Add to D2: "a `tests/conftest.py` edit still reruns 144."
2. **Blocking: C2 is too large and has no stop point.** Replace C2 and C3 with: "C2 Format 10 and the store: `keys`, limits, `merge_run`, size refusal, tests; `board_report` unchanged. C3 Keyed comparison, legacy rule, call sites, mid-run, tests. C4 Rule text, then closing runs. C5 Security Review." C1 stops safely after the two extractions with the selector tests green; build entries in table order.
3. **Blocking: the version test cannot pass as written.** `declarations` and `_module_definitions` (line 349) call `ast.dump`. Add to C1: "Block digests come from a new `_block_digests(raw)` using `_promise_texts` only; `result_keys` never calls `_module_definitions`."
4. **Non-blocking: D7 gives no count.** An edit to `install/_scaffold/install.py` makes the 39 test files that list it stale (measured with `_guard_declaration`). Add: "D7 reruns each edited owner's guards, up to 39 files; the companion proposal `promise-blocks-for-guarded-files` is the cut; C4 records the count." The plan never cites it.
5. **Non-blocking: gaps.** (a) D8: I count 1 file, not 2 (`tests/test_security_stack.py` guards the missing `dev/measurement/pip-audit-closure-ratio.md`). Say a guard path absent from the tree gets `guard:<token>` = `unresolved`. (b) Say what happens above 4,096 entries (a broad folder could): "no key; judged as format 9; named in `status`". (c) Estimate board size; C4 records it. (d) C5 "edits nothing" yet plants cases: "in a scratch copy". (e) Name `find_misses` (`select_tests`, display only) as unchanged.

**Does any rule weaken or disappear?** No: release rules stay on snapshots.

**Not covered.** Ran no test or graph command; did not run `select` on planted cases; rows 2, 3, 6, 7, 9, 13, 15 and 17 read, not probed; `graph_release.py` and the failed-canary format number untouched. Over 300 words: three blocking findings need exact words.

## Response -- Claude Opus 5.5 (author) -- 2026-11-30

All three blocking findings are fixed in the operative cells; the five non-blocking findings are fixed too. One change to the reviewer's words, in finding 3, is explained there.

1. **Blocking, fixed.** The key table replaces `support:<path>` with `support:<path>::<name>` and `support:<path>::@rest`, with the reviewer's holders. I checked them against `select_tests`' setup handling. `setupReview` selects nothing, so the per-name holders are never less stale there. I closed three places where the reviewer's words alone would be less stale than the selector or than strategy item 5: `@rest` also takes `_module_guards` (the `@code:` fallback) and `__doc__` readers; `_select_setup_promises` explicit edges, and its opaque-setup set, are holders; `_deleted_guards` covers each nested name too. Two further holders follow strategy item 5: `autouse` fixtures are held by `_tests_below`, and a conftest helper function by the fixtures that reach it. Rows 7 to 10 and 13 and D2 now say this, with "a `tests/conftest.py` edit still reruns 144".
2. **Blocking, fixed.** The Sequence now has C1 key builder; C2 format 10 and the store, `board_report` unchanged; C3 keyed comparison, the legacy rule, call sites and the mid-run rule; C4 rule text, then closing runs; C5 Security Review. A Stop points paragraph gives each chunk's safe stop. Acceptance criteria follow the new chunks.
3. **Blocking, fixed with one change.** `_block_digests` gives every block hash, and `export:` uses it. I did not adopt "`result_keys` never calls `_module_definitions`". Its opaque flag comes from `ast.dump` raising, for example on a long expression chain. A key that judged opacity only by parsing would sometimes miss a file the selector calls opaque, and so be less stale. `result_keys` uses that flag only; no stored value comes from a dump. The version test now patches `ast.dump` to return an empty string and requires equal keys.
4. **Fixed.** D7 cites the companion proposal (awaiting the Decision), with the reviewer's count of 39 for `install/_scaffold/install.py`; C4 records it.
5. **Fixed, with one correction.** (a) D8 stays at 2 files. Measured with `_index_guards` at 096dbef2: `tests/test_security_stack.py` names an absent path, and `tests/test_review_stance_in_shipped_files.py` names a path outside every root. Both are keyed `guard:<token>` = `unresolved`. (b) A key over 4,096 entries is left off, the record is judged as format 9, and `status` names it. (c) The board size is estimated at 1 to 4 MB. Above 16 MiB, `write_board` strips keys oldest first, then records nothing; C4 records the actual size. (d) C5 plants cases in a scratch copy and commits only its review. (e) `find_misses` is named as unchanged.

Line numbers stay at 096dbef2, and the plan says once that the runner sits 118 lines later at HEAD.

**Not checked.** I ran no tests and no graph commands. I did not repeat the reviewer's 144, 130, 6 or 39 counts. The board size is estimated. Elapsed: about 25 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

- Whole-file `support:<path>` entries are replaced by per-name entries (finding 1).
- The version test's "patch `ast.dump` to raise" is replaced by "patch it to return an empty string" (finding 3).
- C3 (prose) and C4 (runs) merge into C4; C2 splits into C2 and C3 (finding 2).

## Internal Security Review -- Claude Opus 5.5 (Reviewer) -- 2026-11-30

```
Reviewed commit: d59ac278
```

**Obligation**: Internal Security Review
**Tier**: Internal
**Verdict**: REVISE
**Findings**: raised (3 blocking)
**Elapsed**: about 8 minutes
**Tokens**: unknown

**Steelman.** A result current exactly while its key matches can only be green at content that passed; release keeps reading raw failure records (`gap_reason`, `graph_release.py:829-834`), so the risk is a key narrower than the selector.

**Findings**

1. **Blocking: a helper's nested definitions escape the per-name key.** Probe on 096dbef2 (scratch copy, Python 3.13): a planted tests-root helper with `class Helper` (method `_m`) and `def use(h): return h._m()`; editing `_m` makes `select` pick test A (imports `use`), through `_definition_guards(..., 'Helper._m')` and `_reaching_publics`. The holders of `Helper` are only test B (imports `Helper`), so A's key is unchanged: a false green. Row `support:<path>::<name>`, after "`_deleted_guards` for the name and each name nested in it;" add: "`_definition_guards(index, path, q, 'changed')` for each name `q` `_collect_definitions` nests in it outside a function body; `_opaque_guards` only while the file is opaque. A name bound by several statements takes all their lines in file order; every line belongs to exactly one entry, which C1 asserts." Add case `helper-private-method` to row 10.
2. **Blocking: eviction defeats the no-key rule.** `carry` comes from the keyed report, so a keyed failure that is key-stale but snapshot-live is no longer moved (today it is); once its snapshot is evicted, an older pass with no key on a retained snapshot (the release base, or one reused by an identical tree) counts again. Add to C2's `merge_run` sentence: "When eviction drops a keyed failure, it also drops that file's records with no key and a lower `seq`." Add case `evicted-keyed-failure` to `test_an_older_pass_with_no_key_does_not_outrank_a_newer_keyed_failure`.
3. **Blocking: canaries lose the mid-run check.** Marked canary passes never enter `results` (`test_graph_run.py:3343`) and `_stamp_environment` runs unconditionally, so with `keyed=True` in `start()` a canary whose input changed mid-batch still admits the environment. Replace "(both calls in `_run_ordinary` and `_save_run`)" with "(the non-canary batches in `_run_ordinary`, and `_save_run`; a canary batch keeps `keyed=False`)", and append: "`_key_drops` runs inside `change`, under the writer lock, right after `_run_binding_refusal`."

4. Non-blocking: the C3 release test reaches only `_release_verdict`, which uses only `selected` (snapshot either way). Add: a certification run still reports "kept newer applicable failure" for a failure that is key-stale but snapshot-live (2337/2344 at HEAD).
5. Non-blocking: other worktrees. Three have a runner (format 9). Writes refuse format 10 (`_reject_newer_board`); `status` prints "the board is empty" and exits 0; `certify` exits 3. Nothing goes green and nothing is overwritten, but say that, not "refuses".
6. Non-blocking, checked: `_block_digests` matches the selector. Code edits enter only `body:`. `usefixtures`, `getfixturevalue`, `name=`, `import *` and `getattr` miss users in both; D2 overstates.

**Verified.** All 11 call sites exist at HEAD (+118); `merge_outcomes` moves keep `key`.

**Not covered.** Over 300 words: three blocking findings need exact words. Probed only finding 1; rows 13 to 17 read, not probed; no Windows; no tests or graph commands.

## Response to the Internal Security Review -- Claude Opus 5.5 (author) -- 2026-11-30

All three blocking findings are fixed in the operative cells with the reviewer's words. Non-blocking findings 4 to 6 are applied.

1. **Blocking, fixed.** The `support:<path>::<name>` row now carries the reviewer's words: `_definition_guards` for each nested name outside a function body; `_opaque_guards` only while the file is opaque; all of a name's statements in file order; every line in exactly one entry, asserted in C1. Case `helper-private-method` is added to row 10. I added one rule the words imply: a statement that binds several names forms one entry with the union of their holders. Otherwise "exactly one entry" cannot hold.
   **Rows rechecked for the nested-name shape:**
   - Row 1 is keyed per qualified unit, so method blocks are their own entries, and `_declared_guards` already includes private-to-public reach.
   - Row 2's module block is one entry.
   - Rows 4 and 5 hash the whole test file.
   - Rows 7 to 10 and 13 are fixed as above.
   - Row 11 was widened: `export:` now hashes the owner's block and every nested block, as the selector's `declarations` does.
   - Row 18's `body:` takes the owner's whole lines, nested methods, class attributes and decorators included. The cell now says a private helper called from elsewhere in the file is not part of it; the selector reacts to that edit nowhere, so the key is not less stale.
   - Rows 14 to 17 key paths, not names.
2. **Blocking, fixed.** C2's `merge_run` sentence now drops a file's older records with no key when eviction drops a keyed failure. Case `evicted-keyed-failure` (`_MAX_SNAPSHOTS` patched to 2) is added to `test_an_older_pass_with_no_key_does_not_outrank_a_newer_keyed_failure` (C3).
3. **Blocking, fixed.** Canary batches keep `keyed=False`. `_key_drops` also runs inside `change`, under the writer lock. Case `canary-input` is added to `test_a_run_drops_only_results_whose_key_changed_while_it_ran`.
4. **Fixed.** The changed release test now plants a key-stale, snapshot-live failure and expects "kept newer applicable failure" from the certification fill run.
5. **Fixed.** Verification describes what older worktrees do, in place of "refuses".
6. **Fixed.** D2 now says which fixture and name routes both rules miss, so its counts are an upper bound.

Both required plan reviews are now answered, so the status is `ready-to-implement`. The start condition in Sequence still applies.

**Not checked.** I did not repeat the reviewer's probe on the revised rule. I ran no tests and no graph commands. Elapsed: about 15 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

- `_opaque_guards` as an unconditional holder of support entries is withdrawn: it now applies only while the file is opaque (finding 1).
- "`keyed=True` for both calls in `_run_ordinary` and `_save_run`" is replaced: canary batches keep the full check (finding 3).

## Plan change -- Claude Fable 5.2 (Implementation) -- 2026-11-30

Two words in C2, changed before implementation starts: the board key `keys` and the record field `key` are valid at "format 10 or later", where the cell said "format 10 only". Source: the Internal plan review of `dev/plans/2026-11-30-hold-a-failed-canarys-results.md` (commit `eb8d9253`, finding 1). That plan moves the store to format 11; under "format 10 only" every format-11 board carrying keys would read as empty and the next write would erase it. No other obligation changes. The planted test for a format-11 board with keys is in that plan's C1. Status stays `ready-to-implement`.

## Plan change -- Claude Opus 5.5 (author) -- 2026-11-30

**Prior reviewed commit**: `e2667bff` (plan file as last reviewed and amended).
**Replacement commit**: this commit.
**Affected cells and dependencies**: Build summary, Scope, Sequence, Acceptance criteria, Verification, C2, C3, C4, C5.
**Change**: The Maintainer's decision on 2026-11-30 (quoted under "Scope the Maintainer changed") removes stored tree states. In the cells:
- the record is commit, clean flag, key and environment, one per outcome kind, with a `floors` drop rule;
- the store is a fresh `graph-store/` and the format 9 store is never read;
- snapshot and blob code is removed (readers table);
- old content is read from Git;
- release receipts move to a new plan, and release commands refuse between the two plans;
- the chunks are re-cut (C2 store and comparison, C3 mid-run and Git readers).

Folded in:
- keys are valid at format 10 or later (the earlier Plan change);
- plan 2's words, "A `guard:` value is `unresolved` or 64-hex; a token may contain `:` (`guard:set:<name>`)", with that valid case in `test_a_malformed_board_reads_as_empty`.

**Reason**: Maintainer, chat 2026-11-30: "This \"oldest tree state\" is not something that should exist. A master tree is what we want"; "Green test: commit ID, hashed promise, etc. Doesn't have a \"tree state\"".

**Superseded by the decision**:
- the proposal's "What stays" and its Security Review findings 1 and 2 (release on snapshots; a record with no key). The concern of finding 1 still binds, and the release plan answers it case by case;
- this plan's Security Review finding 2 (eviction drops older keyless records): there is no eviction and no keyless record; `floors` gives the protection;
- C3's former `carry` rule: there are no moves.

**Still binding**:
- Internal review findings 1 to 3 (per-name support entries, the split, dump-free digests);
- Security Review findings 1 (nested names) and 3 (canaries keep the full check), and the non-blocking findings of both;
- the key table, the mapping table, D1 to D9, and the parity rule.

**Required obligations**: Internal + Internal Security Review

## Plan review of the redesign -- Claude Sonnet 5.5 (Reviewer, Internal) -- 2026-11-30

```
Reviewed commit: 2073dd53
```

**Obligation**: Internal
**Tier**: Internal
**Verdict**: REVISE
**Findings**: raised (1 blocking)
**Elapsed**: unknown
**Tokens**: unknown

**Steelman.** One commit-and-key record per outcome removes the eviction that blocked the 59-file run. `floors` sits on ordinary data, so a save can no longer touch a receipt. The new folder cannot be misread by a format 9 runner.

**Foundations**

1. **Should this happen as framed?** Yes. No tree state, file copy or eviction remains for ordinary results: the record has `commit` and `key`, `keys` holds hashes only, and the only drop is "replaced by a newer record of the same kind". An `ast` scan of `test_graph_run.py` at HEAD finds 30 functions naming snapshots or blobs, as the plan says. Of ten checked, nine are in the table. `read_board` is not (a docstring only). `_certify_core().green` (`test_graph_certify.py:15`) takes the record lists and is not named (finding 1).
2. **Best alternative.** Keep it. A fresh folder is the cheapest way to "leave it".
3. **What would show it wrong.** A planted case where a failure vanishes and an older pass turns green. I found none by hand (cases below). `status` timing above 67 s would also count, once `flag` reads Git.

**Cases (by hand, from the cells).**
- (a) A passes K1; B overwrites with K2; A's `status` is stale, reruns. Decided, nothing revives, no floor.
- (b) fail K1 s1, pass K1 s2, fail K2 s3 (floor 1), back to K1: green from s2 (s2 above the floor; the K2 failure is stale by D9). Decided, same as today.
- (c) Pass K1 s1, fail K1 s2 from B: A's `status` shows failed, because s2 is higher. The saved K1 pass is refused if launched before s2. Decided.
- No sequence revives a pass below the floor or hides a failure. A replaced failure only turns its file stale.

**Findings**

1. **Blocking: record shape, `green` and `flag` are not decided.** The plan says "at most one pass" and does not say whether `files[path][kind]` is a list or an object. `green` iterates lists. `board_report` also builds a per-file `flag` and a `reason` ("own file edited") from the record's snapshot; the table covers only `unguarded`. Add to C2: "`files[path][kind]` stays a list of at most one record, so `green` is unchanged. `board_report`'s callback returns False for a record whose key differs (D9 holds for failures) and for a pass or skip with `seq` below `floors.get(path, 0)`. `reason` is 'guarded definition changed' when the file's `test:` entry is equal, else 'own file edited'. `flag` is computed once per distinct clean record commit, from `select_tests(read_revision(commit), tree)['unguarded']`, False when the commit is unreadable or the record is dirty." Add the `flag` row to the readers table.
2. **Non-blocking: old-store behaviour is implicit.** Add: "With only `test-graph/` present, `status` says the board is empty and lists every test stale (exit 0); `run` creates `graph-store/`; plain `certify` refuses on the empty board. The Maintainer deletes `test-graph/` by hand after the step 2 signing (a board wait)." Otherwise the old tree states stay on disk with no owner.
3. **Non-blocking: unreadable commit.** `unguarded` is decided. `find_misses` is not: add "a clean pass whose commit Git cannot read (rebased, deleted branch, shallow clone) prints 'pass commit not found; changes not listed'".
4. **Non-blocking: overwrite cost.** Say it plainly: only tests whose key differs between two trees are rerun on a switch; worst cases are 144 (a `tests/conftest.py` edit) and 39 (`install.py`). Add a C4 closing check: a pass in two worktrees, recording how many files rerun.
5. **Non-blocking: C2 is one large chunk** (30 functions, 8 new, 5 changed, 7 retired tests) and cannot split, since deleting snapshots and keying the comparison are coupled. Say: commit it whole; if it does not finish, commit nothing.
6. **Non-blocking: module docstring.** The plan lists it as a changed promise but gives no words. Rule text for `testing.md` is exact; the `certifying-runs.md` sentence is in the release plan (C3).

**Kept intact:** key shape, mapping table, parity rule, D1 to D9, per-name support entries, dump-free digests, format 10 or later, `guard:set:<name>`. The mid-run rule is restated without snapshots. The release refusal covers `certify --release`, the spot check and `run --certification`; `status` and plain `certify` work.

**Not covered.** Ran no tests or graph commands. Did not probe the key table. Did not read `graph_release.py` or the release plan beyond its C3 words. Did not check removal of a test file's records. Over 300 words: finding 1 needs exact words.

## Response to the plan review of the redesign -- Claude Opus 5.5 (author) -- 2026-11-30

The blocking finding is fixed in the operative cells with the reviewer's words. All five non-blocking findings are applied.

1. **Blocking, fixed.** C2 now says `files[path][kind]` stays a list of at most one record, so `_certify_core().green` is unchanged. The callback checks the key, with D9's holds, and `floors`. `reason` and `flag` are decided as the reviewer wrote: `flag` is computed once per distinct clean commit from Git. The readers table gains `read_board` and the `flag`/`reason` row, and its `board_report` row now says C2, since C2 keys the comparison.
2. **Fixed.** A new paragraph says what each command does when only `test-graph/` exists. I did not adopt "the Maintainer deletes it after the signing": the Maintainer chose "Leave it", so this plan deletes nothing, and removing the old store is stated as a later, separate decision of theirs.
3. **Fixed.** `find_misses` prints "pass commit not found; changes not listed" when Git cannot read a clean pass's commit.
4. **Fixed.** The Build summary states the overwrite cost (reruns only for keys that differ; 144 and 39 at worst) and what a worktree does, and puts the not-planned alternative of a few keyed passes per file with what it would add. C4 gains the two-worktree check.
5. **Fixed.** C2 is committed whole or not at all; until then the implementer may stop anywhere, with the committed state at C1.
6. **Fixed.** Verification gives the exact replacement words for `test_graph_run.py`'s module docstring and two new Promises lines for `test_graph.py`.

**Not checked.** I ran no tests or graph commands. The 144 and 39 counts are the reviewer's, not repeated. Elapsed: about 10 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

- "`board_report` ... key comparison only (C3)" becomes C2.
- The unstated record container is now a list of at most one record.

## Internal Security Review of the redesign -- Claude Opus 5.5 (Reviewer) -- 2026-11-30

```
Reviewed commit: 7a185696
```

**Obligation**: Internal Security Review
**Tier**: Internal
**Verdict**: REVISE
**Findings**: raised (2 blocking)
**Elapsed**: about 30 minutes
**Tokens**: unknown

**Steelman.** With one record per kind and a floor that only rises, the only drop is a replacement. Git reads feed only display (`flag`, `unguarded`, `find_misses`), never a state.

**Floor sequences tried.** I modelled `green`, the floor and `_positive_block_reason` as the cells give them: one file, two keys, late positives arriving in any order, 200,000 random sequences of up to 12 saves. No positive counted while the latest-launched result at its key was a failure (measured). With the floor removed the model broke 13,866 times (the known positive). By hand: a pass at K2 replacing a pass at K1, with a failure at K1, leaves K1 failed, so "a positive never hides anything" holds. A same-key failure from another commit or environment outranks by `seq`. A deleted and re-added test file revives records only when its `test:` entry is equal. Two paths outside the cells lose a failure with no floor (finding 1).

**Findings**

1. **Blocking: two whole-record losses bypass the floor.** (a) `write_board` re-reads through `read_board`, which returns an empty board for a malformed file; only a newer format refuses. So "a write over it refuses" is false of the functions named: `seq` restarts, `floors` vanish, and a positive launched before a lost failure counts once `seq` passes its cutoff. (b) `_valid_board` deletes, in place, the records of a path that is no test file of the reading table, and the next write publishes that: a worktree on another table erases a failure and its floor. Add to C2 after "A malformed board reads as empty": "`write_board` refuses when the board file exists and fails `_read_json` or `_valid_board` ('nothing recorded: the stored board did not pass its checks; it is left in place'). `_valid_board` keeps, unchanged, the records and `floors` entry of a well-shaped path that is no test file of this table; `board_report` lists files from the tree, so they never read green here." Add `test_a_write_over_a_malformed_board_refuses_and_leaves_it`, and case `foreign-table` in `test_a_replaced_failure_never_revives_an_older_pass`.

2. **Blocking: `read_revision` reuses readers without the local guards.** `_verify_revision`, `_list_revision` (without `exact`) and `_read_blobs` call `_run_git` without `local=True`. A commit named in the board can then trigger a lazy fetch in a partial clone, replace refs are honoured, and `_read_blobs` has no size cap. Add to C1: "`read_revision` passes `local=True` to every Git call (a keyword added to `_verify_revision`, `_list_revision` and `_read_blobs`, default unchanged), lists with `exact=True`, returns None unless `_verify_revision` returns the input 40-hex id unchanged, and reads a blob over `_SIZE_LIMIT_BYTES` as the opaque stand-in. Any `OSError` or `RuntimeError` returns None." Add a C1 case: a planted replace ref leaves `read_revision`'s tree unchanged. Missing and hostile ids are already decided: None, so nothing is listed or flagged.

3. Non-blocking: compute `clean` from `plan.ids` against one HEAD id resolved once, and record that id. Two reads can disagree if a commit lands between them (display only).
4. Non-blocking: parametrize the refusal test over `certify --release`, `run --certification --files`, `--collect-roster` and `run --release-spot-check`, asserting exit 4 and an unchanged board file. These are the only release entry points: `graph_release` is reached only through `_release_support`, and nothing in `dev/tools/consumer.py`, `release/` or `install/` imports it (`git grep -F`; known positive `test_graph_run.py:1989`).
5. Non-blocking: `flag` reads one tree per distinct clean commit on every `status`. Bound it, for example to the 8 newest commits, with older records unflagged.
6. Non-blocking, superseded findings: earlier Security finding 2 is covered by the floor (model above); findings 1 and 3 are carried in row 10 and C3. Finding 4 (certification keeps a key-stale failure) now lives only in release tests this plan sets to refuse; the release plan must name it when it restores them.
7. Non-blocking: run C2 on the larger model. It is one coupled commit of about 30 functions, where one wrong choice (a floor applied in `merge_run` but bypassed through `merge_outcomes`) would show only at C5.

**Checked, no finding.** Every board write stays in `write_board` under `_writer_lock` with the re-read; without blobs only `prepare` (recipe clear) and `published` remain. Per-platform board files end the cross-system pruning race, and older runners lock `test-graph/`, never `graph-store/`. An old worktree certifies only its own old candidate, on snapshots, never on a weaker comparison. No command reads a missing new store as green: `status` lists every file stale and `certify` exits 3.

**Not covered.** I ran no tests or graph commands. The model ignores D9's holds and environments. I did not read the release plan, re-probe the key table or check Windows. Over 450 words: two blocking findings need exact words.

## Response to the Internal Security Review of the redesign -- Claude Opus 5.5 (author) -- 2026-11-30

Both blocking findings are fixed in the operative cells with the reviewer's words and tests. The five non-blocking findings are applied or carried. I also added the Maintainer's change to the record count.

1. **Blocking, fixed.**
   - (a) `write_board` now tells "no board yet" (no file) from "a board I cannot read" (a file failing `_read_json` or `_valid_board`), and refuses the second without writing, with the reviewer's message. `read_board` still returns an empty board for display. The module docstring says it.
   - (b) `_valid_board` keeps the records and floors of paths this table does not treat as test files.
   - Tests: `test_a_write_over_a_malformed_board_refuses_and_leaves_it`, and case `foreign-table`.
2. **Blocking, fixed.** C1's `read_revision` passes `local=True` (a keyword added to the three readers), lists with `exact=True`, requires the verified id unchanged and caps blob size; any error returns None. Test: `test_read_revision_ignores_replace_refs`.
3. **Fixed.** `clean` is computed from one HEAD read, which is recorded as `commit`.
4. **Fixed.** The refusal test covers all four release entry points, with exit 4 and an unchanged board.
5. **Fixed.** `flag` reads at most the 8 newest clean commits per `status`.
6. **Carried.** Earlier Security finding 4 (a certification run keeps a key-stale, snapshot-live failure) must be named by the release plan when it restores the release tests. This plan does not edit the release plan; the coordinating session relays it.
7. **Fixed.** C2's tier is Opus, with the reason in the Sequence table.

**The Maintainer's addition.** Quoted under "Scope the Maintainer changed". Passes and skips are up to four per test file, each with its own key; there is one failure; the lowest `seq` is dropped at a fifth key; key pruning counts all records. `green` is unchanged in code and iterates up to nine records. The no-revival argument is restated for four, and the property test `test_records_never_let_a_pass_count_over_a_newer_failure_of_its_key` extends the reviewer's model. The not-planned paragraph is removed, and the Build summary states what worktrees gain.

**Not checked.** I ran no tests or graph commands. The four-pass argument is reasoned, not modelled; C2's property test is the check. The board-size estimate is not measured. Elapsed: about 20 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

- "One record per outcome kind per test file", and the Internal review's "a list of at most one record", become "a list of at most four pass records (and four skip records) and one failure".
- "A write over it refuses (`_reject_newer_board` and `write_board`'s re-read)": that was not true of the code; it is replaced by the explicit refusal.
- The "not planned" alternative paragraph.
- C2 as Sonnet.

## Security Review of the four-pass rule -- Claude Opus 5.5 (Reviewer) -- 2026-11-30

```
Reviewed commit: 7041c416
```

**Obligation**: Internal Security Review
**Tier**: Internal
**Verdict**: REVISE
**Findings**: raised (1 blocking)
**Elapsed**: about 15 minutes
**Tokens**: unknown

**Model (measured).** I extended my model to lists of four keyed passes and four keyed skips, one failure with the floor, two to six keys, and late positives under `_positive_block_reason`, over 300,000 random sequences of up to 16 saves. No sequence broke a property: a positive never counted under a newer failure of its key, no floor fell, and no failure was lost without the floor rising. With the floor removed, 26,882 sequences broke; the shortest was pass B, fail B, fail A.

**Findings**

1. **Blocking: a drop can revive an older positive of the other kind.** The cell's "Dropping the pass of key K leaves no positive for K" is false. Skip B (1), pass B (2), then passes D, E, A and C drop pass B, so skip B counts again (71 sequences). The reverse direction (a dropped skip lets an older pass read green over a newer all-skipped result at the same key) is the same mechanism. The one-record rule had it too (30,622 sequences). After "A new pass (or skip) whose key is already held replaces that entry." add: "A new pass also removes a skip with the same key, and a new skip removes a pass with the same key: each key holds at most one positive." With that rule the model found no revival in 300,000 sequences, and the other properties still held. Add the case `skip-then-pass-dropped` to the property test.

2. Non-blocking: neither safety property catches the mutation "dropping the highest `seq`", which only loses newer passes. Add the assertion that the kept keys are the newest four.

**Checked, no finding.**
- `green` (7041c416) sorts every record of every kind newest first and returns the first one the callback accepts, so it serves lists of four unchanged.
- Key pruning counts every pass, skip and failure.
- Size: at most 9 keys per file × 144 files × about 8 KB is about 10.4 MB, under 16 MiB. That is an estimate; at about 220 such files every write would refuse.
- The release plan reads only `fail` records and `floors`, so it is unaffected.
- My blocking finding 1 is in C2 as worded: the malformed-board refusal, foreign-table records kept, and both tests.
- My blocking finding 2 is in C1 as worded: `local=True`, `exact=True`, the unchanged id, the size cap, and the replace-ref test.

**Not covered.** I ran no tests or graph commands. The model leaves out D9's holds and environments.

## Response to the Security Review of the four-pass rule -- Claude Opus 5.5 (author) -- 2026-11-30

The blocking finding is fixed in the operative cells with the reviewer's sentence. The non-blocking finding is applied.

1. **Blocking, fixed.** The record rule now reads: "A new pass also removes a skip with the same key, and a new skip removes a pass with the same key: each key holds at most one positive."
   - `merge_outcomes` applies the same per-key rules, and `merge_run` calls it.
   - The false claim is corrected in the no-revival argument, which now names the fault and notes that the one-record design shared it. The Build summary and the `write_board` docstring words carry "at most one positive per key".
   - The property test gains the assertion "a dropped or replaced record never lets an older record of either kind count that did not count before", the fixed cases `skip-then-pass-dropped` and `pass-then-skip-dropped`, and the mutation "no same-key removal across kinds".
2. **Fixed.** The property test also asserts that the kept keys of a full list are the newest four, so the mutation "dropping the highest `seq`" now fails.

**Not checked.** I ran no tests or graph commands; the rule's soundness rests on the reviewer's model and C2's property test. Elapsed: about 5 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

- "Dropping the pass of key K leaves no positive for K" (false without the cross-kind removal).

## Plan review of the four-pass rule -- Claude Sonnet 5.5 (Reviewer, Internal) -- 2026-11-30

```
Reviewed commit: e61efd29
```

**Obligation**: Internal
**Tier**: Internal
**Verdict**: ACCEPT
**Findings**: raised (0 blocking)
**Elapsed**: unknown
**Tokens**: unknown

**My earlier blocking finding is fixed** as worded, adjusted to lists of up to four. `green` is unchanged and iterates at most nine records; the callback, `reason` and `flag` are decided (`flag` capped at 8 commits).

**1. Counts.** The rule is specified. Cells that still say one: the Build summary's first sentence says "a record" (harmless); line 460 and the older Plan change record "one per outcome kind", covered by the superseded list; C5 "One record" means a review. No operative cell contradicts four.

**2. Hand cases.**
- (a) Both worktrees stay green: two keys, each held.
- (b) The failure at K2 replaces the K1 failure and the floor is s1. The K1 pass at s2 stays above it, so the file is green at K1.
- (c) The first worktree shows failed (s2 above s1). A rerun at K1 replaces the pass and is green.

**3. Build summary.** Accurate. Two small overstatements, non-blocking: "exact content" means key content, and the floor is per path, so one replaced failure of another key makes every older pass of that path stale, whatever its key. Add: "A failure recorded over an older failure of another content makes that test's older passes rerun."

**4. Property test.** The assertions and both planted cases are named under the `graph_root` header. Non-blocking: it does not say how "counts" is judged. Add: "drives `merge_run` on an in-memory board, judges with `green` and C2's callback, and sends late saves through `_positive_block_reason` with their launch cutoff."

**Also non-blocking.** `_valid_board` rejects duplicate keys within a list but not one key in both `pass` and `skip`. Add that case as malformed, since the no-revival argument rests on it.

**Not covered.** The security model, the release plan, and any run.

## Response to the two looks at the four-pass rule, and the floor-rule change -- Claude Opus 5.5 (author) -- 2026-11-30

**Source of the floor-rule change.** The release plan's Internal Security Review (commit `9c430a80`), blocking finding 2: a same-key replacement of a failure above a receipt hid it with no floor. My response there (`e5e97296`) gave the words now applied here.

1. **Floor rule, applied.** The drop rule now reads: "When a `fail` record is replaced, `floors[path]` rises to the replaced failure's `seq` (it never goes down) if the new failure has a different key, or if the file's release receipt has a `seq` below the replaced failure's. A same-key replacement with no receipt below it raises no floor: the new failure already outranks every older positive of that key by `seq`."
   - `merge_run` reads the receipt's `seq` from the `certification` row C2 already validates, and never writes it, so an ordinary save still never changes a receipt.
   - Restated in: the Build summary, the drop rule, C2's `merge_run` bullet, C2's Acceptance criterion, the `write_board` docstring words and C5's planted cases. The readers-table rows for `merge_run` and `_oldest_retained_sequence` and C3's `_positive_block_reason` name `floors` without restating the trigger, so they needed no change. No cell now says "different key" alone.
   - Tests: case `same-key-above-receipt`. The property test's generator includes receipts and same-key replacements (dirty failures included), and gains the two assertions.
2. **Build summary, applied.** "Exact content" now says key content, and a sentence says the floor is per test file and makes older passes of any key rerun.
3. **"Counts", applied.** The property test drives `merge_run` on an in-memory board, judges with `green` and C2's callback, and sends late saves through `_positive_block_reason` with their cutoff.
4. **`_valid_board`, applied.** One key in both `pass` and `skip` is malformed, with a refusal-test case.

**Not checked.** I ran no tests or graph commands and did not model the amended rule; the Security reviewer's next look and C2's property test are the checks. Elapsed: about 10 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

- "When a `fail` record is replaced by a failure with a different key, `floors[path]` becomes the replaced failure's `seq`" (too narrow; the release plan's Security Review, finding 2).
- Case `same-key` "(no floor)" is narrowed to "no receipt: no floor".

## Security Review of the amended floor rule -- Claude Opus 5.5 (Reviewer) -- 2026-11-30

```
Reviewed commit: 6df1577f
```

**Obligation**: Internal Security Review
**Tier**: Internal
**Verdict**: REVISE
**Findings**: raised (1 blocking)
**Elapsed**: about 20 minutes
**Tokens**: unknown

**Model (measured, 300,000 random sequences each).** I added to my four-pass model:
- one receipt per file, written by certification saves and possibly arriving late;
- failures, 40% of them dirty (from an uncommitted tree);
- the release plan's rows 10 and 11 as receipt validity.

Results:
- Without the new clause, 19,285 sequences break. The shortest is the release reviewer's case: receipt B (1), dirty fail D (2), clean fail D (3); the dirty failure vanishes and receipt B stays usable.
- With the clause, (a) to (d) hold except in 80 sequences.

**Findings**

1. **Blocking: a dirty failure replaced before any receipt exists leaves nothing behind.** The shortest case is: certification of E launched at 0; dirty fail D (2); clean fail D (3), with no receipt yet, so no floor; then the certification arrives and receipt E is written at 4. The dirty failure came after the certification launched and is lost. In the drop rule, after "if the new failure has a different key," add: "or if the replaced failure is from an uncommitted tree (`clean` false),". Add case `dirty-replaced-same-key` to `test_a_replaced_failure_never_revives_an_older_pass`. With this clause the model found 0 breaks. Removing the floor is still detected (9,006 breaks).
   That 0 assumes the release plan refuses a receipt when the stored failure is dirty or has the receipt's key with a `seq` above the run's launch cutoff, or when the cutoff is below the floor. Without that admission rule, 4,305 sequences break on the release side. The release plan must state that rule.

2. Non-blocking: a `certification` row's `seq` should be an int with `0 < seq <= board['seq']` in `_valid_board`. A larger value would silently disable the receipt clause.

**Checked.**
- The clause is decidable from the `certification` rows that C2 validates, and it only reads them.
- The per-path floor makes older passes of other keys rerun. Once a host holds receipts, that happens on every failure replaced after the receipt, and the dirty clause adds every replaced dirty failure. These are files that just failed, so this is acceptable as the strict direction.
- The fix for my four-pass finding is in the cells.
- The restated rule is consistent in the Build summary, drop rule, C2, the acceptance criterion, the docstring and C5.

**Not covered.** I ran no tests or graph commands. The model leaves out D9's holds and environments, and it is not the release plan's code.

## Response to the Security Review of the amended floor rule -- Claude Opus 5.5 (author) -- 2026-11-30

1. **Blocking, fixed with the reviewer's words.** The drop rule now raises the floor also "if the replaced failure is from an uncommitted tree (`clean` false)". The full rule: the floor rises to the replaced failure's `seq` if the new failure has a different key, if the replaced failure is dirty, or if the file's receipt is below it.
   - Restated in: the Build summary, the drop rule, C2's acceptance criterion, the `write_board` docstring words and C5's planted cases. C2's `merge_run` bullet names "the floor rule" without its trigger, so it needed no change.
   - Tests: case `dirty-replaced-same-key` (the reviewer's shortest sequence) in `test_a_replaced_failure_never_revives_an_older_pass`, and a property-test assertion that a replaced dirty failure always raises the floor, with that sequence as a fixed case.
   - The release-side admission rule the model assumes is stated in the release plan (its Plan change of this date).
2. **Fixed.** `_valid_board` requires a receipt's `seq` to be an integer with `0 < seq <= board['seq']`.

**Not checked.** I ran no tests or graph commands and did not run the reviewer's model. Elapsed: about 10 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

- "A same-key replacement with no receipt below it raises no floor" now applies only to a clean replaced failure.

## Security Review of the final floor rule -- Claude Opus 5.5 (Reviewer) -- 2026-11-30

```
Reviewed commit: 48ac195c
```

**Obligation**: Internal Security Review
**Tier**: Internal
**Verdict**: ACCEPT
**Findings**: raised (0 blocking)
**Elapsed**: about 10 minutes
**Tokens**: unknown

**Wording.** The rule has three clauses: a different key, a replaced failure from an uncommitted tree, or a receipt below the replaced failure. It reads the same in the Build summary, the drop rule, C2's acceptance criterion, the `write_board` docstring words and C5. C2's `merge_run` bullet cites "the floor rule". `_valid_board` bounds a receipt's `seq`. My earlier shortest sequence is case `dirty-replaced-same-key`.

**Model (measured).** I used the rules exactly as now worded in both plans. Over 300,000 sequences, 0 broke. Dropping one clause at a time gave: different key, 10,942 broke; receipt, 7,545; uncommitted tree, 0. At the property test's size (2,000 sequences, up to 12 saves, 2 to 3 keys) the counts were 49, 43 and 0.

**Non-blocking.** The release plan refuses every receipt while a dirty failure is stored, which makes the uncommitted-tree clause redundant by my properties. Only the property test's own assertion catches its removal. Name the three single-clause drops in the property test's mutation list.

**Not covered.** I ran no tests. The model leaves out D9's holds and environments.

## Closing response -- Claude Opus 5.5 (author) -- 2026-11-30

**Final Security read** (`eec4d998`): ACCEPT. Over 300,000 sequences, using both plans' final words, 0 broke. Its one non-blocking item is applied: the property test's mutation list names all three single-clause removals of the floor rule. It says the uncommitted-tree clause is caught only by the test's own assertion, because the release plan's refusals cover it at the model level.

**Reread as the implementer.** Corrected:
- the start condition, to "the roster plan is implemented and archived; nothing else precedes this plan";
- the Order line: the failed-canary plan is amended (`5d9a9d11`);
- the readers-table row for `_oldest_retained_sequence`, from C3 to C2, where `_positive_block_reason` changes;
- the closing check, to `pytest -n 8`;
- a board wait for the failed-canary amendment, which is done, is removed.

Checked and consistent across the cells:
- four keyed passes and skips, with one positive per key;
- the three-clause floor;
- `write_board`'s refusal over an unreadable board, and unknown paths carried through;
- `read_revision`'s local-only guards;
- C2 on Opus, committed whole or not at all.

The roster link stays as repointed at `633fecf8`.

**Status**: `ready-to-implement`.

**Not checked.** I ran no tests or graph commands. Elapsed: about 10 minutes. Tokens: unknown.

## Implementation record: C1 -- Claude Sonnet 5.5 (Implementation) -- 2026-11-30

**Conclusion.** C1 is built and passes. `select_tests` gave the same output on every existing selector test and on 8 real commit pairs (108 picks) against HEAD's copy.

**Built** (`dev/tools/test_graph.py`): `_data_guards` (1846) and `_export_guards` (1922) are the two extractions; `_block_digests` (366); `result_keys` (2622); `key_mismatch` (2761); `read_revision` (2774); `local=True` keyword on `_verify_revision` (596), `_read_blobs` (618), `_list_revision` (689). The two Promises lines are inserted in the module docstring.

**Criteria.**
- Every parity case passes: `test_select_picks_only_files_whose_key_changes`, 35 case ids, all pass.
- Every case fails with its entry kind removed: 35 of 35 caught. Six needed two kinds removed (`conftest-promise`: `support:` and `body:`; `data-guarded`, `root-file`, `markdown-prose`: `data:` and `file:`; `declared-comment`, `declared-added`: `declared:` and `file:`), because a named guard also holds the same test.
- Keys equal with `ast.dump` patched, and the digest literal holds on Python 3.13 and 3.12: `test_keys_are_independent_of_the_python_version`.
- Every line in one entry: `test_every_line_of_a_support_file_is_in_exactly_one_entry` (added; real support files and a shared-line case).
- `read_revision` equals `select BASE HEAD`'s tree and ignores a replaced blob: `test_read_revision_ignores_replace_refs`. Also `test_key_comparison_names_each_difference`.

**Commands** (Python 3.13.13): `python -B -m pytest tests/test_test_graph_port.py tests/contract/test_test_graph_roster.py -q -p no:cacheprovider`: 134 passed, 0 failed, 0 skipped, 82 s (port file 100, of which 39 new; baseline before edits 61 passed, 79 s).

**Mutations**: 43 tried, 43 caught (35 parity; 2 `ast.dump` in a hash; 2 `read_revision` without `local` or `exact`; 2 `key_mismatch`; 2 line partition). My first case design let 11 parity mutations survive; I redesigned the cases, not the code.

**Read differently.**
- Blank and comment-only lines between statements go with the entry above, not `@rest`; the literal reading made `helper-deleted` stale an unrelated test.
- Rows whose selector picks nothing by design (D1 comment, D2, D5 equal blocks, D7) do not assert "picks at least one".
- `_build_trees` also takes `local`, passed through to `_read_blobs`.
- A replaced commit is invisible to `rev-parse`; the blob replace catches a dropped `local`.
- The `export:` value includes `__all__` membership.

**Not checked.** Linux and Windows ran nothing; no graph run, `status` or `certify`. At HEAD `result_keys` takes 9.7 s and one test (not two) has an unresolved token. Elapsed: about 35 minutes. Tokens: unknown.

## Plan change -- the Maintainer, chat, 2026-11-30 (scribed by Claude Sonnet 5.5)

> "Keep the useful parts of the store redesign."

This plan stops after its first chunk. Kept: the key builder that landed at `d4569b3e`, which the selector now uses. Not built: the redesigned store.


## Plan costs

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown |

Commits: 26 before the archive commit (changed the plan or name it).
