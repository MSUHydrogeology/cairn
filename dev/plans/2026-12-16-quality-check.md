# Plan: Cairn quality check

**Source proposal**: dev/proposals/archive/2026-12-16-codex-test-support-and-tools.md
**Status**: ready-to-implement
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-16
**Reviews**: plan usual 29880f5cf (Terra, 2026-12-16), plan security 13da2eae1 (Sol, 2026-12-16)
**Rules that apply**: [Testing](../rules/testing.md), [Conventions](../rules/conventions.md), [Protected surfaces](../rules/protected-surfaces.md)

## Build summary

Consolidate Cairn's document, layout, neutrality and redundancy checks behind one local command.

Proposed paths:
- `dev/tools/quality_check.py`
- `dev/tools/_quality_check/`
- `dev/release/quality_check_exceptions.json`

### Parallel work and shared files

All six plans can start together. This plan coordinates the final changes and carries the proposal costs. Each owner updates the tests, Guards, and Promises for its own changes.

| Plan | Owns | Handoff |
|---|---|---|
| [Prose counts](2026-12-16-prose-counts.md) | Prose, installer, retirements, claim-check, and tool guides | Supply the count interface before this plan removes the local scripts. |
| [Graph hosts](2026-12-16-graph-test-hosts.md) | Graph, seven file declarations, waiver removal, and graph guide | Give the reference plan the Python syntax and this plan the upgrade instructions. |
| [Security manifest](2026-12-16-security-manifest.md) | JSON, independent reader, Consumer, protected rules, and graph port fixture | Confirm the old and new manifest formats for Cut Step 6. |
| [Test support](2026-12-16-test-support.md) | Fixtures, obsolete launchers, dependencies, and environment rules | Remove the first two root exceptions before this plan removes the last two. |
| [Reference verification](2026-12-16-reference-verification.md) | Reference command, guide, and callers | Supply the new invocation. |
| Quality check | Local checker, Quickstart, shared guides, and integration | Combine all five handoffs before graph testing. |

## What exists

`tests/check_cairn.py` composes the packaged readers and checks checkout layout. `dev/release/quality_gate.py` already dispatches neutrality and redundancy. Reuse their checks and the installer's mappings, preset expansion and checked Git reader. Keep their diagnostics and exceptions rather than introducing a second scanner. `dev/tools/prose.py` loads packaged readers. The separate counts plan supplies its count reader before this plan removes the old local scripts.

**Planned symbols.** Group the existing helpers by job. Record any additional public names in a revision.

| Symbol | Job |
|---|---|
| `quality_check.main` | Moved and extended entry: Promises: dispatch selected checks and return failure when a required check fails. |
| `quality_check.run_gates` | Moved and extended entry: Promises: run requested checks against the supplied root and collect findings. |
| `quality_check.Finding` | Moved entry: Promises: represent one check finding with its severity and location. |
| `quality_check.GateReport` | Moved entry: Promises: collect findings and expose whether a required check failed. |
| `check_layout`, `repo_root` | Move. Resolve the real checkout and report incomplete inspections, unsafe paths, and ownership errors. |
| `root_count_shapes`, `root_count_errors` | Move. Detect parent-counting root discovery and report missing or stale exceptions. |
| `check_tree` | Move. Check the named documents, preserving their source paths and diagnostics. |
| `Flag`, `Result`, `ReviewIdWarning` | Move. Keep actionable findings distinct from review advisories. |
| `_check_documents` | Reuses document logic: route selected files to the shared readers and Cairn-specific checks. |
| `_check_preset_count` | New adapter: compare the Quickstart marker with the installer's expanded preset. |
| `_run_neutrality`, `_run_redundancy` | Move existing checks: scan public text and compare documents and Python references. |

## The work

Move the dispatcher to `dev/tools/quality_check.py`. Rename the policy file to `dev/release/quality_check_exceptions.json`. Split `tests/check_cairn.py` by job under `dev/tools/_quality_check/`. Bind imported helpers and installer code to the checker’s own delivery.

For named files, use `path_has_link` and the shared file reader to check containment and each component before resolving or reading. Preserve rename advisories, source paths, document exceptions, diagnostics, and opt-in external links. Skip the full layout walk. For full integrity, check layout first. Fail if any tracked file, including an archive, cannot be inspected for home paths.

Layout checks installer destinations separately from exact local tool ownership. Reject tracked and local symlinks, Windows junctions, guessed roots, incomplete inspections, missing or unused ownership, and unowned or doubly owned files. Keep the checker and package out of installer mappings and `dev/release/keep.json`. Retain document comparisons, Python reference checks and callback exceptions in redundancy.

Keep coverage in `dev/release/security_check.py`. Include the new launcher and every Python source under its package in Bandit’s targets. Update the independent on-disk comparison in `tests/test_security_lint.py` and related controls in `tests/release/test_security_check.py`. Keep the scan at its existing trigger.

Give the Quickstart preset count its own marker. Call `prose.load_command("counts")` and the installer’s preset expansion from the local adapter. The counts plan supplies `verify_text(text, path, registry, measurements)` and result records. Once all callers use that interface, remove `tests/check_cairn.py`, `tests/verify_counts.py`, and `tests/measurements.py`.

Retarget the document, layout, neutrality, and redundancy tests and Guards to the public operations. Include `tests/integration/test_deleted_tracked_markdown.py`, `tests/test_repo_root.py`, `tests/contract/test_verification_boundaries.py`, and the count integration. Drop the retired path from the pending Promise list in `tests/unit/test_test_graph_select.py`. Update the reason in `pyproject.toml` without changing the release roster.

### Integration

1. Update local callers, planning templates, installer guidance, and the matching security content readers. Include both copies of the security and document drift guides. Keep the same scan coverage. Give the support plan the corrections to development environment rules and the counts plan the edits in its guides.
2. Once the support plan has removed its entries, remove only the `tests/check_cairn.py` and `tests/measurements.py` entries from `dev/.cairn/root-count-allow.json`. Update `tests/README.md` for counts and waivers, `dev/README.md` and its template, `install/UPGRADE.md` for retired scripts and both legacy lists, and `CHANGELOG.md`. Preserve edited copies and project-owned lists.
3. In `dev/release/RELEASE_PROCESS.md` record the intersection of roster and host declarations at Step 5. Step 6 reads the prior tag’s Python or JSON security list as data. Keep the release paused.
4. Collect the changed installed paths from all owners. Reconcile just those entries in `dev/.cairn/cairn-lock.yml` with the installer, verify each source and installed copy, and check installer integrity. Inspect any unrelated difference before proceeding.

**Doctrine.** Keep the standing prose checks. Before review or commit of templates, shipped guidance, or Quickstart run `quality_check.py FILE ...`. Before review of inventory, mappings, or root discovery run `quality_check.py --sub layout`. Sweep A compares copies and reads the advisory boundary report. A broken template link still fails. Cut Step 3 runs `--sub integrity` on the verified candidate and retains the separate content audit and shipped-instruction reading. Cut Step 5 runs the full checker once after the Mac graph passes.

## Scope check

This is the quality-check portion of the accepted proposal. The other plans own counts, graph, retirements and reference verification. No accepted outcome is dropped.

## Shown working

**Hold all graph commands, including model verification, until all six plans and the shared edits are implemented.** Then run the coverage handoff and selector once over the combined changes. Reuse current results, apply the project’s run limits, and report results to all six plans. Keep release-only files for the cut.

- In disposable trees, reject a stray tool, missing or duplicate ownership, tracked and local links, junctions where supported, incomplete inspection, and a broken template link.
- Check resolved mappings, installs with and without claim-check, and release ZIP contents independently. Check a real Quickstart install and require rejection of a planted wrong preset count.
- Verify file-scoped checks, full integrity including archived home paths, advisory review IDs, optional external links, neutrality alone and redundancy exceptions.
- Try a named path through a linked parent and an unreadable tracked archive in a full check. Both must fail. Check Bandit’s target set against the package on disk. Record each planted refusal once. Report platform limitations and missing evidence.

Use the standing prose checks on this plan.

## Review outcomes

1. Taken. Keep Bandit coverage for every moved Python source and verify against the files on disk.
2. Taken. Check the supplied path and all parents before a file-scoped read. Use a linked parent as the refusal control.
3. Taken. Full integrity must report an incomplete read as failure. A rename advisory remains specific to the author’s file check.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Terra (Reviewer) -- 2026-12-16

I found no specific plan defect in the checks below. The Maintainer decides whether the plan is ready to implement.

I compared the plan with the accepted proposal at `e557c94d1`, including its local-only placement, file-scoped and full checks, release triggers, preset adapter, and upgrade requirements. The plan assigns the other five plans' handoffs and preserves the proposal's planted bad-input and installation checks. I read `tests/check_cairn.py` and `dev/release/quality_gate.py` at that commit: their existing layout, document, neutrality, and redundancy functions are the sources named for reuse. I searched for `check_layout`, `root_count_shapes`, `run_gates`, and `check_tree`; the known positive implementations and their callers appeared, including `dev/tools/_prose/links.py`. The plan already calls for the shared document readers, so I found no additional copy to require here.

I also checked the current layout and release instructions in `dev/rules/development-environment.md` and `dev/release/RELEASE_PROCESS.md`. The plan assigns changes to those callers and retains the separate content audit and boundary advisory. I did not prove the proposed ownership scheme or installer reconciliation works: those need the disposable-tree and installation checks in Shown working. I ran no graph tests; the Maintainer held those until the whole proposal is implemented. Security boundaries receive the separate plan Security Review.
