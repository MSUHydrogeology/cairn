# Restore the v0.11 protected release checks

**Author**: Codex (Strategy)
**Status**: awaiting-decision
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-10
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Decision summary

Rename `repo_root.py` to `tool_startup.py` and move the release checker's existing source loader into it. The release checker and installed tools will then share one implementation for running the exact Python source they checked. Separately, add the already-shipped session environment file to the installer’s layout catalog.

## Shared tool startup

The Mac v0.11 run at `552f624bf` reported 14 Bandit B102 findings for direct `exec()` calls. Thirteen load the Git reader, counting shipped copies. One loads the remote module to validate a host file. These calls compile the selected source because an ordinary import can use a cached copy. [Earlier cache fix](../plans/archive/2026-12-09-pin-repo-root-in-security-checks.md)

Keep `repo_root()`, `tool_dir()`, `settings_dir()` and `load_package()` in the renamed file. Move `_VerifiedSweepLoader` there and give callers one function with a `Promises:` declaration. It takes the selected source bytes and returns a module. Each caller keeps its file checks, error handling and rules for reusing the module. For example, the link checker replaces its module construction and direct execution with one call, then uses the Git reader’s `run_git()`. [Startup functions](../tools/repo_root.py) · [Release loader](../release/security_check.py#L924) · [Link checker](../tools/link_check.py#L101)

The installer maps templates into the adopter’s `dev/tools/`. Carry the rename through launchers, install and upgrade mappings, integrity records, the security dispatcher and its audit inventory. Keep the shipped and development copies identical. Trace standalone commands, the older measurements layout and the sweep runner’s own startup. Share the dispatcher’s separate package-loading code only where its existing checks cover the shared helper. A change to which files Cairn trusts requires a Maintainer decision. [Installer](../../install/_scaffold/config.py) · [Dispatcher](../../templates/modules/default-on/security_verification.py) · [Audit](../../templates/modules/team-gated/security_audit.py)

The release checker must verify the startup helper before using it. It can check the helper’s file type, Git object ID and checkout bytes against the requested commit, run a private copy of those verified bytes, then pass the verified sweep runner to the loader. In a scratch check with Python 3.13.13 at `50892a0b6`, the real runner parsed its options. The checker refused a one-line edit to the helper before execution. I did not run a complete release sweep or upgrade with the renamed file. [Release input checks](../release/security_check.py#L954)

## Installer catalog

The same Mac run found that the installer ships `dev/tools/_session/environment.py` but its layout catalog omits it. Add a row with the current source and destination on both sides. That records ownership without scheduling a move for this file. [Layout catalog](../../install/_scaffold/layout_catalog.py) · [Package inventory](../../tests/test_session_split.py)

## Verification and response to review

I accept both findings in the original review below, which predates the rename. The implementation plan will:

- Pair the existing cache checks with a successful command result. In a scratch install with an alternate cache, check that `session.py environment set-host` accepts a valid host and refuses an invalid one. Keep the existing preview, replacement and linked-path checks.
- Run the development Bandit test and the release Bandit command separately. Record the candidate and compare the scanned paths, accounting for the rename. Keep the B102 rule active.
- Check the release sweep through its normal entry point. Verify the installed files and their hashes on a fresh install and an upgrade from v0.10.1. Confirm the startup rename and check that the environment catalog row adds no migration.

## Review -- Codex (GPT-6.2 Sol, high, Internal Reviewer) -- 2026-12-10

**Tier**: usual

The two repairs are sound at heavy tier. The plan needs to show that each loader still runs the selected source and that both existing Bandit checks pass. I read the proposal and code at `13d9a0802`. I traced the scan selection to 14 calls, including 13 Git-reader calls and the shipped session host validator, and checked the package inventory, install mapping, catalog consumers and `v0.10.1` tree. I confirmed the missing row and the absence of that template file in `v0.10.1`. I ran no test, Bandit scan, fresh install or upgrade for this review.

1. **Show that the selected source actually runs.** The Git-reader cache check only asserts that the marker is absent and ignores the tool's exit status. A broken loader could pass that assertion. The host tests verify preview, replacement and refusal without an alternate cache, so they would also pass if an ordinary import restored cache use. In the plan, pair the existing Git-reader negative checks with expected tool results. For the host validator, run `session.py environment set-host` in a scratch install with a harmless alternate cache and show the real validator still accepts a valid host and refuses an invalid one. Keep the existing host checks. [Git-reader cache check](../../tests/security/test_git_read_routes.py#L997) · [Host checks](../../tests/test_session_environment.py#L176)
2. **Name both existing Bandit checks in the plan.** The development test runs the scan directly. The release command binds it to the named commit and invokes it in a verified checkout. Record both results and compare the target paths with the baseline as part of the call inventory. The new catalog row's `dev/tools/` destination is outside the scanner's legacy `scripts/` selection, and the existing install mapping already covers its template. [Development test](../../tests/test_security_lint.py#L147) · [Target selection](../../dev/release/security_check.py#L685) · [Release command](../../dev/release/security_check.py#L1033)

**Foundations**

1. **Should this happen as framed?** Yes. A loader that compiles the source buffer and an identical-path catalog row address the two failures directly.
2. **How does it fit the project?** The release scanner already has a loader that compiles the supplied source. The current install mapping owns the environment file, and the layout move filter excludes rows whose source and destination pairs match. [Source loader](../../dev/release/security_check.py#L924) · [Install map](../../install/_scaffold/config.py#L1367) · [Move filter](../../install/_scaffold/upgrade.py#L4813)
3. **Best alternative.** Keeping direct calls with an exemption would add a scan exception and leave the inventory to fix separately. Leaving both paths as they are leaves both failures open.
4. **What would show it wrong?** A changed loader runs different bytes or changes a refusal, either scan loses coverage, or the new row changes a move or prevents the file from arriving through the ordinary upgrade.

**Briefing for the Maintainer.** The choice is whether to repair both failures now at heavy tier or leave them open for this release. The repair changes how the tools load source and adds one catalog row. The two findings state what the plan needs to demonstrate before the repairs count as verified.
