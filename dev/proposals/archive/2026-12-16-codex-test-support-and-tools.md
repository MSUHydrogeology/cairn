# Where Cairn’s test helpers and commands belong

**Author**: Codex
**Status**: accepted
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-16
**Reviews**: proposal usual 3b474503a (Sol, 2026-12-16)
**Rules that apply**: [Testing](../../rules/testing.md), [Conventions](../../rules/conventions.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Decision summary

Of the 23 support files at the top of `tests/`, fold four into existing tools, retire five, convert one to JSON, and keep thirteen with the tests.

| File in `tests/` | Action | Where the work belongs |
|---|---|---|
| `check_cairn.py` | Fold in | `dev/tools/quality_check.py` and `dev/tools/_quality_check/` take over Cairn’s document and layout checks. |
| `verify_counts.py` | Fold in | `dev/tools/prose.py counts` checks numbers in documents through `dev/tools/_prose/counts.py`. |
| `measurements.py` | Fold in | `dev/tools/_prose/measurements.py` reads the project’s registered counters from `dev/.cairn/measurements.json`. |
| `verify_reference_graph.py` | Fold in | Add `verify` to [`reference-model/reference_cli.py`](../../../reference-model/reference_cli.py) for checks across ten languages. |
| `audit_report.py` | Retire | Drop historical sampling. Keep [the board](../../tools/board.py) and the release review of plans in Sweep G. |
| `graph_accepted.txt` | Retire | The seven affected test files declare where they run. A failed file can no longer pass the release check. |
| `requirements-dev.txt` | Retire | [`environment.yml`](../../../environment.yml) owns development dependencies. Keep manual pip guidance. |
| `run_windows_interpreter_binding.py` | Retire | For a binding change, the implementer checks all eight [Windows cases](../../../tests/security/test_git_interpreter_binding_portable.py) in the graph. Missing, failed, or skipped cases leave verification open. |
| `token_budget.py` | Retire | Remove the estimator from Cairn and adopter installations. Keep the Meter and word limits unchanged. |
| `security_manifest.py` | Convert | `tests/security_manifest.json` keeps the reviewed security files and their purpose independent of the graph roster. |
| [`_git_stand_in.py`](../../../tests/_git_stand_in.py) | Keep | Record and forward Git calls on Windows. |
| [`_windows_programs.py`](../../../tests/_windows_programs.py) | Keep | Build substitute programs. Both Windows fixtures call the compiler here. |
| [`_graph_fixture.py`](../../../tests/_graph_fixture.py) | Keep | Use the real graph commands, result keys, and store. Simulate child reports in temporary projects. |
| [`_graph_started.py`](../../../tests/_graph_started.py) | Keep | Simulate graph startup only for disposable suites that exercise pytest controls. |
| [`_release_tags.py`](../../../tests/_release_tags.py) | Keep | Use the installer’s Git reader to read tagged module tables as data. |
| [`_upgrade_fixture.py`](../../../tests/_upgrade_fixture.py) | Keep | Use the installer and its lockfile reader to set up upgrade tests. |
| [`_repo_root.py`](../../../tests/_repo_root.py) | Keep | Find Cairn’s source checkout by its marker, even outside an installed tools folder. |
| [`_session_tree.py`](../../../tests/_session_tree.py) | Keep | Copy the actual Session launcher and packages into disposable projects. |
| [`session_support.py`](../../../tests/session_support.py) | Keep | Prepare Git repositories and sample files. The tests call Session. |
| [`meter_support.py`](../../../tests/meter_support.py) | Keep | Build temporary accounts and provider logs, then invoke the real Meter. |
| [`conftest.py`](../../../tests/conftest.py) | Keep | Enforce pytest startup and platform rules. |
| [`__init__.py`](../../../tests/__init__.py) | Keep | Identify the test package. |
| [`README.md`](../../../tests/README.md) | Keep | Explain how to run tests. Move count instructions to the `claim-check` guide. |

Proposed paths:
- `tests/security_manifest.json`
- `dev/tools/quality_check.py`
- `dev/tools/_quality_check/`
- `dev/release/quality_check_exceptions.json`
- `dev/tools/_prose/counts.py`
- `dev/tools/_prose/measurements.py`
- `templates/modules/team-gated/_prose/counts.py`
- `templates/modules/team-gated/_prose/measurements.py`
- `dev/.cairn/measurements.json`

## Context

I checked every tracked file directly under `tests/` whose name does not start with `test_`. Some are commands that agents need outside testing. The [plan template](../../plans/_template.md), [installer guide](../../../install/fidelity-check.md), and [release procedure](../../release/RELEASE_PROCESS.md) all direct agents to Cairn’s self-check.

A template can link to a page that exists in Cairn but never reaches an adopter. On Mac with Python 3.13.13, I tried a link to a methodology page. `prose.py links` found the page. `check_cairn.py` correctly flagged the link. Both accepted a neighboring template.

## Proposal

### Put Cairn’s checks behind one command

Move `dev/release/quality_gate.py` to `dev/tools/quality_check.py`. It dispatches checks and reports results. Rename its [exceptions file](../../release/quality_gate_exceptions.json) to `dev/release/quality_check_exceptions.json` and keep the same Cairn policy. The two existing scripts total 1,708 lines at `eb918cace`. Group their work under `dev/tools/_quality_check/`.

- **Layout** rejects tracked and local symlinks, Windows junctions, guessed roots, and incomplete inspections. Check installer destinations and exact paths for Cairn’s own tools. Refuse missing, unused, unowned, or doubly owned files.
- **Documents** uses the packaged link, claim, count, and content readers. Preserve their source paths, file-specific rules, exceptions, and diagnostics. Full integrity starts with layout and checks home paths across tracked files, including archives. External links remain opt-in.
- **Neutrality** checks public text and templates and can run alone.
- **Redundancy** follows moved sources. Keep document comparisons, Python reference checks, and callback exceptions.

Keep `quality_check.py` and its package out of the installer and [release ZIP](../../release/keep.json). [The v0.13 board](../../PLANNING.md) separately considers which checks to offer adopters.

### When agents run the checks

| When | Who runs what |
|---|---|
| Before committing prose | The author checks claims, links, snippets, and neutrality. With `claim-check` installed, `prose.py check FILE` also checks registered counts. |
| Templates, shipped guidance, or Quickstart change | Before review or commit, the implementer runs `quality_check.py FILE …` for internal references, content, home paths, and the preset count. Review IDs stay advisory. |
| Tool or template inventory, install mappings, or root discovery change | The implementer runs `quality_check.py --sub layout` before review. Use this command to diagnose checkout problems, too. |
| Sweep A | The release agent compares copies and reads the advisory boundary report. A broken template link still fails the check. |
| Cut Step 3 | The assigned reader runs `quality_check.py --sub integrity` on the verified candidate. Keep the separate content audit and reading of shipped instructions. |
| Cut Step 5 | After the Mac graph passes, the release agent runs `quality_check.py` once for integrity, neutrality, and redundancy. |

### Check numerical claims with the prose tool

Use `python dev/tools/prose.py counts FILE …`. The existing [prose loader](../../tools/prose.py) supplies the project root, file access, and Git reader. Install both helpers with `claim-check`. Keep `templates/modules/team-gated/_prose/counts.py` and `templates/modules/team-gated/_prose/measurements.py` identical to Cairn’s copies.

- `counts.py` compares the number before each &lt;!-- verify: key --&gt; marker with a live count or dated snapshot. Reject malformed markers and unknown keys. In `check`, load counters only for marked text and report unavailable checks. Keep registry validation and exit codes for `counts`.
- `measurements.py` validates the registry and counts lines, files, Python definitions, and Git commits. A document can choose only a registered key. Preserve path limits and report an absent measurement root as a skip. Give Cairn the empty starter registry. Preserve adopters’ entries.

The [Quickstart](../../../docs/quickstart.md) counts modules in an installation preset. Give that count a distinct marker. `quality_check.py` uses the shared reader and the installer’s preset expansion. Other projects can check their prose without importing Cairn’s installer. Drop the old line-count example.

### Verify reference models in disposable exports

The reference command supplies its source root and reuses its export and run functions. Remove the verifier’s import from the test package. Run `verify` only on disposable exports. Check selection, saved-result reuse, skips, agreement with the Python tables, and detection of planted faults. Leave routine model runs and persistent run repositories untouched. Cairn tests the command. Each model runs its own graph.

### Keep the security list independent

Replace the Python table with `tests/security_manifest.json`. Key each entry by its exact repository path, with the same owner and reason. This removes the separate map for two relocated files. The [release reader](../../release/check_release_test_members.py) still adds the marker test. Keep the separate adopter list unchanged.

On Mac with Python 3.13.13, I converted the 13 entries in memory. With the marker, they matched all 14 required Mac paths. Check malformed, empty, and duplicate entries. Update the Consumer and its shipped copy together so the manifest and security tier stay protected. Update the protected rules, Guards, and release instructions. Read the previous tag’s manifest in its original format.

### Keep test setup small

The shared Git reader is for reads. Fixtures also create and commit disposable projects. Keep those writes in the tests. Use the installer’s `read_lockfile` for ordinary setup in place of a second parser. Keep independent checks of the actual output. Move the graph port’s parallel-start refusal probe into a disposable suite so the simulated launcher never targets a permanent test.

### Decide where a file runs before judging its result

At `644eb70b9`, Windows accepted six skipped Meter files through `graph_accepted.txt`. Session’s individual `native` marks covered its skips. When I simulated failures, the [release checker](../../tools/_test_graph/core/release.py) excused all six Meter failures and rejected the protected Session failure.

Extend the graph’s opening comments `# Test host: posix` and `# Test host: nt` to Python. Apply them in ordinary runs, status, and release checks, within the roster’s limits or on their own. Mark those seven files for Mac and Linux. Keep Session’s 37 marked functions and exact variants, [both approved case skips](../../../pyproject.toml), and the must-pass rules. Include the protected host change in the plan’s Security Review.

Remove the exception reader from Cairn and the shipped graph. A failure on a required host always counts. A plain pytest skip cannot remove a release requirement. Keep selection by change, saved results, and environment checks intact.

### Upgrade adopters without discarding local work

I found one released version of `verify_counts.py` and two each of `measurements.py` and `token_budget.py` across v0.10.0, v0.10.1, and v0.11.0. Register all five for [normal retirement](../../../install/UPGRADE.md#retire-unchanged-copies). Remove the old template scripts and installer entries. Keep `documentation-plan`.

Before `--remove-retired`, switch callers to `prose.py counts`, review direct imports, and drop estimator calls. Preserve edited and unrecognized copies. Inspect `graph_accepted.txt` and `board_accepted.txt` under the project’s test root. Convert genuine host restrictions to declarations, report remaining gaps, and leave those local lists for the project to remove.

## Rationale

Keep an independent check on the security roster. [The security marker test](../../../tests/test_security_marker.py) compares the Mac must-pass list in `pyproject.toml` with the independent security manifest plus the marker test itself. Combining the lists would remove that cross-check.

I found no workflow calling the audit report or the Windows launcher in the three tags above or the current checkout. I excluded tests, deliberation records, and exception lists. The search found the self-check. Manual use is unknown.

- On Mac with Python 3.13.13, the audit warned on 146 of 157 archived plans. It counted zero reviews on [a plan with three](../../plans/archive/2026-12-15-sweep-package.md).
- The Windows launcher imitates graph startup and runs pytest at an obsolete path. The graph covers four junction and link locations in both source and shipped copies. Keep their security tier and POSIX exclusions.
- I found the pip list in setup instructions and a historical installer move. The release checks use installed tools. Keep Vermin’s 1.8.0 minimum alongside Bandit and pip-audit in the environment file.

## Alternatives considered

Leaving all 23 files in place preserves obsolete commands. Moving the scripts intact keeps competing commands. Shipping Cairn’s preset rules burdens every adopter. Simply deleting the exception list leaves Windows skips unresolved. Copying it into the roster still excuses failures.

## Documentation / doctrine surface

Update local rules, both developer tree guides, templates, tool help, module copies, the reference guide, and the release procedure with the new triggers. Update installer mappings, the changelog, and upgrade guidance. Remove estimator instructions and obsolete [root exceptions](../../.cairn/root-count-allow.json). Point the [dependency budget](../../../install/DEPENDENCY_BUDGET.md) and floor test at the development environment. Keep pip guidance in the [runtime contract](../../../docs/methodology/runtime-contract.md). Preserve historical records and migration tables.

## Evidence / verification plan

I simulated host declarations on Mac with Python 3.13.13 using the graph’s host filter at `56674086b`. Mac kept 166 files and Linux kept 117. Windows went from 118 to 111, excluding exactly the seven intended files. The filter reproduced both LHM entries and all five modflow_tools entries. I found no tracked list in assai. I did not run those projects.

Update public Promises and give the affected tests narrow Guards. Use existing tests selected by the graph and disposable probes. Remove checks specific to the retired audit, estimator, and exception reader. Drop the obsolete reader stub in the project trust test.

- **Placement and installation.** Check layout ownership separately from resolved mappings, installs with and without `claim-check`, and ZIP contents. Confirm the quality checker and estimator stay out. Exercise all five retirements, edited copies, and a populated registry.
- **Documents.** Plant a stray tool and a broken template link. Check both prose commands with a changed count, dated snapshot, and malformed marker. Reject missing readers and escaping roots. Check the Quickstart against a real install. A wrong preset count must fail `quality_check.py`.
- **Graph.** Check both host directions with and without a roster. Reject conflicting declarations. Keep the plain-skip control. Missing results and required failures must leave the release check open even with a legacy entry.
- **Test support.** Exercise reference verification directly and through its graph caller on disposable exports. Keep each Windows fixture’s compiler choice, timeout, and cleanup when sharing the compiler call.

## Signals the change is wrong

A required test disappears on its own host, a one-page edit requires a full layout check, a moved file escapes its check, an upgrade deletes a local edit, an adopter receives a retired tool, or verification changes a working model.

## Scope delta

- **Scope delta**: preserved. Keep both cut checks, protected Windows cases, and count behavior. **disposition**: guard.
- **Scope delta**: lost. Retire whole-file waivers for failures and skips. **disposition**: accept if the Maintainer agrees.
- **Scope delta**: lost. Drop the three-tool pip file. **disposition**: accept if the Maintainer agrees.
- **Scope delta**: lost. Retire token estimates, byte reports, cap warnings, and strict enforcement. **disposition**: accept by Maintainer direction below.
- **Scope delta**: lost. Drop the old Windows launcher’s blanket skip refusal. **disposition**: accept if the Maintainer agrees.
- **Scope delta**: lost. Retire historical sampling and separate review-file attribution. **disposition**: accept if the Maintainer agrees.
- **Scope delta**: lost. Remove the line-count example. **disposition**: accept if the Maintainer agrees.
- **Scope delta**: lost. Scope ordinary Markdown checks to the edit. **disposition**: accept if the Maintainer agrees.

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

> Quick edit: let's go with `quality_check` instead of quality_gate?

> Do all of the underlined tools, plus session_support and meter_support use our dev/tools instead of rolling their own custom ones? If we are keeping security_manifest.py, please make it a json

> So, with the measurements.json, I think it belongs in dev/.cairn/

## Decision -- Maintainer -- 2026-12-16

**Tier**: heavy

**ACCEPTED.** The Maintainer’s words, verbatim:

> "Okay, I approve this proposal at the heavy tier. Please split the implementation into appropriate plans that can be implemented in parallel. Hold test_graph testing until the whole proposal is implemented."
