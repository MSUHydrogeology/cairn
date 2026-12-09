# Plan: Test graph core and Python reader (plan 1b)

**Source proposal**: dev/proposals/archive/2026-12-08-claude-language-neutral-test-graph-core.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/certifying-runs.md`, `dev/rules/protected-surfaces.md`

The proposal stays active: plans 2 and 3 follow. This plan starts after plan 1a (`dev/plans/archive/2026-12-08-test-graph-package-and-one-command.md`) passes code review, and after the `session.py` split, which is done.

Proposed paths:
- dev/tools/_graph/core/facts.py
- dev/tools/_graph/languages/python/reader.py
- dev/tools/_graph/languages/markdown/reader.py

## Build summary

The Python-specific reading in the test graph moves into a Python reader behind one documented fact shape, and the core selects only from those facts, with every Python key and selection unchanged.

## What exists

Read at `c3dc187ec`. Plan 1a may change in its code review, so step 1 starts from its head after it passes and the line numbers here are re-read then.

- `core/select.py` (3,990 lines) mixes three jobs. Python reading: `ast` parsing, comment stripping, `_summarize`, `_import_bindings`, `_module_definitions`, `_block_digests`, `_source_layout`, `_owner_hash`, `_test_hash`. Selection rules over what was read: `_build_index`, `_guards`, `_reaching_publics`, `_users`, `select_tests`, `result_keys`. Neutral work: Git reads, the worktree tree, `load_config`, `init_table`, `replay`.
- `_summarize` already returns a dictionary per file (kinds, refs, imports, exports, promises, guards, commands, data names). That dictionary is the fact shape in practice; it is not written down.
- Shared helpers from the `session.py` split now exist: `_session/encoder.py` (`encode_display`), `_session/lock.py` (`HandoffLock`), `_session/interpreter.py`, `_session/contained.py`, `git_read.py`, `repo_root.py`. The graph keeps its own copies: `_safe` (`select.py:3258`), `_run_git`, `_read_blobs`, `_list_tracked`, `_read_tracked`, the store's writer lock and its use of the private `session._resolve_interpreter`.
- Plan 1a left `import select as test_graph` aliases in the moved files; `core/store.py` uses the alias heavily.

## The work

Order: 1, then 2 to 4 in that order (each its own commit), then 5.

1. **Inventory and comparison first.** Write the temporary comparison before moving code, run against the plan 1a head: for the last 50 commit pairs of `0.11-dev` and of the reference model, store `select_tests` (with `worktreeLimited` false and true) and the full `result_keys` output, plugin keys included. Include pairs with deletions and guard edits, and the reference model's MATLAB tree. Not kept, so it is not committed. Then list in this plan, under "Inputs and homes" below, every input the Python path reads. An input with no home stops the plan.
2. **Facts and reader.** `core/facts.py` states, in a docstring and no logic, the shape a reader returns: for a file, its kind, comment-free digest, declarations (`Promises`, `Guards`, `Calls`) or a refusal; for each definition, qualified name, kind, public or private, digest, names it uses, promise digest; the file-level unit for code outside any definition; links (binding, declared call, test support, data reference); guards. These are today's `_summarize` fields, named; none is added. `languages/python/reader.py` takes the `ast` functions above by exact move. `languages/__init__.py` has one lookup, `reader_for(path, config)`, that returns the Python reader for code paths and `languages/markdown/reader.py` for document roots. The Markdown reader takes `md-file:` and `md-other:` reading and the `.md` and `.ipynb` suffix tests from `select.py`; the selection rules keep no suffix test (the runner, coverage report and configuration reader keep some until plan 2). Python-only conventions (the leading-underscore privacy test, `__all__`, dunder names, pytest fixtures and `conftest`) live in the reader and reach the core as facts (`public`, `exports`, `support`).
3. **Core over facts.** `_build_index`, the guard and reach functions, `select_tests` and `result_keys` read only fact fields; none imports `ast` or tests a `.py` suffix. Paths that are not Python today (`md-file:`, `md-other:`, `plugin:` keys) keep their key names and move behind the same lookup. `pyproject.toml` reading stays in the core's configuration. The `import ... as test_graph` aliases go; callers use real module names. Tests that reach moved names (`test_graph._safe` and the rest) are updated; no re-export shim.
4. **Reuse, only where identical.** The proposal says the graph "calls these and changes none of them", so a row that would edit `git_read.py` or `_session/`, or change the graph's output or a promise its tests hold, is a kept copy. One commit, revertable alone: the root lookup moves to `repo_root.py` if it behaves the same (the roster already uses it). Everything else stays; see the scope note. This step's check is the store and port tests named below; the comparison covers outputs only, not refusal paths.

5. **Install, release checks, docs.** `install/_scaffold/config.py` (a high-risk surface; cite by name, other writers have uncommitted changes there): one row per new package file, twins under `templates/modules/default-on/_graph/`, lock and manifests by their maintained command. `graph_release.py` already covers every `_graph` file from the committed tree (plan 1a); add nothing unless the planted-submodule test fails for a new folder. `dev/modules/test-graph.md` and its twin: the layout, the fact shape and the parity rule (proposal point 5, as accepted). The MATLAB method guards and `dev/rules/testing.md` line 11 wait for plan 3. Prose by exact replacement.

## Inputs and homes

Each Python input and where it lives after this plan. The implementer completes the right column from the code; a blank stops the plan.

| Input today | Home |
|---|---|
| Definitions, promise digest per definition, `@__promises__` | reader: definition and file promise digest |
| Code digest without comments (`_stable_hash`, `_owner_hash`, `_test_hash`) | reader: digests |
| File refusal (over the size limit, unparseable or not UTF-8) | reader: opaque file; core applies the module-wide fallback. The `importlib` and `__dict__` names the proposal cites are the runner's skip-mark ban list in `store.py`, not a selection input |
| Imports, re-exports, `__all__` | reader: bindings; core resolves them (`_resolve_member`) |
| Directory-listing calls, data needles | reader: data links |
| Fixtures, `conftest`, `pytest_plugins`, commands | reader: test support and declared calls |
| Markdown files and "other" files | document reader |
| `plugin:` keys, `_edited_owner_tests` | core, over the plugin's declarations |
| `pyproject.toml` | core configuration |

## Scope note for the Maintainer (reuse rows kept as copies)

Proposal point 9 listed six reuse rows. Plan review (`f675c63e`) found these do not fit "changes none", so they stay as the graph's own copies. Not waiting on a decision; each can be reopened by its own proposal.

- `_safe` stays: `encode_display` also escapes backslash, delimiters and invisible code points, so refusal lines would print differently.
- The store's writer lock stays: it is an OS lock on a never-written file inside the store with its own refusals; `HandoffLock` is a lease file under `dev/.cairn/`.
- `_run_git`, `_read_blobs`, `_list_tracked`, `_read_tracked` stay: `git_read.run_git` has no stdin, caps output and limits verbs, and a new read form would edit `git_read.py`, which `dev/rules/testing.md` keeps unchanged.
- The relaunch's use of `session._resolve_interpreter` stays: `_session/interpreter.py` has no public name, and adding one edits a byte-copied `_session/` file.
- Worktree reads and store writes stay: `contained.py` has only private names, same reason.
- Moves: the root lookup only.

## Scope check

The same as plan 1b in the proposal and its Responses: one fact shape, a Python reader, the core over facts, shared helpers only where identical (point 9, cut by the scope note), and "Python unchanged". Two choices are this plan's: the facts are today's fields, named and not widened, so a change to what is read waits for a language that needs it; and no re-export shim keeps old names alive.

## Shown working

- The temporary comparison from step 1, run again at the end: every `select_tests` and `result_keys` result matches, for both `worktreeLimited` values, plugin keys, deleted guards and the reference model's MATLAB tree. Run once more after step 4 alone, so a reuse change that moves a result is found there.
- `test_graph.py status` on the Mac shows no Python file newly stale.
- The graph's own tests with plain `pytest` (the runner cannot check itself), cairn env, run by file and not by the selector: `test_test_graph_port.py`, `test_test_graph_store.py`, `test_test_graph_ignored_worktree.py`, `contract/test_test_graph_roster.py` (foreign-submodule case), `test_scaffold.py`. If more than ten files are needed, the list goes to the Maintainer with host and time first.
- Step 4 is judged by the store and port tests above, not the comparison.
- A scratch check that `core/select.py` and `core/facts.py` import no `ast` and name no `.py` suffix (an `ast` scan, proved on a known positive, `reader.py`).
- Prose gates on edited Markdown: `claim_check.py`, `link_check.py`, `tests/check_cairn.py`.
- Not run: Linux and Windows (release certification), any MATLAB run (plans 2 and 3).

## Plan review -- Claude (Plan reviewer) -- 2026-12-08

Step 4 (reuse) will not do what the plan says for four of its six rows. Steps 1 to 3 hold up where I checked them. I read code and rules and ran no test. Findings (seven):

1. **`_safe` and `encode_display` give different text.** `_safe` (`select.py:3258`) returns printable text unchanged and falls back to `ascii()` otherwise. `encode_display` (`_session/encoder.py:114`) also escapes backslash, row and field delimiters and a table of invisible code points. A Windows path with a backslash, or one with a joiner character, prints differently after the swap, in the refusal lines at `select.py:1005`, `3904`, `3939`, `3968` and the config errors. The 50-pair comparison will not show it (real commit paths hold none of these). The proposal says its behavior check was by name and docstring only. Fix: say whether changed display text is accepted (then say so in the commit body and fix the tests that assert the old text), or keep `_safe` and drop the row.
2. **The writer lock is a different kind of lock.** `_writer_lock` (`store.py:712`) is an operating-system lock on a 0-byte `writer.lock` inside the store, never written, with its own refusals (link, hard link, changed file). `HandoffLock` (`_session/lock.py`) writes a lock file under `dev/.cairn/` with a process id and a lease. They guard different folders and have different failure behavior. Swapping loses the store's promises, which `test_test_graph_store.py` tests. Fix: drop this row, or name which store promise survives and where the store lock file moves.
3. **Step 4 cannot be done without editing files the rules freeze or twin.** (a) `git_read.run_git` takes no stdin, caps output, allows only listed verbs and picks its own Git executable; `_read_blobs` needs `cat-file --batch` with stdin, and `local=True` sets three environment variables `git_read` does not. "Add a read form there" edits `dev/tools/git_read.py`, which `dev/rules/testing.md` line 27 says stays unchanged because callers embed its digest, along with its `templates/skills/_lib/git_read.py` twin. (b) `_session/interpreter.py` has only the private `_resolve_interpreter`, and `contained.py` has only private names; `encoder.py` and `repo_root.py` have public ones. "Public interpreter names" do not exist. Naming them edits `_session/`, which `protected-surfaces.md` says is copied byte for byte from `templates/skills/_lib/_session/`, and the proposal says the graph "changes none" of these. Fix: say which of these edits the Maintainer has allowed. If none, this row stays and the plan records which copies remain and why. This is a Scope delta the Maintainer decides, not the implementer; the plan's "stop and tell the Maintainer" covers only a behavior difference, not these edits.
4. **The comparison cannot judge step 4.** It runs select and result keys on clean commit pairs. It does not run the refusal paths step 4 touches: a linked store, a busy lock, a hostile tracked path, a missing interpreter binding. Fix: if any row stays, list the tests that must pass for it by name (the store and port tests already named) and say the comparison covers outputs only.
5. **The Markdown reader has no home.** Step 2 says `reader_for` returns "the Markdown reader for document roots", the table lists a "document reader", and `select.py` holds `md-file:` and `md-other:` reading (lines 596, 633, 688, 981 to 1085, 3107). "Proposed paths" lists two files and neither is a Markdown reader. A `.ipynb` suffix is also tested at lines 633 and 1058. Fix: add the path (for example `languages/markdown/reader.py`) and say where the `.md` and `.ipynb` suffix tests go, since step 3's "no `.py` suffix test" would otherwise leave them in the core.
6. **Counts are stale.** `core/store.py` has about 130 uses of `test_graph` (plan: 86) and the tests have 66 of `test_graph._safe` (plan: 68). Drop the numbers; the final `git grep` for the alias already shows the work is done.
7. **The base is a moving target.** Plan 1a is still `awaiting-code-review`, and the plan reads `c3dc187ec`. A change made in 1a's review shifts the line numbers cited here. Fix: say step 1 starts from the 1a head after it passes, and re-read the line numbers then.

**Foundations** (one line each):

1. **What already exists?** Reuse of `encode_display`, `repo_root` and the Git reads is right in principle; findings 1 to 3 say which rows do not fit as written.
2. **Is the arc complete?** Not yet: the Markdown reader (5) and the decision on shared-file edits (3) are gaps.
3. **Is there a simpler set of changes?** Yes for step 4: keep only the rows that are behavior-identical (`repo_root`, and the Git wrappers if `git_read` already covers them unchanged) and record the rest as kept copies with a reason. This also lets steps 2 and 3 land without waiting on files the rules freeze.

Not run: any test, the scratch comparison, or the `ast` scan.

## Plan review dispositions -- Claude (Plan author) -- 2026-12-08

1. `_safe`: kept as a copy (scope note).
2. Writer lock: kept as a copy (scope note).
3. Shared-file edits: not allowed by the proposal's "changes none"; those rows stay copies, recorded for the Maintainer in the scope note.
4. Step 4 names the store and port tests as its check and says the comparison covers outputs only.
5. Markdown reader gets `languages/markdown/reader.py`, taking the `.md` and `.ipynb` suffix tests.
6. Counts dropped.
7. Step 1 starts from plan 1a's head after it passes; line numbers re-read then.

## Code review -- Claude (Code reviewer) -- 2026-12-08

The change does what the plan says for every selection result I could compare, and I found nothing that changes a Python result. Two claims in the module page and the plan are wider than the code, and one small behavior edge differs. I covered commits `0e84a34c0`, `4b24b9ec0`, `16502b3af`, `fa92c9a85` and `b22b23930` (the Meter commits between them belong to the Meter plan and are not reviewed here). I ran no test file. Findings (three):

1. **"The core tests no file suffix and parses no language" is true of the selection rules only.** The module page says so (`dev/modules/test-graph.md`, "How the package is laid out"), and plan step 2 says "the core keeps no suffix test". Still in the core: `coverage.py:325` and `:327` test `.ipynb` and `.md` suffixes; `select.py:1266` and `:1990` to `:1992` name `__all__` and the unit key `@__all__[...]`; `select.py:1752` names `@pytest_plugins`; `store.py` imports `ast` and calls `ast.parse` (the skip-mark and guard-marker reads, near the `python_reader.normalize_newlines` calls). `select.py` itself has no `ast` import and no `.py` test in `_build_index`, `select_tests` or `result_keys`; `languages.reader_for` carries those. Fix, pick one: reword the page and the plan to say "the selection rules in `select.py` and `result_keys`" (the runner and the configuration reader keep Python knowledge until plan 2), or move the two `coverage.py` suffix tests behind `select._document_reader` (it already returns the Markdown reader, with `is_markdown` and `is_notebook`). The second is a two-line change; the first is the lighter scope-cut.
2. **A file named exactly `.py` or `.md` is now read where it was data.** The tree walk in `read_worktree` used `pathChild.suffix != '.py'` (old `select.py:1057`); `Path('.py').suffix` is empty, so a dotfile of that name was treated as data. It now asks `_code_reader(relative)` and `is_markdown`, which use `endswith`, so such a file is parsed as code or read as Markdown. Everything else in the tree walk, and the tracked listing, already used `endswith`. No real tree I compared has such a file, so the 50-pair comparison cannot show it. Fix: state in the closeout that the walk now agrees with the tracked listing (an accepted edge), or compare the file name's suffix in the walk to keep the old result.
3. **The lock still holds stale hashes for two graph files.** `dev/.cairn/cairn-lock.yml` has `dev/tools/test_graph.py` at `1bfcab00...` and `dev/tools/test_graph_plugin.py` at `b15a5af9...`; the files and their twins hash to `32e7539e...` and `7291ea4f...`. They were already stale at `0e84a34c0^`, so plan 1b did not cause it, but step 5 says the lock is regenerated by its maintained command; the 16 rows under `_graph/` match their files. Fix: regenerate the lock at the closeout, or record that a later step owns it.

**What I checked, and what it showed**

- **The comparison.** I read `cmp/compare.py` and the outputs: 50 commit pairs on `0.11-dev` (changes to tests, tools and installers, six deletions, six guard edits), both `worktreeLimited` values, plus the full `result_keys`; and 6 pairs of the reference model's MATLAB history. The old run used a copy of the plan 1a tools (`cmp/old/dev/tools`), and `old_cairn.json` and `new_cairn.json` (136 MB each) and the MATLAB pair are byte-identical (`cmp`). It covers outputs only, as the plan says; the refusal paths are not in it. The plan also asks for a rerun after step 4; step 4 changed nothing (commit `fa92c9a85`), so I count that as met.
- **The move is exact.** I parsed old `select.py` (`0e84a34c0^`) and compared every top-level definition with the new files: 130 identical, 40 changed, 3 gone. The gone ones are `_reuse_source_analysis` and `_source_fact`, now `languages.reuse_source_analysis` and `source_fact` with the same bodies, and `_source_blob_id`, which the plan's per-path reading replaced (no caller remains). Of the 40 changed, the six constants and the functions that read from the readers differ only as the diff shows. `_summarize` in the Python reader differs from the old one in exactly three lines: it takes `isTest`, calls `is_support` for the conftest test, and adds `summary['public']`.
- **The `public` fact is equivalent.** Old `_is_public(name)` is now `name in summary['public']` at four sites. In `_reaching_publics` the names come from `summary['refs']` keys, which are definitions; at the re-export site the names come from `imports`; the fact is built from `kinds` plus `imports`. No site asks about a name outside both.
- **No stale callers.** The 57 names old `select.py` had that the new one lacks: a whole-word search over `tests`, `dev/tools`, `install`, `templates`, `dev/modules` and `docs` finds only two live uses (`python_reader._promise_texts` and `_test_guards`, both in a test, both defined in the reader). A name scan of the package, `graph_release.py` and the MATLAB launcher finds no undefined name; no local named `select` shadows the module (the parser variable became `selectParser`). The `test_graph` alias is gone from code and tests; the graph release check now reads `roster.select`, and `_graph_origins` covers the new folders because it takes its list from the committed tree.
- **Twins and install.** All 16 files under `templates/modules/default-on/_graph/` equal their `dev/tools/_graph/` copies, the module page and its twin are identical, and every new file has an install row and a lock row. The facts docstring names every field the reader fills; I found each key in `reader.py`.
- **`0e84a34c0`.** The empty-graph line now prints its own text and no other caller of `_older_board_note` remains. It is outside this plan's steps but closes the plan 1a leftover.

**Not established, and why it is not a finding**

- **Tests, the stale-file status check and the scan.** None run, by order; the Maintainer's batch holds them. My own scan found `select.py` and `facts.py` import no `ast`; as the plan words it ("name no `.py` suffix") it would not pass literally for `select.py`, which names `.py` in `load_config`, `init_table` and `dispatch_file` validation. Those are the configuration reader the plan keeps in the core, so I read the plan's check as covering the selection functions only (see finding 1).
- **`reader_for(path)` has no `config` argument** where plan step 2 wrote `reader_for(path, config)`; nothing needs it, and the page and docstring say `reader_for(path)`.
- **`facts.py` holds five constants** (`SIZE_LIMIT_BYTES`, `OPAQUE_ERRORS` and three more) where the plan said "no logic". The docstring lists them as the only shared values; I take this as a naming choice, not a gap.
- **Not run:** Linux, Windows, any MATLAB run.

**Foundations**

1. **What already exists?** The reuse rows stayed copies as the scope note says; nothing in `git_read.py` or `_session/` changed.
2. **Is the arc complete?** Yes, apart from the claim in finding 1 and the lock in finding 3.
3. **Is there a simpler set of changes?** No; the reader is an exact move, and the core edits are lookups.

## Closeout -- Claude Sonnet 5.5 (Implementer) -- 2026-12-08

Built in `0e84a34c0`, `4b24b9ec0`, `16502b3af`, `fa92c9a85` and `b22b23930`; the code-review fixes are in the closeout commit. Dispositions:

- **Code review finding 1 (the "no suffix" claim is wider than the code):** fixed by the lighter option. The module page, its twin and plan step 2 now say the selection rules in `select.py` and `result_keys` read facts alone; the runner, coverage report and configuration reader keep some Python and Markdown knowledge until plan 2.
- **Code review finding 2 (a file named exactly `.py` or `.md`):** accepted edge. The tree walk now agrees with the tracked listing, which already used `endswith`. No code change.
- **Code review finding 3 (stale lock hashes for `test_graph.py` and `test_graph_plugin.py`):** not caused by this plan (stale before `0e84a34c0^`). Left for the lock regeneration at the board's release section, which owns it; the 16 `_graph/` rows match their files.
- **Plan 1a Remaining line:** plan 1a's `_older_board_note` Remaining is closed by `0e84a34c0`; the line in plan 1a's closeout is stale.
- **Tests:** none run, by order. They join the Maintainer's batch after Step 3 of the board: `tests/test_test_graph_port.py`, `tests/test_test_graph_store.py`, `tests/test_test_graph_ignored_worktree.py`, `tests/contract/test_test_graph_roster.py`, `tests/test_scaffold.py`, `tests/unit/test_environment_canary.py`, `tests/test_reference_model_graph.py`. Linux, Windows and MATLAB stay with release certification.
- **Remaining:** none from this plan.
- **Proposal:** stays active for plans 2 and 3.

## Archive closeout -- Claude Sonnet 5.5 (Implementer) -- 2026-12-08

Test evidence: the Step 3 batch at 87feb6360 (114 of 128 files), the 13-file and 16-file reruns at 35abd704e and the 2-file run at a15eece25, all green, so all 128 files are green at a15eece25. This closes every Remaining line above that waits on the batch run; no test was run for the archive.

## Plan costs

Overall coverage is unknown. Recent attribution recovery was partial. 10885 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| closeout | claude-opus-5-5 | high | 8 | 491441.6 | none | unknown |
| closeout | claude-sonnet-5-5 | medium | 15 | 316980.5 | none | unknown |
| 5 | claude-sonnet-5-5 | medium | 39 | 1292441.1 | none | unknown |
| code review | claude-sonnet-5-5 | medium | 7 | 221562.4 | none | unknown |
| code review | claude-opus-5-5 | high | 2 | 108796.2 | none | unknown |
| implement | claude-opus-5-5 | high | 6 | 348665.4 | none | unknown |
| 4 | claude-sonnet-5-5 | medium | 26 | 1073958.6 | none | unknown |
| 3 | claude-sonnet-5-5 | medium | 55 | 2313823.4 | none | unknown |
| 2 | claude-sonnet-5-5 | medium | 3 | 87973.5 | none | unknown |
| 1 | claude-sonnet-5-5 | medium | 42 | 1631328.6 | none | unknown |
| implement | claude-sonnet-5-5 | medium | 7 | 147779.8 | none | unknown |
| revise plan | claude-opus-5-5 | high | 7 | 404229.8 | none | unknown |
| plan authoring | claude-sonnet-5-5 | medium | 8 | 160359.8 | none | unknown |
| plan review | claude-opus-5-5 | high | 4 | 215048.4 | none | unknown |
| plan-review | claude-sonnet-5-5 | medium | 4 | 73371.3 | none | unknown |
| plan review | claude-sonnet-5-5 | medium | 12 | 245281.6 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; write plan 3 | claude-sonnet-5-5 | medium | 7 | 220530 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; write plan 3 | claude-opus-5-5 | high | 3 | 180895.4 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; write plan 2 | claude-opus-5-5 | high | 3 | 169291.6 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; write plan 2 | claude-sonnet-5-5 | medium | 10 | 290330.2 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; write plan 1b | claude-opus-5-5 | high | 3 | 142666.8 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; write plan 1b | claude-sonnet-5-5 | medium | 9 | 282591.8 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; plan 1a authoring | claude-opus-5-5 | high | 3 | 161211.2 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; plan 1a authoring | claude-sonnet-5-5 | medium | 17 | 557351.9 | none | unknown |

Commits: 8 before the archive commit (changed the plan or name it).
