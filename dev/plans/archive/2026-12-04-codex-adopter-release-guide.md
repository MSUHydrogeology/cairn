# Plan: Give adopters a release guide and starter keep list

**Source proposal**: dev/proposals/archive/2026-12-03-codex-adopter-release-module.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-04
**Rules that apply**: dev/rules/conventions.md, dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/planning-board.md

## Build summary

Offer software publishers a short release guide and an editable starter list of files to ship.

## What exists

LHM's releases rule and the modflow_tools release guide and plan-reconciliation rule share a milestone, readiness checks, reconciliation, versioned notes and a Maintainer publication decision. They use different packaging tools. LHM checks its ZIP contents, third-party notices and citation files. modflow_tools checks its built wheel and source archive, maintains a bundled-helper inventory and carries notices. Its release guide has no required citation file. Use common steps and check project-owned citation metadata where it exists. [Cairn's keep-list exercise](archive/2026-11-26-release-zip.md) supplies a worked example for exact release membership.

## The work

- Register optional `adopter-release` through the existing module, manifest, adoption and upgrade paths. Install the guide and an example list together under the module inventory. The adopter copies and edits the list in a project-owned path; Cairn never writes that path. Do not ship a packager, publisher, release record or new install behavior. Keep this module out of generic onboarding offers and presets.
- Guide the adopter through the shared release practices and a small archive exercise. Name the candidate, approved contents, actual archive check, references to excluded paths, notices, existing citation metadata and scoped release checks. Reconcile easy plan and board leftovers without waiving unfinished duties. Give a short agent entry sentence for the shipped README and first user guide page, and have the adopter identify which sections of its rules ship. Keep signing, tagging, pushing and publication with the Maintainer.
- Add a release offer to the attended session-start procedure and existing answer record. Use only bounded reachable local tag names or a dated released version in a checked regular changelog. Read the installed inventory, governing rules and linked or conventional local release guides within the same boundary. Skip linked paths, ambiguous or missing evidence, existing procedures, and prior answers. Count it toward the single module-offer limit and require approval before an answer is written or the module adopted.

The source files are `templates/modules/team-gated/adopter-release.md` and
`templates/modules/team-gated/adopter-release-keep.example.json`.

## Scope check

Issues [#82](https://github.com/MSUHydrogeology/cairn/issues/82) and [#83](https://github.com/MSUHydrogeology/cairn/issues/83) are addressed by the reusable guidance, without shipping any publishing machinery. The guide also covers the archive membership and agent entry requested by [#75](https://github.com/MSUHydrogeology/cairn/issues/75). Doctrine surface: the optional module and its offer in the session skill and offer record.

## Shown working

Use a positive release tag or dated entry, an unrelated tag, an existing release rule in a different documented home and a linked or ambiguous path. Show that each can be assessed without writing or publishing. Exercise explicit module install and adoption via the public routes. Check the manifest and lock, keep an existing project list byte-for-byte, and make a disposable archive using the example to prove it contains the named release files and excludes deliberation and other unlisted files. Name the issues addressed and any remaining scope at closeout. Batch the focused graph checks with the earlier Step 4 work.

## Plan review -- GPT-6.1 Terra -- 2026-12-04

**REVISE.** The offer's tag recognition is underspecified. The accepted decision in `dev/proposals/archive/2026-12-03-codex-adopter-release-module.md` requires a reachable tag matching the project's stated version pattern, or a stable three-part version with optional lowercase `v` when none is stated. The plan says only “bounded reachable local tag names”; an unrelated-tag example does not define which names count. Carry the accepted rule into the work and verify both a matching version and an unrelated or ambiguous tag.

I compared the plan with LHM's releases rule, modflow_tools' releasing guide and release reconciliation rule, and the accepted proposal. Both adopters use a milestone, release checks, plan reconciliation and versioned notes; notices are common, while citation metadata is project-specific. The proposed guide covers those distinctions and the #75 entry and archive slice. I ran no tests or release operations. The separate Security Review covers the install and detection boundaries.

**Foundations**:

1. **What already exists?** Both projects have release practices; the module and offer routes and Cairn's keep-list exercise are reusable.
2. **Is the arc complete?** The plan includes #82 and #83 guidance and the #75 entry and archive work; tag recognition needs the accepted definition.
3. **Is there a simpler set of changes?** Ship the shared guide and editable example through the existing optional module, leaving each adopter's release tools and decisions in place.

## Plan Security Review -- Codex Sol (Security Reviewer) -- 2026-12-04

Use the existing offline Git read boundary, keep the offer separate from approval, and verify the archive against the approved candidate. I read the accepted decision, plan, session skill, Git reader, install mappings and Cairn ZIP checks at `8537427e7`. I did not run probes, project tests or release operations.

1. **Name how the offer reads local evidence.** `templates/skills/_lib/git_read.py` already supplies `run_git`, a bounded offline reader, and `install/SAFETY.md` describes its refusal on unavailable or incomplete object reads. Require a fixed read through the installed helper for tags reachable from the current project commit. Use the accepted version rule on returned names as data, with no command, revision argument or unbounded pattern taken from a project document. Bound the number of files and bytes read for changelog and release-rule detection. Inspect only contained regular files and check parent paths before reading explicitly linked or conventional local guides. A capped, failed or ambiguous read cannot establish that a release rule is absent. The project controls refs, changelog text and link targets. Keep those inputs from directing execution or reads outside the project. Use the existing linked-path case and an incomplete-read case to show abstention without an offer record or install.
2. **Keep the offer, answer and installation as distinct actions.** The current session skill excludes `--drain`, counts one module offer per attended start and requires separate approval to record or install (`templates/skills/session-start/SKILL.md` lines 87–119). State those same limits for the release offer. An installed inventory row, matching tag or answer line cannot authorize adoption or any release operation. Keep both new files in the explicit opt-in mapping with fixed installed destinations separate from the editable project copy. `install/_scaffold/config.py` uses the selected roster to decide which discovery rows appear. Show ordinary unselected installation omits both files, and that the new offer neither writes an answer nor installs the module without approval for that action. Keep the Maintainer's release authority explicit in the guide and example.
3. **Prove what the archive came from and what it contains.** Cairn's builder reads its approved keep list from the independently named committed candidate and checks both archive member paths and their bytes (`dev/release/build_release_zip.py`, `_release_inputs` and `_verify_zip`). The plan's disposable exercise only names membership. Have the source-archive example use the list from the approved candidate and check exact safe regular members and bytes against it. Show a deliberately mismatched member fails even when its path is on the list. Keep the verification of any published asset digest separate from candidate verification, as `dev/release/check_release_publication.py` does in `_archive_proof` and `_check_asset`. The example can demonstrate all local checks without tagging, signing, pushing or publishing anything real.

**Foundations**

1. **What already exists?** The installed Git reader, offer record, module mapping and ZIP example supply the necessary boundaries.
2. **Is the arc complete?** A local signal can reach the offer, explicit adoption and a verifiable example once the plan specifies these checks. The proposal grants no release authority.
3. **Is there a simpler set of changes?** Reuse the existing bounded reader and offer flow, and explain the archive checks without shipping a new release command.

## Plan review response

- Read reachable tags with fixed `for-each-ref` arguments through the installed
  Git reader. Read at most 50 names under a byte and time limit. A stable
  three-part version with optional lowercase `v` qualifies unless the project
  declares a different clear version convention. A dated released-version
  heading can also qualify. Read at most eight relevant regular files and
  at most 64 KiB each, with link-free parents. Treat input as data and stop
  when a required inspection is unavailable, capped or ambiguous.
- Offer only in attended orientation, never in drain. Respect the shared
  one-offer limit and require separate approvals for recording and adopting.
  Fresh unselected installs omit both assets. An adopter's working keep list
  is distinct from the two module assets.
- Read the approved list and regular members from the named candidate commit.
  Compare safe unique archive names and bytes exactly and reject a byte change
  at a valid member path. Verify the downloaded artifact's digest separately
  after publication. Exercise both local outcomes without a real release.

## Implementation checks

A fresh unselected project omitted both assets and the generic offer. Explicit
installation and adoption recorded both assets and passed installed integrity.
The existing project-owned keep list stayed byte-for-byte unchanged. The
installed Git reader returned the version tag and unrelated tag in a disposable
repository, and only the version tag matched. The example archive contained
exactly the three approved regular files from the chosen candidate, excluded
the development file and rejected changed bytes at an approved path.

The module covers readiness and reconciliation for #82 and third-party
notices for #83. It supplies the #75 agent entry sentence and the kept-file
check. Applying that entry to a project's own README and user guide remains
part of adopting the guide. The test did not publish an artifact.

## Code review -- GPT-6.1 Terra -- 2026-12-04

No actionable finding. I read the implementation at `52a262e8`, the guide, keep-list example, installed offer source and the reported install and archive checks. The guide covers readiness and reconciliation for #82, notices and existing citation metadata for #83, and the #75 agent-entry and kept-file slice. Applying its entry to the adopter's own pages remains adoption work.

Walking the offer instructions: a reachable `v1.2.3` or dated released-version heading is evidence when the bounded check finds no existing procedure; an unrelated tag is not. A linked, ambiguous or failed inspection leaves the offer off, as do an existing release rule in another checked home and an accepted or declined `adopter-release` answer. An offer, answer and adoption remain separate actions. This is an inspection of the installed procedure's source, not a live agent assessment. I did not rerun the focused checks or perform a release or remote write.

**Foundations**:

1. **What already exists?** The module mapping, bounded Git reader and shared offer record carry the new guidance.
2. **Is the arc complete?** The reported checks cover opt-in installation, preservation of a project list and candidate archive membership and bytes; real adopters still make and verify their own releases.
3. **Is there a simpler set of changes?** The guide and example reuse existing adoption and release tools without adding a publisher.

## Closeout

Closed #82 and #83 on the approved guidance. #75 stays open for separate
README and user-guide starter placeholders and an automatic adopter archive
check. The shipped module already supplies the entry sentence and the
manual instructions for comparing kept files with the candidate.

## Plan costs

Saved Meter report age 98 min. Overall coverage is unknown. Recent attribution recovery was partial. 8294 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |

Commits: 7 before the archive commit (changed the plan or name it).
