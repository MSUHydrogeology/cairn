# Review architecture from the top down and describe it from the bottom up

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-15
**Reviews**: none yet
**Rules that apply**: [Conventions](../rules/conventions.md), [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Teach the Architecture module to ask whether a person can understand the project by browsing its folders, then build a bottom-up description of what the code actually does.

Use the two views together to recommend a better home for a responsibility or explain why it should stay. Apply the same method to tests. Keep the existing review schedule, five lenses, and tools.

## Context

The [review frame](../../templates/modules/team-gated/architecture_review_template.md) already calls the review top-down. The [agent guide](../../templates/modules/team-gated/architecture-review.md) asks agents to trace related workflows, find duplication, and weigh the costs of a change. An agent can do all three and still miss a whole subsystem hidden behind a single filename.

For example, at `5ed98c181`, Cairn’s Security folders separated content scanning, verification, and the sweep. Inside the sweep folder, the package initializer held 3,831 lines, including scanner compatibility trials and a Windows worker. The grouping made sense at the first level. At the next level, a maintainer could no longer see where to work.

## Proposal

Revise the existing method in place. At a scheduled review, survey the whole project, including unchanged code, tests, notebooks, and jobs. For an ordinary edit, apply the method to the affected area and its closest relative. Let the agent surface a problem before the Maintainer names it.

### Top down — where would someone look?

Begin with the results people need and a real change they might request. Inspect the directory tree before searching for a symbol. Predict where someone would make the change and where they would look for its tests.

| Level | Ask |
|---|---|
| Project | Can a newcomer identify the main capabilities and where to start each one? |
| Folders and packages | Do related responsibilities live together? Does the entry point show how the work proceeds? |
| Modules | Can a person find a job by name? Can an agent edit it without reading several unrelated jobs or chasing many tiny files? |
| Functions and reuse | Who owns each decision? Do other callers repeat it? Which differences in inputs, units, permissions, or failure handling justify keeping separate implementations? |
| Tests | Where is the public Promise checked? What other behavior must run to check it, and why? |

Treat size and file counts as clues. A long table can be easy to navigate. A short dispatcher can hide unrelated work behind a misleading name. Let each project choose a useful scale.

### Bottom up — what does the project actually do?

Start in the lowest relevant directories. Read source, public Promises, and the checks that exercise them. Describe what each file contributes, what it consumes and produces, who calls it, and where it can fail. Combine the file descriptions into a short account of each directory’s job. Work upward through the parent folders until the reader can explain how the project delivers its results.

Keep the description of the present system separate from proposed improvements. Follow calls across directories, including dependencies that contradict the apparent grouping. Use existing READMEs and Code Map’s outline and callers as leads. Verify them against the source. Identify omitted or unresolved paths. Include a concise description in the existing assessment, with pointers to the evidence. Reuse descriptions that still hold. Intermediate notes can stay temporary.

### Reconcile the views

Trace two related workflows from entry to result. Compare the predicted and actual homes of one change and its tests. A mismatch may call for clearer names, moving a decision, sharing an operation, or correcting the reviewer’s assumption. Replay a recent edit and one plausible next change under the current and proposed structures. Name the files, callers, tests, migration costs, and uncertainties that matter. Include what should stay together and why.

For example, extend the guide’s weather station example. A station folder suggests that adding a station means changing one reader. Reading upward shows that a plotting notebook and a batch comparison each set the time zone and match observations to model hours. Both require a full model run to check one missing hour.

A first guess might put all time handling in one helper. A daily total and an instantaneous observation have different meanings. Keep time interpretation with each reader. Share the matching operation only for inputs with the same meaning and units. Check an unmatched hour with two observations and a small model series. Retain the checks that the notebook and batch job pass the correct units. A lone reader with one clear job can stay as it is.

## Rationale

The directory view shows what a maintainer can discover. The bottom-up account exposes real dependencies and explains what a move must preserve. [Google’s Elephant–Goldfish bootstrap](https://github.com/google/elephant-goldfish-model/blob/main/docs/getting_started.md#bootstrapping) also builds descriptions from leaf directories to the root. Cairn can use that reasoning in the existing assessment without maintaining a README in every folder.

## Alternatives considered

A directory diagram alone would have missed the sweep. Starting with similar functions alone can miss a unique operation in the wrong place. Generating a second documentation tree adds upkeep every time code moves.

## Documentation / doctrine surface

Update the shipped guide, its editable assessment template, and the current-shape guidance in [Cairn’s own assessment](../measurement/architecture_review.md). Preserve project edits, historical assessments, review triggers, and linked headings. Keep local measurements out of shipped examples. No new review ceremony, tool, mandatory file layout, or dependency on the test graph or Meter. The separate test reorganization remains v0.13 work.

## Evidence / verification plan

Walk the revised guidance against the station example, a coherent small project, and Cairn’s sweep without first naming the structural problem. Check whether an agent can explain how the system works from the leaves up, locate a surprise, and justify a change or keeping the design. Try a routine edit with Architecture alone. Check the installed guidance and preservation of an edited assessment in a disposable upgrade. Run the prose gates. Add no wording tests.

## Signals the change is wrong

An agent can complete the review by listing files, ranking similar functions, or drawing an ideal tree without explaining the current one. A routine edit requires a whole-project review, a file length mandates a split, or an adopter loses its assessment.

## Scope delta

Preserved.

## Review -- Codex -- 2026-12-15

**Tier**: usual

Predicting where a change belongs before reading the code lets a reviewer discover a hidden responsibility even if nobody duplicated it. I checked the guide, assessment frame, and prior Decision against `a9a15bcb1`. At `5ed98c181` I counted 3,831 lines in the sweep initializer and found the Windows worker source and compatibility command there. I did not run an install or measure navigation time.

1. **Keep ordinary edits local.** Lines 25 and 43–45 can send an agent up to the project root and into the assessment on every edit. The [accepted guidance](archive/2026-12-14-codex-architecture-guidance.md#proposal), step 5, allows a light change without a separate record. Reserve the project-wide account and assessment update for scheduled and release reviews. For an ordinary change, stop when the affected paths and relevant shared decisions are explained. Use the existing work record or raise a wider finding directly.
2. **Allow the first working path to stand alone.** The guide triggers review at that point (line 25). Line 49 assumes two workflows and a prior edit. When either is absent, trace the available path and its test, then try the proposed variation. Check this case in the small-project walkthrough.

**Foundations**

1. **Should this happen as framed?** A prediction makes discoverability testable. Include test organization itself. At `5ed98c181`, `tests/release/test_portable_security_sweeps.py` houses both candidate checks (line 2837) and Windows timeouts (line 3130).
2. **How does it fit the project?** The existing five lenses and editable assessment can hold the comparison.
3. **Best alternative.** Add only the prediction to the existing workflow replay. It costs less reading but may miss unrelated jobs.
4. **What would show it wrong.** An agent can list every file yet cannot name the check protecting a requested change.

**Does any rule weaken or disappear?** None proposed. Preserve the light-change exception above.
