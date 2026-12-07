# Make the test graph language-independent through plugins

**Author**: Codex (Strategy)
**Status**: awaiting-decision
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-07
**Revised**: 2026-12-07
**Delivery**: v0.10.1, one `test-graph` module with pytest and MATLAB plugins, including MATLAB parity, certification and use in LHM
**Rules that apply**: [testing](../rules/testing.md), [protected surfaces](../rules/protected-surfaces.md) and [certifying runs](../rules/certifying-runs.md)

## Decision summary

Ship one `test-graph` module with a language-independent core and a shared plugin interface for pytest, MATLAB and later test frameworks. Bring MATLAB to Python parity in v0.10.1, including mixed-project commands, saved results, certification and use in LHM. Projects select plugins in graph settings. Cairn’s core selects tests, validates evidence and records verdicts per test file. Parity makes #114 the work that determines the release cut.

## Context

The selector reads Python source and tests with Python’s syntax tree. It can also read promise declarations in documents. The runner checks pytest’s collection and results before recording a pass for a file. MATLAB needs both halves. The independent groundwater project already uses file-level `% Promises:` and `% Guards:` comments, including precise paths to case data and shared test helpers. The LHM design note also identifies a path-order ambiguity between two `unit_conversions.m` files. [v0.10.1 step 2](../PLANNING.md#v0101) · [Selector](../tools/test_graph.py) · [Runner](../tools/test_graph_run.py) · [Groundwater evidence](../plans/archive/2026-12-07-python-matlab-reference-model.md#implementation-evidence) · [LHM design note](../strategy/2026-12-07-codex-matlab-promise-graph.md)

On the Mac, MATLAB R2026a Update 2 discovered exactly one case, `testPublic/testDemoTablesAndPlot`, when given that file’s absolute path from the standalone groundwater checkout. This was a discovery probe. The earlier run passed all 11 native MATLAB cases. The adapter, mixed-language graph and LHM trial are still to be built or exercised.

## Proposal

**The core owns graph policy.** Each repository-relative test file has one plugin within its configured test scope. The core uses the same file, promise, dependency and case identities for every plugin. It validates scope and paths, selects tests, applies authorization limits and checks the snapshot before admitting each file’s result. It owns the shared store, locks, canary admission, resume rules and certification verdict. Both pytest and MATLAB use that boundary in this delivery. Wrap the existing pytest behavior at the boundary and preserve compatible Python-only configurations and saved results. A MATLAB-only project uses Cairn’s Python interpreter and MATLAB. Its graph configuration needs neither a Python test folder nor pytest.

**Use the same commands for native and mixed projects.** `init` accepts native test and source roots and each plugin’s named canaries. `select`, `coverage`, `lookup` and `replay` use the same tracked inputs and declared links. `status`, project-wide `run`, `run --files`, `--full`, `--retry`, `--spot` with `--seed`, `--preview`, `--resume`, `--new-environment` and host filtering operate on the combined selection. The graph counts all files eligible to launch, including canaries, before launching any runner. The same approval applies to more than ten files, a whole graph and `--full`. Seeded spot checks draw from the combined eligible files. `-n` is routed to the pytest plugin for worker selection while MATLAB runs its batch serially. Preview reports what would run without launching or changing evidence. Resume revalidates the pending files, candidate, applicable environments and options across runners.

**Give every framework plugin the same internal contract.** Register each plugin by name in Cairn’s bundled registry. A project selects that name and supplies its scope and configuration. The plugin owns framework-specific parsing, runtime setup, launch and report translation. It can call a helper written in the native language. Every plugin returns the same structured facts to the core.

- Tracked test files, promise owners and dependency links from source, available to the selector without running tests.
- The observable runtime identity, project-declared canaries, and any execution options and inputs the core must revalidate when resuming a batch.
- Independent collection and the corresponding outcomes for requested files in the committed checkout, including case identities, candidate file and driver origins, and the observed runtime. Parameterized cases keep distinct identities.

The graph verifies that the exact, nonempty inventory matches the results and checks inputs and provenance before admitting a pass. A file with complete, verified evidence can still be recorded when another file fails. Adding a framework should add a plugin, its registry entry and its checks. The shared commands, graph storage and certification rules stay in the core. Frameworks in the same language can have distinct plugins and share a declaration reader where it fits.

**Use one environment rule across plugins.** The same first-run and environment-admission rule applies to Python and MATLAB. On a runtime, host identity or plugin change, run the project’s named canary files for that plugin. Once the canary passes, earlier passes with current file inputs count again within the graph’s host scope. A canary cannot carry evidence between hosts or restore a pass over changed tracked inputs. Use the resolved launcher and checked installation metadata for read-only `status`, and match the build reported at execution. The Mac bundle’s `VersionInfo.xml` reported `26.1.0.3251617`, matching the native run. A missing runtime makes its files unverified. A failed or incomplete attempt for verified inputs supersedes an earlier pass at that file and key. Empty or ambiguous collection, missing outcomes and interruption cannot earn green. Retain historical evidence when the attempted identity is unverified. Python’s applicability is independent of a MATLAB environment change.

**Use the same declared links for selection and staleness.** In MATLAB, read file-level `% Promises:` and `% Guards:` comments. A guarded test names exact promise owners and tracked inputs such as JSON cases, setup files and helpers. A MATLAB caller names its direct dependencies in a `% Calls:` list in its file’s opening comment header, next to `% Promises:` when present. For example, the caller in LHM could declare `% - lhm/helper/physical/latent_heat_evap.m` under `% Calls:`. A callee’s promise change reaches the guards of its declared direct callers, one level. A body edit reaches the callee’s own guards and tests that name it as a runtime input. These links drive selection, coverage and result keys. Unresolved targets leave affected evidence unverified. Both Python and MATLAB tests can guard one owner.

External-repo paths: `lhm/helper/physical/latent_heat_evap.m` in LHM.

**Run MATLAB from committed inputs.** Ordinary native runs use the same private checkout of committed inputs as Python. Load the tracked setup entry there, collect each selected file with `testsuite`, then run those cases and match their `TestResult` identities and completion flags. Verify declared name resolution in the test’s lookup context. A missing declared input or a setup lookup into the caller’s worktree identifies the affected file and leaves it unverified. The driver exchanges paths and structured results as data. The graph owns the launch command. [MATLAB `testsuite`](https://www.mathworks.com/help/matlab/ref/testsuite.html) · [MATLAB `TestResult`](https://www.mathworks.com/help/matlab/ref/matlab.unittest.testresult-class.html)

**Certify the same way for each language.** Ordinary `certify` reads each applicable file’s record. Cairn’s release roster, `--collect-roster`, `run --certification`, release spot-check and `certify --release` count native files alongside Python files. Extend the committed roster and independent release reader to check native membership, collection, driver/runtime provenance and receipts for the exact candidate and eligible host. Keep the same rules for accepted skips, required cases and the independent security checks. Adopters can certify their ordinary graph. Cairn-only release commands retain their existing project boundary for every adapter. [Current runner](../tools/test_graph_run.py) · [Release reader](../tools/graph_release.py) · [Certifying runs](../rules/certifying-runs.md)

`dev/tools/test_graph_matlab.py` reads the MATLAB declarations, starts the runtime and translates the report. `dev/tools/test_graph_matlab_runner.m` owns MATLAB path setup, collection and execution.

Proposed paths:
- `dev/tools/test_graph_matlab.py`
- `dev/tools/test_graph_matlab_runner.m`
- `templates/modules/default-on/test_graph_matlab.py`
- `templates/modules/default-on/test_graph_matlab_runner.m`

## Rationale and alternatives

One graph lets a promise have guards in several languages and keeps selection, reuse and approval rules in one place. Pytest and MATLAB exercise the same interface with different discovery and execution models. Keep the extension point internal to Cairn while later frameworks reveal what their implementations need in common.

A compiled Fortran project using CTest illustrates the boundary. Its plugin could map CTest case names to tracked test files using the project’s build declarations, verify the build against its inputs, then compare CTest’s separate JSON inventory and combined test report. If the plugin can only identify a package-wide verdict, the graph has no evidence to mark the named files green. The build and report mapping stays in that plugin. This example is a design check for later ports. [CTest command reference](https://cmake.org/cmake/help/latest/manual/ctest.1.html)

Separate graphs would leave each group responsible for reconstructing which promises have current evidence. A pytest wrapper could run a MATLAB suite sooner, but per-file results would require maintaining parallel test identities and dependency declarations. General command plug-ins would add a public execution interface before two native adapters have shown what is common.

## Documentation and install scope

**Install one `test-graph` module.** It owns the core and the bundled runner plugins. Add the MATLAB files `templates/modules/default-on/test_graph_matlab.py` and `templates/modules/default-on/test_graph_matlab_runner.m` to that module’s existing file map. An upgrade to a project that already selected `test-graph` gets its new files through the existing module upgrade path. Graph settings activate the selected plugins for their named scopes. A Python-only installation therefore carries the bundled MATLAB bridge files and continues to run pytest alone. Projects supply the native runtimes they use. The installer continues to resolve a single module selection and copy its mapped files. [Install map](../../install/_scaffold/config.py#L1358) · [Install dispatch](../../install/_scaffold/install.py#L1729) · [Module-internal additions on upgrade](../../install/_scaffold/upgrade.py#L1281)

The shipped files are runner code, like the pytest plugin. The tests in an adopter’s graph come from that project. Keep Cairn’s contract tests and groundwater projects out of adopter installs. Update the test-graph module guide and its shipped copy with plugin activation, native and mixed commands, and narrow guard and `% Calls:` examples. At plan stage, Security Review covers the install-map changes, plugin loading and the effect of native receipts on the existing certification checks.

## Evidence required for delivery

1. **Reference run.** Use the installed module to initialize and run the independent MATLAB groundwater repository from committed inputs. Record passes for the steady and public files. Change and revert one committed case and check `select` and `status` for the affected and unaffected files. Show helper invalidation and a declared direct caller whose test is selected after a promise edit. Exercise a missing tracked input or untracked stand-in and show the private checkout produces no pass for it.
2. **LHM use.** In an authorized LHM checkout on a licensed host, enable MATLAB in the installed graph and extract the path setup into a tracked `setup_lhm_tests.m` shared by `run_all.m` and the graph. Add a file-level promise to `latent_heat_evap.m` and narrow guards for its test’s model, conversion and comparison helper. Use the real project-wide `run` with the existing approval rule for the combined first fill. Record the authorized file count, candidate, host, runtime and result from the private checkout using tracked inputs only. Check the real conversion lookup and use a disposable path-order change to show the wrong copy leaves the affected evidence unverified.
3. **Mixed commands and canaries.** Use a small mixed repository with Python and MATLAB guarding the same owner. Trace both runners through the same plugin contract, including the certification evidence path. Exercise project-wide `run`, named files, full, retry, seeded spot, preview, resume, `-n`, new-environment and host filtering once under the existing limits. Exercise `init`, selection, coverage, lookup, replay and status. Show a combined approval refusal before dispatch. Demonstrate an accepted changed-runtime canary restoring earlier current MATLAB passes, a failed canary or missing MATLAB leaving those files unverified, and Python’s pass remaining applicable in both cases. Show an incomplete rerun superseding a verified pass. Confirm a pre-existing Python-only result still applies.
4. **Certification.** Run an authorized Cairn certification on a clean committed candidate that includes a tracked MATLAB test in the independent roster on a licensed host. Record independent collection, the candidate-bound receipt and the file’s inclusion in ordinary and release verdicts. Check roster collection and the release spot-check path, and show that removing or invalidating the native receipt produces a certification gap. Use the normal eligible-host roster and separate security checks. This is evidence for the certification path. The eventual release cut has its own candidate and approvals.
5. **Permanent driver guards and installation.** Keep two public-behavior tests in Cairn. A runtime-free test supplies empty, duplicate, missing and incomplete reports through the result boundary and checks that none produces green. A Mac-only end-to-end test builds a temporary repository from the groundwater project and runs the real MATLAB driver through `run --files`. It reports a skip if MATLAB is absent. The licensed certification proof in item 4 must run its native member. Check a fresh `test-graph` install and an upgrade of an existing installation. Verify both receive the runner files. Exercise a Python-only project with MATLAB absent and a project that enables MATLAB in graph settings. Check that adopter installs exclude the groundwater model and Cairn tests.

## Size and v0.10.1

Parity makes #114 the largest remaining work on the v0.10.1 board. The current ordinary runner, release roster and independent receipt reader all have Python-specific paths. There is no MATLAB graph implementation yet. I counted 213 tracked `.m` files whose basenames start with `test` under LHM’s MATLAB test tree at `9e8e2e977`, with the latent-heat file included and `run_all.m` excluded. That is a source inventory. The plan must measure the eligible mixed roster and run time before the Maintainer approves the first fill.

My rough planning estimate is **10–17 engineering person-days**, with elapsed time also depending on review, host availability and LHM run approval. The range comes from five pieces of work:

| Work | Estimated person-days |
|---|---:|
| Shared selection, mixed dispatch, canary admission and private-checkout resume | 3–5 |
| MATLAB discovery, batching, provenance and result conversion | 2–3 |
| Independent roster and certification receipts | 2–4 |
| Shared module mapping, documentation and permanent guards | 1–2 |
| Reference and LHM verification and review responses | 2–3 |

The earlier named-run draft was roughly 4–7 person-days on the same basis. In comparable low and high scenarios, parity adds about 6–10 person-days, mainly for shared run modes, independent certification and wider verification. These are judgment estimates from the code paths and acceptance work. There is no timed implementation or verified release deadline. Install work and the MATLAB driver can proceed in parallel with shared graph work. Certification and the LHM run need the integrated runner. Keep the full #114 delivery in v0.10.1 and hold the cut for its evidence. Fix the missing-Pulse refusal in parallel. If the cut has a fixed date, #112’s complete Meter cost-record work is the first scope item I would ask the Maintainer to move. A named-run subset would leave LHM’s requested workflow incomplete. [v0.10.1 board](../PLANNING.md#v0101)

## Signals the change is wrong

The design needs revision if another plugin would have to change core graph policy, if a missing or shadowed input can leave a false green, or if LHM must mirror its native tests with Python wrappers. Use the first MATLAB runs to check whether the small declarations cover the real dependencies before proposing inference.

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

## Response to the parity review addendum -- Codex (Strategy) -- 2026-12-07

I applied the Maintainer’s direction recorded at `ae89015ab`. Full parity, certification and LHM use are one delivery. The header and Decision summary describe that scope, and the delivery checks replace the earlier named-run limit.

- **P1 and S2.** Native and mixed projects get the existing command surface and one combined approval count. The mixed test checks the options in use, including Python-only workers alongside a serial MATLAB batch. LHM uses project-wide `run`.
- **P2.** Roster, collection, ordinary and release verdicts use native file evidence under the existing certification rules. The plan owes a clean, authorized Cairn candidate with a real native roster member and an independently checked receipt.
- **P3 and S1.** Each adapter follows the same canary rule. An accepted canary restores earlier current passes within the host scope. An unavailable MATLAB runtime leaves its files unverified.
- **P4 and S4.** Ordinary native runs use the committed private checkout. The reference and LHM runs show what happens to missing or shadowed inputs without borrowing the working tree.
- **P5 and S5.** The proposal names `% Calls:` in the caller’s opening comment header and requires a worked guide example and a direct-caller selection check.
- **P6 and S3.** Two permanent guards cover malformed native results and the installed driver running the reference project on Mac. A licensed run supplies the positive certification evidence.
- **P7.** The internal interface lists discovery, declarations, environment identity, canaries, batching, resume facts, collection and certification evidence. The graph keeps policy and verdicts.
- **P8 and S6.** Select a runner by its existing module gate. I verified the fresh-install and upgrade-adoption mechanism using a current optional module. The proposed MATLAB files use a separate opt-in module because the installer does not read graph settings. Keep the established `test-graph` selection for pytest and use the same selected-owner rule for subsequent adapters.

Sizing shows that full parity determines the v0.10.1 cut. I recommend holding the cut for #114 and doing the missing-Pulse fix in parallel. If a fixed date forces a trade, bring #112 back to the Maintainer. The installer probe and LHM file inventory inform this revision. Native graph execution, certification and LHM runs are implementation evidence still to collect.

## Response to the plugin and install direction -- Codex (Strategy) -- 2026-12-07

This supersedes the separate-module answer to P8. The single `test-graph` module ships Cairn’s runner plugins and the project enables the ones it uses in graph settings. The existing installer can add files to an already selected module during upgrade. This uses the same install rule as pytest and leaves test code with the project under test.

The P7 boundary is one contract for both pytest and MATLAB. Framework plugins provide discovery, runtime and test evidence. The core owns selection, approvals, accepted environments, resume and certification. A later framework supplies a plugin and registry entry through that same boundary. MATLAB parity and LHM use remain the v0.10.1 delivery.
