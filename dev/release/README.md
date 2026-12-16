# Cairn release procedure and evidence

<!-- promises: Points to Cairn's release procedure and indexes retained release evidence, its Consumer results and release scan policy, and the exact Git snapshot for historical measurement records. -->

Use the [release procedure](RELEASE_PROCESS.md) to cut a release. Its release-specific tools live beside it. The [evidence index](evidence/graph-evidence/README.md) points to retained test-run records.

Cairn’s [quality checker](../tools/quality_check.py) checks layout, documents, neutrality, and redundancy. The [consolidation review](../measurement/consolidation-review.md) records the decisions on its findings.

## Retained records

- `evidence/graph-evidence/` contains the platform run reports and index used by the release check.
- `evidence/certification-run-2026-11-12-per-file.csv` and its note, plus `evidence/certification-run-2026-11-19.md`, preserve earlier release-check results cited by current deliberation.
- `gitleaks-version-support.md` is the verbatim evidence ledger that Cairn's version-support test reads. Its historical review cites the original path.
- `evidence/secrets-scan-trial-2026-11-22.md` and `evidence/secrets-scan-review-2026-11-23.md` preserve the scan evidence and review used by the release procedure.
- `evidence/v0.10.1-publication-metadata-2026-12-10.md` records the public v0.10.1 release and Zenodo metadata and archive comparison.
- The v0.12 sweep records retain the working number v0.11.1 in their filenames. The [December 13 sweeps](evidence/v0.11.1-sweeps-2026-12-13.md) record the first fixes and findings for the Maintainer.
- [December 14 sweeps](evidence/v0.11.1-sweeps-2026-12-14.md) cover the later tool moves, test reductions, upgrades and Meter recovery.
- [December 15 Sweep A](evidence/v0.11.1-sweep-a-2026-12-15.md) reads the docs against the release under the revised Sweep A.
- `portable_security_policy.json` contains Cairn's reviewed exceptions for its release scans. The optional adopter module ships its own empty default, which Cairn's own tree keeps at `dev/.cairn/portable_security_policy.json`.

## Historical snapshot

The 48 untracked measurement files are historical. Their exact source snapshot is commit `1cb85334594308d6b3c7afc3fd35f6fbbd1ae237`, before this move. Retrieve a file without checking out the old tree with:

```sh
git show 1cb85334594308d6b3c7afc3fd35f6fbbd1ae237:dev/measurement/<path>
```

Replace `<path>` with its path below `dev/measurement/`. The 48 files comprise nine other root notes, all nine files under `archive/`, and all 30 files under `ceremony-scripts-2026-10-28/`. They remain in the local checkout and are no longer tracked. The measurement README, the Windows native rerun cited by the architecture review, and `queued-issue-drafts.md` remain tracked.

The later incident records are preserved in Git. Use the same command with revision `f965ad17f30a95018d76c4d0640f661aa7f476f5` and the filename `attestation-replay-failures.md`, `maintainer-view-misses.md`, `review-floor-deviations.md` or `lifecycle-recurrences.md`.
