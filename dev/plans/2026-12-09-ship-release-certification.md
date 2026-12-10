# Plan: Ship release certification in the graph core

**Source proposal**: dev/proposals/archive/2026-12-09-claude-ship-release-certification.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`, `dev/rules/certifying-runs.md`

Heavy tier, as the Decision fixed it. The proposal's body is not the whole scope: the Decision carries two Maintainer notes that change it (see "Scope check"). Read at `21d31fd33` (the proposal was reviewed at `9d162d60f`); nothing was run, and no test has been run for this plan.

## Build summary

An adopter can run `test_graph run --release-spot-check` and `certify --release` because the shipped graph carries its own release certification in `core/release.py`, while Cairn's remaining release checks live in `dev/release/graph_release.py`, which calls the graph and is never called by it.

## Order, and the files shared with the sibling plans

Three heavy plans are being written beside this one. Their proposals are in `dev/proposals/`; their plan files do not exist yet, so I name them by proposal. I read the proposals only; the claims below are my reading of where each would edit.

- **Must land before this plan: the runner fold** (`2026-12-09-claude-fold-runner-execute-steps.md`, standard tier). It rewrites `languages/python/runner.py`, `languages/matlab/runner.py`, `languages/interpreted.py` and possibly `languages/native.py`, and the bytes of `interpreted.py` are in every MATLAB evidence identity (`_INTERPRETED_LAYER` in `graph_release.py` line 570). This plan edits the same runners' `collect` and `receipts` and rebuilds the MATLAB provenance check, so it must start from the files as the fold leaves them.
- **Must land before this plan: the graph trusts the project** (`2026-12-09-claude-graph-trusts-what-the-project-trusts.md`). Its Decision direction gives every runner the same host and release-collection rules (today JavaScript, Julia, R and Rust refuse release collection through `native.begin(no_collect=)` and `Row.refuse_collect`). That decides what `collect` and `receipts` must handle, and it edits `native.py`, `python/runner.py`, `select.py` and `store.py`. Building `release.py` first would move MATLAB-only code that this plan's sibling then rewrites.
- **Not before this plan: the project environment** (`2026-12-09-claude-establish-the-project-environment.md`). Its plan (`dev/plans/2026-12-09-establish-the-project-environment.md`) says the same: no order, shared files `install/_scaffold/config.py` and possibly the module page's twin pair. The one place the two meet is the child environment (`execution_environment` here, a recorded `settings` section there, which that plan limits to the `CAIRN_*` names the graph reads). Whichever lands second adapts; step 5 below names the join so neither plan has to guess.
- **Already live in the tree: the test-coupling build** (`dev/plans/2026-12-09-test-coupling-in-the-test-graph.md`). Its uncommitted edits are in `core/coupling.py`, `core/facts.py`, `languages/scan.py` and four `reader.py` files, with their `templates/` twins. This plan edits none of them. Both plans add or touch lines in `install/_scaffold/config.py` and the lock, so the commits go one after the other; step 1 records the tip before it measures.

Files this plan shares with those plans: `core/store.py`, `core/cli.py`, `core/runner.py`, `languages/native.py`, `languages/python/runner.py`, `languages/matlab/runner.py`, `install/_scaffold/config.py`, `dev/.cairn/cairn-lock.yml`, `dev/modules/test-graph.md` and its `templates/` twin, and `tests/test_test_graph_port.py` (which imports `graph_release`).

## What exists

Read at `21d31fd33`.

- **`dev/tools/graph_release.py`** (851 lines, `wc -l`). The shipped graph reaches it in 18 places: `store._release_support` (line 1666, loads it by file name and refuses when it is absent), the calls in `store.py` at lines 1780 to 1794, 1910 to 1940, 2055, 2111, 3529 to 3544 and 3602, `cli.py` line 219, `python/runner.py` line 235 (`execution_environment`), `collect` and `receipts` in `native.py` (lines 686 to 695) and `python/runner.py` (lines 597 to 612), and docstrings in `core/runner.py`, `core/store.py` and `native.py`.
- **What it holds, from reading** (the plan's first step measures it by line): the committed-candidate identity (`_identity`, `open_candidate`), the exact-checkout check (`_verify_readers`), the loaded-module origin check (`_graph_origins`, `_module_at`, `_import_roster`), the child environment (`execution_environment`), pytest source identity (`_pytest_sources`), skip reading (`_platform_condition`, `_declared_skip`, `_runtime_skips`, `Candidate.accepts_skip`), collection and receipt checks (`_validate_collection`, `_validate_runtime`, `_validate_phases`, `collect_nodes`, `receipts`, `gap_reason`, `verified_acquisition_tests`, `_origin_tree`, `_origin_tests`), and MATLAB provenance and receipts (`_matlab_provenance`, `_matlab_collection`, `collect_native`, `native_receipts`, `_native_passed`, `_source_digest`). Cairn-only parts: the calls into `dev/release/security_check.py` (`_verify_committed_checkout`, `_committed_blobs`, `_git_bytes_at`, `_read_committed_payloads`) and `dev/release/check_release_test_members.py` (`required_files`, `native_marks`, `native_host`, `unmatched`); the required-path list in `_verify_readers` (`tests/security_manifest.py`, `install/_scaffold/install.py`, `dev/release/*`); `mac_required`; the `security`-tier `protected` set; `_REVIEWED_ROUTINE_SKIPS` (two Cairn test nodes); the Python 3.13 rule; and three `CAIRN_*` names in `execution_environment`.
- **Core code that already does the same job**, each to be confirmed by reading in step 1:
  - `select._git_read`, `select._verify_revision` and `select._list_revision` (tree listing with blob ids; it drops the file mode, which release needs, so step 1 says whether to extend it or read the mode beside it) replace the three separate `ls-tree` parses (`_verify_readers`, `_origin_tests`, `security_check._committed_blobs`).
  - `select._read_local_blobs` (over `git_read.read_blobs`) replaces `security_check._read_committed_payloads` and `_git_bytes_at`. Its limit is `facts.SIZE_LIMIT_BYTES`; `verified_acquisition_tests` uses its own 2 MiB and 16 MiB bounds. Step 1 says which bound wins.
  - `select._blob_digest` (already used) and `select._HEX40`.
  - `core/roster.py` (507 lines: tiers, hosts, `release_only`, `certification_files`) and `core/certify.py` (`project`, `green`, `merge`) already own the roster and the verdict projection; release keeps calling them.
  - `languages/native.py` toolchain hashing, for the MATLAB runtime identity.
- **The install lock** is `dev/.cairn/cairn-lock.yml`: JSON after the `#` comment lines, with a `files` list of `dst` and `hash` (`sha256:...`) rows (`install/_scaffold/lockfile.py` `read_lockfile`). Adopters have it; the shipped graph cannot import `install/`, so the core reads it with `json`. Whether Cairn's own lock lists the core files, and whether its hashes match them today, is measured in step 1.
- **Today's refusal**: `store._release_support` prints `refused: release certification is part of Cairn's own tooling and is not installed here`. The usage text in `cli.py` (line 14) and `store.py` (line 18) advertises the option. The module page says the same in "Cairn's own parts" (`dev/modules/test-graph.md` line 279, same text in `templates/modules/default-on/test-graph.md`).
- **Tests that name `graph_release`**: `tests/test_test_graph_port.py` (release fixtures, the `_REVIEWED_ROUTINE_SKIPS` test, a copy of the file at lines 688 to 1036), `tests/test_test_graph_git_reads.py` (plants refused Git reads at five call sites), `tests/contract/test_test_graph_roster.py` (lines 476 to 528: `_import_roster`, `_graph_origins`), `tests/test_native_runners.py` line 991, `tests/check_cairn.py` line 919 and `tests/test_notice_install.py` line 52 (both list it as a tool that never ships).

## The work

One commit per step, exact replacement, the template twin and the lock rows refreshed in the same commit (`upgrade --finalize <path>`). Before each step: declare it (`intent.py stage`) and claim its files, each claim run alone. `dev/tools/_test_graph/core/release.py` and its `templates/modules/default-on/_test_graph/core/release.py` twin are byte-identical, with an `InstallSpec` line in `install/_scaffold/config.py` beside `certify.py`'s (lines 1658 to 1659). New and changed functions carry `Promises:` blocks; a private function called from another file becomes public.

Doctrine surface: `dev/modules/test-graph.md` and its twin (the "Cairn's own parts" section and the paragraph at line 108), `dev/.cairn/base/dev/modules/test-graph.md` (regenerated by the lock refresh, not edited by hand), `dev/release/RELEASE_PROCESS.md` (the Certify step and the spot check), `dev/rules/certifying-runs.md`, and the module docstrings in `core/store.py`, `core/cli.py` and `core/runner.py`. No `docs/methodology/` change, no `AGENTS.md` change.

1. **Measure and place (no shipped file changes).** Record the commit and that the test-coupling edits are or are not committed. Then, in the scratchpad and in this plan's own text:
   - **Split.** For each function in `graph_release.py`, its line count and its class (general, Cairn-only, MATLAB-specific). The proposal's Decision does not rely on a number; this one is the reuse measure the proposal promised.
   - **Reuse.** For each candidate in "What exists", lines removed from the move against lines added to shared code, and whether the bounds and error types match. A candidate that does not fit stays out, with the reason.
   - **A home for every Cairn-only part.** The Maintainer's rule: each part goes in project configuration or a test where one fits, and in Cairn's release step only where neither does; a part that fits none comes back to the Maintainer. My first reading, to be confirmed or changed in this step:
     - *Required paths* (`security_manifest.py`, `install.py`, `dev/release/*`): Cairn's release step. The core requires only its own files and the roster's test files.
     - *Mac must-pass files* (`mac_required`, from `check_release_test_members.required_files`): a per-host list in the roster table in `pyproject.toml`, plus a Cairn test that the list equals what `required_files` computes, so the two cannot drift.
     - *The `security`-tier no-skip rule and the approved-skip rows*: roster-table keys naming the tiers whose files may skip only per listed rows, and the rows (host, node, reason, predicate). The Security Review rule that a row needs approval stays a process rule in `dev/rules/protected-surfaces.md`.
     - *Python 3.13*: Cairn's release step, as a check before it calls the graph. `python -B` stays in the core.
     - *The three `CAIRN_*` names dropped from the child environment*: a roster-table key of names to drop, or, if the environment plan's fixed list lands first, that list.
     - *Native marks* (`check_release_test_members.native_marks`, `native_host`, `unmatched`, used by `accepts_skip`, `collect_nodes` and `gap_reason`): **I have not found a home.** The mark is Cairn's convention (a skip with the exact reason `requires native nt test host`, produced by Cairn's `tests/conftest.py`), and it accepts a skip the generic source-declared-skip rule would refuse, so a check run after the graph cannot supply it. If a configured per-host skip-reason rule plus a Cairn test that every such reason comes from a marked test is not enough, this part goes to the Maintainer with the two options written out, and the plan stops at the step that needs it.
   - **Does `check_release_test_members.py` keep a job?** Its uses today: `tests/conftest.py` (the native reader), `tests/security_manifest.py`, `RELEASE_PROCESS.md` line 204, `layout_catalog.py`, its two test files. The step says whether the shipped graph's roster certification replaces its JUnit comparison, and what remains (probably only the mark reader). The answer goes in this plan; any removal is a separate proposal.
   - **Baseline.** On the Mac at the recorded commit, save `certify --release` output and exit status (read-only; it reads saved receipts and runs no test). If this machine has no usable receipts, the baseline is the release fixtures in `tests/test_test_graph_port.py`, named in the closeout. This is the "same required files, same receipts, same gaps" comparison the proposal asks for.
2. **The core's own candidate checks.** Create `core/release.py` with `open_candidate`, `Candidate` and the general parts, built on `select` and `git_read` as step 1 decided. The core gets its own committed-checkout check and committed-blob read (Decision R2), covering the core's own files and the roster's test files; adopter source outside those is not covered, and the verdict line says so. A project with an install lock gets the core files compared to it, refusing a mismatch; with no lock the verdict says it is exact-tree evidence only, not protection against a changed certifier. The configuration keys from step 1 are read from the committed tree after the checkout check, never from the working tree. With no roster table the roster is every collected test file. Python 3.13 and the `dev/release` imports are gone from the core; `-B` stays.
3. **Receipts and gaps.** Move `collect_nodes`, `receipts`, `gap_reason`, `verified_acquisition_tests` and their validators into `release.py`, with `accepts_skip` reading the step 1 keys instead of `_REVIEWED_ROUTINE_SKIPS` and the mark reader. MATLAB's provenance and receipts (`_matlab_*`, `collect_native`, `native_receipts`) go to `languages/matlab/runner.py`, where its `collect` and `receipts` already belong, unless step 1 shows it adds code; the other native runners get the rules the graph-trusts plan left.
4. **Cut the shipped graph's references.** `store._release_support` and its refusal go; `store.py`, `cli.py` and `python/runner.py` import `core/release.py`. The `release` argument of `collect` and `receipts` is dropped (two implementations: `native.py` and `python/runner.py`) since the module is always present. The usage text stays and is now true. No file under `dev/tools/_test_graph/` or its twins names `graph_release` or `dev/release` afterward. Update `core/runner.py`, `core/store.py` and `core/cli.py` docstrings by exact replacement.
5. **Child environment join.** `python/runner.py` line 235 calls `execution_environment`. Move that function to `release.py` with the generic drop list and the configured names. If the environment plan has landed, take its helper; if not, say in its plan that this one owns the join.
6. **Cairn's release step.** `git mv dev/tools/graph_release.py dev/release/graph_release.py`, then shrink it to what step 1 left Cairn-only: the Python 3.13 and `-B` check, the independent `security_check` checkout verification, the Mac membership comparison and, if kept, the mark reader's membership check. It calls the shipped graph for the verdict and the spot check, and is not imported by it. Build no extension mechanism: no `release.extension` setting and no loader. Update `tests/check_cairn.py` line 919 and `tests/test_notice_install.py` line 52 (the file leaves `dev/tools/`), the install layout rows if `dev/release/` needs one (`layout_catalog.py`, `dev/release/keep.json`; step 1 reads both), `RELEASE_PROCESS.md` and `certifying-runs.md`.
7. **Tests, prose and lock.** The tests in "Shown working"; the module page's "Cairn's own parts" rewritten to say what ships (certification, from the project's own roster) and what Cairn keeps (its release step); `upgrade --finalize` on every touched tracked file. Time the new tests and put the figures in the closeout.

## Scope check

The proposal's goal and its two Maintainer directions stand: generalize the release certification, reuse rather than copy, and leave nothing in `_test_graph` that refers to `graph_release.py`. Two differences from the proposal's body, both the Maintainer's, quoted in its Decision:

- The proposal's item 2 (a project extension) is replaced. The Maintainer: "Well, what I'm thinking is that this graph_release.py would then reside in our release folder", and, to the written summary, "Yes, please." So there is no `release.extension` setting and no loader, and the proposal's item 3 and the `release.extension` bullet of item 4 no longer apply. The Security Review's main target (R1) moves from what a loaded extension can do to what committed configuration can loosen: step 2's keys let a branch's commit change the approved-skip rows and the no-skip tiers, with the same trust as the project's tests. The verdict line must therefore name the policy it applied (the number of approved-skip rows and the no-skip tiers), so a reviewer sees a change.
- The proposal's verdict line "Cairn's security-tier checks were not run" is dropped: the graph no longer knows of Cairn's checks. The line that names what the check covered and did not cover, and the exact-tree-only line for a project with no lock, stay.

Not in this plan and left on the board: removing `check_release_test_members.py` if step 1 finds it unused (it would be its own proposal), and the Windows and Linux hosts (the proposal ran nothing on them).

## Shown working

Proposed paths:
- `dev/tools/_test_graph/core/release.py`
- `templates/modules/default-on/_test_graph/core/release.py`
- `dev/release/graph_release.py`

Tests are updated, not deleted: `tests/test_test_graph_port.py`, `tests/test_test_graph_git_reads.py`, `tests/contract/test_test_graph_roster.py` and `tests/test_native_runners.py` move from `dev.tools.graph_release` to the core module where the code moved, and keep each case they have. New cases, each where a bug would mislead:

- An adopter-shaped tree (no `dev/release/`, no `security_manifest.py`, no roster table) completes `certify --release` and `--release-spot-check` on a fixture project. This is the case LHM hit.
- Cairn's verdict on the recorded commit is the same before and after (required files, receipts, gaps), by the step 1 baseline.
- A changed core file is refused where a lock exists; a project with no lock gets the exact-tree-only line; a lock that does not list the core files is stated, not silently passed.
- A symlinked or differently-committed configuration file is refused; the keys are read from the committed tree, not the working tree.
- A commit that adds an approved-skip row appears in the verdict's policy line.
- A skip in a no-skip-tier file with no row is refused; a listed row is accepted; a skip in a must-pass file never counts as its passing case.
- No file under `dev/tools/_test_graph/` or its twins contains `graph_release` or `dev.release` (one test; it is the Maintainer's stated rule).
- Cairn's release step refuses under another Python version and without `-B`, and fails when the graph's verdict fails.
- The twins are identical and the lock rows match (the existing install and lock checks).

**Independent scientific check.** None named by the proposal and none applies: this is certification code, not a scientific result.

Not run by this plan's author: any test, and any host other than the Mac. Windows and Linux are not read.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
plan's *Scope* must name the doctrine-surface touched (or an explicit
"no doctrine surface").
<!-- cairn:end documentation-tier-home -->

Prose gates: `python tests/check_cairn.py` and `python dev/tools/link_check.py`. The batch tests run on the touched files only, under the testing rule's scoped-run limits.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Internal (Developer role, Sonnet 5.5) -- 2026-12-09

Reviewed at `4572df673`. Verdict: **REVISE**. The shape is right: one core module, Cairn's own checks moved to `dev/release/`, no extension loader, and a baseline taken before any edit. Four findings need a plan change before work starts. I read this plan, the graph-trusts and runner-fold plans, `graph_release.py` (function list), `store.py` lines 1660 to 1675 and the references to `graph_release` under `dev/tools/_test_graph/`, `roster.py`'s header, the install lock and `install/_scaffold/config.py` lines 1650 to 1662. I ran nothing.

**Findings**

1. **The order section is out of date and now contradicts the sibling plans.** It says the graph-trusts plan "must land before this plan" and that the sibling plan files "do not exist yet". Both files now exist. The graph-trusts plan says the opposite: release certification "lands **before** this plan's collection step (step 7)", and its steps 1 to 3 may start first. The fold plan says no other plan has to land before it, while this plan says it must. Followed as written, the two plans wait on each other. Satisfier: rewrite the section against the three plan files: fold first (the graph-trusts plan agrees), then this plan, then the graph-trusts collection step (its step 7). Say which of this plan's steps, if any, need the graph-trusts steps 1 to 3 first (I see none). Update the "Three heavy plans are being written" wording and the shared-file list from the plans' own tables.

2. **The lock comparison is described as protection, but a hostile commit changes the lock too.** Step 2 refuses core files that differ from the install lock, and the plan says that without a lock the result is "not protection against a changed certifier". That implies a lock is protection. The lock and the core files sit in the same committed tree being certified, so a branch that edits `core/release.py` and its lock row passes. The check catches drift (an accidental edit, a half-finished upgrade), not an attacker with a commit. The plan never says which of the two it means. Satisfier: name the attacker for this check. If it is drift, say so in the step and in the verdict line, and keep Cairn's independent `security_check` checkout verification (step 6) as the answer to a hostile commit. If it is meant to be more, say what it compares against (for example a lock read from a ref the candidate cannot move). This is also the plan's first Security Review target; I do not adjudicate it.

3. **Step 1 leaves a hole that steps 2, 3 and 6 build on, and the Maintainer question is deferred.** For native marks the plan says "I have not found a home" and "the plan stops at the step that needs it". But `accepts_skip`, `collect_nodes` and `gap_reason` in step 3 read the mark, and step 2's keys are chosen before step 1 finishes. Execution would stop partway with a half-built core. The project's own rule is that a part fitting neither configuration nor a test comes back to the Maintainer. Satisfier: put the two options in this plan now (a per-host skip-reason key, checked by a Cairn test that every such reason comes from a marked test; or keep the mark reader in Cairn's release step and have the core refuse such a skip unless the step passes it in), with the cost of each, so the Maintainer decides at plan acceptance rather than mid-build. Otherwise split native marks into a later plan and say the first plan leaves `accepts_skip` unchanged for them.

4. **The configurable approved-skip rows are visible only as a count.** The Scope check has the verdict name "the number of approved-skip rows and the no-skip tiers". A commit that swaps one approved row for another changes no count, and a reviewer cannot see which node was excused. The step 1 home for these rows is a committed roster key, so any commit loosens the certifier, which the rule in `protected-surfaces.md` ("a row needs approval") only guards by process. Satisfier: print the rows themselves, or a digest of them, in the verdict line, and add to Cairn's release step (step 6) a comparison of the rows against an approved list kept under `dev/release/`, so a new row fails Cairn's release without a person noticing it. This replaces the count test in "Shown working" with a check that would fail when a row is swapped.

**Smaller points** (fix in the same revision, no separate finding):

- "Shown working" lists nine groups. Three are pins the testing rule discourages: the "no file contains `graph_release`" test is the Maintainer's stated rule and stays, but the "lock does not list the core files" case belongs in the lock-mismatch test as one parameter, and "twins identical and lock rows match" is already the existing install check, so name it and add nothing.
- Step 5 asks "if the environment plan has landed take its helper". The environment plan now exists and its Security Review is running; say that the join waits for it only if it lands first, and which file holds the fixed list, as it did for the other plans.
- The plan says the proposal reached 18 places; I count the same set (store, cli, `native.py`, `python/runner.py`, docstrings). No change needed.

**Foundations**

1. **What already exists?** The plan reuses `select`, `git_read`, `roster.py`, `certify.py` and native toolchain hashing, each to be confirmed by measurement in step 1. Good; the measure is the proposal's promise.
2. **Is the arc complete?** Mostly: twins, `InstallSpec` row, lock refresh, doctrine surfaces and test moves are named. Missing: the order fix (finding 1) and a decision for native marks (finding 3).
3. **Is there a simpler set of changes?** Not materially. If the Maintainer wants a smaller first plan, finding 3 offers one cut (native marks later).

**Checks I did not run**: any step 1 measurement, the existing release tests, `python tests/check_cairn.py`, a planted-input probe, and any host other than this Mac.
