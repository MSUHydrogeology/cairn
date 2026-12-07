# Plan: Connect pytest and MATLAB to the existing promise graph

**Source proposal**: dev/proposals/archive/2026-12-07-codex-native-test-graph-adapters.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-07
**Rules that apply**: [testing](../rules/testing.md), [protected surfaces](../rules/protected-surfaces.md) and [certifying runs](../rules/certifying-runs.md)

## Build summary

Give pytest and MATLAB one plugin boundary and prove parity on the Mac through the existing graph and the two direct translations of the groundwater model.

## What exists

The selector already owns tracked input reads, dependency selection and result keys. The runner already owns paths, run approval, private checkouts, canary admission, resume and per-file result merging. Its launch, report and independent certification collection currently recognize pytest. The installer can add verbatim files to the existing module during upgrade. The standalone groundwater repositories passed 19 Python and 11 MATLAB cases, and the Python graph showed case-specific invalidation. MATLAB R2026a Update 2 also collected a requested file directly. No MATLAB graph evidence exists yet. [Selector](../tools/test_graph.py#L2279) · [Runner](../tools/test_graph_run.py#L3195) · [Release reader](../tools/graph_release.py) · [Prior reference evidence](archive/2026-12-07-python-matlab-reference-model.md#implementation-evidence)

## The work

1. **Discovery and declarations.** Add one bundled registry and internal contract joining repository-relative test and source paths, promise and input links, runtime identity, collection and completed results. Python keeps its current syntax readers behind the pytest entry. MATLAB reads file-level `% Promises:`, `% Guards:` and `% Calls:` from tracked text. Use exact paths and the existing one-level direct caller rule. Resolve the same links for selection, coverage, lookup, replay and result keys. Extend configuration and `init` for native-only roots and disjoint test scopes in mixed projects. Keep existing Python-only configurations and keys applicable.
2. **Native execution.** Demultiplex the already validated selection by plugin. Keep the existing combined file count, approval, private checkout, resume, preview, retry, seeded spot checks and evidence admission. Wrap the present pytest launcher and reporting path. The MATLAB bridge invokes a fixed native helper in the private checkout, reads a tracked setup entry, verifies declared MATLAB file binding and collects each selected file with `testsuite`. Compare the exact native case inventory and results. Match the build observed at launch with the local runtime identity used for canary admission. Route `-n` to pytest; MATLAB batches may run serially. Named adapter canaries use the present admission rules. A refused attempt produces no new pass and preserves earlier records under the current applicability rule.
3. **Certification and installation.** Feed native tracked file membership and normalized collection facts to the existing independent release reader. Bind the driver to the exact committed candidate, verify eligibility and identity on the host, and admit only complete per-file receipts to the current release projection. Keep Cairn-only release commands and required security groups at their current boundary. Put the registry and MATLAB driver twins in the existing `test-graph` install map and document opt-in activation in both module guides. Preserve installer ownership and byte-for-byte copies. Project settings are bounded data naming registered plugins, scopes and tracked inputs. They supply no arbitrary launcher. Keep all project tests outside the adopter install.
4. **Reusable reference framework.** Use one unshipped driver to export each committed reference translation and its shared cases, install the graph from the named Cairn candidate, initialize independent temporary Git checkouts and invoke the public graph. Keep language-specific setup, runtime and test selections in each translation’s fixture or small configuration. A later direct translation can add those inputs without duplicating the verification code. Use two unrelated guarded files, change and revert one committed case and check selection, stale/current state and restored applicability. Add only reference behaviors needed to exercise a plugin promise. A Mac release guard invokes this framework on both translations. Keep the runtime-free malformed-result guard with the existing graph tests.

Proposed paths:
- `dev/tools/test_graph_plugins.py`
- `dev/tools/test_graph_matlab.py`
- `dev/tools/test_graph_matlab_runner.m`
- `templates/modules/default-on/test_graph_plugins.py`
- `templates/modules/default-on/test_graph_matlab.py`
- `templates/modules/default-on/test_graph_matlab_runner.m`
- `reference-model/verify_graph.py`
- `reference-model/matlab/pyproject.toml`
- `tests/test_reference_model_graph.py`

Use `dev/tools/test_graph_plugins.py` and `templates/modules/default-on/test_graph_plugins.py` for the same registry and shared contract. Keep `dev/tools/test_graph_matlab.py` and `templates/modules/default-on/test_graph_matlab.py` identical, as well as `dev/tools/test_graph_matlab_runner.m` and `templates/modules/default-on/test_graph_matlab_runner.m`. `reference-model/verify_graph.py` serves the permanent Mac guard in `tests/test_reference_model_graph.py`. Put the MATLAB export settings in `reference-model/matlab/pyproject.toml`, alongside the existing Python graph settings in that translation.

## Scope check

Follow the [accepted Decision](../proposals/archive/2026-12-07-codex-native-test-graph-adapters.md#decision----maintainer----2026-12-07). Deliver full command and certification parity through integration with the existing graph, with Mac-only multi-language evidence and a reusable verification framework for direct reference translations. The LHM trial in the earlier proposal body was superseded. Keep adopter upgrades confined to the normal install map. This plan changes no doctrine, verdict rules, release triggers, project science, or other languages. It neither schedules a release nor approves a whole-graph launch.

## Shown working

- Run the focused existing Python graph port promises affected by the wiring. Demonstrate a pre-existing Python pass through the new reader. In a bounded mixed workspace, exercise the public commands and their existing branches through both plugins. Reuse existing tests for unchanged graph policy. Show the combined run-limit refusal and report absent runtime or rejected evidence without inventing a verdict.
- Run the permanent verifier from an authorized Mac candidate. Record pinned source, runtime, setup and file counts for both translations. Open the same committed reference inputs on the launch side and refuse a missing tracked or shadowed input. Show malformed collection, missing, duplicate and incomplete results yield no admitted pass. Use one deliberately invalid driver or runtime report to show the independent provenance check refuses it.
- Register the native verification guard in the existing Mac release roster without altering the other hosts’ eligibility. Prove a real native file, from the translated groundwater suite, is independently collected and receives an eligible Mac certification receipt in a clean committed Cairn acceptance checkout. Show loss of that receipt leaves the expected gap. Use authorized scopes under the existing certification rule. The release cut still uses its own required candidate and approvals.
- Check fresh install and upgrade under the current map, with a Python-only configuration and a native opt-in. Check shipped-byte parity, the marker and membership guards, and exclusion of the reference model and tests from adopter packages. Use the claim, link, snippet and neutrality gates and the committed affected coverage comparison.
