# Plan: Cairn quality check

**Source proposal**: dev/proposals/archive/2026-12-16-codex-test-support-and-tools.md
**Status**: awaiting-code-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-16
**Reviews**: plan usual 29880f5cf (Terra, 2026-12-16), plan security 13da2eae1 (Sol, 2026-12-16)
**Rules that apply**: [Testing](../rules/testing.md), [Conventions](../rules/conventions.md), [Protected surfaces](../rules/protected-surfaces.md)

## Build summary

Consolidate Cairn's document, layout, neutrality and redundancy checks behind one local command.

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

*tests/check_cairn.py* composes the packaged readers and checks checkout layout. *dev/release/quality_gate.py* already dispatches neutrality and redundancy. Reuse their checks and the installer's mappings, preset expansion and checked Git reader. Keep their diagnostics and exceptions rather than introducing a second scanner. `dev/tools/prose.py` loads packaged readers. The separate counts plan supplies its count reader before this plan removes the old local scripts.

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
| `source.confirmed_path`, `source.read_bytes` | Check paths through the shared session reader and refuse linked components. |
| `source.load_prose`, `source.content_scan`, `source.installer` | Bind the existing readers and installer to the checker’s own files. |
| `check_documents` | Reuses document logic: route selected files to the shared readers and Cairn-specific checks. |
| `_check_preset_count` | New adapter: compare the Quickstart marker with the installer's expanded preset. |
| `run_neutrality`, `run_redundancy` | Move existing checks: scan public text and compare documents and Python references. |

## The work

Move the dispatcher to `dev/tools/quality_check.py`. Rename the policy file to `dev/release/quality_check_exceptions.json`. Split *tests/check_cairn.py* by job under `dev/tools/_quality_check/`. Bind imported helpers and installer code to the checker’s own delivery.

For named files, use `path_has_link` and the shared file reader to check containment and each component before resolving or reading. Preserve rename advisories, source paths, document exceptions, diagnostics, and opt-in external links. Skip the full layout walk. For full integrity, check layout first. Fail if any tracked file, including an archive, cannot be inspected for home paths.

Layout checks installer destinations separately from exact local tool ownership. Reject tracked and local symlinks, Windows junctions, guessed roots, incomplete inspections, missing or unused ownership, and unowned or doubly owned files. Keep the checker and package out of installer mappings and `dev/release/keep.json`. Retain document comparisons, Python reference checks and callback exceptions in redundancy.

Keep coverage in `dev/release/security_check.py`. Include the new launcher and every Python source under its package in Bandit’s targets. Update the independent on-disk comparison in `tests/test_security_lint.py` and related controls in `tests/release/test_security_check.py`. Keep the scan at its existing trigger.

Give the Quickstart preset count its own marker. Call `prose.load_command("counts")` and the installer’s preset expansion from the local adapter. The counts plan supplies `verify_text(text, path, registry, measurements)` and result records. Once all callers use that interface, remove *tests/check_cairn.py*, *tests/verify_counts.py*, and *tests/measurements.py*.

Retarget the document, layout, neutrality, and redundancy tests and Guards to the public operations. Include `tests/integration/test_deleted_tracked_markdown.py`, `tests/test_repo_root.py`, `tests/contract/test_verification_boundaries.py`, and the count integration. Drop the retired path from the pending Promise list in `tests/unit/test_test_graph_select.py`. Update the reason in `pyproject.toml` without changing the release roster.

### Integration

1. Update local callers, planning templates, installer guidance, and the matching security content readers. Include both copies of the security and document drift guides. Keep the same scan coverage. Give the support plan the corrections to development environment rules and the counts plan the edits in its guides.
2. Once the support plan has removed its entries, remove only the *tests/check_cairn.py* and *tests/measurements.py* entries from `dev/.cairn/root-count-allow.json`. Update `tests/README.md` for counts and waivers, `dev/README.md` and its template, `install/UPGRADE.md` for retired scripts and both legacy lists, and `CHANGELOG.md`. Preserve edited copies and project-owned lists.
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

## Code review -- Sol (Reviewer) -- 2026-12-16

Reviewed `2cb194c87` against `37df17fd0` and the accepted proposal. The document checks reuse the prose and content readers. The release Bandit inventory now includes the launcher and its package, with a separate on-disk enumeration in `tests/test_security_lint.py`. The moved allowlist controls in `tests/release/test_security_check.py` still check absent entries, low-severity findings, and incomplete scans.

1. **Layout accepts a missing installer-owned tool.** In a disposable committed Git tree on macOS with Python 3.13.13, I ran `python dev/tools/quality_check.py --sub layout --root FIXTURE` and got exit 0. After deleting the fixture’s tracked `dev/tools/prose.py` from disk, the same command still returned 0. In `dev/tools/_quality_check/layout.py` at lines 390–405, the disk check covers local checker files only. A tracked installer-owned file passes on the strength of its destination string. Check that each tracked installer-owned tool is present as a regular file, and add the deletion to the existing layout test alongside its missing local tool case.
2. **The local run instructions omit part of the accepted trigger.** The Doctrine paragraph names the implementer’s pre-review layout check for inventory, installer mappings, or root discovery, and the pre-review or pre-commit file check for templates, shipped guidance, and Quickstart. `dev/rules/development-environment.md` gives layout as a diagnosis, while `install/fidelity-check.md` gives the file trigger only for templates. Put both triggers in the Cairn developer rules so an implementer can follow them from the developer entry independently of the release cut.

**planned symbols checked:** dispatcher, report records, layout and root readers, document adapters and records, source bindings, neutrality, and redundancy. The word and Code Map searches led to the existing link and bounded file readers used here. I read the graph handoff and ran the isolated layout probe. Host-specific junctions, the graph suite, and release packaging were outside my direct checks.
