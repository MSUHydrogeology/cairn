# Plan: Connect pytest and MATLAB to the existing promise graph

**Source proposal**: dev/proposals/archive/2026-12-07-codex-native-test-graph-adapters.md
**Status**: ready-to-implement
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

### Plugin boundary and execution paths

Reuse the ordinary launch, certification execution, independent collection and release spot check entrances. One graph selection feeds all four paths. Only the plugins needed for eligible files and canaries participate in runtime admission. Bind the relevant runtime identities to the current resume checks. Update graph-port fixtures that copy named tool files.

Use a fixed per-invocation request and response at the native subprocess boundary. Exchange bounded JSON for the committed acquisition, requested paths and mode, case identities and outcomes. Reuse pytest’s existing reporter behind its plugin. Git retains the committed tree. The graph retains the tested commit and applicable input key per file. Existing status projection, record retention and receipt rules apply.

Resolve the MATLAB launcher from host settings outside the checkout. Start the fixed committed driver with a bounded request, controlled startup and search paths, and an exact tracked setup entry. Verify helper, setup, callable and observed runtime identity against the parent’s inputs, including before publication. Keep license settings out of reports. Validate the report in runner-owned scratch space against the approved batch. The verified file owner selects report and receipt validators, including during replay. Use one foreign-origin refusal and the malformed-report guard to exercise those boundaries.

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
- Register the native verification guard in the existing Mac roster. For receipt evidence, make a temporary clean committed Cairn acceptance candidate with the direct MATLAB translation and demo inputs under a distinct tracked scope and its `testPublic.m` in the independent Mac roster. Derive membership from the tracked configuration before collection. Run `--collect-roster --files` and `--certification --files` for the named file and its required canary within the existing approval rule. Confirm the exact native receipt and the file-specific gap when omitted, including when collection omits the file. Leave the existing Python host groups, protected nodes, other checks and accepted skip policy in force. The release cut uses its own candidate and approvals.
- In the mixed checkout with MATLAB unavailable, record a named Python pass and show the selected MATLAB file cannot supply a new pass. Start from a valid result when checking rejected evidence and verify existing applicable receipts still project through the current rules.
- Check fresh install and upgrade under the current map, with a Python-only configuration and a native opt-in. Check shipped-byte parity, the marker and membership guards, and exclusion of the reference model and tests from adopter packages. Use the claim, link, snippet and neutrality gates and the committed affected coverage comparison.

## Plan review -- Codex (Independent Internal Plan Reviewer) -- 2026-12-07

The plan follows the accepted Decision. It uses the two direct groundwater translations on the Mac, leaves LHM to its adopter upgrade, and keeps ordinary graph decisions in the shared graph. I compared the plan with the Decision and traced the current launcher, certification roster, module-internal upgrade and groundwater guard paths. As a positive reference control, the MATLAB steady file names the series case and the public test names the demo case. I read the recorded runtime evidence. I ran neither native tests nor certification in this review. [Steady test](../../reference-model/matlab/tests/testSteady.m) · [Public test](../../reference-model/matlab/tests/testPublic.m)

**Foundations**

1. **What already exists?** The project already has named and whole-scope preparation, private checkouts, independent release collection, a common receipt verdict and an upgrade path for added files of an adopted module.
2. **Is the arc complete?** Once the plan names the launch entrances, native acceptance layout and runtime scope below, it covers ordinary use through release evidence and the repeatable reference verifier.
3. **Is there a simpler set of changes?** Keep one combined selection and one read of the graph. Dispatch requests only after scope is settled, then feed verified file outcomes to the existing admission and projection. Use the already guarded series and demo inputs for the positive and unaffected reference results.

**[I1] Name the shared boundary’s existing call sites.** Ordinary execution, certificate execution, independent collection and the release spot check each call `start_pytest` today. The work says to demultiplex the selection and feed normalized facts to the release reader, leaving it unclear whether the two collection and spot paths will also dispatch. Name all four existing entrances and keep their current approvals, collect-only behavior and spot-check semantics. Update the existing graph-port fixtures that copy explicit tool lists when they need the registry. Their Python command guards can show that the old path still works. [Ordinary launch](../tools/test_graph_run.py#L3931) · [Certification execution](../tools/test_graph_run.py#L2660) · [Independent collection](../tools/test_graph_run.py#L2431) · [Release spot check](../tools/test_graph_run.py#L4263) · [Graph-port fixture](../../tests/test_test_graph_port.py#L99)

**[I2] Name where the native release receipt comes from.** The translated projects’ ordinary exports do not have Cairn’s release readers. The existing candidate roster admits tracked Python tests under `tests/`. A permanent Mac guard can exercise both translations and still leave the independent release reader seeing only a Python guard. Specify a clean Cairn acceptance checkout whose committed configuration and roster include an actual tracked groundwater MATLAB test and its inputs. Name the real independent collection and named certification entry points. Demonstrate that the native file is present in the Mac roster, earns a receipt and has a file-specific certification gap when that receipt is absent. This targeted evidence can coexist with unrelated gaps in the acceptance checkout. Keep any whole-roster launch under its existing authorization. [Candidate roster](../tools/graph_release.py#L304) · [Tracked test eligibility](../tools/graph_release.py#L52) · [Named certification and initial approval](../tools/test_graph_run.py#L2503) · [Ordinary reference export boundary](../../reference-model/README.md#prepare-a-run-repository)

**[I3] Pin how an unavailable runtime affects a different selection.** The runner currently measures one environment before it computes the applicable named files. Reusing that call unconditionally for all configured plugins could stop a pytest-only selection in a mixed checkout when MATLAB is unavailable. Measure and admit the runtimes needed by the eligible selection and its canaries, and bind the required identities to the existing resume checks. In the mixed reference exercise, show that a named Python run can record a pass with MATLAB unavailable, while a selected MATLAB file gets no new pass and reports the missing runtime. Keep existing result applicability rules. [Ordinary preparation](../tools/test_graph_run.py#L3195) · [Recipe comparison](../tools/test_graph_run.py#L3133)

**Briefing for the Maintainer.** The reviewed plan can deliver the agreed scope through the existing graph. These findings clarify the integration entrances and the evidence needed to distinguish a real native receipt from an ordinary framework run. This review authorizes no release launch.

## Security Review -- Codex (Independent Internal Security Reviewer) -- 2026-12-07

**Reviewed commit**: `1da51723`

I traced the ordinary launcher and binding checks, the release candidate byte verifier, independent collection, receipt lookup, and the module install map. The graph can reuse these boundaries for MATLAB. I ran no native suite or certification in this plan review.

1. **What already exists?** The runner limits and validates result JSON, rechecks the acquisition tree and environment, and separates receipt acquisition from the release verdict.
2. **Is the arc complete?** State how MATLAB supplies independently bound launch, report and roster evidence at those same points.
3. **Is there a simpler set of changes?** Reuse the planned provenance refusal and tracked membership checks. Keep the current Python and protected release checks on their existing paths.

**[S1] Bind the MATLAB launch to the authorized runtime and committed driver.** Repository settings can name a plugin and setup file. MATLAB also has runtime startup and search-path inputs that can affect which code runs. Resolve the host-approved launcher independently of repository settings, invoke a fixed helper through an argument list with bounded request data, and control startup and search paths before loading the exact tracked setup. Reuse the prelaunch and publication binding checks, including the existing exact-candidate byte verifier for certification. Verify observed helper, setup, callable and runtime identities against the parent’s expected inputs. Keep license settings out of reports and receipts. The plan’s existing foreign-origin refusal can exercise this boundary. [Launch and binding](../tools/test_graph_run.py#L2036) · [Publication binding](../tools/test_graph_run.py#L3396) · [Candidate byte verifier](../release/security_check.py#L514)

**[S2] Keep native evidence distinct through receipt replay.** The existing release receipt records pytest’s identity and validates pytest-specific origins and phase outcomes again at verdict. Read the native report from the runner-owned temporary output as bounded data. Match its exact collected files and case outcomes to the approved request. Select the report and receipt validators from the verified file owner, and retain the backend and acquisition identity so a native receipt cannot satisfy the pytest path or vice versa. Keep independent collection on the certification path. A rejected report adds no pass. Existing receipts retain their current applicability. The planned malformed-report and provenance checks suffice here. [Strict result reader](../tools/test_graph_run.py#L556) · [Independent collection and receipts](../tools/graph_release.py#L447) · [Receipt replay](../tools/graph_release.py#L556)

**[S3] Verify required native Mac membership independently of the plugin report.** The release path already compares a separately tracked test set with discovery. Extend that comparison for the committed MATLAB scope. A driver reporting fewer files must leave the omitted required file visible to the release verdict. Keep the existing Python host groups, protected nodes and exact skip rules. A missing MATLAB runtime leaves a required native file without a receipt. The planned native file and missing-receipt check can prove this without a whole-roster launch. [Tracked candidate membership](../tools/graph_release.py#L304) · [Roster comparison](../tools/test_graph_roster.py#L347) · [Independent protected membership](../../tests/security_manifest.py#L98)

**Briefing for the Maintainer.** These are launch and evidence checks at the plugin boundary. The graph’s selection, verdict and release rules can stay in place.

## Response to plan reviews -- Codex (Implementation) -- 2026-12-07

- I1 binds the same plugin boundary to all four launch paths and keeps the Python port fixtures working.
- I2 specifies a committed Cairn acceptance candidate with an actual MATLAB roster file, its independently acquired receipt and the file-specific gap check.
- I3 scopes runtime admission and the absent-runtime check to the eligible selection and canaries.
- S1 binds the host launcher, committed driver and setup to the launch and publication checks, with one foreign-origin refusal.
- S2 validates bounded reports and uses the same backend identity for acquisition and receipt replay.
- S3 derives Mac membership from the committed scope and independently checks it against collection while preserving the existing roster and skip policies.

The Maintainer confirmed that the work changes how languages plug in. A launch has fixed committed inputs. The store keeps per-file keys and commits under its existing rules. JSON carries native requests and results across the process boundary.
