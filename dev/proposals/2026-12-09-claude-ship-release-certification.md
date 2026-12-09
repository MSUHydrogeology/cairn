# Ship release certification: move the general parts of `graph_release.py` into the graph core

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`

## Decision summary

Make release certification work in adopter projects by moving the parts of `dev/tools/graph_release.py` that are not specific to Cairn into a new shipped `dev/tools/_test_graph/core/release.py` (with a `templates/` twin), reusing existing core code where it already does the same job, and leaving Cairn's own checks in a small project extension, which is trusted project code. How much code is reused is measured in the plan's first step; the Decision does not rely on a number.

Proposed paths:
- `dev/tools/_test_graph/core/release.py`
- `templates/modules/default-on/_test_graph/core/release.py`

## Context

**Maintainer direction, 2026-12-09**, verbatim:

> "Generalize it and ship release certification. Incorporate this separate function into our _test_graph core. Re-use, don't just import it whole"

> "maybe as `_core/release.py`"

I read the second as `dev/tools/_test_graph/core/release.py` and its `templates/` twin.

**The trigger.** LHM, an adopter, ran `test_graph run --release-spot-check` and got a refusal. `_release_support` in `dev/tools/_test_graph/core/store.py` (line 1676) refuses on purpose when `graph_release.py` is absent, because that file (848 lines) is not installed. The shipped usage text in `core/cli.py` and `core/store.py` still advertises `--release-spot-check`, and LHM is working toward releases. So the refusal is the design working, but the advertised option leads an adopter to a dead end, and the template's own text calls release certification "Cairn's own parts" (`templates/modules/default-on/test-graph.md`, "Cairn's own parts").

**What `graph_release.py` holds** (read, not run). It has two kinds of code:

1. *General.* The committed-candidate identity (`_identity`, `open_candidate`); the check that the checkout is exactly the committed tree (`_verify_readers`, its walk; its path list is Cairn's) and the committed-blob read (today `security_check._verify_committed_checkout` and `_committed_blobs`, Cairn's files); the check that loaded graph modules come from the candidate (`_graph_origins`, `_module_at`); the child environment (`execution_environment`); pytest source identity (`_pytest_sources`); reading declared skips (`_platform_condition`, `_declared_skip`, `_runtime_skips`); receipts, collection and gap reasons (`receipts`, `collect_nodes`, `gap_reason`); and the native and MATLAB provenance and receipt paths.
2. *Cairn-only code.* `open_candidate` calls Cairn's `dev/release/security_check.py` and `dev/release/check_release_test_members.py`; `_verify_readers` requires `tests/security_manifest.py` and other Cairn paths; the Mac membership check; the `security`-tier "protected" set; the approved-skip table `_REVIEWED_ROUTINE_SKIPS` (two Cairn test nodes); the Python 3.13 requirement; and Cairn's `CAIRN_*` environment names.
I have not measured the split by line; the plan does.

## Proposal

1. **`core/release.py` (and its twin `templates/modules/default-on/_test_graph/core/release.py`) holds the general code, rebuilt on what the core already has.** Where a core function already keeps the same promise, release calls it and the copy goes. Candidates, each confirmed by reading at implementation, not assumed here: Git reads (`select._run_git` and `_verify_revision`, which shared-helpers group 2 moves onto `git_read`), the blob hash (`select._blob_digest`), the roster (`core/roster.py`), the verdict projection (`core/certify.py`), and the toolchain hashing in `languages/native.py`. This is the Maintainer's "re-use, don't just import it whole": the file is not copied across and renamed.
2. **Cairn's parts become a project extension.** The extension supplies: extra required paths, extra environment names to drop, the approved-skip table, the project's membership and protected-set checks, and a host or Python-version rule (Cairn's 3.13). Cairn's `graph_release.py` shrinks to that extension; it stays in `dev/tools/` and in no twin or install map. `python -B` is an exactness rule and stays in the core.
3. **The extension is trusted project code** (R1). It runs inside the certifier, with the same trust as the project's tests, which the certifier already runs. The proposal does not promise it cannot weaken a core check. What the plan's Security Review attacks: what an extension can do once loaded, and who can change it between candidate and verdict.
4. **Core checks that need no extension** (R2 to R5).
   - The core has its own committed-checkout check and committed-blob read, built on `select`'s Git reads and group 2's `read_blobs`. The extension supplies neither.
   - The general check covers the core's own files and the roster's test files. The verdict line names what it did not cover (adopter source outside those, for one).
   - The core files are compared to the install lock where the project has one. Without a lock the verdict says the check is exact-tree evidence only, not protection against a changed certifier.
   - `release.extension` is read from the committed tree, after the committed-tree check. The setting is not yet built; plan (f) is implementing the VM launcher's, and this one waits for it.
   - With no extension the verdict line says Cairn's security-tier checks were not run.
   - With no roster table, the default roster is every collected test file.
5. **The advertised option stops leading nowhere.** `_release_support` and its refusal line go; the usage text stays accurate because the option now works. If the Maintainer wants the dead end closed sooner, a one-line usage edit can land first, but it touches `store.py` and `cli.py`, which plan (f) is editing.
6. **Documentation.** The "Cairn's own parts" section of the template's `test-graph.md` and its Cairn-side twin are rewritten to say what ships and what the extension is for.

**Order.** Plan (f) (`dev/plans/archive/2026-12-09-interpreted-runners-on-one-table.md`) and shared-helpers group 2 (`dev/plans/archive/2026-12-09-shared-helpers-group-2.md`) both edit `graph_release.py` and come first (MATLAB's key set; `git_read` call sites). Work here starts after both release their claims, and starts from the file as they leave it.

**What it affects.** `store.py`, `cli.py`, `runner.py` and `languages/native.py` and the Python runner (their docstrings and the calls into `graph_release`), the `templates/` twins, `InstallSpec` lines in `install/_scaffold/config.py`, `tests/contract/test_test_graph_roster.py` (it imports `graph_release._import_roster`), `tests/test_native_runners.py`, and the scrubbed-name list plan (f) edits.

**What could go wrong.** The release path is a trust root (it decides "releasable"), so a move can silently drop a check. Cost to keep: one general file instead of one Cairn-only file, a smaller extension, and a twin to keep identical.

## Rationale

A shipped option that refuses is a poor adopter experience, and release certification is a core promise of the graph, so it should work wherever the graph does. Splitting by who needs the code keeps the Cairn-specific checks out of adopter trees, which matches how plan (f) treats VM handling. Reuse over copies is the Maintainer's standing direction (2026-12-08).

## Alternatives considered

- **Do nothing.** Cheapest, but the usage text keeps advertising a refusal, and LHM cannot certify a release.
- **Ship `graph_release.py` whole.** Rejected by the Maintainer's words ("don't just import it whole"); it would also ship Cairn's security-tier checks to projects that have none.
- **Remove the option from the usage text.** Closes the dead end only; adopters still cannot certify.

## Documentation / doctrine surface

`templates/modules/default-on/test-graph.md` and `dev/.cairn/base/dev/modules/test-graph.md` ("Cairn's own parts"), `dev/release/RELEASE_PROCESS.md` and `dev/rules/certifying-runs.md` where they name `graph_release.py`, and the module docstrings in `core/store.py`, `core/cli.py` and `core/runner.py`. Routed to the descriptive and governing layers per `dev/DOCUMENTATION_PLAN.md`; no `docs/methodology/` change.

## Evidence / verification plan

Measured so far: file size (848 lines, `wc -l`), the refusal site (`store.py` line 1676), and the call sites found by search. Not measured: the final split by line, and which core helpers are exact matches (the candidates are `select`'s Git reads and blob hash, `roster`, `certify`, `native.py`). The plan's first step measures both.

Checks at implementation: the candidate verdict for Cairn's own tree is identical before and after (same required files, same receipts, same gaps) on one host; a symlinked extension and one whose committed bytes differ from the tree are each refused; a changed core file is refused against the lock, and a project with no lock gets the exact-tree-only line; a project with no extension gets only the general checks and a verdict line that says so; an adopter-shaped tree (no `security_check.py`, no roster table) completes `--release-spot-check`. The existing roster and native-runner tests are updated, not deleted. Not run by this proposal: any test, and any host other than the Mac.

The plausible error is a check dropped in the move; the before-and-after verdict comparison on Cairn's tree would show it.

## Signals the change is wrong

Cairn's verdict differs after the move; a core file changed in a commit is not caught where a lock exists; the shared core grows by more than the extension shrinks without a reuse reason; adopters still hit the refusal.

## Scope delta

**Scope delta**: preserved


## Review -- Claude Sonnet 5.5 (Developer, proposal reviewer) -- 2026-12-09

Read at `9d162d60f`. Nothing was run. I read `dev/tools/graph_release.py` (lines 28 to 172 and 372 to 435), `core/store.py` (line 1676), `core/cli.py` (lines 13 to 15, 194 to 208), `core/certify.py`, `templates/modules/default-on/test-graph.md` and plan (f). Findings only.

**[R1] An extension is code that runs inside the certifier, so "may not remove a core check" cannot be enforced as written.** Proposal item 3 loads the extension from the candidate's committed bytes and says it "may add required files, add environment names to drop and add checks, and may not remove a core check". If the extension is a Python module imported into the same process (as `graph_release.py` imports `security_check` today, lines 391 to 399), it can assign over core functions, edit `sys.modules`, or hand back its own `Candidate`. The path-and-hash check shows the bytes are the committed ones; it says nothing about what those bytes do. Plausible failure: an adopter's extension, or one a later agent edits in a normal commit, makes the verdict pass while skipping `_graph_origins`. Closes it, either way: (a) the extension is data only (a list of required paths, names to drop, a skip table in a config file the core parses), and Cairn's two code checks stay in Cairn's own `graph_release.py` as a wrapper that calls the core; or (b) the proposal states that the extension is part of the trusted code, and the Security Review judges it as such. Pick one in the body; the "subtract" language should go with (b).

**[R2] The replacement for `security_check._verify_committed_checkout` and `_committed_blobs` is not named.** `open_candidate` calls both (lines 404 and 405), stores the first inside `Candidate` (line 433), and `verified_acquisition_tests` calls `_committed_blobs` again (line 734). Both live in Cairn's `dev/release/security_check.py`, which the proposal lists as Cairn-only. Proposal item 1 names Git reads, the blob hash, the roster and the verdict projection as reuse candidates, but not these. An adopter has no `dev/release/`, so the core needs its own committed-checkout check and committed-blob listing, or an adopter-shaped tree cannot pass the check the "adopter-shaped tree completes `--release-spot-check`" test relies on. Closes it: say whether the core gets a general version (and whether `_verify_readers`' tree walk is it, reused) or the extension supplies it, and add it to the list in "Context" under general or Cairn-only.

**[R3] `_verify_readers` is described as general, but it hardcodes Cairn's layout.** Lines 94 to 113 check source only under `dev/release/`, `install/`, `tests/` and `dev/tools/`, and require `install/_scaffold/install.py` and `tests/security_manifest.py`. The proposal moves "the check that the checkout is exactly the committed tree" and gives only the extra required list to the extension. Say which of these prefixes the general core checks in an adopter tree (adopter code under `src/` is not in the list, so a changed source file outside it would not be caught by this loop), and what "releasable" then claims about those files. Closes it: one line in the body saying what the general check covers and what it does not, and the verdict line should say that, since the proposal already promises a different verdict line for a project with no extension.

**[R4] What an adopter's "releasable" is checked against is not stated.** Today the readers are checked against the candidate's own commit, with Cairn's independent `dev/release` readers as the second opinion (the file's own docstring says "independent rules"). In an adopter tree the core `release.py` and its roster are in the candidate too, so a commit that edits `release.py` is judged by the edited `release.py`. The install lockfile already records template digests (`install/_scaffold/config.py`, line 587 onward). Plausible failure: an adopter commits a weakened `release.py` and certification passes. Closes it: say whether the general check compares the core files to the install lock (and refuses on a mismatch), or state in the Decision summary that adopter certification is exact-tree and exact-run evidence, not protection against a changed certifier. Either is a fair design; the proposal should choose.

**[R5] Which settings read the extension is shaky.** Item 2 says the setting is "the same kind of setting plan (f) uses to name Cairn's VM launcher". Plan (f) is `implementing`, and I did not find the setting's name or loader in the proposal. Item 3 loads the extension "from the candidate's committed bytes", but the setting that names it comes from `select.load_config`, which reads the working tree. The `_verify_readers` check already makes the tree equal the commit, so this closes if the read of the setting happens after that check; say so in the body, with the order.

**[R6] "Confirmed by reading at implementation" for the reuse list leaves the headline open.** The Decision asks for "Re-use, don't just import it whole", and the proposal names five candidates but no measure. Compare the shared-helpers proposal, which gave a net-line table after its first review. Closes it: a one-line estimate per candidate (lines removed from the move versus lines added to shared code), or say that the plan produces it and the Decision does not rely on a number. The current "Not measured" line already points that way; no more is needed than that sentence in the Decision summary.

**[R7] Smaller points.**
- `cli.py` line 75 calls `--release-spot-check` "this host's green release files"; with no extension, the option on an adopter tree with no `[tool.test_graph_roster]` table (the template says the table is "only if the project writes one", `test-graph.md`, line 262) has no roster to take a sample from. Say what the adopter default roster is, or that `release.extension`'s absence still needs a roster table.
- The 3.13 and `python -B` rules in `open_candidate` (lines 376 to 379): the proposal moves "any host or Python-version rule" to the extension, but `-B` is a general exactness rule, not Cairn's. Keep it in the core.
- Order: the proposal says work starts after plan (f) and group 2 release their claims. Plan (f) is at status `implementing` (`529972664`); the work here waits for its claims, as the proposal says.

**Coverage.** I checked the line, file and call-site claims in "Context" (848 lines, `store.py` line 1676, the Cairn-only items) against the tree; they hold. I did not check the "What it affects" list beyond `tests/contract/test_test_graph_roster.py` (it does call `graph_release._import_roster`, lines 488 to 499), and I did not run anything. R1, R2 and R4 are the ones the Security Review at the plan stage would otherwise have to rebuild; the rest are body edits.

Record: findings are for the author to fold into the body; no verdict.

## Response -- Claude Sonnet 5.5 (Developer) -- 2026-12-09

**R1: accepted (option b).** Item 3 says the extension is trusted project code, like the tests; "may not remove a core check" is gone, and it is the Security Review's main target. **R2: accepted.** The core gets a general committed-checkout check and blob read on `select` and `read_blobs`; listed under general in Context. **R3: accepted.** Item 4 states the coverage and the verdict line names what was not covered. **R4: accepted.** Compare to the install lock where there is one; otherwise the verdict says exact-tree evidence only. **R5: accepted.** The extension setting is read from the committed tree after the committed-tree check (item 4). **R6: accepted.** The first plan step measures reuse; the summary says no number is relied on. **R7: accepted.** Default roster is every collected test file; `python -B` stays in the core; the order note stands.

## Decision -- Maintainer (scribed by Claude Opus 5.5) -- 2026-12-09

**Tier**: heavy

**ACCEPTED** as revised at `8ca92dbd3`, as one plan with `Plan review: required(Internal + Internal Security Review)`. The heavy tier's one Security Review is held at the plan stage, and its main target is what a loaded extension can do (R1). The plan follows plan (f) (`dev/plans/archive/2026-12-09-interpreted-runners-on-one-table.md`) and shared-helpers group 2, which both edit `graph_release.py`. The Maintainer's words, verbatim:

> "Yes, accept it as written"

The direction that asked for this proposal, verbatim: "Generalize it and ship release certification. Incorporate this separate function into our _test_graph core. Re-use, don't just import it whole" and "maybe as `_core/release.py`".

(Scribe's correction: this section was first written at `d8217ede7` from that direction alone, which asked for the proposal and did not accept it. The acceptance above is the Decision.)

**Maintainer direction for the plan (2026-12-09, scribed by Claude Opus 5.5).** Today the shipped graph names Cairn's own `graph_release.py` in 18 places (`store._release_support` loads it by file name; `cli.py`, `runner.py`, `native.py` and the Python runner call or cite it). The Maintainer's words, verbatim: "nothing in _test_graph (soon to be _test_graph) should refer to graph_release.py." and "test_graph is a tool we ship to everyone, it cannot depend on a cairn-specific file" The plan leaves no reference to `graph_release.py` in the shipped graph; Cairn's own checks reach the graph only as a project extension.

**Maintainer direction for the plan, second note (2026-12-09, scribed by Claude Opus 5.5).** This replaces Proposal item 2's extension. The Maintainer's words, verbatim: "Well, what I'm thinking is that this graph_release.py would then reside in our release folder", and, to the written summary, "Yes, please." The plan therefore:
- moves what stays Cairn-specific in `graph_release.py` to `dev/release/`, as a Cairn release step that calls the shipped graph; the shipped graph never calls it;
- builds no extension mechanism (no `release.extension` setting, no loader);
- puts each Cairn-specific part in project configuration or a test where one fits, and in the release step only where neither does, bringing any part that fits none back to the Maintainer;
- says whether `dev/release/check_release_test_members.py` still has a job once the shipped graph certifies from its roster.

