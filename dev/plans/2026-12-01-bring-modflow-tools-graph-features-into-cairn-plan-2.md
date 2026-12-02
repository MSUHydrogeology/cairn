# Plan: Bring modflow_tools' graph features into Cairn, plan 2 (applicability)

**Source proposal**: [accepted proposal](../proposals/archive/2026-11-30-claude-bring-modflow-tools-graph-features-into-cairn.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-01
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md, dev/rules/conventions.md

## Build summary

The graph will leave out a test file whose own module-level skip mark skips it on this operating system, say so in `certify`, and the docs will describe the skip mark, `tests/board_accepted.txt` and what the host roster does not do.

Terms. The *roster* is the table in `pyproject.toml` (`[tool.test_graph_roster]`) that says which host runs which test file. A *skip mark* is a module-level `pytestmark` that skips every test in the file. This is item 4 of the accepted proposal (choice 4(a)); plan 1 (items 2 and 3, archived) and the roster plan (archived) are finished. Board step 2.

## What exists

- `dev/tools/test_graph_run.py` already decides which files an ordinary run lists: `_is_listed`, `_host_roster`, `_platform_files`, `_ordinary_roster`, and the config keys `ordinaryPlatform`, `ordinaryReleaseOnly`, `ordinaryStrict`. The roster is read lazily through `_roster`, so a project without a roster table still works.
- **What changes here, and what does not.** In Cairn a roster exists, so `ordinaryPlatform` is a set on every ordinary run and the roster alone decides. The new rule applies only when `ordinaryPlatform` is None (no roster, or an unsupported host), as the proposal words it. So Cairn's `status` counts must not change; the feature is for projects without a roster, first of all modflow_tools, which now runs Cairn's shipped graph.
- **Reference code.** modflow_tools' version, before it moved to Cairn's graph: `git show 6cf85a5f^:tools/test_graph_run.py` in `/Users/kendal30/Code/modflow_tools`, functions `_platform_comparison`, `_plain_platform_imports`, `_excluded_on_platform`, `_platform_companions`, `_applicable_paths` (lines 1036 to 1230). It is a port, rewritten for Cairn's names and the Security Review's stricter rule. Cairn's `_pytest_settings` and `_setting_args` are reused. Nothing else in the tree does this (`git grep -n -F -e pytestmark dev/tools` finds only guard-marker code).
- Line numbers in the proposal are stale: the roster plan moved code. The implementer finds each site by function name.

## The work

Only `dev/tools/test_graph_run.py`, `tests/test_test_graph_port.py`, and three prose files are edited: `tests/README.md`, `dev/rules/certifying-runs.md` and `dev/rules/testing.md` if a line there needs it. Doctrine surface: none (descriptive layer only; doc tier home: `docs`/`dev/rules` descriptions, per `dev/DOCUMENTATION_PLAN.md`).

Each chunk is one commit by explicit paths; nobody runs the whole graph while one is edited. Interpreter: the `cairn` environment's Python 3.13. Models follow `dev/.cairn/model-selection-mapping.yml`: implementers Haiku, escalated only by the retry rule; the Security Review on a larger model. Code review follows C4.

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | The recognizer and its tests | plan review | the five functions, `config` key |
| C2 | Wiring, `certify` listing, tests | C1 | the exclusion at each site |
| C3 | Prose (prose gates only) | C2 | the three doc outcomes |
| C4 | Closing runs, then Security Review | C3 | results per host; appended review |

**C1.** Port the five functions. Compute the left-out set once from the tree with `ast` only (never import a test file). The recognizer is strict, in the Security Review's words: "Only a docstring, `from __future__` and plain `import` statements may come before `pytestmark`. A module that names `globals`, `vars`, `setattr`, `delattr`, `exec`, `eval`, `compile`, `__import__`, `importlib`, `sys.modules`, `__dict__` or `__builtins__` anywhere stays listed." A tuple mark, a mark with no reason, a rebound name, a companion mark that is not plainly a skip, and a project with skipping disabled (`_setting_args`) all stay listed. Read files as bytes decoded once so LF and CRLF give the same answer. Carry the set in `config` under one new key.
Tests (fixture `graph_root`, built without a roster table; the implementer checks the fixture can): `test_a_whole_module_os_skip_leaves_the_file_out` (LF and CRLF); `test_a_disputed_skip_declaration_stays_listed` with one case each for the list above, plus the two planted files: `globals()['os'] = types.SimpleNamespace(name='nt')` before the mark, and `setattr(__import__(__name__), 'pytestmark', [])` after it. Each case must fail with its refusal removed.

**C2.** Set the key only where `ordinaryPlatform` is set for ordinary use (plain `run`, `status`, non-release `certify`) and only when `ordinaryPlatform` is None; never under `--cross-platform`, never on a release path (`_release_verdict`, `_run_release_spot_check` and the release collection share `board_report` and are reached with the plain `config`). Use the set in `board_report`, the canary parts, `_test_paths` and `_ordinary_roster`. Leave `_is_listed` unchanged in acceptance-line validation and the listed count. `_named_paths` validates against the full listing, then filters: a named left-out file is "deselected", not refused. `certify` lists the left-out paths and its verdict line names the count; `status` prints the count. The stale-acceptance warning reads "not in the tree or left out by its platform skip mark" for such a path.
Tests: `test_status_run_and_certify_leave_out_a_skipped_file` (all three commands; `certify` lists the path); `test_a_named_left_out_file_is_deselected_not_refused`; `test_the_roster_decides_under_cross_platform_and_on_release_collection` (a roster that lists the file keeps it, and runs and records its skips); `test_a_release_required_file_the_mark_leaves_out_is_still_a_gap` (release `certify`, the release verdict and the spot check). Evidence for what does not move: `status` counts for Cairn before and after (expect no change; recorded in the commit body).

**C3.** Documentation outcome of the board row, in `tests/README.md` under "Which test files run on each host", by exact insertion; no rewrap.
1. The skip mark: when a whole-module OS skip leaves a file out, what `certify` prints, that only projects with no roster use it, and that a `conftest.py` hook can remove marks at run time, which the recognizer cannot see.
2. `tests/board_accepted.txt`: its line format (`<platform> <test path> <reason>`), who reads it, and what it cannot do (the archived plan `2026-11-24-graph-release-certification.md` says it cannot clear Cairn release failures). The implementer checks both against `certify` before writing and states only what the code does.
3. What the host roster does not do: it names whole files, never cases inside a file; it does not read skip marks, so a roster that places a file on a host its own mark skips fails loud (every case skips, so it never passes); and it does not decide which files a release needs on other hosts beyond its `release_only` and `system_independent` groups.
Gates: `claim_check` (capture the exit code), `link_check.py`, `sync_doc_snippets.py --check`, `content_scan.py`; no tests (prose only).

**C4.** From a clean detached worktree outside the repo at the C3 commit: plain `pytest` on `tests/test_test_graph_port.py`, recording command and result, then `status` counts compared with the commit before C1. A run over ten files needs the Maintainer's approval of host, list and time first. Linux and Windows are not reachable here: a board wait (owner: the Maintainer-side session) syncs each VM, runs the new tests and reports; those hosts stay unpassed until then. Then the Internal Security Review (a fresh agent on a larger model; edits nothing) plants each case with its check removed: the two planted files, every banned name, a link in the tests folder, a mark after code, a roster entry for a left-out file. If it changes code, rerun the closing runs at the fixed commit.

## Scope check

The same as the accepted proposal's item 4 with the Security Review's stricter recognizer, plus the board row's documentation outcome. Not touched: `tests/board_accepted.txt` content, `tests/security_manifest.py`, the roster table, `gate_manifest.json`. `dev/tools/test_graph_run.py` joins the step 2 signing in effect (the next signing's glob pins every `dev/tools/*.py`); this plan edits no manifest. Scope delta: preserved. Plan 1's pointer promised these words, recognizer and precedence rule; none are dropped.

## Shown working

The tests named in C1 and C2; each of the recognizer's refusals fails when removed. Standing: the three `_protect_named_results` tests named in plan 1 still pass at C4. Not checked: Windows, Linux, network folders; a `conftest.py` that strips marks at run time; nothing run while writing this plan. An independent scientific check: N/A, no scientific result is touched.
