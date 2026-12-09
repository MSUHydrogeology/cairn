# Plan for the verification and validation guide

**Source proposal**: dev/proposals/archive/2026-12-07-claude-validation-guide.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/planning-board.md`, `dev/rules/working-agreements.md`

Proposed paths:
- `templates/modules/team-gated/validation.md`

## Build summary

Ship an optional guide that helps scientific projects check whether their code solves its equations and whether their model is adequate for its intended use.

## What exists

- The [groundwater specification](../../reference-model/SPEC.md#acceptance-cases) shares scientific references across ten languages. Steady resistance checks interface flux against an independent calculation. The recharge parabola illustrates why a case useful at one grid size can be a poor test of convergence. Transient refinement separates spatial and temporal error by making the other error small. Mirroring a pumped domain is a relation that should hold after a known change in the input. Port agreement can expose translation errors, including errors that only one language introduces. All ports share the model specification and can share a mistake in the equations or expected results.
- The [synthetic held-out observations](../../reference-model/SPEC.md#synthetic-held-out-observations) fix the fit using two locations, then check error at six separate locations against observations generated from a different aquifer and explicit noise. This exercises fitting and scoring under controlled conditions. Field adequacy requires observations of the system within the intended conditions of use. I read the specification, the Python validation check and the native evidence recorded in the archived [shared CLI plan](archive/2026-12-09-reference-model-shared-command-cli.md). I did not run the scientific cases.
- LHM's verification page describes conservation checks and uses the same verification and validation split. I read it locally. The existing scientific-operator guide already covers the separate question of whether a result changed, and gives a private comparison record. The [design note](../strategy/2026-12-07-claude-benchmarking-and-validation.md#research-the-guides-draw-on) lists the research sources.

## The work

1. **Objectives and checks.** Write about 500 words in `templates/modules/team-gated/validation.md` using the accepted split. Verification asks whether the code solves the chosen equations correctly. Validation asks whether the model meets the scientific objective under the intended conditions. A result comparison asks whether a result changed. Give the adopter a one-line-per-objective table with objective, check, reference and who accepts a miss. Point to the existing result check in the optional scientific-operator guide for comparisons with earlier runs.
2. **Synthetic verification cases.** Offer a menu with the failure each case could expose and one limit on its evidence. Cover analytical solutions, manufactured solutions, conservation or bounds, limiting cases, separate grid and time convergence, relations such as reflection, and comparison with another code. Ask the adopter to choose the smallest case exercising a plausible error, use an independently derived reference, decide the tolerance and its numerical basis before running, and show once that the check can fail under the named error. Give the accepted short worked case inside the guide. Use the series-resistance idea from the reference model so the expected flux can be derived without the solver and a wrong interface rule gives a distinct value. Explain how a small case can guard a project promise and leave graph placement to the adopter.
3. **Observational validation.** Ask the adopter to choose conditions, observations, units, metrics and thresholds up front. Say how to report missing samples and, where a cutoff is arbitrary, how the conclusion varies with that cutoff. Keep fitting and judging data apart by a split appropriate to the intended prediction. If there are too few data, report that the fit has not been judged on held-out data. Keep raw evidence and the scientist's acceptance of a poor fit, with their reason, in the private run record. Leave public reporting and release-note choices to the project. Keep validation runs outside the graph.
4. **Install and offer.** Register `validation` in the existing module mapping and discovery table as an independent selection. Use the discovery description and scientific-operator pointer to identify its offer signals: a scientific-operator guide in use, observation data, or a local comparison command. Follow the existing triggered-module precedent for the generic fresh-install board offer. Use the standard generated inventory and lockfile. Update the Unreleased changelog at closeout.

## Scope check

The accepted proposal supplies the adopter guide, including its brief worked case and the adopter run as acceptance evidence. The new work is descriptive guidance and its packaging. No governing rules, new tool, pass-or-fail gate or graph behavior changes. The reference model supplies evidence for the guide. Separate example projects, modifications to the reference ports and a wider scientific study are outside this pass.

## Shown working

- Read the full cited works before relying on them. Check relevant claims against the specification, the earlier evidence and LHM's verification documentation. Check that the guide's worked case has an independently derived correct result and that the stated bad case fails the same numerical comparison. The existing groundwater steady test supplies internal evidence. Record the accepted adopter run on the worked case before crediting adopter success or closing the plan. If that run has not taken place, record the open evidence explicitly.
- Use `python install/scaffold.py --manifest --config <profile>` with and without the module, then check explicit adoption in a scratch target. Confirm the guide can be selected on its own and that module inventory and lock reflect only the selected guides. Check installer integrity and existing module fidelity coverage. Use the standing claim, link, snippet and neutrality checks under Cairn's Python 3.13.

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
