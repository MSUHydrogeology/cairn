# Check Cairn’s own work where it happens

**Author**: Codex
**Status**: awaiting-decision
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-16
**Reviews**: proposal usual 3b474503a (Sol, 2026-12-16)
**Rules that apply**: [Testing](../rules/testing.md), [Conventions](../rules/conventions.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Use `prose.py` for counts and Cairn’s quality gate for its own checks. Retire `token_budget.py`, the duplicate development dependency list, and the graph’s file-wide exceptions. Each platform-specific test file names its supported hosts.

Proposed paths:
- `dev/tools/quality_gate.py`
- `dev/tools/_quality_gate/`
- `dev/tools/_prose/counts.py`
- `dev/tools/_prose/measurements.py`
- `templates/modules/team-gated/_prose/counts.py`
- `templates/modules/team-gated/_prose/measurements.py`
- `dev/.cairn/measurements.json`

## Context

On Mac with Python 3.13.13, I linked a temporary template to a methodology page. `prose.py links` found the page. [Cairn’s checker](../../tests/check_cairn.py) flagged it because adopters would lack it. Both accepted a neighboring template.

The [plan template](../plans/_template.md) names the whole-tree command for any Markdown edit, the [installer guide](../../install/fidelity-check.md) at review, and [the cut](../release/RELEASE_PROCESS.md) at Steps 3 and 5.

## Proposal

### Give each check a trigger

| When | Who runs what |
|---|---|
| Before committing prose | Keep the author’s claims, links, snippets, and neutrality checks. Include registered counts in `prose.py check FILE` when `claim-check` is installed. |
| Changing templates, shipped guidance, or Cairn’s Quickstart | The implementer runs `quality_gate.py FILE …` before review or commit. Check internal references, content by file class, home paths, and the preset count. Review IDs stay advisory. |
| Changing tool or template inventory, install mappings, or root discovery | The implementer runs `quality_gate.py --sub layout` before review. Use the same check to diagnose local checkout problems. |
| Sweep A | Keep the copy comparison and advisory release boundary report. A known dangling template reference still fails the gate. |
| Cut Step 3 | The assigned reader runs `quality_gate.py --sub integrity` on the verified candidate. This preserves the entire former self-check. The separate security content audit and the read of shipped instructions remain due. |
| Cut Step 5 | After the Mac graph passes, the release agent runs `quality_gate.py` once for integrity, neutrality, and redundancy. Keep both cut triggers. |

### Check numerical claims with the prose tool

Replace the standalone verifier with `python dev/tools/prose.py counts FILE …`. Keep the existing `claim-check` selection. Use the [prose loader](../tools/prose.py) to supply the project root, file access, and Git reader. Install two files together.

- `dev/tools/_prose/counts.py` reads each &lt;!-- verify: key --&gt; marker and compares the preceding number with a live count or a dated snapshot. Keep malformed markers and unknown keys visible as failures.
- `dev/tools/_prose/measurements.py` validates the project’s `dev/.cairn/measurements.json` and supplies the four existing counters for lines, files, Python definitions, and Git commits. Keep it internal. A document can name only a registered key. Preserve path limits and the visible skip for an absent measurement root.

Keep `templates/modules/team-gated/_prose/counts.py` and `templates/modules/team-gated/_prose/measurements.py` identical to Cairn’s copies. Remove the parallel code in `tests/` and the two old template scripts. Give Cairn the same empty starter registry. Preserve each adopter’s entries.

Let `check` skip loading counters for unmarked text. Catch malformed attempts and report unavailable checks. Keep registry validation and existing exit codes for `counts`.

### One Cairn-owned command

Use `dev/tools/quality_gate.py` for dispatch and reporting. Approve `dev/tools/_quality_gate/` for four responsibilities. I counted 1,708 lines across the [gate](../release/quality_gate.py) and self-check at `eb918cace`.

- **Layout** refuses Git symlinks, local symlinks, and Windows junctions before inspecting the inventory. Keep checks for guessed roots and missing or unused templates. Allow exact Cairn-owned tool paths alongside installer destinations. Reject strays, missing local files, and ownership collisions.
- **Documents** applies Cairn’s rules to results from the packaged prose and content readers. Preserve their fixed source paths, reference exceptions, and diagnostics. Whole-tree integrity starts with layout, uses the shared link, claim, and count checks, and searches all tracked files for home paths, including archives. Probe external links only on request.
- **Neutrality** keeps the existing scan of public text and templates. It can still run alone.
- **Redundancy** keeps the document comparison, Python reference check, and callback exceptions. Follow the sources out of `tests/` so a move cannot take them out of the scan.

Keep Cairn’s own gate out of the installer and [ZIP](../release/keep.json).

### Resolve the other work under `tests/`

I checked all 23 top-level files whose names do not start with `test_`, including the self-check above.

| Job | Decision |
|---|---|
| Check numbers in prose | Retire `tests/verify_counts.py`, `tests/measurements.py`, and the line-count example. Use a distinct marker for the [Quickstart count](../../docs/quickstart.md) so generic checks need no installer. The gate uses the shared reader and the installer’s preset expansion. Preserve the test against an actual install. |
| Estimate instruction size | Retire `tests/token_budget.py` and `templates/modules/default-on/token_budget.py` without a replacement. Remove the installer entry from `documentation-plan`. Keep that module, the existing word limits, and the Meter unchanged. |
| Verify graph behavior in ten languages | Fold `verify_reference_graph.py` into [the reference command](../../reference-model/reference_cli.py) as a verify action. Pass its existing source root into the verifier. Reuse its export and run functions. Keep edits inside disposable exports, away from persistent run repositories. Keep selection, reuse, skip, table, and planted-fault checks separate from routine model runs. |
| Set up development | Retire `tests/requirements-dev.txt`. The [development environment](../../environment.yml) already lists Vermin, Bandit, and pip-audit. Preserve the Vermin minimum of 1.8.0 there. I found only manual pip instructions and a historical move in the installer. The checks use installed tools. |
| Audit past work | Retire `audit_report.py` and its dedicated tests. On Mac with Python 3.13.13 it warned on 146 of 157 archive entries. It counted zero reviews on [a plan with three](../plans/archive/2026-12-15-sweep-package.md). Keep the board’s review reader and Sweep G’s lifecycle review. |
| Verify Windows interpreter binding | Retire `run_windows_interpreter_binding.py`. It imitates graph startup and invokes pytest at an obsolete path. Keep the [protected graph file](../../tests/security/test_git_interpreter_binding_portable.py). When verifying a Windows binding change, the implementer checks the recorded Windows results for all eight junction and link cases across the source and shipped copies. Missing, failed, or skipped Windows cases leave verification open. POSIX exclusions stand. |

**Upgrading adopters.** I checked v0.10.0, v0.10.1, and v0.11.0. They shipped one version of `verify_counts.py` and two each of `measurements.py` and `token_budget.py`. Register all five for [normal retirement](../../install/UPGRADE.md#retire-unchanged-copies). Switch callers to `prose.py counts`, review direct imports, and drop estimator calls before `--remove-retired`. Keep edited or unrecognized copies for local review.

I found the self-check but no workflow naming the audit or Windows launcher in v0.10.0, v0.10.1, v0.11.0, or this checkout. I excluded tests, deliberation records, and exceptions. Manual use is unknown.

Keep the other fourteen files with their users.

- `_git_stand_in.py` forwards Git calls. `_windows_programs.py` builds substitute programs. Share the compiler invocation in the latter. Preserve each fixture’s compiler selection, timeout, and cleanup.
- `_graph_fixture.py`, `_graph_started.py`, `_release_tags.py`, `_upgrade_fixture.py`, `_repo_root.py`, `_session_tree.py`, `session_support.py`, and `meter_support.py` supply test projects, fixtures, or data. Confine simulated graph startup to scratch suites.
- `security_manifest.py` owns protected membership. Keep `conftest.py`, `__init__.py`, and `README.md` for pytest controls, package identity, and test instructions.

### Decide where a file runs before judging its result

At `644eb70b9`, the Windows release check used [Cairn’s list](../../tests/graph_accepted.txt) for six skipped Meter files. Session’s individual `native` marks covered its skips. When I simulated failures, the [release checker](../tools/_test_graph/core/release.py) excused all six Meter failures and rejected the protected Session failure.

Retire `tests/graph_accepted.txt`. Remove the reader for both `graph_accepted.txt` and `board_accepted.txt` from Cairn and the shipped graph. Extend the graph’s `# Test host: posix` and `# Test host: nt` opening comments to Python. Apply them within the roster’s limits, or on their own, in `run`, `status`, and release checks. A plain pytest skip still cannot remove a release requirement.

Mark the seven listed files for Mac and Linux. Keep Session’s 37 marked functions and their exact variants, both approved case skips in [the roster](../../pyproject.toml), and the must-pass rules. Include the protected host change in the plan’s Security Review. A failure on a required host always counts. Keep selection by change, saved results, and environment checks intact.

During upgrades, inspect both filenames under the project’s test root. Convert host restrictions to declarations. Flag any remaining gaps. Leave local files for the project to remove.

## Rationale

One shared count reader prevents disagreement between author and release checks. Cairn maintains its own inventory and installer rules.

## Alternatives considered

Moving the checker intact preserves two competing instructions for document review. Folding Cairn policy into shipped prose tools burdens every project. Keeping the current layout leaves obsolete launchers beside live fixtures. Deleting the exception list alone would leave the Windows Meter skips unresolved. Moving it into the roster would retain the failure waiver.

## Documentation / doctrine surface

Align the local templates, rules, help, release procedure, methodology, and reference guide. Explain project tools in both developer tree guides. Update the module copies, tool and template guides, and installer inventory for counts. Remove estimator instructions and the obsolete path exception. Update the test README, both graph guides, the changelog, and the upgrade guide. Point the [dependency budget](../../install/DEPENDENCY_BUDGET.md) and floor test at the development environment. Keep manual pip guidance in the [runtime contract](../../docs/methodology/runtime-contract.md). Preserve historical records.

## Evidence / verification plan

On Mac with Python 3.13.13, I simulated file marks with the graph’s host filter at `56674086b`. Mac kept 166 files and Linux kept 117. Windows went from 118 to 111, omitting exactly the seven listed files. The same filter reproduced both LHM entries and all five modflow_tools entries. I found no tracked list in assai. I did not run those projects.

Verify the Python declarations through the graph with and without a roster. Check both host directions, conflicting declarations, a missing result, and a failed required file with a legacy entry. Remove the reader’s test, Guard, and stub in the project trust test. Keep the negative control for a plain pytest skip.

Check the resolved mappings, ZIP, and fresh installs with and without `claim-check`. Confirm the gate and estimator stay out. Verify all five retirements, edited copies, and a populated registry through upgrade. Remove estimator checks from shared tests. Exercise both prose commands on a changed count, a dated snapshot, and a malformed marker. Check that the real Quickstart passes the generic command and a wrong preset count fails the gate.

Plant a stray tool and a broken template reference. Confirm refusal of a wrong count, missing reader, and escaping measurement root. Exercise reference verification from the command and its graph caller on disposable copies. Update public Promises and narrow Guards. Use selected existing tests through the graph, retaining distinct refusals and the protected roster.

## Signals the change is wrong

A required test disappears on its own host, a one-page edit requires a full layout check, a moved file escapes its check, an upgrade deletes a local edit, an adopter receives a retired tool, or verification changes a working model.

## Scope delta

- **Scope delta**: preserved. All 23 files have a disposition. **disposition**: guard. Keep the cut checks, Windows cases, and count behavior. Move the count command and helper without changing project data.
- **Scope delta**: lost. Retire platform waivers for failed or skipped files and the pip shortcut that installs three development tools from a second list. **disposition**: accept if the Maintainer agrees.
- **Scope delta**: lost. Retire instruction-size estimates, byte reports, cap warnings, and strict enforcement in Cairn and adopter projects. **disposition**: accept by Maintainer direction below.
- **Scope delta**: lost. Retire the old trial’s blanket skip refusal, historical sampling and review-file attribution, and the line-count example. Replace the whole-tree smoke check on ordinary Markdown edits with the scoped checks above. **disposition**: accept if the Maintainer agrees.

## Review outcomes

1. Taken. The Windows row names the implementer, trigger, eight required results, and incomplete evidence.
2. Taken. The reference command supplies the root without importing from the test package. Verify both entry paths.
3. Taken. Layout distinguishes local ownership from installed paths. Check the installer and ZIP separately.

## Maintainer addition -- 2026-12-16

> We aren't just willy-nilly moving these things either. We are assessing what is desired, pulling them apart, and sticking them into our current toolset. Any new tools need justification.

> That was always true. The consumer didn't ship for a long time. Projects will very often have their own tools. We should totally have tools that don't ship.

> Yeah, let's retire token_budget.py entirely, both here and in adopters. Please revise the proposal accordingly.

> Yeah, let's do that. Please revise the proposal to fold both into prose.py and _prose/ as you suggest.

> Yeah, go ahead and investigate retiring graph_accepted.txt entirely. If we can, fold that into the proposal as well.
