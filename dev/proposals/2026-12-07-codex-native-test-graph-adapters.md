# Add native language adapters to the promise graph

**Author**: Codex (Strategy)
**Status**: awaiting-decision
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-07
**Rules that apply**: [testing](../rules/testing.md), [protected surfaces](../rules/protected-surfaces.md) and [certifying runs](../rules/certifying-runs.md)

## Decision summary

Give Cairn one promise graph that can run named tests in their native frameworks, starting with MATLAB in v0.10.1. Keep test selection and saved-result rules in Cairn. An adapter finds test files, reads their declared links and translates the native framework’s evidence for the graph.

## Context

The selector reads Python source and tests with Python’s syntax tree. It can also read promise declarations in documents. The runner checks pytest’s collection and results before recording a pass for a file. MATLAB needs both halves. The independent groundwater project already uses file-level `% Promises:` and `% Guards:` comments, including precise paths to case data and shared test helpers. The LHM design note also identifies a path-order ambiguity between two `unit_conversions.m` files. [v0.10.1 step 2](../PLANNING.md#v0101) · [Selector](../tools/test_graph.py) · [Runner](../tools/test_graph_run.py) · [Groundwater evidence](../plans/archive/2026-12-07-python-matlab-reference-model.md#implementation-evidence) · [LHM design note](../strategy/2026-12-07-codex-matlab-promise-graph.md)

On the Mac, MATLAB R2026a Update 2 discovered exactly one case, `testPublic/testDemoTablesAndPlot`, when given that file’s absolute path from the standalone groundwater checkout. This was a discovery probe. The earlier run passed all 11 native MATLAB cases. The adapter, mixed-language graph and LHM trial are still to be built or exercised.

## Proposal

**The graph owns the decision.** `select`, `run --files` and `status` continue to use repository-relative test file paths. The project opts in by naming a built-in adapter and its test scope within the configured roots. Each test file has one owner, including in a mixed repository. The graph validates paths, counts all selected files across runners before launching any of them, and checks the input snapshot before admitting results. It keeps the existing store, locking and merge behavior. Python continues through its existing pytest path, with the smallest change needed to dispatch a mixed selection. Python-only projects keep their configuration, dependencies and applicable saved results.

**Start with named runs.** Support native and mixed `run --files` and a read-only preview of those named files. A MATLAB-only run needs Cairn’s Python interpreter and MATLAB. It uses no pytest, Python test folder or pytest canary. A mixed run applies Python’s existing environment checks to the Python selection and includes any Python canaries in the combined file count. Project-wide `run`, `--full`, `--retry`, `--spot`, `--resume`, release roster and certification refuse a configured native scope at this stage. Reject unsupported options on a native dispatch before launching either runner. Python-specific options such as `-n` apply to selections containing only Python. Keep one documented configuration example that runs the standalone MATLAB project through the standard commands.

**An adapter supplies two parts.** A reader identifies candidate files and reads declarations from the graph’s tracked inputs without starting the language runtime. An executor takes selected files, invokes their native framework and returns the expected case identities and observed outcomes for each file. A case identity belongs to its file, including for parameterized cases. The graph matches the exact, nonempty inventory against the results and checks the runtime and input identity before admitting a pass. A file with independently verified complete evidence can still be recorded when another file fails.

**Status reports applicability per adapter.** Measure the runtime using the locally resolved launcher and checked installation metadata, and compare it with the build reported by the native process when recording evidence. For example, the Mac MATLAB bundle’s `VersionInfo.xml` reported `26.1.0.3251617`, matching the earlier native runtime report. `status` checks the available identity without launching MATLAB. Missing or changed identity withholds green for MATLAB only. For a verified snapshot and runtime, a failed or incomplete rerun supersedes the earlier pass for that file and key. Empty collection, missing or duplicate results and interrupted execution cannot produce green. When an attempted run cannot establish its snapshot or runtime identity, report the affected files as unverified and preserve their earlier records as history. A rejected command that never selected a valid file records no attempt.

**Use the same declared links for selection and staleness.** For MATLAB, read the existing comment headers at file scope. Guards resolve exact paths to promise owners and tracked inputs such as JSON cases, setup files and test helpers. A single resolved set of links feeds `select`, coverage and saved-result keys. A file-body edit reaches its own guards. A promise edit also reaches tests of explicitly declared direct callers, one level. A caller whose test actually consumes the changed implementation can declare it as an input. Missing, ambiguous and unreadable declarations or targets are visible and prevent reuse for affected files. For example, editing the groundwater series case should make its steady test stale while the unrelated public demo test stays green. A Python test and a MATLAB test can guard the same owner.

**Let MATLAB supply the native evidence.** Collect each selected file with `testsuite`, then run those case objects and match their `TestResult` identities and completion flags. Load a fixed tracked project setup entry from the checkout. Verify that declared MATLAB names resolve to the expected tracked files in the test’s lookup context. Include setup, declared dependencies, the adapter and the measured MATLAB runtime and host in reuse checks for MATLAB results. Report a lookup mismatch as unverified. The driver receives selected paths and returns structured results as data. Project config selects a built-in adapter and tracked inputs. The graph owns the launch command. [MATLAB `testsuite`](https://www.mathworks.com/help/matlab/ref/testsuite.html) · [MATLAB `TestResult`](https://www.mathworks.com/help/matlab/ref/matlab.unittest.testresult-class.html)

`dev/tools/test_graph_matlab.py` reads the MATLAB declarations, starts the runtime and translates the report. `dev/tools/test_graph_matlab_runner.m` owns MATLAB path setup, collection and execution.

Proposed paths:
- `dev/tools/test_graph_matlab.py`
- `dev/tools/test_graph_matlab_runner.m`
- `templates/modules/default-on/test_graph_matlab.py`
- `templates/modules/default-on/test_graph_matlab_runner.m`

## Rationale and alternatives

One graph lets a promise have guards in several languages and keeps selection, reuse and approval rules in one place. The two adapter responsibilities also suit languages whose native framework groups cases differently. The next language should be able to add its own file rules, runtime identity and executor without changing how the graph decides whether a result is current. Keep the interface internal until a second native adapter shows where it needs to vary.

A compiled Fortran project using CTest illustrates the boundary. Its adapter could map CTest case names to tracked test files using the project’s build declarations, verify the build against its inputs, then compare CTest’s separate JSON inventory and combined test report. If the adapter can only identify a package-wide verdict, the graph has no evidence to mark the named files green. The build and report mapping stays in that adapter. This example is a design check for later ports. [CTest command reference](https://cmake.org/cmake/help/latest/manual/ctest.1.html)

Separate graphs would leave each group responsible for reconstructing which promises have current evidence. A pytest wrapper could run a MATLAB suite sooner, but per-file results would require maintaining parallel test identities and dependency declarations. General command plug-ins would add a public execution interface before two native adapters have shown what is common.

## Documentation and install scope

Update the test-graph module guide and its shipped copy, including the opt-in, supported commands and an example of a narrow guard. Map the two shipped copies, `templates/modules/default-on/test_graph_matlab.py` and `templates/modules/default-on/test_graph_matlab_runner.m`, through the existing module install map. Verify both through normal install and upgrade. The map change calls for Security Review at plan stage. Keep the groundwater model and Cairn's tests out of the adopter install. This proposal covers ordinary graph use. Cairn’s release certification continues to use its existing runners and evidence rules. Governing doctrine and other language ports are outside this delivery.

## Evidence required for delivery

1. **Reference run.** In the independent MATLAB groundwater repository, use the installed graph to record the steady and public test files. Change and revert one committed tracked case and show the matching `select` and `status` results. Show one committed helper edit and one declared direct-caller example that distinguishes body edits from promise edits. Match expected named native cases to complete results. Use one temporary failing case and an incomplete or empty result to show that either blocks green for that file.
2. **Adopter trial.** In an authorized LHM checkout on a licensed host, extract the existing path setup into a tracked `setup_lhm_tests.m` entry shared by `run_all.m` and the adapter. Add the file-level promise to `latent_heat_evap.m` and narrow guards for that test’s model, conversion and comparison helper. Run the existing assertions through the installed module. Verify the actual conversion lookup at the model call. Put the competing `unit_conversions.m` first in a disposable trial and establish that the affected pass cannot be reused. Record the host, runtime and committed revision. A successful groundwater run alone leaves the LHM trial open.
3. **Shared behavior.** Exercise one bounded selection containing Python and MATLAB guards for the same promise and save both passes. Then show that a changed or unavailable MATLAB identity leaves the Python pass applicable and that an incomplete rerun with identified inputs supersedes the MATLAB pass. Check one combined run-limit refusal and a project-wide mixed command that refuses before launch. Confirm an existing Python-only pass still applies under the new reader. Add permanent tests only for graph promises the existing suite cannot show. Keep the model runs in their independent repositories and keep Cairn’s own graph-contract checks runnable without MATLAB.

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

## Response to proposal review — Codex (Strategy) — 2026-12-07

Accepted R1 through R4. The proposal now defines named dispatch and preview, keeps a MATLAB-only project independent of pytest and scopes saved-result validity to each adapter. The CTest example traces how a later adapter would attribute a grouped report to files. The LHM trial now names the shared setup entry, the declarations and the conversion lookup that must be checked. I read the local MATLAB version metadata and matched it to the earlier runtime report. CTest and LHM remain design and trial work.

## Review -- Claude Fable 5.2 (second Internal Proposal Reviewer, asked by the Maintainer) -- 2026-12-07

**Tier**: usual

**Model**: Claude Fable 5.2 (`claude-fable-5-2`)

**Reviewed commit**: `d0c53b265`

The Maintainer asked for this further review on 2026-12-07: "Can you provide another review of this proposal?" What I did: read the proposal, the MATLAB design note, the runner's documented rules and its fingerprint and canary code, the installer's map for the module, and the declaration headers in `reference-model/matlab/`. On the Mac I read MATLAB's `VersionInfo.xml`: it gives `26.1.0.3251617`, R2026a, Update 2, as the proposal says. Not done: I ran no test, no graph command and no MATLAB session, and I did not read LHM.

**[S1] The environment rule is stricter than the graph's own.** [The runner](../tools/test_graph_run.py) documents that "a table or environment change can require a canary without losing passes", and `canary_parts` reruns a small part when a program changes. This proposal puts the MATLAB runtime, the host, the setup entry and the adapter into each result's reuse check, gives a MATLAB-only project no canary, and says a changed identity "withholds green". One MATLAB update, or one Cairn upgrade that changes the adapter, would then leave every saved MATLAB pass not green until it is rerun. Issue #114 counts 269 MATLAB test files in one adopter. **Satisfier:** apply the graph's rule to each adapter. A changed runtime or adapter requires a MATLAB canary, a small set of files the project names; when it passes, earlier MATLAB passes count again. A missing runtime reports unverified. Or record the Maintainer's word that native results are held to the stricter rule. The version file is a sound identity: on the Mac the `matlab` on the command path is a link to a shell script, so the existing `programs` digest would not see a MATLAB update.

**[S2] Say what opting in costs a mixed project.** Project-wide `run`, `--full`, `--retry`, `--spot` and `--resume` "refuse a configured native scope", and evidence item 3 expects "a project-wide mixed command that refuses before launch". As written, a project that has Python tests and opts in loses those commands for its Python tests too, and can record its native files only by naming them. The design note says LHM's graph configuration already covers its test folder and model code, so LHM is that project. **Satisfier:** state this in the proposal and the module guide, with the commands a mixed project uses instead and the approval count for a first fill of many files. Or let a project-wide command run the Python files and list each native file as not run; a listed file is not a silently dropped one.

**[S3] Name what keeps the shipped MATLAB driver checked after delivery.** All three evidence items run once, in independent repositories, outside Cairn's graph. Cairn's own checks stay "runnable without MATLAB", and permanent tests are added "only for graph promises the existing suite cannot show". The driver ships to adopters, and its failure is a false green. As written, no recorded test would run it again after delivery. **Satisfier:** two permanent tests. One feeds the Python half canned reports (an empty collection, a duplicate, a missing and an incomplete result) and requires no green; it runs on every host. One, on the Mac only and skipped where MATLAB is absent, runs the adapter through `run --files` on a temporary repository built from `reference-model/matlab/`.

**[S4] Say that native runs use the private checkout.** The runner documents that "ordinary runs use a private checkout of the committed inputs". The proposal says the setup entry loads "from the checkout" without saying which. A MATLAB test that needs an untracked file, such as a compiled function or generated data, passes in the working tree and fails in a private checkout. **Satisfier:** one sentence saying native runs use the private checkout; the LHM trial records that its test passed there with tracked files only; and the proposal says what is reported when a needed file is untracked.

**[S5] Name the declaration for a direct caller.** A promise edit reaches "tests of explicitly declared direct callers", and evidence item 1 needs "one declared direct-caller example". `reference-model/matlab/` uses two headers, `% Promises:` and `% Guards:`, and neither declares a call. Python infers callers from imports, so this is a new convention an adopter must write. **Satisfier:** name the header and where it goes, in the proposal and the module guide's example.

**[S6] Every project with the module receives the two MATLAB files.** [The installer's map](../../install/_scaffold/config.py) installs the module's tools together, so a Python-only project gets `test_graph_matlab.py` and `test_graph_matlab_runner.m` at its next upgrade. **Satisfier:** one sentence in "Documentation and install scope" saying so and why, or install the two files only when a project names the adapter.

## Review addendum -- Claude Fable 5.2 (second Internal Proposal Reviewer, on the Maintainer's direction) -- 2026-12-07

**Model**: Claude Fable 5.2 (`claude-fable-5-2`)

**Reviewed commit**: `e9d9386dd`

The Maintainer read the six findings above and gave this direction on 2026-12-07:

> "I don't want compromises in how the test-graph functions, it should feel native in mixed projects."

> "Make sure that it's clear we bring this into parity, now. We are going to use it in LHM. All of your findings needed for parity should be referenced."

> "Certification can be completed for these. We are going to have a bunch of other language plugins, so no half-measures."

**Parity** means: in a project that names an adapter, every graph command, option and saved-result rule that applies to a Python test file applies to a native test file, and to a selection that mixes the two. My reading of "now": this delivery brings MATLAB to parity; it is not staged. The direction withdraws the "or" alternatives in S1 and S2 above. The header and Decision summary are the author's to revise.

What I did for this addendum: reread the proposal, the runner's command list and the module guide. Not done: I ran no test, graph command or MATLAB session, did not read LHM, and did not size the added work.

**[P1] Remove the staged start (S2).** "Start with named runs" has project-wide `run`, `--full`, `--retry`, `--spot` and `--resume` "refuse a configured native scope", and evidence item 3 expects "a project-wide mixed command that refuses before launch". **Satisfier:** replace that paragraph. `select`, `status`, `run`, `run --files`, `--full`, `--retry`, `--spot` with `--seed`, `--resume`, `--preview` and the approval count work on native and mixed selections; the graph sends each file to its owner's runner. For an option that belongs to one runner, such as `-n` for pytest workers, say what it does for the other files; a mixed run is not refused because of it. Say the same for the selector's `init`, `coverage`, `lookup` and `replay`: today `init` refuses a project without a Python tests folder. Evidence item 3 shows a project-wide `run` in a mixed repository and each option once, in place of the refusal. Evidence item 2 uses a project-wide `run` in LHM, under the same approval rule as Python for more than ten files.

**[P2] Certification and the release roster (new).** The proposal has "release roster and certification refuse a configured native scope" and "Cairn’s release certification continues to use its existing runners and evidence rules". **Satisfier:** `certify`, `run --certification`, `certify --release` and the roster count a native file's evidence by the same rule as a Python file's, and none refuses because a native scope is configured. [The module guide](../modules/test-graph.md) says the release commands need Cairn's own files and refuse in an adopter; that stays the same for both languages. Evidence: one certification that includes a native file, run under the [certifying runs](../rules/certifying-runs.md) rule.

**[P3] One canary rule per adapter (S1).** Only S1's first satisfier remains: an adapter names its canary files; a changed runtime, host or adapter requires that canary; when it passes, earlier native passes count again. The first-run rule in the module guide applies to a native project the same way.

**[P4] Private checkout (S4).** Stands as written. A native run that reads the working tree would record a pass the Python path would not.

**[P5] Direct-caller declaration (S5).** Stands as written. Python infers callers from imports. MATLAB selection is equal only when the header exists and the module guide shows it.

**[P6] Permanent tests of the driver (S3).** Stands as written. The pytest plug-in is under Cairn's own tests; the native driver needs the same after delivery.

**[P7] Say what an adapter supplies for each command.** "An adapter supplies two parts", a reader and an executor. Parity also needs from each adapter its canary files, its runtime identity, what it saves for `--resume`, how it runs many files, and its certification evidence. **Satisfier:** list these in that paragraph, so the next language reaches parity by filling the same list. The interface can stay internal.

**[P8] One install rule for runners (S6).** The Maintainer: "We should not ship any test code that isn't the projects own". The two files are runner code with no test cases, as the pytest plug-in is, so that rule holds; say so in one sentence. With more languages coming, the present map would give every project every language's runner. **Satisfier:** state one install rule for all adapters. My suggestion: a runner is installed when the project names its adapter. I have not checked whether the installer can do that; the gates in its map are per module.
