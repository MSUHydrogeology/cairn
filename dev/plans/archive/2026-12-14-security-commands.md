# Plan: Run content scanning and offline sweeps through one command

**Source proposal**: dev/proposals/archive/2026-12-14-codex-security-toolset.md
**Proposal costs**: omit
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: plan security 610399866 (Codex, 2026-12-14); plan usual 60c1c6fe2 (Codex, 2026-12-14); code usual b7e39d11f (Codex, 2026-12-14)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Conventions](../../rules/conventions.md)

## Build summary

Cairn runs content scanning and optional offline sweeps through one command while the release check still loads the committed sweep runner independently.

## What exists

Before this change, content scanning and sweeps lived in separate tool scripts. The archive tool, staged-content hook and prose gate called scanner functions directly. The sweep owned executable admission, Git mediation, policy and results. The cut checker compared the committed runner and startup helper with the checkout. The runner opened the Git reader by path, and the Windows sweep and Git reader workers reopened source when preparing their child code.

I found the direct scanner callers with `rg -n 'content_scan\.py' dev/tools tests` and checked the search against `dev/tools/archive.py`. [Architecture](../../tools/architecture.py) already reads a fixed list of source files and loads their bytes through `load_source` in [tool_startup.py](../../tools/tool_startup.py). Reuse that pattern and the existing session reader's bounded, nonlinked file reads for ordinary checkout use. Keep protected calls on their own digest or committed-object authority. The session package, startup helper and Git reader are already core installation files.

**Planned symbols.** The following moves carry their existing contract sections and add a `Promises:` block where a public declaration lacks one. The table groups related declarations by the promise they serve.

| Symbol | Job |
|---|---|
| Launcher `main` | New. Promises: list only installed commands, send the argument tail to one fixed command and return that command's exit. Help loads no command implementation. |
| Launcher `_startup` | New entry bootstrap. Obtain the startup helper and command core from the bound source set in isolated mode or from the ordinary checkout's exact paths. |
| Launcher `_tool_dir`, `_read_bootstrap`, `_audit_records` | New. Resolve the checkout root, keep tool paths lexical and capture bounded bootstrap inputs and audit hashes before loading command code. |
| Core `dispatch` | New shared command entry. Promises: load only the named command's fixed source set. A protected dispatch uses only the supplied bytes and refuses a missing member before executing command code. |
| Core `command_source_paths`, `load_network_policy` | New. Promises: name the fixed installed paths for each command and load the network parser for verifier policy binding from captured bytes. |
| Core `_load_command_sources`, `_load_modules` | Extend Architecture's byte-loading pattern to the fixed security command sets and keep the module search path closed. |
| Content `Flag`, `ScanResult`, `AuditError` | Move. Promises: keep the existing finding and result shapes and the audit failure that maps to exit 2. |
| Content `load_url_allowlist`, `home_path_pattern`, `scan_text`, `scan_file` | Move. Promises: keep the existing domain and home-path rules, flag shape, suppressions and file scan behavior. |
| Content `load_audit_roots`, `audited_text_files`, `load_residual_baseline_checked`, `run_content_scan`, `audit` | Move. Promises: keep the roots, file selection, reviewed-baseline comparison and audit refusal behavior. |
| Content `check_commit_text`, `print_summary`, `main` | Move. Promises: keep commit-hit redaction, audit receipts and existing arguments and exits. |
| Sweep `Admission`, `ModeChoice`, `LegOutcome`, `MissingExecutable`, `Degraded`, `Resolved`, `Workspace`, `PolicyError` | Move. Promises: preserve artifact, executable, workspace, result and error contracts. |
| Sweep `parse_policy`, `load_policy`, `parse_version`, `extract_version`, `platform_key`, `select_mode`, `aggregate` | Move. Promises: keep policy limits, strict version handling, admitted-artifact rules and result precedence. |
| Sweep `file_digest`, `resolve_executable`, `revalidate`, `select_git_reader_token`, `probe_version`, `child_env` | Move. Promises: retain bounded executable identity checks, Git binding and the closed child environment. |
| Sweep `refuse_candidate_ignore_files`, `parse_screen_output`, `screen_local_config`, `read_report`, `probe_reachable_commit`, `classify_leg` | Move. Promises: preserve the preflight refusals and report, history and result validation. |
| Sweep `summarize`, `render_report`, `child_document`, `cmd_verify_version_support`, `build_parser`, `materialize_workspace`, `run_sweep`, `main` | Move. Promises: preserve the argument tail, public result forms, private triage, evidence-only admission command and exit contract. |
| Sweep `_worker_bytes` | New. Return supplied captured source for a bound worker or read checked source for an unbound run. |

## The work

1. **Command and fixed paths.** Keep byte-identical pairs for the launcher (`dev/tools/security.py`, `templates/modules/team-gated/security.py`), core (`dev/tools/_security/core/__init__.py`, `templates/modules/team-gated/_security/core/__init__.py`), content (`dev/tools/_security/content/__init__.py`, `templates/modules/team-gated/_security/content/__init__.py`) and sweep (`dev/tools/_security/sweep/__init__.py`, `templates/modules/team-gated/_security/sweep/__init__.py`). The launcher consumes the first command token and keeps every following argument. The fixed list binds `content` and `sweep` to their packages' `main` functions. The list also names the companion plan's optional targets `audit/__init__.py`, `verify/__init__.py`, `network/api.py` and `network/web.py`. The verifier receives its existing `local` argument. Help uses fixed entry-file presence and imports no implementation. A requested command with an incomplete source set refuses before entering the implementation.
2. **Isolated startup contract.** The verifier plan owns the isolated child and its lock binding. Before starting one, the verifier binds the launcher, core, startup helper and the selected command's complete fixed source set. It passes an in-memory map named `__cairn_security_sources__`, from repository-relative paths to verified source bytes, into the captured launcher. Keep the original file origin for repository paths. The launcher and core use captured bytes only in that mode. Clear package search paths and keep code loading independent of cached bytecode or a second read. The content path takes the bound startup and Git reader in this mode. Its three settings paths retain their current bindings.
3. **Direct callers and worker bytes.** Move content and sweep logic with their existing settings and policy paths. Switch `dev/tools/archive.py`, `dev/tools/_intent/conflict.py`, their shipped twins and `tests/check_cairn.py` to the content module's direct source path. Keep their distinct scan scopes, hit handling and existing failure behavior. Pass the same Git-reader buffer to the POSIX Git shim and the same startup, sweep and Git-reader buffers to the Windows sweep relay. Extend `dev/tools/git_read.py` and its `templates/skills/_lib/git_read.py` twin so the Windows Git worker executes the supplied source. A missing required buffer on a bound route refuses. Existing unbound callers retain their checked path reads. Keep existing native process and output checks.
4. **Release check.** In `dev/release/security_check.py`, reuse candidate Git blob validation. Verify the launcher, moved runner, startup helper and Git reader as regular committed files with matching checkout bytes before executing any of them. Load the verified runner directly with the verified startup and Git code. Validate the explicit release policy against the candidate and use the verified policy bytes for the run. Preserve clean-clone checks, the existing release result and the separate Bandit path. The release checker verifies the launcher as a candidate input and calls the sweep directly.
5. **Switch the routes together.** Land the new paths before switching installed references. Coordinate retiring the old paths, lock entries, guides and independent review instructions with the installer plan. Update the release runbook, `SECURITY.md`, `CONTRIBUTING.md` and active Gitleaks admission instructions to use the new paths. Keep archived evidence citations historical. Doctrine surfaces here are the protected cut procedure and the placement of the direct scan before reading changed instructions.

## Scope check

This plan covers the common launcher, baseline content behavior, offline sweep, direct callers and independent release path from the accepted proposal. Companion plans carry the remaining commands, optional selection, upgrade and guide. The release cut, hook, archive and prose gate keep their separate roles.

## Shown working

- Through a content-only installed launcher, check help, a normal file scan, a planted finding and `--audit`. The test should still pass with the optional tree absent. Preserve existing cases in `tests/test_content_scan.py`, `tests/test_check_cairn_content.py`, `tests/test_archive.py` and `tests/test_intents.py`.
- Run existing offline, refusal, report and native-worker cases in `tests/release/test_portable_security_sweeps.py`, `tests/security/test_git_read.py` and `tests/security/test_git_read_routes.py` through the graph. Compare the existing timeout and an absent Gitleaks result through the new command. Preserve the distinction between incomplete evidence and a clean run. Compare twins byte for byte.
- Extend the direct cut case in `tests/release/test_security_check.py` and coordinate its counterpart in `tests/test_security_verification.py`. Let the fixture pass the cut's dirty-tree check so it reaches source verification. In disposable fixtures, alter startup and the Git reader in separate cases. Require the diagnostic for the affected source, no execution marker and a matched positive control.
- Replace the release policy on disk after capture and check the parsed policy used by the sweep. Keep the candidate policy size and parse refusals. Exercise replacement after source capture at the actual worker launch on each applicable native host: the POSIX Git shim, Windows sweep relay and Windows Git reader worker. This checks the source the worker executes.
- Retarget existing narrow file guards and keep all protected cases, including existing native Windows cases where worker source changes. Record the test graph command, interpreter and any hosts not covered. Run the standing claim, link, snippet and neutrality gates for prose. The separate Bandit release trigger still belongs to the cut process.

## Review outcomes

1. Taken, Security Review 1. Shown working adds separate Git reader and startup cases that reach the cut source check and require the corresponding diagnostic.
2. Taken, Security Review 2. Step 3 names the captured buffers and missing-buffer refusal. Shown working follows replacement through each affected worker on its native host.
3. Taken, Security Review 3. Shown working checks the policy used by the sweep after replacing the disk file and preserves the policy size and parse refusals.
4. Taken, code review 1. The Windows fixture in `97eea959e` launches the real relay and checks Git version before and after replacing the captured sweep, startup and Git reader sources.

## Implementation evidence

Commits `802831792`, `c615aa4c1` and `d14eb8bea` move both commands and their callers. With Cairn Python 3.13.13 the implementer installed an empty module list. Help exposed content only. A normal file passed, a planted finding was reported and the required roots passed `content --audit`. A disposable cut check rejected separate changes to startup and Git reader sources before executing either marker. It used the captured policy after the file changed.

## Implementation closeout -- Codex -- 2026-12-14

I ran the [Mac graph batch](2026-12-14-security-install-and-upgrade.md#approved-mac-graph-files) with Cairn Python 3.13.13. The content, archive, intent, Git, portable sweep and direct release checks passed. The installed command preserved the missing-tool and timeout outcomes. The POSIX shim used the captured reader. The independent cut check refused modified inputs before either planted marker ran. Bandit passed after the launcher reused the startup helper without adding an exception.

I ran `python -B dev/tools/test_graph.py run --retry --launcher cairn-remote-windows --new-environment -n 2 --files tests/security/test_git_read.py tests/release/test_portable_security_sweeps.py` with Windows Python 3.13.17. The Windows file check now compares matching timestamps. A disposable run accepted an unchanged second write and refused a change during reading. All 446 prerequisite cases and the Git reader file passed at `7b0ee565c`.

The relay fixture had left the Git worker reading its replaced source. A Windows probe reproduced the failure and then returned the Git version before and after replacement when given the captured bytes. The package loader in `b24c0db95` supplies those bytes. After adapting the fixture to repeated package copies and the renamed version probe, I reran just the sweep file with two workers on both hosts. At `140ec0ec3`, the sweep reported 165 passes and two skips on Mac, 162 passes and five skips on Windows. The Mac run reported a withheld result during concurrent edits. I confirmed a saved pass for that commit in the shared graph and a clean checkout reused it without rerunning. I changed no timeouts or skip rules. I did not run Linux.

## Plan costs

Project attribution on 2026-12-14 UTC was 80.7% (7,187 of 8,902 recorded replies assigned to a plan or proposal). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| closeout | gpt-6.3-astra | frontier | 1 | 69171.2 | none | unknown | none |
| verification | gpt-6.3-astra | frontier | 8 | 482152 | 161.8 s | unknown | none |
| Retarget sweep fixture Git reader probe | gpt-6.1-terra | medium | 5 | 32095.8 | none | unknown | none |
| Diagnose Windows relay compiler failure | gpt-6.1-terra | medium | 6 | 48609 | none | unknown | none |
| Diagnose Windows launcher dispatch | gpt-6.1-terra | medium | 15 | 102445 | none | unknown | none |
| revision | gpt-6.3-astra | frontier | 64 | 5392224 | none | unknown | none |
| Resolve Windows sweep and Git reader graph failures | gpt-6.1-terra | medium | 28 | 163056.8 | none | unknown | none |
| revision | gpt-6.1-terra | medium | 12 | 72370 | none | unknown | none |
| Resolve graph failures in starter and sweep fixtures | gpt-6.1-terra | medium | 20 | 110584.2 | none | unknown | none |
| Resolve test guard targets | gpt-6.1-terra | medium | 7 | 32564 | none | unknown | none |
| Address Windows relay code review finding | gpt-6.1-terra | medium | 19 | 84971.4 | none | unknown | none |
| code-review | gpt-6.1-terra | medium | 27 | 153335.2 | none | unknown | none |
| code-review | gpt-6.3-astra | frontier | 2 | 196761.6 | none | unknown | none |
| implementation | gpt-6.2-sol | high | 71 | 1708242.4 | none | unknown | none |
| revise-plan | gpt-6.2-sol | high | 9 | 163798 | none | unknown | none |
| plan-review | gpt-6.1-terra | medium | 14 | 64843.4 | none | unknown | none |
| internal plan security review | gpt-6.2-sol | high | 16 | 214581.2 | none | unknown | none |
| plan-authoring | gpt-6.2-sol | high | 20 | 303975.2 | none | unknown | none |

Commits: 12 before the archive commit (changed the plan or name it).
