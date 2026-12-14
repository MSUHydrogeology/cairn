# Plan: Move audit, network and local verification under the security command

**Source proposal**: [Security toolset](../../proposals/archive/2026-12-14-codex-security-toolset.md)
**Proposal costs**: omit
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: plan usual 88207200a (Codex, 2026-12-14); plan security b9631be3c (Codex, 2026-12-14); code usual de6af6456 (Codex, 2026-12-14)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Conventions](../../rules/conventions.md)

## Build summary

Move the Python audit, local verifier, API and website checks behind the shared security command while preserving when they run and what their results mean.

## What exists

The [Python audit](../../tools/_security/audit/__init__.py) runs integrity preflight, then content, Bandit, installed Python source integrity and pip-audit in that order. The [local verifier](../../tools/_security/verify/__init__.py) owns a fixed list of permitted child checks. Its bounded wait and output-size count match the audit's except for who stops the process. [Session handoff](../../tools/_session/handoff.py) stops its own Meter child. [Git read](../../tools/git_read.py) has its own bounded Git process, environment and executable binding. Reuse neither process wrapper. Use [startup](../../tools/tool_startup.py) for trusted root and source loading through the shared command. The [test graph language table](../../tools/_test_graph/languages/__init__.py) shows fixed selection by identifier. Reuse its shape. Keep audit independent of the test graph and of Architecture's source outlines, which cannot establish scan coverage.

The [network engine](../../tools/_security/network/__init__.py) shares policy parsing, transport and reporting. The previous packaging installed a separate copy per command. Use the plan for shared commands and release wiring for launcher closure and verified loading. The installation plan owns mappings, guide edits and migration.

**Planned symbols.** Move existing Promises with their owners. Group moved names from the same source below. Give public network class methods their existing or class-level Promises.

| Symbol | Job |
| --- | --- |
| audit.main, AuditDegraded, load_lockfile | Move the audit command, its failed-preflight result and lockfile reader. Preserve audit output and exit meanings. |
| audit.required_apparatus_dsts, integrity_preflight | Extend the required file list to the fixed new layout. Refuse missing or changed required records and source before running checks. |
| audit.run_injection_pass, run_adopted_executable_gate | Move the content audit and installed Python source integrity check. Preserve their result mapping and distinguish skipped work from completed work. |
| audit.aggregate_tier, parse_pass_env | Move the existing severity order and explicit environment-variable selection. |
| core.process.wait_bounded | Extract the existing combined-byte and wall-clock wait loop. Return timeout and overflow to the caller for cleanup. |
| core.process._combined_size | Move the shared count of captured stdout and stderr. |
| languages.plugin_for | New fixed lookup. Return the installed plugin for a supported language or report it as unsupported. |
| languages.python.prepare_checks | New entry point. Validate the approved Python target and return the existing source and dependency checks with their result and evidence through caller-supplied execution. |
| languages.python.validate_python_package, BanditPolicy, load_bandit_policy, run_bandit_pass | Move package containment, optional threshold validation and source finding classification. |
| audit.ToolRun, escape_controls, build_child_env, describe_child_env | Move the audit's child evidence, escaping and explicit environment. Pass its bounded runner to the Python plugin. |
| languages.python.Coverage, LocalBuilds, CondaScope | Move the Python dependency evidence records and keep unknown and unaudited counts distinct. |
| languages.python.pip_audit_argv, active_pip_audit_version, classify_pip_audit_output, run_pip_audit_pass | Move the pinned service, dependency status, schema and opt-in query handling. |
| languages.python.local_build_disposition, survey_local_builds, installed_distribution_names, resolve_declared_closure, conda_non_coverage, annotate_reachability | Move Python and Conda inventory, declared dependency reachability and reporting. Reachability changes no result tier. |
| verify.RegistryEntry, build_arg_parser, main | Move the permitted local checks, their command parser and result validation. Keep unsupported checks incomplete and empty selection not applicable. |
| verify._bind_runner, _run_child, _load_api_local_credential_names | Extend existing helpers to capture matched source bytes and use them for isolated children and API policy parsing. |
| network.EngineIncomplete, verify_engine_complete | Move the engine completeness checks and refusal. Preserve the incomplete-engine result before reading policy or credentials. |
| network.api.main, network.api.build_arg_parser, network.web.main, network.web.build_arg_parser | Move each command and its arguments, exact permissions, policy and findings. |
| network.policy.credential_env_name, Policy, parse_policy, load_policy | Move strict versioned policy parsing and scoped credential names. |
| network.net.canonical_ip, classify_address, is_address_literal, require_loopback, normalize_host, NormalizedUrl, normalize_base_url | Move address and URL checks without changing accepted targets. |
| network.net.Connection, open_validated_connection, tls_context, Response, perform_request, classify_redirect | Move transport, TLS and reply evidence with the existing target and request limits. |
| network.report.SecurityRefusal, sanitize_channel, scrub_terminal, has_control_characters | Move refusal and display sanitization. |
| network.report.magnitude_bucket, value_magnitude, Fingerprinter, status_class, build_finding | Move the redaction and observation constructors. Preserve what a finding can reveal. |
| network.report.create_report_dir, write_report, render_details, child_document, result_line, emit_result | Move private report writing and the separate human and machine formats. |

## The work

1. Keep byte-identical package twins in `templates/modules/team-gated/_security/` and `dev/tools/_security/`. In both, use the relative files audit/__init__.py, core/process.py, languages/__init__.py, languages/python/__init__.py, verify/__init__.py and network/{__init__,api,web,net,policy,report}.py. Keep the old commands working until the installer switches their routes. The launcher selects `audit`, `verify`, `api` or `web` from its fixed command table. Preserve the argument remainder and direct entry points used by callers. For `verify local`, defer the child's sources until its check is selected and bound.
2. Put common audit orchestration in `audit/`. Verify the fixed audit apparatus, including shared code and the content inputs it uses. Keep both the content audit and the later installed-source integrity check. Hand the approved settings to the plugin selected by identifier. It prepares source and dependency checks before the existing preflight success line. The coordinator orders the checks and reports their status and evidence without interpreting a scanner's output. Preserve Python's package refusal, Bandit settings, pip-audit and Conda coverage, aggregate precedence and printed labels. A project without Python settings can use the other commands. An audit requested with missing required settings or an unsupported language reports that gap. Keep network permission with the existing explicit CLI opt-in and pinned dependency service. Supply bounded execution and its permitted environment from the audit owner.
3. Move the wait loop and combined output accounting into `core/process.py`. Keep each caller's cap, deadline, polling, decoding, child environment, process termination and cleanup. Move engine files under `network/` and use that one checked copy from API, website and the verifier's API policy parser. Preserve the loopback and deployed modes, target approval, credentials, report confidentiality and incomplete results, including for unconfigured policy examples.
4. In `verify/`, intersect authoritative `security.checks` with the existing declared capability set before looking up the admitted check. A legacy lock without the new record uses the old roster during the transition. A present empty record stays empty. An unreadable or malformed authoritative record degrades. The baseline install and mere presence of optional code confer no authority to dispatch a child. Preserve the fixed content, API and website child argument vectors after the new command name. Preserve policy bindings, local-only credentials, timeout, output caps and strict result and exit-code validation. Preserve the separate not-applicable result.
5. Give each admitted child a fixed list of executable inputs, including the launcher, its selected command and all shared dependencies. The verifier uses its existing lockfile checks to bind that list and captures the bytes it actually hashed. API credential selection in the parent consumes the same verified engine bytes. Pass only the captured source set through a bounded private handoff to an isolated interpreter with its existing neutral working directory, environment and closed standard input. The bootstrap supplies the captured bytes to the shared command and compiles the launcher from them. A missing, altered or unexpected executable input degrades before child code runs. Keep the protected registry and independent release checks at their existing triggers. The installation plan carries the guide and protected verification language to their active homes.

Before loading the audit command, the launcher binds its entire required source set from the lockfile and executes those bytes. Keep the audit's own apparatus and settings preflight. Reject a current lock with missing or malformed `security.checks`, including duplicate JSON keys. An explicit legacy security module ID with no current bundle ID or launcher record identifies the old format. A current empty check list stays empty. The launcher owns the fixed exit-20 `engine_incomplete` report for a missing or changed API or website engine file. It emits the report before policy or credentials are accessed.

## Scope check

Same as the accepted proposal for the optional tools. This plan ships only the Python plugin. For a future project selecting Python and JavaScript, the fixed registrations would bind each plugin's source and pass its approved settings. The Python plugin would prepare the package checks and the JavaScript plugin would prepare its own lockfile check. If Bandit found a finding and the JavaScript dependency tool were missing, the audit would report both results and exit 20 under the existing severity order. The coordinator would display each declared result without parsing either tool's output. The shared command plan owns content, sweeps and the independent release loader. The installation plan owns the handoff of old commands, settings and check selections.

## Shown working

- Run `tests/test_security_stack.py` and `tests/test_security_audit_threshold.py` through the graph. Keep the existing package, Bandit, pip-audit/Conda, missing-tool, timeout, byte-cap and cleanup cases. Trace a missing required tool and an opt-in dependency check with offline results through the plugin and audit command. Check a non-Python project without package settings and a content-only installation without optional sources.
- Run `tests/test_security_verification.py`, `tests/test_security_net.py`, `tests/test_api_access_security.py`, `tests/test_web_hosting_security.py` and `tests/test_security_finding_confidentiality.py` through the graph. Use the existing loopback and offline fixtures. Exercise the normal launcher, verify the existing verdict and result formats, and check a verification-only installation with no admitted legs. Retain each existing security refusal and confidentiality test at its actual source owner.
- Plant a disposable marker in changed shared code in a scratch installation. For an admitted verifier check, confirm the digest refusal and absence of the marker before the child runs. Check the API policy parser's binding too. Replace a source path after capture and confirm isolated startup uses the captured bytes. Coordinate the independent direct-release marker check with the shared command plan. Record commands and results for the new verification checks.
- Check byte-identical copies, moved Promises and narrow Guards. Run `python -B dev/tools/test_graph.py coverage BASE HEAD` at implementation handoff and the standing prose checks on this plan.

During the existing mixed-tree audit and missing-engine checks, route a changed dependency through the launcher and check that a marker in the source cannot execute. Exercise genuine legacy, missing current and explicitly empty current admission records through `verify local`.

**Implementation evidence.** Cairn Python 3.13.13 compiled the changed sources and test files. On macOS, the installed launcher returned 5 for an inactive API policy and 0 for a bound disposable website child that printed a valid report. Removing an engine member made the API command return 20 with `engine_incomplete` before policy processing. Editing the installed Python plugin to write a marker made the audit return 20 at preflight. The marker stayed absent.

## Review outcomes

1. Usual review found no change to make.
2. Taken. The launcher binds the audit source set before first execution, with a mixed-tree marker check under Shown working.
3. Taken. The current and legacy lock rules name positive evidence and the verification cases exercise all three admission states.
4. Taken. The launcher owns the fixed engine refusal, with the API and website public command paths in Shown working.
5. Taken, code review 1. The verifier fixture in `eca8cdaf7` selects a real legacy website check and then requires an explicitly empty current record to suppress it.
6. Taken, code review 2. The same fixture replaces the policy parser after capture. Closeout records the marker evidence and the coordinated graph and coverage commands.

## Implementation closeout -- Codex -- 2026-12-14

I used the [approved Mac batch](2026-12-14-security-install-and-upgrade.md#approved-mac-graph-files) with Cairn Python 3.13.13. The audit, threshold, network, API, website and confidentiality files passed. The shared network fixtures now supply the project root the launcher requires. A missing required tool gave a degraded result. Offline dependency cases kept an incomplete check distinct from a pass. In the mixed-tree audit, changing the scanner after installation gave exit 20 and its marker did not run. Only the Python plugin ships. A second language would supply its own checks and results, so a Python pass could not stand in for an incomplete check in that language.

After the argument correction, five verifier cases still targeted the old Git reader. I retargeted the marker and refusal cases to the package. A parallel Mac graph run at `52f009e7e` passed the verifier, content and audit files. I confirmed `python -B dev/tools/test_graph.py run --preview --retry --files tests/test_security_verification.py tests/test_content_scan.py tests/test_security_stack.py` needed zero launches. Replacing the child source at process launch or the policy parser after capture left both markers absent. An altered API engine member stopped dispatch before child launch or credential access. A legacy website selection without a recorded launcher stopped with exit 20. After the staged upgrade the child ran and reported incomplete evidence (5). An explicit empty selection returned not applicable (0).

I used local fixtures and loopback services only. I ran no live service checks or second-host audit. `python -B dev/tools/test_graph.py coverage bfc32c9c9 1d4e4fd1a` flagged two possible moves. I checked the Promises on `load_lockfile` and `required_apparatus_dsts` in the audit package and their guards in `tests/test_lockfile_provenance.py`.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-14 UTC was 80.7% (7,187 of 8,902 recorded replies assigned to a plan or proposal). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| closeout | gpt-6.3-astra | frontier | 14 | 945828.8 | none | unknown | none |
| Integrate verifier fixture with Git reader split | gpt-6.1-terra | medium | 6 | 54582.2 | none | unknown | none |
| Resolve verifier argv failure | gpt-6.1-terra | medium | 5 | 36207.6 | none | unknown | none |
| Resolve verifier graph failures | gpt-6.1-terra | medium | 33 | 229918 | none | unknown | none |
| verification | gpt-6.3-astra | frontier | 2 | 186280 | none | unknown | none |
| revision | gpt-6.3-astra | frontier | 10 | 859227.2 | none | unknown | none |
| Resolve network fixture failures | gpt-6.1-terra | medium | 15 | 92042.4 | none | unknown | none |
| Resolve verification comparison | gpt-6.1-terra | medium | 16 | 92871.6 | none | unknown | none |
| Address code review verification evidence | gpt-6.1-terra | medium | 8 | 31770 | none | unknown | none |
| code-review | gpt-6.1-terra | medium | 10 | 49054.6 | none | unknown | none |
| implementation | gpt-6.2-sol | high | 82 | 2073337.2 | none | unknown | none |
| internal plan security review | gpt-6.2-sol | high | 14 | 210189.6 | none | unknown | none |
| plan-review | gpt-6.1-terra | medium | 8 | 31717.8 | none | unknown | none |
| plan | gpt-6.2-sol | high | 17 | 259236 | none | unknown | none |

Commits: 10 before the archive commit (changed the plan or name it).
