# Plan: Results store promise-block hashes (parts 1 to 3)

**Source proposal**: [accepted proposal](../proposals/archive/2026-11-30-claude-results-store-promise-block-hashes.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md

## Build summary

Each new graph result will store a key, the hashes of what its test file guards and uses, and `status`, run selection and plain `certify` will call a result current exactly while its key matches the current tree.

Terms. A *key* is a map from *entry* names to hashes. An entry's *holders* are the test files whose keys contain it. *Stale* means not current. The *snapshot comparison* is today's rule: `select_tests(record snapshot, current tree)` (`dev/tools/test_graph.py`). This plan delivers parts 1 to 3: the key, "current means the key matches" with the body-edit rule (part 2b), and the mid-run rule. It writes store format 10. Release decisions stay on the snapshot comparison. Plan 2 (parts 4 and 5) is a pointer below.

**How parity is kept.** Holders are computed on one tree by calling the selector's own guard functions for each entry. A test that `select OLD NEW` picks for a change to item X holds X's entry on the old tree, the new tree, or both, and X's hash changes when the selector sees a change. The whole map is compared, so a changed value, an added entry and a removed entry are each a mismatch. The mapping table names, per branch, the function and the planted case.

No question for the Maintainer: I found no branch a per-test key cannot carry. Every difference below errs toward more stale, except the failure rule (difference D9), which mirrors today's holds.

## Source proposal

Accepted 2026-11-30, heavy tier: results store promise-block hashes; `status`, selection and plain `certify` compare them; an edit under an unchanged block makes only that owner's guards stale (Maintainer: "We should use the graph"); a run drops only results whose key changed; release decisions unchanged. Up to two plans.

## Scope

Surfaces: `dev/tools/test_graph.py` (key builder; two extractions), `dev/tools/test_graph_run.py` (format 10, keyed `board_report`, mid-run rule), `tests/test_test_graph_port.py`, `dev/rules/testing.md`, `dev/rules/certifying-runs.md`, `CHANGELOG.md`. Unchanged: `dev/tools/test_graph_certify.py`, `dev/tools/graph_release.py`, `dev/tools/test_graph_coverage.py` (read, not edited), what `select` prints, release receipts.

**Reuse.** Holders come from existing selector functions (named in the table) and `test_graph_coverage._resolve` for Guards owners. Two loop bodies are extracted, not copied: `_data_guards(index, path, prose)` from `_select_for_data`, and `_export_guards(oldIndex, index, path, name, declarations)` from `_changed_exports`. Search: `git grep -n -F -e result_keys -e "def _key" -e key_mismatch 096dbef2 -- dev/tools tests` finds only unrelated `_key_is_inert` and `_keypair` (the known positive), so no key builder exists.

### Documentation / doctrine surface

Descriptive and development layers only (C3). No change under `docs/methodology/`.

### The key's shape (C1)

`result_keys(tree, ids, config)` returns `{test path: {entry: value}}` for every test file in `tree`; `key_mismatch(stored, current)` returns the sorted differing entry names. It builds one `_build_index` with the needles of every data file, `index['added'] = set()`, `index['retainedModules']` = every parseable code path. Value code never calls `ast.dump`.

| Entry name | Value | Holders |
|---|---|---|
| `graph:key` | `1` | every test |
| `promise:<path>::<unit>` (unit `@__promises__` or a qualified name) | SHA-256 of the unit's `_promise_texts` strings joined by `\n` (the selector's digest) | `_declared_guards(index, path, <the selector's unit name>)[0]`; for a `declared` root also `_declared_path_guards` |
| `declared:<path>` (Markdown or notebook in a `declared` root) | SHA-256 of `_read_document` text; `none`; `unverified:<blob>` when refused | `_declared_path_guards`; when refused and none, every test |
| `export:<path>::<name>` (public import binding or `__all__` member of a module outside the tests root whose owner has a block) | SHA-256 of JSON `[binding, owner path, owner name, owner block digests]` | `_export_guards` for that name taken as lost |
| `body:<path>::<name>` (each owner a Guards symbol resolves to) | SHA-256 of the newline-normalized whole lines from the first decorator (or `def`/`class`) line to `end_lineno`; a bound name: its assignment statements' lines | the naming test |
| `file:<path>` (whole-file or folder guard; a folder gives one per file under it) | the `ids` value | the naming test |
| `guard:<token>` (Guards token `_resolve` maps to nothing or to an unreadable module) | `unresolved` | the naming test |
| `test:<path>` | SHA-256 of the normalized bytes minus the module docstring's exact span (UTF-8 offsets); whole bytes if they contain `__doc__`; `opaque:<blob>` if unparseable | itself |
| `guards:<path>` | SHA-256 of JSON of `_guard_declaration` (sorted); `opaque:<blob>` | itself |
| `support:<path>` (non-test `.py` under the tests root) | blob ID | see rows 7 to 10 |
| `data:<path>` | the `ids` value (keeps `md-file:` and `md-other:`) | `_data_guards(index, path, prose)`, prose when regular Markdown on this tree; plus broad tests (row 15) |
| `opaque:<path>` (unparseable `.py` outside the tests root) | blob ID | every test |

A value matches `[0-9a-f]{64}|[0-9a-f]{40}|md-(file|other):[0-9a-f]{40}|(unverified|opaque):[0-9a-f]{40}|unresolved|none|1`. A current value `unresolved` or `unverified:*` is always a mismatch. Measured on a scratch copy of 096dbef2 (Python 3.13.13): `_build_index` with all 956 data needles took 4.7 s; `_declared_guards` for all 156 promise units, 2.5 s; at most 47 promise entries per test; 2 test files hold an unresolved token.

### The mapping table (C1 parity cases)

Line numbers are at 096dbef2. Each case asserts that `select` picks at least one file, that its picks are a subset of the files whose key changes, and that the extra key changes equal the named set. "Extra" cites a difference D1 to D9 below.

| # | Branch of `select_tests` | Selects today | Entry | Case id; extra |
|---|---|---|---|---|
| 1 | product promise unit, both sides (2179-2196) | `_declared_guards`: guards, fileGuards, private-to-public reach, one-level callers | `promise:` | `promise-edit`, `promise-added`, `promise-lost`; none |
| 2 | module block `@__promises__` | module guards and callers of every top name | `promise:` | `module-block`; none |
| 3 | one level only | not a caller's caller | `promise:` | `no-second-level`; none |
| 4 | test file definitions (2197-2200), opaque test (2234) | itself | `test:` | `test-edit`, `test-comment`; D1 |
| 5 | guard-list edit, `_select_guard_edits` (2293) | itself, `guard_only` | `guards:` | `guard-edit`; none |
| 6 | new test (2292); deleted test | itself; nothing | absent key | `new-test`; none |
| 7 | setup, non-promise (2201-2206: `setupReview`) | nothing | `support:` held by tests below each setup root's folder | `conftest-fixture`; D2 |
| 8 | setup promise, `_select_setup_promises` | explicit edges | `support:` also held by `coverage._index_guards` edge tests | `conftest-promise`; D2 |
| 9 | registration, `pytest_plugins` or lost helper (2170-2177) | setup review | `support:` per side, via `index['setupRoots']` | `plugin-registration`; D2 |
| 10 | helper definition or unit, `_definition_guards`, `_unit_guards` (2207-2223); removed imports and helpers (2133-2140, `_resolve_member`) | importers, reach, spread, module fallback | `support:` held by the union of `_definition_guards`, `_unit_guards` (status `changed`) over its names, `_opaque_guards`, fileGuards, and tests whose `names` or Guards symbols end in one of its top names (`_deleted_guards`) | `helper-edit`, `helper-deleted`, `helper-module-removed`; D2, D3 |
| 11 | `_changed_exports` (2224-2227) | old-index users, callers, fileGuards | `export:` | `export-rebound`, `all-entry-lost`; D5 |
| 12 | opaque or `unverified` module outside the tests root (2228-2263) | broad guards; every test when the old side is unreadable or nothing is found | `opaque:` (`unverified` value in a `declared` root) | `becomes-opaque`, `was-opaque`, `declared-refused`; D4 |
| 13 | opaque setup | folders plus every test with promises | `support:` holders gain those tests while opaque | `conftest-opaque`; D2 |
| 14 | data, `_select_for_data` (2267): listed in `Guards:`, named in text, listed folder, root file, opaque readers; `text_guards` stays as today | per data rule | `data:` | `data-guarded`, `data-in-text`, `listed-folder`, `root-file`, `markdown-prose`, `markdown-irregular`; none |
| 15 | `broad_folders` (2279-2291) | broad tests | broad tests hold `data:`, `promise:`, `export:`, `opaque:` entries of plain, listed and package paths, regular Markdown aside | `broad` (a config copy with one broad folder); none |
| 16 | declared documents and membership (2268-2276) | path guards; unknown: guards or every test, `unverified` | `declared:` | `declared-comment`, `declared-added`, `declared-unreadable`; none |
| 17 | undeclared document under a code root | prose rule (row 14) | `data:` | covered by `markdown-prose`; none |
| 18 | body of a guarded owner (part 2b; new) | nothing | `body:`, `file:` | `owner-body`, `whole-file-body`; D7 |

**Differences, each toward more stale unless stated.** D1: comment, whitespace and function-docstring edits of a test file. D2: helper and setup files count whole: any edit makes every holder stale; `tests/conftest.py` holds all 144 Cairn test files (strategy note item 5: a changed fixture or helper makes its users stale). D3: tests that only mention a helper's top name. D4: an unparseable module makes every test stale, though the selector picks fewer when the old side parsed. D5: a public name rebound to an owner with equal blocks. D6: a new or lost guard relation (an import, a new caller, a new promised file) adds or removes entries. D7: part 2b, by decision. D8: a test with an unresolved Guards token is never current until its token is fixed (2 files). D9: a key mismatch clears a failure to stale, except two holds that mirror lines 1111-1115 and 1133-1135: mismatches only in entries whose current value is `unverified:*`, and the guard-only case (`guards:` differs, `test:` equal, every other differing entry only added or removed). Release keeps today's holds.

## Sequence

**Start condition.** C1 begins after `dev/plans/2026-11-30-bring-modflow-tools-graph-features-into-cairn.md` and `dev/plans/2026-11-30-fold-the-tier-roster-into-the-graph.md` are implemented (accepted Delivery), with `git log` and claims checked first. Each chunk is one commit by explicit paths. Interpreter: the `cairn` environment's Python 3.13. Code review follows C5.

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Key builder, extractions, parity and version tests. Sonnet. | start condition | `result_keys`, `key_mismatch` |
| C2 | Format 10, keyed comparison, mid-run rule, tests. Sonnet. | C1 | keyed results |
| C3 | Prose by exact replacement. Sonnet; prose gates only. | C2 | rule text |
| C4 | Closing runs and timing. Sonnet. | C3 | recorded results |
| C5 | Security Review of C1 to C4. A fresh agent on a larger model; edits nothing. | C4 | appended review |

**C1.** Add the two extractions; `select_tests` keeps its output for every case (the existing selector tests are the check). Add `result_keys` and `key_mismatch` as specified above. Tests in `tests/test_test_graph_port.py`, in-memory trees with `load_config(ROOT / "dev/tools")` as in `test_a_guard_edit_selects_only_the_test_and_respects_other_input_changes`, and ids from a test helper that hashes code bytes as Git blobs: `test_select_picks_only_files_whose_key_changes` (parametrized, the case ids in the table); `test_keys_are_independent_of_the_python_version` (patches `test_graph.ast.dump` to raise during `result_keys`, then asserts the canonical-JSON SHA-256 of one fixed tree's keys equals a literal recorded in the test); `test_key_comparison_names_each_difference` (changed, added, removed, `unresolved`, `unverified`).

**C2.** In `test_graph_run.py`: `FORMAT = 10`; `_READ_FORMATS` gains 10. Board key `keys` (format 10 only): `{key id: {entry: value}}`, the id being SHA-256 of `json.dumps(sorted(entries.items()), separators=(',', ':'))`, which `_valid_board` recomputes. Limits: `_MAX_KEYS = _MAX_PATHS`; 1 to `_MAX_KEY_ENTRIES = 4096` entries; entry names checked against the table's prefixes, with paths shape-checked by `_valid_path(path, ('',), config=config)` and kept when under no root (they then mismatch); names and tokens up to 200 characters. A record may hold `key` (format 10 only), naming a key in the table. `merge_run(..., keys=None)` sets `key` on each new record after `merge_outcomes` and deletes unreferenced keys after eviction; a moved record keeps its key. `write_board` refuses a serialized board over `_BOARD_LIMIT` ("nothing recorded: the board would exceed 16 MiB").
`board_report(..., compare='snapshot', keys=None)`. With `compare='key'`, `unchanged(record, kind)` is: a keyed record matches when `key_mismatch` is empty, or for a failure under D9's holds (the guard-only hold sets state stale, reason `guard declaration changed`, `held_failure`). A record with no key counts only while the file has no keyed record with a higher `seq`, and only if the snapshot comparison (today's code, holds included) leaves it unselected and every `body:` or `file:` path in the test's current key has the snapshot's blob ID ("guarded owner changed since this result"). The stale reason names the first mismatched entry. `selected` stays the snapshot callable.
Call sites (at 096dbef2): `compare='key'` at 2734 (`_prepare_run`, which keeps `keys` on `RunPreparation`), 2913, 2984, 3015, 3354 (`certify_command`) and 3644 (`status`). Snapshot at 2044, 2098, 2219, 2248 (`run_command`, certification runs) and 3411 (`_release_verdict`, so `certify --release`, the spot check and `gap_reason`). In `_save_run`, `carry` keeps only records that are key-live and unselected by `report['selected'](record['snapshot'])`, so a moved record stays where release would also put it.
Stored key: the pre-run key `plan.keys[path]` (`_save_run`) and, in `run_command`, keys from the tree read before launch.
Mid-run (part 3): `_run_binding_refusal(..., keyed=False)`; with `keyed=True` (both calls in `_run_ordinary` and `_save_run`) it skips only the changed-path return; its tracked-list, launched-test, graph-table and environment refusals stay. Then `_key_drops(root, plan, results)` recomputes keys on the tree read now, drops each result whose key differs from `plan.keys`, prints "dropped, key changed during the run: <test> (<entry>)", and names each changed path in no key ("changed during the run, in no key: ..."). `run_command` keeps its whole-tree check.
Tests (fixture `graph_root`): `test_a_body_edit_under_an_unchanged_block_makes_only_the_owners_guards_stale`; `test_an_older_pass_with_no_key_does_not_outrank_a_newer_keyed_failure` (a format 9 board file written by hand; cases `newer-keyed-failure`, `owner-blob-changed`); `test_a_run_drops_only_results_whose_key_changed_while_it_ran` (patched `start_pytest`; cases `unguarded-document`, `guarded-input`); `test_a_malformed_key_board_reads_as_empty` (bad id, bad value, over limits, unknown key, `keys` on format 9); `test_a_board_over_the_size_limit_records_nothing` (patched `_BOARD_LIMIT`). Changed: `test_documented_release_verdict_keeps_only_complete_named_receipts` asserts after its body-edit commit that `status` shows `NEIGHBOR` stale and `certify --release` still reuses it, and after the input removal that a record with a matching key leaves the gap. Unchanged and still required: `test_unnamed_pass_cannot_displace_a_newer_failure`, `test_an_evicted_guard_failure_cannot_restore_an_older_pass` (records with no key). Existing tests that expect green after a guarded owner's body edit change to stale, each named in the commit body.

**C3.** By exact replacement (`dev/tools/exact_replace.py`). `testing.md`: replace "Saved passes stay current across implementation edits when the declared promises and test inputs stay the same." with "Each saved result stores a key: the hashes of the promise blocks, owners and inputs its test file guards or uses. A result stays current while its key matches the tree. An edit to a guarded owner makes only that owner's guarding tests stale; it does not spread to callers." `certifying-runs.md`: "when the same selector used for development leaves the test unselected" becomes "when the selector's snapshot comparison leaves the test unselected"; "A function body edit leaves saved results intact" becomes "A function body edit leaves release receipts intact". `CHANGELOG.md`: one Minor `Changed` entry under Unreleased. Gates: `claim_check` per file (capture the exit code), `link_check.py`, `sync_doc_snippets.py --check`, `content_scan.py`.

**C4.** In a clean detached worktree outside the repo at the C3 commit: plain `pytest` on `tests/test_test_graph_port.py` (record command and result); `test_keys_are_independent_of_the_python_version` also under a Python 3.12 interpreter; time `status` on Cairn before (67 s measured 2026-11-30) and after, recording the after time from that worktree; count stale files before and after and the D8 files; then `coverage BASE HEAD` and `run --cross-platform --files <list>` (over ten files needs the Maintainer's approval of the exact host and list).

**C5.** Plants each case with its entry kind removed and shows the parity test failing; checks that no `compare='key'` result reaches `graph_release.py`; tries a write during a run to a file in another result's key. If C5 changes code, rerun C4.

## Acceptance criteria

- **C1.** Every parity case passes and fails with its entry kind removed; `select` output is unchanged on the existing selector tests; the version test passes with `ast.dump` patched to raise.
- **C2.** A format 9 board reads and its records are judged as today; a key change alone neither opens nor closes a release gap; a body edit under an unchanged block makes its owner's guards stale and no caller's; an unguarded edit during a run leaves every result recorded and named; a guarded edit drops only that result; a malformed key refuses the board.
- **C3.** The replacements are present; the four gates exit 0.
- **C4.** Results, both interpreters and both times recorded; Linux and Windows named as waiting.
- **C5.** One record with `**Obligation**: Internal Security Review`, ACCEPT or findings fixed.

## Plan 2 (parts 4 and 5): pointer, not a chunk

Markdown promise blocks in any root, the `status --blocks` report, and `text_guards` keep the accepted proposal's words. Plan 2 opens when this plan is finished as "Plans and records" defines; its board row comes from the Maintainer-side session. Queued outcome kept: remove snapshots and file copies from ordinary results, revived when `dev/plans/2026-11-24-graph-release-certification.md` is archived.

## Scope delta

**Scope delta**: preserved
Parts 4 and 5: **disposition**: defer. The proposal: "Up to two plans: parts 1 to 3, then parts 4 and 5"; the Decision: "Accept (Recommended)".

## Verification

**Changed promises.** When a result is current (owner: `board_report` and the `test_graph_run.py` module docstring); `result_keys` (its docstring); store format 10; the mid-run rule; the two rule documents. **Format.** This plan creates format 10 alone, in C2's commit; the failed-canary proposal (`dev/proposals/2026-11-30-claude-hold-a-failed-canarys-results.md`) then takes 11 unless both land in that commit. No format number gains board keys after a commit that writes it. Every worktree sharing a store must update at C2: an older runner refuses format 10.

**Signing list.** The next signing's glob pins every `dev/tools/*.py`, so `test_graph.py` and `test_graph_run.py` join the step 2 signing in effect. This plan edits no manifest. Not pinned: the test file and the documents.

**Board waits (owner: the Maintainer-side session).** Linux and Windows results (C4); the step 2 signing; plan 2's row.

**Not checked.** I ran no test and no graph `run`, `status` or `certify`. The 4.7 s and 2.5 s figures are read-only probes on a scratch copy, not a timed `status`; the whole key build is unmeasured. I did not run select against planted cases, read modflow_tools, or count Cairn tests that change to stale under D2 and D7. Length: 2,957 words by `wc -w` against 1,000, because the Decision requires the mapping table and the brief the key's shape.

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
