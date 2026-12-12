# Plan: Audit test selection

**Source proposal**: [dev/proposals/archive/2026-12-11-claude-test-selection-audit.md](../proposals/archive/2026-12-11-claude-test-selection-audit.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/certifying-runs.md`

## Build summary

Narrow, drop or explain every whole-file guard in the 154 roster test files, and show the effect with the same edits to each covered file before and after.

## What exists

- The selector reads each test's `Guards:` list. A whole-file guard keys on the whole file's code. An owner guard (`file::name`) keys only on that definition's own lines (`owner_hash` in `languages/scan.py`). So an edit to a helper the list does not name reruns nothing, as the review's probe showed.
- `test_graph.py select BASE HEAD` names the selected test files and starts no test. `coverage --current` lists guarded owners, and `lookup <owner>` lists the tests of one owner.
- `dev/rules/testing.md` > "Link the check to what it guards" holds the guard rule, the `Whole-file guard reasons:` section and the promise block a whole-guarded file carries.
- `tests/security_manifest.py` (`SECURITY_FAMILY`), `install/SAFETY.md`, `install/_scaffold/SECURITY_MUTATIONS.md` and `dev/rules/protected-surfaces.md` name the protected tests.
- The proposal's baseline at `0feed7ea8`: a median of 4 selected test files per edit, the largest 34. Its edit script is in my session scratch, not the tree.

**Planned symbols.** none. The work edits test docstrings and adds docstring promise blocks to existing owners.

## The work

Declare each step with `python dev/tools/intent.py stage --plan dev/plans/2026-12-11-test-selection-audit.md --step <n>`. Claim each batch's exact files before editing.

1. **Protected set.** At the start commit S, list every roster test file that is a `SECURITY_FAMILY` member, is named by `install/SAFETY.md`, `SECURITY_MUTATIONS.md` or a release document, or tests a surface in `protected-surfaces.md`. List them in a "Protected set" section of this plan and commit it before any guard changes. The Security Review reads that list.
2. **Baseline at S.** Rebuild the 329-file covered set by the proposal's rule: files a roster guard names, plus files `coverage --current` lists as guarded. Make the throwaway edits with Git plumbing only: a temporary `GIT_INDEX_FILE`, `read-tree S`, `hash-object -w`, `update-index --cacheinfo`, `write-tree` and `commit-tree -p S`. This runs no hook and touches no checkout.
   - *Edit A:* `_audit_edit = 0` as the first statement of the first public top-level function. If there is none, use the first function, then the first method, then the module's end. Markdown gets one added sentence; any other file gets one added newline.
   - *Edit B, Python only:* the same statement in the last top-level function.
   - Run `python -B dev/tools/test_graph.py select S <edit>`, eight at a time, and count the test paths it prints.
   - Record here, for each edit kind, the median, the mean, the count at three or fewer, the 15 largest selections, and the guard counts (owner, whole-file, folder, and whole-file guards without a reason).
3. **Batches**, about ten test files each. Order them by the largest selections first, then the remaining test files with unexplained whole-file guards. One commit per batch. Decide each whole-file guard:
   - *Narrow* to the public entry plus each helper the test's assertions pass through: anything whose edit could change the result. If that set is most of the file, keep the guard whole. For each narrowed guard, plant edit A's statement in the deepest listed helper in a throwaway commit. `select` must name the test; if it does not, add the missing helper. Record each check in the batch section as owner, helper, test and result.
   - *Drop* a guard only with the evidence: a search of the test and its fixtures for the path and for the code that builds it. The named case is the guard on `templates/skills/_lib/tool_startup.py` in `tests/security/test_git_read_routes.py`. It becomes `dev/tools/tool_startup.py` (lines 291 to 293, and 1016) or owners in it.
   - *Keep whole* with a reason that names what the test depends on, under `Whole-file guard reasons:`. If the file has no promise block, add one stating what the guarding tests check.
   - For each of the 32 guards `select` reports as "not analyzed", name the route that reruns the test, or keep the guard with that reason.
4. **Fences.**
   - No assertion, fixture or test body changes. Do not edit `tests/conftest.py` or `tests/security_manifest.py`.
   - On a protected test, keep each guard on a file whose code the refusal, containment or integrity assertions pass through. Narrow it only when the listed owners cover every function those assertions reach.
   - A promise block in a protected or shipped file is docstring text only. It states behaviour a guarding test already asserts. Its byte-identical twin and its `dev/.cairn/cairn-lock.yml` row change in the same commit, and `python install/verify_integrity.py --target .` must report OK. Before each such commit, run `intent.py list` on the lock.
   - In a module that prints its docstring (`git grep __doc__`: `install/_scaffold/cli.py`, `install/_scaffold/__init__.py`, the graph's `core/` modules and others), put the block in a function docstring.
   - Any other edit to a protected file stops for the Maintainer.
5. **Refresh.** Run `select S F` at the final commit F to list the stale test files. With the hours from the saved Mac timings, ask the Maintainer for the file count; the Decision reserves that approval. Then run `python -B dev/tools/test_graph.py run --files <list>` on the Mac. Linux and Windows refresh at certification through the [batch rule](../rules/testing.md#refresh-graph-evidence-in-batches). At handoff run `coverage S F`.
6. **Closing measurement.** Repeat step 2 at F on the files of S's covered set that still exist. Record both medians against S, the 15 largest selections with the guards behind each, the before and after guard counts, and the planted-edit checks that failed and were fixed. If the median of edit A is above three, write "target not met" and why.

**Doctrine surface.** None. The edits are test docstrings and docstring promise blocks. Doc tier: `dev/`.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
plan's *Scope* must name the doctrine-surface touched (or an explicit
"no doctrine surface").
<!-- cairn:end documentation-tier-home -->

## Security Review inputs

- The protected set from step 1.
- The narrowing rule and the fences in steps 3 and 4.
- The planted-edit check as the evidence that a narrowed protected guard still selects its test.
- The named `tool_startup.py` case.

## Scope check

The same as the proposal and its Response. The Maintainer: "Yes, I accept the test-selection proposal", at heavy tier, with the rerun count approved separately at implementation.

## Shown working

- The closing measurement against the baseline.
- The planted-edit check for each narrowed guard.
- The graph refresh green on the Mac for every stale file.
- `claim_check`, `link_check` and `tests/check_cairn.py` on this plan.

No permanent test is added. No scientific result is touched.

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

## Plan review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-11

Read at `6c7fdd5fa` (the plan is unchanged since). I read the plan, its accepted proposal with the Response, the `Guards:` rule in `dev/rules/testing.md`, the selector header in `dev/tools/_test_graph/core/select.py`, and `tests/security/test_git_read_routes.py` lines 13 and 288 to 293. I confirmed the 154 test files, the `tool_startup.py` line numbers (291 to 293, 1016) and that `intent.py` has `claim` and `stage`. I did not re-run the 329-file measurement. This is the Internal review only; the Internal Security Review is separate and not done here.

**[P1] The Security Review has no protected set to read.** "Security Review inputs" lists "the protected set from step 1", but step 1 is implementation work that comes after plan review, and heavy tier puts the Security Review at the plan stage. Proposal Response R5 asked for a fixed, committed list "so that the Security Review reads a fixed set". Today the reviewer would read a promise to build the list. Fix: build the list now (from `SECURITY_FAMILY`, `install/SAFETY.md`, `SECURITY_MUTATIONS.md`, `protected-surfaces.md`), commit it in this plan, and let step 1 only re-check it at S; or say the Security Review reads it at step 1.

**[P2] The planted-edit check cannot find the failure it exists for.** Step 3 plants `_audit_edit = 0` in "the deepest listed helper" and requires `select` to name the test. A listed owner always selects its test, because an owner guard keys on that definition's own lines. The check therefore passes whatever is missing from the list. The failure Response R1 named is an unlisted helper, and `select.py` says an implementation edit to an unlisted helper selects nothing. Fix: for each narrowed guard, walk the calls from the listed owners (an `ast` walk of in-repo callees, no test run) and record each callee as listed, or as not able to change the assertions, with the reason. Keep the planted edit only as a check that the list was written correctly.

**[P3] Edit A is ambiguous for functions with a docstring.** "First statement" placed before a docstring turns the docstring into an ordinary expression and removes that function's `Promises:` text. `select.py` selects guards and callers on a changed promise, so the baseline and the closing figure could count promise changes, not guard hits, and the two measurements might not match. Fix: say the statement goes after the docstring, in step 2 and for the planted check.

**[P4] The `tool_startup.py` case is left open.** Lines 291 to 293 copy the bytes of `dev/tools/tool_startup.py` into the fixture, and line 1016 runs from it. If the test executes that file, any code edit could change the result and the right answer is a whole-file guard on `dev/tools/tool_startup.py` with a reason. The plan says "or owners in it". Fix: state that the grep evidence decides between those two, and that the guard on the templates path is dropped only if nothing reads that path.

**[P5] S is never fixed.** "The start commit S" has no hash. Steps 2 and 6 compare against it, and 11 commits moved the proposal's own baseline. Fix: record S's hash in the Protected set section at step 1.

**Foundations**

1. **What already exists?** No new symbols. `select`, `coverage` and `lookup` cover the measurement. The call walk in P2 is a few lines of `ast`; if `coverage` already gives callees, use it.
2. **Is the arc complete?** Mostly. Promise blocks added to widely called owners change their callers' selections (promise change reaches guards and direct callers), which step 6 measures but step 5's file count may understate. Take the refresh count from `select S F`, as written, not from the guard edits alone.
3. **Is there a simpler set of changes, including fewer tests?** No test is added, and that is right. The batch commits could be fewer by taking only the 15 largest selections first, but the proposal fixed the order.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
