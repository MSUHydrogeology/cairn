# Cairn security strategy

**Author**: Codex (Strategy), Antigravity (Strategy)
**Model**: GPT-6.2 Sol
**Date**: 2026-08-05
**Last checked**: 2026-12-01
**Status**: living
**Type**: living-reference
**Surfaces this feeds**: [Planning board](../PLANNING.md), [security statement](../../SECURITY.md), [installer safety](../../install/SAFETY.md), [release provenance](../../install/PROVENANCE.md), and [upgrade guidance](../../install/UPGRADE.md).

## Summary

Protect adopter projects and the releases they install. Keep the checks small enough that teams can run them and understand the result.

Three limits matter most in practice:

- **An inherited install can look consistent while its origin is uncertain.** The verifier checks installed files against fingerprints in the same project’s lockfile. A fingerprint is a short value calculated from a file’s bytes. That check detects drift. Independent proof that a file came from Cairn needs a trusted source outside the inherited project.
- **Text can still mislead an AI agent.** A scanner can flag known patterns, and display checks can prevent misleading formatting. Ordinary-looking text can still give harmful instructions. Treat project, issue, and tool output as data, and have a person review instructions before trusting them.
- **Signing assumes the Maintainer controls the machine.** A signature ties an exact commit to a key. A program running with the Maintainer’s privileges can affect the checks, so use a trusted machine and keep the key unavailable to candidate programs.

The open v0.9 security work is the closing release evidence and the signed release tag. The [residual register](#live-residual-register) names other risks and when to act.

## Security objective and threat posture

Cairn ships files that an adopter’s AI agents may read as instructions. A compromised release can therefore affect many projects. On Cairn’s own checkout, the Maintainer controls the machine and ordinary write access. Revisit that assumption when another person gains write access, the machine is shared, or the signing key can no longer be kept away while candidate code runs. [Security statement](../../SECURITY.md#the-threat-model-in-one-paragraph)

The installer checks project paths, profiles, lockfiles, and repository settings before use. A person must review a profile before using it to generate instructions. Agents can send material they can read to their provider. Keep credentials, restricted data, and private findings out of Git and away from those agents. [Installer safety rules](../../install/SAFETY.md)

## Design principles

1. Use a source outside the project to establish trust. A trusted release can establish the origin of an unchanged shipped file.
2. Derive scan coverage from the installer’s delivery list and check the actual delivered files independently. That way a mistake in the list need not hide a file from both checks.
3. Stop when required evidence is missing, invalid, or incomplete. An optional scan may report that it could not run.
4. Say who runs each check, when, and what it covers. Mention any omitted files or hosts that affect the result.
5. Use tools to check facts, such as matching bytes or refused writes. People judge scientific assumptions, approve risk, and decide whether work proceeds.
6. Show that a new or changed security check catches one relevant bad condition and accepts the ordinary case. Use focused evidence at change time and run release-specific checks at the cut. [Protected-surface rules](../rules/protected-surfaces.md) · [Testing guidance](../rules/testing.md)

## What Cairn verifies today

### 1. One shared sterile `git` runner for untrusted repositories (`[BND-3 / TRU-6]`)

The shared Git reader lets named tools inspect adopter repositories without handing control to project Git settings. Signing and release tools have separate jobs and controls. Tools load the reader by its path; the install lock and `verify_integrity.py` report a changed copy. Session startup gets its Python binding from Git’s administrative area for the current checkout rather than from a project file. [Safe Git reads](../plans/archive/2026-11-06-safe-git-reads.md) · [Interpreter binding](../plans/archive/2026-10-30-git-interpreter-binding.md)

### Installation and upgrade

The installer checks where reads and writes can go. Upgrade refuses paths into Git’s own data and checks the saved copy used to combine changes. If that copy cannot be verified, upgrade leaves the work for manual review. Lockfile setup refuses linked destination files. Cairn checks its own checkout for symbolic links and Windows junctions, both of which redirect paths. Installer reports escape supplied names so they display safely. [Upgrade guidance](../../install/UPGRADE.md) · [Installer safety](../../install/SAFETY.md) · [Release checks](../release/RELEASE_PROCESS.md#251-checks-to-run)

### Adopter security checks

A stock install can run its content check. Optional local API and web checks stay on the local machine. The API check receives only credentials named by its validated local policy. A clean scan covers the files and patterns it actually inspected. The intent tool reads Claude's agent logs only when the meter's consent file `~/.cairn/meter.json` is enabled. [Dispatcher](../../templates/modules/team-gated/_security/verify/__init__.py) · [Local API credentials](../plans/archive/2026-10-30-api-dispatch-credentials.md)

### Authority, release, and reporting

The Maintainer decides and signs. Reviewers read the committed work. An agent recording a decision quotes the Maintainer’s authorization. Release certification uses saved test graph results from Mac, Linux, and Windows for the selected commit. Separate security checks still apply. Only the release tag is signed. Each code review asks, for every changed test, skip, allowlist, limit or refusal, what could now pass that would have failed before and whether that is intended. Before the tag, an agent reads the release's added skips and removed assertions and reports to the Maintainer. [Signing key](../../SECURITY.md#the-release-signing-key) · [The cut](../release/RELEASE_PROCESS.md#2-the-cut) Adopters can verify a signed release using independently checked key fingerprints. [Agent collaboration](../agent_collaboration.md#development-lifecycle) · [Release checks](../release/RELEASE_PROCESS.md#251-checks-to-run) · [Release provenance](../../install/PROVENANCE.md)

Use private reporting for a suspected vulnerability. GitHub reports that private vulnerability reporting is enabled for Cairn. [Reporting route](../../SECURITY.md#reporting-a-vulnerability) · [GitHub setting](https://api.github.com/repos/MSUHydrogeology/cairn/private-vulnerability-reporting)

## Current release work

Run the closing graph runs on Mac, Linux and Windows once the Maintainer says the release is ready, then sign the release tag with the dedicated key. A check that cannot verify the candidate keeps its result open. At the cut, run a shuffled spot check on each native platform and run Bandit and the portable sweep separately. [Planning board](../PLANNING.md) · [Release checks](../release/RELEASE_PROCESS.md#251-checks-to-run)

## Live residual register

| What could still go wrong | When to act |
| --- | --- |
| **Uncertain install origin.** A local lockfile records expected files and declares where they came from. An advisory about locally changed code uses the source the caller designates. These records leave the origin of an inherited copy uncertain. | When an adopter needs proof, consider an optional comparison of unchanged shipped files against an independently verified release. Keep deliberate local edits visible. Use Zenodo as a fingerprint source only after checking the exact release record. [Provenance](../../install/PROVENANCE.md) |
| **A very large file can stall upgrade.** Merge and layout repair can read a saved ancestor or project file whole. This can consume memory or stop the upgrade. | Act when an upgrade slows or stops on a large input, or when the affected reader changes. Keep the original file available for manual recovery. [Upgrade review](../plans/archive/2026-11-20-defect-arc-b-upgrading.md) |
| **Old profile or lockfile formats can be ambiguous.** A legacy hand-written profile can leave module or team choices unclear. The lockfile reader parses the contents without deciding support for future format versions. | Act on a demonstrated wrong selection, an edit to profile inference, or a lockfile format change. Preserve valid older installs. [Installer configuration](../../install/_scaffold/config.py) · [Lockfile reader](../../install/_scaffold/lockfile.py) |
| **A changing local machine weakens path checks.** Some paths depend on trusted local executables and a stable checkout during verification or use. | Revisit interpreter resolution, the installer’s compatibility loader, or executable lookup when touching the relevant path or when a real failure occurs. Reassess the overall posture if the checkout or signing machine becomes shared. [Documented limits](../../SECURITY.md#documented-residual-risks-consciously-accepted) |
| **The scanner misses some deceptive text.** Look-alike characters and ordinary-looking instructions can escape pattern checks. Very broad matching can also flag legitimate international names. | Extend a rule when evidence shows a meaningful miss and a narrow change can preserve legitimate text. Keep human review of agent-loaded instructions. [Content security guidance](../../templates/modules/team-gated/security.md#content-scanning) |
| **A security test can depend on timing, language settings, or test order.** The process-cleanup check uses a time window. The effect of language settings and test order on current runs is unconfirmed. | Resolve the cleanup test’s timing dependence before using automatic whole-suite parallelism. Recheck the other cases when they recur or their tests change. Keep the release evidence rules for native hosts. [Testing rules](../rules/testing.md) |
| **Discovery and link lists can drift.** A new module could ship a file that a check misses, or its guidance could point to a file an adopter never receives. | Check the actual install, upgrade, scan targets, and links when the affected module changes. Use the existing discovery checks and release archive boundary check. Reuse the current routes until a real mismatch warrants a shared traversal. [Discovery decision](../proposals/archive/2026-10-30-codex-ver-5-coverage.md) · [Release archive plan](../plans/archive/2026-11-26-release-zip.md) |
| **`repo_root.py` runs before the audit's hash check.** The dispatcher now hashes `repo_root.py` before its child (the content scan) starts, so an edited, unrecorded or missing helper is refused there. `security_audit.py` loads the helper at import, before its own preflight, so the audit only detects drift for an edited or unrecorded helper, and a missing one stops the audit at import with no verdict line. | Act when either file list or `repo_root.py` changes, or when a real swap is shown against the audit. Found in the 2026-12-09 content-scan merge Security Review; the dispatcher half closed in the [pin plan](../plans/archive/2026-12-09-pin-repo-root-in-security-checks.md). [Merge plan](../plans/archive/2026-12-09-one-content-scan-tool.md) |
| **Closed 2026-12-09: the content scan loaded `git_read.py` through Python's bytecode cache, so a planted `.pyc` could replace the hashed source.** `content_scan.py` now reads the file and compiles those bytes, as the dispatcher's `_BoundSourceLoader` does, so a cached copy is never read. One test plants an unchecked-hash `.pyc` and shows it does not run. | None open; reopen if a loader of a bound file other than this one is found reading `__pycache__`. Found in the Security Review of the pin plan (S4); fixed by the Maintainer's word "Fix the git_read cached-copy thing". [Plan](../plans/archive/2026-12-09-pin-repo-root-in-security-checks.md) |
| **Python dependency checks leave a native package gap.** The Python advisory check leaves Conda-managed native libraries outside its coverage. | Evaluate a native package advisory source when an adopter needs it and its package and version data can be checked reliably. [Python security module](../../templates/modules/team-gated/security.md#python-audit) |

## Decision test for new security findings

1. Confirm the problem on the affected public path and supported interpreter. Name what could be lost and who is exposed.
2. Use the current plan if it owns the same boundary and checks. Otherwise fix a demonstrated risk, queue it, record when it would matter, or decline it with a reason.
3. Pick the smallest change that protects the asset and preserves the agreed outcome. Verify the refusal and the ordinary path. Ask the Maintainer to decide any reduction in accepted protection.
4. Stop once the boundary holds. Keep a residual only while it describes a concrete risk or an open decision.
