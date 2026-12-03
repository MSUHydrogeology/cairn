# Plan: Bring modflow_tools' graph features into Cairn, plan 2 (applicability)

**Source proposal**: [accepted proposal](../proposals/archive/2026-11-30-claude-bring-modflow-tools-graph-features-into-cairn.md)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-01
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md, dev/rules/conventions.md

## Build summary

The graph will leave out a test file whose own module-level skip mark skips it on this operating system, say so in `certify`, and the docs will describe the skip mark, `tests/graph_accepted.txt` (named tests/board_accepted.txt until the graph-not-board plan) and what the host roster does not do.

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

**C1.** Port the five functions. Compute the left-out set with `ast` only (never import a test file). The recognizer is a syntax check, not a guarantee. It catches a file that rebuilds its own marks by the named routes; it cannot see code that the file runs or imports at load, a plugin, or a `conftest.py` hook, any of which can change skipping (a planted file that patches `_pytest.skipping.evaluate_skip_marks` after the mark is left out and pytest runs it; the banned list is not grown, since a patch target can be a string). Containment: `certify` lists every left-out path, and release paths ignore the key. The rule, in the Security Review's words: "Only a docstring, `from __future__` and plain `import` statements may come before `pytestmark`. A module that names `globals`, `vars`, `setattr`, `delattr`, `exec`, `eval`, `compile`, `__import__`, `importlib`, `sys.modules`, `__dict__` or `__builtins__` anywhere stays listed." A tuple mark, a mark with no reason, a rebound name, a bad companion mark, and skipping disabled (`_setting_args`) all stay listed. The set is a frozenset of paths, carried in `config` under one new key, `ordinaryLeftOut`.
Tests (fixture `graph_root` strips the roster table, `tests/test_test_graph_port.py` line 94): `test_a_whole_module_os_skip_leaves_the_file_out` (LF and CRLF); `test_a_disputed_skip_declaration_stays_listed` with one case each for the list above, plus the two planted files: `globals()['os'] = types.SimpleNamespace(name='nt')` before the mark, and `setattr(__import__(__name__), 'pytestmark', [])` after it. Each case must fail with its refusal removed. Known positive, no graph: over Cairn's own `tests/` the recognizer leaves out none (the proposal counted 50 module marks, none an OS skip alone), and over one planted whole-module `os.name` skip file exactly that file.

**C2.** *One new key, by the proposal's words* ("carry it in `config` under one new key"). Folding the set into `ordinaryPlatform` would make `_canary_batch`'s `ordinaryPlatform is not None` test and the stale-acceptance skip read a skip mark as a roster, and "deselected by the host roster" would be false.
*Where it is set.* `config` is built before any tree is read, so plain `run`, `status` and non-release `certify` each set `ordinaryLeftOut` once, right after reading their own tree, only when `ordinaryPlatform` came out None, from those same tree bytes. The config carrying the key rides on `RunPreparation` and serves every later call, including the fallback canaries. Never under `--cross-platform` or on a release path (`_release_verdict`, `_run_release_spot_check` and release collection keep the plain `config`).
*Applied in*: `_on_host` (`certify`, `status`), `_ordinary_roster`, `_canary_batch` and its canary file list, the named-file deselect in `_run_ordinary` (not `run_command`, which only the release path calls), and the stale-acceptance skip in `certify_command`. Not applied: `board_report`, `_test_paths`, `_named_paths` and its twin check in `run_command` (they validate against the full listing, so a named left-out file is deselected, not refused), and `_is_listed`. The two deselect messages say "deselected by this platform's skip mark" when the key left the file out. `certify` lists the left-out paths and names the count in its verdict line; `status` prints the count; the stale-acceptance warning reads "not in the tree or left out by its platform skip mark".
Tests: `test_status_run_and_certify_leave_out_a_skipped_file` (all three; `certify` lists the path); `test_a_named_left_out_file_is_deselected_not_refused`; `test_a_canary_part_with_every_file_left_out_falls_back` (`_canary_batch` falls back to another file when `ordinaryLeftOut` is set, as it does for `ordinaryPlatform`, so a host's environment is still accepted); `test_the_roster_decides_under_cross_platform` (adds a small roster table to the fixture's `pyproject.toml`; a listed file keeps running); `test_a_release_required_file_the_mark_leaves_out_is_still_a_gap` (release `certify`, verdict and spot check; reuse an existing release-candidate setup, and check that `ordinaryLeftOut` is absent from the config `run_command` receives). `status` counts for Cairn before and after are a regression guard only (expect no change); the C1 check is the evidence.

**C3.** Documentation outcome of the board row, in `tests/README.md` under "Which test files run on each host", by exact insertion; no rewrap.
1. The skip mark: when it leaves a file out, what `certify` prints, that only projects with no roster use it, and that a `conftest.py` hook, a plugin, or code the file runs or imports at load can change skipping while the recognizer reads only the file's syntax; `certify` lists every left-out path so a reader can check them, and release paths never use the key.
2. `tests/graph_accepted.txt`: its line format (`<platform> <test path> <reason>`), who reads it, and what it cannot do (the archived plan `2026-11-24-graph-release-certification.md` says it cannot clear Cairn release failures). The implementer checks both against `certify` and states only what the code does.
3. What the host roster does not do: it names whole files, never cases inside one; it does not read skip marks, so a roster that places a file on a host its own mark skips fails loud (every case skips, so it never passes).
Gates: `claim_check` (capture the exit code), `link_check.py`, `sync_doc_snippets.py --check`, `content_scan.py`; no tests.

**C4.** From a clean detached worktree outside the repo at the C3 commit: plain `pytest` on `tests/test_test_graph_port.py`, then the `status` counts against the commit before C1. A run over ten files needs the Maintainer's approval of host, list and time first. Linux and Windows wait on the Maintainer-side session, which syncs each VM and runs the new tests; they stay unpassed until then.

## Scope check

The accepted proposal's item 4 with the stricter recognizer, plus the board row's documentation outcome. Not touched: `tests/graph_accepted.txt` content, `tests/security_manifest.py`, the roster table, `gate_manifest.json`. `dev/tools/test_graph_run.py` joins the step 2 signing in effect (the signing glob pins every `dev/tools/*.py`); no manifest is edited. Scope delta: preserved.

## Shown working

The tests named in C1 and C2. Not checked: Windows, Linux; plugins, `conftest.py` hooks or file code that change skipping (the recognizer's stated limit); nothing run while writing this plan. Independent scientific check: N/A.

## Review -- Claude Sonnet 5.5 (Reviewer, Internal plan review, ordinary pass) -- 2026-12-01

```
Reviewed commit: f22ff96f (plan file unchanged since)
```

**Tier**: heavy, as the accepted proposal's Decision set it (Security Review separate)
**Findings**: raised
**Verdict**: REVISE

Conclusion first: the idea and scope match the accepted proposal's item 4, and every named function, key and file I checked exists. The plan's list of places to edit does not match how Cairn's code applies the roster today, and one instruction contradicts another. Both would send the implementer into the wrong places. I read the strategy note first and the plan against `dev/tools/test_graph_run.py` at f22ff96f. I ran no test and no graph; nothing was run beyond `grep`, `sed` and `git show`.

**Checked and holding.** `_is_listed`, `_host_roster`, `_platform_files`, `_ordinary_roster`, `_roster`, `_pytest_settings`, `_setting_args`, the three config keys, `_run_release_spot_check` and `_release_verdict` all exist. `git grep -F pytestmark dev/tools` finds only `graph_release.py` line 261 (guard-marker code), as the plan says. The five reference functions are at lines 1036 to 1197 of `6cf85a5f^:tools/test_graph_run.py` in modflow_tools. `graph_root` strips the roster table (`tests/test_test_graph_port.py` line 94), so a roster-less fixture is possible. `tests/graph_accepted.txt` has the stated line format. The strategy note's "Cairn's tests guard files" point does not touch this plan (it edits no guard).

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

## Security Review -- Claude Opus (`claude-opus-5-5`, Reviewer, Internal Security Review, plan stage) -- 2026-12-01

```
Reviewed commit: 27af2c58 (plan file unchanged since)
```

**Tier**: heavy (the one Security Review, at the plan stage)
**Findings**: raised
**Verdict**: REVISE

Conclusion first: the release paths stay clear of the skip mark, and the plan keeps the exclusion visible. One security claim is wrong: the "strict" recognizer still leaves out a file that pytest runs, and no list of banned names can fix that. The plan and the docs must state the real limit. I read the plan, the accepted proposal and `dev/tools/test_graph_run.py` at 27af2c58. I ran two one-file pytest probes in a scratch folder (pytest 9.0.3, Python 3.13.13, macOS). I also ran modflow_tools' `_excluded_on_platform`, plus a model of the plan's extra rule, on the two probe files. I ran no graph and no Cairn test.

**Foundations**

1. **What already exists?** modflow_tools' five functions. Cairn's `_pytest_settings` and `_setting_args`. `start_pytest` already drops `PYTEST_ADDOPTS` and `PYTEST_PLUGINS` (line 152), so those environment variables cannot turn skipping off behind the recognizer's back.
2. **Is the arc complete?** Yes for release isolation. The CLI sets `ordinaryPlatform` only when `candidate is None` (line 4058). `_release_verdict` and `_run_release_spot_check` get the plain `config`, and `certify_command` is reached only off the release path. Findings 2 and 3 are gaps in the wiring.
3. **Is there a simpler set of changes?** No.

**Findings**

1. **Blocking. The recognizer is not strict against code in the file.** Probe file: `import sys`, `import pytest`, then `pytestmark = pytest.mark.skipif(sys.platform == "darwin", reason=...)`. After the mark it has `import _pytest.skipping` and `_pytest.skipping.evaluate_skip_marks = lambda item: None`. pytest ran the test, and it failed. With those two lines removed, pytest skipped it. The reference recognizer left the file out. Only imports come before the mark, and none of the plan's banned names appear. A second file did the same with `from unittest import mock` and `mock.patch("_pytest.skipping.evaluate_skip_marks", ...).start()`. That patch target is a string, so a list of names cannot catch it. Code that the file imports, `-p` plugins in `addopts`, and installed plugins can also change skipping: ordinary runs do not pass `--disable-plugin-autoload`. These cases belong to the same class as the `conftest.py` residual that S3 already accepted. The text, though, says less than the code does. How to close it: do not grow the banned list. Replace "The recognizer is strict" with a description of what it guarantees: the list catches only a file that rebuilds its own marks by the named routes. Widen C3 item 1 to "a `conftest.py` hook, a plugin, or code the file runs or imports at load can change skipping; the recognizer reads only the file's syntax". Name the containment: `certify` lists every left-out path, and release ignores the key. Keep the two planted files from the earlier review.
2. **Non-blocking. Drop `run_command` from "Applied in".** Its only CLI caller (line 4033) passes a release `candidate` and never passes `platform_files`. It is the release path, where the plan says the key is never set. Wiring the key there would be dead code that invites a later leak. The deselect message changes only in `_run_ordinary`'s preparation (lines 2896 to 2912). The release test should check that `ordinaryLeftOut` is absent from the config that `run_command` receives.
3. **Non-blocking. Carry the new key on the run plan.** The plain run reads its tree inside its preparation (line 2896). The fallback canaries later call `_ordinary_roster(plan.tree, config, ...)` with the outer `config` (lines 3042 to 3044 and 3575 to 3576). If the key lives only in a local copy, those calls bring left-out files back. That fails closed: the file is skipped in full, so the canary does not pass. It is still wrong. How to close it: say that the config with the key rides on `RunPreparation` and is used for every later call.
4. **Non-blocking. An emptied canary part fails closed.** `_canary_batch` falls back to another file only when `ordinaryPlatform` is set (line 2830). With no roster, a canary part whose files are all left out gives an empty batch. The run prints "no eligible file", and that host's environment is never accepted. The plan should say whether this outcome is intended.

**What remains uncertain.** I did not run anything on Windows or Linux. I did not check `pending-*.json`. I modelled the banned-name check myself: it matches names, attribute names and imported module names. Signing: nothing beyond the step 2 signing already due.

## Response to the Security Review -- Claude Sonnet 5.5 (author) -- 2026-12-01

All four findings are fixed in place; none rejected or deferred. Operative text is about 1,340 words, over the 1,000 target; the limit statement and the canary test add about 160. I did not cut further, so the reviewer's wording stays intact.

1. **Blocking, fixed.** C1 no longer says "strict". It says the recognizer is a syntax check that catches a file rebuilding its own marks by the named routes, and cannot see code the file runs or imports, a plugin or a `conftest.py` hook; it records the reviewer's probe (a patch of `_pytest.skipping.evaluate_skip_marks` after the mark), declines to grow the banned list, and names the containment: `certify` lists every left-out path and release ignores the key. C3 item 1 is widened to the reviewer's words plus that containment. The two planted files stay. "Not checked" in Shown working names the limit.
2. **Fixed.** `run_command` leaves "Applied in" (release path only); the release test also checks the key is absent from its config.
3. **Fixed.** The config with the key rides on `RunPreparation` and serves every later call, fallback canaries included.
4. **Fixed, by choice.** An emptied canary part would leave a host's environment unaccepted, which is not intended. `_canary_batch` falls back when `ordinaryLeftOut` is set, as for `ordinaryPlatform`; `test_a_canary_part_with_every_file_left_out_falls_back` guards it.

**Disposition**: both plan reviews are answered with no blocking finding open. Status is `ready-to-implement`.

## Code review -- Claude Sonnet 5.5 (Reviewer, code review, ordinary pass) -- 2026-12-02

```
Reviewed commits: bc92f1da (C1), 3d676275 (C2), ca932b9a (C3), 4ff3f1c6 (C2 follow-up)
```

**Tier**: heavy (no Security Review at code review, per "Review rules")
**Findings**: raised, none blocking
**Verdict**: ACCEPT

Conclusion first: the code matches the plan's C1 to C3 wiring, the release paths never see the new key, and the twin is byte-identical. One file that pytest runs is still left out by an alias route, which the plan's named ban was meant to cover; it is a small fix. I read the four commits through `git show`, not the working tree, and loaded the committed `dev/tools/test_graph_run.py` read-only in scratch probes. I ran no graph and no pytest file. C4 (closing runs, Cairn `status` counts, Linux, Windows) has not happened, so those stay unchecked.

**Checked and holding.** `ordinaryLeftOut` is set only in `_prepare_run`, `certify_command` and the `status` branch of `main`, each right after its own `read_worktree`, and only when `ordinaryPlatform` is None (`_with_skip_mark_leftout`). The release paths (`run_command`, `_release_verdict`, `_run_release_spot_check`) are reached before any of those calls and receive the plain config. Later calls in `_run_ordinary` use `plan.config` (lines 3231 to 3233 and 3764 to 3765 of the commit). `_test_paths`, `_named_paths` and `board_report` are untouched, so a named left-out file is deselected, not refused. The stale-acceptance warning reads as the plan words it. A skip-disabled config (`_platform_companions` returns None) leaves nothing out. Probe: with `_SKIP_MARK_BANNED` and the banned-name check disabled, the `sys.modules` and `setattr` after-mark cases flip to left-out; the other nine disputed cases stay listed through the structural rules, as the commit says.

**Findings** (each names what closes it)

1. **A file pytest runs is left out through an alias of `sys`.** Probe file (`/private/tmp/.../scratchpad/p/t_alias.py`): `import os`, `import sys as s`, `import pytest`, the `os.name` skipif mark, then `s.modules[__name__].pytestmark = []`. `_excluded_on_platform` returns True; pytest ran the test and it failed. `_names_a_banned_routine` matches `modules` only when the base is the name `sys` (`test_graph_run.py` lines 1213 to 1216 of the new block), and the store check in `_plain_platform_imports` only watches the reserved names. The plan's rule says a module naming `sys.modules` "anywhere stays listed", so this is the plan's own named route, only aliased. Closes it: match the attribute `modules` on any base (and keep the string-target limit stated), plus one disputed case for the alias in `_DISPUTED`. Not a blocking finding: `certify` lists every left-out path and release ignores the key, the same containment the Security Review accepted for the wider class.
2. **The release-gap test proves less than its name.** `test_a_release_required_file_the_mark_leaves_out_is_still_a_gap` (tests/test_test_graph_port.py, 4ff3f1c6) asserts the key is absent from the three recorded configs, which is the real guard. Its last assertion only checks that the spot check says "certification gaps" and no "PASS"; it does not name `SKIPPED`, and the release run's own exit status (`recorded["status"]`) is never read. Another unrelated gap would satisfy it. Closes it: assert the refusal text names the fixture's tests/test_skipped.py, or reword the comment so it claims only the key-absence guard. The test also appends a fake `open_candidate` to the fixture's copy of `graph_release.py`; say so in a comment, since a reader will assume it is production code.
3. **C1's gate "each case must fail with its refusal removed" is only partly met.** The commit says so. Shown: the banned names (two cases) and the pre-mark rule (two cases). Not shown: the tuple, no-reason, companion, rebound-name, later-import and attribute-store cases, and none of `vars`, `delattr`, `exec`, `eval`, `compile`, `importlib`, `__dict__`, `__builtins__`, `builtins` has a case. The `globals()` planted file is refused by both the banned list and the pre-mark rule, so it proves neither alone. Closes it: either name the cases not shown as an accepted limit in the closeout (plain, with the commit's wording), or add the missing mutation runs; the Maintainer's word on how much is wanted.
4. **README understates when the skip mark applies.** `tests/README.md` (ca932b9a) says "Only a project with no `[tool.test_graph_roster]` table uses this exclusion". `_host_roster` also returns None on a host that is not mac, linux or windows, and then the mark applies even with a roster. Closes it: exact insertion of "or on a host the roster does not cover". The README's other claims (who reads `board_accepted.txt`, what it counts, the roster's whole-file limit) match `certify_command`'s docstring and `_host_roster`.
5. **Observation, not a finding.** The banned list includes the attribute `compile`, so a Windows-only file that uses `re.compile` stays listed (fail-closed: it then runs and skips, so it is never green). The plan names `compile`; no change asked.

**What remains uncertain.** The Cairn `status` counts (a regression guard only), Linux, Windows, and a test of `status` and `certify` with a real roster outside `--cross-platform` are C4 work and were not run. I did not check `pending-*.json` handling or the fixture's own CRLF path beyond the committed tests.

**Closing run (2026-12-02).** Recorded on the Mac graph: 121 test files, 120 green in the approved run plus the one fixed in b0b674902, so every ordinary test file is green at b0b674902; the eight release-only files and the Linux and Windows hosts run at certify.

## Plan costs

Saved Meter report age 400 min. Overall coverage is unknown. Recent attribution recovery was partial. 7870 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| C2 | claude-haiku-5-5 | low | 64 | 699863.34 | 712.2 s |
| C2 | claude-opus-5-5 | high | 4 | 372766 | 712.2 s |
| code-review-C1-C3 | claude-sonnet-5-5 | medium | 1 | 27081.2 | none |
| C3 | claude-haiku-5-5 | low | 11 | 153467.35 | none |
| C1 | claude-haiku-5-5 | low | 19 | 127397.59 | none |
| plan-security-review | claude-opus-5-5 | high | 6 | 292917 | none |
| review | claude-sonnet-5-5 | medium | 1 | 26034.2 | none |

Commits: 15 before the archive commit (changed the plan or name it).
