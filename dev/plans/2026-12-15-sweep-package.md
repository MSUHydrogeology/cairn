# Plan: Show how the offline sweep runs

**Source proposal**: dev/proposals/archive/2026-12-15-codex-package-initializers.md
**Proposal costs**: omit
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Conventions](../rules/conventions.md), [Development environments](../rules/development-environment.md)

## Build summary

Keep the scan and scanner trial readable in the sweep entry point and load their operations from five checked modules.

## What exists

At `70def62fd` I traced [the sweep](../tools/_security/sweep/__init__.py) from both commands through the shared arguments, supervision and invocation records. The POSIX shim runs the [Git reader](../tools/_git_read/worker.py) with captured services. The Windows worker also executes a copy of the sweep. The [release checker](../release/security_check.py) binds its policy after loading the runner. Copying that binding at import would miss it.

**Planned symbols.** Reuse the following definitions with their full Promises, nested definitions, limits and related constants. Within each group, keep one owner for the shared checks. Drop the leading underscore on calls across modules and give those operations the promises below. New rows extract existing steps so the two sequences remain visible.

| Symbol | Job |
|---|---|
| policy.Admission, _ADMITTED_ARTIFACTS | Keep the reviewed digest and evidence identifier for each admitted build. |
| PolicyError, _DuplicateKey, _no_duplicate_keys, _refuse_forbidden_names | Refuse malformed, duplicate or forbidden policy keys before side effects. |
| parse_policy, load_policy | Validate schema and fingerprints. Require bounded strict UTF-8 and use only the bound policy at release. |
| parse_version, extract_version, platform_key | Match supported banners and exact numeric triples. Normalize host names. |
| ModeChoice, select_mode | Distinguish unmeasured builds from digest contradictions. Keep each mode or refusal and reason. |
| MissingExecutable, Degraded, Resolved | Distinguish absence from refusal and carry the checked executable identity. |
| is_inside, file_digest, resolve_executable, revalidate | Check containment, require complete bounded hashes and refuse identity changes before launch. |
| refuse_candidate_ignore_files | Refuse candidate suppressions before execution. |
| workspace.Workspace, materialize_workspace, private_sweep_workspace | Create and clean up isolated files with trusted configuration and reviewed suppressions. |
| _WindowsPrivateAPI, win_private_ancestors, win_private_verify, win_private_create, win_private_open | Preserve Windows handle, volume, owner and permission checks through use. |
| WindowsInvocation, create_invocation_log, append_invocation, _check_invocation_capacity, invocation_bytes | Bind private records to their workspace. Enforce size, count and access limits. |
| write_private_triage_record, write_windows_private_bytes | Write exclusively to verified private destinations. Keep findings outside the target. |
| git.select_git_reader_token, _read_failure, recorded_read | Bind the selected Git. Record each operation and its outcome, including failures. |
| child_env, _key_is_inert, parse_screen_output, _discover_git_common_dir, screen_local_config | Close the environment. Refuse malformed or unsafe expanded configuration. |
| history_discovery, probe_reachable_commit | Identify history boundaries and distinguish absent commits from read failures. |
| _write_git_shim, materialize_sweep_git_shim | Create a bounded POSIX program for fixed Git reads outside the target. |
| WindowsFrozenHistory, WindowsGitRelay, windows_shim_operation | Bind the repository, authority and roots. Permit only measured reads. |
| _windows_worker_source, _windows_relay_source, _WINDOWS_RELAY_SOURCE | Extend the existing generated worker to load every checked sweep member. |
| _expected_framework_directory, _windows_framework_directory, windows_git_relay | Resolve the trusted compiler and build the private relay or refuse. |
| _windows_job_process, supervised_process, probe_version | Revalidate executables and bound process lifetime, output and cleanup, including the version probe. |
| results.LegOutcome, aggregate | Exclude nonapplicable legs. Rank degraded above findings, incomplete and clean. |
| _redaction_is_intact, _sanitize_triage_str, read_report, classify_leg | Require a complete bounded redacted report consistent with exit and mode. |
| invocation_log_problem, invocation_labels | Validate matching, complete records and expose operation labels. |
| leg_argv, run_legs | Reuse _leg_argv and _adapter_seam for fixed arguments and supervised scans. Degrade unverified outcomes. |
| escape, _diagnostic, summarize, render_report, child_document | Preserve escaped public output, deterministic summary and bounded child schema without raw findings. |
| compatibility._Canary | Observe attempted connections during the trial and close the listener. |
| prepare_trial | New. Build clean and planted repositories before recording scanner reads. |
| run_trials | New. Record each measured scenario on both legs, including partial evidence on refusal. |
| check_trial | New. Require hostile-input refusals, complete Git evidence and zero canary hits. |
| _prepare_scan | New. In the initializer, resolve the scanner and Git and retain distinct refusal summaries. |
| _history_leg | New. Select history arguments or return the precise reason for skipping history. |

## The work

After the security loading plan lands, ship these changes together. Keep the two sweep folders byte-identical.

Proposed paths:
- dev/tools/_security/sweep/policy.py
- dev/tools/_security/sweep/workspace.py
- dev/tools/_security/sweep/git.py
- dev/tools/_security/sweep/results.py
- dev/tools/_security/sweep/compatibility.py
- templates/modules/team-gated/_security/sweep/policy.py
- templates/modules/team-gated/_security/sweep/workspace.py
- templates/modules/team-gated/_security/sweep/git.py
- templates/modules/team-gated/_security/sweep/results.py
- templates/modules/team-gated/_security/sweep/compatibility.py

1. In both sweep initializers declare literal `PACKAGE_FILES`, expose the same public imports and bind the checked startup and Git services before relative imports. Use the module order above for dependencies, each depending only on earlier operations. Read the package's release policy at call time. Keep a single active invocation per load and clear it in both exit paths.
2. Keep `main`, `build_parser`, `run_sweep`, `_run_sweep_inner` and `cmd_verify_version_support` at the entry. Check policy first, prepare the workspace, screen suppressions and Git settings, probe the version, select mode, run eligible scans and summarize. Only the explicit trial resolves a candidate path after confirmation. It records evidence and never edits admissions.
3. Extend the fixed sweep lists in both Security core copies and independently in `dev/release/security_check.py`. Check each committed blob and checkout file before execution. Keep `runner_sha256` tied to the initializer. Replace the Windows worker's lone runner buffer and `_worker_bytes` fallback with the package's captured sources and SHA-256 hashes. Reuse [load_source_package](../tools/tool_startup.py) with the sweep folder, initializer attributes and services. Both workers retain checked startup, Git and service bytes and hashes, without disk fallback. Keep both generated programs within their existing 1 MiB caps.
4. Add verbatim Security members in `install/_scaffold/config.py` and same-path rows in `install/_scaffold/layout_catalog.py`. Refresh `dev/.cairn/cairn-lock.yml`. Preserve notices. Update `install/DEPENDENCY_BUDGET.md`, `install/SAFETY.md` Rule 10 and `docs/tool-usage.md` to describe the actual worker inputs and distinguish Windows trial history from ordinary history without bound roots.
5. Update the fixtures and Guards below. Load complete packages through the launcher or its checked loader. Move admission edits, timeout substitutions and test overrides to their owners. Retain the independent inventory, refusal checks and native markers.

## Scope check

Preserved for sweep. No doctrine change, new admission, network permission, expanded Windows history support or change to verification duties.

## Shown working

- Compare public signatures, imports, exception identities per load, shipped twins, lock and evidence ledger. In disposable fresh installs and upgrades verify content alone and full Security. Run installed commands and integrity checks. With an occupied new destination require refusal and unchanged files, policy and lock after stage and attempted apply.
- Use `tests/release/test_portable_security_sweeps.py`, `tests/security/test_git_read_routes.py` and `tests/test_reference_scripts.py`. Check refusal order, missing tools, version-only execution on digest mismatch, reduced current-tree scans that cannot report clean, admitted scans, history limits, redaction, triage and trial evidence.
- Exercise the command, POSIX shim and native Windows relay. With absent or conflicting disk copies require the named entry and successful captured reads. Omit a required member and its hash together despite a good disk copy, then separately alter bytes under the original hash. Require refusal before the affected code runs. Check generated sizes.
- Extend the altered-source loop in `tests/release/test_security_check.py` to every sweep member. Require no execution marker, success after restoration and use of captured policy after disk substitution. Keep installer and release checks at their existing triggers.
- Use the graph for affected checks on applicable hosts. Resolve missing Promises and incomplete comparisons. Record commands, interpreters, planted cases, results and gaps. Run the standing prose gates.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Codex (usual) -- 2026-12-15

Check the generated Windows calls and the lifetime of the invocation log across commands. I compared the proposal at `70def62fd` with `d5be34fe9`, ran Code Map, and traced references in both Python definitions and generated source. I read saved Mac graph records. I ran no permanent tests or native relay.

**Foundations**

1. **What already exists?** The Git worker supplies the service loader. The sweep’s `_leg_argv` and `_adapter_seam` already pair each scan with its report. Keep that path for ordinary scans and preserve the trial’s per-scenario checks.
2. **Is the arc complete?** The plan covers the fixed source lists and late policy binding. The Windows program is itself a caller of the moved operations.
3. **Is there a simpler set of changes, including fewer tests?** Reuse the existing native relay check and the trial’s `runner:config` assertion. A disposable repeat call can check cleanup.

**Findings**

1. The worker string at sweep lines 2667–2700 calls `runner._WindowsInvocation`, `runner._WindowsFrozenHistory`, and `runner._windows_shim_operation`. Keeping public imports does not preserve these private names. Generate calls to their new owners, including the optional history expression. Check that branch with a disposable fixture carrying trial history. The relay check at `tests/release/test_portable_security_sweeps.py` lines 3091–3105 passes no history.
2. The sweep writes `_ACTIVE_INVOCATION` in both commands. At line 2076 the reader silently skips recording when the binding is empty. Copying the variable into the Git module would leave it empty even as the command assigns its own global. Use one module attribute for every assignment, lookup, and reset. On one loaded package, check that a refusal followed by another run uses a fresh record and retains its own runner operations.

## Plan review -- Codex (Security Review) -- 2026-12-15

Distinguish changed source bytes from changed hashes in the generated Git program. The existing test changes different fields for different members.

**Foundations**

1. **What already exists?** I ran Code Map and traced both generated programs, the release loader, and the policy and invocation bindings at `d5be34fe9`. Startup checks membership separately from hashes. The release checker independently checks checkout bytes before loading the runner.
2. **Is the arc complete?** The plan includes both worker paths. I confirmed the usual review’s concern about recording. With a temporary log, the active reader recorded a version call. After clearing the binding, a simulated configuration call left no row. Without a history requirement, the log validator reported no problem.
3. **Is there a simpler set of changes, including fewer tests?** Use the planned temporary damage cases and keep the current refusal controls. Check which field actually changed before using the exit status as evidence.

**Finding**

1. In `tests/release/test_portable_security_sweeps.py`, `test_generated_git_shim_refuses_a_changed_or_missing_reader_file` edits the first matching text for a name. I generated a disposable POSIX program with `_write_git_shim` and compared the matches with the loaded files. For `worker.py` the first match was its SHA-256 hash. For `posix.py` it was the encoded source. The current missing case removes only the reader hash. Keep those refusals. For the proposed reader probes, select the original encoded bytes and hash separately, confirm both are absent in the omission case, and confirm the original hash survives the changed-source case. Check for refusal and no operation record before counting either result.

I did not run permanent tests or a native Windows relay. The new worker’s size and execution remain unverified.
