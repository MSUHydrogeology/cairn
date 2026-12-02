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

## Review -- Claude Sonnet 5.5 (Reviewer, Internal plan review, ordinary pass) -- 2026-12-01

```
Reviewed commit: f22ff96f (plan file unchanged since)
```

**Tier**: heavy, as the accepted proposal's Decision set it (Security Review separate)
**Findings**: raised
**Verdict**: REVISE

Conclusion first: the idea and scope match the accepted proposal's item 4, and every named function, key and file I checked exists. The plan's list of places to edit does not match how Cairn's code applies the roster today, and one instruction contradicts another. Both would send the implementer into the wrong places. I read the strategy note first and the plan against `dev/tools/test_graph_run.py` at f22ff96f. I ran no test and no graph; nothing was run beyond `grep`, `sed` and `git show`.

**Checked and holding.** `_is_listed`, `_host_roster`, `_platform_files`, `_ordinary_roster`, `_roster`, `_pytest_settings`, `_setting_args`, the three config keys, `_run_release_spot_check` and `_release_verdict` all exist. `git grep -F pytestmark dev/tools` finds only `graph_release.py` line 261 (guard-marker code), as the plan says. The five reference functions are at lines 1036 to 1197 of `6cf85a5f^:tools/test_graph_run.py` in modflow_tools. `graph_root` strips the roster table (`tests/test_test_graph_port.py` line 94), so a roster-less fixture is possible. `tests/board_accepted.txt` has the stated line format. The strategy note's "Cairn's tests guard files" point does not touch this plan (it edits no guard).

**Findings** (each names what closes it)

1. **The edit sites are wrong for Cairn (blocking).** C2 says to use the set in `board_report`, "the canary parts", `_test_paths` and `_ordinary_roster`. Those names come from the proposal's stale lines. In the tree, `board_report` (line 1181) and `_test_paths` (1632) never read `ordinaryPlatform`. The roster is applied at: `_on_host` (2092; called at 3715 for `certify` and 4073 for `status`), `_ordinary_roster` (2555), `_canary_batch` (2830, which tests `ordinaryPlatform is not None`), the named-file deselect in `run_command` (2195 to 2200, `platform_files`; canary files at 2431), the named-file deselect in `_run_ordinary` (2910), and the stale-acceptance skip in `certify_command` (3749). Closes it: replace the site list with these functions, and say for each whether the new key applies. Also say how the two "deselected by the host roster" messages (2200, 2912) read for a skip-mark exclusion, since "host roster" would be false there. Alternative the author may weigh: where no roster decides and the set is non-empty, express it through `ordinaryPlatform` itself (listed files minus left-out), which reuses all these sites. That departs from the proposal's "one new key", so it needs the author's call, not mine.

2. **Using the set in `_test_paths` contradicts "a named left-out file is deselected, not refused" (blocking).** `_named_paths` (2571) refuses unless `_test_paths(...)` returns every named path, and `run_command` does the same check at 2192 to 2194. If `_test_paths` drops left-out files, naming one is refused ("requires unique tracked, regular test files"). The plan's own test `test_a_named_left_out_file_is_deselected_not_refused` would fail on the plan as written. Closes it: drop `_test_paths` from the site list (`_ordinary_roster` already feeds `_ordinary_paths`), or say `_named_paths` and 2192 are called with the key removed. The test then guards the answer.

3. **Where the set is computed is not stated (blocking, design gap).** The recognizer needs the tree (bytes) and the pytest settings. The `config` that carries the key is built before any tree is read: the ordinary run at 4038 and `status`/`certify` at 4058, while `status` reads the tree only at 4072. "Compute once from the tree" and "set the key where `ordinaryPlatform` is set" cannot both hold at those lines. Closes it: one sentence saying whether each command reads the tree earlier, computes the set lazily on first use, or computes it inside the command after the tree is read. The recognizer must also see the same worktree bytes as the run, not a second read that a mid-run edit could change.

4. **Contradictory sentence in C2.** "Set the key only where `ordinaryPlatform` is set for ordinary use ... and only when `ordinaryPlatform` is None." Where it is set it is not None, in Cairn. Closes it: exact replacement, such as "Set the key at the same three places that set `ordinaryPlatform` (plain `run`, `status`, non-release `certify`) and only when that value comes out None."

5. **A planned test cannot be built as described.** `test_the_roster_decides_under_cross_platform_and_on_release_collection` needs a roster, but C1 says the fixture is built without one and `_platform_files` raises without one under `--cross-platform`. Closes it: say this test adds a small `[tool.test_graph_roster]` table to the fixture's `pyproject.toml`, and that the release-path test (`test_a_release_required_file_the_mark_leaves_out_is_still_a_gap`) names how it makes a release candidate, since no existing fixture is cited. If that fixture does not exist, say so and give the cheaper check (the key is absent from the config those functions receive).

6. **The "status counts unchanged" evidence cannot fail.** Cairn has a roster, so the new key is never set there; unchanged counts say nothing about the recognizer (this is the plan's own point in "What exists"). Closes it: add a known-positive check on the recognizer itself, run against Cairn's `tests/` tree with no graph: it must leave out none (the proposal counted 50 module marks, none an OS skip alone, two mixed files that stay listed), and against one planted whole-module `os.name` skip file it must leave out exactly that file. Keep the counts line as a regression guard, labelled as such.

7. **Security Review placement.** `dev/agent_collaboration.md` "Review rules" puts the heavy tier's one Security Review at the plan stage and none at code review. The Decision wrote "plan review required(Internal + Internal Security Review)". C4 puts it after the code. Closes it: say which is meant. If it is the plan-stage review, it reads this plan now, before C1; if C4 stands, record the Maintainer's word for a post-code pass, since I cannot grant it.

8. **Observation, not a finding.** The plan is 1,274 words against the 1,000-word target; C1 and C2 carry the cut candidates (the planted-case list repeats the proposal).

**What remains uncertain.** I did not check that the recognizer port handles Cairn's own `ast` style or CRLF; that is C1's test. Whether `_canary_batch` should treat a skip-mark-exclusion like a roster (finding 1's alternative) is a design choice I left to the author.
