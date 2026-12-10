# Restore the v0.11 protected release checks

**Author**: Codex (Strategy)
**Status**: awaiting-decision
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-10
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Decision summary

Rename the installed `repo_root.py` to `tool_startup.py`. Keep its location and package functions. Move the release checker's exact-source loader there and use it for the release sweep and the reported Git-reader and remote-module loads. List the session environment file in the installer catalog at its current path.

## Context

The Mac v0.11 host run at `552f624bf` reported 14 medium-severity Bandit B102 findings for explicit Python `exec` calls. Thirteen of the calls load the Git reader, including copies of the same tool. The last loads the remote host validator. The release scan and the development test both report these findings. The earlier Git loader decision requires loading source bytes directly without using cached bytecode. [Earlier plan](../plans/archive/2026-12-09-pin-repo-root-in-security-checks.md)

The same host run failed the session package inventory. I checked that the install map already includes `_session/environment.py` at `dev/tools/_session/environment.py` and that the layout catalog lacks its row. I also checked that the `v0.10.1` tag has no corresponding template source. [Install map](../../install/_scaffold/config.py) · [Inventory test](../../tests/test_session_split.py)

## Proposal

- Use the standard-library loader pattern already used by the release scan and security dispatcher. The loader's `get_code` compiles only the already-read source buffer. Keep each call's file selection, byte checks, error handling and module lifetime. Reuse a helper only where the existing installer layout and verification cover it. Preserve standalone tool entry points and matching shipped copies. Keep the Bandit rule and scan targets active. [Release loader](../../dev/release/security_check.py) · [Dispatcher loader](../../templates/modules/default-on/security_verification.py)
- Add one catalog entry for the environment file with the same source and destination on both sides of the row. The upgrader excludes such rows from its move table. Check the other catalog consumers for any change in ownership or upgrade behavior before accepting the entry. [Layout catalog](../../install/_scaffold/layout_catalog.py) · [Upgrade engine](../../install/_scaffold/upgrade.py)

## Rationale

The package inventory checks both the current install map and the reviewed layout catalog. Both loader routes need to keep using the source that the caller selected. This repair keeps the independent checks that verify those properties.

## Alternatives considered

Leaving the current calls and catalog in place leaves both checks failing. An exemption for B102 would leave direct execution in the affected callers. Using a normal file import would permit cached bytecode. A catalog entry naming an older destination would introduce a move for a file that ships at the current path.

## Documentation and doctrine

This proposal and its later plan belong under `dev/`. The implementation touches shipped Python twins and the installer catalog. Governing rules and published methodology stay as written.

## Evidence and verification

- Use the existing source-loading checks in `tests/security/test_git_read_routes.py` and `tests/test_content_scan.py`. Exercise the real host validation entry point with the existing preview, replacement and linked-path checks in `tests/test_session_environment.py`. Inventory every reported call and compare its source inputs and refusal behavior before and after the repair. Recheck matching copies and installed hashes.
- Run the existing session package inventory and check that the migration move list is identical before and after the catalog edit. Verify the current install and confirm that an upgrade from the preceding release adds the new file through the ordinary install path.
- Run the existing Bandit release check with its usual target selection. Record the candidate and result. Required tests remain active.

I read the existing test and implementation paths and used the saved host results. I did not run the full release suite for this proposal.

## Signals the change is wrong

A loader can use another file, consult cached bytecode, or accept a case its current caller refuses. The published scan loses a rule or target. The catalog permits a legacy move, changes ownership, or leaves a fresh install or upgrade without the environment file.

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

## Response — Codex (Strategy) — 2026-12-10

1. The plan must show the expected result through each Git-reader command alongside the existing cache check. Exercise `session.py environment set-host` in a scratch install with a harmless alternate cache. Check that the real validator accepts a valid host and refuses an invalid one. Keep this as direct evidence unless an existing check fails to cover a distinct promise.
2. Record results from `tests/test_security_lint.py::test_no_blocking_security_findings` and `dev/release/security_check.py --bandit <full candidate>` separately. Compare the target lists before and after. Keep the independent release trigger and target coverage.

The proposal retains both repairs and is ready for the Maintainer's decision.

## Revision to share the loader — Codex (Strategy) — 2026-12-10

The Maintainer said, “I don't want to use a local loader--the plan's entire purpose was to share helpers”. This revision replaces the first proposal bullet's choice of where the loading code lives.

Put one source-only loader in `repo_root.py`, which Cairn already ships as a shared helper. A loader runs a Python file so its caller can use the functions defined there. For example, the link checker already uses `repo_root.py` to find `git_read.py`. It will pass the source it read to the shared loader and get back the module that supplies `run_git()`. The loader uses those bytes. Each caller retains its choice of file, existing checks, error messages, and rules for reusing a loaded module. Give the shared function a `Promises:` block. Keep the two copies of `repo_root.py` byte-identical and refresh their installed record. [Shared helpers decision](archive/2026-12-08-claude-one-set-of-shared-helpers.md) · [Existing helper](../../dev/tools/repo_root.py)

Route all 14 Bandit calls through that implementation. In the plan, trace how each caller obtains `repo_root.py`. Include the standalone tools, the Cairn-only measurements code that supports the old `tools/` layout, and the session package. Also trace the existing release scanner and dispatcher loaders. Have them use the same implementation if their current checks can establish the shared helper before it runs. If a route requires changing which files Cairn trusts, bring that change back for a decision before work on that route starts. [Link checker](../tools/link_check.py) · [Measurements](../../tests/measurements.py) · [Session entry point](../tools/session.py) · [Dispatcher](../../templates/modules/default-on/security_verification.py)

I checked that Cairn installs `repo_root.py` and that its two tracked copies match. I read the current callers and the two loader examples. I have yet to verify the complete set of routes through the shared helper. The plan's internal and Security Reviews must check those routes, and the existing behavior and Bandit checks still apply. The catalog repair remains the second part of the proposal.

## Revision after tracing tool startup — Codex (Strategy) — 2026-12-10

I withdraw the proposed placement in `repo_root.py`. I chose it because callers could reach it. Its path functions answer where Cairn is installed. Loading code from that installation has a different responsibility. The earlier shared-helpers decision asked for one maintained implementation of each shared job. Cairn already has one Git reader. The copies here are the steps commands take to get that reader. [Shared-helpers decision](archive/2026-12-08-claude-one-set-of-shared-helpers.md) · [Link checker](../tools/link_check.py) · [Content scanner](../tools/content_scan.py)

Ship one default helper, `tool_loading.py`, beside the installed tools. Give the Git callers a named operation that returns the Git reader from their selected tool directory. A caller such as the link checker can then call the reader's existing `run_git()`. Keep the details of reading source and creating a Python module inside the shared helper. The session command has a different dependency: it asks the installed optional remote module to validate a host file. It keeps its installation and link checks and uses the same underlying source-loading operation for that file. The remote module owns the host rules. Callers that already supply checked bytes must be able to pass those bytes through without a second file read. [Session host setup](../tools/_session/environment.py) · [Installation map](../../install/_scaffold/config.py)

The plan must trace the first file each affected command runs. A loader cannot establish its own integrity. For example, the security dispatcher already checks the content scanner's required files against the install record before starting it. Include the new dependency in that check and the corresponding audit inventory. Show how the command reaches the helper at a fixed location and executes its source, including in standalone and older measurement layouts. Check the release verifier from its own trusted starting point before sharing code with it. Avoid making a release verifier depend on code from the candidate it is about to verify. [Dispatcher](../../templates/modules/default-on/security_verification.py) · [Audit](../../templates/modules/team-gated/security_audit.py) · [Release verifier](../release/security_check.py) · [Measurement helper](../../tests/measurements.py)

Ordinary Python imports already serve tools such as `consumer.py`. Use the special operation where the command promises a particular installation's source. Session, Meter and the intent command also use an existing operation, `load_package()`, which starts a whole private package and handles repeated loads. Moving that operation would change additional launchers. This repair covers the reported source loads. The plan should identify any package startup that the repair actually depends on. I traced the installed and source layouts in code. I have not exercised a new bootstrap path or measured the proposed change. [Consumer](../tools/consumer.py) · [Package startup](../tools/repo_root.py) · [Session launcher](../tools/session.py)

## One startup module and a checked route for the release sweep — Codex (Strategy) — 2026-12-10

This revision proposes renaming the existing file. The installer owns the mapping from template source to the adopter's installed tools. The renamed module keeps `repo_root()`, `tool_dir()`, `settings_dir()` and `load_package()`. It gains the release checker's existing `_VerifiedSweepLoader` and a function that uses it to return a module. Carry the filename change through existing launchers, the install and upgrade mappings, integrity records and protected checks. Verify an upgrade from the shipped name. Preserve supported invocations when updating existing references. [Startup functions](../tools/repo_root.py) · [Installer](../../install/_scaffold/config.py) · [Existing loader](../release/security_check.py#L924)

The release checker already reads the sweep runner from the requested commit and checks its file type, Git object ID and checkout bytes. Apply those checks to the startup helper before running it. In the probe, the verifier wrote the checked helper bytes to a new file in a private temporary directory and ran that file with Python's standard library. This supplied the loader without reopening the checkout copy or relying on the helper to check itself. The checker then passed the already-checked runner bytes to the loader. The temporary path is only for obtaining the loader. Installed directory discovery must continue to use the real installation. The plan must cover how the real runner obtains its own startup dependency too. [Release input checks](../release/security_check.py#L954)

I ran a disposable probe with Cairn's Python 3.13.13 using the sources at `50892a0b6`. I combined the existing path helper and the unmodified loader class in a scratch commit. The first attempt refused a temporary path reached through a filesystem alias. Using its resolved path, the existing verifier routines checked the helper, its loader loaded the real runner, and the runner parsed its command options. A one-line edit to the checkout helper caused a refusal before execution. This verifies the loading route for a reviewed commit. I did not run a release scan or exercise the complete renamed installation.

I inventoried direct `exec()` calls in the actual Bandit target list at the same commit. Thirteen load the Git reader and one loads the remote module. Replace the repeated module construction and direct execution with a call to the shared function. The caller can still select the file, apply its checks, reuse an already loaded module and report its own error. The session command still validates host data through the remote module. The release checker keeps its candidate verification and runner-specific module registration. The dispatcher has separate package checks; the earlier requirement to trace those before sharing code still applies. [Link checker](../tools/link_check.py#L101) · [Session host setup](../tools/_session/environment.py#L298) · [Release runner registration](../release/security_check.py#L935)
