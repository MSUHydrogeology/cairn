# Plan: Connect pytest and MATLAB to the existing promise graph

**Source proposal**: dev/proposals/archive/2026-12-07-codex-native-test-graph-adapters.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-07
**Rules that apply**: [testing](../../rules/testing.md), [protected surfaces](../../rules/protected-surfaces.md) and [certifying runs](../../rules/certifying-runs.md)

## Build summary

Give pytest and MATLAB one plugin boundary and prove parity on the Mac through the existing graph and the two direct translations of the groundwater model.

## What exists

The selector already owns tracked input reads, dependency selection and result keys. The runner already owns paths, run approval, private checkouts, canary admission, resume and per-file result merging. Its launch, report and independent certification collection currently recognize pytest. The installer can add verbatim files to the existing module during upgrade. The standalone groundwater repositories passed 19 Python and 11 MATLAB cases, and the Python graph showed case-specific invalidation. MATLAB R2026a Update 2 also collected a requested file directly. No MATLAB graph evidence exists yet. [Selector](../../tools/test_graph.py#L2279) · [Runner](../../tools/test_graph_run.py#L3195) · [Release reader](../../tools/graph_release.py) · [Prior reference evidence](2026-12-07-python-matlab-reference-model.md#implementation-evidence)

## The work

1. **Discovery and declarations.** Add one bundled registry and internal contract joining repository-relative test and source paths, promise and input links, runtime identity, collection and completed results. Python keeps its current syntax readers behind the pytest entry. MATLAB reads file-level `% Promises:`, `% Guards:` and `% Calls:` from tracked text. Use exact paths and the existing one-level direct caller rule. Resolve the same links for selection, coverage, lookup, replay and result keys. Extend configuration and `init` for native-only roots and disjoint test scopes in mixed projects. Keep existing Python-only configurations and keys applicable.
2. **Native execution.** Demultiplex the already validated selection by plugin. Keep the existing combined file count, approval, private checkout, resume, preview, retry, seeded spot checks and evidence admission. Wrap the present pytest launcher and reporting path. The MATLAB bridge invokes a fixed native helper in the private checkout, reads a tracked setup entry, verifies declared MATLAB file binding and collects each selected file with `testsuite`. Compare the exact native case inventory and results. Match the build observed at launch with the local runtime identity used for canary admission. Route `-n` to pytest; MATLAB batches may run serially. Named adapter canaries use the present admission rules. A refused attempt produces no new pass and preserves earlier records under the current applicability rule.
3. **Certification and installation.** Feed native tracked file membership and normalized collection facts to the existing independent release reader. Bind the driver to the exact committed candidate, verify eligibility and identity on the host, and admit only complete per-file receipts to the current release projection. Keep Cairn-only release commands and required security groups at their current boundary. Put the registry and MATLAB driver twins in the existing `test-graph` install map and document opt-in activation in both module guides. Preserve installer ownership and byte-for-byte copies. Project settings are bounded data naming registered plugins, scopes and tracked inputs. They supply no arbitrary launcher. Keep all project tests outside the adopter install.
4. **Reusable reference framework.** Use one unshipped driver to export each committed reference translation and its shared cases, install the graph from the named Cairn candidate, initialize independent temporary Git checkouts and invoke the public graph. Keep language-specific setup, runtime and test selections in each translation’s fixture or small configuration. A later direct translation can add those inputs without duplicating the verification code. Use two unrelated guarded files, change and revert one committed case and check selection, stale/current state and restored applicability. Add only reference behaviors needed to exercise a plugin promise. A Mac release guard invokes this framework on both translations. Keep the runtime-free malformed-result guard with the existing graph tests.

### Plugin boundary and execution paths

Reuse the ordinary launch, certification execution, independent collection and release spot check entrances. One graph selection feeds all four paths. Only the plugins needed for eligible files and canaries participate in runtime admission. Bind the relevant runtime identities to the current resume checks. Update graph-port fixtures that copy named tool files.

Use a fixed per-invocation request and response at the native subprocess boundary. Exchange bounded JSON for the committed acquisition, requested paths and mode, case identities and outcomes. Reuse pytest’s existing reporter behind its plugin. Git retains the committed tree. The graph retains the tested commit and applicable input key per file. Existing status projection, record retention and receipt rules apply.

Resolve the MATLAB launcher from host settings outside the checkout. Start the fixed committed driver with a bounded request, controlled startup and search paths, and an exact tracked setup entry. Verify helper, setup, callable and observed runtime identity against the parent’s inputs, including before publication. Keep license settings out of reports. Validate the report in runner-owned scratch space against the approved batch. The verified file owner selects report and receipt validators, including during replay. Use one foreign-origin refusal and the malformed-report guard to exercise those boundaries.

Use `dev/tools/test_graph_plugins.py` and `templates/modules/default-on/test_graph_plugins.py` for the same registry and shared contract. Keep `dev/tools/test_graph_matlab.py` and `templates/modules/default-on/test_graph_matlab.py` identical, as well as `dev/tools/test_graph_matlab_runner.m` and `templates/modules/default-on/test_graph_matlab_runner.m`. `tests/verify_reference_graph.py` serves the permanent Mac guard in `tests/test_reference_model_graph.py`. Put the MATLAB export settings in `reference-model/matlab/pyproject.toml`, alongside the existing Python graph settings in that translation.

## Scope check

Follow the [accepted Decision](../../proposals/archive/2026-12-07-codex-native-test-graph-adapters.md#decision----maintainer----2026-12-07). Deliver full command and certification parity through integration with the existing graph, with Mac-only multi-language evidence and a reusable verification framework for direct reference translations. The LHM trial in the earlier proposal body was superseded. Keep adopter upgrades confined to the normal install map. This plan changes no doctrine, verdict rules, release triggers, project science, or other languages. It neither schedules a release nor approves a whole-graph launch.

## Shown working

- Run the focused existing Python graph port promises affected by the wiring. Demonstrate a pre-existing Python pass through the new reader. In a bounded mixed workspace, exercise the public commands and their existing branches through both plugins. Reuse existing tests for unchanged graph policy. Show the combined run-limit refusal and report absent runtime or rejected evidence without inventing a verdict.
- Run the permanent verifier from an authorized Mac candidate. Record pinned source, runtime, setup and file counts for both translations. Open the same committed reference inputs on the launch side and refuse a missing tracked or shadowed input. Show malformed collection, missing, duplicate and incomplete results yield no admitted pass. Use one deliberately invalid driver or runtime report to show the independent provenance check refuses it.
- Register the native verification guard in the existing Mac roster. For receipt evidence, make a temporary clean committed Cairn acceptance candidate with the direct MATLAB translation and demo inputs under a distinct tracked scope and its `testPublic.m` in the independent Mac roster. Derive membership from the tracked configuration before collection. Run `--collect-roster --files` and `--certification --files` for the named file and its required canary within the existing approval rule. Confirm the exact native receipt and the file-specific gap when omitted, including when collection omits the file. Leave the existing Python host groups, protected nodes, other checks and accepted skip policy in force. The release cut uses its own candidate and approvals.
- In the mixed checkout with MATLAB unavailable, record a named Python pass and show the selected MATLAB file cannot supply a new pass. Start from a valid result when checking rejected evidence and verify existing applicable receipts still project through the current rules.
- Check fresh install and upgrade under the current map, with a Python-only configuration and a native opt-in. Check shipped-byte parity, the marker and membership guards, and exclusion of the reference model and tests from adopter packages. Use the claim, link, snippet and neutrality gates and the committed affected coverage comparison.

## Plan review -- Codex (Independent Internal Plan Reviewer) -- 2026-12-07

The plan follows the accepted Decision. It uses the two direct groundwater translations on the Mac, leaves LHM to its adopter upgrade, and keeps ordinary graph decisions in the shared graph. I compared the plan with the Decision and traced the current launcher, certification roster, module-internal upgrade and groundwater guard paths. As a positive reference control, the MATLAB steady file names the series case and the public test names the demo case. I read the recorded runtime evidence. I ran neither native tests nor certification in this review. [Steady test](../../../reference-model/matlab/tests/testSteady.m) · [Public test](../../../reference-model/matlab/tests/testPublic.m)

**Foundations**

1. **What already exists?** The project already has named and whole-scope preparation, private checkouts, independent release collection, a common receipt verdict and an upgrade path for added files of an adopted module.
2. **Is the arc complete?** Once the plan names the launch entrances, native acceptance layout and runtime scope below, it covers ordinary use through release evidence and the repeatable reference verifier.
3. **Is there a simpler set of changes?** Keep one combined selection and one read of the graph. Dispatch requests only after scope is settled, then feed verified file outcomes to the existing admission and projection. Use the already guarded series and demo inputs for the positive and unaffected reference results.

**[I1] Name the shared boundary’s existing call sites.** Ordinary execution, certificate execution, independent collection and the release spot check each call `start_pytest` today. The work says to demultiplex the selection and feed normalized facts to the release reader, leaving it unclear whether the two collection and spot paths will also dispatch. Name all four existing entrances and keep their current approvals, collect-only behavior and spot-check semantics. Update the existing graph-port fixtures that copy explicit tool lists when they need the registry. Their Python command guards can show that the old path still works. [Ordinary launch](../../tools/test_graph_run.py#L3931) · [Certification execution](../../tools/test_graph_run.py#L2660) · [Independent collection](../../tools/test_graph_run.py#L2431) · [Release spot check](../../tools/test_graph_run.py#L4263) · [Graph-port fixture](../../../tests/test_test_graph_port.py#L99)

**[I2] Name where the native release receipt comes from.** The translated projects’ ordinary exports do not have Cairn’s release readers. The existing candidate roster admits tracked Python tests under `tests/`. A permanent Mac guard can exercise both translations and still leave the independent release reader seeing only a Python guard. Specify a clean Cairn acceptance checkout whose committed configuration and roster include an actual tracked groundwater MATLAB test and its inputs. Name the real independent collection and named certification entry points. Demonstrate that the native file is present in the Mac roster, earns a receipt and has a file-specific certification gap when that receipt is absent. This targeted evidence can coexist with unrelated gaps in the acceptance checkout. Keep any whole-roster launch under its existing authorization. [Candidate roster](../../tools/graph_release.py#L304) · [Tracked test eligibility](../../tools/graph_release.py#L52) · [Named certification and initial approval](../../tools/test_graph_run.py#L2503) · [Ordinary reference export boundary](../../../reference-model/README.md#prepare-a-run-repository)

**[I3] Pin how an unavailable runtime affects a different selection.** The runner currently measures one environment before it computes the applicable named files. Reusing that call unconditionally for all configured plugins could stop a pytest-only selection in a mixed checkout when MATLAB is unavailable. Measure and admit the runtimes needed by the eligible selection and its canaries, and bind the required identities to the existing resume checks. In the mixed reference exercise, show that a named Python run can record a pass with MATLAB unavailable, while a selected MATLAB file gets no new pass and reports the missing runtime. Keep existing result applicability rules. [Ordinary preparation](../../tools/test_graph_run.py#L3195) · [Recipe comparison](../../tools/test_graph_run.py#L3133)

**Briefing for the Maintainer.** The reviewed plan can deliver the agreed scope through the existing graph. These findings clarify the integration entrances and the evidence needed to distinguish a real native receipt from an ordinary framework run. This review authorizes no release launch.

## Security Review -- Codex (Independent Internal Security Reviewer) -- 2026-12-07

**Reviewed commit**: `1da51723`

I traced the ordinary launcher and binding checks, the release candidate byte verifier, independent collection, receipt lookup, and the module install map. The graph can reuse these boundaries for MATLAB. I ran no native suite or certification in this plan review.

1. **What already exists?** The runner limits and validates result JSON, rechecks the acquisition tree and environment, and separates receipt acquisition from the release verdict.
2. **Is the arc complete?** State how MATLAB supplies independently bound launch, report and roster evidence at those same points.
3. **Is there a simpler set of changes?** Reuse the planned provenance refusal and tracked membership checks. Keep the current Python and protected release checks on their existing paths.

**[S1] Bind the MATLAB launch to the authorized runtime and committed driver.** Repository settings can name a plugin and setup file. MATLAB also has runtime startup and search-path inputs that can affect which code runs. Resolve the host-approved launcher independently of repository settings, invoke a fixed helper through an argument list with bounded request data, and control startup and search paths before loading the exact tracked setup. Reuse the prelaunch and publication binding checks, including the existing exact-candidate byte verifier for certification. Verify observed helper, setup, callable and runtime identities against the parent’s expected inputs. Keep license settings out of reports and receipts. The plan’s existing foreign-origin refusal can exercise this boundary. [Launch and binding](../../tools/test_graph_run.py#L2036) · [Publication binding](../../tools/test_graph_run.py#L3396) · [Candidate byte verifier](../../release/security_check.py#L514)

**[S2] Keep native evidence distinct through receipt replay.** The existing release receipt records pytest’s identity and validates pytest-specific origins and phase outcomes again at verdict. Read the native report from the runner-owned temporary output as bounded data. Match its exact collected files and case outcomes to the approved request. Select the report and receipt validators from the verified file owner, and retain the backend and acquisition identity so a native receipt cannot satisfy the pytest path or vice versa. Keep independent collection on the certification path. A rejected report adds no pass. Existing receipts retain their current applicability. The planned malformed-report and provenance checks suffice here. [Strict result reader](../../tools/test_graph_run.py#L556) · [Independent collection and receipts](../../tools/graph_release.py#L447) · [Receipt replay](../../tools/graph_release.py#L556)

**[S3] Verify required native Mac membership independently of the plugin report.** The release path already compares a separately tracked test set with discovery. Extend that comparison for the committed MATLAB scope. A driver reporting fewer files must leave the omitted required file visible to the release verdict. Keep the existing Python host groups, protected nodes and exact skip rules. A missing MATLAB runtime leaves a required native file without a receipt. The planned native file and missing-receipt check can prove this without a whole-roster launch. [Tracked candidate membership](../../tools/graph_release.py#L304) · [Roster comparison](../../tools/test_graph_roster.py#L347) · [Independent protected membership](../../../tests/security_manifest.py#L98)

**Briefing for the Maintainer.** These are launch and evidence checks at the plugin boundary. The graph’s selection, verdict and release rules can stay in place.

## Response to plan reviews -- Codex (Implementation) -- 2026-12-07

- I1 binds the same plugin boundary to all four launch paths and keeps the Python port fixtures working.
- I2 specifies a committed Cairn acceptance candidate with an actual MATLAB roster file, its independently acquired receipt and the file-specific gap check.
- I3 scopes runtime admission and the absent-runtime check to the eligible selection and canaries.
- S1 binds the host launcher, committed driver and setup to the launch and publication checks, with one foreign-origin refusal.
- S2 validates bounded reports and uses the same backend identity for acquisition and receipt replay.
- S3 derives Mac membership from the committed scope and independently checks it against collection while preserving the existing roster and skip policies.

The Maintainer confirmed that the work changes how languages plug in. A launch has fixed committed inputs. The store keeps per-file keys and commits under its existing rules. JSON carries native requests and results across the process boundary.

## Implementation evidence

The selector and registry landed in `9d7118cc`, the four runner entrances in `6d3e3326`, the MATLAB bridge in `3bcc4c66` and the independent receipts, install map and reference verifier in `9b016976`. The runner corrections in `9b340b81` scope live pytest evidence and marked and fallback canaries to their owner, and withhold results at the existing unresolved-input boundary.

- On the Mac at Python 3.13.13 and MATLAB R2026a Update 2, build `26.1.0.3251617`, independent native collection matched seven cases across the public and steady files. All seven passed. The bridge refused a deliberately shadowed solver in a committed fixture. MATLAB startup required the normal host context because the tool sandbox caused a Qt startup failure.
- In clean exports, the installed graph verified three Python files and two MATLAB files, including the changed-case selection, unrelated saved pass and reuse after revert. The first MATLAB verifier run found a conservative fallback for an undeclared benchmark root. Adding its existing tracked implementation root in `03ddd872` restored the expected narrow selection. The permanent Mac guard passed through both installed plugins on the corrected implementation. Both translations use their original scientific tests.
- A separate mixed checkout recorded Python canary and series results with MATLAB unavailable. A named MATLAB request reported the missing runtime and supplied no result. With the licensed runtime, a three-file mixed run recorded both plugin results and retained the two earlier Python passes. Existing focused Python selection, approval, environment, crash/live, empty-canary and release receipt checks passed. Runtime-free malformed-report cases and the tracked security marker also passed.
- The agreed MATLAB run repository recorded two passing files at `0af079a`, exported from Cairn `9b340b81`. The other three native graph files were outside that named run. Its public and steady tests finished with zero failures or skips.
- The clean Mac acceptance candidate `193b1b57` included the tracked native public test in its independent Mac roster. The Linux roster excluded it. Named independent collection found one case and named certification recorded one eligible MATLAB receipt. The release verdict retained that one passing case and reported the other 130 required files as gaps. The missing-receipt control reported the expected file-specific gap. This evidence does not certify the whole release.
- Fresh installation and a simulated pre-plugin upgrade copied the three runner files byte-for-byte. Both shipped docs and the tool twins match. The reference sources and Cairn tests remain outside the adopter install. Claim, link, snippet, neutrality and roster checks passed.

## Code review -- Codex (Independent Internal Code Reviewer) -- 2026-12-07

Reviewed the implementation through `49516f75`, including the three runner corrections in `9b340b81`. I traced the ordinary preview and launch, native collection, receipt publication and release replay. I used focused runner probes and a disposable Git repository to check input admission. The implementation record gives the Mac, MATLAB and installation runs.

1. **What already exists?** Launch partitions share the graph's file eligibility, admission, keys and result store. Certification uses the existing independent collection and per-file receipt projection. [Ordinary execution](../../tools/test_graph_run.py#L4051) · [Receipt replay](../../tools/graph_release.py#L678)
2. **Is the arc complete?** The installed Python and MATLAB reference translations both exercised changed-case selection and pass reuse after revert. The permanent Mac guard passed, and independent collection and replay on a committed Mac candidate retained the single named MATLAB receipt. The missing-receipt control identified its file. The remaining 130 required files in that candidate were outside the named exercise. [Mac guard](../../../tests/test_reference_model_graph.py#L22) · [Implementation evidence](#implementation-evidence)
3. **Is there a simpler set of changes?** The corrections apply at the existing publication and canary boundaries. The native input check uses the existing key comparison, which already treats unresolved inputs as inapplicable. [Key comparison](../../tools/test_graph.py#L3111) · [Publication](../../tools/test_graph_run.py#L3704)

- **Live progress scope.** The first mixed dispatcher passed the entire batch to pytest's live publication callback. The corrected callback receives the exact pytest partition. The existing crash and live-publication checks passed on that revision. [Ordinary execution](../../tools/test_graph_run.py#L4051)
- **Canary ownership.** A native general canary could suppress the pytest general fallback after empty marked collection. Marked candidate lookup and the host-roster fallback could also pick a native file. My focused probes confirmed that the corrected lookup and fallback select pytest files and that the native general batch leaves the pytest fallback eligible. [Canary planning](../../tools/test_graph_run.py#L1825) · [Host fallback](../../tools/test_graph_run.py#L3345)
- **Unverified native inputs.** A disposable repository with a tracked guard outside the graph's read roots produced an unresolved native key. The earlier graph status already treated it as inapplicable. The corrected ordinary publication withholds a pass and certification refuses the unresolved file before collection. My focused probe confirmed that the new classifier identifies the native file and leaves the Python path to the existing checks. [Input classification](../../tools/test_graph_run.py#L2587)

**Briefing for the Maintainer.** All three findings were addressed in `9b340b81`. The named Mac candidate demonstrates native collection, recording and receipt replay. A release cut requires its own complete evidence.

## Implementation closeout

Independent code review `a86cde201` closed the three launch and admission findings. The seeded release spot-check path was exercised in the same scratch candidate with its roster limited to the one certified MATLAB file for the probe. It collected and passed that case and left the saved graph byte-identical. The final coverage comparison reported no new blocking findings after `f71a59bb` and `d6959f2d` put the verifier and MATLAB report guards on tracked promise owners. The verifier moved byte-for-byte into the unshipped tests tree.

The installed plugins and native receipt behavior are ready for release preparation. Whole-candidate certification remains a separate operation under the existing rules. The two v0.10.1 proposals on analysis reuse and store compaction have separate reviews and decisions.

## Plan costs

The worktree had no Meter binding at archive. Backfilled from this repository's verified main-checkout Meter evidence through archive commit `06c4c2d51`. Meter reported partial coverage. Test time and agent turnaround are unknown.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| open-plan | gpt-6.2-sol | high | 23 | 1384634 | unknown | unknown |
| resolve-plan-reviews | gpt-6.2-sol | high | 7 | 485179 | unknown | unknown |
| implement-parity | gpt-6.2-sol | high | 12 | 788537 | unknown | unknown |
| release-and-reference | gpt-6.2-sol | high | 57 | 4654063.2 | unknown | unknown |
| verify-reference | gpt-6.2-sol | high | 44 | 3839760.4 | unknown | unknown |
| verify-and-document | gpt-6.2-sol | high | 4 | 369697.6 | unknown | unknown |
| code-review-handoff | gpt-6.2-sol | high | 16 | 1417189.6 | unknown | unknown |
| resolve-coverage | gpt-6.2-sol | high | 12 | 1095084.2 | unknown | unknown |
| declare-bridge-guard | gpt-6.2-sol | high | 8 | 766912.4 | unknown | unknown |
| closeout | gpt-6.2-sol | high | 3 | 285707.4 | unknown | unknown |
| archive | gpt-6.2-sol | high | 4 | 391471.8 | unknown | unknown |

Commits: 11 before the archive commit (changed the plan or name it).
