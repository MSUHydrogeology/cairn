# Plan: Install content scanning everywhere and offer one security toolset

**Source proposal**: [Security toolset](../../proposals/archive/2026-12-14-codex-security-toolset.md)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: plan security 1a9d24c30 (Codex, 2026-12-14); code usual 30356e074 (Codex, 2026-12-14)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Conventions](../../rules/conventions.md), [Working agreements](../../rules/working-agreements.md)

## Build summary

Install basic content scanning for every project and separate which other tools are on disk from which checks the project has selected.

## What exists

I expanded all six presets in [config](../../../install/_scaffold/config.py). The three scientific profiles already include content. The compatibility presets also include local verification. One includes independent review. A literal list or removal can leave out content. The [fresh CLI](../../../install/_scaffold/cli.py) already shares selection with previews. The [installer](../../../install/_scaffold/install.py) records expected files and renders onboarding, merge slots and the installed inventory. Architecture and doc drift share one Markdown parser through the existing module mapping. Security can use separate sets of destinations with one owner per file. The existing conditional prose renderer can keep optional guide sections off a basic install.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `config.security_modules` | New. Resolve legacy capability names to one optional toolset, include content exactly once and preserve unrelated choices. Reuse the existing install roster. |
| `config.security_settings` | New. Derive checks from the original selection before collapsing names. Retain old duties including absence of local checks. A new full selection alone never authorizes a live check. |
| `config.security_axes` | New. Supply the existing prose renderer with the basic or full guide choice from installed modules and the review and verification duties from selected checks. |
| `capability_install_notice_lines` | Extend the existing installation notice to distinguish files, checks, costs and a superseded opt-out. |

## The work

1. **Resolve once.** In config and CLI resolve the original names after preset, token and override rules. Preserve unrelated unknown-name errors. Always include the required `content-security` files, even with an empty list or former removal. Explain the override. Keep the starter fixed. Keep content out of offers. Replace six optional entries with `security`. Preserve old names as migration inputs. A new selection of the toolset supplies local content verification and review instructions. Enable Python package audit duties only with a configured package. Preserve required-value validation for an explicit legacy Python request. API and website use still requires separate approval. Neither a file nor a policy example confers access.
2. **Keep prior duties.** Store `security.checks` in the generated lock as a sorted list of the original capability IDs, independent of `modules`. An old verifier alone has no applicable local checks. Content scanning still ships and applies to untrusted text. A new full choice includes content, verification and review. Keep the old independent review triggers, settings, Python opt-outs and local check set when translating prior choices. Preserve integrity, clean-install comparison and finalization. Require a record containing only `checks`, a list of distinct recognized capability IDs. Only a genuine legacy lock may omit it. Keep an empty list distinct from damaged data. An invalid record must yield incomplete evidence before any child runs, even after finalization. Share the helpers with the [upgrade plan](2026-12-14-security-upgrade.md).
3. **One install path.** Map the [command plan](2026-12-14-security-commands.md) launcher, minimum core, content, settings, prose tools and guide into the always-selected `content-security` mapping. Mark the Python sources verbatim so the release scan includes them. The optional set adds sweep, [audit, network and verifier](2026-12-14-security-audit-and-verification.md) files, one network engine and inactive policies. Keep the old settings destinations. Render the guide from one source using the same file selection and check-specific review and verification slots for writing, merging and the recorded ancestor. Keep existing module role and local verification slots. Check preview, manifest and actual files against one another. No installation may run a scanner. Keep the tagged inventory digests and retirement records.
4. **Integrate.** Bring the shipped guide and Cairn's instructions together by exact moves and replacements. Cover the old procedures, command names, independent duties, use of untrusted text and optional prerequisites. Update the bootstrap, dependencies, safety, dimensions, onboardings, human docs, profile, generated lock, layout and provenance checks, Unreleased and board. Retain project-specific prose. The companion plans own their code, callers and migration. Coordinate all four before checking the integrated installation. Order commits so an intermediate development tree is never offered for adoption.

## Scope check

Together the four plans deliver the accepted proposal. This plan owns installation and shared doctrine. It adds no language or scanner dependency, remote run, release policy change or new review round. Keep the independent controls and all applicable refusal cases. Revise obsolete assertions about optional content and separate files to check the approved behavior. Preserve narrower Guards and public Promises as each owner changes.

## Shown working

- Compare the six preset summaries, no selection, literal empty list, an obsolete content removal, explicit full selection and old module combinations. Use disposable targets, the real installer, its selected manifest and integrity check. Verify the basic guide has no extra tasks and that a full non-Python project needs no package. Check existing declarations, trigger text and slots in both. A missing required Python target on an old explicit request still stops before writing. Check malformed profiles and the existing collision refusals.
- Run existing graph checks for default security stance, capability installation, modules, scientific starter, notice, upgrade, inventory and integrity as applicable. Run protected checks named in [installer safety](../../../install/SAFETY.md). Coordinate one focused batch across plans. Compare copied tools, run layout, board and prose checks and inspect coverage for missing declarations. Use the companions' independent loader, offline and upgrade evidence. No live service checks or scientific runs.

Keep the release scan of every shipped Python file. Compare API-only and full selections, including each guide ancestor and both required verifier designations under Safety Rule 7.

### Approved Mac graph files

The Maintainer wrote “Approve the listed 40 files on Mac” on 2026-12-14.

Use only the applicable files from the following list for the four Step 32 plans. Run after integration, keeping release-only checks in their existing roster. Count the environment checks as the graph rule directs.

`tests/test_default_security_stance.py`, `tests/test_security_capability_install.py`, `tests/test_module_roster.py`, `tests/test_module_merge.py`, `tests/test_module_merge_lockfile.py`, `tests/test_module_board_offers.py`, `tests/test_notice_install.py`, `tests/test_inventory_digest_contract.py`, `tests/test_verify_integrity.py`, `tests/test_security_lint.py`, `tests/test_security_marker.py`, `tests/release/test_scientific_starter.py`, `tests/release/test_upgrade_module_additions.py`, `tests/release/test_upgrade_removes_retired_files.py`, `tests/release/test_upgrade_lists_old_paths.py`, `tests/test_upgrade_lockfile_path_containment.py`, `tests/test_upgrade_refuses_hostile_project_data.py`, `tests/test_security_stack.py`, `tests/test_security_audit_threshold.py`, `tests/test_security_verification.py`, `tests/test_security_net.py`, `tests/test_api_access_security.py`, `tests/test_web_hosting_security.py`, `tests/test_security_finding_confidentiality.py`, `tests/test_content_scan.py`, `tests/test_check_cairn_content.py`, `tests/test_archive.py`, `tests/test_intents.py`, `tests/security/test_git_read.py`, `tests/security/test_git_read_routes.py`, `tests/release/test_portable_security_sweeps.py`, `tests/release/test_security_check.py`, `tests/unit/test_install_components.py`, `tests/unit/test_upgrade_layout_and_modules.py`, `tests/test_reference_scripts.py`, `tests/test_install_report_slots.py`, `tests/test_onboarding_seed_roster.py`, `tests/test_lockfile_provenance.py`, `tests/test_installer_state_checks.py`, `tests/test_installer_advisory_checks.py`.

I asked to add `tests/unit/test_upgrade_components.py` as the 41st Mac file because the slot fixture still copied the deleted guide. The Maintainer wrote “Don't do it if that's a release test please” on 2026-12-14. I checked `test_graph.py roster release-only`. The file is in the development set. The fixture now checks the same slot with the current command.

## Review outcomes

- Security 1. Taken. Item 3 preserves verbatim release coverage for the baseline.
- Security 2. Taken. Item 3 and the guide comparison distinguish installed files from applicable duties.
- Security 3. Taken. Item 2 defines the record and what happens when it is invalid.
4. Taken, code review 1. The baseline and its companion policy comments direct agents to the content command and the reviewed-residual section of the installed guide. Scoped finalization records the edited policies.

## Implementation evidence

I installed the six presets and checked explicit empty and removal selections. Each kept content. A legacy Python request without its required settings stopped before writing. I compared all 18 new security files with a fresh profile install. They matched, and integrity verified 210 files. Cairn still records its four existing duties. The cutover at `c3a2847ca` removes the separate guides and commands.

## Implementation closeout -- Codex -- 2026-12-14

I used Cairn Python 3.13.13 and the approved list above. Concurrent edits prevented the graph from saving 27 results on the first run. After the fixes I ran `python -B dev/tools/test_graph.py run --retry --new-environment -n 4 --maintainer-approved 29 --files` with the 41 names at `1d4e4fd1a` in a clean linked checkout. The graph selected 29 files. The test report counted 1,615 passes, two skips and two failed assertions. The runner stopped before adding two more files after those failures. I checked the corrected files directly through the graph.

The empty-selection test now distinguishes an optional offer from an assigned task. The verifier test checks the child command after its size argument. The Mac graph passed both corrected files. The [audit](2026-12-14-security-audit-and-verification.md), [commands](2026-12-14-security-commands.md) and [upgrade](2026-12-14-security-upgrade.md) plans record the other results. I did not run the whole graph.

I checked the API-only and full guide selections, their recorded ancestors and the two verifier review designations. All 15 Python files matched their installed copies and were in the 197-file Bandit scan. Layout and Bandit passed. `python -B dev/tools/test_graph.py coverage bfc32c9c9 1d4e4fd1a` reported no missing Promises, incomplete comparisons or new unresolved guards.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-14 UTC was 80.7% (7,187 of 8,902 recorded replies assigned to a plan or proposal). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | gpt-6.3-astra | frontier | 1 | 60193.6 | none | unknown | none |
| closeout | gpt-6.3-astra | frontier | 6 | 406552 | none | unknown | none |
| verification | gpt-6.3-astra | frontier | 130 | 9566387.2 | 822.8 s | unknown | 28 |
| Resolve onboarding baseline failure | gpt-6.1-terra | medium | 8 | 62626.8 | none | unknown | none |
| revision | gpt-6.3-astra | frontier | 23 | 1594028.8 | none | unknown | none |
| code-review | gpt-6.3-astra | frontier | 25 | 1328832 | none | unknown | none |
| code-review | gpt-6.1-terra | medium | 25 | 149680.2 | none | unknown | none |
| implementation | gpt-6.3-astra | frontier | 194 | 17350300.8 | 812.5 s | unknown | 13 |
| plan-review | gpt-6.3-astra | frontier | 43 | 3785049.6 | none | unknown | none |
| plan-review | gpt-6.1-terra | medium | 9 | 41595.8 | none | unknown | none |
| security-review | gpt-6.2-sol | high | 19 | 243002 | none | unknown | none |
| planning | gpt-6.2-sol | high | 9 | 128305.2 | none | unknown | none |
| planning | gpt-6.3-astra | frontier | 41 | 3950014.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-codex-security-toolset.md&#58; decision | gpt-6.3-astra | frontier | 3 | 286339.2 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-codex-security-toolset.md&#58; proposal | gpt-6.3-astra | frontier | 14 | 1191686.4 | none | unknown | none |

Commits: 12 before the archive commit (changed the plan or name it).

## Plan review -- Codex (independent Reviewer) -- 2026-12-14

I found no additional plan finding. I compared the accepted scope with the installer mapping, roster tests and existing conditional rendering. I did not run a fresh install or graph checks; the implementation does not exist yet. The separate Security Review records three findings about scan coverage, duty-dependent rendering and malformed selections.

**Foundations**:

1. **What already exists?** The module mappings in `install/_scaffold/config.py` own the current scanner and verifier files. `install.py` already applies `strip_conditional_regions` and reconciles generated inventory blocks. I searched the default security tests and checked the existing removal case as a positive: it currently demonstrates the opt-out that this plan must reverse.
2. **Is the arc complete?** The plan covers preset and literal selections, one baseline, optional files, settings and documentation. It assigns migration to the companion upgrade plan and execution to the other two plans. The same selection must reach preview, installed files, lock and guide, including its recorded ancestor; the Security Review identifies where the plan needs more detail on that last distinction.
3. **Is there a simpler set of changes, including fewer tests?** The existing renderer and installer can carry conditional guide text without a second installation system. The six preset comparisons and the empty-list, legacy and full selections cover different selection routes. I found no safe cut by reading the plan.
