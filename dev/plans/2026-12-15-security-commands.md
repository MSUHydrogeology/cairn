# Plan: Show how Security runs audits and verifies local checks

**Source proposal**: dev/proposals/archive/2026-12-15-codex-package-initializers.md
**Proposal costs**: omit
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Conventions](../rules/conventions.md), [Development environments](../rules/development-environment.md)

## Build summary

Keep the order of checks visible at each command’s entry point and give each operation a named module.

## What exists

At `70def62fd` I traced [audit](../tools/_security/audit/__init__.py) and [verify](../tools/_security/verify/__init__.py) to the same process service. Audit classifies tool output. Verify accepts only a matching child report and exit code. Reuse the service and keep those rules separate. [Language selection](../tools/_security/languages/__init__.py) already supplies one exception and chooses Python by name. The [network package](../tools/_security/network/__init__.py) checks its members before either command reads a policy.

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
3. Keep verifier argument parsing, `main` and per-check sequencing in its initializer. Move selection and admission to `registry.py`, record and policy checks to `binding.py`, execution to `child.py` and validation and reporting to `results.py`. Preserve legacy admission, empty selection, unsupported checks and malformed records as distinct cases. Send the checked bytes to the child. Keep `runner_digest` the parent’s hash of the registered entry file. Preserve the API exception for local credential names.
4. Move network completeness to `engine.py`. Include it in the shared engine for both commands and the parent policy reader. Keep each command’s own entry separate. Import policy, transport and report inside the check so a missing member retains its refusal.
5. For each move, re-export existing public objects and use services supplied to the initializer. Extend each root’s literal `PACKAGE_FILES` and core’s fixed lists together. Languages owns the nested Python list. Keep `ENGINE_MEMBERS` equal to the shared network list. Register each new member under Security in `install/_scaffold/config.py` and `install/_scaffold/layout_catalog.py` with unchanged old and new paths. Refresh `dev/.cairn/cairn-lock.yml`. Move narrow Guards and fixture substitutions to actual owners, including copied member lists. Keep negative controls and host coverage.

## Scope check

Preserved. The doctrine surface is [installer safety](../../install/SAFETY.md). Keep the high-risk designation in the verifier initializer and `dev/modules/security.md`. Carry the full comment with the registry too. Update Rule 7, its verification command and package descriptions. Keep the independent security and release checks at their existing triggers. No additional permissions or dependencies.

## Shown working

- Compare public names, signatures, exception identities within each load, verdicts, refusal order and report fields. Check the designation in all three files. Extend the installed tamper check to the registry while retaining the guide and dispatcher.
- Exercise offline audit, local verification and loopback checks through the graph. Use the affected cases in `tests/test_security_stack.py`, `tests/test_security_audit_threshold.py`, `tests/test_security_verification.py`, `tests/test_security_net.py`, `tests/test_security_finding_confidentiality.py` and the API and website suites.
- In disposable captures, run named entries with absent or conflicting disk sources. Remove a member and its digest despite a good disk copy. Alter a bound source with a marker. Require refusal before execution. Check the parent API parser and isolated child use the same captured engine.
- Compare twins, manifest, lock and release scan inventory. Install and upgrade content alone and full Security. Run the installed commands and integrity check. Occupy a new destination and confirm stage and attempted apply leave the file, tools and lock untouched.
- Check committed graph coverage and resolve incomplete comparisons and missing promises. Record commands, interpreters, results and gaps. Run standing prose gates.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Codex (usual) -- 2026-12-15

Reconcile the verifier’s credential promise and the registry’s documented location with the planned split. I checked the proposal at `70def62fd` against `d5be34fe9`. I ran Code Map, traced command and test callers, and read earlier Mac graph results. I ran no permanent tests or network checks.

**Foundations**

1. **What already exists?** The verifier’s `_evaluate_capability` already checks cleanup, decoding, identity, and exit agreement in order. Extract that sequence. I compared both `_read_capped` helpers. Audit returns a separate overflow flag for each stream, while verification reads only standard output after shared supervision.
2. **Is the arc complete?** The plan keeps the shared network engine in the parent and child and the registry under the installed integrity check. Some statements would still direct readers to the wrong file.
3. **Is there a simpler set of changes, including fewer tests?** Keep the existing configured API and no-proxy cases in `tests/test_security_verification.py`. They already distinguish the exception from unrelated child launches.

**Findings**

1. Verifier line 65 promises no child receives a credential. Rule 7(c) in `install/SAFETY.md` makes the same claim. Lines 217–225 and 814–825 pass values for names derived from the validated local API policy. Match both descriptions to the existing exception. Keep deployed credentials, unrelated variables, and proxies excluded. Preserve the positive and negative assertions at test lines 1611–1695 and 2072 onward.
2. `templates/modules/team-gated/security.md` line 230 and its installed copy locate the registry inside the dispatcher file. Verifier lines 321–323 say that file also validates the reply. Update the guide and source references to identify the registry, binding, and reply validation owners. Retain the full designation and admission duties where the plan specifies them.

## Plan review -- Codex (Security Review) -- 2026-12-15

Preserve the positive content control for the verifier and the independent inventory of installed network files.

**Foundations**

1. **What already exists?** I checked Code Map and searched the committed commands at `d5be34fe9`. The registry separates selected checks from admitted ones. The parent binds the entry digest and passes the captured engine to the policy parser and child. Keep that sequence when extracting `validate_reply`.
2. **Is the arc complete?** The plan covers all three files bearing the review designation. I traced the independent integrity check in `tests/test_security_verification.py` and found two fixture dependencies below.
3. **Is there a simpler set of changes, including fewer tests?** Adapt the existing controls. Keep the network inventory independent of the installer and of `ENGINE_MEMBERS`.

**Findings**

1. `_install_hostile_runner` in `tests/test_security_verification.py` replaces the entire content initializer with a script and refreshes its digest. The loading plan introduces a mandatory literal `PACKAGE_FILES`. Without it, startup refuses the positive `control-content` case before its execution marker, so an absent marker in a damaged case proves little. When switching loaders, retain the complete installed content package and substitute only its command function. Check that the control reports clean and writes the marker. Keep the damaged cases requiring no launch.
2. `tests/test_security_capability_install.py` line 221 counts only the six existing network destinations. Its manifest test would still pass with the new engine missing. Add `engine` to that independent set and move the `verify_engine_complete` Guard at line 20 to its owner. Include this protected file in the affected checks. Keep the existing collision and changed-member refusals.

I read the plan, implementation, and controls. I ran no permanent tests, child commands, or network checks. Installed behavior after the split remains unverified.
