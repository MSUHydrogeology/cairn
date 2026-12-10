# Plan: Record the graph status at release

**Source proposal**: dev/proposals/archive/2026-12-10-codex-green-graph-release.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-10
**Rules that apply**: [Certifying runs](../../rules/certifying-runs.md), [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Build summary

Make `certify --release` and `run --release-spot-check` work from ordinary graph results, remove the per-test certification records and `run --certification`, and retire `graph_release.py`.

The Decision fixes the outcome. The two existing commands keep their names. `certify --release` reads the ordinary graph results for the host's whole release roster and runs only the stale release-only files. `run --release-spot-check` reruns a shuffled tenth of the host's green files and writes nothing. The security-tier skip rule stays: an ordinary result now saves each skipped case's name with its reason and source, and the cut checks those with the existing release skip check. This must land before the 0.11.0 tag.

## What exists

I read the code at `c2a3f1907`. The graph core and its shipped twin under `templates/modules/default-on/` are byte-identical; I compared `cli.py`, `store.py`, `release.py`, `certify.py`, `roster.py` and the Python runner and plug-in with `cmp`.

- **The release verdict.** `store._release_verdict` projects a release verdict over `Candidate.files` through `certify.project`. It admits a file only with a saved receipt that `release.gap_reason` accepts. `release.open_candidate` already verifies the exact checkout (`ExactTree`), reads the roster policy, the native marks and the host roster, and compares loaded graph modules with the lock (`lock_report`). For Mac, `Candidate.files` is every test file, release-only files included.
- **Receipt acquisition.** `store.run_command` is now only reached with a candidate (`cli._store_command` calls it only then). It runs named files in the release launch, records the ordinary outcomes through `merge_run`, and also writes receipts under the store's `certification` key. Its `--full` start (`CAIRN_FULL_SUITE`) and `--collect-roster` path exist only for receipts. The runner interface's `collect` and `receipts` hooks, `release.receipts`, `collect_nodes`, `_validate_collection`, `_validate_runtime`, `_validate_phases`, `gap_reason`, `verified_acquisition_tests`, `origin_tests`, `committed_source_digest`, `certify.merge` and the MATLAB and native `collect`/`receipts` functions feed only receipts.
- **The release launch.** `runner.start_pytest(certificate=True)` starts a serial pytest with `-B`, `-p no:cacheprovider`, `--disable-plugin-autoload`, the controlled release environment and the plug-in flag `--graph-certification`. `tests/conftest.py` reads that flag to allow 40 files instead of 10. The plug-in shuffles cases by `--graph-shuffle-seed` only inside that launch's state. This launch keeps the checkout free of bytecode and cache files, so `ExactTree` still passes after a run.
- **Ordinary results.** `classify_file` gives `{'outcome', 'skipped'}`; a pass means at least one case passed and none failed. The plug-in's ordinary output already holds each case's final outcome, so the skipped case names are known. Its `pytest_runtest_makereport` wrapper attaches the skip source (`{'kind': 'mark'}` or the calling line) to every report, and `pytest_runtest_logreport` reads the skip reason, but only the release launch saves either. A saved record must have exactly the keys `key`, `commit`, `seq`, `skipped`, `seconds` and `worktree`, so a graph that adds a field would read as malformed to the current format-12 code.
- **The skip rule.** `Candidate.accepts_skip(node, reason, phase, observed)` applies the current rule to one case. A case with a `native` mark is accepted only on the other host, from a setup-phase mark skip with the native reason. Mac must-pass files accept nothing else. A no-skip-tier file accepts another skip only through an approved-skip row whose predicate matches the committed source. `tests/test_test_graph_port.py::test_release_skip_requires_same_case_active_condition_and_phase` covers it.
- **The spot check.** `_run_release_spot_check` requires a passing release verdict, samples a seeded tenth of `Candidate.files`, launches with the shuffle seed, and compares each file's cases with its receipt. It writes nothing. The ordinary `run --spot N` leaves release-only files out and records its results.
- **The wrapper.** `graph_release.py` in `dev/release/` checks Python 3.13, `-B`, the checkout root, the origins of the modules it imports, the existence and file mode of the release readers, the Mac must-pass list against the security family, and the reviewed policy digest `f4685af7…`. `tests/test_security_marker.py::test_mac_must_pass_roster_matches_the_independent_security_family` also makes the must-pass comparison. Only the wrapper checks the Python version and the digest. The graph's own `lock_report` and `ExactTree` already cover the graph modules' origins and the checkout. The wrapper's other reader checks guard modules that only the wrapper imports.
- **Startup.** `dev/tools/test_graph.py` restarts `certify` and `run` under the worktree's bound interpreter when another interpreter started it, but the restart drops `-B`. `open_candidate` then refuses the restarted command. The wrapper avoided this by calling `main` itself.
- **Store format.** `FORMAT = 12`. A writer converts format 11, which v0.10.1 writes, keeping a backup. Format 12 has not shipped.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `release.skip_gap(candidate, path, record)` | New public function. Promises: return an empty string when every saved skipped case of a no-skip-tier file is one `accepts_skip` accepts and a must-pass file kept a passing case; otherwise name the gap. A record that counts skipped cases but saved no details, such as a file that skipped itself at import or a non-Python result, is a gap. Nothing reads saved skip details today, so it is new; it reuses `accepts_skip` unchanged. |
| `roster.release_policy` | Extended. Reads an optional `release_python` (`"3.13"` form) into the policy and its digest. Absent, the policy and digest stay as they are. |
| `release.open_candidate` | Extended. Refuses an interpreter whose major and minor version differ from the policy's `release_python`. |
| `certify.merge_outcomes` | Extended. Saves a result's skip details with its record. |
| `runner.fold_results` (Python) | Extended. Returns each file's skip details beside `outcome` and `skipped`. |
| `store._release_verdict` | Private, rewritten. Read-only release verdict from ordinary results. |
| `store._run_release_spot_check` | Private, rewritten. Samples green files, release-only included, runs shuffled and writes nothing. |
| `store.run_command` | Reduced to the release run of named files: no receipts, `--full` start or roster collection. |
| `store._convert_format` | Private; replaces `_convert_format_11`. One job: convert format 11 or 12 to 13. |
| `plugin._skip_details` | Private. One job: build one skipped case's outcome, phase, reason and source from its reports. |

## The work

Do the code in chunks 1 to 4 on both twins at once, with the shipped copy byte-identical. Refresh the changed lock rows in `dev/.cairn/cairn-lock.yml` so `python install/verify_integrity.py --target .` says OK; `certify --release` refuses a stale row for a loaded graph module.

1. **Save skip details with ordinary results.** In `languages/python/plugin.py`, save each skipped, `xfailed` or `xpassed` case's outcome, phase, reason and skip source in every launch, ordinary and release. Remove the release-only facts that fed receipts: phases, runtime origins, conftests and the collection lists. Keep the release launch state the shuffle and `tests/conftest.py` use; do not edit `conftest.py`. Check that the skip source and reason reach the controller from `-n` workers; if they do not, carry them in the worker's own report. In `runner.py`, accept the new results key, return each file's details from `fold_results`, and drop `initial`, `collect` and `receipts`. In `core/certify.py`, have `merge_outcomes` save the details and remove `merge`. Document the new fold field in `core/runner.py`, and remove `collect` and `receipts` from it and from the MATLAB runner, `languages/native.py` and the C, C++, Fortran and Java runner notes. Search for each removed name before deleting it.
2. **Store format 13.** In `store.py`, set `FORMAT = 13` because format-12 code would misread the new field. Accept an optional details map on a record: it is bounded, its cases belong to the record's file, and its count equals `skipped`. Convert format 11 and format 12 on the next write with the existing backup and read-back checks. Conversion drops the `certification` key, and it drops a Python file's pass or skip record that counts skipped cases, because that record cannot name them; that file shows stale and the next ordinary `run` refills it. Remove the remaining `certification` key handling, including the preserve check in `_save_run`. Remove the graph's receipt start with `CAIRN_FULL_SUITE` from `store.py` and `runner.py` only; the variable stays for `tests/conftest.py`, `dev/tools/remote.py` and the tests.
3. **`certify --release`.** Split the work in two. `_release_verdict` stays read-only and runs over `Candidate.files`:
   - A file must be green.
   - A file outside the no-skip tiers may also pass as skipped or failed when `tests/graph_accepted.txt` names it, as plain `certify` allows.
   - A no-skip-tier file must be green or skipped, every saved skipped case must pass `release.skip_gap`, and `graph_accepted.txt` never admits it. A file that skipped itself at import has no case name and saves no details, so it is a gap.
   - A Mac must-pass file must be green.
   - The environment must be one the graph accepted, as now.
   
   It prints the candidate, host, Python, policy digest, lock note, counts and each gap with its reason, and lists the accepted skips by case. Before the verdict, `certify --release` runs the host's release-only files that are stale through the reduced `run_command`: named files, release launch, exact-checkout and environment rechecks, canary handling, ordinary `merge_run`. It does not run a failed or skipped release-only file, or any ordinary stale file; it reports them. Over the named-run limit it runs nothing and names the files. In `cli.py`, remove `--certification` and `--collect-roster`, and say in the `certify --release` help that it may run release-only files.
4. **`run --release-spot-check`.** Require a passing `_release_verdict`, run read-only. Sample a seeded tenth, rounded up, of the files in `Candidate.files` that are green, release-only included. Launch each backend's sample once in the release launch with the shuffle seed, as now. The check passes only if every launch exits 0 and every sampled file folds to a pass. A no-skip-tier file must also pass `skip_gap` on the fresh details. Keep the environment recheck before and after execution. The case-list comparison goes, because receipts go. Write nothing.
5. **Python 3.13 and the policy digest.** Add `release_python = "3.13"` to `[tool.test_graph_roster]` in `pyproject.toml`; `open_candidate` refuses another version for both commands. Add a test to `tests/test_security_marker.py`, beside the must-pass comparison, that compares `release_policy(...)["digest"]` with the reviewed value. The value changes from `f4685af7…` only by the new key; record the new value in the test and show the policy diff in the commit body. Release Step 6 already reads `pyproject.toml` changes between tags. Check with `test_graph.py select` that a policy edit selects that test; add a guard line if it does not.
6. **Restart with `-B`.** In `test_graph.py` and its twin, pass `-B` to the bound interpreter when the starting interpreter had it.
7. **Retire the wrapper.** Delete `graph_release.py` from `dev/release/` and remove it from `_OWN_ONLY_SCRIPTS` in `tests/test_notice_install.py`. It never shipped, so no retirement row is needed. Each of its checks has a home: Python 3.13 in chunk 5; `-B` and the exact checkout in `open_candidate`; graph module origins in `lock_report`; must-pass membership in `tests/test_security_marker.py`; the digest in chunk 5. The independent second check of the checkout (`security_check._require_checkout_root` and `_verify_committed_checkout`) stays in release Step 3, where `security_check.py --bandit` and `--cut-sweep` verify the candidate's HEAD and bytes in the cut clone. The check that the release and select modules come from one graph is covered by `lock_report`, which refuses any graph module loaded from outside the checkout. Its checks of readers it alone imported retire with it.
8. **Documents.** These are the doctrine surfaces.
   - [Release procedure](../../release/RELEASE_PROCESS.md) Steps 2.5, 2.5.1 and 2.5.2: run `python -B dev/tools/test_graph.py certify --release` and `run --release-spot-check` in a clean worktree at the candidate, and record each host's verdict. Keep the independent gates and the Mac skip sentence.
   - [Certifying runs](../../rules/certifying-runs.md) "Certify at a cut" and "Spot check at a cut": the same commands and what each reads, runs and writes. Say that a saved result is keyed by the file's inputs, not by the interpreter that ran it, so an earlier green result counts at the cut; the Python check covers the certifying process only. Name release Step 3 as the home of the independent checkout check. This is a deliberate rule change; put the `prose_diff.py` output in its commit.
   - The module page [`dev/modules/test-graph.md`](../../modules/test-graph.md) and its byte-identical twin `templates/modules/default-on/test-graph.md`: the runner hooks, "Release certification", `release_python`, and the format 13 conversion.
   - [`CHANGELOG.md`](../../../CHANGELOG.md), 0.11.0 section: the highlight line, the "release certification for your project" entry and the format conversion sentence.
   - [`tests/test_python_floor.py`](../../../tests/test_python_floor.py) docstring: drop the `run --certification` instruction.
   
   Leave the saved merge base under `dev/.cairn/base/` to the lock tooling.

## Scope check

The same as the proposal as modified by the Decision. The Maintainer wrote: "I'd rather change nothing", "we want those certification files to go away", and "I approve the proposal as modified and discussed here." Five points follow from the Decision rather than adding scope:

- The spot check drops its comparison of collected cases with a receipt. The Decision says it "samples from all green files with no records needed". A file that now collects fewer cases still passes if it passes.
- Saving each skip's reason and source, beside its name, lets the cut reuse `accepts_skip` unchanged. This keeps the no-skip tier, the must-pass list and both approved-skip rows exactly as reviewed, so no protected-surface cut applies.
- `certify --release` now runs tests: the stale release-only files, as the Decision says. Plain `certify` still runs none.
- The store moves to format 13. Converting drops Python skip-bearing records once. Before the first cut run on each host, count the files that become stale from that host's store and get the Maintainer's approval if the refill is over ten files.
- The `-B` restart fix is needed for the direct command to work once the wrapper is gone.

The plan adds one public name, `release_python`, as the home the Decision requires for the Python 3.13 check. It adds no new command.

## Shown working

Use the existing fixtures and adapt the tests named here; add no other permanent test.

- Rewrite `tests/test_test_graph_port.py::test_documented_release_verdict_keeps_only_complete_named_receipts` on its disposable roster with ordinary and release-only files. Show that `certify --release` reuses a green release-only result, runs a stale release-only file and records it, and reports a stale ordinary file without running it. A no-skip-tier file with a skipped case that has no native mark is a gap. The same file passes when the case's mark names the other host. A must-pass file whose cases all skipped is a gap. A no-skip-tier record that counts skips but holds no details is a gap.
- Keep `test_release_skip_requires_same_case_active_condition_and_phase` as the check of `accepts_skip` itself.
- Adapt `test_release_spot_check_runs_only_the_rounded_seeded_sample` so the seed selects a release-only file. Show the cases run in seeded order, a failing sampled file fails the check, and the store bytes are unchanged afterwards.
- Adapt `tests/test_test_graph_store.py::test_format_11_graph_converts_on_write_and_keeps_its_results` and the certification-key cases. Formats 11 and 12 convert to 13 with a backup. The `certification` key and Python skip-bearing records go; other records stay.
- Remove the receipt-only sites from `tests/test_test_graph_git_reads.py`, keeping the spot-check refusal. Update the `run_command` call in `test_a_failed_write_preserves_saved_evidence`.
- Run the new digest test and the must-pass comparison in `tests/test_security_marker.py`. Check the Python-version refusal and the `-B` restart once each with a disposable probe.
- Run each changed test file through `python -B dev/tools/test_graph.py run --files ...` under Cairn's Python 3.13. Get the Maintainer's approval first for a named Python run over ten files. Run the claim, link, snippet and neutrality prose gates and `python install/verify_integrity.py --target .`.

The real `certify --release` and spot check on Mac, Linux and Windows are release Step 5, tracked as the release wait, not steps of this plan.

<!-- cairn:slot acceptance-doc-tooling -->
  Cairn's doc surface is mostly hand-authored Markdown read on GitHub;
  the doc tooling is drift-prevention, not generation:
  - **Snippet-sync** — `python dev/tools/sync_doc_snippets.py` pulls
    fenced blocks from runnable example sources into docs; update the
    source, then run the sync (never hand-edit a synced block).
  - **Prose-integrity gate** — `python tests/check_cairn.py` resolves
    every internal Markdown link / anchor and every claim-path; it is
    the doc smoke for any Markdown change.
  - **Link check** — `python dev/tools/link_check.py` for the broader
    cross-reference sweep.
  There is no schema-render generator; a plan that introduces one names
  its source + render command here.
  <!-- cairn:end acceptance-doc-tooling -->

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates for prose. Keep canonical runtimes and standing project checks in their
existing homes.


<!-- cairn:end verification-commands -->

## Plan review -- Claude Sonnet 5.5 (Internal Reviewer) -- 2026-12-10

No blocking defect; fold in the three items below before or during implementation. I read the plan at `314b0d2c8`, `AGENTS.md`, the review rules, the proposal's Decision and reviews, `core/certify.py`, `store.py` (format and conversion), `release.py` (`accepts_skip`, `gap_reason`, `open_candidate`), the Python plug-in and `fold_results`, `graph_release.py` in `dev/release/` and release steps 2.5 to 2.6. I confirmed with `cmp` that the seven core files named are byte-identical to their shipped twins. I ran no tests, because this is a plan review. I did not verify that skip source and reason survive xdist serialization; the plan already assigns that check to chunk 1, and I expect it to work because xdist copies a report's attributes.

1. **Name what a module-level skip does.** A file that skips itself at import has no case id, so `accepts_skip` cannot match it: it needs a path and a case name. Say in chunk 3 that a no-skip-tier file whose outcome comes from a collection skip is a gap, and say what the details map holds for it (nothing).
2. **Say what a missing details map means.** A record with `skipped` above zero and no details (a non-Python backend, or a record from before format 13 that conversion did not drop) must make `skip_gap` name a gap for a no-skip-tier file, not pass it. State that in the `skip_gap` promise and test it once.
3. **Complete the wrapper's check list.** The wrapper also calls `security_check._require_checkout_root` and `_verify_committed_checkout`, a second and independent check of the checkout, and requires that the release and select modules share one graph. Chunk 7 maps its checks to new homes but omits these. The Decision keeps the independent scans in release Step 4, which both run through `security_check.py`. Say so in chunk 7 and in the "Certify at a cut" rule, so the retired check has a named home.

Smaller notes:

- The conversion makes every Python file with a recorded skip stale on each host, and the plan says it has not counted them. The protected tiers alone hold about 39 Mac files. Count them from the stores before the first cut run, because refilling over ten files needs your approval.
- `CAIRN_FULL_SUITE` stays in use by `tests/conftest.py`, `dev/tools/remote.py` and many tests. Remove only the graph's receipt start (`store.py` and `runner.py`), not the variable.
- A result is keyed by file inputs, not by the interpreter or launch, so a green release-only result recorded by an earlier ordinary run counts at the cut. That is the Decision's trade ("a green graph certifies"); the plan's note that `open_candidate` refuses a wrong interpreter covers only the certifying process. Say this in the rule so no one reads it as stronger.

**Foundations**

1. **What already exists?** Planned symbols reuse `accepts_skip`, `merge_run`, `ExactTree`, `lock_report` and the existing format-11 conversion. `skip_gap` and `release_python` are new and I found no existing equivalent; the plug-in already computes the skip source and reason that the release launch alone saves.
2. **Is the arc complete?** Mostly: callers, twins, lock rows, tests and documents are named. Items 1 to 3 above are the gaps. The `dev/PLANNING.md` row belongs to the board, not this plan.
3. **Is there a simpler set of changes, including fewer tests?** I found none that keeps the case-level skip rule and drops receipts; the plan already adds no permanent test beyond the digest check.

**Briefing for the Maintainer.** The plan does what the Decision says and the code claims I checked are true. Fold in the three items, count the files that conversion makes stale, and implementation can proceed.

## Response to plan review -- Claude Opus 5.5 (Implementation) -- 2026-12-10

I accepted all three findings and the smaller notes and folded them into the plan above.

1. A file that skips itself at import has no case name and saves no details; `skip_gap` names it as a gap for a no-skip-tier file (chunk 3 and the planned symbol).
2. A record with skipped cases and no details is a gap, never a pass. The `skip_gap` promise says so and the rewritten release verdict test checks it once.
3. Chunk 7 and the "Certify at a cut" rule now name release Step 3 as the home of the wrapper's independent checkout check, and `lock_report` as the home of the one-graph check. The review placed the scans in Step 4; they are in Step 3, "Run the security scans in the cut clone".

The smaller notes are in chunks 2 and 8 and the Scope check: `CAIRN_FULL_SUITE` stays as a variable, the rule says results are keyed by inputs, and the stale count is taken per host before the first cut run.

## Implementation closeout -- Claude Opus 5.5 (Implementation) -- 2026-12-10

It works on the Mac. `certify --release` runs the host's stale release-only files and gives its verdict from ordinary results; `run --release-spot-check` reruns a seeded, shuffled tenth of green release files and writes nothing; receipts, `run --certification` and `graph_release.py` are gone. Commits: `ea6d7df17` (code, twin, lock, tests, policy), `69a7c9180` (documents and the rule change), `f85b4572a` (private entry name, one results fixture). The eight changed test files are green in this checkout's graph under Python 3.13.13, recorded at `f85b4572a`: 361 of 362 cases passed in the first run at `69a7c9180`, then 204 passed in the rerun of the three files it left stale. No Linux or Windows run was made; release Step 5 covers them.

Planned symbols checked: every planned symbol is present. Unplanned names are all private: `store._certify_release` (the `certify --release` entry; first committed public as `certify_release`, renamed in `f85b4572a` to keep `release_python` the only new public name), `store._release_gap`, `store._without_unnamed_skips`, `store._valid_skips`, `runner._with_skips` and `plugin._skip_report`. No existing helper does their jobs.

Checks named in the plan:

- Chunk 5's `select` check: `select` reports `pyproject.toml` as "not analyzed" for any edit, so a policy edit selected nothing. I added `- pyproject.toml` to the Guards of `tests/test_security_marker.py`; the file's result key now includes it, so a policy edit turns the digest test stale and certification needs it rerun. The new digest is `d0c7d27d…`; the old policy still gives `f4685af7…`.
- Probes in a disposable clone at `69a7c9180`: under Python 3.12.9, `certify --release` refused with "the release policy requires Python 3.13" (status 2). Started with 3.12 and `-B`, it restarted under the bound 3.13 and passed the `-B` check; no `__pycache__` appeared. That clone, `/private/tmp/claude-501/s/527265470736/scratchpad/probe-clone`, holds the probe's graph results, so I left it in place.
- `-n` workers: an ordinary `run -n 2 --files tests/security/test_code_map.py` at `97e2abfc6` saved all four Windows-only skips with phase `setup`, reason "requires native nt test host" and source `{'kind': 'mark'}` (36 passed, 4 skipped).

I changed the plan review's citation of the deleted wrapper to its bare name, as in the two citations of mine, so `claim_check` passes; the meaning is unchanged.

Remaining: before the first cut run on each host, count the files the format conversion leaves stale (every Python file whose saved result counted skips) and the release-only files `certify --release` will run; a store that never recorded release-only files runs all of them, up to the batch limit. Home: release Step 5, board row "Verify the affected v0.11 test files on Mac, Linux and Windows".
The collect-only launch support that lost its caller is removed in `97e2abfc6` (code review finding 2).

## Code review -- Claude Sonnet 5.5 (Internal Reviewer) -- 2026-12-10

**Verdict: REVISE.** One real defect: the release verdict crashes on an approved all-skipped protected file. The rest of the change reads sound. I read `ea6d7df17..b42b01f14` (store, release, plug-in, runners, twin) and compared the twin with `cmp`; every changed core file matches its shipped copy. I did not run the graph or any test suite. I ran one probe of `_release_verdict` with stubbed inputs, in the scratch folder.

1. **Crash in `store._release_verdict` for a protected file whose cases are all skipped (must fix).** `_release_gap` sends a protected file in state `skipped` to `release.skip_gap`. When every saved skip is approved, the gap is empty and the file lands in `projection['rows']`. The print loop then handles each non-green row as an accepted skip and reads `accepted[path]` (`store.py` line 3518). `graph_accepted.txt` never admits a protected file, so the key is missing and the command dies with an uncaught `KeyError`. The `except` above it does not cover this line. I reproduced it with a protected file in state `skipped` with one approved skip: `KeyError: 'tests/x.py'`. Effect: at the cut, an approved all-skipped security-tier file ends `certify --release` with a traceback and no verdict. Satisfier: print `accepted skipped` only for files outside the protected and must-pass sets, and list protected files' saved skips as the green branch does; add one case to the release verdict test with a protected all-skipped approved file (code plus guard).
2. **Dead runner options have no home.** The closeout leaves `collect_only`, `refuse_collect`, `native.refuse_collect` and the MATLAB collect-only path with no core caller and "Home: none yet". They are still in `core/runner.py`, `languages/interpreted.py`, `languages/python/runner.py`, `languages/native.py`, `languages/build.py` and `languages/matlab/runner.py`. The plan removed `collect` and `receipts` for the same reason. Satisfier: remove them in this plan, on both twins, after searching each name; or the Maintainer names a row that keeps them. Adopters are few now, so I recommend removal.
3. **The `-n` worker path is shown only by a unit-level check.** The closeout says no graph run has saved a skipped case from workers, because the conversion dropped every skip-bearing Python record. The plan's own chunk 1 asked for this to be checked. Direct serialization evidence is reasonable, but no run through the public `run -n` shows details in the saved record. Satisfier: one ordinary `run` with workers on a file that skips, with the saved `skips` shown in the closeout. I did not run it.
4. **Observation, no action.** A saved green result is keyed by file inputs, not by the interpreter, so a Python 3.12 result can count at the cut; the Python 3.13 check covers the certifying process and the spot-check launch only. The Decision and the rewritten "Certify at a cut" rule say this plainly, and the spot check reruns a tenth under 3.13, so I accept it as the stated tradeoff.

What I tried to break and could not: the old skip policy versus the new (`skip_gap` is stricter on unnamed and expected-failure skips, never looser); a format 11 or 12 record converting into a pass without names (`_without_unnamed_skips` drops it and the file shows stale); a non-Python backend record (left as is, and not in the protected tiers); the release-only run's limits (over the batch limit it runs nothing and names the files); the spot check writing nothing (it never calls `merge_run`). Not checked: Linux and Windows hosts, and the lock row refresh beyond the plan's `verify_integrity` claim.

Planned symbols checked: all planned symbols present. Unplanned private names the closeout lists (`_certify_release`, `_release_gap`, `_without_unnamed_skips`, `_valid_skips`, `_with_skips`, `_skip_report`) have no near-copy that I found; no changed public function lacks a `Promises:` block that its old version had, and none is called from outside its module while named private.

## Response to code review -- Claude Opus 5.5 (Implementation) -- 2026-12-10

All three findings are fixed in `97e2abfc6`; finding 4 needs no action.

1. The verdict's print loop now lists a no-skip-tier or must-pass file's saved skips and keeps the "accepted" line for other files, so an all-skipped approved security file gives a verdict, not a `KeyError`. The release verdict test gained that case: a no-skip-tier file whose cases all skip by a mark naming the other host passes and lists each skip.
2. Removed on both twins after searching each name: `native.refuse_collect`, `begin`'s `collect_only` and `no_collect`, `Launch.collect_only`, the request's `collect_only` key and its report branch, `interpreted.Row.refuse_collect`, the `collect_only` parameter of the interpreted, build and Python runs and `start_pytest`, and the MATLAB request field, report check and driver branch. The runner notes, `core/runner.py`, the module page and its twin, and five test files are updated. `tests/test_broad_run_guard.py` still names pytest's own `--collect-only`, which is unrelated.
3. An ordinary `run -n 2` on `tests/security/test_code_map.py` saved its four Windows-only skips with their details; the closeout shows them.

Checks (Mac, Python 3.13.13, graph runs at `97e2abfc6`): the five changed test files are green (381 cases); `tests/test_reference_model_graph.py`, which runs the changed MATLAB driver through the installed graph, passed in 253 seconds; `verify_integrity` OK; the twins are byte-identical.

## Second code review -- Claude Sonnet 5.5 (Internal Reviewer) -- 2026-12-10

**Verdict: ACCEPT.** I read commit `97e2abfc6` only (the fold of the first code review). Both fixes do what they claim and I found nothing that blocks the release. I ran no test suite and no graph run; I read the diff, searched for leftovers and compared the twins.

1. **Verdict crash (first review, finding 1): fixed.** `store._release_verdict` now tests for a protected or must-pass file first and lists its saved skips; only other non-green admitted files get the "accepted" line. `_release_gap` is the only way a protected file reaches `projection['rows']` in a non-green state (it must be `skipped` with an empty `skip_gap`), and `graph_accepted.txt` never admits one, so the `accepted[path]` read is now reached only for files that have an entry. A protected file that is green with no skips prints nothing, as before. The new test case drives the all-skipped approved file through the public `run` and `certify --release` verdict and checks the pass line and each skip line, which is the path that crashed.
2. **Collect-only removal (finding 2): complete.** A search of the tree (outside `dev/plans`) for `collect_only`, `refuse_collect` and `no_collect` finds only `tests/test_broad_run_guard.py`, whose test is about pytest's own `--collect-only` flag and is unrelated. The `shuffle_seed` check in `start_pytest` loses only its `collect_only` clause, so its meaning is unchanged. The MATLAB request, report check, driver script and the report's key set drop the field together, so a driver and runner cannot disagree; the MATLAB driver now always runs the suite, which every caller did already. Every `_test_graph` file and the module page in the commit are byte-identical (`cmp`) to their shipped copies.

Not checked: the graph and MATLAB runs the commit message says "follow" (the Response reports them green at 381 cases and 253 seconds; I did not rerun them), the lock rows beyond the commit's `verify_integrity` claim, and Linux and Windows hosts. No new finding; none needs a Maintainer decision.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

No current matching Meter costs: checkout is not configured for Meter.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |

Commits: 12 before the archive commit (changed the plan or name it).
