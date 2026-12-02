# Plan: Bring modflow_tools' graph features into Cairn, plan 2 (applicability)

**Source proposal**: [accepted proposal](../proposals/archive/2026-11-30-claude-bring-modflow-tools-graph-features-into-cairn.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-01
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md, dev/rules/conventions.md

## Build summary

The graph will leave out a test file whose own module-level skip mark skips it on this operating system, say so in `certify`, and the docs will describe the skip mark, `tests/board_accepted.txt` and what the host roster does not do.

Terms. The *roster* is the table `[tool.test_graph_roster]` in `pyproject.toml` that says which host runs which test file. A *skip mark* is a module-level `pytestmark` that skips every file test. This is item 4 of the accepted proposal (choice 4(a)); plan 1 and the roster plan are archived. Board step 2.

## What exists

- `dev/tools/test_graph_run.py` already decides which files an ordinary run lists: `_is_listed`, `_host_roster`, `_ordinary_roster` and the config keys `ordinaryPlatform`, `ordinaryReleaseOnly`, `ordinaryStrict`.
- In Cairn a roster exists, so `ordinaryPlatform` is a set on every ordinary run and the roster alone decides. The new rule applies only when it is None (no roster, or an unsupported host), as the proposal words it. Cairn's `status` counts must not change; the feature serves projects without a roster, first modflow_tools, which now runs Cairn's shipped graph.
- **Reference code.** modflow_tools' version, before it moved to Cairn's graph: `git show 6cf85a5f^:tools/test_graph_run.py` in `/Users/kendal30/Code/modflow_tools`, functions `_platform_comparison`, `_plain_platform_imports`, `_excluded_on_platform`, `_platform_companions`, `_applicable_paths` (lines 1036 to 1230). The port is rewritten for Cairn's names and the stricter rule; Cairn's `_pytest_settings` and `_setting_args` are reused. Nothing else in the tree does this (`git grep -n -F pytestmark dev/tools` finds only guard-marker code). The proposal's line numbers are stale; sites are named by function.

## The work

Edited: `dev/tools/test_graph_run.py`, `tests/test_test_graph_port.py`, `tests/README.md`. Doctrine surface: none (descriptive layer only, per `dev/DOCUMENTATION_PLAN.md`).

Each chunk is one commit by explicit paths; nobody runs the whole graph while one is edited. Interpreter: the `cairn` environment's Python 3.13. Models follow `dev/.cairn/model-selection-mapping.yml`: implementers Haiku, escalated only by the retry rule. The heavy tier's one Security Review reads this plan before C1 (it is next); code review follows C4.

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | The recognizer and its tests | plan review | the five functions, `config` key |
| C2 | Wiring, `certify` listing, tests | C1 | the exclusion at each site |
| C3 | Prose (prose gates only) | C2 | the three doc outcomes |
| C4 | Closing runs | C3 | results per host |

**C1.** Port the five functions. Compute the left-out set with `ast` only (never import a test file). The recognizer is strict, in the Security Review's words: "Only a docstring, `from __future__` and plain `import` statements may come before `pytestmark`. A module that names `globals`, `vars`, `setattr`, `delattr`, `exec`, `eval`, `compile`, `__import__`, `importlib`, `sys.modules`, `__dict__` or `__builtins__` anywhere stays listed." A tuple mark, a mark with no reason, a rebound name, a bad companion mark, and skipping disabled (`_setting_args`) all stay listed. The set is a frozenset of paths, carried in `config` under one new key, `ordinaryLeftOut`.
Tests (fixture `graph_root` strips the roster table, `tests/test_test_graph_port.py` line 94): `test_a_whole_module_os_skip_leaves_the_file_out` (LF and CRLF); `test_a_disputed_skip_declaration_stays_listed` with one case each for the list above, plus the two planted files: `globals()['os'] = types.SimpleNamespace(name='nt')` before the mark, and `setattr(__import__(__name__), 'pytestmark', [])` after it. Each case must fail with its refusal removed. Known positive, no graph: over Cairn's own `tests/` the recognizer leaves out none (the proposal counted 50 module marks, none an OS skip alone), and over one planted whole-module `os.name` skip file exactly that file.

**C2.** *One new key, by the proposal's words* ("carry it in `config` under one new key"). Folding the set into `ordinaryPlatform` would make `_canary_batch`'s `ordinaryPlatform is not None` test and the stale-acceptance skip read a skip mark as a roster, and "deselected by the host roster" would be false.
*Where it is set.* `config` is built before any tree is read, so plain `run`, `status` and non-release `certify` each set `ordinaryLeftOut` once, right after reading their own tree, only when `ordinaryPlatform` came out None, from those same tree bytes. Never under `--cross-platform` or on a release path (`_release_verdict`, `_run_release_spot_check` and release collection keep the plain `config`).
*Applied in*: `_on_host` (`certify`, `status`), `_ordinary_roster`, `_canary_batch` and its canary file list, the named-file deselects in `run_command` and `_run_ordinary`, and the stale-acceptance skip in `certify_command`. Not applied: `board_report`, `_test_paths`, `_named_paths` and its twin check in `run_command` (they validate against the full listing, so a named left-out file is deselected, not refused), and `_is_listed`. The two deselect messages say "deselected by this platform's skip mark" when the key left the file out. `certify` lists the left-out paths and names the count in its verdict line; `status` prints the count; the stale-acceptance warning reads "not in the tree or left out by its platform skip mark".
Tests: `test_status_run_and_certify_leave_out_a_skipped_file` (all three; `certify` lists the path); `test_a_named_left_out_file_is_deselected_not_refused`; `test_the_roster_decides_under_cross_platform` (adds a small roster table to the fixture's `pyproject.toml`; a listed file keeps running); `test_a_release_required_file_the_mark_leaves_out_is_still_a_gap` (release `certify`, verdict and spot check; reuse an existing release-candidate setup, else check that `ordinaryLeftOut` is absent from the config those functions receive). `status` counts for Cairn before and after are a regression guard only (expect no change); the C1 check is the evidence.

**C3.** Documentation outcome of the board row, in `tests/README.md` under "Which test files run on each host", by exact insertion; no rewrap.
1. The skip mark: when it leaves a file out, what `certify` prints, that only projects with no roster use it, and that a `conftest.py` hook can remove marks at run time, which the recognizer cannot see.
2. `tests/board_accepted.txt`: its line format (`<platform> <test path> <reason>`), who reads it, and what it cannot do (the archived plan `2026-11-24-graph-release-certification.md` says it cannot clear Cairn release failures). The implementer checks both against `certify` and states only what the code does.
3. What the host roster does not do: it names whole files, never cases inside one; it does not read skip marks, so a roster that places a file on a host its own mark skips fails loud (every case skips, so it never passes).
Gates: `claim_check` (capture the exit code), `link_check.py`, `sync_doc_snippets.py --check`, `content_scan.py`; no tests.

**C4.** From a clean detached worktree outside the repo at the C3 commit: plain `pytest` on `tests/test_test_graph_port.py`, then the `status` counts against the commit before C1. A run over ten files needs the Maintainer's approval of host, list and time first. Linux and Windows wait on the Maintainer-side session, which syncs each VM and runs the new tests; they stay unpassed until then.

## Scope check

The accepted proposal's item 4 with the stricter recognizer, plus the board row's documentation outcome. Not touched: `tests/board_accepted.txt` content, `tests/security_manifest.py`, the roster table, `gate_manifest.json`. `dev/tools/test_graph_run.py` joins the step 2 signing in effect (the signing glob pins every `dev/tools/*.py`); no manifest is edited. Scope delta: preserved.

## Shown working

The tests named in C1 and C2. Not checked: Windows, Linux; a `conftest.py` that strips marks at run time; nothing run while writing this plan. Independent scientific check: N/A.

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

## Response -- Claude Sonnet 5.5 (author) -- 2026-12-01

All seven findings are fixed in place; none rejected or deferred. Operative text is about 1,180 words against the 1,000 target: the new site list and the known-positive check added about 200, and I cut about 400 elsewhere.

1. **Fixed (blocking).** C2 now lists the real sites by function: `_on_host`, `_ordinary_roster`, `_canary_batch` and its file list, the named-file deselects in `run_command` and `_run_ordinary`, and the stale-acceptance skip in `certify_command`. The deselect message reads "deselected by this platform's skip mark" when the key left the file out. **Alternative chosen: one new key, `ordinaryLeftOut`**, because the accepted proposal says "carry it in `config` under one new key"; folding it into `ordinaryPlatform` would also make `_canary_batch` and the stale-acceptance skip read a skip mark as a roster.
2. **Fixed (blocking).** `_test_paths`, `board_report`, `_named_paths` and its twin check are named as not applied, so a named left-out file is deselected, not refused.
3. **Fixed (blocking).** The three commands set the key right after reading their own tree, from those same bytes.
4. **Fixed.** The contradictory sentence is replaced by the one in finding 3's fix.
5. **Fixed.** The roster test adds a small roster table to the fixture; the release-path test reuses an existing release-candidate setup, else checks the key is absent from the config those functions receive.
6. **Fixed.** C1 carries the known-positive check on the recognizer alone; the `status` counts are labelled a regression guard.
7. **Fixed.** The plan-stage Security Review is next and reads this plan before C1; C4 keeps only the closing runs, and its planted-case list went with the review.

**Disposition**: the Internal review is answered. Status stays `awaiting-plan-review` for the Internal Security Review, which has not run; the plan moves to `ready-to-implement` after that review and its response.

**Not checked.** I ran nothing; `claim_check` and `link_check.py` only.
