# Plan: Run content scanning and offline sweeps through one command

**Source proposal**: dev/proposals/archive/2026-12-14-codex-security-toolset.md
**Proposal costs**: omit
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Conventions](../rules/conventions.md)

## Build summary

Cairn runs content scanning and optional offline sweeps through one command while the release check still loads the committed sweep runner independently.

## What exists

The [content scanner](../tools/content_scan.py) scans files and audited roots. The archive tool, staged-content hook and prose gate call its Python functions directly. The [sweep](../tools/portable_security_sweeps.py) has its own executable admission, Git mediation, policy and result handling. Their shipped copies match byte for byte. The [cut checker](../release/security_check.py) already compares the committed runner and startup helper with the checkout. The runner then opens the Git reader by path. The Windows sweep and Git reader workers also reopen source when preparing their child code.

I found the direct scanner callers with `rg -n 'content_scan\.py' dev/tools tests` and checked the search against `dev/tools/archive.py`. [Architecture](../tools/architecture.py) already reads a fixed list of source files and loads their bytes through `load_source` in [tool_startup.py](../tools/tool_startup.py). Reuse that pattern and the existing session reader's bounded, nonlinked file reads for ordinary checkout use. Keep protected calls on their own digest or committed-object authority. The session package, startup helper and Git reader are already core installation files.

**Planned symbols.** The following moves carry their existing contract sections and add a `Promises:` block where a public declaration lacks one. The table groups related declarations by the promise they serve.

| Symbol | Job |
|---|---|
| Launcher `main` | New. Promises: list only installed commands, send the argument tail to one fixed command and return that command's exit. Help loads no command implementation. |
| Launcher `_startup` | New entry bootstrap. Obtain the startup helper and command core from the bound source set in isolated mode or from the ordinary checkout's exact paths. |
| Core `dispatch` | New shared command entry. Promises: load only the named command's fixed source set. A protected dispatch uses only the supplied bytes and refuses a missing member before executing command code. |
| Core `_load_command_sources` | Extend Architecture's byte-loading pattern to the fixed security command sets and keep the module search path closed. |
| Content `Flag`, `ScanResult`, `AuditError` | Move. Promises: keep the existing finding and result shapes and the audit failure that maps to exit 2. |
| Content `load_url_allowlist`, `home_path_pattern`, `scan_text`, `scan_file` | Move. Promises: keep the existing domain and home-path rules, flag shape, suppressions and file scan behavior. |
| Content `load_audit_roots`, `audited_text_files`, `load_residual_baseline_checked`, `run_content_scan`, `audit` | Move. Promises: keep the roots, file selection, reviewed-baseline comparison and audit refusal behavior. |
| Content `check_commit_text`, `print_summary`, `main` | Move. Promises: keep commit-hit redaction, audit receipts and existing arguments and exits. |
| Sweep `Admission`, `ModeChoice`, `LegOutcome`, `MissingExecutable`, `Degraded`, `Resolved`, `Workspace`, `PolicyError` | Move. Promises: preserve artifact, executable, workspace, result and error contracts. |
| Sweep `parse_policy`, `load_policy`, `parse_version`, `extract_version`, `platform_key`, `select_mode`, `aggregate` | Move. Promises: keep policy limits, strict version handling, admitted-artifact rules and result precedence. |
| Sweep `file_digest`, `resolve_executable`, `revalidate`, `select_git_reader_token`, `probe_version`, `child_env` | Move. Promises: retain bounded executable identity checks, Git binding and the closed child environment. |
| Sweep `refuse_candidate_ignore_files`, `parse_screen_output`, `screen_local_config`, `read_report`, `probe_reachable_commit`, `classify_leg` | Move. Promises: preserve the preflight refusals and report, history and result validation. |
| Sweep `summarize`, `render_report`, `child_document`, `cmd_verify_version_support`, `build_parser`, `materialize_workspace`, `run_sweep`, `main` | Move. Promises: preserve the argument tail, public result forms, private triage, evidence-only admission command and exit contract. |

## The work

Proposed paths:
- `dev/tools/security.py`
- `dev/tools/_security/core/__init__.py`
- `dev/tools/_security/content/__init__.py`
- `dev/tools/_security/sweep/__init__.py`
- `templates/modules/team-gated/security.py`
- `templates/modules/team-gated/_security/core/__init__.py`
- `templates/modules/team-gated/_security/content/__init__.py`
- `templates/modules/team-gated/_security/sweep/__init__.py`

1. **Command and fixed paths.** Keep byte-identical pairs for the launcher (`dev/tools/security.py`, `templates/modules/team-gated/security.py`), core (`dev/tools/_security/core/__init__.py`, `templates/modules/team-gated/_security/core/__init__.py`), content (`dev/tools/_security/content/__init__.py`, `templates/modules/team-gated/_security/content/__init__.py`) and sweep (`dev/tools/_security/sweep/__init__.py`, `templates/modules/team-gated/_security/sweep/__init__.py`). The launcher consumes the first command token and keeps every following argument. The fixed list binds `content` and `sweep` to their packages' `main` functions. The list also names the companion plan's optional targets `audit/__init__.py`, `verify/__init__.py`, `network/api.py` and `network/web.py`. The verifier receives its existing `local` argument. Help uses fixed entry-file presence and imports no implementation. A requested command with an incomplete source set refuses before entering the implementation.
2. **Isolated startup contract.** The verifier plan owns the isolated child and its lock binding. Before starting one, the verifier binds the launcher, core, startup helper and the selected command's complete fixed source set. It passes an in-memory map named `__cairn_security_sources__`, from repository-relative paths to verified source bytes, into the captured launcher. Keep the original file origin for repository paths. The launcher and core use captured bytes only in that mode. Clear package search paths and keep code loading independent of cached bytecode or a second read. The content path takes the bound startup and Git reader in this mode. Its three settings paths retain their current bindings.
3. **Direct callers and worker bytes.** Move content and sweep logic with their existing settings and policy paths. Switch `dev/tools/archive.py`, `dev/tools/_intent/conflict.py`, their shipped twins and `tests/check_cairn.py` to the content module's direct source path. Keep their distinct scan scopes, hit handling and existing failure behavior. The ordinary command and the independent release path pass the sweep the startup API and captured source it needs. Reuse the same buffers in the POSIX Git shim and Windows sweep relay. Extend `dev/tools/git_read.py` and its `templates/skills/_lib/git_read.py` twin so a bound Windows worker uses its supplied source. Other Git reader callers retain their current startup route. Keep existing native process and output checks.
4. **Release check.** In `dev/release/security_check.py`, reuse candidate Git blob validation. Verify the launcher, moved runner, startup helper and Git reader as regular committed files with matching checkout bytes before executing any of them. Load the verified runner directly with the verified startup and Git code. Validate the explicit release policy against the candidate and use the verified policy bytes for the run. Preserve clean-clone checks, the existing release result and the separate Bandit path. The release checker verifies the launcher as a candidate input and calls the sweep directly.
5. **Switch the routes together.** Land the new paths before switching installed references. Coordinate retiring the old paths, lock entries, guides and independent review instructions with the installer plan. Update the release runbook, `SECURITY.md`, `CONTRIBUTING.md` and active Gitleaks admission instructions to use the new paths. Keep archived evidence citations historical. Doctrine surfaces here are the protected cut procedure and the placement of the direct scan before reading changed instructions.

## Scope check

This plan covers the common launcher, baseline content behavior, offline sweep, direct callers and independent release path from the accepted proposal. Companion plans carry the remaining commands, optional selection, upgrade and guide. The release cut, hook, archive and prose gate keep their separate roles.

## Shown working

- Through a content-only installed launcher, check help, a normal file scan, a planted finding and `--audit`. The test should still pass with the optional tree absent. Preserve existing cases in `tests/test_content_scan.py`, `tests/test_check_cairn_content.py`, `tests/test_archive.py` and `tests/test_intents.py`.
- Run existing offline, refusal, report and native-worker cases in `tests/release/test_portable_security_sweeps.py`, `tests/security/test_git_read.py` and `tests/security/test_git_read_routes.py` through the graph. Compare the existing timeout and an absent Gitleaks result through the new command. Preserve the distinction between incomplete evidence and a clean run. Compare twins byte for byte.
- Extend the direct cut case in `tests/release/test_security_check.py` and coordinate its counterpart in `tests/test_security_verification.py`. In disposable fixtures, change shared startup or command code to emit a marker on execution. Show that both entry points reach the intended source check, refuse the changed file and leave no marker. Run each route with matched inputs as a positive control. Exercise a replacement after binding to distinguish executing captured bytes from reopening the file.
- Retarget existing narrow file guards and keep all protected cases, including existing native Windows cases where worker source changes. Record the test graph command, interpreter and any hosts not covered. Run the standing claim, link, snippet and neutrality gates for prose. The separate Bandit release trigger still belongs to the cut process.

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Security Review -- Codex (Security Reviewer, plan stage) -- 2026-12-14

**Reviewed commit** `bfc32c9c9`. The direct cut needs evidence that covers the Git reader, its worker processes and the policy it actually uses. A changed startup helper alone cannot establish that closure.

1. **The release guard can miss an executable input.** `dev/release/security_check.py` verifies the runner and startup helper. The runner then loads Git code at import (`_load_verified_git_read`), before its CLI runs. Step 4 adds that reader to the committed-file checks, but the marker case in `tests/release/test_security_check.py` changes only startup. Extend that case to the Git reader and require its own mismatch diagnostic, no execution marker and a matched positive control. Keep the existing fixture seam that reaches the source check after the dirty-tree guard.
2. **Worker evidence needs to reach process startup.** The POSIX shim rereads the Git reader in `dev/tools/portable_security_sweeps.py`, the Windows sweep worker rereads the runner, and `capture_windows_git` in `dev/tools/git_read.py` rereads its own source. The plan’s after-binding check could pass on the parent alone. Specify that the captured source reaches each affected worker and that the replacement check reaches the actual worker on its native host. Make a missing buffer on a bound route a refusal, with path reads reserved for the existing unbound callers.
3. **The policy assertion stops at the argument.** The direct cut fixture replaces `runner.main` and checks `args.policy`. It would pass if `_run_sweep_inner` still reopened that path after verification. Change the fixture to assert the parsed policy that reaches the sweep and distinguish it from a different policy on disk after capture. Keep the committed-policy size and parse refusals.

I read the cut and worker code and the existing cut guard. I checked the plan’s caller search against `dev/tools/archive.py` and the byte-loader search against `dev/tools/tool_startup.py`. I ran no security or native worker tests.

## Plan review -- Codex (independent Reviewer) -- 2026-12-14

I found no additional plan finding. I compared the accepted proposal, the existing scanner's direct callers and the shared startup helper with this plan. I did not run the implementation checks; the implementation does not exist yet. The separate Security Review records three findings on the release and worker evidence.

**Foundations**:

1. **What already exists?** `archive.py`, `_intent/conflict.py` and `tests/check_cairn.py` load the content scanner directly. I checked the plan's caller search against `archive.py` and searched for `load_source`, finding the fixed byte loader in `architecture.py` and `tool_startup.py`. The plan preserves direct callers and reuses that loading pattern rather than routing every scan through a child command.
2. **Is the arc complete?** The plan covers the scanner and sweep twins, direct callers, installed command, release cut and affected workers. The existing content scanner locates its startup helper relative to its source, so the move must preserve settings and helper resolution for direct callers as well as the launcher; the named caller tests exercise those routes. Installation and migration remain with the companion plans.
3. **Is there a simpler set of changes, including fewer tests?** Keeping the release runner directly loadable avoids coupling its independent check to ordinary dispatch. The installed content-only case, direct caller cases and release check exercise distinct entry points. I found no safe test cut by reading the plan.
