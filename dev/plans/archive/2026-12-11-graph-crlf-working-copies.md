# Plan: Let the test graph trust Git's own judgement of an unchanged file

**Source proposal**: [dev/proposals/archive/2026-12-11-claude-graph-crlf-working-copies.md](../../proposals/archive/2026-12-11-claude-graph-crlf-working-copies.md)
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/testing.md`; `dev/agent_collaboration.md`

## Build summary

Substitute committed Git blob IDs in `list_worktree` when isolated `git diff` reports a tracked file unchanged against the run's verified commit, and clarify `_ordinary_checkout`'s refusal message when bytes differ only by line endings or filter output.

## What exists

`templates/modules/default-on/_test_graph/core/select.py` (and its byte-identical self-hosted twin `dev/tools/_test_graph/core/select.py`) owns `list_worktree`, `_list_tracked`, `read_tracked`, `_WorktreeListing`, `_snapshot_inputs`, and `read_worktree`:

- `read_tracked` hashes raw working-tree bytes using `kernel.open_regular` and `_blob_digest`.
- `list_worktree` walks walked roots (`_data_blob_id` or `pathChild.read_bytes()` plus `read_tracked` for walked `.md`/`.ipynb`) and merges `_list_tracked`, which currently calls `verify_revision(root, 'HEAD')` and `_list_revision(root, sha)`.
- `read_worktree` builds `tree` and `ids` from `list_worktree`, then calls `_snapshot_inputs(root, entries, config, worktree=True)`. At `select.py:808`, `_snapshot_inputs` re-reads via `read_tracked` and drops `raw` if `found[0] != blob`. Note that `_tag_tracked` (`markdown/reader.py:92-97`) prefixes walked regular Markdown content with `b'\0regular Markdown '`, so `_use_git_unchanged_ids` skips `facts.UNREADABLE_ID` without treating `_tag_tracked` content as unreadable.
- **Verified `file_digest` reader audit** (Proposal Response item 3): all ten code readers (`python`, `matlab`, `c`, `cpp`, `fortran`, `java`, `javascript`, `julia`, `r`, `rust`) inherit `scan.Reader.file_digest` (`templates/modules/default-on/_test_graph/languages/scan.py:393`). `python` overrides `file_bytes` via `normalize_newlines(raw)` and the other code readers decode via `scan.decode(raw)` (normalizing `\r\n` and `\r` to `\n`), while opaque files fall back to `blob`. Thus no `file_digest` reader produces a different result from CRLF bytes than from LF bytes, and opaque files match the commit's blob ID once substituted.

`templates/modules/default-on/_test_graph/core/store.py` (and its byte-identical self-hosted twin `dev/tools/_test_graph/core/store.py`) owns `_prepare_run`, `_run_binding_refusal`, `_ordinary_checkout`, `_save_run`, and `_execute_ordinary`. Both `_run_binding_refusal` and `_ordinary_checkout` read the tree via `select.read_worktree`.

### Planned symbols

| Symbol | Job |
|---|---|
| `dev/tools/_test_graph/core/select.py::_use_git_unchanged_ids` | New private helper: substitute committed blob IDs in `_WorktreeListing` when isolated `git diff --no-renames --name-only -z <commit>` does not list the path and a second `read_tracked` matches the first raw ID; store original raw IDs on `entries.raw_ids`. |
| `dev/tools/_test_graph/core/store.py::_checkout_mismatch_message` | New private helper: format `_ordinary_checkout`'s refusal message, keeping `"commit the test inputs"` when isolated Git lists the files with non-EOL changes and explaining line-ending or filter differences otherwise. |
| `dev/tools/_test_graph/core/select.py::list_worktree` | Extend existing function with optional `commit=None` keyword parameter and call `_use_git_unchanged_ids` before returning. |
| `dev/tools/_test_graph/core/select.py::read_worktree` | Extend existing function with optional `commit=None` keyword parameter forwarded to `list_worktree`. |
| `dev/tools/_test_graph/core/store.py::_run_binding_refusal` | Extend existing helper with `commit=None` and optional `changedOut=None` so callers receive the changed path list directly without parsing the refusal message. |

### `code_map.py --planned` leads

`python3.13 -I dev/tools/code_map.py --planned dev/plans/archive/2026-12-11-graph-crlf-working-copies.md` exited `0` (19,199 symbols scanned, no diagnostics). Top leads for `_use_git_unchanged_ids` and `_checkout_mismatch_message` point to the existing worktree/store functions (`select.py::read_tracked`, `select.py::list_worktree`, `select.py::read_revision`, `store.py::find_store`); no existing helper already substitutes committed blob IDs for unchanged CRLF working copies or formats checkout mismatch diagnostics.

## The work

- **`templates/modules/default-on/_test_graph/core/select.py`** (copied byte-for-byte to **`dev/tools/_test_graph/core/select.py`**):
  - Update docstrings and `Promises:` blocks on `read_tracked` (clarify it hashes raw bytes read from disk and `list_worktree` / `_use_git_unchanged_ids` substitutes Git's ID where Git reports no change), `list_worktree` (accept optional `commit=None` and substitute committed blob IDs when isolated `git diff` reports a tracked file unchanged), and `read_worktree` (accept optional `commit=None` and return substituted committed IDs where applicable).
  - Initialize `self.raw_ids = {}` in `_WorktreeListing.__init__`.
  - Extend `_list_tracked` with optional `commit=None, committed=None, refusedOut=None` so it reuses the caller's verified commit and revision listing and records refused tracked paths.
  - Add `_use_git_unchanged_ids(root, entries, commit, committed, *, refused=())` to run `git diff --no-renames --name-only -z <commit>` via `git_reader().run_git(..., executable=git_snapshot(root), timeout=60.0, output_limit=git.HISTORY_MAX_BYTES)` only when at least one eligible tracked file differs from its regular committed blob (skipping `facts.UNREADABLE_ID` and refused entries, without rejecting `_tag_tracked` Markdown entries), re-check each unlisted candidate via `read_tracked(root, path, False)`, and substitute the committed blob ID while preserving `entries.raw_ids[path]`. On any failed Git call, changed second read, or refused/unreadable entry, keep the raw ID.
  - Extend `list_worktree` and `read_worktree` with `commit=None`, resolve `sha` and `_list_revision(root, sha)` once after the walked-root checks pass (preserving existing `test_the_walked_listing_with_no_walked_roots_raises_and_runs_no_git` and `test_every_graph_call_site_stops_on_a_refused_git_read` contracts), and run `_use_git_unchanged_ids`.
  - Update `_snapshot_inputs` (`select.py:808`) so a second `read_tracked` ID matching either the substituted `blob` or `entries.raw_ids.get(path)` retains `blob` (when matching `raw_ids`) and `raw = found[1]`.
- **`templates/modules/default-on/_test_graph/core/store.py`** (copied byte-for-byte to **`dev/tools/_test_graph/core/store.py`**):
  - Thread the verified commit ID `head` (`commit=head`) through `_run_ordinary` -> `_prepare_run`, `_ordinary_checkout`, `_run_binding_refusal`, `_execute_ordinary`, and `_save_run`.
  - Add `_checkout_mismatch_message(root, checkout, head, changed, why)` and wire `_ordinary_checkout` to pass `changedOut=changed` into `_run_binding_refusal`. Check `committed = select._list_revision(root, head)` and run isolated `git diff` with `executable=select.git_snapshot(root), timeout=60.0, output_limit=select.git_reader().HISTORY_MAX_BYTES`; if any path in `changed` is absent from `committed` (such as an untracked file under `tests/`) or listed by `git diff --ignore-cr-at-eol --no-renames --name-only -z <head>`, keep `"commit the test inputs before running the graph (<why>)"`. Otherwise report when Git treats the files as committed while their bytes differ from the commit (covering both `.gitattributes`/filter mismatches and system/global `core.autocrlf` LF-vs-CRLF checkout mismatches). Leave `store.py:3051` and `cli.py:196` unchanged.
- **`dev/.cairn/cairn-lock.yml`**: update the SHA-256 digests for `dev/tools/_test_graph/core/select.py` and `dev/tools/_test_graph/core/store.py` via scoped `install/scaffold.py upgrade --target . --finalize`.
- **`tests/test_test_graph_port.py`**: add a parameterized test covering:
  1. LF `.py` file rewritten with CRLF under `* text=auto eol=lf` -> `run` records cleanly with no refusal;
  2. LF data file rewritten with CRLF under `* text=auto eol=lf` -> `run` records cleanly and selects no tests;
  3. Unchanged `.bat` file under `*.bat text eol=crlf` -> `select HEAD` selects no tests;
  4. Real one-line edit under `* text=auto eol=lf` -> `select HEAD` selects it and `run` refuses with `"commit the test inputs"`;
  5. CRLF copy without `.gitattributes` (under isolated `core.autocrlf=input` checkout vs CRLF root) -> `run` refuses with the new committed-bytes/line-ending message category, not `"commit the test inputs"`;
  6. Untracked `.py` file under walked `tests/` -> `run` refuses with `"commit the test inputs"`, never the line-ending/filter message.
- **Doctrine surface**: none (module docs do not discuss line endings; `CHANGELOG.md` and `dev/PLANNING.md` update at archive only).

## Scope check

Matches the accepted proposal [dev/proposals/archive/2026-12-11-claude-graph-crlf-working-copies.md](../../proposals/archive/2026-12-11-claude-graph-crlf-working-copies.md) as answered in its Response, including the Maintainer's 2026-12-11 Decision leaving system- and global-config line endings out of scope (remaining refused with the new message and pinned by a test).

## Shown working

- **Planted-fault check before implementation** (`5c17258b`): `pytest -B -q -rfsE tests/test_test_graph_port.py -k test_crlf_working_copy_and_line_ending_refusals` (Python 3.13.13, macOS) reported `4 failed, 2 passed, 169 deselected in 28.86s` (`lf_code_crlf_copy`, `lf_data_crlf_copy`, `bat_eol_crlf`, and `no_attributes_global_autocrlf_input` failed; `real_edit_under_eol_lf` and `untracked_file_under_tests` passed).
- **Targeted post-fix check** (`tests/test_test_graph_port.py -k test_crlf_working_copy_and_line_ending_refusals`): `pytest -n 2 -q -rfsE` (Python 3.13.13, macOS) reported `6 passed in 41.40s`.
- **Twin parity & lockfile integrity** (`7e7361318`): `diff -u` is empty between `templates/modules/default-on/_test_graph/core/{select,store}.py` and `dev/tools/_test_graph/core/{select,store}.py`; `install/scaffold.py upgrade --target . --finalize --force dev/tools/_test_graph/core/select.py dev/tools/_test_graph/core/store.py` updated those two lock records and `install/verify_integrity.py --target .` passed (`OK -- 157 recorded file(s) match dev/.cairn/cairn-lock.yml`).
- **Mac graph run & coverage** (`7e7361318`, Python 3.13.13, macOS):
  - `python3.13 -B dev/tools/test_graph.py run -n 2 --files tests/test_test_graph_port.py tests/test_test_graph_git_reads.py` exited `0` (`202 passed in 778.20s`, `2 file(s) passed, 0 skipped, 0 failed`, `125 green file(s)` reused).
  - `python3.13 -B dev/tools/test_graph.py coverage 5c17258b 7e7361318` exited `0` with no unresolved incomplete comparisons (`test_test_graph_port.py` and `test_test_graph_git_reads.py` guard both edited files).
- **Windows VM direct check** (`b8a79f5b4` synced via `remote.py sync windows`, `remote.py run windows -- {python} -B -c ...` in a disposable `TemporaryDirectory`, Python 3.13.17 ARM64): committed LF source module, unit canary test, and guarded test with `.gitattributes` (`* text=auto eol=lf`), rewrote all three source/test files with CRLF, confirmed `test_graph.py select HEAD` returned `''`, `test_graph.py run --files` on the two synthetic tests exited `0`, and `test_graph.py status` reported green (`1` under tests and `1` under unit, `0` stale); temporary directory auto-removed.

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates (`claim_check.py`, `link_check.py`, `tests/check_cairn.py`) on prose/board updates and the test graph (`test_graph.py run --files ...`) on committed code/test changes.
<!-- cairn:end verification-commands -->

## Plan review -- Neon (Reviewer, medium tier) -- 2026-12-11

**Verdict**: REVISE. The architecture matches the accepted proposal and Maintainer Decision, and I found no blocking flaw in the blob-ID substitution or `file_digest` design; fold the three findings below before implementing.

I read this plan, its archived proposal ([2026-12-11-claude-graph-crlf-working-copies.md](../../proposals/archive/2026-12-11-claude-graph-crlf-working-copies.md)), `AGENTS.md`, `dev/agent_collaboration.md`, `dev/rules/testing.md`, `dev/rules/conventions.md`, `dev/rules/working-agreements.md`, `dev/rules/protected-surfaces.md`, `dev/rules/development-environment.md`, `dev/tools/_test_graph/core/select.py`, `dev/tools/_test_graph/core/store.py`, `dev/tools/_test_graph/core/cli.py`, `dev/tools/_test_graph/core/coupling.py`, `dev/tools/_test_graph/languages/__init__.py`, `scan.py`, `python/reader.py`, `matlab/reader.py`, `markdown/reader.py`, `rust/reader.py`, `julia/reader.py`, `dev/tools/git_read.py`, `tests/test_test_graph_port.py`, `tests/test_test_graph_git_reads.py`, and `tests/test_lockfile_provenance.py` at `b5eb493e6`. I checked with `diff -u` that the `select.py` and `store.py` twins are byte-identical at `b5eb493e6`, and ran `code_map.py --planned` (`0` exit, `19,199` symbols, `0` diagnostics) and `claim_check.py` (`0` exit) on this plan. I ran no pytest suite, no graph run, no `install/verify_integrity.py`, and nothing on Windows or Git older than 2.45.

**Findings**

1. **Untracked files would trigger the line-ending/filter message in `_checkout_mismatch_message`.** `git diff --no-renames --name-only -z <commit>` (with or without `--ignore-cr-at-eol`) compares only tracked paths against `<commit>` and never lists untracked files. When an author leaves an untracked file under a walked root (`tests/`), `list_worktree` walks it into `plan.ids`, `_ordinary_checkout` omits it from `checkout`, and `_run_binding_refusal` returns it in `changed`. Checking only `git diff` in `root` would see no listed path and emit the new line-ending/filter message instead of `"commit the test inputs before running the graph (<why>)"`. **Satisfier**: In `_checkout_mismatch_message`, also check `select._list_revision(root, head)` and keep `"commit the test inputs before running the graph (<why>)"` if any path in `changed` is absent from that committed listing or is listed by `git diff --ignore-cr-at-eol --no-renames --name-only -z <head>`.
2. **`Shown working` checks `tests/test_lockfile_provenance.py` instead of lockfile integrity verification and twin parity.** `tests/test_lockfile_provenance.py` tests `install._scaffold.lockfile._cairn_provenance` (`source_repository` and `source_licenses`) on synthetic temporary installs and does not verify Cairn's own `dev/.cairn/cairn-lock.yml` file digests. In addition, `dev/rules/testing.md` requires verifying byte-identity for installed twins. **Satisfier**: In `Shown working`, replace `tests/test_lockfile_provenance.py` with regenerating the two lock rows via scoped `python3.13 install/scaffold.py upgrade --target . --finalize dev/tools/_test_graph/core/select.py dev/tools/_test_graph/core/store.py`, running `python3.13 install/verify_integrity.py`, and checking byte-identity between `templates/modules/default-on/_test_graph/core/{select,store}.py` and `dev/tools/_test_graph/core/{select,store}.py`.
3. **`list_worktree` and `read_worktree` need `Promises:` updates alongside `read_tracked`.** `dev/rules/conventions.md` requires updating a public function's `Promises:` list when its behavior changes. Both `list_worktree` (`select.py:669-674`) and `read_worktree` (`select.py:831-835`) gain the `commit=None` parameter and substitute committed blob IDs when isolated `git diff` reports a tracked file unchanged, whereas `The work` updates only `read_tracked`'s docstring. **Satisfier**: Add `list_worktree` and `read_worktree` docstring/`Promises:` updates to `The work` for `select.py`.

**Smaller notes**

- Pass `executable=git_snapshot(root), timeout=60.0, output_limit=git.HISTORY_MAX_BYTES` to `git_reader().run_git` in `_use_git_unchanged_ids` and `_checkout_mismatch_message` (matching `ls-files` at `select.py:681` and `_revision_listing` at `select.py:465`), so a large CRLF tree does not fall back on the 10 s default timeout or 8 MiB output limit.
- In `_use_git_unchanged_ids`, keep raw IDs for `rawId == facts.UNREADABLE_ID`, and note that `_tag_tracked` (`markdown/reader.py:92-97`) prefixes regular walked Markdown content with `b'\0regular Markdown '`; do not treat that prefix as unreadable.
- The `file_digest` audit in `What exists` holds across all ten code readers (`languages/__init__.py`, `scan.py:122,292,393`, `python/reader.py:36,75,157`, `matlab/reader.py:451-461`): all normalize `\r\n` and `\r` to `\n` and fall back to `blob` when opaque.

**Foundations**

1. **What already exists?** Verified via `code_map.py --planned` and reading `select.py`, `store.py`, and `git_read.py`: `_use_git_unchanged_ids` and `_checkout_mismatch_message` have no existing equivalent, while `list_worktree`, `read_worktree`, `_list_tracked`, and `_run_binding_refusal` extend existing functions.
2. **Is the arc complete?** Almost: `store.py` ordinary-run callers (`_prepare_run`, `_ordinary_checkout`, `_execute_ordinary`, `_save_run`), both twins, and `dev/.cairn/cairn-lock.yml` are named (`cli.py`, `coupling.py`, and release callers safely use `commit=None`), leaving only Findings 1–3.
3. **Is there a simpler set of changes, including fewer tests?** No simpler set delivers the accepted scope: threading `commit=head` avoids `HEAD` drift, `raw_ids` preserves `_snapshot_inputs` consistency, and the five cases in one parameterized test match the accepted Proposal Response and Maintainer Decision.

**Briefing for the Maintainer.** The plan matches the accepted proposal and your 2026-12-11 Decision, and every code claim I checked at `b5eb493e6` holds. Once the author folds the three findings (untracked-path handling in `_checkout_mismatch_message`, lockfile/twin verification in `Shown working`, and `Promises:` updates on `list_worktree` and `read_worktree`), the plan is ready for implementation; no Decision is pending unless scope changes.

### Plan review disposition -- Antigravity -- 2026-12-11

All three findings and both smaller notes folded into the plan above (`Status: ready-to-implement`):
1. `_checkout_mismatch_message` checks `select._list_revision(root, head)` and `git diff --ignore-cr-at-eol`, keeping `"commit the test inputs"` for untracked paths (pinned by case 6).
2. `Shown working` checks twin byte-identity, scoped `install/scaffold.py upgrade --target . --finalize` on the two updated files, and `install/verify_integrity.py --target .`.
3. `read_tracked`, `list_worktree`, and `read_worktree` docstrings/`Promises:` all update together; `_use_git_unchanged_ids` and `_checkout_mismatch_message` pass `executable`, `timeout=60.0`, and `output_limit=HISTORY_MAX_BYTES`, and skip `UNREADABLE_ID` without rejecting `_tag_tracked` Markdown entries.

## Code review -- Neon (Reviewer, medium tier) -- 2026-12-11

**Verdict**: ACCEPT. Commit `7e7361318` implements the accepted scope and all three Plan review fixes cleanly, with no blocking defect found.

I read `AGENTS.md`, `dev/agent_collaboration.md`, `dev/rules/{conventions,testing,protected-surfaces,working-agreements}.md`, the archived proposal ([2026-12-11-claude-graph-crlf-working-copies.md](../../proposals/archive/2026-12-11-claude-graph-crlf-working-copies.md)), this plan at `6b4d039e`, and the committed implementation diff (`7e7361318`; all other commits in `5c17258b..7e7361318` are unrelated branch items) across `dev/tools/_test_graph/core/{select,store}.py`, their `templates/modules/default-on/_test_graph/core/` twins, `dev/tools/git_read.py`, `dev/tools/_test_graph/languages/{scan.py,python/reader.py,matlab/reader.py,markdown/reader.py}`, `dev/.cairn/cairn-lock.yml`, `tests/test_test_graph_port.py`, `tests/test_test_graph_git_reads.py`, and `tests/test_test_graph_project_trust.py`. I checked (Python `3.13.13`, macOS) that `diff -u` between the `select.py` and `store.py` twins is empty; `install/verify_integrity.py --target .` passes (`OK -- 157 recorded file(s) match dev/.cairn/cairn-lock.yml`); `dev/tools/test_graph.py status` shows `tests/test_test_graph_port.py` and `tests/test_test_graph_git_reads.py` green (`13` other `tests/` files, `2` `tests/contract/` files, and `1` `tests/unit/` file are stale pending batch refresh); `dev/tools/test_graph.py coverage 5c17258b 7e7361318` exits `0` with no incomplete comparisons; and a focused probe on `tests/test_test_graph_ignored_worktree.py`, `tests/test_test_graph_project_trust.py`, `tests/test_test_graph_store.py`, and `tests/test_test_graph_coupling.py` passes (`49 passed in 67.32s`). I did not re-run `tests/test_test_graph_port.py` or `tests/test_test_graph_git_reads.py`, did not run the remaining `11` non-graph stale test files, did not run on Windows directly (relying on the `b8a79f5b4` VM check in `Shown working`), and did not test Git older than `2.45`.

- **Promises and privacy.** Every changed public function (`read_tracked`, `list_worktree`, `read_worktree` in `select.py`) carries an updated `Promises:` block matching its behavior. No newly added or modified private symbol (`_use_git_unchanged_ids`, `_WorktreeListing`, `_list_tracked`, `_snapshot_inputs` in `select.py`; `_checkout_mismatch_message`, `_run_binding_refusal`, `_prepare_run`, `_ordinary_checkout`, `_save_run`, `_execute_ordinary` in `store.py`) is called from outside its file, excluding tests.
- **Planned and unplanned symbols.**
  planned symbols checked: `dev/tools/_test_graph/core/select.py::_use_git_unchanged_ids`, `dev/tools/_test_graph/core/store.py::_checkout_mismatch_message`, `dev/tools/_test_graph/core/select.py::list_worktree`, `dev/tools/_test_graph/core/select.py::read_worktree`, `dev/tools/_test_graph/core/store.py::_run_binding_refusal`.
  Unplanned symbols (described in `The work` or added in tests, outside the `Planned symbols` table): `dev/tools/_test_graph/core/select.py::_WorktreeListing.__init__`, `dev/tools/_test_graph/core/select.py::_list_tracked`, `dev/tools/_test_graph/core/select.py::_snapshot_inputs`, `dev/tools/_test_graph/core/select.py::read_tracked`, `dev/tools/_test_graph/core/store.py::_prepare_run`, `_ordinary_checkout`, `_save_run`, `_run_ordinary`, `_execute_ordinary`, `tests/test_test_graph_port.py::test_crlf_working_copy_and_line_ending_refusals`, and the byte-identical twins under `templates/modules/default-on/_test_graph/core/`. `code_map.py --planned dev/plans/archive/2026-12-11-graph-crlf-working-copies.md` (`0` exit, `19,213` symbols, `0` diagnostics) and `code_map.py --recommend` (`0` exit, `4` folder lead groups, `0` matching our changed files or unplanned symbols) show no duplicate helper.
- **Correctness and edge cases.** `_use_git_unchanged_ids` skips `UNREADABLE_ID`, refused paths, non-file committed modes (`committedEntry[1] is not None`), and `_refused_source` entries while preserving `_tag_tracked` Markdown entries, re-checks via `read_tracked(root, path, False)`, and records `entries.raw_ids[path]` so `_snapshot_inputs` keeps `raw` without mixing revisions. Threading `commit=head` through `_run_ordinary` keeps selection and `_ordinary_checkout` pinned to one commit, and `_checkout_mismatch_message` checks `_list_revision(root, head)` and isolated `git diff --ignore-cr-at-eol` so untracked paths and real edits keep `"commit the test inputs"`. All six parameterized cases in `test_crlf_working_copy_and_line_ending_refusals` match the accepted proposal and Maintainer Decision.

**Briefing for the Maintainer.** Commit `7e7361318` delivers the accepted #126 behavior with twin parity, lockfile integrity, and green graph evidence on the two directly guarding test suites (`tests/test_test_graph_port.py`, `tests/test_test_graph_git_reads.py`). No finding or Maintainer decision is open; the remaining stale tests can refresh in a batch under `dev/rules/testing.md`.

## Implementation closeout -- Antigravity -- 2026-12-11

Commit `7e7361318` works on macOS and on Windows (`Python 3.13.17 ARM64`) and is approved at code review (`0af72ccca`, no blocking findings). Verification: planted-fault check before implementation failed `4/6` expected cases; targeted post-fix check passed `6/6`; twin `diff -u` is empty and `install/verify_integrity.py --target .` passed (`157` files); Mac `test_graph.py run -n 2 --files tests/test_test_graph_port.py tests/test_test_graph_git_reads.py` exited `0` (`202` passed in `778.20s`, both files green); `test_graph.py coverage 5c17258b 7e7361318` exited `0`; Windows VM direct CRLF check (`b8a79f5b4`, `Python 3.13.17 ARM64`) exited `0` and recorded green. Not run: `core.autocrlf` with Git older than `2.45`, LHM's live checkout directly, and the `16` unrelated stale test files outside this scope (`13` `tests/`, `2` `tests/contract/`, `1` `tests/unit/`). Remaining: `none` (closes [#126](https://github.com/MSUHydrogeology/cairn/issues/126) when archived).

## Plan costs

Overall coverage is unknown. Refresh reported partial coverage (catching_up). Recent attribution recovery was partial. 17118 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| archive | gemini-4-hydrogen-high | low | 2 | unknown | none | unknown |
| code-review | gemini-4-hydrogen-high | low | 7 | unknown | none | unknown |
| code-review | gemini-4-hydrogen-tiered-high | low | 38 | unknown | none | unknown |
| implement | gemini-4-hydrogen-high | low | 60 | unknown | 815.1 s | unknown |
| implement | gemini-4-neon-high | medium | 11 | unknown | 815.1 s | unknown |
| revise-plan | gemini-4-hydrogen-high | low | 2 | unknown | none | unknown |
| plan-review | gemini-4-hydrogen-high | low | 7 | unknown | none | unknown |
| plan-review | gemini-4-hydrogen-tiered-high | low | 55 | unknown | none | unknown |
| plan | gemini-4-hydrogen-high | low | 19 | unknown | none | unknown |
| plan | gemini-4-neon-high | medium | 1 | unknown | none | unknown |
| dev&#47;proposals&#47;2026-12-11-claude-graph-crlf-working-copies.md&#58; review | claude-sonnet-5-5 | medium | 2 | 67230.1 | none | unknown |
| dev&#47;proposals&#47;2026-12-11-claude-graph-crlf-working-copies.md&#58; proposal | claude-opus-5-5 | high | 30 | 2373150.8 | none | unknown |

Commits: 7 before the archive commit (changed the plan or name it).
