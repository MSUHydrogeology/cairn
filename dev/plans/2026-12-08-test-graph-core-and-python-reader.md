# Plan: Test graph core and Python reader (plan 1b)

**Source proposal**: dev/proposals/2026-12-08-claude-language-neutral-test-graph-core.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/certifying-runs.md`, `dev/rules/protected-surfaces.md`

The proposal stays active: plans 2 and 3 follow. This plan starts after plan 1a (`dev/plans/2026-12-08-test-graph-package-and-one-command.md`) passes code review, and after the `session.py` split, which is done.

Proposed paths:
- dev/tools/_graph/core/facts.py
- dev/tools/_graph/languages/python/reader.py

## Build summary

The Python-specific reading in the test graph moves into a Python reader behind one documented fact shape, and the core selects only from those facts, with every Python key and selection unchanged.

## What exists

Read at `c3dc187ec`.

- `core/select.py` (3,990 lines) mixes three jobs. Python reading: `ast` parsing, comment stripping, `_summarize`, `_import_bindings`, `_module_definitions`, `_block_digests`, `_source_layout`, `_owner_hash`, `_test_hash`. Selection rules over what was read: `_build_index`, `_guards`, `_reaching_publics`, `_users`, `select_tests`, `result_keys`. Neutral work: Git reads, the worktree tree, `load_config`, `init_table`, `replay`.
- `_summarize` already returns a dictionary per file (kinds, refs, imports, exports, promises, guards, commands, data names). That dictionary is the fact shape in practice; it is not written down.
- Shared helpers from the `session.py` split now exist: `_session/encoder.py` (`encode_display`), `_session/lock.py` (`HandoffLock`), `_session/interpreter.py`, `_session/contained.py`, `git_read.py`, `repo_root.py`. The graph keeps its own copies: `_safe` (`select.py:3258`), `_run_git`, `_read_blobs`, `_list_tracked`, `_read_tracked`, the store's writer lock and its use of the private `session._resolve_interpreter`.
- Plan 1a left `import select as test_graph` aliases in the moved files; `core/store.py` alone has 86 `test_graph.` uses.

## The work

Order: 1, then 2 to 4 in that order (each its own commit), then 5.

1. **Inventory and comparison first.** Write the temporary comparison before moving code, run against the plan 1a head: for the last 50 commit pairs of `0.11-dev` and of the reference model, store `select_tests` (with `worktreeLimited` false and true) and the full `result_keys` output, plugin keys included. Include pairs with deletions and guard edits, and the reference model's MATLAB tree. Not kept, so it is not committed. Then list in this plan, under "Inputs and homes" below, every input the Python path reads. An input with no home stops the plan.
2. **Facts and reader.** `core/facts.py` states, in a docstring and no logic, the shape a reader returns: for a file, its kind, comment-free digest, declarations (`Promises`, `Guards`, `Calls`) or a refusal; for each definition, qualified name, kind, public or private, digest, names it uses, promise digest; the file-level unit for code outside any definition; links (binding, declared call, test support, data reference); guards. These are today's `_summarize` fields, named; none is added. `languages/python/reader.py` takes the `ast` functions above by exact move. `languages/__init__.py` has one lookup, `reader_for(path, config)`, that returns the Python reader for code paths and the Markdown reader for document roots. Python-only conventions (the leading-underscore privacy test, `__all__`, dunder names, pytest fixtures and `conftest`) live in the reader and reach the core as facts (`public`, `exports`, `support`).
3. **Core over facts.** `_build_index`, the guard and reach functions, `select_tests` and `result_keys` read only fact fields; none imports `ast` or tests a `.py` suffix. Paths that are not Python today (`md-file:`, `md-other:`, `plugin:` keys) keep their key names and move behind the same lookup. `pyproject.toml` reading stays in the core's configuration. The `import ... as test_graph` aliases go; callers use real module names. Tests that reach moved names (68 uses of `test_graph._safe` and the rest) are updated; no re-export shim.
4. **Reuse, as proposal point 9.** Replace the graph's copies with the shared helpers, one commit, so it can be reverted alone: `_safe` with `encode_display`; the Git wrappers with `git_read.py`; the store's writer lock with `HandoffLock`; the relaunch's private `_resolve_interpreter` with the split's public interpreter names; contained reads and writes with `contained.py`; the root with `repo_root.py`. First check that `git_read.py` covers the batch reads (`cat-file --batch`, tree listing); if one is missing, add a read form there and not a second reader here. The graph calls the shared helpers and changes none. If a shared helper's behavior differs from the copy in a way the comparison shows, stop and tell the Maintainer.
5. **Install, release checks, docs.** `install/_scaffold/config.py` (a high-risk surface; cite by name, other writers have uncommitted changes there): one row per new package file, twins under `templates/modules/default-on/_graph/`, lock and manifests by their maintained command. `graph_release.py` already covers every `_graph` file from the committed tree (plan 1a); add nothing unless the planted-submodule test fails for a new folder. `dev/modules/test-graph.md` and its twin: the layout, the fact shape and the parity rule (proposal point 5, as accepted). The MATLAB method guards and `dev/rules/testing.md` line 11 wait for plan 3. Prose by exact replacement.

## Inputs and homes

Each Python input and where it lives after this plan. The implementer completes the right column from the code; a blank stops the plan.

| Input today | Home |
|---|---|
| Definitions, promise digest per definition, `@__promises__` | reader: definition and file promise digest |
| Code digest without comments (`_stable_hash`, `_owner_hash`, `_test_hash`) | reader: digests |
| Dynamic access refusal (`importlib`, `__dict__`) | reader: file refusal; core applies the module-wide fallback |
| Imports, re-exports, `__all__` | reader: bindings; core resolves them (`_resolve_member`) |
| Directory-listing calls, data needles | reader: data links |
| Fixtures, `conftest`, `pytest_plugins`, commands | reader: test support and declared calls |
| Markdown files and "other" files | document reader |
| `plugin:` keys, `_edited_owner_tests` | core, over the plugin's declarations |
| `pyproject.toml` | core configuration |

## Scope check

The same as plan 1b in the proposal and its Responses: one fact shape, a Python reader, the core over facts, shared helpers (point 9), and "Python unchanged". Two choices are this plan's: the facts are today's fields, named and not widened, so a change to what is read waits for a language that needs it; and no re-export shim keeps old names alive.

## Shown working

- The temporary comparison from step 1, run again at the end: every `select_tests` and `result_keys` result matches, for both `worktreeLimited` values, plugin keys, deleted guards and the reference model's MATLAB tree. Run once more after step 4 alone, so a reuse change that moves a result is found there.
- `test_graph.py status` on the Mac shows no Python file newly stale.
- The graph's own tests with plain `pytest` (the runner cannot check itself), cairn env, run by file and not by the selector: `test_test_graph_port.py`, `test_test_graph_store.py`, `test_test_graph_ignored_worktree.py`, `contract/test_test_graph_roster.py` (foreign-submodule case), `test_scaffold.py`. If more than ten files are needed, the list goes to the Maintainer with host and time first.
- A scratch check that `core/select.py` and `core/facts.py` import no `ast` and name no `.py` suffix (an `ast` scan, proved on a known positive, `reader.py`).
- Prose gates on edited Markdown: `claim_check.py`, `link_check.py`, `tests/check_cairn.py`.
- Not run: Linux and Windows (release certification), any MATLAB run (plans 2 and 3).
