# Plan: Show how the offline sweep runs

**Source proposal**: dev/proposals/archive/2026-12-15-codex-package-initializers.md
**Proposal costs**: omit
**Status**: awaiting-code-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: plan usual e43b44a96 (Codex, 2026-12-15); plan security 75b8070a2 (Codex, 2026-12-15)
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

1. In both sweep initializers declare literal `PACKAGE_FILES`, expose the same public imports and bind the checked startup and Git services before relative imports. Use the module order above for dependencies, each depending only on earlier operations. Read the package's release policy at call time. Keep a single active invocation per load and clear it in both exit paths. Write, read, and clear one owning module’s invocation attribute. After a refusal, run again on that same package and check that only the second run’s operations appear.
2. Keep `main`, `build_parser`, `run_sweep`, `_run_sweep_inner` and `cmd_verify_version_support` at the entry. Check policy first, prepare the workspace, screen suppressions and Git settings, probe the version, select mode, run eligible scans and summarize. Only the explicit trial resolves a candidate path after confirmation. It records evidence and never edits admissions.
3. Extend the fixed sweep lists in both Security core copies and independently in `dev/release/security_check.py`. Check each committed blob and checkout file before execution. Keep `runner_sha256` tied to the initializer. Replace the Windows worker's lone runner buffer and `_worker_bytes` fallback with the package's captured sources and SHA-256 hashes. Reuse [load_source_package](../tools/tool_startup.py) with the sweep folder, initializer attributes and services. Both workers retain checked startup, Git and service bytes and hashes, without disk fallback. Keep both generated programs within their existing 1 MiB caps. Update the generated Windows calls to the invocation, frozen history, and shim operation at their new owners. Exercise the optional trial history branch in a disposable fixture.
4. Add verbatim Security members in `install/_scaffold/config.py` and same-path rows in `install/_scaffold/layout_catalog.py`. Refresh `dev/.cairn/cairn-lock.yml`. Preserve notices. Update `install/DEPENDENCY_BUDGET.md`, `install/SAFETY.md` Rule 10 and `docs/tool-usage.md` to describe the actual worker inputs and distinguish Windows trial history from ordinary history without bound roots.
5. Update the fixtures and Guards below. Load complete packages through the launcher or its checked loader. Move admission edits, timeout substitutions and test overrides to their owners. Retain the independent inventory, refusal checks and native markers. In the disposable worker probes, target encoded source and digest separately. Assert both are missing for omission, or the source changed under the original hash for mutation. Require refusal without an operation record. Keep the isolated hash controls.

## Scope check

Preserved for sweep. No doctrine change, new admission, network permission, expanded Windows history support or change to verification duties.

## Shown working

- Compare public signatures, imports, exception identities per load, shipped twins, lock and evidence ledger. In disposable fresh installs and upgrades verify content alone and full Security. Run installed commands and integrity checks. With an occupied new destination require refusal and unchanged files, policy and lock after stage and attempted apply.
- Use `tests/release/test_portable_security_sweeps.py`, `tests/security/test_git_read_routes.py` and `tests/test_reference_scripts.py`. Check refusal order, missing tools, version-only execution on digest mismatch, reduced current-tree scans that cannot report clean, admitted scans, history limits, redaction, triage and trial evidence.
- Exercise the command, POSIX shim and native Windows relay. With absent or conflicting disk copies require the named entry and successful captured reads. Omit a required member and its hash together despite a good disk copy, then separately alter bytes under the original hash. Require refusal before the affected code runs. Check generated sizes.
- Extend the altered-source loop in `tests/release/test_security_check.py` to every sweep member. Require no execution marker, success after restoration and use of captured policy after disk substitution. Keep installer and release checks at their existing triggers.
- Use the graph for affected checks on applicable hosts. Resolve missing Promises and incomplete comparisons. Record commands, interpreters, planted cases, results and gaps. Run the standing prose gates.

## Implementation evidence

I committed the sweep in `4c53bccdb`. On macOS with Cairn Python 3.13.13 I compared the 35 public functions and classes with the original, including signatures where available. The six files in both packages matched. Each load shared its own exception classes. I checked both admission records against the evidence ledger. The release checker verified the six committed sources and the initializer and policy hashes. A policy bound after loading took precedence over disk.

I ran disposable Python probes through the checked command loader. A conflicting and then missing policy module on disk did not displace the captured one. After a suppression refusal the same package ran with a new invocation ID and recorded only version, common directory, configuration and commit reads. With a fake scanner on a committed fixture the sweep returned 5 in reduced mode and 0 with an admitted digest. A wrong digest allowed only the version call. Both trial legs measured clean, planted and invalid arguments. The first sandboxed trial could not bind the loopback listener. The permitted rerun passed.

The POSIX shim measured 272,814 bytes and the generated Windows program 513,744 bytes with trial history supplied. Both read the Git version on macOS. In each program I removed one encoded member and its hash, changed its bytes under the original hash, and changed only the hash in separate trials. I checked each changed field. Each damaged program exited 3 with an empty operation log. I did not run the native Windows relay.

The coordinator checked fresh installs and upgrades from `d5be34fe9` at `4c53bccdb` with Cairn Python 3.13.13 on macOS. Integrity matched 84 scientific-starter and 244 solo-greenfield records. Staging identified all six and fourteen occupied destinations respectively. Apply refused without changing installed files. The installed commands, twins and clean and planted text checks passed.

`python -B dev/tools/test_graph.py coverage 5828fd189 4c53bccdb` listed 64 candidate files with no incomplete comparison or missing Promises. Integrity matched 254 recorded files in Cairn. Layout, claims, links, snippets, neutrality and whitespace checks passed. I ran no permanent tests or release cut. The coordinator owns the grouped graph and native checks.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Review outcomes

1. Taken. Update generated calls and exercise the trial-only history input.
2. Taken. Use one active log binding and check cleanup between calls.
3. Taken. Verify exactly which fields the worker probes changed and check the absence of operation records.

## Code review -- Codex -- 2026-12-15

**Finding 1. Correct the adoption test’s expected file count.** At `4c53bccdb`, `tests/release/test_portable_security_sweeps.py` lines 71–83 list six sweep sources, the guide and the policy. In `test_adopt_module_and_upgrade_carry_the_whole_group`, the loop appends every destination after checking it on disk and in the lock. A complete upgrade therefore gives eight entries and fails `assert len(written) == 3` at line 574. Keep the independent list and both checks per destination. Use `len(SWEEP_FILES) + 2` for the count and update the three-file description at line 554. I established this by reading the loop.

**Foundations**

1. **What already exists?** Both workflows share `start_invocation` and clear `git.active_invocation` in their exit paths. I traced the Windows worker to startup’s existing package loader and the captured Git services.
2. **Is the arc complete?** I compared `5828fd189` with `4c53bccdb`. The six template pairs match. The installer, core and independent release lists include all five additions. I traced the policy binding, version-only refusal, reduced mode, history limits and partial trial records. I found Promises on the moved public definitions and no new calls across modules to private functions.
3. **Is there a simpler set of changes, including fewer tests?** Correct the existing test. I found no loosened skip, refusal or limit. The shim checks now distinguish damaged source from a damaged hash.

planned symbols checked: all five module groups and both scan helpers. I compared the extra `_ScanInputs`, `_Trial`, `identify_candidate`, `probe_trial` and `start_invocation` against shared names and Code Map recommendations. They group workflow state and existing steps. I found no equivalent helper.

I read the handoff coverage summary and worker probe results. I ran no permanent tests, native Windows relay or release check.
