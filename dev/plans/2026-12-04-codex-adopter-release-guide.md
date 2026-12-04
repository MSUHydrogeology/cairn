# Plan: Give adopters a release guide and starter keep list

**Source proposal**: dev/proposals/archive/2026-12-03-codex-adopter-release-module.md
**Status**: awaiting-plan-review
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

Proposed paths:
- templates/modules/team-gated/adopter-release.md
- templates/modules/team-gated/adopter-release-keep.example.json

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
