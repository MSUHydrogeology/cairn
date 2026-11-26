# Publish a Cairn release ZIP without the development workspace

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-26
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`

## Decision summary

Publish one installable Cairn ZIP for v0.9 that leaves out Cairn's own `dev/` workspace.

Add a small builder and a committed list of what the ZIP includes. Extend the existing publication check to confirm the uploaded ZIP matches the one verified against the signed tag. Readers get the installer, templates, user guidance and examples in a smaller download. We maintain one extra release asset and update its file list when the shipped layout changes.

## Context

The GitHub source downloads carry the full tagged tree. The existing Cairn publication check verifies the Release and the remote tag, but it does not check an attached ZIP. Issue [#94](https://github.com/MSUHydrogeology/cairn/issues/94) requests the ZIP for v0.9. Issue [#75](https://github.com/MSUHydrogeology/cairn/issues/75) identifies the underlying need for a committed list and working entry points when the development folder is absent.

## Proposal

1. Commit `release/keep.json` with exact repository-relative paths and directory prefixes. Include the installer and its dependencies, templates, user and methodology docs, runnable examples, root agent entry, licenses, citation and changelog. Keep only what recipients need to use those materials. Exclude Cairn's root `dev/`, its development-only checks and release machinery. Review the initial list against the installer manifest and public entry points. A template that installs an adopter's `dev/` tree and an example's own project files are valid ZIP contents.
2. Add `release/build_release_zip.py` to build the ZIP with Git and the Python standard library. Require the exact local annotated tag to resolve to the independently recorded full gate commit. Read the list and regular-file blobs from that commit with replacement refs disabled. Refuse unsafe or colliding paths, links, special files and missing, extra or duplicate ZIP members. Compare uncompressed bytes and lengths against the selected blobs. Leave the checkout untouched and write only the requested output. Reuse the existing release-boundary reference rules and fix source-checkout references to omitted material in committed docs before tagging. Retain `AGENTS.md`'s explicitly development-only pointers and distinguish adopter-side instructions from references to Cairn's omitted workspace.
3. Name the ZIP as the recommended download in the release notes and list what it contains. The Maintainer attaches it to the GitHub Release and verifies the signed tag under the existing release procedure. Extend `release/check_release_publication.py` to verify and hash the same local ZIP snapshot. Require exactly one asset with the expected name, uploaded state and a well-formed `sha256:` digest matching that snapshot. The archive match relies on the digest GitHub reports. Preserve bounded reads from the existing GitHub endpoints and refuse missing or ambiguous proof without following asset URLs. Keep GitHub's full repository source downloads available. The v0.10 adopter release module remains separate.

## Rationale

A file list reviewed in Git makes the delivery boundary visible before publication. Comparing the hosted asset's digest with the verified local ZIP uses the existing GitHub API request and avoids a second download. [GitHub release asset API](https://docs.github.com/en/rest/releases/assets)

## Alternatives considered

Use only GitHub's source downloads. That avoids an asset upload but leaves the full workspace in the download. Use only `export-ignore` attributes. Those can shape a Git archive, but on their own they supply no check that the published asset matches the intended selection.

## Documentation / doctrine surface

Update `release/RELEASE_PROCESS.md` for preparation, attachment and verification. Patch affected public links or entry points in `README.md`, `install/PROVENANCE.md` and other kept docs as the boundary check identifies them. Keep existing install and signing authority.

Proposed paths:
- `release/build_release_zip.py`
- `release/keep.json`

## Evidence / verification plan

### Tests required

Extend the existing publication cases for matching, missing, malformed, duplicated or mismatched asset proof. Use one offline builder contract with an independently expected member list and bytes. Check that a wrong gate commit, a changed member and a duplicate member each fail.

### Examples / smoke checks

Build from a disposable checkout of the candidate. Open the extracted ZIP, follow its public entry points, and run the existing installer manifest and a small installation. Check a kept reference to Cairn's omitted `dev/` as a positive control. Run only affected checks.

#### Security preflight

- **S1** The accepted tag and independently recorded release commit supply the source and keep list. GitHub supplies the observed asset metadata only.
- **S2** The offline fixture supplies independent expected files. A changed ZIP member and a wrong hosted digest must both fail their checks.
- **S3** The cut procedure calls the builder and the publication checker. Release notes say “Download the Cairn ZIP for the installer, templates and user guides.”
- **S4** Refuse missing or unsafe paths, unexpected ZIP entries, wrong commits and missing asset proof. Keep the check read-only and on its existing fixed GitHub endpoints.
- **S5** An approved commit can still deliberately keep the wrong material. The reviewed list and existing release sweep remain the controls for that decision.

### Independent scientific check

N/A. This changes distribution of the framework.

## Signals the change is wrong

The ZIP contains Cairn's development workspace, omits a required installer input, contains a broken release entry point, or reports a mismatched upload as verified.

## Scope delta

**Scope delta**: preserved.

## Assurance path

**Assurance path**: high-assurance. One plan covers ZIP creation, the publication check and the release guides. The existing Maintainer-owned cut steps remain release work.

## Review — 2026-11-26

**Reviewer**: GPT-6.1 Terra (Reviewer), independent of the author
**Tier**: usual

The strongest case is a smaller, installable release whose contents and uploaded bytes can be checked against the signed release commit.

**Foundations**

1. **Should this happen as framed?** Yes: the committed list and extracted-install smoke check address the missing development workspace while keeping the existing release authority (`Proposal` 1–3; `Examples / smoke checks`).
2. **What is the best alternative?** Keep GitHub source downloads alone; that avoids another asset but retains the full workspace (`Alternatives considered`).
3. **What would show it wrong?** A missing installer input, broken public entry point, or accepted mismatched upload would defeat the outcome (`Signals the change is wrong`).

**Verdict**: No blocking findings. The summary states the choice and cost; the proposal reuses the publication check and retains its independent expected commit. I found no rule weakened or removed in the proposed prose changes.

**Coverage**: I read the proposal at `38df3f3ad67ab1381f9d9372dbfa2417abce0227`, the proposal template, protected-surface rules, and the existing release process. I did not run tests or inspect the external issue text. The exact keep list, tag handling and reference-check mechanics remain for the plan; the separate Security Review is outstanding.

## Security Review — 2026-11-26

**Reviewer**: Codex (GPT-6.2 Sol), independent of the author
**Tier**: Security Review
**Verdict**: REVISE

**Should this happen as framed?** Revise before Decision. Items 2 and 3 leave the tag-to-ZIP and ZIP-to-hosted-digest rules implicit. The current checker validates release state and the remote annotated tag’s peeled target. The release process reserves signing, and `install/PROVENANCE.md` explains the tag signature’s scope.

Append to item 2: “Require the exact local annotated tag to peel to the independently recorded full gate commit. Read the keep list and regular-file blobs from that Git commit with replacement refs disabled. Refuse unsafe or colliding paths, links, special files and archives with missing, extra or duplicate members. Check uncompressed bytes and lengths against the blobs.”

Append to item 3: “Verify and hash the same local ZIP byte snapshot. Require exactly one asset with the expected name, uploaded state and a well-formed `sha256:` digest matching that snapshot. Preserve the bounded, fixed-host reads and refuse missing or ambiguous proof without following asset URLs. Document that the Maintainer verifies the signed tag under the existing release procedure, and that the archive match relies on the asset digest GitHub reports.”

**What is the best alternative?** Use GitHub’s source downloads if the complete tagged tree meets the distribution need. The proposal identifies the retained Cairn development workspace that makes them unsuitable here.

**What would show it wrong?** Add offline refusals for a different local gate commit, a changed member and a duplicate member, plus duplicate-name and malformed-digest API fixtures. Any verified verdict on those inputs breaks the expected boundary.

**Coverage**: Reviewed `38df3f3ad67ab1381f9d9372dbfa2417abce0227`, the checker, release route and provenance wording. No tests, network or release commands. Elapsed time and token use unknown.

## Response -- Codex (proposal author) -- 2026-11-26

The ordinary review found no blocker. The Security Review's exact-binding
findings are addressed in Proposal items 2 and 3 and the offline refusal
checks. The recorded gate commit establishes the expected source. The same
locally verified ZIP supplies the digest, and GitHub supplies the observed
digest. The existing Maintainer signature check remains the tag authority.
The draft is ready for a Decision. Elapsed and tokens unknown.

## Decision -- Maintainer (scribed by Codex from chat) -- 2026-11-26

**Tier**: heavy

**ACCEPTED.**

> I accept the release zip proposal. Please proceed with that.
