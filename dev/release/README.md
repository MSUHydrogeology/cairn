# Cairn release evidence

<!-- promises: Indexes Cairn's retained release evidence, its Consumer results and release scan policy, and the exact Git snapshot for historical measurement records. -->

This directory holds the release evidence and active records that a release
reader still needs. Keep their bytes unchanged when moving them.

## Retained records

- [Consumer release record](consumer.md) keeps the post-tag decisions and progress across releases.
- `certification-evidence/` contains the platform run reports and index used
  by release certification.
- `certification-run-2026-11-12-per-file.csv` and its note, plus
  `certification-run-2026-11-19.md`, preserve earlier certification results
  cited by current deliberation.
- `gitleaks-version-support.md` is the verbatim evidence ledger that Cairn's
  version-support test reads. Its historical review cites the original path.
- `secrets-scan-trial-2026-11-22.md` and
  `secrets-scan-review-2026-11-23.md` preserve the scan evidence and review
  used by the release procedure.
- `portable_security_policy.json` contains Cairn's reviewed exceptions for
  its release scans. The optional adopter module ships its own empty default.

## Historical snapshot

The 48 untracked measurement files are historical. Their exact source snapshot is
commit `1cb85334594308d6b3c7afc3fd35f6fbbd1ae237`, before this move. Retrieve a
file without checking out the old tree with:

```sh
git show 1cb85334594308d6b3c7afc3fd35f6fbbd1ae237:dev/measurement/<path>
```

Replace `<path>` with its path below `dev/measurement/`. The 48 files comprise
nine other root notes, all nine files under `archive/`, and all 30 files under
`ceremony-scripts-2026-10-28/`. They remain in the local checkout and are no
longer tracked. The live incident ledgers
`attestation-replay-failures.md`, `maintainer-view-misses.md`, and
`review-floor-deviations.md`, the measurement README, the Windows native rerun
cited by the architecture review, and `queued-issue-drafts.md` remain tracked
at their current paths.
