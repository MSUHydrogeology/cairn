# Plan: Run reference verification from the reference command

**Source proposal**: dev/proposals/archive/2026-12-16-codex-test-support-and-tools.md
**Proposal costs**: omit
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-16
**Reviews**: none yet
**Rules that apply**: [Testing](../rules/testing.md), [Conventions](../rules/conventions.md), [Protected surfaces](../rules/protected-surfaces.md), [Development environments](../rules/development-environment.md)

## Build summary

Give the reference command a verify action that checks one or more translations in temporary repositories without changing anyone’s working model.

## What exists

[The reference command](../../reference-model/reference_cli.py) knows the source root, languages, prerequisites, exports, and how to run a copy. `tests/verify_reference_graph.py` first finds the checkout through the test package, then loads that same command by path. Move the verification steps into the command’s own file. The two files total 1,083 lines before removing duplicate startup. No new tool, subpackage, or per-language command entry is needed.

**Planned symbols.** Keep the existing fixtures and thresholds together. Move private operations with their single jobs. Use `run`, `git`, `prepare`, `configure_r_test_library`, and `run_action` directly.

| Symbol | Job |
|---|---|
| main | Extend dispatch. Accept named languages followed by verify, or all languages. Reject unknown languages before exporting. Report failures with a nonzero exit. Preserve all other actions. |
| verify | Move the existing function. Verify a committed translation in a fresh disposable export. Refuse dirty inputs. Preserve persistent repositories. Fail on wrong selection, reuse, skips, package evidence, tables, or missed planted faults. |
| _test_graph, _check_states | Reuse the exported graph command and its report to compare file states. |
| _commit_edit | Move the single-site edit and commit inside the disposable export. |
| _check_skips | Move the saved skip and platform checks. Use the host plan’s declaration once available. |
| _check_breaks | Move the two planted solver faults and check the affected file fails for each. |
| _check_julia_manifest, _check_rust_crates, _check_r_packages | Move the existing package checks for these languages. |
| _rows, _check_tables | Move table reading and comparison against the Python result using the specification tolerances. |
| _BREAKS, _SKIPS, _JULIA_PACKAGES, _R_PACKAGES, _RUST_CRATES | Retain the existing edits, skip expectations, and package sets as private data. |

## The work

1. In `reference-model/reference_cli.py` accept `python -B reference-model/reference_cli.py python matlab verify` and `--all verify`. Keep the explicit R library option for verification. Dispatch before resolving the persistent modeling folder. Keep the Mac host check, input checks, and failure reporting. Restrict this action to known translations. Ordinary command specifications must not acquire a required verify entry. Keep ordinary builds, plots, benchmarks, and tests unchanged.
2. Export the source, model inputs, and graph at the same revision in a new temporary directory per language. Keep case edits, commits, reverts, and output there. Use the supplied source root. Remove test-package discovery, the duplicate parser, and the separate launcher. Keep the existing R library setup and other prerequisites. Make no changes to the ten models or their test files.
3. Preserve the positive and negative controls. Record the named passes, change the tracked case, and require exactly its guarding file to become stale. Reverting restores applicability without another run. Check the saved skip and both host directions. For Python, coordinate with the host plan on the opening comment form. Keep the plain-skip distinction in the graph tests. Compare the same head and budget tables with the Python copy using [the specification](../../reference-model/SPEC.md). A setup error cannot establish that halving the cell width or reversing the recharge sign caused the affected test to fail.
4. Update `tests/test_reference_graph_components.py` to call the real command’s dispatch with an isolated source. Change [the release caller](../../tests/release/test_reference_model_graph.py) to use the new action with the same available-language selection, model Python, and timeout. Retarget Guards to the public operations checked. Keep the independent MATLAB driver case and each model’s graph. Remove `tests/verify_reference_graph.py`.
5. **Documentation.** Update [the reference guide](../../reference-model/README.md), command help, and Promises to distinguish disposable verification from normal work in the run folder. No doctrine surface changes. The quality plan owns the shared changelog. Hand it the new command and any live cross-references. Keep historical evidence intact.

## Scope check

This plan covers the ten-language reference action in the accepted proposal. The host plan owns the reader and its declarations. Only the matching Python verification edit depends on that interface. No change to platform availability, scientific equations, or tolerances.

## Shown working

Check help, argument validation, and path resolution without launching a model. Use the prose checks. Wait until the whole proposal is implemented before any graph testing, including verification that starts a model’s graph.

At the combined handoff, use the graph-selected reference component and CLI checks. Exercise one direct verification on a disposable translation and check the existing release caller through its release roster. The direct check and caller must use the same verified entry and leave existing run repositories untouched. Keep all model faults, package checks, and scientific comparisons. Record which translations actually ran, the interpreter, and any unavailable host prerequisites. Do not run the release set during ordinary development.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Security Review -- Sol -- 2026-12-16

I read the plan, accepted proposal, reference CLI, verifier, build engine, and release caller at `e557c94d1`. I ran no model or graph checks.

1. **Bind the verification evidence to one commit.** `reference-model/reference_cli.py` lines 243–261 export translation inputs with `git archive` but run the installer from the live source tree to populate the graph. `tests/verify_reference_graph.py` lines 227–238 also read the working Python solver and cases, load commands through a script-relative default, and call `run_action`, which can resolve `HEAD` again. The old install/template diff check at line 275 misses untracked inputs. As a result, a verification report can name the translation commit while drawing evidence from other bytes. State in steps 1–3 how both table producers, the command specifications, installer, and installed graph use the same captured revision from the supplied source root. Add a dispatch-level check with distinct working-tree or later-revision inputs that would produce a different result if consumed.
2. **Require evidence of the expected failure.** The plan excludes setup errors as proof, but `tests/verify_reference_graph.py` lines 118–136 currently accept any `RuntimeError` from the graph. A missing prerequisite can therefore appear to prove the solver test detects a fault. Specify the observed outcome required from the named test file and a control where a setup failure leaves verification failed. Keep both solver mutations and verify the revert restores the original bytes.
3. **Reject non-finite comparison values.** In `tests/verify_reference_graph.py` lines 239–246, Python's `float` accepts `NaN`, and a difference involving `NaN` never exceeds the tolerance. A broken result can pass the stated agreement check. Require finite numeric cells on both sides and one planted non-finite table value that fails through the comparison. Keep the specification tolerances.

## Plan review -- Terra (Reviewer) -- 2026-12-16

I found no additional plan defect beyond the three findings in Sol's Security Review above. The Maintainer decides whether the plan is ready to implement.

I compared the plan with the accepted proposal at `e557c94d1` and read the existing verifier, the reference command's dispatch and export functions, and the release caller. The plan retains disposable repositories, the ten-language interface, the existing release selection and the checks for selection, reuse, skips, package evidence, tables and planted faults. I searched for `verify_reference_graph`, `_check_tables` and `_check_breaks`; the known verifier and release caller appeared alongside the guide and component test. The plan names the existing command and verifier operations for reuse and updates those live callers. I found no second verifier to consolidate.

Sol's findings identify gaps in the evidence binding, fault outcome and table comparison that must be resolved for the stated checks to prove their claims. I did not run a model or graph command because the Maintainer held graph testing until the whole proposal is implemented. I did not verify host prerequisites or prove that the new dispatch leaves persistent repositories untouched; the planned disposable-entry checks must establish that behavior.
