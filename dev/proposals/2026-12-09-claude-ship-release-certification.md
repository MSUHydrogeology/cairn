# Ship release certification: move the general parts of `graph_release.py` into the graph core

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`

## Decision summary

Make release certification work in adopter projects by moving the parts of `dev/tools/graph_release.py` that are not specific to Cairn into a new shipped `dev/tools/_graph/core/release.py` (with a `templates/` twin), reusing existing core code where it already does the same job, and leaving Cairn's own checks in a small project extension.

Proposed paths:
- `dev/tools/_graph/core/release.py`
- `templates/modules/default-on/_graph/core/release.py`

## Context

**Maintainer direction, 2026-12-09**, verbatim:

> "Generalize it and ship release certification. Incorporate this separate function into our _graph core. Re-use, don't just import it whole"

> "maybe as `_core/release.py`"

I read the second as `dev/tools/_graph/core/release.py` and its `templates/` twin.

**The trigger.** LHM, an adopter, ran `test_graph run --release-spot-check` and got a refusal. `_release_support` in `dev/tools/_graph/core/store.py` (line 1676) refuses on purpose when `graph_release.py` is absent, because that file (848 lines) is not installed. The shipped usage text in `core/cli.py` and `core/store.py` still advertises `--release-spot-check`, and LHM is working toward releases. So the refusal is the design working, but the advertised option leads an adopter to a dead end, and the template's own text calls release certification "Cairn's own parts" (`templates/modules/default-on/test-graph.md`, "Cairn's own parts").

**What `graph_release.py` holds** (read, not run). It has two kinds of code:

1. *General.* The committed-candidate identity (`_identity`, `open_candidate`); the check that the checkout is exactly the committed tree (`_verify_readers`); the check that loaded graph modules come from the candidate (`_graph_origins`, `_module_at`); the child environment (`execution_environment`); pytest source identity (`_pytest_sources`); reading declared skips (`_platform_condition`, `_declared_skip`, `_runtime_skips`); receipts, collection and gap reasons (`receipts`, `collect_nodes`, `gap_reason`); and the native and MATLAB provenance and receipt paths.
2. *Cairn-only code.* `open_candidate` calls Cairn's `dev/release/security_check.py` and `dev/release/check_release_test_members.py`; `_verify_readers` requires `tests/security_manifest.py` and other Cairn paths; the Mac membership check; the `security`-tier "protected" set; the approved-skip table `_REVIEWED_ROUTINE_SKIPS` (two Cairn test nodes); the Python 3.13 requirement; and Cairn's `CAIRN_*` environment names.
I have not measured the split by line; the plan does.

## Proposal

1. **`core/release.py` (and its twin `templates/modules/default-on/_graph/core/release.py`) holds the general code, rebuilt on what the core already has.** Where a core function already keeps the same promise, release calls it and the copy goes. Candidates, each confirmed by reading at implementation, not assumed here: Git reads (`select._run_git` and `_verify_revision`, which shared-helpers group 2 moves onto `git_read`), the blob hash (`select._blob_digest`), the roster (`core/roster.py`), the verdict projection (`core/certify.py`), and the toolchain hashing in `languages/native.py`. This is the Maintainer's "re-use, don't just import it whole": the file is not copied across and renamed.
2. **Cairn's parts become a project extension.** The core reads an optional `release.extension` setting in the graph configuration (the same kind of setting plan (f) uses to name Cairn's VM launcher). The extension supplies: the extra required-file list for `_verify_readers`, extra environment names to drop, the approved-skip table, the project's own membership and protected-set checks, and any host or Python-version rule. Without the setting, the core applies only the general checks, and says so in the verdict line (a project with no extension is not told it passed Cairn's security-tier checks). Cairn's `graph_release.py` shrinks to that extension; it stays in `dev/tools/` and in no twin or install map. `tests/security_manifest.py` and Cairn's release-membership check stay where they are.
3. **The extension is checked like the readers are today.** The core loads it only from the candidate's committed bytes, by the same path-and-hash check `_verify_readers` applies now, and refuses a missing, symlinked or changed extension. A project cannot weaken the general checks through it: the extension may add required files, add environment names to drop and add checks, and may not remove a core check. (This is the part the Security Review should attack: what can an extension subtract, and who can edit it between candidate and verdict.)
4. **The advertised option stops leading nowhere.** `_release_support` and its refusal line go; the usage text stays accurate because the option now works. If the Maintainer wants the dead end closed sooner, a one-line usage edit can land first, but it touches `store.py` and `cli.py`, which plan (f) is editing.
5. **Documentation.** The "Cairn's own parts" section of the template's `test-graph.md` and its Cairn-side twin are rewritten to say what ships and what the extension is for.

**Order.** Plan (f) (`dev/plans/2026-12-09-interpreted-runners-on-one-table.md`) and shared-helpers group 2 (`dev/plans/2026-12-09-shared-helpers-group-2.md`) both edit `graph_release.py` and come first (MATLAB's key set; `git_read` call sites). Work here starts after both release their claims, and starts from the file as they leave it.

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

Measured so far: file size (848 lines, `wc -l`), the refusal site (`store.py` line 1676), and the call sites found by search. Not measured: the final split by line, and which core helpers are exact matches. Both are the first step of the plan.

Checks at implementation: the candidate verdict for Cairn's own tree is identical before and after (same required files, same receipts, same gaps) on one host; a planted extension that tries to drop a core check, one that is symlinked and one with changed bytes are each refused; a project with no extension gets only the general checks and a verdict line that says so; an adopter-shaped tree (no `security_check.py`) completes `--release-spot-check`. The existing roster and native-runner tests are updated, not deleted. Not run by this proposal: any test, and any host other than the Mac.

The plausible error is a check dropped in the move; the before-and-after verdict comparison on Cairn's tree would show it.

## Signals the change is wrong

Cairn's verdict differs after the move; an extension can lower what the core checks; the shared core grows by more than the extension shrinks without a reuse reason; adopters still hit the refusal.

## Scope delta

**Scope delta**: preserved
