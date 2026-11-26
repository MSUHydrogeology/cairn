# Consolidate Cairn's security tooling

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-25
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

Give related security tools shared code and keep Cairn's reviewed scan exceptions out of adopter installs.

The installed commands stay familiar. Maintain fewer separate implementations and fewer independently maintained copies of the Git helper fingerprint. Large tools can delegate distinct jobs to smaller modules. Release scans stay at release time. The work costs a review of the install and release boundaries and focused checks on the paths that change.

## Context

The Maintainer asked for one set of security modules in v0.9. The earlier inventory in Git found large deliberate delivery copies and little repeated function code within distinct tools. The clearer duplication is in how commands locate and verify the same Git reader. The release dispatcher also reads the same policy that the installer ships. Cairn's recorded scan exceptions belong to its own repository.

## Proposal

1. Separate release and adopter policy. Keep the installed policy schema and default location. Remove Cairn's reviewed entries from both its installed template and self-hosted adopter copy. Move those entries unchanged into a Cairn-only policy in the development release records. Require Cairn's release invocations to select that policy explicitly from the verified candidate. A missing or invalid release policy stops that release check. An upgrade preserves a populated adopter policy through the existing supported upgrade path. Keep the portable sweep in release verification.
2. Put repeated security behavior behind a small shared module boundary. Keep current install selections, command names, arguments, outcomes, and supported hosts. Reuse the existing network-security support package for the API and web commands. In the larger portable sweep, audit and release tools, extract only parts with a clear job and a real reduction in duplicate ownership or coupling. Keep the release orchestrator distinct from the installed tools. Preserve the intentional shipped and self-hosted byte twins.
3. Reduce Git-reader fingerprint maintenance wherever a caller can inherit an existing authenticated entry for its delivery. Give that entry one independently trusted expected digest covering the helper it reads and executes. Existing self-contained callers keep their checks until their replacement trust source is shown to cover their normal install, upgrade or release route. The checked-out project and its editable lock cannot supply new executable trust by themselves. Where no safe common entry is available, keep the check and bring back the remaining tradeoff. Prepare reviewed fingerprint changes for the existing release operation.

Each independently finishable outcome gets focused verification and a Security Review. Use the reconciled development candidate for implementation when Step 2 and Step 3 overlap a file.

## Rationale

Separating project policy fixes an adopter-facing problem immediately. Sharing the code that really repeats reduces maintenance. The measurements support targeted extraction, with no presumption that large files duplicate one another.

## Alternatives considered

Move every check behind one new command. This adds migration and support work for adopters and risks coupling routine commands to release-only checks. Keep the current tools and merely document where they live. This leaves the policy leak and repeated fingerprint edits in place.

## Documentation / doctrine surface

Update the installed security module guides, installer upgrade guidance, the release guide and affected source-owned Promises and Guards. The old scan review remains historical evidence.

## Evidence / verification plan

### Tests required

Use existing policy, install and release route checks with synthetic data or adapters. Retain a permanent case only for a distinct changed public promise.

### Examples / smoke checks

Show fresh install with empty reviewed exceptions, upgrade with an existing populated policy, and explicit release selection of Cairn's policy. Compare the public paths before and after each extraction. Use focused native checks only when platform behavior changes.

#### Security preflight

- **S1.** The existing authenticated entry supplies executable identity. A policy comes from the chosen install or verified release candidate. The scanned target supplies input data.
- **S2.** The existing policy refusal and fingerprint-delivery cases are the controls. A harmless mismatched helper must be refused before execution wherever its verification route changes.
- **S3.** Verify `install/scaffold.py` fresh install and staged apply for the selected module, and the existing `run_portable_security_sweeps.py --target <fixture> --policy <policy> --json` route with its test adapter. The release check still fires at the cut. The documented promise is “Cairn uses its own reviewed policy for release scans. Installed copies start with no Cairn exceptions.”
- **S4.** Missing, malformed or unverifiable inputs leave the affected leg unpassed. No relaxation of existing offline execution, path or credential controls.
- **S5.** A compromised trusted release or a same-user process able to replace its authenticated entry still exceeds these checks.

### Independent scientific check

N/A. No scientific algorithm or result changes.

## Signals the change is wrong

An adopter receives Cairn's entries, a configured policy is overwritten, an existing refusal disappears, or a Git-reader change still requires the same manual editing across callers now sharing authenticated ownership.

## Scope delta

Preserved. Existing release and protected checks retain their triggers and authority.

## Assurance path

Heavy. The proposal changes installed security defaults, release policy selection and shared executable trust.
