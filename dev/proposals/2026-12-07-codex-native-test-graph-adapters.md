# Add native language adapters to the promise graph

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-07
**Rules that apply**: [testing](../rules/testing.md), [protected surfaces](../rules/protected-surfaces.md) and [certifying runs](../rules/certifying-runs.md)

## Decision summary

Give Cairn one promise graph that can run tests in their native frameworks, starting with MATLAB. Keep test selection and saved-result rules in Cairn. An adapter supplies the rules for finding and running a language’s tests and translates their results for the graph.

## Context

The selector reads Python source and tests with Python’s syntax tree. It can also read promise declarations in documents. The runner checks pytest’s collection and results before recording a pass for a file. MATLAB needs both halves. The independent groundwater project already uses file-level `% Promises:` and `% Guards:` comments, including precise paths to case data and shared test helpers. The LHM design note also identifies a real ambiguity: two `unit_conversions.m` files can be found under different MATLAB path orders. [Selector](../tools/test_graph.py) · [Runner](../tools/test_graph_run.py) · [Groundwater evidence](../plans/archive/2026-12-07-python-matlab-reference-model.md#implementation-evidence) · [LHM design note](../strategy/2026-12-07-codex-matlab-promise-graph.md)

On the Mac, MATLAB R2026a Update 2 discovered exactly one case, `testPublic/testDemoTablesAndPlot`, when given that file’s absolute path from the standalone groundwater checkout. This was a discovery probe. The earlier run passed all 11 native MATLAB cases. The adapter, mixed-language graph and LHM trial are still to be built or exercised.

## Proposal

**The graph owns the decision.** `select`, `run --files` and `status` continue to use repository-relative test file paths. The project opts in by naming a built-in adapter and its test scope within the configured roots. Each test file has one owner, including in a mixed repository. The graph validates paths, counts all selected files across runners before launching any of them, and checks the input snapshot before admitting results. It keeps the existing store, locking and merge behavior. Python continues through its existing pytest path, with the smallest change needed to dispatch a mixed selection. Python-only projects keep their configuration, dependencies and applicable saved results.

**An adapter supplies two parts.** A reader identifies candidate files and reads declarations from the graph’s tracked inputs without starting the language runtime. An executor takes selected files, invokes their native framework and returns the collected case identities and outcomes for each file. A case identity belongs to its file, including for parameterized cases. The graph matches the exact, nonempty collection against the results and checks the runtime and input identity before admitting a pass. An assertion failure is a failure. Empty collection, incomplete execution, an unavailable runtime, missing or duplicate results, or unusable inputs leave the affected file without an applicable pass from that run. An earlier pass cannot mask an unsuccessful attempt for the same inputs. A file with independently verified complete evidence can still be recorded when another file fails.

**Use the same declared links for selection and staleness.** For MATLAB, read the existing comment headers at file scope. Guards resolve exact paths to promise owners and tracked inputs such as JSON cases, setup files and test helpers. A single resolved set of links feeds `select`, coverage and saved-result keys. A file-body edit reaches its own guards. A promise edit also reaches tests of explicitly declared direct callers, one level. A caller whose test actually consumes the changed implementation can declare it as an input. Missing, ambiguous and unreadable declarations or targets are visible and prevent reuse for affected files. For example, editing the groundwater series case should make its steady test stale while the unrelated public demo test stays green. A Python test and a MATLAB test can guard the same owner.

**Let MATLAB supply the native evidence.** Collect each selected file with `testsuite`, then run those case objects and match their `TestResult` identities and completion flags. Load a fixed tracked project setup entry from the checkout. Bind declared MATLAB names that require path lookup to the expected tracked file after setup. Include setup, declared dependency paths, the adapter and the measured MATLAB runtime and host in reuse checks for MATLAB results. If the runtime can’t be identified or a same-named function resolves elsewhere, report the affected evidence as unverified. Keep `select` and `status` free of native test execution. Use a fixed adapter entry with data for paths and results. Repository config selects a built-in adapter and tracked inputs. It does not supply shell commands or an importable plug-in. [MATLAB `testsuite`](https://www.mathworks.com/help/matlab/ref/testsuite.html) · [MATLAB `TestResult`](https://www.mathworks.com/help/matlab/ref/matlab.unittest.testresult-class.html)

`dev/tools/test_graph_matlab.py` reads the MATLAB declarations, starts the runtime and translates the report. `dev/tools/test_graph_matlab_runner.m` owns MATLAB path setup, collection and execution.

Proposed paths:
- `dev/tools/test_graph_matlab.py`
- `dev/tools/test_graph_matlab_runner.m`
- `templates/modules/default-on/test_graph_matlab.py`
- `templates/modules/default-on/test_graph_matlab_runner.m`

## Rationale and alternatives

One graph lets a promise have guards in several languages and keeps selection, reuse and approval rules in one place. The two adapter responsibilities also suit languages whose native framework groups cases differently. The next language should be able to add its own file rules, runtime identity and executor without changing how the graph decides whether a result is current. Keep the interface internal until a second native adapter shows where it needs to vary.

Separate graphs would leave each group responsible for reconstructing which promises have current evidence. A pytest wrapper could run a MATLAB suite sooner, but per-file results would require maintaining parallel test identities and dependency declarations. General command plug-ins would add a public execution interface before two native adapters have shown what is common.

## Documentation and install scope

Update the test-graph module guide and its shipped copy, including the opt-in, supported commands and an example of a narrow guard. Map the two shipped copies, `templates/modules/default-on/test_graph_matlab.py` and `templates/modules/default-on/test_graph_matlab_runner.m`, through the existing module install map. Verify both through normal install and upgrade. The map change calls for Security Review at plan stage. Keep the groundwater model and Cairn's tests out of the adopter install. This proposal covers ordinary graph use. Cairn’s release certification continues to use its existing runners and evidence rules. Governing doctrine and other language ports are outside this delivery.

## Evidence required for delivery

1. **Reference run.** In the independent MATLAB groundwater repository, use the installed graph to record the steady and public test files. Change and revert one committed tracked case and show the matching `select` and `status` results. Show one committed helper edit and one declared direct-caller example that distinguishes body edits from promise edits. Match expected named native cases to complete results. Use one temporary failing case and an incomplete or empty result to show that either blocks green for that file.
2. **Adopter trial.** In an authorized LHM checkout on a licensed host, run its existing latent-heat test through the normal installed module. Verify the expected model and conversion paths after setup. Put the competing `unit_conversions.m` first in a disposable trial and establish that the affected pass cannot be reused. Record the actual host, runtime and committed revision. A successful groundwater run alone leaves the LHM trial open.
3. **Shared behavior.** Exercise one bounded selection containing Python and MATLAB guards for the same promise. Check both file results, one runner’s failure or absence, a changed runtime identity and one combined run-limit refusal. Confirm an existing Python-only saved pass is applicable under the new reader. Add permanent tests only for graph promises the existing suite cannot show. Keep the model runs in their independent repositories and keep Cairn’s own graph-contract checks runnable without MATLAB.

## Signals the change is wrong

The design needs revision if another adapter would have to change result storage or file limits, if a missing or shadowed input can leave a false green, or if LHM must mirror its native tests with Python wrappers. Use the first MATLAB runs to check whether the small declarations cover the real dependencies before proposing inference.

## Review -- Codex (Independent Internal Proposal Reviewer) -- 2026-12-07

**Tier**: usual

One graph is the strongest part of this design. Teams can guard a shared promise from several languages and keep one rule for reusing a result. I traced ordinary file selection, status and saved-result merging, and read the MATLAB reference tests and LHM design note. I reviewed the reported MATLAB discovery result without running either native framework or the LHM trial.

**Foundations**

1. **Should this happen as framed?** Yes, with an explicit first command surface and adapter-scoped evidence.
2. **How does it fit the project?** Reuse the graph’s input keys, named-file validation and result store. Keep collection and execution in the native framework.
3. **Best alternative.** Keep the standalone native runs if reliable per-file attribution would require maintaining a second suite or reworking certification.
4. **What would show it wrong?** A second framework needs a new store policy, or an unverified native result appears current.

**[R1] Name the supported run modes and keep a native-only run independent of pytest.** The runner currently has paths for ordinary selection, full runs, preview, resume, canaries and certification. Define what the first native release does for each mode that can encounter native files. An unsupported mode must give a clear result before launch, so a mixed command cannot silently report success after dropping native files. A MATLAB-only named run must work without pytest or Python canaries. Preserve existing Python-only behavior and count the entire eligible mixed launch before dispatch. [Runner commands](../tools/test_graph_run.py#L4347) · [Named-file admission](../tools/test_graph_run.py#L2901)

**[R2] Say how a saved native pass stays applicable.** Status currently matches each saved record to keys computed from the current tree. Define how it can also verify the adapter and runtime when no native tests are running. State what evidence is observable at status time and report unverified when it cannot be checked. Scope that evidence to the adapter’s files so a MATLAB environment change cannot hide or invalidate an otherwise current Python result. Give a failed or incomplete attempt at the same verified inputs a truthful non-green outcome. If an attempt cannot establish its input or runtime identity, preserve the older record as historical evidence and withhold green where applicability is unknown. In the existing shared-behavior probe, start from a saved pass, then exercise the changed-runtime and incomplete-run cases. [Current status rule](../tools/test_graph_run.py#L1450) · [Result merge](../tools/test_graph_run.py#L838)

**[R3] Walk the adapter boundary through one different framework shape.** A future runner may build a package once and return one combined report. Describe how it associates collected cases and outcomes with the requested tracked files, and what happens when its report identifies only the package. This can be a short design example. It should use the same graph admission rules and keep framework-specific code behind the adapter. [Current file-based result key](../tools/test_graph.py#L2874)

**[R4] Include the small adopter changes the LHM trial needs.** The design note says LHM’s current `run_all.m` sets paths and runs the whole folder, and the latent-heat function has no marked promise. Name a tracked setup-only entry that both run paths can use, and include the narrow model promise and test guard declarations in the authorized trial. Use the existing scientific assertions. Check the conversion binding where the test calls the model so the negative trial uses the relevant path order. [LHM design note](../strategy/2026-12-07-codex-matlab-promise-graph.md#what-i-checked) · [Reference setup-only entry](../../reference-model/matlab/setup_groundwater.m)

**Briefing for the Maintainer.** The adapter gives native runs shared selection and saved results. The existing standalone runs keep their scientific evidence either way. The decision is whether to take on the adapter and the LHM setup needed for evidence from both repositories. A grouped-report example can test the boundary now while the first release implements only MATLAB.
