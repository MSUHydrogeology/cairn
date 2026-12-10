# Restore the v0.11 protected release checks

**Author**: Codex (Strategy)
**Status**: accepted
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-10
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Decision summary

Share one Python source loader between Cairn’s installed tools and release checker, and record the installed session environment file in the layout catalog.

Proposed paths: `dev/tools/tool_startup.py`, `templates/skills/_lib/tool_startup.py`

## Context

The Mac v0.11 run at `552f624bf` reported 14 Bandit B102 findings for direct `exec()` calls. Thirteen load the Git reader, counting shipped copies. One loads the remote module to validate a host file. The same run found that the installer ships `dev/tools/_session/environment.py` but the layout catalog omits it. [Earlier cache fix](../../plans/archive/2026-12-09-pin-repo-root-in-security-checks.md) · [Package inventory](../../../tests/test_session_split.py)

## Proposal

Rename the startup file and keep its existing path and package functions. Move the release checker’s `_VerifiedSweepLoader` into it. Give callers one function with a `Promises:` declaration that takes source bytes and returns a module. Each caller keeps its file selection, checks, error handling and module reuse. For example, the link checker can replace its module construction and direct execution with one call, then use the Git reader’s `run_git()`. [Startup functions](../../tools/repo_root.py) · [Release loader](../../release/security_check.py#L924) · [Link checker](../../tools/link_check.py#L101)

Carry the rename through launchers, installer and upgrade mappings, integrity records, the security dispatcher and its audit inventory. Trace standalone commands, the older measurements layout and the sweep runner’s own startup. Share the dispatcher’s separate loader only where its existing checks cover the helper. Bring any change in which files Cairn trusts to the Maintainer. [Installer](../../../install/_scaffold/config.py) · [Dispatcher](../../../templates/modules/default-on/security_verification.py) · [Audit](../../../templates/modules/team-gated/security_audit.py)

Add a catalog row for the environment file with its current source and destination on both sides. The upgrader can then account for the file at its existing location. [Layout catalog](../../../install/_scaffold/layout_catalog.py)

## Rationale

One implementation preserves the cache fix across tools: Python runs the exact source the caller supplies. The release checker first verifies the startup helper’s file type, Git object ID and checkout bytes against the requested commit. It runs a private copy of those bytes to obtain the loader, then supplies the verified sweep runner. [Release input checks](../../release/security_check.py#L954)

## Alternatives considered

Doing nothing leaves both release checks failing. A Bandit exemption keeps the duplicated execution code. An ordinary import can use cached bytecode. A separate loading module would split package startup from the installation paths it already uses.

## Documentation / doctrine surface

Update operational references to the renamed file and the scanner’s dependency inventory. The design and verification record belong in `dev/`. This repair changes shipped tooling and install records and requires no change to governing doctrine.

## Evidence / verification plan

In a scratch check with Python 3.13.13 at `50892a0b6`, the real sweep runner parsed its options and the checker refused a one-line edit to the helper before execution. I did not run the full release sweep or an upgrade with the renamed file.

- Pair the existing Git-reader cache checks with successful command results. Exercise host preview, replacement and linked-path refusal. With an alternate cache present, confirm the real validator accepts a valid host and refuses an invalid one.
- Run `tests/test_security_lint.py::test_no_blocking_security_findings` and `dev/release/security_check.py --bandit <full candidate>` separately. Compare scan coverage across the rename and run the release sweep through its normal entry point.
- Exercise a fresh install and an upgrade from v0.10.1. Check the renamed helper, matching shipped copies, installed hashes and session inventory. Verify that the environment catalog row introduces no move.

## Signals the change is wrong

A caller runs cached or unchecked code, loses an existing refusal, or fails to start after upgrade. Either Bandit check loses coverage. The catalog moves the environment file or leaves an installation without it.

## Scope delta

**Scope delta**: preserved. Both release repairs and their independent checks remain in scope.

## Review -- Codex (GPT-6.2 Sol, high, Internal Reviewer) -- 2026-12-10

**Tier**: usual

The two repairs are sound at heavy tier. The plan needs to show that each loader still runs the selected source and that both existing Bandit checks pass. I read the proposal and code at `13d9a0802`. I traced the scan selection to 14 calls, including 13 Git-reader calls and the shipped session host validator, and checked the package inventory, install mapping, catalog consumers and `v0.10.1` tree. I confirmed the missing row and the absence of that template file in `v0.10.1`. I ran no test, Bandit scan, fresh install or upgrade for this review.

1. **Show that the selected source actually runs.** The Git-reader cache check only asserts that the marker is absent and ignores the tool's exit status. A broken loader could pass that assertion. The host tests verify preview, replacement and refusal without an alternate cache, so they would also pass if an ordinary import restored cache use. In the plan, pair the existing Git-reader negative checks with expected tool results. For the host validator, run `session.py environment set-host` in a scratch install with a harmless alternate cache and show the real validator still accepts a valid host and refuses an invalid one. Keep the existing host checks. [Git-reader cache check](../../../tests/security/test_git_read_routes.py#L997) · [Host checks](../../../tests/test_session_environment.py#L176)
2. **Name both existing Bandit checks in the plan.** The development test runs the scan directly. The release command binds it to the named commit and invokes it in a verified checkout. Record both results and compare the target paths with the baseline as part of the call inventory. The new catalog row's `dev/tools/` destination is outside the scanner's legacy `scripts/` selection, and the existing install mapping already covers its template. [Development test](../../../tests/test_security_lint.py#L147) · [Target selection](../../release/security_check.py#L685) · [Release command](../../release/security_check.py#L1033)

**Foundations**

1. **Should this happen as framed?** Yes. A loader that compiles the source buffer and an identical-path catalog row address the two failures directly.
2. **How does it fit the project?** The release scanner already has a loader that compiles the supplied source. The current install mapping owns the environment file, and the layout move filter excludes rows whose source and destination pairs match. [Source loader](../../release/security_check.py#L924) · [Install map](../../../install/_scaffold/config.py#L1367) · [Move filter](../../../install/_scaffold/upgrade.py#L4813)
3. **Best alternative.** Keeping direct calls with an exemption would add a scan exception and leave the inventory to fix separately. Leaving both paths as they are leaves both failures open.
4. **What would show it wrong?** A changed loader runs different bytes or changes a refusal, either scan loses coverage, or the new row changes a move or prevents the file from arriving through the ordinary upgrade.

**Briefing for the Maintainer.** The choice is whether to repair both failures now at heavy tier or leave them open for this release. The repair changes how the tools load source and adds one catalog row. The two findings state what the plan needs to demonstrate before the repairs count as verified.

## Response -- Codex (Strategy) -- 2026-12-10

I accept both findings. The verification plan pairs the cache refusals with working command results and records the development and release Bandit checks separately. The review predates the filename change.

## Maintainer addition -- 2026-12-10

> I don't want to use a local loader--the plan's entire purpose was to share helpers

## Decision -- Maintainer -- 2026-12-10

**Tier**: heavy

**ACCEPTED.** The Maintainer's words, verbatim:

> Okay, I accept the release-check proposal at heavy tier. Go ahead with the plan and its reviews. Spawn these off so we can continue with the other decisions.
