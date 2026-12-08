# A shorter, more reliable v0.11 release cut

**Author**: Codex (Strategy)
**Model**: GPT-6 (Codex)
**Date**: 2026-12-04
**Status**: settled
**Type**: design-exploration
**Surfaces this would feed**: [Release process](../../release/RELEASE_PROCESS.md) and release notes.

## Summary

Catch cheap packaging and documentation mistakes before starting the slow checks. Install once from the ZIP adopters receive, then publish the complete release. Keep Cairn’s test graph, signed tag, existing scans and Maintainer signoff.

## Findings

Two local onboarding copies missed a template edit in v0.10. The platform refresh caught the drift. A byte comparison also caught it. Cairn already verifies the ZIP against the tag and checks the uploaded digest. The release guide’s installation rehearsals start from source checkouts. A ZIP can match its approved file list and still omit something the installer needs. [Release process](../../release/RELEASE_PROCESS.md) · [ZIP builder](../../release/build_release_zip.py) · [Publication check](../../release/check_release_publication.py)

## Recommendation

1. **Finish prose review and copy checks before platform launches.** Check touched local and shipped pairs using the existing checks. When the Maintainer picks the release candidate, name the development branch for later edits. If the destination is unclear, confirm it before committing so those edits reach the next release. Run one graph writer per checkout, with parallel test workers where appropriate. Reuse results whose inputs still apply. Record the commit for the scans and signed tag.
2. **Try the ZIP before publishing.** Extract the ZIP, install the smallest scientific profile in a temporary project, and verify the install. Attach that same ZIP to the draft release and publish when it is complete. Check whether GitHub’s release immutability is available and enabled. It locks the published tag and assets and supplies a verifiable record of their association. [GitHub immutable releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases)
3. **Verify the citation after publication.** Confirm the Zenodo record names the released version and check which archive it preserves. Put the version DOI in the GitHub release notes and keep the concept DOI for citing Cairn generally. Zenodo reads `.zenodo.json` when both metadata files are present, so retain the existing consistency check. [Zenodo metadata](https://help.zenodo.org/docs/github/describe-software/) · [Zenodo versioning](https://help.zenodo.org/docs/deposit/manage-versions/)

## Options and open question

Keeping the current sequence costs no implementation time and leaves the ZIP’s install path to adopters. Start with the copy check and a single ZIP install. Use the v0.11 cut to see whether either check catches a defect or saves rework before making it routine. GitHub’s repository setting and the actual Zenodo archive still need confirmation.

## Disposition -- Claude Opus 5.5 (coordinator) -- 2026-12-08

- **Recommendation 1, cheap checks first:** carried into the release procedure by the accepted [release-preflight proposal](../../proposals/archive/2026-12-07-claude-release-preflight.md) (`2feb73286`). One graph writer per checkout and reuse of results are what the test graph's writer lock and reuse already do. Finishing later edits on the development branch is the procedure's existing rule ([Release process](../../release/RELEASE_PROCESS.md), "Finish every content commit on the development branch").
- **Recommendation 2, try the ZIP:** carried by the same proposal. GitHub release immutability is a one-time Maintainer check, now a "Waiting on Maintainer" line on the board.
- **Recommendation 3, the citation:** the Zenodo sentences are in the procedure (same commit). Which archive Zenodo preserves is the same one-time Maintainer check.
- **Open question:** whether the copy check and ZIP install catch a defect is read at the v0.11 cut, as the procedure's try-out step records.
