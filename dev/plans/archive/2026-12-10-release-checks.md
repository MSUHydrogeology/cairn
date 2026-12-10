# Plan: Restore the v0.11 protected release checks

**Source proposal**: dev/proposals/archive/2026-12-10-codex-restore-v011-protected-release-checks.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-10
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md)

## Build summary

Share one source loader between the installed tools and the release checker, and add the installed session environment file to the layout catalog.

Implementation paths:
- `dev/tools/tool_startup.py`
- `templates/skills/_lib/tool_startup.py`

## What exists

The failed Mac run at `552f624bf` reported 14 blocking Bandit B102 findings. Thirteen Git-reader loads and one session host-validator load call `exec()` directly. The release checker already has a loader that compiles supplied source bytes without consulting Python's bytecode cache. The installed path helper owns project discovery and private package startup, and the scaffold already installs the session environment file. Reuse those two code homes and the existing install mapping. [Release checker](../../release/security_check.py) · [Path helper](../../tools/tool_startup.py) · [Installer mapping](../../../install/_scaffold/config.py)

## The work

1. Rename the two copies of `repo_root.py` to `dev/tools/tool_startup.py` and `templates/skills/_lib/tool_startup.py`. Keep `repo_root()`, `tool_dir()`, `settings_dir()` and `load_package()` working as before. Move the release checker's existing source loader there. Give it one public function with a `Promises:` declaration. It takes a module name, source path and source bytes, executes those bytes in a module with the caller's origin, and returns the module. The caller owns file selection, validation, failure reporting and reuse. Ordinary callers keep their current unregistered module behavior. The release runner needs registration before its module-level code runs. Preserve that behavior and clear a failed registration.
2. Use the shared function for the Git-reader loads in `content_scan.py`, `link_check.py`, `prose_diff.py`, `sync_doc_snippets.py`, `portable_security_sweeps.py`, `_session/shared.py` and both versions of `measurements.py`. Use it for the remote validator in `_session/environment.py`. Count the shipped twins: the six paired Git-reader loads and two measurement copies account for the 13 scanner findings because the installed session-kernel twin is outside the scanner's selected set. Update that twin too. Look for the actual calls within the committed Bandit target list and confirm the count against the accepted proposal. Start the shared loader from the selected startup source file and preserve the existing path checks. Follow the old `tools/` Git-reader route in Cairn's standalone measurement delivery and include the renamed helper in that delivery. Keep the source-template fallback for commands runnable from Cairn's template tree. The generated Git worker programs have their own source checks and process isolation. The Bandit findings concern ordinary module loads, so keep the worker bootstrap protocols intact. [Measurements](../../../tests/measurements.py) · [Standalone delivery test](../../../tests/test_verify_counts.py) · [Sweep runner](../../tools/portable_security_sweeps.py)
3. In `dev/release/security_check.py`, keep the cut checkout and candidate commit checks. Before starting the runner, apply the existing regular-file, Git object ID and checkout-byte checks to the renamed startup helper as well as the runner. Use a regular file in a private temporary directory to start the verified helper bytes, then give its loader the verified runner bytes. The runner's cut invocation must use the already verified startup code and the real cut checkout and tools paths. It must neither reopen the candidate helper nor use the temporary helper's folder for installed discovery. A standalone sweep still obtains the helper through its tool or source-template path. Keep the Git reader's existing selection and the candidate policy's existing verification and parsing. Keep the separate dispatcher package loader where its current bindings do not cover the shared helper. Bring any additional change in which files are trusted to the Maintainer. [Cut-sweep entry](../../release/RELEASE_PROCESS.md#step-5-run-the-security-scans-in-the-cut-clone) · [Dispatcher](../../../templates/modules/default-on/security_verification.py) · [Audit](../../../templates/modules/team-gated/security_audit.py)
4. Install the renamed helper as a new owned file from the selected Cairn release. Register [dev/tools/repo_root.py](https://github.com/MSUHydrogeology/cairn/blob/v0.10.1/dev/tools/repo_root.py), the v0.10.1 path, for the existing retirement process. Keep the historical ownership and shipped bytes evidence for the earlier `tools/repo_root.py` path. A locally edited old helper stays at its retired path. Keep the existing refusal for an occupied new destination and the option to remove an old copy whose shipped bytes can be proved. Stage the new helper through the ordinary upgrade path, including an upgrade from a packaged Cairn source without Git history. Refresh Cairn's installed lock rows and affected byte-identical twins. Carry the rename through the launchers and their scratch fixtures, the reference-model delivery list, the content dispatcher's before-launch hash checks and the audit's inventory. Preserve the audit's existing preflight order and its recorded limit. Add the session environment file to the catalog as a verbatim entry with the same current source and destination on each side. That row describes a file the installer already owns and adds no move. [Retirement records](../../../install/_scaffold/config.py) · [Layout catalog](../../../install/_scaffold/layout_catalog.py) · [Installed lock](../../.cairn/cairn-lock.yml) · [Upgrade guide](../../../install/UPGRADE.md) · [Audit limit](../../strategy/2026-08-05-codex-security-strategy.md)
5. Replace live references to the old filename and describe the release sweep's checked dependency in the release procedure. Use `git grep -F repo_root.py` with known positives in the installer mapping and reference-model delivery list. Check those results against the actual call inventory, including fixtures that copy tools or name guards. Retain historical filenames where they identify an old release or a migration source. Update the convention's filename pointer and its installed counterpart if applicable. No governing rule changes. Extend the related Unreleased changelog entry and update the plan and board at their lifecycle transitions.

## Scope check

**Scope delta**: preserved. Both repairs and both existing Bandit gates are in scope. A change to another trust relationship, a new exemption or a changed refusal needs the Maintainer's decision.

## Shown working

- Pair the existing cache checks in `tests/security/test_git_read_routes.py` with each command's expected exit and output. Use the existing `tests/test_verify_counts.py` delivery checks to prove the old `tools/` route returns the expected Git count. Reuse the startup, dispatch and audit tests for normal launches and the existing missing, linked, unrecorded or edited-file refusals. Keep the dispatcher's proof that a refused dependency prevents child launch.
- Keep the preview, replacement and linked-path checks in `tests/test_session_environment.py`. Run `session.py environment set-host` with a harmless alternate bytecode cache for the remote module. Show that a valid host still writes, invalid input still leaves the file unchanged and the alternate code did not execute. Use a scratch host file outside the checkout.
- Extend `tests/test_security_check.py::test_direct_cut_sweep_uses_only_the_candidate_policy`. In the edited-helper case, isolate the initial Git status check so the test reaches the startup helper's exact-byte check. Assert the refusal names the helper and that neither the changed helper nor the runner started. In the clean case, keep the real runner startup and assert that it uses the already verified helper, the real tools directory and the expected policy and options. In the clean Mac cut clone at the full candidate commit, also run `python -B dev/release/security_check.py --cut-sweep <full-candidate-commit>` through its normal entry point and record the verdict. Keep the release procedure's existing path and policy because its reviewed findings refer to that path.
- Run `tests/test_security_lint.py::test_no_blocking_security_findings` and `python -B dev/release/security_check.py --bandit <full-candidate-commit>` separately. Record both results and compare the selected paths with the baseline, matching the old helper to the renamed helper while keeping it and the rest of the prior surface covered. Keep the published manifest and on-disk coverage checks.
- Reuse `tests/test_session_split.py` to check the catalog against the package inventory. Rehearse a fresh candidate install and a v0.10.1 install upgraded through the documented stage and apply commands. Use the documented packaged-source route in the upgrade rehearsal. Check the installed launcher and session package, matching template and shipped bytes and installed lock hashes. Confirm the environment file arrives at its current destination without a layout move and the upgraded tools use the new installed helper. Check that the retirement process can remove a proved shipped copy, preserves an edited old copy at its old path, and only the candidate's startup bytes receive the new installation record.
- Run the standing prose gates, scoped graph checks using Cairn's project interpreter, and the committed coverage comparison. Obtain approval for a named graph run over the routine file limit if needed. Record the commands, candidate and results in the implementation record.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Recent attribution recovery was partial. 14008 project replies have no plan assignment.

Agent turnaround sums the observed dispatches and shows their count. Timing uses the requested model. Meter usage comes from separate observations.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| archive | gpt-6.2-sol | high | 3 | 66243.6 | none | unknown |
| implementation | gpt-6.1-terra | medium | 337 | 3138271 | 2492.8 s | unknown |
| code-review | gpt-6.1-terra | medium | 16 | 115566.2 | none | unknown |
| mark plan ready | gpt-6.2-sol | high | 13 | 243742.8 | none | unknown |
| disposition plan reviews | gpt-6.2-sol | high | 6 | 136025.6 | none | unknown |
| security plan review | gpt-6.2-sol | high | 57 | 962816.8 | none | 326.296 s (1 run) |
| internal plan review | gpt-6.2-sol | high | 2 | 29349.6 | none | unknown |
| write plan | gpt-6.2-sol | high | 18 | 365298.4 | none | unknown |
| plan-authoring | gpt-6.2-astra | frontier | 15 | 1078438.4 | none | unknown |
| internal plan review | gpt-6.1-terra | medium | unknown | unknown | unknown | 139.322 s (1 run) |
| dev&#47;proposals&#47;2026-12-10-codex-restore-v011-protected-release-checks.md&#58; shared-loader-revision | gpt-6.2-astra | frontier | 73 | 4963075.2 | none | unknown |
| dev&#47;proposals&#47;2026-12-10-codex-restore-v011-protected-release-checks.md&#58; shared-loader-revision | gpt-6.2-sol | high | 18 | 1022889 | none | unknown |
| dev&#47;proposals&#47;2026-12-10-codex-restore-v011-protected-release-checks.md&#58; respond to proposal review | gpt-6.2-sol | high | 17 | 1134266.6 | none | unknown |
| dev&#47;proposals&#47;2026-12-10-codex-restore-v011-protected-release-checks.md&#58; draft | gpt-6.2-sol | high | 19 | 1741616 | none | unknown |

Commits: 12 before the archive commit (changed the plan or name it).

## Plan review -- Codex (GPT-6.1 Terra, medium, Internal Reviewer) -- 2026-12-10

I found no blocking plan defect. I read the plan and accepted proposal at `1a789318e`, the applicable rules, the existing release loader and input checks, the installer mapping, and the measurement delivery checks. I searched for the old helper name and for existing source loaders; the searches found the installer mapping and release loader as known positives. I did not run the planned security scans, install, upgrade, or code tests. Their results remain uncertain until implementation.

**Foundations**

1. **What already exists?** The release checker compiles supplied bytes without using the bytecode cache, and the installed startup helper already owns project discovery and package loading. The installer already delivers the environment file; the catalog records installed layouts.
2. **Is the arc complete?** The plan covers callers, shipped twins, old measurement delivery, upgrade paths, integrity checks, operational references, and both Bandit gates. It names checks for the verified release startup and the unchanged environment destination.
3. **Is there a simpler set of changes, including fewer tests?** I found no simpler approach that preserves the accepted shared-loader outcome and both release checks. The plan reuses existing tests and adds focused evidence where the existing checks do not establish successful behavior.

**Briefing for the Maintainer.** This review found no blocking plan defect. The implementation still needs to show that each caller runs the intended source, both scans retain their coverage, and the fresh install and upgrade work. The separate Security Review may identify other issues.

## Plan Security Review -- Codex (GPT-6.2 Sol, high, Internal Security Reviewer) -- 2026-12-10

Revise the cut-sweep check and the edited-file upgrade criterion before implementation. I reviewed the plan and accepted proposal at `1a789318e`, traced the release checker and installed dispatcher, and checked the v0.10.1 helper and installer mapping. Searches for `repo_root.py` and `SourceFileLoader` found the installer mapping and the release loader. I ran no code tests, security scans or upgrade rehearsal.

1. **Important. Prove that the new startup helper check refuses the edit.** The cut command checks Git status before it verifies the runner inputs. An ordinary checkout edit can make the test pass at the status check even if the new helper check is absent. In the existing scratch test, isolate the status check for this case only. Assert that the refusal names the startup helper and that neither the helper nor the runner ran. Keep the clean case's real startup and policy assertions. [Cut command](../../release/security_check.py#L999) · [Existing test](../../../tests/test_security_check.py#L879)
2. **Important. Keep an edited old helper out of the new executable path.** The generic layout move copies edited verbatim files and records a hash of the copied bytes. The dispatcher compares the startup file to that recorded hash. If a v0.10.1 edit is carried to `tool_startup.py`, the dispatcher can accept the copied file even though it lacks the shared loader that the new scanner needs. Specify that the upgrade preserves the edit at the retired path or stops for reconciliation, and that a completed upgrade installs the candidate's startup bytes at the new path. Check those outcomes with the documented stage and apply workflow. Apply the existing retired-file safeguards to the v0.10.1 path so an ordinary upgrade from a release archive can still work without Cairn's Git history. Keep the historical evidence for the earlier `tools/` layout. [Verbatim move](../../../install/_scaffold/upgrade.py#L5127) · [Fork record](../../../install/_scaffold/upgrade.py#L2412) · [Dispatcher hash check](../../../templates/modules/default-on/security_verification.py#L556) · [Archive upgrade](../../../install/UPGRADE.md#what-each-command-does)

**Foundations**

1. **What already exists?** Reuse the release's source-bytes loader, the existing cut input checks and the upgrader's retirement safeguards.
2. **Is the arc complete?** The plan covers the release and installed callers. The two criteria above cover the handoff from verified inputs to execution and from an installed legacy file to the new executable.
3. **Is there a simpler set of changes, including fewer tests?** The existing cut-sweep fixture and the already planned upgrade rehearsal can demonstrate both outcomes. Keep both independent Bandit checks and the dispatcher's existing proof that a refused dependency prevents child launch.

## Response to plan reviews -- Codex (Implementation) -- 2026-12-10

The Internal Review found no changes needed. I accepted both Security Review findings.

1. The cut-sweep fixture now calls for evidence from the startup helper's own byte check. The edited case must reach that check, report the named refusal and show that neither module ran. The clean case keeps the real startup and policy checks.
2. The plan now uses the existing retirement and new-file handling for the rename. The edited legacy helper stays at its old path. The new path receives the selected release's bytes and hash. The upgrade rehearsal covers packaged sources and the retirement outcomes.

## Code review -- Codex (GPT-6.1 Terra, medium, Internal Reviewer) -- 2026-12-10

I found one issue in commit `915c7025a`: the new host-validator route imports `_tool_folder` from another module, despite its private name. Make this shared operation public and give it a `Promises:` block, updating both installed and source copies and their callers, or keep its use within its owning module. [`environment.py`](../../tools/_session/environment.py) imports it from [`shared.py`](../../tools/_session/shared.py), and the plan template asks reviewers to identify functions used outside their module that remain private.

I read the accepted plan, the changed loader, release checker, installer mappings and catalog, the changed host validator, measurement routes and focused security tests. I searched for the retired helper with known positives in the installer mapping; the release and installed loaders are reused rather than replaced by another loader. The implementer reports that the candidate passed both Bandit routes, the cut sweep, a fresh install and a packaged-source minimal-profile upgrade, including the edited and proved-old helper cases. The scientific-starter packaged upgrade stopped at unrelated settings migrations requiring Git history. Scoped graph results and their failure details are not yet available; I ran no tests or install rehearsal in this review. The new public `load_source` has a `Promises:` block.

**Foundations**

1. **What already exists?** The startup helper owns location and package loading; the release checker already read and verified candidate source bytes. This change reuses both.
2. **Is the arc complete?** The changed code covers the runner, source and installed twins, old measurement delivery, the catalog and retirement mapping. The reported graph run and recorded implementation evidence remain to be finished.
3. **Is there a simpler set of changes, including fewer tests?** I found no smaller change that keeps the shared loader and the named cut and upgrade checks.

**Briefing for the Maintainer.** The review identifies one cross-module private call. The reported release and minimal-profile install checks passed; the scoped graph run and its failure details remain outstanding. The scientific-starter upgrade did not complete because of the reported pre-existing settings migration requirement.


## Implementation and response to code review -- Codex (Implementation) -- 2026-12-10

I implemented the plan at `915c7025a` and accepted the review's naming finding. Commit `7c6aecd96` makes `tool_folder` public, declares its promises and updates both twins and the existing check. The host-validation test and the changed session-folder test passed under Cairn Python 3.13.

At candidate `915c7025a8acdedd51ae6d3afe57b16d853cd9d0`, the Mac cut clone at `/private/tmp/cairn-cut` passed `python -B dev/release/security_check.py --bandit <candidate>` (158 files, exit 0) and `python -B dev/release/security_check.py --cut-sweep <candidate>` (both current tree and history CLEAN, exit 0). The separate `tests/test_security_lint.py::test_no_blocking_security_findings` passed. I compared the Bandit targets against the parent commit: both select 158 files, with only [templates/skills/_lib/repo_root.py](https://github.com/MSUHydrogeology/cairn/blob/v0.10.1/templates/skills/_lib/repo_root.py) replaced by `templates/skills/_lib/tool_startup.py`. The baseline scan reported 14 B102 findings and no scan errors.

A fresh candidate install and v0.10.1 upgrades from a packaged candidate source with a minimal profile installed matching startup and environment bytes, recorded the startup hash and ran the session launcher. `--remove-retired` removed the proved old helper and kept an edited old helper at its old path. A separate scientific-starter upgrade stopped at the existing requirement for Git history to migrate unrelated settings. I did not weaken that refusal. The catalog and launcher checks passed.

The claim, link, snippet and neutrality checks passed; neutrality reported no failures. The committed coverage comparison completed with advisory gaps. The Mac graph preview selected 89 stale files after host filtering, and the Maintainer authorized the named run. The graph results, the separately fixed roster entry and the checks repeated after the review fix are recorded below.


### Final verification

At `af02b539ff071c96b168c2f700158fa35d79126b`, I repeated the release Bandit command in the clean Mac cut clone: 158 files, exit 0. The cut sweep also exited 0, with the current tree and history both CLEAN. The separate Bandit test passed. A new install and a v0.10.1 packaged-source stage and apply installed matching startup, session environment and shared-module bytes and lock hashes; both session launchers ran. The earlier rehearsal established the proved and edited retirement outcomes.

The named Mac graph run at `915c7025a` collected 2,759 cases: 2,725 passed, 30 skipped and four failed. One failed on the pre-existing Code Map roster omission, repaired at `d9052d008`; three failed because the self-check fixture omitted the new startup helper, repaired at `0e75d92f9`. The latter file passed 23 tests with one skip directly. The graph saved 77 passing file results and withheld 12 whose inputs had changed. The authorized 12-file refresh at the later commit saved all 12 green: 252 tests passed and one skipped. It reported one unrelated stale file, `tests/test_reference_build.py`, outside this plan's run. The public source-loader registration check passed at `af02b539`. The broader security-route check passed 253 tests with 27 skips; the release-checker file passed 86 tests. All used Cairn Python 3.13.
