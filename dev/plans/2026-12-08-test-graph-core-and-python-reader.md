# Plan: Test graph core and Python reader (plan 1b)

**Source proposal**: dev/proposals/2026-12-08-claude-language-neutral-test-graph-core.md
**Status**: awaiting-code-review
**Plan review**: required(Internal)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/certifying-runs.md`, `dev/rules/protected-surfaces.md`

The proposal stays active: plans 2 and 3 follow. This plan starts after plan 1a (`dev/plans/2026-12-08-test-graph-package-and-one-command.md`) passes code review, and after the `session.py` split, which is done.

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
2. **Facts and reader.** `core/facts.py` states, in a docstring and no logic, the shape a reader returns: for a file, its kind, comment-free digest, declarations (`Promises`, `Guards`, `Calls`) or a refusal; for each definition, qualified name, kind, public or private, digest, names it uses, promise digest; the file-level unit for code outside any definition; links (binding, declared call, test support, data reference); guards. These are today's `_summarize` fields, named; none is added. `languages/python/reader.py` takes the `ast` functions above by exact move. `languages/__init__.py` has one lookup, `reader_for(path, config)`, that returns the Python reader for code paths and `languages/markdown/reader.py` for document roots. The Markdown reader takes `md-file:` and `md-other:` reading and the `.md` and `.ipynb` suffix tests from `select.py`; the core keeps no suffix test. Python-only conventions (the leading-underscore privacy test, `__all__`, dunder names, pytest fixtures and `conftest`) live in the reader and reach the core as facts (`public`, `exports`, `support`).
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
