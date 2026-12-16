# Plan: Cairn quality check

**Source proposal**: dev/proposals/archive/2026-12-16-codex-test-support-and-tools.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-16
**Reviews**: none yet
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

`tests/check_cairn.py` composes the packaged readers and checks checkout layout; `dev/release/quality_gate.py` already dispatches neutrality and redundancy. Reuse their checks and the installer's mappings, preset expansion and checked Git reader. Keep their diagnostics and exceptions rather than introducing a second scanner. `dev/tools/prose.py` loads packaged readers. The separate counts plan supplies its count reader before this plan removes the old local scripts.

**Planned symbols.** The package may split private functions by responsibility; preserve existing jobs and make no additional public names without recording them in a revision.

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

Move the dispatcher and exceptions from `dev/release/quality_gate.py` and `dev/release/quality_gate_exceptions.json` to `dev/tools/quality_check.py` and `dev/release/quality_check_exceptions.json`. Split `tests/check_cairn.py` into `dev/tools/_quality_check/`, then remove it. Preserve link and claim source paths, file-specific rules, content policy, exceptions, diagnostics, review-ID advisories and opt-in external links. Full integrity begins with layout and examines home paths across tracked files including archives. A file-scoped invocation checks the named files without requiring a full layout scan.

Layout checks installer destinations separately from exact local tool ownership. Reject tracked and local symlinks, Windows junctions, guessed roots, incomplete inspections, missing or unused ownership, and unowned or doubly owned files. Keep the checker and package out of installer mappings and `dev/release/keep.json`. Retain document comparisons, Python reference checks and callback exceptions in redundancy.

In `docs/quickstart.md`, replace the preset count annotation with a distinct marker. The adapter uses the shared count reader and real installer preset expansion; an adopter's prose reader must not import the installer. Integrate after the counts plan exposes `prose.load_command('counts')`, `verify_text(text, path, registry, measurements)` and result records with path, line, key, annotated value, status and message. Coordinate any necessary adapter change with that plan. Remove `tests/verify_counts.py` and `tests/measurements.py` only after callers and tests use the delivered API. The counts plan owns its shipped copies, registry and count-specific tests.

Update affected quality, layout and integration tests and their Guards, including the callers found in `tests/test_check_cairn_content.py`, `tests/test_repo_root.py`, `tests/contract/test_verification_boundaries.py`, `tests/release/test_quality_gate_cli.py`, `tests/release/test_quality_gate_neutrality.py`, `tests/release/test_quality_gate_redundancy.py`, `tests/test_quality_gate_components.py` and `tests/integration/test_check_cairn_counts.py`. Search all references again when implementing; preserve applicable coverage and avoid testing private helpers as public promises.

### Integration

1. Update local callers, template instructions, and the matching security content readers. Keep the same scan coverage. Give the support plan the corrections to development environment rules and the counts plan the edits in its guides.
2. After the support change, remove the last two root exceptions. Update `tests/README.md` for counts and waivers, `dev/README.md` and its template, `install/UPGRADE.md` for retired scripts and both legacy lists, and `CHANGELOG.md`. Preserve edited copies and project-owned lists.
3. In `dev/release/RELEASE_PROCESS.md` record the intersection of roster and host declarations at Step 5. Step 6 reads the prior tag’s Python or JSON security list as data. Keep the release paused.
4. Collect the changed installed paths from all owners. Reconcile just those entries in `dev/.cairn/cairn-lock.yml` with the installer, verify each source and installed copy, and check installer integrity. Inspect any unrelated difference before proceeding.

**Doctrine.** Keep the standing prose checks. Before review or commit of templates, shipped guidance, or Quickstart run `quality_check.py FILE ...`. Before review of inventory, mappings, or root discovery run `quality_check.py --sub layout`. Sweep A compares copies and reads the advisory boundary report. A broken template link still fails. Cut Step 3 runs `--sub integrity` on the verified candidate and retains the separate content audit and shipped-instruction reading. Cut Step 5 runs the full checker once after the Mac graph passes.

## Scope check

This is the quality-check portion of the accepted proposal. The other plans own counts, graph, retirements and reference verification. No accepted outcome is dropped.

## Shown working

Hold all graph commands, including model verification, until all six plans and the shared edits are implemented. Then run the coverage handoff and selector once over the combined changes. Reuse current results, apply the project’s run limits, and report results to all six plans. Keep release-only files for the cut. Exercise the public command with disposable trees: a stray tool, missing or duplicate ownership, tracked and local links, junctions where supported, incomplete inspection and a broken template link must fail. Check resolved mappings, installs with and without claim-check, and release ZIP contents independently. Check a real Quickstart install and plant a wrong preset count; it must fail. Verify file-scoped checks, full integrity including archived home paths, advisory review IDs, optional external links, neutrality alone and redundancy exceptions. Preserve a planted bad input for each new security check and record its command and result. Report platform limitations and missing evidence.

Use the standing prose checks on this plan.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Terra (Reviewer) -- 2026-12-16

I found no specific plan defect in the checks below. The Maintainer decides whether the plan is ready to implement.

I compared the plan with the accepted proposal at `e557c94d1`, including its local-only placement, file-scoped and full checks, release triggers, preset adapter, and upgrade requirements. The plan assigns the other five plans' handoffs and preserves the proposal's planted bad-input and installation checks. I read `tests/check_cairn.py` and `dev/release/quality_gate.py` at that commit: their existing layout, document, neutrality, and redundancy functions are the sources named for reuse. I searched for `check_layout`, `root_count_shapes`, `run_gates`, and `check_tree`; the known positive implementations and their callers appeared, including `dev/tools/_prose/links.py`. The plan already calls for the shared document readers, so I found no additional copy to require here.

I also checked the current layout and release instructions in `dev/rules/development-environment.md` and `dev/release/RELEASE_PROCESS.md`. The plan assigns changes to those callers and retains the separate content audit and boundary advisory. I did not prove the proposed ownership scheme or installer reconciliation works: those need the disposable-tree and installation checks in Shown working. I ran no graph tests; the Maintainer held those until the whole proposal is implemented. Security boundaries receive the separate plan Security Review.

## Security Review -- Sol -- 2026-12-16

I read the plan, accepted proposal, both existing checkers, release scan target discovery, and its coverage guard at `e557c94d1`. I ran no graph checks.

1. **Retarget the executable-code scan as well as the content readers.** `dev/release/security_check.py` lines 749–755 discover top-level executables in `dev/release/` and `tests/`. Both old checkers reach Bandit that way. The new launcher and private package will sit outside those directories and outside the installer manifest. Explicitly assign their enumeration to this plan and retarget `test_every_manifest_verbatim_py_is_scanned_by_some_path` in `tests/test_security_lint.py`. The check should compare against the launcher and every Python source under the new package so a dropped module fails it. Preserve the separately triggered cut scan.
2. **Validate named files before resolving or reading them.** `tests/check_cairn.py` lines 1036–1047 resolve positional files before the document and home-path checks inspect them. The file-scoped mode skips whole-tree layout, so a link can lose its identity before a scanner sees it. Require the named file and its parent chain to stay under the supplied checkout and refuse linked or redirected inputs before reading. Exercise the file-scoped CLI on a linked file or parent pointing outside a disposable tree. Keep helper and installer code bound to the command's own delivery, as `install/SAFETY.md` documents for the existing composition.
3. **Make incomplete release scans fail.** `tests/check_cairn.py` lines 539–548 silently drop tracked paths they cannot read in the home-path check, including archives. Make full integrity report an incomplete scan and return nonzero when an expected file cannot be inspected. Distinguish this from the existing advisory behavior for missing documents during a working-tree rename. Extend the archived home-path case to show a missing or unreadable tracked file also prevents a release pass.
