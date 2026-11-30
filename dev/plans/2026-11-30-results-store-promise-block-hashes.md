# Plan: Results store promise-block hashes (parts 1 to 3)

**Source proposal**: [accepted proposal](../proposals/archive/2026-11-30-claude-results-store-promise-block-hashes.md)
**Status**: ready-to-implement
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md

## Build summary

Each new graph result will store a key, the hashes of what its test file guards and uses, and `status`, run selection and plain `certify` will call a result current exactly while its key matches the current tree.

Terms. A *key* is a map from *entry* names to hashes. An entry's *holders* are the test files whose keys contain it. *Stale* means not current. The *snapshot comparison* is today's rule: `select_tests(record snapshot, current tree)` (`dev/tools/test_graph.py`). This plan delivers parts 1 to 3: the key, "current means the key matches" with the body-edit rule (part 2b), and the mid-run rule. It writes store format 10. Release decisions stay on the snapshot comparison. Plan 2 (parts 4 and 5) is a pointer below.

**How parity is kept.** Holders are computed on one tree by calling the selector's own guard functions for each entry. A test that `select OLD NEW` picks for a change to item X holds X's entry on the old tree, the new tree, or both, and X's hash changes when the selector sees a change. The whole map is compared, so a changed value, an added entry and a removed entry are each a mismatch. The mapping table names, per branch, the function and the planted case.

No question for the Maintainer: I found no branch a per-test key cannot carry. Every difference below errs toward more stale, except the failure rule (difference D9), which mirrors today's holds. Test helpers and setup files are keyed per top-level name, each entry also held by the guards of every name nested in it, so a single edit reruns only the tests that use that name or something under it.

**Line numbers.** Every line number in this plan is at 096dbef2. At HEAD, lines in `dev/tools/test_graph_run.py` sit 118 later (lock plan commits 7c41bcc5 and 156abfed); `dev/tools/test_graph.py` is unchanged.

## Source proposal

Accepted 2026-11-30, heavy tier: results store promise-block hashes; `status`, selection and plain `certify` compare them; an edit under an unchanged block makes only that owner's guards stale (Maintainer: "We should use the graph"); a run drops only results whose key changed; release decisions unchanged. Up to two plans.

## Scope

Surfaces: `dev/tools/test_graph.py` (key builder; two extractions), `dev/tools/test_graph_run.py` (format 10, keyed `board_report`, mid-run rule), `tests/test_test_graph_port.py`, `dev/rules/testing.md`, `dev/rules/certifying-runs.md`, `CHANGELOG.md`. Unchanged: `dev/tools/test_graph_certify.py`, `dev/tools/graph_release.py`, `dev/tools/test_graph_coverage.py` (read, not edited), what `select` prints, release receipts.

**Reuse.** Holders come from existing selector functions (named in the table) and `test_graph_coverage._resolve` for Guards owners. Two loop bodies are extracted, not copied: `_data_guards(index, path, prose)` from `_select_for_data`, and `_export_guards(oldIndex, index, path, name, declarations)` from `_changed_exports`. Search: `git grep -n -F -e result_keys -e "def _key" -e key_mismatch 096dbef2 -- dev/tools tests` finds only unrelated `_key_is_inert` and `_keypair` (the known positive), so no key builder exists.

### Documentation / doctrine surface

Descriptive and development layers only (C4). No change under `docs/methodology/`.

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

"Tests below" a conftest are the tests under its folder; for a plugin module, under each registering conftest's folder (`index['setupRoots']`). A key over 4,096 entries is not stored: the record has no key, is judged as format 9, and `status` names it. Board size, estimated, not measured: about 70 entries a test at about 110 bytes is about 8 KB a key; with one to three live records per Cairn test file, about 1 to 4 MB. If a serialized board exceeds 16 MiB, `write_board` removes `key` from records in ascending `seq` (deleting keys left unreferenced) until it fits, which only makes results more stale; if it still does not fit it records nothing. C4 records the actual size.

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

**Differences, each toward more stale unless stated.** D1: comment, whitespace and function-docstring edits of a test file. D2: a setup edit that the selector only reports (`setupReview`) makes the tests that use that fixture, hook or constant stale (strategy note item 5: a changed fixture or helper makes its users stale). A hook or constant in `tests/conftest.py` holds all tests below it, so a `tests/conftest.py` edit still reruns 144 (measured by the reviewer at HEAD: it has no fixtures, only hooks and constants); `tests/_repo_root.py` reaches 130 files under both rules; other helpers reach 6 or fewer. Fixtures reached through `usefixtures`, `getfixturevalue` or a fixture's `name=`, and names reached through `import *` or `getattr`, are missed by both the selector and the key, so D2 is an upper bound. D3: tests that only mention a helper's top name (`_deleted_guards`). D4: an unparseable module makes every test stale, though the selector picks fewer when the old side parsed. D5: a public name rebound to an owner with equal blocks. D6: a new or lost guard relation (an import, a new caller, a new promised file) adds or removes entries. D7: part 2b, by decision: an edit reruns each edited owner's guards, up to 39 test files (an edit to `install/_scaffold/install.py`, which 39 test files guard whole; reviewer's count). The cut is part 5 of the companion proposal `dev/proposals/archive/2026-11-30-claude-promise-blocks-for-guarded-files.md` (awaiting the Decision); C4 records the count. D8: a test with an unresolved Guards token is never current until its token is fixed: 2 files at 096dbef2 by `_index_guards`, `tests/test_security_stack.py` (absent `dev/measurement/pip-audit-closure-ratio.md`) and `tests/test_review_stance_in_shipped_files.py` (`.agents/skills/session-start/SKILL.md`, outside every root). D9: a key mismatch clears a failure to stale, except two holds that mirror lines 1111-1115 and 1133-1135: mismatches only in entries whose current value is `unverified:*`, and the guard-only case (`guards:` differs, `test:` equal, every other differing entry only added or removed). Release keeps today's holds.

## Sequence

**Start condition.** C1 begins after `dev/plans/archive/2026-11-30-bring-modflow-tools-graph-features-into-cairn.md` and `dev/plans/2026-11-30-fold-the-tier-roster-into-the-graph.md` are implemented (accepted Delivery), with `git log` and claims checked first. Each chunk is one commit by explicit paths. Interpreter: the `cairn` environment's Python 3.13. Code review follows C5.

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Key builder, extractions, parity and version tests. Sonnet. | start condition | `result_keys`, `key_mismatch` |
| C2 | Format 10 and the store; `board_report` unchanged. Sonnet. | C1 | keys stored with results |
| C3 | Keyed comparison, legacy rule, call sites, mid-run rule, tests. Sonnet. | C2 | keyed `status` and runs |
| C4 | Rule text by exact replacement (prose gates only), then closing runs and timing. Sonnet. | C3 | rule text; recorded results |
| C5 | Security Review of C1 to C4. A fresh agent on a larger model; it plants cases in a scratch copy and commits nothing but its review. | C4 | appended review |

**Stop points.** C1 stops safely after the two extractions with the selector tests green; it then builds entries in the order of the key table. After C2, results carry keys but every comparison is today's, so any later stop leaves behavior unchanged. C3 switches the comparison.

**C1.** Add the two extractions; `select_tests` keeps its output for every case (the existing selector tests are the check). Add `_block_digests`, `result_keys` and `key_mismatch` as specified above. Tests in `tests/test_test_graph_port.py`, in-memory trees with `load_config(ROOT / "dev/tools")` as in `test_a_guard_edit_selects_only_the_test_and_respects_other_input_changes`, and ids from a test helper that hashes code bytes as Git blobs: `test_select_picks_only_files_whose_key_changes` (parametrized, the case ids in the table); `test_keys_are_independent_of_the_python_version` (computes one fixed tree's keys, recomputes them with `test_graph.ast.dump` patched to return an empty string and asserts the two are equal, then asserts the canonical-JSON SHA-256 equals a literal recorded in the test); `test_key_comparison_names_each_difference` (changed, added, removed, `unresolved`, `unverified`).

**C2.** In `test_graph_run.py`: `FORMAT = 10`; `_READ_FORMATS` gains 10. Board key `keys` (format 10 or later): `{key id: {entry: value}}`, the id being SHA-256 of `json.dumps(sorted(entries.items()), separators=(',', ':'))`, which `_valid_board` recomputes. Limits: `_MAX_KEYS = _MAX_PATHS`; 1 to `_MAX_KEY_ENTRIES = 4096` entries; entry names checked against the table's prefixes, with paths shape-checked by `_valid_path(path, ('',), config=config)` and kept when under no root (they then mismatch); names and tokens up to 200 characters. A record may hold `key` (format 10 or later), naming a key in the table. `merge_run(..., keys=None)` sets `key` on each new record after `merge_outcomes` (a key over 4,096 entries is left off) and deletes unreferenced keys after eviction; a moved record keeps its key. When eviction drops a keyed failure, it also drops that file's records with no key and a lower `seq`. `write_board` applies the 16 MiB rule above ("nothing recorded: the board would exceed 16 MiB" when stripping keys is not enough). Stored key: `_prepare_run` computes `result_keys` on `plan.tree` and keeps it on `RunPreparation` as `keys`; `_save_run` stores `plan.keys[path]`, the pre-run key; `run_command` stores keys from the tree it reads before launch. `board_report` and every call site stay as today.
Tests (fixture `graph_root`): `test_a_malformed_key_board_reads_as_empty` (bad id, bad value, over limits, unknown key, `keys` on format 9); `test_a_board_over_the_size_limit_drops_keys_then_records_nothing` (patched `_BOARD_LIMIT`); a run's records carry their pre-run key (asserted in the malformed-key test's valid case).

**C3.** `board_report(..., compare='snapshot', keys=None)`. With `compare='key'`, `unchanged(record, kind)` is: a keyed record matches when `key_mismatch` is empty, or for a failure under D9's holds (the guard-only hold sets state stale, reason `guard declaration changed`, `held_failure`). A record with no key counts only while the file has no keyed record with a higher `seq`, and only if the snapshot comparison (today's code, holds included) leaves it unselected and every `body:` or `file:` path in the test's current key has the snapshot's blob ID ("guarded owner changed since this result"). The stale reason names the first mismatched entry. `selected` stays the snapshot callable.
Call sites (at 096dbef2): `compare='key'` at 2734 (`_prepare_run`, which keeps `keys` on `RunPreparation`), 2913, 2984, 3015, 3354 (`certify_command`) and 3644 (`status`). Snapshot at 2044, 2098, 2219, 2248 (`run_command`, certification runs) and 3411 (`_release_verdict`, so `certify --release`, the spot check and `gap_reason`). In `_save_run`, `carry` keeps only records that are key-live and unselected by `report['selected'](record['snapshot'])`, so a moved record stays where release would also put it. `find_misses` is unchanged: it still names changes through `select_tests`, for display only.
Mid-run (part 3): `_run_binding_refusal(..., keyed=False)`; with `keyed=True` (the non-canary batches in `_run_ordinary`, and `_save_run`; a canary batch keeps `keyed=False`, the full changed-file check) it skips only the changed-path return; its tracked-list, launched-test, graph-table and environment refusals stay. Then `_key_drops(root, plan, results)` recomputes keys on the tree read now, drops each result whose key differs from `plan.keys`, prints "dropped, key changed during the run: <test> (<entry>)", and names each changed path in no key ("changed during the run, in no key: ..."). `_key_drops` runs after each non-canary batch and again inside `change`, under the writer lock, right after `_run_binding_refusal`. `run_command` keeps its whole-tree check.
Tests (fixture `graph_root`): `test_a_body_edit_under_an_unchanged_block_makes_only_the_owners_guards_stale`; `test_an_older_pass_with_no_key_does_not_outrank_a_newer_keyed_failure` (a format 9 board file written by hand; cases `newer-keyed-failure`, `owner-blob-changed`, `evicted-keyed-failure` with `_MAX_SNAPSHOTS` patched to 2); `test_a_run_drops_only_results_whose_key_changed_while_it_ran` (patched `start_pytest`; cases `unguarded-document`, `guarded-input`, `canary-input` where a canary's guarded input changes and nothing is recorded or admitted). Changed: `test_documented_release_verdict_keeps_only_complete_named_receipts` asserts after its body-edit commit that `status` shows `NEIGHBOR` stale and `certify --release` still reuses it, and after the input removal that a record with a matching key leaves the gap; and a failure for `NEIGHBOR`, planted after its receipt with a key from the tree before the body edit, is key-stale but snapshot-live, so the certification fill run for `NEIGHBOR` prints "kept newer applicable failure". Unchanged and still required: `test_unnamed_pass_cannot_displace_a_newer_failure`, `test_an_evicted_guard_failure_cannot_restore_an_older_pass` (records with no key). Existing tests that expect green after a guarded owner's body edit change to stale, each named in the commit body.

**C4.** First the rule text, by exact replacement (`dev/tools/exact_replace.py`), as C4's one commit; the runs that follow commit nothing. `testing.md`: replace "Saved passes stay current across implementation edits when the declared promises and test inputs stay the same." with "Each saved result stores a key: the hashes of the promise blocks, owners and inputs its test file guards or uses. A result stays current while its key matches the tree. An edit to a guarded owner makes only that owner's guarding tests stale; it does not spread to callers." `certifying-runs.md`: "when the same selector used for development leaves the test unselected" becomes "when the selector's snapshot comparison leaves the test unselected"; "A function body edit leaves saved results intact" becomes "A function body edit leaves release receipts intact". `CHANGELOG.md`: one Minor `Changed` entry under Unreleased. Gates: `claim_check` per file (capture the exit code), `link_check.py`, `sync_doc_snippets.py --check`, `content_scan.py`.

Then, in a clean detached worktree outside the repo at that commit: plain `pytest` on `tests/test_test_graph_port.py` (record command and result); `test_keys_are_independent_of_the_python_version` also under a Python 3.12 interpreter; time `status` on Cairn before (67 s measured 2026-11-30) and after, recording the after time from that worktree; count stale files before and after, the D8 files, the D7 rerun count for one edit to `install/_scaffold/install.py`, and the board's size; then `coverage BASE HEAD` and `run --cross-platform --files <list>` (over ten files needs the Maintainer's approval of the exact host and list).

**C5.** In a scratch copy, plants each case with its entry kind removed and shows the parity test failing; checks that no `compare='key'` result reaches `graph_release.py`; tries a write during a run to a file in another result's key. If C5 changes code, rerun C4.

## Acceptance criteria

- **C1.** Every parity case passes and fails with its entry kind removed, `helper-private-method` included; every line of a support file belongs to exactly one entry; `select` output is unchanged on the existing selector tests; keys are equal with `ast.dump` patched to return an empty string; in case `conftest-fixture`, only that fixture's users' keys change.
- **C2.** A format 9 board reads and its records are judged as today; new records carry their pre-run key; a malformed key refuses the board; an oversized board drops keys first, then records nothing; `status` output is unchanged.
- **C3.** A key change alone neither opens nor closes a release gap, and a certification run keeps a key-stale, snapshot-live failure; an evicted keyed failure does not revive an older pass with no key; a canary whose input changed during the run records and admits nothing; a body edit under an unchanged block makes its owner's guards stale and no caller's; an unguarded edit during a run leaves every result recorded and named; a guarded edit drops only that result.
- **C4.** The replacements are present and the four gates exit 0; results, both interpreters, both times, the counts and the board size recorded; Linux and Windows named as waiting.
- **C5.** One record with `**Obligation**: Internal Security Review`, ACCEPT or findings fixed.

## Plan 2 (parts 4 and 5): pointer, not a chunk

Markdown promise blocks in any root, the `status --blocks` report, and `text_guards` keep the accepted proposal's words. Plan 2 opens when this plan is finished as "Plans and records" defines; its board row comes from the Maintainer-side session. Queued outcome kept: remove snapshots and file copies from ordinary results, revived when `dev/plans/2026-11-24-graph-release-certification.md` is archived.

## Scope delta

**Scope delta**: preserved
Parts 4 and 5: **disposition**: defer. The proposal: "Up to two plans: parts 1 to 3, then parts 4 and 5"; the Decision: "Accept (Recommended)".

## Verification

**Changed promises.** When a result is current (owner: `board_report` and the `test_graph_run.py` module docstring); `result_keys` (its docstring); store format 10; the mid-run rule; the two rule documents. **Format.** This plan creates format 10 alone, in C2's commit (C2 writes it, with keys, before any comparison uses them); the failed-canary proposal (`dev/proposals/archive/2026-11-30-claude-hold-a-failed-canarys-results.md`) then takes 11 unless both land in that commit. No format number gains board keys after a commit that writes it. Every worktree sharing a store must update at C2. An older runner (format 9; three worktrees have one) refuses to write a format 10 board (`_reject_newer_board`); its `status` prints "the board is empty" and exits 0, and its `certify` exits 3. Nothing goes green there and nothing is overwritten.

**Signing list.** The next signing's glob pins every `dev/tools/*.py`, so `test_graph.py` and `test_graph_run.py` join the step 2 signing in effect. This plan edits no manifest. Not pinned: the test file and the documents.

**Board waits (owner: the Maintainer-side session).** Linux and Windows results (C4); the step 2 signing; plan 2's row.

**Not checked.** I ran no test and no graph `run`, `status` or `certify`. The 4.7 s and 2.5 s figures are read-only probes on a scratch copy, not a timed `status`; the whole key build is unmeasured. I did not run select against planted cases or read modflow_tools. The D2 counts (144, 130, 6) and the D7 count (39) are the reviewer's measurements, which I did not repeat; the board size is an estimate. Length: 4,059 words by `wc -w` (everything above the reviews) against 1,000, because the Decision requires the mapping table and the brief the key's shape.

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
