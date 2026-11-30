# Drop a run's result only when a promise it guards changed during the run

**Author**: Claude Opus 5.5 (`claude-opus-5-5`), Implementation
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy. This changes when a pass is recorded as green, so the risk is a false green (a recorded pass for content the test did not check). The graph is not a listed high-risk surface, but its records feed release certification, and `dev/rules/protected-surfaces.md` says to take the Security Review in doubt.
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md

## Decision summary

A graph run should keep every result whose guarded promises did not change while it ran, and drop only the results whose promises did, using the same comparison the graph already uses to decide a saved pass is stale.

**Terms.** The *graph* is `dev/tools/test_graph.py` (the *selector*) and `dev/tools/test_graph_run.py` (the *runner*). A *promise* is what a file declares it does: a `Promises:` list, a guarded function or class, or a `promises:` comment in a declared Markdown file. A test *guards* a promise through its `Guards:` list, its imports and the documents it names. A *result* is one test file's pass, skip or failure. The *snapshot* is the list of every file under the graph's roots, read before tests start. The *canary* is the fixed set of test files run first after an environment change.

**The issue.** Today any changed file voids the whole run: "nothing recorded: the worktree changed during the run". On 2026-11-30 agents' commits of plans and proposals voided several runs whose tests passed. No test guards them. The Maintainer: "The graph is a collection of tests of the promises of individual files", and "It's not that the file in a dependency set changed, it's that the promises changed."

**The change** (choice 1, recommended). After the tests finish, compare the snapshot with the tree as it is now using the selector, `select_tests(before, after)`. Drop each result the selector picks; record all others. An environment change mid-run triggers the canary, and those results wait as pending results; it never discards saved results. Certification is unchanged.

**Two models** (see "Model A or model B"). Model A (choice 1) applies this rule to today's whole-tree snapshots. Model B (choice 6) stores with each result a hash of each promise block it guards and compares hashes. I recommend A now and B later only if its revival condition is met: B needs a design answer from the Maintainer (does a body edit under an unchanged promise block keep its tests green?), and it would not remove the stored file copies, which release certification still reads.

**Costs.** One selector call when something changed; new planted-case tests; the next signing pins the changed runner.

## Context

Measured by reading the code at `f78cf760`.

- **What the snapshot covers.** `read_worktree` (`test_graph.py:889`) returns `tree` and `ids` for every file under every root in `[tool.test_graph]` (`pyproject.toml`: tests, dev, install, release, bootstrap, examples, docs, templates) plus six root files. `ids` holds every path's Git blob ID (Markdown keeps its file type). `tree` holds source bytes for `.py` files and declared Markdown, and only the ID for other files (`test_graph.py:903-912`). The runner reads it once (`test_graph_run.py:2000`).
- **Where the run is voided.** Any path whose ID differs voids the run: `_run_binding_refusal` (`test_graph_run.py:2875-2899`), called after each batch (`:3159`) and at save (`:2974`); certification repeats it (`:2171-2176`). No test in `tests/` checks this message (searched with `git grep -n -F "during the run" -- tests`). modflow_tools' copy has the same check (its tools/test_graph_run.py:2245-2251, read only).
- **What a record binds to.** `merge_run` (`test_graph_run.py:662`) stores the whole snapshot and names it in each record. A record is never matched by file bytes. `board_report` (`:1026`) keeps a record "live" when `select_tests(snapshot, current tree)` does not pick the file; otherwise the file shows `guarded definition changed`, `guard declaration changed` or `own file edited` (`:1120-1150`).
- **How the selector decides "a promise changed"** (`select_tests`, `test_graph.py:2054`): changed definitions compared as syntax trees with docstrings and comments removed (`_changed_definitions`, `:363`; `_strip_docstrings`, `:139`); `Guards:` list edits (`_select_guard_edits`, `:2035`); declared Markdown `promises:` comments (`_read_document`, `:453`); data files a test names or guards (`_select_for_data`, `:1792`); shared setup (`_select_setup_promises`, `:1949`, which also reports `setupReview`). It fails closed: an unreadable declaration selects every guard, or every test (`unverified`, `:2269-2273`); an unparseable module selects all its possible readers (`_opaque_guards`).
- **Precedent.** The runner already withholds single results: "pass withheld for an unverified promise" (`test_graph_run.py:3000-3005`).
- **Environment.** The fingerprint (`environment_fingerprint`, `:1383`) holds dependencies, Python version, programs, the pytest settings hash and the graph table hash. A change runs the canary (`canary_parts`, `:1436`; `_canary_plan`, `:1478`); saved results stay. The plugin file (`test_graph_plugin.py`, loaded by name, `:114`, `:1612`) is not in the fingerprint.
- **Certification** binds to the candidate's commit and exact checkout bytes (`Candidate.verify`, `dev/tools/graph_release.py:219-223`) and refuses local extras.

## Proposal

Choice 1 (model A) has these parts:

a. **Per-result drop.** In the ordinary run path (`_run_ordinary`, `_save_run`), replace the whole-tree comparison with `select_tests(plan.tree, after_tree)`. Drop the results of `selected` and `unverified`, print each dropped file and why, and record the rest at the run's snapshot. A recorded result then claims what the graph already claims when it keeps a pass after an edit.
b. **Fail closed for that result.** Also drop a launched test file whose own bytes changed. Drop every result if the selector raises, a changed `.py` file cannot be parsed, or `setupReview` is not empty (a shared setup edit has no human to decide mid-run).
c. **Canary results.** A dropped canary result counts as not passed, so the environment is not accepted (today's failed-canary path).
d. **Environment changed mid-run** (fingerprint differs at the end). Record nothing as green. Hold the results as pending until the canary passes in the new environment, using the pending state drafted in modflow_tools' proposal "Keep a run's passes when its canary fails" (2026-11-30); this proposal does not define it. Until that state exists in Cairn, keep today's refusal for this case only.
e. **Resume.** When any path changed mid-run, write no continuation record; the next plain run picks dropped files as stale.
f. **Certification unchanged.** `run_command` with a candidate keeps the whole-tree check and `Candidate.verify`; a release still needs the exact committed bytes.

## Rationale

A saved record is only ever trusted through `select_tests`; using it mid-run adds no second definition of "relevant".

**False-green analysis.** A kept result claims the snapshot's content for files whose promises the selector judged unchanged; the test may have read the newer bytes. That is the claim the graph makes for every pass kept after an edit. Two limits, both present today: a file changed and changed back during a run is invisible to both checks, and a test that reads an undeclared document is not selected by a prose edit (`_select_for_data`). Neither widens.

## Model A or model B

The graph does not store promise hashes today. A record names a whole-tree snapshot (`merge_run`, `test_graph_run.py:703`). Copies of the files are kept as blobs, 16 MB in this repository's store (`du -sh`, 2026-11-30). The graph rebuilds old promises from them when it compares.

**What a promise block already is.** `_promise_texts` (`test_graph.py:248`) returns, per unit, the `Promises:` section of the module docstring (`_MODULE_PROMISE_UNIT`) or of a definition (key `<qualified name>#promises`). Each block is isolated per unit, its whitespace collapsed to single spaces, and line endings normalized first (`_normalize_newlines`, `:103`). `_module_definitions(..., promises=True)` (`:318`) hashes each block with SHA-256 over that text. It hashes each definition body separately (key `<qualified name>`), and each `@` module unit too. A declared Markdown block is the one normalized `promises:` comment (`_read_document`, `:453`). A test's guard block is `_guard_declaration` (`:2006`): two sets, which need sorting before hashing.

**Stability, measured.** Block hashes are hashes of text, so they do not depend on the Python version. Body and `@` unit hashes are hashes of `ast.dump` output, which does: for `def f(x): return x`, Python 3.12.9 prints `posonlyargs=[]`, `decorator_list=[]` and `type_params=[]`, and 3.13.13 omits them (run 2026-11-30 on this Mac). Stored body hashes would turn every result stale after an interpreter upgrade. That is safe but costly. Model A never stores them, so it never has this problem: it hashes both sides with the same interpreter at comparison time.

**The design question for the Maintainer.** Today a body edit inside a function whose promise block is unchanged selects that function's guards and their direct callers' guards (`_unit_guards`, `:1724`; `_spread_guards`, `:1677`).
- **Reading 1:** a result's hash covers its promise blocks **and** the bodies they promise about. A body edit still makes those tests stale. This keeps today's behaviour, and B becomes a stored form of A.
- **Reading 2:** only the blocks count. A body edit under an unchanged block keeps its tests green. That makes every code change that leaves its docstring alone invisible to the graph: a false green by design.

I recommend reading 1.

**What else B needs.**
- **The set of blocks per result.** To store the blocks a result guards, the runner must invert the selector for each test: guard lists, imports, one level of callers, fixtures, data names and broad folders. If that inversion is written separately, it is a second definition.
- **Format change.** Board format 9 becomes 10 (`FORMAT`, `test_graph_run.py:94`; shape rules in `_valid_board`, `:297`). Older checkouts refuse a newer board (`_reject_newer_board`, `:506`), so every worktree sharing a store, modflow_tools' included, must update together.
- **Blobs stay.** Release receipts (`recover_legacy_snapshots` and `verify_snapshot_code`, `dev/tools/graph_release.py:528`, `:627`) and the guard-history check (`_guard_overlap`, `test_graph_run.py:640`; `guard_history_may_overlap`, `test_graph.py:2020`) still read snapshots and blobs.
- **Signing.** More pinned files change (`test_graph.py`, `test_graph_run.py`, likely `test_graph_certify.py` and `graph_release.py`).

**Revival condition for B.** Store size or comparison time becomes a measured problem, or the Maintainer wants promise-level records for reporting.

## Alternatives considered

2. **Compare only the launched tests' file guards and imports.** Rejected: it invents a second dependency rule beside the selector and would miss callers and data files.
3. **Compare only code and declared files.** Simpler, but drops results on comment-only edits and misses tests that guard a `docs/` file.
4. **Keep today's rule; run from a clean detached worktree.** Doing nothing costs reruns (several on 2026-11-30); a worktree per run costs setup on each host.
5. **Add the plugin to the fingerprint** (independent of 1-4). The plugin decides how outcomes are collected (`fold_results`, `:1753`), so a plugin change can change what every pass means, yet only `tests/test_test_graph_port.py` guards it. Adding a hash of `test_graph_plugin.py` to the fingerprint would run the canary after a plugin change. It never voids. I recommend it as a separate small choice; it changes the fingerprint, so every host runs one canary.
6. **Model B**, above: a stored hash per promise block. Deferred with its revival condition; needs the reading 1 or 2 answer first.

## Documentation / doctrine surface

`dev/rules/testing.md` gains one sentence on mid-run edits. `docs/methodology/` is untouched.

## Evidence / verification plan

### Tests required

New cases in `tests/test_test_graph_port.py`, each a test in the fixture repository that edits a file while it runs:

- an unguarded plan edited: all results recorded;
- a comment-only edit in a guarded file: recorded;
- a guarded definition edited: that result dropped, others recorded;
- a promise declaration (`Guards:` or `promises:`) edited: dropped;
- a declared document edited: its guards dropped;
- an unparseable dependency written: every result dropped;
- the environment changed (pytest settings): nothing green; canary required next run;
- certification with an unrelated file changed: still refused.

Runner tests run with plain `pytest` (`dev/rules/testing.md`).

### Examples / smoke checks

`python tests/check_cairn.py`.

#### Security preflight — five questions, answered in writing

- **S1.** The decision reads the snapshot and the tree after the run, both from the worktree; the tests can write that tree, so a test can change what is compared. That holds today.
- **S2.** The planted cases above; mutation: drop nothing, and the guarded-definition case fails.
- **S3.** `run` and `run --files`; input: every file under the roots.
- **S4.** Selector error, unparseable file, setup edit: all results dropped. Environment change: pending, never green.
- **S5.** A test that edits and restores a file leaves no trace (as today). Closed by the selector's enumeration, not by construction.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

A green that a clean rerun turns red after a mid-run edit; or the selector call taking seconds on every run.

## Scope delta

N/A: opening text.

## Sequencing and signing

The plan for `2026-11-30-claude-bring-modflow-tools-graph-features-into-cairn.md` also edits `test_graph_run.py`; this plan starts after its implementation lands. modflow_tools adopts Cairn's runner as shipped and makes no edit of its own. The next signing pins every non-test `dev/tools/*.py`; it should follow both plans.

**Not checked.** I ran no tests and no selector timings. I did not read the plugin in full or check lazy imports during a run. For model B I compared `ast.dump` on one snippet on macOS only; I did not check `ast.get_docstring` across versions, or Windows and Linux, and I did not design the per-test inversion.

## Assurance path

**Assurance path**: high-assurance (changes what evidence the graph accepts).
