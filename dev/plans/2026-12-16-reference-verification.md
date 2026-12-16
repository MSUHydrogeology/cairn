# Plan: Run reference verification from the reference command

**Source proposal**: dev/proposals/archive/2026-12-16-codex-test-support-and-tools.md
**Proposal costs**: omit
**Status**: awaiting-code-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-16
**Reviews**: plan usual bcf81ac15 (Terra, 2026-12-16), plan security 3a6f4598b (Sol, 2026-12-16)
**Rules that apply**: [Testing](../rules/testing.md), [Conventions](../rules/conventions.md), [Protected surfaces](../rules/protected-surfaces.md), [Development environments](../rules/development-environment.md)

## Build summary

Give the reference command a verify action that checks one or more translations in temporary repositories without changing anyone’s working model.

## What exists

[The reference command](../../reference-model/reference_cli.py) knows the source root, languages, prerequisites, exports, and how to run a copy. *tests/verify_reference_graph.py* first finds the checkout through the test package, then loads that same command by path. Move the verification steps into the command’s own file. The two files total 1,083 lines before removing duplicate startup. No new tool, subpackage, or per-language command entry is needed.

**Planned symbols.** Keep the existing fixtures and thresholds together. Move private operations with their single jobs. Use `run`, `git`, `prepare`, `configure_r_test_library`, and `run_action` directly.

| Symbol | Job |
|---|---|
| main | Extend dispatch. Accept named languages followed by verify, or all languages. Reject unknown languages before exporting. Report failures with a nonzero exit. Preserve all other actions. |
| verify | Move the existing function. Verify a committed translation in a fresh disposable export. Refuse dirty inputs and bind every comparison to the captured commit. Preserve persistent repositories. Fail on wrong selection, reuse, skips, package evidence, tables, or missed planted faults. |
| _test_graph, _check_states | Reuse the exported graph command and its report to compare file states. |
| _commit_edit | Move the single-site edit and commit inside the disposable export. |
| _check_skips | Move the saved skip and platform checks. Use the host plan’s declaration once available. |
| _check_breaks | Move the two planted solver faults and check the affected file fails for each. |
| _check_julia_manifest, _check_rust_crates, _check_r_packages | Move the existing package checks for these languages. |
| _rows, _check_tables | Move table reading and comparison against the Python result using the specification tolerances. |
| _BREAKS, _SKIPS, _JULIA_PACKAGES, _R_PACKAGES, _RUST_CRATES | Retain the existing edits, skip expectations, and package sets as private data. |

## The work

1. In `reference-model/reference_cli.py` accept `python -B reference-model/reference_cli.py python matlab verify` and `--all verify`. Keep the explicit R library option for verification. Dispatch before resolving the persistent modeling folder. Keep the Mac host check, input checks, and failure reporting. Restrict this action to known translations. Ordinary command specifications must not acquire a required verify entry. Keep ordinary builds, plots, benchmarks, and tests unchanged.
2. Resolve the supplied source commit once. Reuse the Git export helpers to give each language a temporary, clean copy of that commit, including the installer, templates, command specifications, cases, solver, and Python comparison code. Pass that root explicitly to command loading, installation, and both table producers. Use the prepared copy for run actions so they cannot refresh it from a moving checkout. Keep case edits, commits, reverts, and output there. Use the supplied source root. Remove test-package discovery, the duplicate parser, and the separate launcher. Keep the existing R library setup and other prerequisites. Make no changes to the ten models or their test files.
3. Preserve the positive and negative controls. Record the named passes, change the tracked case, and require exactly its guarding file to become stale. Reverting restores applicability without another run. Check the saved skip and both host directions. For Python, coordinate with the host plan on the opening comment form. Keep the plain-skip distinction in the graph tests. Compare the same head and budget tables with the Python copy using [the specification](../../reference-model/SPEC.md). Reject missing, extra, or non-finite numeric cells on either side before applying the same tolerances. For each planted fault, require a fresh failing result for the named test from that edit. A launch error, failed setup, or earlier failure cannot qualify. After each revert, compare the solver bytes with the original.
4. Update `tests/test_reference_graph_components.py` to call the real command’s dispatch with an isolated source. Change [the release caller](../../tests/release/test_reference_model_graph.py) to use the new action with the same available-language selection, model Python, and timeout. The graph lists the top-level reference files as data. Guard the command as `computed-load` in the dispatch fixture and `program` in the release caller. Keep the independent MATLAB driver case and each model’s graph. Remove *tests/verify_reference_graph.py*.
5. **Documentation.** Update [the reference guide](../../reference-model/README.md), command help, and Promises to distinguish disposable verification from normal work in the run folder. No doctrine surface changes. The quality plan owns the shared changelog. Hand it the new command and any live cross-references. Keep historical evidence intact.

## Scope check

This plan covers the ten-language reference action in the accepted proposal. The host plan owns the reader and its declarations. Only the matching Python verification edit depends on that interface. No change to platform availability, scientific equations, or tolerances.

## Shown working

Check help, argument validation, and path resolution without launching a model. In the dispatch fixture, distinguish the committed source from a later or untracked input. A change outside the export cannot change the result. Use the prose checks. Wait until the whole proposal is implemented before any graph testing, including verification that starts a model’s graph.

At the combined handoff, use the graph-selected reference component and CLI checks. Exercise one direct verification on a disposable translation and check the existing release caller through its release roster. The direct check and caller must use the same verified entry and leave existing run repositories untouched. As disposable controls, show that setup failure cannot satisfy a fault check and that a planted NaN fails comparison. Keep all model faults, package checks, and scientific comparisons. Record which translations actually ran, the interpreter, and any unavailable host prerequisites. Do not run the release set during ordinary development.

## Review outcomes

1. Taken. Both reviews call for evidence from one revision. Steps 1–3 bind the installation, commands, inputs, and comparisons to the same source export.
2. Taken. Step 3 requires the intended test to fail on each edit. The setup control checks that a broken run cannot stand in for a detected fault.
3. Taken. Check both tables for finite values before the numerical comparison and reject a planted NaN.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Code review -- Sol -- 2026-12-16

1. An aborted native test can count as a detected solver fault. `_check_breaks` requires a failed file at the edit commit and looks for individual failure evidence only for Python. `read_report` accepts an empty report or closes a truncated one. `validate_report` turns a missing file report or case outcome into failure evidence for the graph. In a disposable Python 3.13.13 probe using the committed report reader and classifier, the C verifier accepted two modeled fresh file failures with zero completed native cases. Require an explicit failed outcome for the intended case from each native run, tied to the edit commit. Show that an aborted run without the case outcome is refused, alongside a planted solver fault the case detects. [Reference command](../../reference-model/reference_cli.py) · [Native build](../tools/_test_graph/languages/build.py) · [Native report validation](../tools/_test_graph/languages/launch.py)

Planned symbols checked: `main`, `verify`, `_test_graph`, `_check_states`, `_commit_edit`, `_check_skips`, `_check_breaks`, the three package checks, `_rows`, `_check_tables`, and the planned fault, skip and package data. The comparison shares the existing run command and its build path. The new `_TABLES` constant groups the existing tolerance tuples with their required headers. The changed public command and run interfaces have Promises blocks. The old symbol guards in the coverage handoff were unresolved under the listed root. `7139e06ae` points the component and release tests at their actual file loading and execution routes.

The implementer’s standalone Python check at `16f80378e` records three passing files and case selection and reuse. The before and after persistent repository revisions match. The supplied controls show that Python fixture setup alone cannot qualify and that either table producer can trigger a NaN refusal. The Mac release roster contains the production caller. I ran no permanent test file, release caller or native translation.
