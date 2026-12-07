# Make the test graph language-independent through plugins

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy (accepted at heavy tier by the Maintainer, 2026-12-07)
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-07
**Revised**: 2026-12-07
**Delivery**: v0.10.1 cut held for this work; MATLAB parity with Python, tested on the Mac, plus one test framework that can be adapted to every language plugin, run on the Mac before release; pytest and MATLAB are each a plugin. Not LHM.
**Rules that apply**: [testing](../../rules/testing.md), [protected surfaces](../../rules/protected-surfaces.md) and [certifying runs](../../rules/certifying-runs.md)

## Decision summary

Give pytest, MATLAB and later frameworks one way to plug into the existing `test-graph` module. Deliver MATLAB at Python parity in v0.10.1, including mixed-project runs, saved results and certification, tested on the Mac only. Include one test framework that can be adapted to test every language plugin, run on the Mac before release; pytest and MATLAB are each a plugin. Projects enable plugins in graph settings. Each framework uses the graph’s existing commands and rules. This proposal does not change LHM; it uses Cairn’s own MATLAB reference model, and LHM can adopt it in a 0.10.1 upgrade. Decision: see the final section.

## What exists

Cairn’s selector and runner currently assume Python and pytest. On the Mac, MATLAB R2026a Update 2 discovered the expected case when given one tracked groundwater test file. The standalone MATLAB suite passed all 11 cases. LHM already has native tests and a path-order ambiguity between two copies of `unit_conversions.m`. These checks establish native inputs for the design. Mixed dispatch, certification and LHM graph runs are implementation evidence. [Selector](../../tools/test_graph.py) · [Runner](../../tools/test_graph_run.py) · [Groundwater evidence](../../plans/archive/2026-12-07-python-matlab-reference-model.md#implementation-evidence) · [LHM design note](../../strategy/archive/2026-12-07-codex-matlab-promise-graph.md)

## One graph and a common plugin contract

**Keep graph behavior as it is.** The implementation adds the plugin interface and routes framework-specific discovery, execution and reporting through it. Reuse selection, dependency rules, run limits, canaries, resume, the result store and certification. Extend framework-specific entry points and file recognition to admit native evidence under those same rules. Pytest and MATLAB both use this boundary, preserving compatible Python-only settings and saved results.

**Each plugin supplies the facts the graph already needs.** It reports tracked files, promises and links, observable runtime identity, canaries, batch and resume inputs, and separate collection and outcomes with case, file and driver identities. Project settings name a bundled plugin and supply validated data such as scopes and tracked setup files. The graph controls the launch. It applies existing admission and retention rules to complete, verified file evidence. A rerun with unverified provenance gets a diagnostic and supplies no new pass. Earlier receipts remain subject to existing applicability rules.

A later framework should add its plugin, registry entry and checks. For example, a Fortran plugin could map CTest’s inventory and combined report back to tracked test files using build declarations. It would verify the build inputs before supplying file evidence. A package-wide verdict alone gives the graph no evidence for an individual file. [CTest command reference](https://cmake.org/cmake/help/latest/manual/ctest.1.html)

## What parity includes

- **Commands.** `init`, `select`, `coverage`, `lookup`, `replay` and `status` work for native and mixed projects. So do project-wide and named runs, full, retry, seeded spot checks, preview, resume, new-environment and host filtering. A MATLAB-only project needs Cairn’s Python interpreter and MATLAB. In a mixed run, `-n` sets pytest workers while MATLAB batches run serially. Count eligible files across plugins, including canaries, before launch. Preserve the existing approval for over ten files, whole-graph runs and `--full`. Preview is read-only. Resume revalidates the pending selection, candidate, environments and options.
- **Environments.** Supply the runner and runtime identity to the existing first-run and canary checks. When the named canaries pass, earlier applicable passes count again within the same host scope. Report a missing runtime for the affected runner. Other plugins keep their applicable results. The local MATLAB version file matched the native build report.
- **Tracked inputs.** All ordinary runners use a private checkout of committed inputs. MATLAB reads file-level `% Promises:` and `% Guards:` and takes explicit direct callees from a `% Calls:` list in the caller’s opening header. The same links drive selection, coverage and saved-result keys. A promise edit reaches the guards of direct callers one level away. A body edit reaches the owner’s guards and tests that declare it as input. The MATLAB driver uses tracked setup, collects with `testsuite`, and matches native `TestResult` case identities. A missing or wrongly resolved input leaves the file unverified. [MATLAB collection](https://www.mathworks.com/help/matlab/ref/testsuite.html) · [MATLAB results](https://www.mathworks.com/help/matlab/ref/matlab.unittest.testresult-class.html)
- **Certification.** Ordinary `certify`, roster and roster collection, `run --certification`, the release spot check and `certify --release` count native evidence under the existing host, case, skip and receipt rules. Before admitting a receipt, the independent reader checks the driver against the committed candidate and verifies runtime eligibility independently of the run report. Cairn-only release commands keep their project boundary. [Release reader](../../tools/graph_release.py) · [Certifying runs](../../rules/certifying-runs.md)

## Installation and documentation

Bundle runner code in the existing `test-graph` module, using its normal upgrade path for new files. Graph settings activate plugins for named scopes. Python-only installations carry the MATLAB bridge files and use only pytest. Projects supply their runtimes and tests. Update both copies of the module guide with activation, commands and narrow guard and `% Calls:` examples. At plan stage, Security Review covers the install map, plugin loading and certification. [Install map](../../../install/_scaffold/config.py#L1358) · [Module upgrade](../../../install/_scaffold/upgrade.py#L1281)

The MATLAB plugin is `dev/tools/test_graph_matlab.py` with native driver `dev/tools/test_graph_matlab_runner.m`. Their shipped copies are `templates/modules/default-on/test_graph_matlab.py` and `templates/modules/default-on/test_graph_matlab_runner.m`.

Proposed paths:
- `dev/tools/test_graph_matlab.py`
- `dev/tools/test_graph_matlab_runner.m`
- `templates/modules/default-on/test_graph_matlab.py`
- `templates/modules/default-on/test_graph_matlab_runner.m`

## Evidence required for delivery

1. **Groundwater.** Record native passes in the standalone repo. Edit and revert one committed case to verify affected-only selection and staleness. Check helper and direct-caller selection and show that a missing tracked input or untracked stand-in cannot earn a private-checkout pass.
2. **LHM.** Enable MATLAB in an authorized checkout. Share a tracked `setup_lhm_tests.m` with `run_all.m` and add the latent-heat model promise and narrow test guards. Run the existing tests project-wide with approval for the combined count. Record candidate, runtime, host and private-checkout results. Verify conversion lookup and reject the competing path in a disposable trial.
3. **Mixed graph.** Exercise the existing commands and options through both plugins. Check a combined run-limit refusal, accepted and failed canaries, and unavailable MATLAB. Start with passes from both plugins, then check that an incomplete or unverifiable rerun follows the existing admission rules, reports the problem and leaves the other plugin’s pass applicable. Confirm an existing Python-only pass still applies.
4. **Certification.** On a clean, authorized Cairn candidate, enroll a tracked MATLAB test on a licensed host. Record independent collection and the candidate-bound receipt, show both ordinary and release verdicts use it, and show a missing or ineligible receipt creates a gap. Exercise roster collection and release spot-check with existing independent security checks.
5. **Permanent guards and shipping.** Keep a runtime-free guard for empty, duplicate, missing and incomplete reports. On Mac, build a temporary tracked groundwater repo, use public `run --files` and assert the graph saved a pass. Report a skip if MATLAB is absent. The certification proof requires a licensed run. Check fresh install and upgrade for bundled runners, plugin activation, and exclusion of Cairn tests and the reference model.

## Size and v0.10.1

Estimate **10–17 engineering person-days**, about **6–10 more** than the earlier named-run draft. Wiring plugins into dispatch and resume accounts for 3–5, the MATLAB plugin for 2–3, certification integration for 2–4, installation and permanent guards for 1–2, and integration evidence and review responses for 2–3. These are planning estimates. LHM had 213 tracked MATLAB files with test-prefixed names at `9e8e2e977`. Measure the eligible mixed roster and run time before the first-fill approval.

Hold the v0.10.1 cut for full #114 evidence and fix the missing-Pulse refusal in parallel. If the cut date is fixed, bring #112 back to the Maintainer as the first candidate to move. [v0.10.1 board](https://github.com/MSUHydrogeology/cairn/blob/v0.10.1/dev/PLANNING.md#v0101)

## Review -- Codex (Independent Internal Proposal Reviewer) -- 2026-12-07

**Tier**: usual

One graph is the strongest part of this design. Teams can guard a shared promise from several languages and keep one rule for reusing a result. I traced ordinary file selection, status and saved-result merging, and read the MATLAB reference tests and LHM design note. I reviewed the reported MATLAB discovery result without running either native framework or the LHM trial.

**Foundations**

1. **Should this happen as framed?** Yes, with an explicit first command surface and adapter-scoped evidence.
2. **How does it fit the project?** Reuse the graph’s input keys, named-file validation and result store. Keep collection and execution in the native framework.
3. **Best alternative.** Keep the standalone native runs if reliable per-file attribution would require maintaining a second suite or reworking certification.
4. **What would show it wrong?** A second framework needs a new store policy, or an unverified native result appears current.

**[R1] Name the supported run modes and keep a native-only run independent of pytest.** The runner currently has paths for ordinary selection, full runs, preview, resume, canaries and certification. Define what the first native release does for each mode that can encounter native files. An unsupported mode must give a clear result before launch, so a mixed command cannot silently report success after dropping native files. A MATLAB-only named run must work without pytest or Python canaries. Preserve existing Python-only behavior and count the entire eligible mixed launch before dispatch. [Runner commands](../../tools/test_graph_run.py#L4347) · [Named-file admission](../../tools/test_graph_run.py#L2901)

**[R2] Say how a saved native pass stays applicable.** Status currently matches each saved record to keys computed from the current tree. Define how it can also verify the adapter and runtime when no native tests are running. State what evidence is observable at status time and report unverified when it cannot be checked. Scope that evidence to the adapter’s files so a MATLAB environment change cannot hide or invalidate an otherwise current Python result. Give a failed or incomplete attempt at the same verified inputs a truthful non-green outcome. If an attempt cannot establish its input or runtime identity, preserve the older record as historical evidence and withhold green where applicability is unknown. In the existing shared-behavior probe, start from a saved pass, then exercise the changed-runtime and incomplete-run cases. [Current status rule](../../tools/test_graph_run.py#L1450) · [Result merge](../../tools/test_graph_run.py#L838)

**[R3] Walk the adapter boundary through one different framework shape.** A future runner may build a package once and return one combined report. Describe how it associates collected cases and outcomes with the requested tracked files, and what happens when its report identifies only the package. This can be a short design example. It should use the same graph admission rules and keep framework-specific code behind the adapter. [Current file-based result key](../../tools/test_graph.py#L2874)

**[R4] Include the small adopter changes the LHM trial needs.** The design note says LHM’s current `run_all.m` sets paths and runs the whole folder, and the latent-heat function has no marked promise. Name a tracked setup-only entry that both run paths can use, and include the narrow model promise and test guard declarations in the authorized trial. Use the existing scientific assertions. Check the conversion binding where the test calls the model so the negative trial uses the relevant path order. [LHM design note](../../strategy/archive/2026-12-07-codex-matlab-promise-graph.md#what-i-checked) · [Reference setup-only entry](../../../reference-model/matlab/setup_groundwater.m)

**Briefing for the Maintainer.** The adapter gives native runs shared selection and saved results. The existing standalone runs keep their scientific evidence either way. The decision is whether to take on the adapter and the LHM setup needed for evidence from both repositories. A grouped-report example can test the boundary now while the first release implements only MATLAB.

## Response to proposal review — Codex (Strategy) — 2026-12-07

Accepted R1 through R4. The proposal now defines named dispatch and preview, keeps a MATLAB-only project independent of pytest and scopes saved-result validity to each adapter. The CTest example traces how a later adapter would attribute a grouped report to files. The LHM trial now names the shared setup entry, the declarations and the conversion lookup that must be checked. I read the local MATLAB version metadata and matched it to the earlier runtime report. CTest and LHM remain design and trial work.

## Review -- Claude Fable 5.2 (second Internal Proposal Reviewer, asked by the Maintainer) -- 2026-12-07

**Tier**: usual

**Model**: Claude Fable 5.2 (`claude-fable-5-2`)

**Reviewed commit**: `d0c53b265`

The Maintainer asked for this further review on 2026-12-07: "Can you provide another review of this proposal?" What I did: read the proposal, the MATLAB design note, the runner's documented rules and its fingerprint and canary code, the installer's map for the module, and the declaration headers in `reference-model/matlab/`. On the Mac I read MATLAB's `VersionInfo.xml`: it gives `26.1.0.3251617`, R2026a, Update 2, as the proposal says. Not done: I ran no test, no graph command and no MATLAB session, and I did not read LHM.

**[S1] The environment rule is stricter than the graph's own.** [The runner](../../tools/test_graph_run.py) documents that "a table or environment change can require a canary without losing passes", and `canary_parts` reruns a small part when a program changes. This proposal puts the MATLAB runtime, the host, the setup entry and the adapter into each result's reuse check, gives a MATLAB-only project no canary, and says a changed identity "withholds green". One MATLAB update, or one Cairn upgrade that changes the adapter, would then leave every saved MATLAB pass not green until it is rerun. Issue #114 counts 269 MATLAB test files in one adopter. **Satisfier:** apply the graph's rule to each adapter. A changed runtime or adapter requires a MATLAB canary, a small set of files the project names; when it passes, earlier MATLAB passes count again. A missing runtime reports unverified. Or record the Maintainer's word that native results are held to the stricter rule. The version file is a sound identity: on the Mac the `matlab` on the command path is a link to a shell script, so the existing `programs` digest would not see a MATLAB update.

**[S2] Say what opting in costs a mixed project.** Project-wide `run`, `--full`, `--retry`, `--spot` and `--resume` "refuse a configured native scope", and evidence item 3 expects "a project-wide mixed command that refuses before launch". As written, a project that has Python tests and opts in loses those commands for its Python tests too, and can record its native files only by naming them. The design note says LHM's graph configuration already covers its test folder and model code, so LHM is that project. **Satisfier:** state this in the proposal and the module guide, with the commands a mixed project uses instead and the approval count for a first fill of many files. Or let a project-wide command run the Python files and list each native file as not run; a listed file is not a silently dropped one.

**[S3] Name what keeps the shipped MATLAB driver checked after delivery.** All three evidence items run once, in independent repositories, outside Cairn's graph. Cairn's own checks stay "runnable without MATLAB", and permanent tests are added "only for graph promises the existing suite cannot show". The driver ships to adopters, and its failure is a false green. As written, no recorded test would run it again after delivery. **Satisfier:** two permanent tests. One feeds the Python half canned reports (an empty collection, a duplicate, a missing and an incomplete result) and requires no green; it runs on every host. One, on the Mac only and skipped where MATLAB is absent, runs the adapter through `run --files` on a temporary repository built from `reference-model/matlab/`.

**[S4] Say that native runs use the private checkout.** The runner documents that "ordinary runs use a private checkout of the committed inputs". The proposal says the setup entry loads "from the checkout" without saying which. A MATLAB test that needs an untracked file, such as a compiled function or generated data, passes in the working tree and fails in a private checkout. **Satisfier:** one sentence saying native runs use the private checkout; the LHM trial records that its test passed there with tracked files only; and the proposal says what is reported when a needed file is untracked.

**[S5] Name the declaration for a direct caller.** A promise edit reaches "tests of explicitly declared direct callers", and evidence item 1 needs "one declared direct-caller example". `reference-model/matlab/` uses two headers, `% Promises:` and `% Guards:`, and neither declares a call. Python infers callers from imports, so this is a new convention an adopter must write. **Satisfier:** name the header and where it goes, in the proposal and the module guide's example.

**[S6] Every project with the module receives the two MATLAB files.** [The installer's map](../../../install/_scaffold/config.py) installs the module's tools together, so a Python-only project gets `test_graph_matlab.py` and `test_graph_matlab_runner.m` at its next upgrade. **Satisfier:** one sentence in "Documentation and install scope" saying so and why, or install the two files only when a project names the adapter.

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

**[P2] Certification and the release roster (new).** The proposal has "release roster and certification refuse a configured native scope" and "Cairn’s release certification continues to use its existing runners and evidence rules". **Satisfier:** `certify`, `run --certification`, `certify --release` and the roster count a native file's evidence by the same rule as a Python file's, and none refuses because a native scope is configured. [The module guide](../../modules/test-graph.md) says the release commands need Cairn's own files and refuse in an adopter; that stays the same for both languages. Evidence: one certification that includes a native file, run under the [certifying runs](../../rules/certifying-runs.md) rule.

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

## Review -- Codex (fresh Internal Proposal Reviewer, asked by the Maintainer) -- 2026-12-07

**Tier**: usual

**Reviewed commit**: `42fcac83`

One installed graph with a shared per-file evidence contract is a sound way to add MATLAB and later frameworks. The shorter draft retains the agreed mixed commands, certification, LHM use and one install module. I compared it with `a404d70f` and P1–P8, then traced the current launch, result projection, certification reader and module upgrade. This was a proposal review. I inspected source and did not run MATLAB, LHM or certification.

**Foundations**

1. **Should this happen as framed?** Yes. Preserve the launch and evidence checks at the shared boundary.
2. **How does it fit the project?** Keep the existing graph and its install map, with framework discovery and execution behind registered plugins.
3. **Best alternative.** Standalone framework runs preserve their scientific checks while leaving mixed selection and certification outside the graph.
4. **What would show it wrong?** A new framework requires separate graph verdict rules, or a file can stay green after a run whose source or runtime is unverified.

**[C1] Restore the launch and provenance boundary.** The condensed draft says the registry selects bundled plugins and the core verifies provenance. It drops who controls the launch and how the release reader verifies the driver independently of its report. State that settings select bundled names and supply validated data such as test scopes and tracked setup files. The graph controls the launch through the registered plugin. Bind the driver to the committed candidate and verify the eligible runtime independently before admitting a release receipt. This keeps the existing assurance visible at the new boundary. [Runner launch](../../tools/test_graph_run.py#L2036) · [Independent reader checks](../../tools/graph_release.py#L64)

**[C2] Specify what an unattributable rerun does to a prior pass.** The draft covers failed or incomplete reruns at a verified input key and a missing runtime. A run can also return a report whose file or runtime origin cannot be verified. The current result projection can still find an older pass at unchanged inputs. State that the older receipt is retained as history and the affected attempt is unverified. Extend the existing mixed-graph check to start with a pass, reject one run with unverified provenance and confirm the other plugin’s pass remains applicable. [Result projection](../../tools/test_graph_run.py#L1450)

**[C3] Keep the permanent Mac guard at the public command.** “End-to-end groundwater driver test” leaves room for invoking the MATLAB driver alone. Specify the same intended guard as before the shortening: a temporary tracked repository built from the groundwater reference project, run through graph `run --files`, with a saved pass asserted at the graph boundary. The one guard then covers public dispatch, the private checkout and recording evidence. [Private checkout](../../tools/test_graph_run.py#L3440) · [Prior review S3](#review----claude-fable-52-second-internal-proposal-reviewer-asked-by-the-maintainer----2026-12-07)

**Rules and Maintainer briefing.** The shorter draft retains the common approval count and the independent certification rules. The three changes above make the earlier boundaries explicit again. The decision remains whether to take full MATLAB parity into v0.10.1. The proposal estimates 10–17 person-days. I did not independently size that estimate.

## Response to the condensed proposal review -- Codex (Strategy) -- 2026-12-07

The Maintainer clarified that this changes how languages plug in. The draft now limits implementation to framework integration with existing graph behavior.

- **C1.** Restored the graph-controlled launch, validated settings and independent certification checks.
- **C2.** Added an explicit diagnostic and mixed-run check for unverifiable evidence. The graph uses its existing admission and retention rules for both the attempt and earlier receipts.
- **C3.** Named the public `run --files` command, temporary tracked repo and saved-pass check for the Mac guard.

## Decision -- Maintainer -- 2026-12-07

**Accepted** at the heavy tier, with the v0.10.1 cut held for this work. Recorded by Claude (Decision scribe, Low tier, `claude-haiku-5-5`) from the Maintainer's chat message:

> "I accept at heavy tier. I accept your recommendation for 1: this is part of the 0.10.1 cut. For #2, we will test the multi-language setup on the Mac only. The proposal should include a framework to test all of the language plugins on the Mac prior to release. This proposal shouldn't do anything with LHM, it should only use its own MATLAB reference model. LHM can then implement it in a 0.10.1 upgrade and we'll work from there."

The Maintainer's clarification of the framework sentence, given 2026-12-07 after the first statement:

> "What I mean is a framework that can be adapted to test all of the language plugins. Python and MATLAB are each a plugin."

A second clarification, the same day. Claude had written that a later language supplies its plugin and "a small project to run it on". The Maintainer:

> "Not "a small project to run it on", a direct translation of the reference model."

And on the reference model itself:

> "We will then add to the reference model as needed to make sure our testing suite is correct. This reference model will be used for much future work."

Context for the two numbers (Claude's questions in chat, not the Maintainer's words): point 1 was "Hold the v0.10.1 cut?", recommended as holding the cut for this work. Point 2 was "Does Cairn's own release gain a MATLAB test for good?", about which hosts run it. The Maintainer's answer: the Mac only.

**What the Decision changes.**

- Tier: heavy. One Security Review runs at the plan stage, as the rules require.
- Release: this work is part of v0.10.1, and the cut is held for it.
- Testing: multi-language testing runs on the Mac only. The proposal must add one test framework that can be adapted to test every language plugin, run on the Mac before release. Pytest and MATLAB are each a plugin. Each plugin is tested on its language's direct translation of the reference model.
- LHM: out of scope. The LHM trial and LHM setup in the evidence and delivery text above are superseded by this Decision. This proposal uses Cairn's own MATLAB reference model. LHM adopts the work in a later 0.10.1 upgrade.

**What was not changed.** The body above was appended to, not rewritten, as the rules require. Its LHM evidence item still reads as written. The plan must follow this Decision and not that item. The certification evidence stands, on the Mac. The plugin test framework is new scope and has no body text yet; the plan author must add it.
