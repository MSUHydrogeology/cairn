# Plan: Show how Security runs audits and verifies local checks

**Source proposal**: dev/proposals/archive/2026-12-15-codex-package-initializers.md
**Proposal costs**: omit
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: plan usual 7b3c88156 (Codex, 2026-12-15); plan security 926a9d550 (Codex, 2026-12-15); code usual 4389d3fc7 (Codex, 2026-12-15)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Conventions](../../rules/conventions.md), [Development environments](../../rules/development-environment.md)

## Build summary

Keep the order of checks visible at each command’s entry point and give each operation a named module.

## What exists

At `70def62fd` I traced [audit](../../tools/_security/audit/__init__.py) and [verify](../../tools/_security/verify/__init__.py) to the same process service. Audit classifies tool output. Verify accepts only a matching child report and exit code. Reuse the service and keep those rules separate. [Language selection](../../tools/_security/languages/__init__.py) already supplies one exception and chooses Python by name. The [network package](../../tools/_security/network/__init__.py) checks its members before either command reads a policy.

**Planned symbols.** Reuse the definitions below with their constants and complete `Promises:` blocks. Group names by job. Drop the leading underscore on calls across files and give those entries the promises below. Only `validate_reply` needs a new function, extracted from the evaluation step so readers can see where a child’s claims become evidence.

| Symbol | Job |
|---|---|
| preflight.load_lockfile, required_apparatus_dsts, integrity_preflight, _sha256_hex | Read audit records. Refuse missing, duplicate, linked, non-regular or changed required inputs before checks. |
| run_adopted_executable_gate | Degrade on missing, linked or changed installed Python sources. |
| tools.ToolRun, run_tool, _read_capped, _decode_tool_bytes | Return bounded tool status and streams. Distinguish failed launch, limits, decoding and cleanup from usable results. |
| escape_controls, build_child_env, describe_child_env, parse_pass_env | Escape controls. Admit only allowed and explicitly requested variables. Report names without values. |
| packages.validate_python_package, installed_distribution_names, _dist_name, canonical_name | Refuse unsafe, missing or escaping targets. Collect observable distribution names and normalize spelling. |
| LocalBuilds, local_build_disposition, survey_local_builds, CondaScope, conda_non_coverage | Count local builds, unreadable metadata and unaudited Conda packages separately. |
| _split_requirement_marker, _tokenize_marker, _marker_extra_disposition, _requirement_edge, _root_distributions, _distribution_requirements, resolve_declared_closure, annotate_reachability | Follow declared dependencies within limits. Report uncertainty. Labels change no finding or coverage count. |
| bandit.BanditPolicy, _DuplicateKey, _reject_duplicate_keys, _policy_refusal, load_bandit_policy | Keep default thresholds and refuse invalid project policy. |
| _safe_target_args, _bandit_rank, run_bandit_pass, _run_bandit_default | Protect target arguments and classify bounded source findings against both thresholds. |
| dependencies.Coverage, pip_audit_argv, active_pip_audit_version, _valid_pip_audit_vulnerability, classify_pip_audit_output, _print_reachability, run_pip_audit_pass | Require explicit network permission. Keep the pinned service, version and evidence checks. Report findings and unknown coverage. |
| registry.RegistryEntry, _REGISTRY, _CHECK_COMMANDS, selected_capability_ids, Degraded | Restrict local commands, bindings and results. Select declared checks independently of admission. Signal unusable evidence with a reason. |
| binding._unique_object, load_lockfile, records_by_dst | Return no usable verifier lock on invalid input. Refuse malformed or duplicate destinations. |
| _sha256_of, _record_keys_ok, _is_regular_and_unsymlinked, bind_runner, bind_policy, load_api_local_credential_names | Require approved records and paths. Capture digest-matched code. Respect editable policy bindings. Admit only local names from the checked parser. |
| child._build_child_env, _read_capped, run_child | Launch the fixed isolated command with bounded authenticated source transfer, time and output. |
| results._decode_strict, _parse_child_object, validate_reply, degraded_leg, safe_render | Degrade on cleanup failure, limits, malformed output, wrong identity or exit disagreement. Escape detail and suppress raw streams. |
| build_report, _not_applicable_report, print_not_applicable, print_result | Report the worst tier. Claim no coverage for an empty selection. |
| engine.EngineIncomplete, verify_engine_complete, ENGINE_CONTRACT, ENGINE_MEMBERS | Return the agreed engine version or refuse missing or incompatible members before policy or credential access. |

## The work

After [Security loading](2026-12-15-security-loading.md) and [the sweep](2026-12-15-sweep-package.md), use their checked package loader and named dispatch. Work under `dev/tools/_security/` and `templates/modules/team-gated/_security/`. Keep each commit runnable and both trees byte-identical.

1. Move audit integrity checks to `preflight.py` and child execution and environment handling to `tools.py`. Keep `main`, the content pass and aggregation in the initializer. Verify the installed sources before import and the apparatus and Python target before any pass. Preserve content, Bandit, adopted source and dependency order. Only the dependency pass receives explicit environment additions.
2. Keep `plugin_for` and `AuditDegraded` in languages. Keep `prepare_checks` in its Python initializer. Move target and distribution analysis to `packages.py`, source scanning to `bandit.py` and pip-audit to `dependencies.py`. Retarget the two exact contexts in `dev/.cairn/scanner-check-allow.json` with their docstrings.
3. Keep verifier argument parsing, `main` and per-check sequencing in its initializer. Move selection and admission to `registry.py`, record and policy checks to `binding.py`, execution to `child.py` and validation and reporting to `results.py`. Preserve legacy admission, empty selection, unsupported checks and malformed records as distinct cases. Send the checked bytes to the child. Keep `runner_digest` the parent’s hash of the registered entry file. Preserve the API exception for local credential names. State the existing local API exception in the verifier Promise and Rule 7(c). Only the named local credentials from validated policy reach that API child. Keep unrelated and deployed credentials and proxies excluded. Retain both sides of the configured API test.
4. Move network completeness to `engine.py`. Include it in the shared engine for both commands and the parent policy reader. Keep each command’s own entry separate. Import policy, transport and report inside the check so a missing member retains its refusal.
5. For each move, re-export existing public objects and use services supplied to the initializer. Extend each root’s literal `PACKAGE_FILES` and core’s fixed lists together. Languages owns the nested Python list. Keep `ENGINE_MEMBERS` equal to the shared network list. Register each new member under Security in `install/_scaffold/config.py` and `install/_scaffold/layout_catalog.py` with unchanged old and new paths. Refresh `dev/.cairn/cairn-lock.yml`. Move narrow Guards and fixture substitutions to actual owners, including copied member lists. Keep negative controls and host coverage.

## Scope check

Preserved. The doctrine surface is [installer safety](../../../install/SAFETY.md). Keep the high-risk designation in the verifier initializer and `dev/modules/security.md`. Carry the full comment with the registry too. Update Rule 7, its verification command and package descriptions. Keep the independent security and release checks at their existing triggers. No additional permissions or dependencies. Correct the locations of registry, policy binding, and reply validation in the source comments, `templates/modules/team-gated/security.md`, and `dev/modules/security.md`.

## Shown working

- Compare public names, signatures, exception identities within each load, verdicts, refusal order and report fields. Check the designation in all three files. Extend the installed tamper check to the registry while retaining the guide and dispatcher. At the loading change, preserve the complete content package in the hostile-runner fixture and replace only its command. Check a clean result and execution marker, then no launch for damaged cases. In `tests/test_security_capability_install.py` include the new engine in the independent inventory and move the completeness Guard. Keep collision and tamper checks.
- Exercise offline audit, local verification and loopback checks through the graph. Use the affected cases in `tests/test_security_stack.py`, `tests/test_security_audit_threshold.py`, `tests/test_security_verification.py`, `tests/test_security_net.py`, `tests/test_security_finding_confidentiality.py` and the API and website suites.
- In disposable captures, run named entries with absent or conflicting disk sources. Remove a member and its digest despite a good disk copy. Alter a bound source with a marker. Require refusal before execution. Check the parent API parser and isolated child use the same captured engine.
- Compare twins, manifest, lock and release scan inventory. Install and upgrade content alone and full Security. Run the installed commands and integrity check. Occupy a new destination and confirm stage and attempted apply leave the file, tools and lock untouched.
- Check committed graph coverage and resolve incomplete comparisons and missing promises. Record commands, interpreters, results and gaps. Run standing prose gates.

## Implementation evidence

I split the commands in `93f4b1806`. The commit hook caught the previous scanner allowlist digest. I corrected it in `705e23758`. Coverage flagged three moved methods. I documented their existing refusals and failure reasons in `5d64a8c22`.

With Cairn Python 3.13.13 on macOS I ran disposable probes against `5b3968f59` and `5d64a8c22`. I checked 35 public declarations, signatures where available, and exception identity within each load. Empty, legacy, missing, and malformed selections produced matching reports. Both versions refused the same unknown Bandit key. The previous code reached that refusal through an undefined name. The new code refuses it directly. With simulated tool responses I checked audit order, offline omission of the lookup, and that only the opted-in dependency check received the added variable.

I used `core.load_command` with conflicting and absent disk sources. The captured commands loaded. Missing captured members failed despite intact disk copies. Missing and mismatched digests stopped execution. The API parent and isolated child used the same captured engine despite changed disk code. A mismatched exit degraded the report. A replacement content command inside its complete package returned clean and wrote its marker. Removing or changing a required digest prevented launch. I checked the parent’s entry digest and all three high-risk designations.

All 32 Security Python files matched their shipped copies, manifest entries, locks, and release scan inventory. `python install/verify_integrity.py --target .` matched 264 records. It excluded six editable files from the tamper check and lacked base copies for 46 files in the slot check. The coordinator’s fresh install and upgrade probes at `5d64a8c22` on macOS with Cairn Python 3.13.13 matched 84 records for scientific-starter and 254 for solo-greenfield. Occupying the six and 24 new destinations respectively produced refusals with the existing installs unchanged. The installed content and full Security command probes passed.

`python -B dev/tools/test_graph.py coverage 4c53bccdb 5d64a8c22` listed 71 candidate files and reported no incomplete comparison or missing Promises. It exited 1 for 49 new uncovered rows, all in the self-hosted copies. The tests guard shipped sources and compare the two copies. Layout, prose claims, links, snippets, neutrality, and whitespace checks passed. The coordinator owns grouped graph runs. I ran no permanent tests, native Windows checks, or release check.

## Implementation closeout -- Codex -- 2026-12-15

The direct checks and [combined graph run](2026-12-15-shared-packages.md) passed after one further fixture correction. On all three hosts the output-limit test tried to read the old module’s process launcher before reaching its assertions. In `f583cb71e` it requests the limit through `run_tool` and observes the actual child through `subprocess.Popen`. The Mac probe kept 65,536 bytes and collected the child. The test still checks truncation, byte count, launch, and cleanup. No new permanent test was needed.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-16 UTC was 63.9% (1,459 of 2,282 recorded replies assigned to a plan or proposal). Meter collection incomplete (source_too_large). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

Agent turnaround sums the observed dispatches and shows their count. Timing uses the requested model. Meter usage comes from separate observations.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Implementation closeout | gpt-6.3-astra | frontier | 3 | 264206.4 | none | unknown | none |
| Verify the corrected output cap test with the graph | gpt-6.3-astra | frontier | 26 | 2119328.8 | 123.7 s | unknown | 2 |
| Diagnose the bounded output check from the Mac graph | gpt-6.3-astra | frontier | 8 | 619077.6 | none | 93.786 s (1 run) | none |
| Correct output-cap fixture | gpt-6.3-astra | frontier | 5 | 490608.4 | none | unknown | none |
| Fold code review and record the direct checks | gpt-6.3-astra | frontier | 6 | 426730 | none | unknown | none |
| Check final review corrections and installation | gpt-6.3-astra | frontier | 8 | 626624.8 | none | unknown | none |
| Respond to Security commands review&#44; preserve existing degraded report | gpt-6.3-astra | frontier | 26 | 1705038.8 | none | 142.43 s (1 run) | none |
| revising-code | gpt-6.3-astra | frontier | 12 | 1153254.8 | none | unknown | none |
| code-review | gpt-6.3-astra | frontier | 26 | 2082109.6 | none | unknown | none |
| implementation | gpt-6.3-astra | frontier | 93 | 7395164 | none | unknown | none |
| Implement remaining Security commands | gpt-6.3-astra | frontier | 61 | 5860890.8 | none | 817.85 s (1 run) | none |
| plan-security-review | gpt-6.3-astra | frontier | 12 | 1209894.8 | none | unknown | none |
| plan-review | gpt-6.3-astra | frontier | 16 | 1229774.4 | none | unknown | none |
| plan | gpt-6.3-astra | frontier | 20 | 1570714.8 | none | unknown | none |
| Plan security commands | gpt-6.3-astra | frontier | 7 | 448693.6 | none | 220.969 s (1 run) | none |

Commits: 16 before the archive commit (changed the plan or name it).

## Review outcomes

1. Taken. Match the Promise and Rule 7(c) to the existing local API exception and exclusions.
2. Taken. Name the new owners in both guides and source comments.
3. Taken. The loading plan’s fixture migration preserves the hostile-runner positive control. Verify that control here too.
4. Taken. Extend the independent network file inventory and move the Guard.
5. Taken. In `7145250b5` a reply beyond the decoder’s number or nesting limit follows the existing malformed-reply path. On Mac with Cairn Python 3.13.13, a 5,000-digit number and 12,000 nested arrays both gave exit 20 with the child’s identity, launch flag, policy, and digest intact. The normal verdicts stayed unchanged. I used disposable probes for the two limits because the existing invalid JSON case already guards that refusal class.
6. Taken. In `7145250b5` Bandit reports an unknown policy key without printing it. A readable policy with an extra key produced that refusal.
