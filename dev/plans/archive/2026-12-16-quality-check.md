# Plan: Cairn quality check

**Source proposal**: dev/proposals/archive/2026-12-16-codex-test-support-and-tools.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-16
**Reviews**: plan usual 29880f5cf (Terra, 2026-12-16), plan security 13da2eae1 (Sol, 2026-12-16), code usual 112b2f275 (Sol, 2026-12-16)
**Rules that apply**: [Testing](../../rules/testing.md), [Conventions](../../rules/conventions.md), [Protected surfaces](../../rules/protected-surfaces.md)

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

4. Taken. Check that every tracked tool under installer or local ownership exists as a regular file. An optional module that Cairn has not installed creates no such expectation.
5. Taken. The development environment guide gives the file and layout checks their pre-review triggers. The file check also applies before commit.

## Implementation closeout -- Codex -- 2026-12-16

On Mac with Python 3.13.13 I checked layout, integrity, neutrality, redundancy, and named files. Disposable trees exposed a stray tool, a missing tracked tool, missing and duplicate ownership, tracked and local links, a linked parent, an unreadable archive, a broken template link, and bad count markers. The Windows junction check refused the link and left the target untouched. I compared the eight Bandit targets with the files on disk. I did not request live external probes.

Quickstart installed the seven modules it previewed. A planted count of 999 failed. Removing claim-check from the profile produced six modules and omitted both helpers. A separate export from the release keep list included the registry and count helpers and excluded the local checker and tests. This was an inventory check. The release remains paused.

The Mac run exposed a lost error message. I restored the diagnostic at `check_tree` and kept a single report in the command. Disposable checks verified one diagnostic for each of the direct, human, and tabular outputs. A malformed configuration granted no exemption. An agent invoked plain pytest on two permanent cases. The repository refused before collection. Only the graph executed the cases.

### Joint graph check

I ran `test_graph.py select 37df17fd0 f1a788d3d` after all six implementations and reviews. I filtered by host and excluded release-only files. The Maintainer directly approved 105 named files on Mac plus one automatic check, 78 on Linux, and 75 on Windows. The host previews agreed. I ran them with `test_graph.py run --new-environment --files`, the preview count where needed, `--cross-platform` on Mac, and the configured remote launchers on Linux and Windows. I used `--retry` on the remote follow-ups for failures at unchanged inputs. These totals count each file once, including the automatic check.

Mac’s initial run could not save results because I changed an environment-check input while it was running. I also carried two Git overrides into that run. They disabled five positive controls. I removed the overrides. The checks passed without edits. The remaining failures exposed the missing scanner diagnostic and a stale host fixture. The [testing guidance](../../proposals/archive/2026-12-16-codex-large-run-guidance.md) also changed while the first batch ran. I kept the checkout stable for the repeat.

| Host | Python | Files checked | Final check |
|---|---|---:|---|
| Mac | 3.13.13 | 106 | 105 passed in the repeat. The fixture correction selected two files. Both passed. |
| Linux | 3.13.13 | 78 | 75 passed at first. The graph refreshed 12 files, then two. A Git timeout control saw only one call on the first attempt and passed unchanged on retry. |
| Windows | 3.13.17 | 75 | 70 passed at first. The graph refreshed 14 files, including the three unchanged files that had reported Git or Code Map errors. All 14 passed with two workers. |

At `681dc1d73` the graph had 106 green files on Mac, 78 on Linux, and 75 on Windows. The Windows follow-up passed 533 cases and skipped 20. I did not determine the cause of the earlier Windows errors. The original lists previewed no further launches on any host. Outside this work the graph reported 30 stale development files on Mac, 21 on Linux, and 17 on Windows. The `test_graph.py coverage` report listed no missing promises or incomplete comparisons. I traced the eight uncertain moves to the former checker and its replacements. The reports also listed prose, a module summary in `run.py`, and the `NativeMark` declaration without direct guards. The graph tests exercise membership and approved skips through the public readers. I left the release-only sets and spot checks alone.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-16 UTC was 69.1% (3,398 of 4,915 recorded replies assigned to a plan or proposal). Meter collection incomplete (source_too_large). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | gpt-6.3-astra | frontier | 1 | 101561.2 | none | unknown | none |
| joint-closeout | gpt-6.3-astra | frontier | 11 | 1160212 | none | unknown | none |
| combined-graph | gpt-6.3-astra | frontier | 203 | 17235871.2 | 3041 s | unknown | 106 |
| implement | gpt-6.2-sol | high | 62 | 1237088.2 | none | unknown | none |
| combined-graph | gpt-6.2-sol | high | 17 | 288598.2 | 3041 s | unknown | 106 |
| complete-checker | gpt-6.3-astra | frontier | 41 | 4788032.4 | none | unknown | none |
| revising-code | gpt-6.3-astra | frontier | 18 | 1642451.2 | none | unknown | none |
| verification | gpt-6.3-astra | frontier | 44 | 3584618.4 | none | unknown | none |
| verification | gpt-6.2-sol | high | 25 | 524821.4 | none | unknown | none |
| integration | gpt-6.3-astra | frontier | 86 | 6694480.8 | none | unknown | none |
| integration | gpt-6.2-sol | high | 21 | 325288 | none | unknown | none |
| coordinate-implementation | gpt-6.3-astra | frontier | 86 | 7452349.6 | none | unknown | none |
| coordinate-implementation | gpt-6.1-terra | medium | 26 | 106728.55 | none | unknown | none |
| coordinate-implementation | gpt-6.2-sol | high | 5 | 102027.2 | none | unknown | none |
| implementation | gpt-6.1-terra | medium | 22 | 87427.55 | none | unknown | none |
| integration-plan | gpt-6.3-astra | frontier | 110 | 7146241.2 | none | unknown | none |
| integration-plan | gpt-6.1-terra | medium | 97 | 370721.65 | none | unknown | none |
| integration-plan | gpt-6.2-sol | high | 48 | 663280.8 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-16-codex-test-support-and-tools.md&#58; support-reuse | gpt-6.3-astra | frontier | 20 | 2261659.2 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-16-codex-test-support-and-tools.md&#58; quality-check-name | gpt-6.3-astra | frontier | 2 | 169142.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-16-codex-test-support-and-tools.md&#58; proposal-inventory | gpt-6.3-astra | frontier | 15 | 1417640.8 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-16-codex-test-support-and-tools.md&#58; graph-exceptions | gpt-6.3-astra | frontier | 25 | 2478301.2 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-16-codex-test-support-and-tools.md&#58; counts-revision | gpt-6.3-astra | frontier | 8 | 1100808.8 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-16-codex-test-support-and-tools.md&#58; revision | gpt-6.3-astra | frontier | 24 | 2374567.6 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-16-codex-test-support-and-tools.md&#58; proposal-review | gpt-6.2-sol | high | 14 | 118743 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-16-codex-test-support-and-tools.md&#58; proposal-review | gpt-6.3-astra | frontier | 2 | 216114.8 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-16-codex-test-support-and-tools.md&#58; proposal | gpt-6.3-astra | frontier | 9 | 1101822 | none | unknown | none |

Commits: 11 before the archive commit (changed the plan or name it).
