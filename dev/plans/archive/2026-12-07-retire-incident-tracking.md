# Plan: Retire incident tracking and remove the generic upstream question

**Source proposal**: dev/proposals/archive/2026-12-07-codex-retire-incident-tracking.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-07
**Rules that apply**: [protected surfaces](../../rules/protected-surfaces.md), [testing](../../rules/testing.md), [working agreements](../../rules/working-agreements.md), [certifying runs](../../rules/certifying-runs.md).

## Build summary

Remove the generic upstream question first, then retire incident tracking while keeping private reflections, the living strategy note and live work-intent coordination.

The [prompt Decision](../../proposals/archive/2026-12-07-codex-remove-redundant-handoff-steps.md) and the [retirement Decision](../../proposals/archive/2026-12-07-codex-retire-incident-tracking.md) share this plan and its reviews. Each numbered step below has its own implementation commit. Internal and Internal Security Review precede the first implementation commit. Internal code review covers the combined result.

## What exists

I traced the shipped session command, conflict handler and their installed twins. The two session launches call a separate checker. The work-intent hook makes its commit decision independently of its best-effort tracker write. The scaffold maps the tracker module to five destinations. Existing upgrade code recognizes retired names, renders a current inventory, and compares retired files against release and commit evidence. Those routes already provide the decisions this plan needs. I read the committed inputs and the two Decisions. I ran no behavioral tests for plan opening.

## The work

### 1. Remove the generic question while the tracker still runs

In [the shipped session command](../../../templates/skills/_lib/session.py) and [its installed twin](../../tools/session.py), remove the unconditional upstream-filing question from preparation and guarded prune. Correct their comments, the reflection-only completion text, `cmd_session_end` and parser help. Align the shipped and installed session-end skills. Adjust only obsolete question expectations in [the session-mode tests](../../../tests/test_session_routines.py) and [real-command tests](../../../tests/test_session_failsafe.py). Keep both tracker calls, previews, output and errors, owner designation, lock, heartbeats, Meter and both prunes. Keep project-configured reminders, the outward-report duty, screening and approval. Record the positive tracker check below on this commit before step 2.

### 2. Retire the session launches and hook writer

Remove the checker wrapper, both launches and their output, previews and instructions from the session and skill twins. In both copies of the [conflict handler](../../../templates/modules/team-gated/_intent/conflict.py) and its package exports, remove the tracker writer, its private helpers, defaults and reads of `incident_log_path` and `incident_event_class`. Old config keys become inert. Keep the existing claim log and config reader, identity and freshness checks, mode decisions, hooks and diagnostics. Update the shared session, contained-write and intent tests only where they depend on the removed behavior.

The [native roster](../../../tests/security_manifest.py) at `6b2785571` names 11 POSIX cases for the removed child, all under [the binding and display tests](../../../tests/test_session_binding_gate_and_printing_hold.py). These are the exact suffixes after that module’s `::`:

```text
test_a_value_the_project_chooses_is_printed_encoded[evolution_infer_run_failure]
test_child_decoding_respects_utf8_mode[evolution]
test_child_streams_are_framed_and_encoded_through_real_subprocess[0-evolution]
test_child_streams_are_framed_and_encoded_through_real_subprocess[1-evolution]
test_malformed_child_bytes_keep_strict_decode_failure[evolution]
test_raw_child_write_mutant_is_caught_by_real_child_contract[evolution]
test_successful_child_stderr_is_decoded_strictly[evolution]
test_only_a_cr_directly_before_lf_is_folded_in_child_output[evolution-lone-cr-stays-escaped]
test_only_a_cr_directly_before_lf_is_folded_in_child_output[evolution-cr-lf-pair-is-one-line-break]
test_only_a_cr_directly_before_lf_is_folded_in_child_output[evolution-cr-before-cr-lf-pair-stays-escaped]
test_only_a_cr_directly_before_lf_is_folded_in_child_output[evolution-nel-and-line-separator-stay-escaped]
```

Security Review matched all 11 cases to the retiring wrapper and to surviving list and prune guards. Their removal leaves 328 of the original 339 rows, in order, with policy SHA-256 `933294a571c303d0390588dc6bf320c43b33690ca649daea3612fadcd841b0af`. Keep the two real-command interpreter refusals and all surviving binding, display, owner, lock, Meter and prune protections. The contained-write fixture loses only its checker stub. Remove only retired test parameters and branches. Recompute the roster’s policy identity using its existing algorithm, verify the exact ID diff and the [release evidence reader](../../../dev/release/check_release_test_members.py), and preserve every surviving row and independent trigger.

### 3. Retire the module and support older installations

Remove the module’s catalog, default, discovery and onboarding entries, shipped preset references, standalone checker and its self-hosted copy, module instructions and forkable schema. Remove the module-owned archive guide and empty marker from new installs. Preserve the strategy directory and other modules’ measurement homes. Retire schema validation in [the prose checker](../../../tests/check_cairn.py), obsolete tracker exceptions in both claim-check copies, scanner allowances and test-roster entries. Delete the standalone checker tests. Move `test_default_install_scaffolds_strategy_dirs` from the mixed module file to [existing scaffold coverage](../../../tests/test_scaffold.py) before removing that file. Keep both strategy-directory assertions, the public repeat-install check for an adopter edit, and a linked-parent refusal exercised through a live public install that leaves the outside directory untouched. Retire only the self-hosted lock records, template caches and scanner exemptions associated with removed shipped surfaces. Update shared preset, default-security, module addition, onboarding and upgrade fixtures to exercise their surviving promises.

In the [scaffold configuration](../../../install/_scaffold/config.py), derive the known shipped versions of the five module destinations from the local release tags starting at v0.3.0. The six source/destination pairs include both installed checker destinations. Register each released version with its digest and Git provenance under the existing retired-file contract. Account separately for files introduced after the latest tag. Keep the historical [layout catalog](../../../install/_scaffold/layout_catalog.py) rows for older selected revisions that still ship these files. For a current target, omit only the exact retired moves from layout detection, planning and reconciliation. Unrelated layout moves still complete. Only the retired-file procedure can remove shipped copies on this basis. Verify older explicit `modules` lists, `modules_add`, `modules_remove`, preset defaults, lockfile rosters, staged inventories and module offers through the public installer. Recognize only this retired name in addition to existing retirements. Preserve current modules, unknown-name and malformed-roster refusals, renderer verification and ownership checks. Omit the tracker from the current effective and applied lock rosters. Keep the existing profile renamer limited to modules that have a successor. An older profile that only names this retirement remains byte-identical. For a historical layout upgrade, use the module ownership recognized by the trusted selected release through apply. Register the tracker inventory ID with the existing retired-inventory reconciler. Remove an untouched generated block only when it matches a released rendering. Preserve an edited or unverifiable block byte for byte and show the existing notice.

Extend the existing [upgrade guidance and plan report](../../../install/UPGRADE.md#files-cairn-stopped-shipping) to prompt the upgrade agent to ask about obsolete project-owned records. Use static conditional guidance even when the lock never selected the tracker module, since the independent work-intent hook could create a record. Known legacy names, project documentation and tracker settings at the canonical or legacy intent-config location are leads. Before opening any lead source, including project documentation or either intent-config file, use existing safe file operations to establish that the source is a regular file inside the target with no linked path component. Skip an external, linked, ambiguous or unverifiable source without opening it. Treat the names from eligible sources as data. Exclude outside and ambiguous paths before probing. List only regular files contained in the upgrade target, checked without following links in any component or reading contents. Recommend removing records the project no longer needs. For each actual path ask whether this is an obsolete tracker and whether to remove it. Skip the question if there are no eligible files. Use an existing project operation only if it can recheck containment, link-free parents and the approved file’s identity immediately at removal. Otherwise the adopter handles it. No new deletion command, scan or cleanup of unapproved records. Never pass project-owned records to the shipped-file remover. The explicit `--remove-retired` procedure can remove only its proven shipped files and retains its existing recovery rules.

### 4. Close Cairn’s tables and publish the human practice

Retire the three tracked incident tables and the five-pattern tally from the active measurement folder and stop their update duties. Preserve their evidence in Git at the last commit that holds them. Correct live references and point readers who need the historical record to that revision. Cairn’s own checkout has no measurement archive directory. Retain applicable privacy ignores for old local records. Rework the existing [living takeaways note](../../strategy/2026-12-05-claude-reflection-takeaways.md) in place by exact edits. Preserve useful lessons and their existing homes in ordinary paragraphs or bullets. The designated owner reads outstanding written reflections under the [Goodnight rule](../../rules/custom_session_routines.md#goodnight) and paraphrases durable lessons before the existing prune. Preserve the reflection scaffold, retention, privacy and consent rules. No incident entries, counts, migration, loss events or receipts.

Remove tracker duties from the published [handoff method](../../../docs/methodology/session-routines.md) and [rationale](../../../docs/methodology/rationale.md#how-the-doctrine-evolves-under-evidence). A person can recognize recurrence or synthesize observations at handoff into an existing proposal. Preserve the recorded high-risk exception and the Maintainer’s Decision. Keep evidence and attribution for live coordination decisions. Align the installed governing and skill instructions, measurement guidance, install and dimensions guides, quickstart, solo recipe, template list and release guidance named in the accepted proposal. Keep historical references where they explain past evidence. Update the changelog and normal closeout records at their serialization points.

## Scope check

The plan preserves both Decisions. The Maintainer clarified the upgrader’s scope on 2026-12-07:

> If the upgrader needs upgrading to handle module retirement, that is now in-scope. Review it if needed.

Step 1 completes the prompt change on its own commit while the checker remains functional. Steps 2–4 implement its subsequent retirement. No private reflections or real adopter records are inputs to verification. There is no scientific result or release operation in scope.

## Shown working

- **Step 1.** Exercise the preparation and guarded prune public commands in the disposable repository used by `test_real_cli_preparation_preserves_targets_and_user_command_prunes`. Install the real checker and supply two in-window occurred rows of one class from the existing recurrence fixture. Before retiring it, record the visible recurrence from both modes and the absence of the generic question. Verify help, preview and prune behavior. The disposable positive check replaces a permanent test for a removed question.
- **Step 2.** Run the same public modes with a marker-writing stand-in at the former checker path. Verify neither launches it. Exercise reflection scaffolding, real intent listing and guarded prune, keeping owner, lock, binding and encoded output checks. Drive the public pre-commit hook with two live sessions. Verify warn, fresh other-session block, confirmed override, refusal without acknowledgment and non-interactive refusal, unknown ownership warning, stale/own claim behavior and list/release/prune. Use an absent tracker and an existing tracker containing known bytes. Confirm the commit decision and that the hook neither creates nor changes a tracker.
- **Step 3.** Exercise fresh install, old-profile preview, stage, apply and explicit retired-file removal in disposable projects. Verify inventory, offers, known recoverable committed bytes, missing files, modified or unprovable copies and an adopter record beside the archive marker. Through stage and apply, compare old explicit, add and remove profile bytes with their inputs and confirm the current lock roster omits the tracker. In separate projects, remove a generated inventory block matching the released rendering and preserve an edited block byte for byte with its notice. Keep an unrelated unknown module and linked destination as negative controls. Walk through the agent prompt with two project records. Approve one and decline the other. Verify the approved removal or person-only handoff when identity cannot be secured. Use a pre-layout project to prove an unrelated move completes, a retired checker is left to the explicit removal procedure, and a historical target that still shipped the checker moves its installed copy under the selected release’s ownership through apply. Include a work-intents project that never selected the tracker module but has a local record. Check a no-candidate project, an out-of-target configured path and a same-name replacement after approval. The outside target is never probed and both files survive. Also point a config link outside the disposable project and verify the agent never opens its target or uses a tracker name from it. Confirm no record contents are read to identify candidates.
- **Step 4 and combined result.** Search active source, shipped templates, docs, rules, tests, manifests and discovery for retired names, config keys, schema and tally instructions, checking search terms against known positives. Resolve each active reference. Verify remaining matches identify past evidence, supported upgrade compatibility or the historical change. Compare shipped and installed twins, exercise link, claim, snippet and neutrality gates, and verify the note retains its durable lessons with no tables.
- **Assurance.** Run the smallest applicable checks with the Cairn interpreter and the scoped test graph. Record the committed coverage comparison and the relevant independent security checks at their normal triggers. Review the protected-case diff and keep native certification obligations on their existing hosts. Run the combined workflow at the final revision where the earlier evidence does not cover it. Record the commands, results and any limits. Release certification follows the standing release rules.

## Implementation evidence

- **Upstream question, `ab08e3c1f`.** The disposable real-command check ran with Cairn Python 3.13 and passed in 3.24 seconds. The former checker reported two synthetic occurrences in both preparation and guarded prune, and neither command printed the generic question. The test also exercised the preview, active intent read and prune.
- **Runtime retirement, `c7117043b`.** Five files passed 144 scoped cases in 70.89 seconds under Cairn Python 3.13. A temporary executable at the former checker path left its marker absent across both modes. Both native-policy readers accepted the 328 surviving rows, in order, and the exact 11 reviewed removals. The session and intent source copies match their installed twins. A disposable Git hook preserved warn, opt-in block, no-TTY refusal, stale and own claims, and the warning when ownership cannot be established. It never created a tracker or changed existing tracker bytes. The existing macOS terminal opener rejected an actual pseudo-terminal before displaying its prompt. Its code is byte-identical to the baseline. The existing terminal test seam exercised both acknowledgments through the real hook command, and the explicit override passed.
- **Install and upgrade, `f965ad17f`.** Four public v0.10 target shapes passed: explicit modules, module additions, module removals and independent work intents. Current apply kept the old profile bytes and excluded the tracker from the lock roster. Stage and apply removed a released inventory entry and preserved an edited entry. All 21 registered source, destination and digest combinations match released Git templates from v0.3.0 through v0.10.0. Explicit removal handled both checker destinations and missing files and kept modified, unproven and project-owned archive-adjacent files. A v0.7 collaborative install reached the current layout and moved its active tools while preserving the retired checker for explicit removal. A v0.7 tracker-only install staged and applied the checker move to v0.8.0. A v0.7 collaborative install selecting v0.8.0 still refuses ten unrelated old tool destinations, with the same refusal in the pre-removal baseline.
- **Adopter choice.** A disposable walkthrough listed two eligible records without opening them, approved one and declined the other. The operation available in the walkthrough could not safely bind deletion to the approved file, so this choice was left for the adopter. A replacement at the approved path stayed. An empty target, an outside configured name and a linked configuration file produced no question. The walkthrough opened no outside or linked source and probed no outside configured record.
- **Cairn's rules and records, `ab5618150`.** The claim, link, snippet and general prose checks passed for 22 changed Markdown files. Neutrality and whitespace checks passed. Both public install examples show their documented module counts. The living note retains all 16 lessons as prose. The four retired tables remain recoverable at the revision named in the release evidence index. The content scanner found no flags in 197 audited files. The earlier Security Review links to the exact retired test in the v0.10.0 Git tree.
- **Module adoption, `80b93b86a`.** Review surfaced that an edited tracker entry could block an unrelated module adoption even after the regular upgrade. Stage and module adoption now use the same parser and released inventory evidence. Seven focused tests passed under Cairn Python 3.13. Four real v0.10 fixtures adopted a current module before or after ordinary apply with either an untouched released entry or an edited one. An edited entry with mixed line endings and the old file records stayed byte-for-byte. Unknown, duplicate and malformed roster data and a nested unknown marker were refused without writes. The upgrade guide includes the documented legacy coordination-log path, which was eligible in a disposable project with neither incident-trackers nor an intent config.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

The worktree had no Meter binding at archive. Backfilled from this repository's verified main-checkout Meter evidence through archive commit `3d44b5b9d`. Meter reported partial coverage. Test time and agent turnaround are unknown.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| plan-open | gpt-6.2-astra | frontier | 29 | 2057888 | unknown | unknown |
| plan-review | gpt-6.2-sol | high | 10 | 116065.6 | unknown | unknown |
| plan-revision | gpt-6.2-astra | frontier | 7 | 555284.8 | unknown | unknown |
| implementation-prompt | gpt-6.2-astra | frontier | 5 | 478732.8 | unknown | unknown |
| implementation-prompt | gpt-6.2-sol | high | 9 | 227475.2 | unknown | unknown |
| implementation-runtime | gpt-6.2-sol | high | 78 | 1635306 | unknown | unknown |
| 3 | gpt-6.2-astra | frontier | 68 | 5792454.4 | unknown | unknown |
| 4 | gpt-6.2-astra | frontier | 34 | 3296896 | unknown | unknown |
| implementation-handoff | gpt-6.2-sol | high | 15 | 316659.6 | unknown | unknown |
| code-review | gpt-6.2-sol | high | 15 | 313922 | unknown | unknown |
| implementation-claim-check | gpt-6.2-sol | high | 7 | 163601.6 | unknown | unknown |
| closeout | gpt-6.2-sol | high | 10 | 230048.4 | unknown | unknown |
| archive | gpt-6.2-sol | high | 7 | 171341.6 | unknown | unknown |

Commits: 9 before the archive commit (changed the plan or name it).

## Plan review -- Codex (GPT-6.2 Sol, Internal) -- 2026-12-07

**Revise step 3.** The four steps cover both accepted Decisions in the required order. The current installer needs two explicit compatibility rules to carry out that plan.

**F1. Keep old module names where they are evidence.** Apply already rewrites names with successors in the adopter's profile. Its two replacement callbacks index the first result of normalizing a one-name list. Dropping a name with no successor would leave these callbacks with an empty result. Layout planning also normalizes the lock roster before checking whether the module owns an old file. A selected historical release that still ships the checker needs the old owner to complete the move. Specify that current roster consumers drop `incident-trackers`, the profile rewrite stays limited to names with successors, and historical layout uses the owner recognized by the selected release. Extend the planned stage and apply check to compare the old profile bytes and confirm the new lock roster. Carry the historical checker check through apply. [Profile rewrite](../../../install/_scaffold/upgrade.py#L4030) · [Layout ownership](../../../install/_scaffold/upgrade.py#L5034)

**F2. Reuse the existing retirement rule for the generated inventory.** The reconciler refuses unknown module IDs. Removing the tracker from discovery can therefore stop staging an older inventory that still names it. The existing retirement path matches a block against released renderings, drops a match and preserves an edited block byte for byte with a note. Name that path in step 3 and distinguish those two outcomes in the public stage and apply exercise. [Inventory staging](../../../install/_scaffold/upgrade.py#L2628) · [Existing upgrade checks](../../../tests/test_upgrade.py#L3800)

**Foundations**

1. **What already exists?** Current plan, stage and apply share the installed-file upgrade route. Explicit removal already requires shipped-byte evidence and a recoverable project copy. The plan can reuse both procedures. [Retired-file classifier](../../../install/_scaffold/upgrade.py#L804)
2. **Is the arc complete?** Step 1 still checks a real recurrence in both public handoff modes. Later steps remove the writers and readers, keep the private reflection and strategy note, and retain the adopter's cleanup choice. F1 and F2 cover the old data that reaches the currently selected installer.
3. **Is there a simpler set of changes?** Reuse the current layout, inventory and retired-file procedures. Keep the project-owned cleanup as an instruction during plan review and hand off removal when the existing operations cannot identify the approved file at removal.

I read the committed plan and both Decisions at `9df95a8df`, inspected the installer and session paths and checked tagged installer mappings from v0.3.0 to v0.10.0 for the two checker destinations. I used the existing profile rename and the current tracker module as positive controls for those source searches. I ran no behavioral tests or live upgrade and read no private reflections or adopter records.

## Plan Security Review -- Codex (GPT-6.2 Astra) -- 2026-12-07

Revise the upgrade instructions to protect the files from which the agent learns tracker names. The proposed cuts to protected coverage are justified on the conditions below.

**S1. Check the source of a tracker name before reading it.** Step 3 bounds the candidate record, but the agent also has to open project configuration or documentation to find its name. The old hook’s config resolver calls `exists()` and its reader opens the resulting path. A linked config file or parent could therefore expose a file outside the project before the agent has a candidate to check. Apply the same regular-file, in-target and link-free component checks to each source before opening it. Treat a linked, ambiguous or unverifiable source as unavailable. In the planned disposable walkthrough, use a linked config pointing outside and verify the outside file is never opened. [Config reader](../../../templates/modules/team-gated/_intent/conflict.py)

**Protected coverage.** I compared the 11 step 2 IDs with the native policy at `9df95a8df`. Each calls the retiring checker wrapper. Each has a corresponding intent-list and intent-prune case for the launch diagnostic, UTF-8 mode, success and failure output, malformed bytes, raw output, successful stderr, or the four line-ending cases. Removing exactly those 11 leaves 328 of 339 rows in their original order. The release reader’s SHA-256 for those rows is `933294a571c303d0390588dc6bf320c43b33690ca649daea3612fadcd841b0af`. Keep the two native interpreter refusals in the real-command tests, the binding and display tests, and the owner, lock, Meter and prune guards. The contained-write fixture loses only its checker stub. [Native policy](../../../tests/security_manifest.py) · [Release reader](../../release/check_release_test_members.py)

The standalone checker tests go with its executable. In the mixed module tests, archive registration and adoption, default selection and omission, and schema checks go with the module. Move both strategy-directory assertions. Keep repeat-install protection for adopter edits and the linked-parent refusal through a live public install, with the outside directory untouched. In the shared default-security, upgrade and hook tests, change only the retired fixture or expectation. The conflict handler still owns the warning, fresh other-session block, acknowledged override, refusal without acknowledgment, and warning when session ownership cannot be established. Its three recording calls can go without changing those outcomes. [Mixed module tests](https://github.com/MSUHydrogeology/cairn/blob/v0.10.0/tests/test_incident_trackers_module.py) · [Scaffold tests](../../../tests/test_scaffold.py) · [Conflict decisions](../../../templates/modules/team-gated/_intent/conflict.py)

**Foundations**

1. **What already exists?** The retired-file classifier matches the exact source and destination, checks shipped bytes or a verified template rendering, and requires recovery from the adopter’s last commit before removal. Preserve that proof, the historical layout target and unrelated moves. [Upgrade engine](../../../install/_scaffold/upgrade.py)
2. **Is the arc complete?** Step 1 preserves both launches through its positive public check. Steps 2 and 3 cover their retirement and the independent hook writer. S1 closes the remaining gap in the cleanup instructions.
3. **Is there a simpler set of changes?** Keep the agent prompt static. The existing shipped-file remover reads file contents and can remove an empty parent. Use the plan’s handoff to the adopter when there is no existing project operation that can remove just the approved file with its identity rechecked. [Removal contract](../../../install/_scaffold/security.py)

I read both accepted Decisions, the committed plan, the named code and the affected tests. I checked the roster by parsing its literals. I ran no behavioral tests, installer or handoff, and read no private records.

## Response to the plan reviews -- Codex (Implementation) -- 2026-12-07

**F1 accepted.** Step 3 separates current roster normalization, successor-only profile rewriting and historical release ownership. Its public checks compare old profile bytes and the current lock roster and exercise the historical checker move through apply.

**F2 accepted.** Step 3 reuses the retired-inventory reconciler and checks both the removal of an exact released rendering and the preservation of an edited block with its notice.

**S1 accepted.** Step 3 now protects each source before the agent reads it and includes a linked-config check. The adopters’ choice applies only to eligible project-owned records. The shipped-file procedure keeps its own evidence requirements. Steps 2 and 3 incorporate the Security Review’s conditions on the protected tests. I checked both committed reviews against these revisions. Their behavioral checks are due during implementation.

## Code review -- Codex (GPT-6.2 Sol, Internal) -- 2026-12-07

The implementation corrected both installer findings through `80b93b86a`.
One test needs an updated check that it actually exercised the installation.

**F1. A retired inventory entry could prevent adopting an unrelated module.**
At `f965ad17f`, module adoption refused a valid old lock roster that named the
tracker. Ordinary apply removed the old name from the roster, but an edited
entry kept during that upgrade could still stop adoption. `80b93b86a` accepts
the old tracker name and uses the same inventory parser for stage and adoption.
The parser drops a released rendering, keeps an edited entry byte for byte and
refuses invalid markers. The public adoption checks covered adoption before
and after ordinary apply, including edited entries and refusals for malformed
or unknown roster names. [Adoption](../../../install/_scaffold/upgrade.py#L2817) ·
[Shared reconciliation](../../../install/_scaffold/upgrade.py#L2616) ·
[Edited-entry check](../../../tests/test_upgrade_module_additions.py#L422)

**F2. Include the former root coordination log as a cleanup lead.** The
published method named a coordination log under `dev/`. `80b93b86a` adds it to the
upgrade guide. I compared the named leads with the tagged method, module and
hook from v0.3.0 through v0.10.0. All six known names are present. The
disposable walkthrough found the root coordination log in a project with
neither the tracker module nor an intent config. [Upgrade guide](../../../install/UPGRADE.md#project-owned-incident-records)

**F3. Exercise the installed documents without a fixed minimum count.** The
scoped graph reported 299 passing tests and one failure. The high-rigor
profile now installs 14 module documents. The claims test requires 16 and
stops before checking the documents. Check for named expected documents from
a default-on module and a high-rigor module, then run the claims check on
every installed module document. [Claims test](../../../tests/test_claim_check_module.py#L1128)

**Foundations**

1. **What already exists?** The shipped-file remover owns the decision to remove proven Cairn copies. I matched all 21 recorded path and digest pairs across six destinations to tagged install mappings and confirmed their Git provenance. [Retired-file classifier](../../../install/_scaffold/upgrade.py#L803)
2. **Is the arc complete?** The first commit preserves the tracker in both handoff modes. The later changes retire its writers and readers and keep private reflection, live claim enforcement and 16 lessons in prose. The current installer keeps the old tool for explicit retirement. The historical layout test moves it through apply under the selected release's ownership. [Historical layout check](../../../tests/test_upgrade.py#L3622)
3. **Is there a simpler set of changes?** Stage and adoption share the inventory parser and released rendering evidence. The guide uses a conditional prompt for project records and leaves removal with the adopter when file identity cannot be confirmed. [Upgrade guide](../../../install/UPGRADE.md#project-owned-incident-records)

I checked committed diffs, the accepted plan and both Decisions. I compared
the four shipped and installed handoff pairs and confirmed that the native
policy loses exactly the 11 checker cases. All 328 surviving rows keep their
order. I used the implementers' scoped behavioral results and disposable
walkthroughs. I ran no behavioral tests and read no private records. The
existing macOS terminal opener failed in the real terminal exercise. Confirm
and refuse were observed using an injected terminal. A broader historical
collaborative layout run also refused on unrelated paths under both the
earlier and reviewed revisions. Release certification remains due on its
standing hosts.

## Implementation closeout -- Codex (Implementation) -- 2026-12-07

F1 and F2 were closed in `80b93b86a`. F3 was closed in `a6fd32a0`. The
installed-document test checks for one default module and one high-rigor
module by name and still checks the claims in every delivered module document.

The nine-file graph run with Cairn Python 3.13.13 on macOS passed eight files.
The claims file stopped at the old count. The named retry passed all 78 tests
in that file. The committed coverage comparison from `027d857d3` through
`80b93b86a` completed. Its wider selection remains part of standing release
certification. The broader upgrade files were exercised through their
focused cases and disposable public workflows. No release certification ran.

The Internal Code Review in `a37858744` covered the combined implementation
through `80b93b86a`, including the adoption correction and the revised
plan's installer and protected-coverage requirements. The earlier Security
Review link now points to the byte-identical mixed test at v0.10.0.
