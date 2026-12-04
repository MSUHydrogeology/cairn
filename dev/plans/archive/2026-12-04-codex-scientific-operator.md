# Plan: Ship the scientific Operator module

**Source proposal**: dev/proposals/archive/2026-12-03-codex-scientific-operator-module.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-04
**Rules that apply**: dev/rules/conventions.md, dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/planning-board.md

## Build summary

Give scientific Operators a starter for running supported workflows, keeping a private run record and checking results against a reference.

## What exists

The shipped `OPERATOR.md` sets stops and authority. Project run rules live in `RULES.md`; optional guidance uses the existing module installer, orientation offer and answer record. The [Operator strategy](../../strategy/2026-12-02-claude-operator-role.md) describes the command and notebook patterns from two scientific adopters. The [water-budget example](../../../examples/scientific-minimal/README.md) has a public command with balanced and wrong-result fixtures.

## The work

- Give the root Operator entry a short positive description and route to the optional module when installed. Keep the four existing stops and the release-tree paragraph intact in both copies. Reporting a missing interface is part of operating; code changes, workarounds through internals, and edits to tracked configurations require the development route. Use existing commands and notebooks. Any broader scratch-script use is an explicit project choice under the same limits.
- Ship one optional `scientific-operator` guide through the module mapping and inventory. Put the run-rules starter and run-record examples inside it. The adopter shapes and approves its own operating rules. Use read-only inputs, deliberate config overrides, distinct private outputs, and stop only work the Operator started. Use a supported command for notebook parity when a project provides one; use the established notebook interface for a notebook-only project. No runner or record writer is needed.
- Show developers how to turn a documented workflow into a project-specific command, check its result against the documented example, and use the checked command to write Operator instructions. Operators report missing steps through the development route.
- Give each example a code revision, config stack, input identity, reuse or rebuild reason, run result, independent reference, units, tolerance and allowed differences. Keep sensitive values and raw evidence in the project-approved private run location. Have a fresh reader reconstruct one inherited workflow from non-private evidence, flag a missing or unexplained change and check a notebook result independently. Show how scope, uncertainty and provenance limit a validation claim.
- Offer the guide at any adoption level when existing run rules or a supported scientific command or notebook is known. Reuse the attended session-start offer limit and answer record. Use confirmed facts or bounded local read-only evidence from project rules and directly named workflow documentation. Preserve separate authorization for recording an answer and adopting. Keep the guide out of unsolicited onboarding lists and presets.

The module source is `templates/modules/team-gated/scientific-operator.md`.

## Scope check

Doctrine surface: the Operator entry, shipped run guidance and existing offer procedure. The module grants no additional operating authority. Issue [#19](https://github.com/MSUHydrogeology/cairn/issues/19) remains open for wider scientific governance.

## Shown working

Use existing public install and adopt routes on disposable projects, and verify the manifest and lock. Confirm unselected projects omit the optional guide and the core stops still apply in a release tree without `dev/`. Walk through an attended offer for a documented command or notebook, a weak or linked signal, a recorded answer and drain mode. Exercise the inherited water-budget command once with reference and wrong-result fixtures, keeping scratch outside tracked files. Use one notebook example with a hand-computed expectation and an independent read of the records. Check the edited prose. Batch any affected graph files with related installer and guidance work.

## Plan review -- GPT-6.1 Terra -- 2026-12-04

**REVISE.** The accepted decision in `dev/proposals/archive/2026-12-03-codex-scientific-operator-module.md` requires the rationale for allowed differences as well as the differences themselves, and a fresh reader to reconstruct the inherited-workflow comparison from the allowed record. The plan names allowed differences but not their rationale, and asks the reader to reconstruct a workflow rather than the comparison. Add both requirements to the record and focused evidence; retain the check for an unexplained difference.

I read the plan, accepted decision, Operator strategy, shipped Operator entry and water-budget example. The plan preserves the release-tree stops, avoids expanding authority and keeps #19 open for broader governance. Its notebook and wrong-result checks provide appropriate focused evidence once the comparison record includes the missing rationale. I ran no tests or scientific workflow. The separate Security Review covers the installer and operating boundary.

**Foundations**:

1. **What already exists?** The Operator entry, module and offer routes, and water-budget reference provide the starting points.
2. **Is the arc complete?** The workflow, private record and independent notebook check are planned; the comparison rationale and reconstruction need the clarification above.
3. **Is there a simpler set of changes?** Reuse the supported workflows and existing record and offer procedures; no generic runner is needed.

## Plan Security Review -- Codex Sol (Security Reviewer) -- 2026-12-04

The optional route needs a release-safe pointer, a bounded offer and examples that protect private run files. I read the accepted decision, the plan, both Operator entries, the archive link checker, the session offer rules and the water-budget command at `c11abec48`. I did not run probes, tests or a scientific workflow.

1. **Keep the release stop enforceable and the optional pointer usable.** `dev/release/keep.json` includes `OPERATOR.md` and omits the development tree. The `_check_references` function in `dev/release/build_release_zip.py` allows development links from `AGENTS.md` only. Use a conditional installed-module pointer in the two matching Operator entries that passes the existing archive boundary. Keep the four stops and verify the case where a supported command exists but required approval or a protected check is absent in a release tree. The Operator must stop and ask before executing or substituting an internal command. Installing the guide or copying its example grants no run authority.
2. **Read only enough to make a safe offer.** The release offer already demonstrates capped local reads with contained regular files and parents, and the common answer record admits fixed evidence fields (`templates/core/dev/rules/README.md` lines 119–165). Name the corresponding file and byte limits for the Operator offer. Use confirmed facts or directly named local rule and workflow documents. Skip linked or redirected paths and incomplete evidence. Repository text may describe a supported interface. It supplies neither a command to execute during orientation nor authority to open notebooks, configurations, logs or run outputs to learn whether an offer fits. Use the existing answer format with a short non-private evidence label. Apply the one-offer limit and no-drain rule before reading, and retain separate approval for answer writes and adoption. Manifest and lock entries should name only the optional guide, with no install or adoption write to project `RULES.md`, workflow files or run directories.
3. **Make the example outputs safe before execution and make uncertainty visible.** `examples/scientific-minimal/water_budget.py` defaults to an output beside the example and opens the selected output for replacement (lines 75–84 and 93–105). For both results, show explicit, distinct, previously absent paths in a project-approved private run location. Apply that boundary to notebook copies, generated files and any one-time override as well. An ignored or untracked path alone gives no authority to overwrite it or share its contents. Keep raw inputs, stack values, diagnostics and sensitive identifiers private. A fresh reader receives only approved non-private facts. Compare the intended observations under compatible units and predeclared tolerances, and report missing or unusable evidence as unresolved. Include the wrong result and show that neither run edits an input, the reference or tracked files.

**Foundations**

1. **What already exists?** The release ZIP check, optional installer mapping, shared offer record and supported water-budget command provide the entry points.
2. **Is the arc complete?** The guide must carry those boundaries through the release example, the limited orientation read and the privately stored comparison.
3. **Is there a simpler set of changes?** Reuse the existing mapping and offer rules, and show the protected run and comparison through existing interfaces.

## Plan review response

- Keep all stops unchanged and use a conditional plain-text pointer to the
  installed guide. Check the existing release link boundary and a supported
  command whose required approval or check is missing in a release tree.
- Consult at most three directly named regular documents of at most 32 KiB
  each, confined to the project with no linked or redirected parents. Keep
  evidence as data and do not execute or inspect artifacts to qualify an
  offer. Skip an incomplete inspection. Use a fixed non-private evidence
  label in the existing answer record. The ordinary module mapping installs
  only the guide and leaves rules, workflow files and run locations alone.
- Require a project-approved private output root with fresh distinct paths
  for each command, notebook copy and output. Keep raw data, configurations,
  diagnostics and identifying details private. Use the recorded reference,
  comparable keys and units, and the tolerance set before the run. Missing,
  duplicate or nonfinite required results leave the comparison unresolved.
  Give allowed differences and their rationale. A fresh reader reconstructs
  the comparison from approved non-private facts, flags the unexplained
  difference and leaves any unavailable private evidence unresolved.

## Implementation checks

Explicit selection and adoption into both the starter and project presets
passed the installed integrity check. Unselected installs omitted the guide
and generic offer. The project rules stayed intact. The core Operator copies
match, all existing stops are unchanged, and the entry passed the archive's
reference check with the development tree omitted. The two existing checks for
the rules-folder trigger and shared answer record passed.

Two approved synthetic command inputs covered one matching month. In separate
private outputs, the reference residual was 0 and the unexplained storage
change produced 10, above the 0.5 threshold. The command accepted the reference
and refused the candidate. The notebook executed in an existing Python kernel
and reported the expected mean of 4 mm. Command inputs, the prior output and
the source notebook were unchanged. Both exercises used disposable scratch.

The guide also starts from missing user documentation. It takes a verified
example through a user-facing procedure, a checked command and the Operator's
short run instructions. No new command, notebook runner or reporting tool ships.

## Code review -- GPT-6.1 Terra -- 2026-12-04

No actionable finding. At `6c9416a3` the guide takes a documented example through a checked command to operating instructions; if user documentation is missing, a developer and Maintainer first establish it from an approved example. The original Operator stops remain, including a release tree with a supported command but missing required guidance, approval or protection: stop and ask. The guide does not grant authority to run or edit tracked files.

Independently reconstructing the approved synthetic record gives `100 - 30 - 20 - 40 - 10 = 0` mm/month for the reference and `100 - 30 - 20 - 40 - 0 = 10` for the candidate. The latter exceeds the predeclared absolute tolerance of 0.5 mm/month; the changed storage input has no recorded allowance, while different output filenames are allowed to preserve the reference. The notebook mean is `(2 + 4 + 6) / 3 = 4` mm; a missing sample leaves the comparison unresolved. These calculations use the supplied non-private record, not an independent rerun of the inputs.

Walking the offer instructions, confirmed run rules or a directly documented command or notebook can qualify; a weak or linked signal, prior answer, drain mode or unattended start does not. Recording an answer and adopting remain separately authorized. I assessed the reported installation and scientific checks without repeating them. Issue #19 remains open for broader scientific governance.

**Foundations**:

1. **What already exists?** Supported workflows, the Operator stops, module mapping and shared offer record carry the guidance.
2. **Is the arc complete?** The guide connects missing user documentation, a checked interface, run rules and a private comparison; actual projects must supply their own authority, reference and evidence.
3. **Is there a simpler set of changes?** Reuse the existing interfaces and records as implemented, without a generic runner.

## Closeout

The independent review found no remaining issue. Include the affected
Operator files from `6c9416a3` in the next related installer and session-skill
graph batch. The broader [scientific-governance issue](https://github.com/MSUHydrogeology/cairn/issues/19)
remains open.

## Plan costs

Saved Meter report age 116 min. Overall coverage is unknown. Recent attribution recovery was partial. 8294 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |

Commits: 7 before the archive commit (changed the plan or name it).
