# Check Cairn’s own work where it happens

**Author**: Codex
**Status**: awaiting-decision
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-16
**Reviews**: proposal usual 3b474503a (Sol, 2026-12-16)
**Rules that apply**: [Testing](../rules/testing.md), [Conventions](../rules/conventions.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Give Cairn’s own checks to the existing quality gate and retire `token_budget.py` in Cairn and adopter projects. Fold `check_cairn.py` into the gate. Keep ordinary prose checks, security scanning, and model verification with their existing tools.

Proposed paths:
- `dev/tools/quality_gate.py`
- `dev/tools/_quality_gate/`
- `dev/requirements-dev.txt`

## Context

Will these instructions still work in the adopter’s project? I made a temporary template link to a page in Cairn’s methodology folder. On Mac with Python 3.13.13, `prose.py links` passed because the page existed. [Cairn’s checker](../../tests/check_cairn.py) correctly refused the reference because the installer leaves that page behind. A link to a neighboring template passed.

The [plan template](../plans/_template.md) names the whole-tree command for any Markdown change. The [installer guide](../../install/fidelity-check.md) calls for it at review. [Cut Steps 3 and 5](../release/RELEASE_PROCESS.md) use the full check. The checker’s opening description lists three checks and leaves out checkout layout and verified counts.

## Proposal

### Give each check a trigger

| When | Who runs what |
|---|---|
| Before committing prose | The author uses `prose.py` for claims, links, and snippets. Keep `quality_gate.py --sub neutrality`. |
| Reviewing changed templates, shipped guidance, or a page with a registered count | The implementer runs `quality_gate.py FILE …` on those paths before review or, for work without review, before committing. Flag references to internal pages that adopters will lack, apply content rules by file class, look for home paths, and verify counts. Review IDs stay advisory. |
| Changing tool or template inventory, install mappings, or root discovery | The implementer runs `quality_gate.py --sub layout` before review. Use the same check to diagnose local checkout problems. |
| Sweep A | Keep the comparison of installed copies and the advisory release boundary report. A possible reference in that report needs judgment. A known dangling template reference fails the check above. |
| Cut Step 3 | The assigned reader runs `quality_gate.py --sub integrity` on the verified candidate. This preserves the entire former self-check. The separate security content audit and the read of shipped instructions remain due. |
| Cut Step 5 | After the Mac graph passes, the release agent runs `quality_gate.py` once for integrity, neutrality, and redundancy. Keep both cut triggers. |

### One Cairn-owned command

Use `dev/tools/quality_gate.py` for dispatch and reporting. Approve `dev/tools/_quality_gate/` for four responsibilities. I counted 1,708 lines across the [gate](../release/quality_gate.py) and self-check at `eb918cace`.

- **Layout** refuses Git symlinks, local symlinks, and Windows junctions before inspecting the inventory. Keep checks for guessed roots and missing or unused templates. Allow exact Cairn-owned tool paths alongside installer destinations. Reject strays, missing local files, and ownership collisions.
- **Documents** applies Cairn’s rules to results from the packaged prose and content readers. Preserve their fixed source paths, reference exceptions, and diagnostics. Whole-tree integrity starts with layout, includes link and claim checks, and searches all tracked files for home paths, including archives. Probe external links only on request.
- **Neutrality** keeps the existing scan of public text and templates. It can still run alone.
- **Redundancy** keeps the document comparison, Python reference check, and callback exceptions. Follow the sources out of `tests/` so a move cannot take them out of the scan.

Project tools can live in `dev/tools/` without shipping. Cairn’s installer determines what it installs. Its [keep list](../release/keep.json) determines what the ZIP contains. No adopter needs Cairn’s own template inventory or policy.

### Resolve the other work under `tests/`

I checked all 23 top-level files whose names do not start with `test_`, including the self-check above.

| Job | Decision |
|---|---|
| Check numbers in prose | Retire the parallel `measurements.py` and `verify_counts.py`. Reuse the [shipped annotation reader](../../templates/modules/default-on/verify_counts.py). I found two annotations in tracked Markdown outside archives. Compare the [Quickstart module count](../../docs/quickstart.md) with the installer’s preset expansion. Reject malformed or unknown keys. Drop the example that measures a source file’s length. Leave general registry validation and counters with the shipped tools. |
| Estimate instruction size | Retire `tests/token_budget.py` and `templates/modules/default-on/token_budget.py` without a replacement. Remove the installer entry from `documentation-plan`. Keep that module, the existing word limits, and the Meter unchanged. |
| Verify graph behavior in ten languages | Fold `verify_reference_graph.py` into [the reference command](../../reference-model/reference_cli.py) as a verify action. Pass its existing source root into the verifier. Reuse its export and run functions. Keep edits inside disposable exports, away from persistent run repositories. Keep selection, reuse, skip, table, and planted-fault checks separate from routine model runs. |
| Set up development | Keep the pip option alongside Conda. Put `requirements-dev.txt` at `dev/requirements-dev.txt` because it supplies release scanners as well as the Python floor test. Correct the obsolete setup instructions. |
| Audit past work | Retire `audit_report.py` and its dedicated tests. On Mac with Python 3.13.13 it warned on 146 of 157 archive entries. It counted zero reviews on [a plan with three](../plans/archive/2026-12-15-sweep-package.md). Keep the board’s review reader and Sweep G’s lifecycle review. |
| Verify Windows interpreter binding | Retire `run_windows_interpreter_binding.py`. It imitates graph startup and invokes pytest at an obsolete path. Keep the [protected graph file](../../tests/security/test_git_interpreter_binding_portable.py). When verifying a Windows binding change, the implementer checks the recorded Windows results for all eight junction and link cases across the source and shipped copies. Missing, failed, or skipped Windows cases leave verification open. POSIX exclusions stand. |

**Upgrading adopters.** I checked the installer mappings and template contents in the three supported releases. v0.10.0 and v0.10.1 shipped identical copies of `token_budget.py`. v0.11.0 shipped a second version. Register both versions for [normal retirement](../../install/UPGRADE.md#retire-unchanged-copies). Tell adopters to remove calls from their workflows before using `--remove-retired`. Keep edited or unrecognized copies for local review.

I found the self-check but no workflow naming the audit or Windows launcher in v0.10.0, v0.10.1, v0.11.0, or this checkout. I excluded tests, deliberation records, and exceptions. Manual use is unknown.

Keep the other fifteen files with their users.

- `_git_stand_in.py` forwards Git calls. `_windows_programs.py` builds substitute programs. Share the compiler invocation in the latter. Preserve each fixture’s compiler selection, timeout, and cleanup.
- `_graph_fixture.py`, `_graph_started.py`, `_release_tags.py`, `_upgrade_fixture.py`, `_repo_root.py`, `_session_tree.py`, `session_support.py`, and `meter_support.py` supply test projects, fixtures, or data. Confine simulated graph startup to scratch suites.
- `security_manifest.py` owns protected membership. `graph_accepted.txt` records platform exceptions. Keep `conftest.py`, `__init__.py`, and `README.md` for pytest controls, package identity, and test instructions.

## Rationale

The release process should decide when to run checks on a candidate. Developers need the same answers while they can still fix a template or a missing file. One local command serves both. Its extra maintenance is an explicit list of project-owned tool files.

## Alternatives considered

Moving the checker intact preserves two competing instructions for document review. Folding Cairn policy into shipped prose tools burdens every project. Keeping the current layout leaves obsolete launchers beside live fixtures.

## Documentation / doctrine surface

Align the local templates, developer rules, tool help, and release procedure on the triggers above. Update the installation and security references, methodology, reference guide, and matching module copies. Explain project-owned tools in both developer tree guides. Remove token-budget instructions from both copies of the documentation module, the tool and template guides, and the upgrade procedure. Drop the obsolete path exception. Announce the retirement in the changelog and upgrade guide. Preserve historical migration records.

## Evidence / verification plan

Check the resolved installer mappings, ZIP keep list, and archive contents. Confirm that neither the Cairn-only gate nor `token_budget.py` ships. Verify a fresh install omits the estimator and upgrades can retire both released versions while preserving local edits. Remove the estimator’s cases, assertions, and Guards from the shared tests. Keep their count and installer checks.

Plant a stray tool and a broken template reference. Confirm refusal of a wrong count, missing reader, and escaping measurement root. Exercise reference verification from the command and its graph caller on disposable copies. Update public Promises and narrow Guards. Use selected existing tests through the graph, retaining distinct refusals and the protected roster.

## Signals the change is wrong

A one-page edit requires a full layout check, a moved file escapes its check, an upgrade deletes a local edit, an adopter receives a retired tool, or verification changes a working model.

## Scope delta

- **Scope delta**: preserved. All 23 files have a disposition. **disposition**: guard. Keep the full cut checks, targeted document checks, and all Windows-specific cases.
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
