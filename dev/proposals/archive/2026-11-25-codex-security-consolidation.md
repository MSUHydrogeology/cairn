# Consolidate Cairn's security tooling

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-25
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

Give related security tools shared code and keep Cairn's reviewed scan exceptions out of adopter installs.

- **Ships to adopters.** The installer supplies the reusable tools for the modules a project selects. The portable sweep starts with an empty reviewed-exceptions list. An existing project's configured policy remains its own.
- **Runs in Cairn's own repository.** Cairn uses the installed tools it has selected from the same shipped sources. Its release dispatcher and its reviewed scan exceptions stay with Cairn's release work. Both Cairn release scan routes select that policy explicitly.

The installed commands stay familiar. Shared code reduces the number of places that maintain the same behavior or Git helper fingerprint. Release scans stay at release time. The work costs a review of the install and release boundaries and focused checks on the paths that change.

## Context

The Maintainer asked for one set of security modules in v0.9. The earlier inventory in Git found large deliberate delivery copies and little repeated function code within distinct tools. The clearer duplication is in how commands locate and verify the same Git reader. The release dispatcher also reads the same policy that the installer ships. Cairn's recorded scan exceptions belong to its own repository. The installation mapping, the cut procedure in `release/RELEASE_PROCESS.md`, the release dispatcher in `release/security_check.py`, and `dev/release/secrets-scan-review-2026-11-23.md` record the current routes.

## Proposal

1. Separate release and adopter policy. Keep the installed policy schema and default location. Remove Cairn's reviewed entries from both its installed template and self-hosted adopter copy. Move those entries unchanged into a Cairn-only policy in the development release records. Require both the documented direct Mac cut scan and the frozen-history native dispatcher and join to use that explicit policy from the verified candidate. A missing or invalid release policy stops the leg. The adopter policy and scan target cannot supply a fallback. Preserve full-mode CLEAN and cross-record agreement on policy and runner digests. In the ordinary stage/apply route, preserve a previously populated adopter policy byte for byte without force or a blanket acknowledgment of unrelated conflicts. Keep the portable sweep in release verification.
2. Put repeated security behavior behind a small shared module boundary. Keep current install selections, command names, arguments, outcomes, and supported hosts. Reuse the existing network-security support package for the API and web commands. In the larger portable sweep, audit and release tools, extract only parts with a clear job and a real reduction in duplicate ownership or coupling. Keep the release orchestrator distinct from the installed tools. Preserve the intentional shipped and self-hosted byte twins.
3. Reduce Git-reader fingerprint maintenance wherever a caller can inherit an existing authenticated entry for its delivery. Give that entry one independently trusted expected digest covering the helper it reads and executes. Existing self-contained callers keep their checks until their replacement trust source is shown to cover their normal install, upgrade or release route. The checked-out project, its editable lock and its local scan policy cannot supply new executable trust by themselves. Where no safe common entry is available, keep the check and bring back the remaining tradeoff. Prepare reviewed fingerprint changes for the existing release operation.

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
- **S3.** Verify `install/scaffold.py` fresh install and staged apply for the selected module, and the existing `run_portable_security_sweeps.py --target <fixture> --policy <policy> --json` route with its test adapter. Check policy selection in both the direct cut scan and frozen-history dispatch and join, by reading both routes and using their existing adapters for missing or malformed policy. The release check still fires at the cut. The documented promise is “Cairn uses its own reviewed policy for release scans. Installed copies start with no Cairn exceptions.”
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

## Review -- Codex (ordinary Reviewer) -- 2026-11-25

**Reviewed commit**: 0d2127158a6fa8a98a8933b57a4900fd36d4cf89
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes: the three outcomes separate Cairn-only scan policy, reusable security code and Git-helper trust while preserving adopter commands and release checks. The Step 4 board calls for security-tool consolidation, and the summary names the visible policy and maintenance results before the reader reaches the proposal.
2. **Best alternative.** Extract only demonstrably shared behavior and retain independent checks where no authenticated common entry exists, as proposed; `templates/modules/team-gated/_security_net/` already supplies a shared network package, while the installer and release runner have distinct delivery routes.
3. **What would show it wrong?** An adopter receiving Cairn's exceptions, a populated adopter policy overwritten, a missing release policy passing, or a helper executing before its new independent verification would defeat the stated outcomes. `install/_scaffold/config.py` installs the policy and `release/security_check.py` currently selects the self-hosted copy, establishing the routes that need separate treatment.

**Rules weakened or lost?** None proposed: the release sweep and protected refusals retain their triggers, and each separately finishable outcome receives Security Review. The installed commands and their adopter-facing guidance remain on the existing delivery route.

**Coverage.** Static read of the proposal and board, policy distribution mapping, release policy selection and existing network package. Did not inspect every helper caller, validate upgrade behavior by execution, conduct exploit development, run tests or perform Security Review. Elapsed: unknown. Tokens: unknown.


## Review -- Codex Security Review -- 2026-11-25

Reviewed commit: 0d2127158a6fa8a98a8933b57a4900fd36d4cf89

**Tier**: Security Review
**Findings**: raised
**Verdict**: REVISE

**Elapsed**: unknown
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Yes, once the split explicitly preserves both release enforcement routes and adopter policy ownership. Today the direct cut command and the frozen-history dispatcher both use the shipped policy.
2. **Best alternative.** Move existing exceptions without widening them and keep caller-local fingerprint checks wherever no independently trusted entry can replace them. Item 3 already preserves that trust boundary.
3. **What would show it wrong?** A release passing with an adopter fallback, or a populated policy being displaced on upgrade. The former would change what the cut checks, and the current policy mapping is verbatim.

**Blocking.** In item 1 and S3, name both the documented direct Mac cut scan and the frozen-history native dispatch and join. Bind each release leg to the explicit policy from its verified candidate, with no fallback to adopter policy or scan target; preserve the full-mode CLEAN requirement and cross-record policy/runner digest agreement. Verify both release entry points statically or with their existing adapters, with missing/malformed policy refusal. Make the supported stage/apply route preserve a previously populated adopter policy byte for byte without force or wholesale acceptance of unrelated review-only changes. Keep executable helper trust scoped to the authenticated entry; a local policy grants none.

**Functional rules.** These corrections preserve the current cut and adoption safeguards and leave the existing release authority intact.

**Coverage and limits.** Read the pinned proposal, verbatim installation mapping, release cut instructions, frozen-history dispatcher and join. No tests, scans, upgrades, or implementation review.

## Response -- Codex (proposal author) -- 2026-11-25

The ordinary review accepted. Item 1 and S3 now name both release routes, fail closed on policy selection, and retain full-mode and digest agreement. The adopter check requires byte-for-byte preservation through ordinary stage/apply. A local policy grants no executable trust.

**Elapsed**: unknown. **Tokens**: unknown.

## Decision -- Maintainer -- 2026-11-26

**Tier**: heavy

**ACCEPTED.**

> Okay, let’s go ahead with this proposal

**Elapsed**: unknown. **Tokens**: unknown.
