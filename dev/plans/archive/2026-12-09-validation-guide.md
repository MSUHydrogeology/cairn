# Plan for the verification and validation guide

**Source proposal**: dev/proposals/archive/2026-12-07-claude-validation-guide.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/planning-board.md`, `dev/rules/working-agreements.md`

## Build summary

Ship an optional guide that helps scientific projects check whether their code solves its equations and whether their model is adequate for its intended use.

## What exists

- The [groundwater specification](../../../reference-model/SPEC.md#acceptance-cases) shares scientific references across ten languages. Steady resistance checks interface flux against an independent calculation. The recharge parabola illustrates why a case useful at one grid size can be a poor test of convergence. Transient refinement separates spatial and temporal error by making the other error small. Mirroring a pumped domain is a relation that should hold after a known change in the input. Port agreement can expose translation errors, including errors that only one language introduces. All ports share the model specification and can share a mistake in the equations or expected results.
- The [synthetic held-out observations](../../../reference-model/SPEC.md#synthetic-held-out-observations) fix the fit using two locations, then check error at six separate locations against observations generated from a different aquifer and explicit noise. This exercises fitting and scoring under controlled conditions. Field adequacy requires observations of the system within the intended conditions of use. I read the specification, the Python validation check and the native evidence recorded in the archived [shared CLI plan](2026-12-09-reference-model-shared-command-cli.md). I did not run the scientific cases.
- LHM's verification page describes conservation checks and uses the same verification and validation split. I read it locally. The existing scientific-operator guide already covers the separate question of whether a result changed, and gives a private comparison record. The [design note](../../strategy/2026-12-07-claude-benchmarking-and-validation.md#research-the-guides-draw-on) lists the research sources.

## The work

1. **Objectives and checks.** Write about 500 words in `templates/modules/team-gated/validation.md` using the accepted split. Verification asks whether the code solves the chosen equations correctly. Validation asks whether the model meets the scientific objective under the intended conditions. A result comparison asks whether a result changed. Give the adopter a one-line-per-objective table with objective, check, reference and who accepts a miss. Briefly identify the result reference as an earlier accepted run of the same case. Name the existing optional scientific-operator guide for the full procedure, without a link that requires it to be installed.
2. **Synthetic verification cases.** Offer a menu with the failure each case could expose and one limit on its evidence. Cover analytical solutions, manufactured solutions, conservation or bounds, limiting cases, separate grid and time convergence, relations such as reflection, and comparison with another code. Ask the adopter to choose the smallest case exercising a plausible error, use an independently derived reference, decide the tolerance and its numerical basis before running, and show once that the check can fail under the named error. Give a self-contained version of the closed-recharge case, with zero boundary flow, a known one-day rise and a reversed sign giving a fall. State inputs, units, comparison tolerance and how it was chosen in the guide. Leave graph placement of small known-solution cases to the adopter.
3. **Observational validation.** Ask the adopter to choose conditions, observations, units, metrics and thresholds up front. Say how to report missing samples and, where a cutoff is arbitrary, how the conclusion varies with that cutoff. Keep fitting and judging data apart by a split appropriate to the intended prediction. If there are too few data, report that the fit has not been judged on held-out data. Keep raw evidence and the scientist's acceptance of a poor fit, with their reason, in the private run record. Put only approved non-private facts in tracked summaries. Leave release-note choices to the project. Keep validation runs outside the graph.
4. **Install and offer.** Register `validation` in `install/_scaffold/config.py` as an independent selection. The generic optional-module guidance routes agents to a verified Cairn source. Use the discovery description, the public module list and `install/BOOTSTRAP.md` to expose the offer signals: a scientific-operator guide in use, observation data, or a local comparison command. Add a conditional scientific-operator pointer that makes sense when validation is absent. Use the standard generated inventory and lockfile. Update the Unreleased changelog at closeout.

## Scope check

The accepted proposal supplies the adopter guide and its brief worked case. The new work is descriptive guidance and its packaging. No governing rules, new tool, pass-or-fail gate or graph behavior changes. The reference model supplies evidence for the guide. Separate example projects, modifications to the reference ports and a wider scientific study are outside this pass.

**Scope delta.** The original proposal required an adopter run before closeout. The Maintainer, 2026-12-09: “Plans aren't supposed to have any Maintainer interaction unless some new scope comes up” and “Put deferred items to test benchmarking and validation guides on adopter projects”. The implementation closes on the checked Cairn example. An adopter trial is a separate follow-up on the board.

## Shown working

- Read the full cited works before relying on them. Check relevant claims against the specification, the earlier evidence and LHM's verification documentation. Check the one-day case against its independently derived result and check that reversing recharge fails the same comparison. This is Cairn's implementation evidence. The separate adopter trial will check whether the guide supports work in an adopter project.
- Use `python install/scaffold.py --manifest --config <profile>` with and without the module, then check explicit adoption in a scratch target. Confirm the guide can be selected on its own and that module inventory and lock reflect only the selected guides. Check installer integrity and existing module fidelity coverage. Use the standing claim, link, snippet and neutrality checks under Cairn's Python 3.13.

## Plan costs

Overall coverage is unknown. Recent attribution recovery was partial. 12753 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| archive | gpt-6.2-sol | high | 5 | 128898 | none | unknown |
| closeout | gpt-6.2-sol | high | 5 | 149509.2 | none | unknown |
| review-closeout-and-board | gpt-6.2-sol | high | 19 | 502682 | none | unknown |
| code-review-response | gpt-6.2-sol | high | 9 | 222599.6 | none | unknown |
| implementation-closeout | gpt-6.2-sol | high | 10 | 237016.8 | none | unknown |
| 1-guide-and-install | gpt-6.2-sol | high | 21 | 526370.4 | none | unknown |
| plan-review-response | gpt-6.2-sol | high | 4 | 115042.8 | none | unknown |
| open-plan | gpt-6.2-sol | high | 13 | 268304 | none | unknown |

Commits: 8 before the archive commit (changed the plan or name it).

## Plan review by Codex (GPT-6.2 Sol, Internal) on 2026-12-09

**Verdict: revise.** I read this plan at `9f7e79377`, the accepted proposal, the design note, the install and offer guidance, the scientific-operator guide, the shared groundwater specification and the Python steady and observational tests. I ran no scientific model, installer or test suite.

**Foundations**

1. **What already exists?** The groundwater cases already provide an independently calculated steady or transient answer and a distinct synthetic fit exercise. The optional-module route and scientific-operator comparison record already exist.
2. **Is the arc complete?** The plan needs a concrete adopter handoff and needs to keep its stand-alone selection usable when the operator guide is absent.
3. **Is there a simpler set of changes?** Reuse the existing module mapping, discovery and offer route. A self-contained paragraph and the existing groundwater check can supply the example and its internal evidence.

1. **Keep the offer inside the accepted scope.** Step 4 points to the fresh-install triggered-module precedent. The existing examples in `install/_scaffold/install.py` suppress entries from the generic board, and their corresponding offers live in installed rules. Following both halves adds installer behavior and rule changes that the Decision summary excludes. Use the existing optional-module guidance in `templates/core/dev/agent_collaboration.md` and name the three evidence signals in the module discovery description. Keep the guide discoverable in the verified Cairn source for an adopter with observation data or a comparison command and no operator module. Check the standalone guide and the scientific-operator pointer with the sibling absent. Name the optional module and its purpose in those pointers so they do not lead to missing local pages.
2. **Make the worked case runnable by an adopter.** The source proposal's Evidence section and review response 6 require an adopter run. The plan correctly keeps that check open. Specify who will be asked to run which inputs, once the guide is ready, and what comparison the run record will contain. Put the inputs, units, independent calculation, comparison tolerance and intended fault in the guide itself. An adopter should be able to reproduce the check without receiving the reference-model repository or a separate example project. A Cairn run provides internal evidence. Keep the adopter run credited separately and record a board wait if it is pending after the guide is built.
3. **Use an error the accepted example promises to detect.** The proposal's Evidence section names a reversed sign or a unit slip. The series-resistance check in `reference-model/python/tests/test_steady.py` distinguishes an arithmetic interface rule and leaves those two error classes unexercised. Either add one signed negative control to the same example or use the closed-recharge case already present in that test file. For the latter, zero inflow at both ends, initial head 2 m, recharge 0.25 m/day and storativity 0.125 give 4 m everywhere after one day by the storage equation. A reversed recharge sign gives 0 m. Both values can be derived on paper before running the code. Reuse the existing scientific check for the correct result and show that the comparison rejects the signed error, with a tolerance set before the run.
4. **Carry forward the publication boundary.** Step 3 keeps the raw evidence and acceptance reason private. The proposal also says a tracked summary may carry only approved non-private facts. Include that limit beside the project's choice about what belongs in its release notes.

The guide can stay short and reuse the ten-language references as Cairn's own evidence. I did not check the external literature or re-run the prior reference results. The open acceptance item is the adopter run, distinct from Cairn's existing evidence.

## Plan review response — Codex — 2026-12-09

All four findings are addressed above. The guide will be selectable on its own. The closed-recharge case has an independent answer and directly checks the accepted sign error. Cairn's check and the adopter's run are separate evidence. A tracked summary uses only approved non-private facts.

## Implementation closeout — Codex — 2026-12-09

Commit `4b6b3d4b0` adds the module, discovery and registration. I checked the manufactured-solution procedure and split-sample guidance in the cited works. Both profile manifests behaved as expected. A scratch checkout adopted just the validation guide, and its module bytes, inventory and 59 verified installed hashes matched. The adoption and roster tests passed (2 tests, macOS, Cairn Python 3.13). Scoped claim, prose, link and snippet checks passed. The neutrality gate reported three existing findings in the session-routines document.

I ran the guide's one-day case through the public Python run command using the reference model's own Python 3.13.13 environment. The control was within 1.69 × 10⁻¹⁴ m of 4 m at all eight cells. Reversing the solver's recharge sign in a scratch copy yielded 0 m at all eight cells and failed the unchanged 10⁻⁹ m comparison. I ran no field validation or other language ports.

The adopter trial is recorded under Deferred follow-ups in `dev/PLANNING.md`.

## Code review response — Codex — 2026-12-09

The guide now compares measured refinement to the method's expected convergence rate, says that disagreement can expose translation differences, and asks for observations representative of the intended conditions with their coverage stated. These wording changes address the findings in `ecf7b8b8`. The worked case, installer checks and tolerance are the same. The module implementation is complete.

## Code review by Codex (GPT-6.2 Sol, Internal) on 2026-12-09

**Verdict. Revise three sentences in the guide.** I read product commit `4b6b3d4b0`, the accepted proposal, the shared groundwater specification, the existing adoption case and the implementation evidence at `f45ae3eb`. I also read the proxy-basin section of the cited Klemeš paper. I did not rerun the install or solver.

**Foundations**

1. **What exists?** The optional module registration and adoption case cover each guide independently. The scientific-operator pointer is conditional and the new guide works on its own. The patch adds no public function. The guide declares its promise.
2. **Is the arc complete?** The guide gives the accepted checks and the worked example. The expected head is `2 + (0.25 × 1 ÷ 0.125) = 4` m, and changing the sign gives 0 m. The reported public run and planted fault distinguish them under the same tolerance. The adopter run remains open.
3. **Is there a simpler set?** The existing adoption case adds one module to its parameter list and keeps the existing assertions for every other module. The manifest and scratch install evidence cover package selection and integrity. The findings below need prose corrections only.

1. **Refinement needs an expected rate.** At line 28 of `templates/modules/team-gated/validation.md`, the reader is told to measure a rate but gets no basis for judging it. An implementation that loses an order of accuracy can still show decreasing error. The accepted proposal's Maintainer addition says to check the rate the method predicts. Add a sentence telling the reader to compare the measured rate with the expected order for the chosen method and case.
2. **The comparison sentence reverses the outcome.** At line 30 of `templates/modules/team-gated/validation.md`, change “Agreement can expose translation differences” to “Disagreement can expose translation differences.” Keep the sentence about shared errors.
3. **Match the observations to the intended conditions.** At lines 50–51 of `templates/modules/team-gated/validation.md`, requiring observations “from that system” rules out a representative proxy even for an ungauged target. The cited paper uses similar gauged basins to check geographic transfer and explains the limits. Say that claims about real systems need observations representative of the intended conditions, with the limits of a proxy reported when one is used. [Klemeš, proxy-basin and proxy differential split-sample tests](https://doi.org/10.1080/02626668609491024).

The revision keeps the same module and assurance scope. The internal recharge check supports the worked example. Whether an adopter can set up and rerun it is still unverified.
