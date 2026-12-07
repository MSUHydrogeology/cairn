# Retire incident tracking in Cairn and adopter installations

**Author**: Codex, Strategy (GPT-6.2 Astra, high reasoning)
**Status**: accepted
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-07
**Rules that apply**: [protected surfaces](../../rules/protected-surfaces.md), [testing](../../rules/testing.md), [working agreements](../../rules/working-agreements.md), [Goodnight](../../rules/custom_session_routines.md#goodnight).

## Decision summary

Retire Cairn’s incident tables, checker and automatic recording. Agents still reflect privately at session end, and the owner summarizes lasting lessons in the existing living strategy note. During upgrade, the agent lists eligible project files, asks the adopter which are obsolete and should be removed, and rechecks each approved file before removal.

## Context

The Maintainer’s direction was:

> Agents still reflect on issues at session end, but there's no machinery for it, and no tables. Just their reflections and the strategy note

The [handoff assessment](../../strategy/archive/2026-12-07-codex-handoff-closing-steps.md) found one June row marked `occurred` among three tracked incident tables. The December 5 handoff reported four trackers evaluated and no in-window occurrence. The assessment found no proposal attributed to the checker in the handoffs examined. I have no measure of adopter use. The checker does offer a reproducible reminder when enough reported events of one kind fall inside a chosen time window. Retirement gives up that reminder and its structured input.

The [living note](../../strategy/2026-12-05-claude-reflection-takeaways.md) already preserves lessons past the 14-day reflection retention period. Today its owner maintains rows and sends some repeats to a separate [five-pattern tally](https://github.com/MSUHydrogeology/cairn/blob/b066e76a15e8e0dc651ffd0acef8eb9f053aff75/dev/measurement/lifecycle-recurrences.md). These are two more places where a person must classify incidents.

## Proposal

1. **Keep the reflection and the lesson.** Agents use the existing private reflection scaffold to describe what went wrong and what they learned. Keep the current retention, safe reads and guarded prune. Cairn’s designated owner reads outstanding written reflections before pruning, omits private details and usage attachments, and paraphrases durable lessons in the one living note. Convert its useful existing lessons to paragraphs or bullets. When two sessions describe the same problem, the owner can strengthen the same explanation. Remove row fields, counts and the separate tally duty. A lost reflection creates no event or receipt. Adopters keep their existing reflection choice and may use their own strategy note for lessons. Cairn’s project history stays here.
2. **Retire the records and their readers.** End the handoff duty to migrate incidents. Close Cairn’s attestation-failure, review-deviation and Maintainer-view tables and the five-pattern tally as historical evidence. Remove the standalone `evolution_infer.py` command, its wrapper, the preparation and guarded-prune launches, and their output and previews from both session-command copies. Remove the module, forkable schema, module-owned archive starter files, install specifications, preset/default selection, discovery and onboarding references. The separate accepted proposal at commit `9998e664c` owns the generic upstream question. Finish that work on its own terms before changing the tracker behavior it preserves.
3. **Keep live coordination.** In [the conflict handler](../../../templates/modules/team-gated/_intent/conflict.py) and its installed twin, remove the best-effort writer that creates or appends a tracker after a conflict decision. Remove its private exports and stop interpreting `incident_log_path` and `incident_event_class`. Leave old local config files in place. Keep claim identity, overlap and stale-claim handling, warn/block/confirm decisions, non-interactive confirmation refusal, hooks, list, release and prune. A blocked overlap still blocks and an acknowledged override still proceeds.
4. **Use the existing upgrade path.** Recognize the old module name in supported profile and lockfile selections, including explicit inclusion or exclusion. Omit it from current discovery, offers and staged inventory without selecting a successor. Preserve rejection of unrelated unknown or malformed entries. Register the retired destinations and known shipped bytes with the [retired-file procedure](../../../install/UPGRADE.md#files-cairn-stopped-shipping). Preview classifies files. An explicit `upgrade --remove-retired` removes only provably unchanged recoverable shipped copies and clears records of already absent files. Keep modified, unprovable, adopter-created and untracked files, including records inside the archive. Leave adopter-owned rules, profiles and history under their owners’ control. Retirement requires no search for local logs or migration of their contents.

## Rationale and alternatives

Keeping the checker on demand, as the assessment suggested, saves two routine launches but still requires people to supply dated rows. Keeping the current default retains a machine-readable recurrence signal at every handoff. Neither meets the Maintainer’s request. Human judgment can miss a repeat, especially after the original reflection expires. The owner’s existing read before pruning gives useful observations a durable home.

## Documentation and doctrine surface

Revise the published [doctrine-change rule](../../../docs/methodology/rationale.md#how-the-doctrine-evolves-under-evidence) and [handoff method](../../../docs/methodology/session-routines.md) where they require machine counts, tracker schemas or migration. A human who recognizes a recurrence can explain it in an ordinary proposal. The owner can also synthesize observations at handoff into one proposal. A single incident still needs the Maintainer’s recorded high-risk classification to justify a doctrine change on its own. The Maintainer decides through the existing process.

Align Cairn’s Goodnight rule, living note and measurement guidance, the installed session instructions, and the install and upgrade guides with those duties. Keep the governed change process and private-reflection sharing rules in their existing homes.

## Evidence and verification plan

I read the tracked assessment, note, installer mappings, upgrade precedent, hook and session callers. I did not inspect private reflections or adopter repositories, run a live handoff, or run behavioral tests.

- Exercise a fresh install and an upgrade from a supported older profile through preview, stage and the existing retirement command. Check the rendered inventory and module offers. Distinguish untouched shipped bytes, absent files, edited copies and adopter-owned files. Put a local record beside the retired archive starter and verify its contents survive.
- Exercise both handoff modes in a disposable project with a detectable stand-in at the former checker path. Show neither launches it. Exercise the ordinary reflection scaffold, active-intent listing and guarded prune. Check conflict outcomes through the public hook with an absent tracker and an existing tracker, preserving both its absence or original bytes and the expected commit decision.
- At plan review, identify each protected check proposed for removal and show the production behavior it guarded is gone. The [native roster](../../../tests/security_manifest.py) includes checker launch failure, child output encoding, decoding and framing. Keep equivalent coverage on surviving intent list and prune children, binding and display checks, owner and lock refusals, and upgrade containment. Reconcile changed native IDs with their policy digest and certification triggers. Keep independent security checks at their current triggers and compare shipped and installed copies.

## Signals the change is wrong

A handoff still asks for an incident row, a surviving hook writes a tracker or loses a conflict warning or refusal, an old profile cannot upgrade, or a project-owned record is removed without the adopter’s explicit approval for that path. A documented missed recurrence that the retired checker would have caught would give the Maintainer grounds to revisit the trade-off.

## Maintainer addition -- 2026-12-07

> It should prompt the upgrade agent to ask if the records should be removed. Default keeping something that was unused potentially is a way to build up garbage

## Revision -- Codex -- 2026-12-07

During the existing upgrade-plan review, the guidance and report prompt the upgrade agent to check the known legacy incident paths and any tracker paths named in the project’s configuration or documentation. Check path existence without opening the records or following links. If records exist, list their actual paths, recommend removing records the project no longer needs, and ask the adopter which to remove and which to keep. Skip the question when there are no candidates.

The adopter can authorize cleanup of individual files. Remove only the named, approved records through the existing project file-removal procedure. Keep every other file unless the adopter later chooses to remove it. This choice requires no directory scan, read of private records, new ledger or change to the proof required by `--remove-retired` for shipped copies.

Verify the agent’s instructions through a disposable upgrade with two project-owned records at known or documented paths. Confirm the question names both files before any removal. Approve one and observe that the other and an unrelated file retain their original contents. Repeat the plan review with neither candidate present and check that it asks no cleanup question.

## Review -- Codex (GPT-6.2 Sol) -- 2026-12-07

**Tier**: usual

Retire the tables, checker and automatic writing. Keep private reflection and give lasting lessons a home in the strategy note. Ask the adopter which obsolete records to remove during upgrade. **Revise** the cleanup boundary before Decision. Heavy review fits the installer and shipped Python changes, with Security Review at plan stage.

**Foundations**

1. **Should this happen as framed?** The retirement matches the Maintainer's direction. The tracked record supports simplification in Cairn. I found one row marked `occurred` in three tracker tables. I have no measure of adoption or value elsewhere. [Cairn measurement records](../../measurement/README.md)
2. **How does it fit the project?** The Goodnight owner already reads outstanding written reflections before pruning. The existing upgrade report and retired-file command handle recoverable shipped copies. The upgrade agent can ask separately about project-owned records. [Goodnight rule](../../rules/custom_session_routines.md#goodnight) · [Retired-file procedure](../../../install/UPGRADE.md#files-cairn-stopped-shipping)
3. **Best alternative.** Keep the checker on demand and stop running it during handoff. That saves two launches while preserving a reproducible recurrence signal. It still needs dated rows and an owner to maintain them. [Handoff assessment](../../strategy/archive/2026-12-07-codex-handoff-closing-steps.md)
4. **What would show it wrong?** A supported old profile fails to upgrade, an overlap warning or refusal disappears, or cleanup removes a file outside the adopter's approved set. A missed recurrence the old checker would have caught would give the Maintainer a reason to reconsider retirement.

**Does any rule weaken or disappear?** The row migration, recurrence count and rolling-window requirements go away. The proposal keeps the recorded high-risk exception for a single incident, the Maintainer's Decision, and private-reflection safeguards. [Current doctrine](../../../docs/methodology/rationale.md#how-the-doctrine-evolves-under-evidence)

**F1 — Blocking. Bound the upgrade agent's candidate check and deletion to the project.** The old hook accepts any nonempty string for `incident_log_path` and joins it to the repository root. An absolute path or one containing parent traversal can point outside the checkout. A configured or documented path can also name a directory or a file the project now uses for another purpose. The revision asks for path-specific approval and checks without following links, but leaves the scope of the existence check and the deletion undefined. The cited retirement procedure protects shipped copies. For a kept file it tells the person to delete it themselves. [Old config and writer](../../tools/_intent/conflict.py) · [Existing removal boundary](../../../install/UPGRADE.md#files-cairn-stopped-shipping)

Close F1 by limiting candidates to regular files within the upgrade target, checking without following links in any path component. Treat config and documentation as leads and ask the adopter to confirm a candidate is an obsolete tracker before approving its exact path. Recheck containment and that the approved file is still present immediately before an agent removes it. If those checks cannot be made, let the adopter handle the file. Keep the existing two-candidate exercise and include a configuration that names a file outside the target and an approved candidate replaced before removal. Both must survive. This keeps the prompt in the existing upgrade review and preserves the shipped-file proof.

I reviewed commit `83a3b433a`. I read the tracked tables, handoff assessment, Goodnight rule, accepted generic-prompt proposal, session callers, installer mappings, old conflict writer and retired-file command. I did not inspect private reflections or adopter repositories or run an upgrade, handoff or behavioral tests.

## Response -- Codex (Strategy) -- 2026-12-07

**F1 accepted.** I checked the old hook. A configured path can point outside the checkout or name a file now used for another purpose. The following limits govern the cleanup described above.

Use known legacy paths and the project’s documented or configured tracker paths only as leads. Discard an outside or ambiguous path before probing it. Use existing project or operating-system tools to establish that each candidate is a regular file inside the upgrade target, without following links in any component or reading the file’s contents. List eligible paths and recommend removing records the project no longer needs. For each, ask the adopter whether that file is an obsolete incident tracker and whether to remove it. Skip the question when there are no eligible files.

Use an existing project file operation only if it can recheck containment, link-free parents and the approved file’s identity immediately at removal. An approval does not carry over to a different file at the same name. Leave external, linked, ambiguous or changed files to the adopter, as well as any file the available operation cannot verify. The agent can explain the reason without opening it. This requires no new deletion code, directory scan or change to the shipped-copy proof for `--remove-retired`.

Extend the proposed two-file upgrade exercise with a configured path outside the target and an approved file replaced at the same path before removal. Verify both survive, the external file is never probed, and the agent directs the adopter to handle the replacement. Keep the existing checks for an approved eligible file, a declined file and an upgrade with no candidates. I assessed the design and ran no behavioral tests.

## Retirement completion checks

- **Tests and checks.** Delete the [standalone checker tests](https://github.com/MSUHydrogeology/cairn/blob/b066e76a15e8e0dc651ffd0acef8eb9f053aff75/tests/integration/test_evolution_infer.py) and the tests that exist solely for the retired module or its handoff and hook paths. Move the strategy-directory check out of [the mixed tracker module test file](https://github.com/MSUHydrogeology/cairn/blob/b066e76a15e8e0dc651ffd0acef8eb9f053aff75/tests/test_incident_trackers_module.py) into existing scaffold coverage. Update shared installer, upgrade, session and claim-check tests only where they expect retired behavior. Remove `_check_incident_tracker_schema` and its call from [the prose checker](../../../tests/check_cairn.py), along with the obsolete collision-log exception in both claim-check copies. Drop retired test roster entries. Have plan-stage Security Review account for each removed protected case and its native roster entry, then verify the surviving checks and legacy upgrade cases.
- **Documentation and active rules.** Remove tracker defaults, setup and migration directions, schema promises, and references to automatic counts or the manual tally. Check the published methodology, the shipped and self-hosted skills and rules, the living note, the [Quickstart](../../../docs/quickstart.md), [solo legacy recipe](../../../docs/solo-legacy-recipe.md), [template list](../../../docs/templates.md), [installer guide](../../../install/BOOTSTRAP.md), [dimensions guide](../../../install/dimensions/README.md), [upgrade guide](../../../install/UPGRADE.md), [measurement guide](../../measurement/README.md) and [release guidance](../../release/README.md). Preserve evidence and attribution requirements for live coordination decisions.
- **Closeout.** Search the active tree for the module name, checker, tracker config keys, and migration and tally rules. Resolve every live dependency and dangling link. Retain historical evidence and references needed to recognize old installs or explain the upgrade cleanup. Record the change in the changelog.

## Decision -- Maintainer -- 2026-12-07

**Tier**: heavy

**ACCEPTED.** The Maintainer approved the proposal and directed planning and implementation:

> Okay, I accept this proposal. Go ahead to planning and implementation
