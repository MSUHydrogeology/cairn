# Plan: Load Security packages from checked sources and share one content scanner

**Source proposal**: dev/proposals/archive/2026-12-15-codex-package-initializers.md
**Proposal costs**: omit
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Conventions](../rules/conventions.md), [Development environments](../rules/development-environment.md)

## Build summary

Load each Security command by name from its own captured sources and keep the same content checks available on a minimal install.

## What exists

At `70def62fd`, [core](../tools/_security/core/__init__.py) captures the chosen files, returns the last module it loads, and clears package search paths after each initializer runs. Adding a sibling could select the wrong entry or let an initializer import an unchecked disk copy. [Startup](../tools/tool_startup.py) already checks a literal member tuple before execution, closes imports from the start, and supports one child package. [Release](../release/security_check.py) checks committed sweep bytes independently. Archive, the commit hook, and the documentation check each load just the [content initializer](../tools/_security/content/__init__.py).

**Planned symbols.** Reuse each group with its existing Promises and related constants. The table names the new homes and the few helpers that become public for calls between modules.

| Symbol | Job |
|---|---|
| loading._load_command_sources, _load_services | Capture fixed sources under the caller's authority and build only the needed services. |
| loading.load_command | Extend _load_modules. Return the requested entry from the complete capture. Refuse missing sources before command execution. |
| loading._package | New. Pass one fixed subset by package-relative name to startup with its dependencies. |
| content.root_api | Expose _root_api. Return the supplied startup API when bound, keeping the standalone lookup otherwise. |
| text.Flag, ScanResult, load_url_allowlist, home_path_pattern, scan_text, scan_file | Preserve findings, aggregates, allowlist, home detection, optional checks, suppressions, and UTF-8 replacement. |
| _default_allowlist, _domain_allowed, _attrs, _parse_suppressions, _home_forms, _home_usable, _one | Resolve domains, markers, and usable home spellings. |
| _scan_home_path, _scan_imperative_override, _scan_egress, _scan_urls, _scan_unicode, _scan_homoglyph, _scan_html_comments | Emit the same line numbers, pattern IDs, and messages. |
| _in_ranges, _codepoint_summary, _is_scientific_unit, _char_script, _token_scripts, _is_confusable_greek, _has_two_non_latin_scripts, _token_is_confusable, _separator_accept_is_associable | Keep Unicode classification, exceptions, and marker association together. |
| text.home_hit_lines | Expose _home_hit_lines. Return matching lines from staged bytes including UTF-16, honoring Markdown line exceptions only. |
| selection.AuditError, load_audit_roots, audited_text_files | Preserve root requirements, tracked set, exclusions, limits, and resolution failures. |
| _AuditPaths, _audit_paths, _load_verified_git_read, _git_read, _resolve_git, _git_tracked, _passes_audit_filters, _in_audit_roots | Resolve project inputs, reuse the bound reader, and filter tracked paths. |
| selection.load_residual_baseline_checked, run_content_scan, check_commit_text | Reject unavailable or invalid baselines on audit, compare occurrence counts, preserve deadlines, exits and staged hit and note records. |
| _flag_fingerprint, _parse_baseline_text, _scan_urls_for_adopter_rel, _over_budget, _commit_instruction_hits, note | Match reviewed findings, select URL checks, and isolate staged failures. |
| report._audited_scope_sentence, print_summary | Name scope and apparatus, retain positional arguments, new and stale findings and failure warnings. |
| report.degraded_details | Expose _degraded_details. Give bounded root names and advice without exposing system errors or absolute paths. |

## The work

After the shared packages, ship steps 1–3 together, then step 4. Include fixtures, installer records, and byte-identical `dev/tools/` and `templates/modules/team-gated/` copies in each commit.

Proposed paths:
- dev/tools/_security/core/loading.py
- dev/tools/_security/content/text.py
- dev/tools/_security/content/selection.py
- dev/tools/_security/content/report.py
- templates/modules/team-gated/_security/core/loading.py
- templates/modules/team-gated/_security/content/text.py
- templates/modules/team-gated/_security/content/selection.py
- templates/modules/team-gated/_security/content/report.py

1. In `security.py` capture the fixed core initializer and `loading.py` together. Include both in core's bootstrap inventory. Preserve bounded reads, installed audit lock checks before execution, verified child bytes without disk fallback, and help without imports. Keep command inventories, `command_source_paths`, `load_network_policy`, and `dispatch` in core's initializer. Pass the named entry and services into loading. Capture the entire selected set before running its dependencies.
2. Land the package switch with step 1. Use `load_source_package` and literal `PACKAGE_FILES` in core, content, sweep, verify, audit, languages (child `python`), and network. Pass startup bytes through `startup_source` and dependencies through initializer attributes. Replace audit and verifier parent imports with the same bound functions, content package, and language objects. Load the common network package alone for verified policy parsing, checking completeness before use. For api or web load just its selected facade via `load_source` beneath the unique package with its empty search path. Clean failed registrations. Keep arguments and refusal receipts unchanged.
3. In `dev/release/security_check.py` keep an independent fixed sweep list, initially the initializer alone. Verify each executable against the Git object and checkout before loading the package. Both callers retain the captured Git reader and `__cairn_sweep_source__` initializer bytes. Bind the checked policy path and bytes on the package before use. Keep the initializer and policy digests distinct.
4. Split content into `text.py`, `selection.py`, and `report.py`. Keep CLI and audit sequencing and explicit public exports in the initializer. Include all members in content and audit inventories. In `archive.py`, `_intent/conflict.py`, and `tests/check_cairn.py` use startup's package reader with the correct installed or template origin. Preserve absent and failed check notices, hit refusal before writes, and the documentation gate's required scanner.

Register core and content additions under mandatory content-security in `install/_scaffold/config.py` and as unchanged paths in `install/_scaffold/layout_catalog.py`. Refresh `dev/.cairn/cairn-lock.yml`, package descriptions, and affected `install/SAFETY.md` references. Keep the verifier designation on both channels.

## Scope check

Preserved. No doctrine surface. The sweep plan expands both sweep lists and worker inputs. The remaining commands plan expands its package lists. Keep every existing limit and independent check at its trigger.

## Shown working

- Move Guards, source checks, temporary trees, and planted markers with their definitions. Compare public signatures and within-load exception identities. Exercise all content modes, suppression and baseline cases, staged and archive hits, and documentation scans through `tests/test_content_scan.py`, `tests/test_security_stack.py`, `tests/test_intents.py`, `tests/test_archive.py`, and `tests/test_check_cairn_content.py`.
- Probe named dispatch including both network entries and policy parsing with absent or conflicting disk sources. Exercise a relative import during initialization. In audit and `tests/test_security_verification.py` fixtures omit a member and its digest despite a good disk copy, then change bytes under the old digest. Require refusal before a planted marker runs and success after restoration. Retain the release comparison and policy substitution checks in `tests/release/test_security_check.py`.
- Carry complete packages through `tests/test_security_net.py`, `tests/test_security_finding_confidentiality.py`, `tests/security/test_git_read_routes.py`, and `tests/release/test_portable_security_sweeps.py`. Check the release scan inventory and twin lists in `tests/test_security_lint.py` and `tests/test_reference_scripts.py`.
- Check twins, manifest, and integrity in fresh and staged then applied upgrades for content alone and full Security. An occupied new destination must leave it, the old package, and lock untouched. Use graph selection and coverage on committed changes, resolve missing Promises, and record commands, interpreters, results, and gaps. Run standing prose gates and applicable installer safety checks.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Codex (usual) -- 2026-12-15

Keep the captured Git reader available inside content selection and preserve the encoder’s independent check of scanner coverage. I compared `d5be34fe9` with the accepted proposal at `70def62fd`. I ran Code Map, searched the command and scanner callers, and read saved Mac graph records. Those results predate the split. I ran no permanent tests.

**Foundations**

1. **What already exists?** `tool_startup.load_source_package` handles exact membership, relative imports, and cleanup within a package. Core already captures each command’s sources. The similarly named `prose.load_command` lacks this security contract.
2. **Is the arc complete?** The proposal’s standalone callers and the release check are covered. A dependency and a test reach through the current initializer.
3. **Is there a simpler set of changes, including fewer tests?** Keep the existing tests and extend the planned capture probe to resolve the audited files. Help or an import alone cannot exercise that path.

**Findings**

1. `tool_startup.py` assigns supplied attributes only to the package root in `load_source_package`. Content reads the Git reader and verified-source marker from its own globals at lines 1154–1165. Moving those statements unchanged into selection would miss both and try disk again. Read both bindings from the package root. In the conflicting-disk case, exercise file selection with the captured reader and require the verified path to refuse a missing reader.
2. `tests/test_session_encoder.py` lines 105–125 build the display safety check from the scanner’s private Unicode tables. Public re-exports alone will lose that check. Follow the tables to their new owner and move the computed-load Guard with them. Also retarget the scanner symbol Guards in `tests/test_generated_output_scan.py` and `tests/test_skills_security.py`. Preserve the live comparison without copying ranges.

## Plan review -- Codex (Security Review) -- 2026-12-15

Keep the mixed-installation control sensitive to a missing audit entry after package loading changes.

**Foundations**

1. **What already exists?** I checked Code Map and traced `dispatch`, `load_network_policy`, and the three separate content callers at `d5be34fe9`. Startup checks literal membership before running the initializer. The release checker independently checks the candidate against Git.
2. **Is the arc complete?** The plan covers both bootstrap sources and the command inventories. I confirmed the usual review’s binding concern with a temporary two-file package through `load_source_package`. The sibling saw neither supplied value in its globals. Importing the reader from the package returned the original object.
3. **Is there a simpler set of changes, including fewer tests?** Retain the current mixed-tree cases and adjust the successful-load fixture in place. The existing digest mismatch case still needs its marker to stay absent.

**Finding**

1. In `tests/test_security_stack.py`, `test_a_mixed_tree_makes_the_audit_degraded` writes a scanner containing only `main` for the `no-audit-mode` case and updates its lock digest. After step 2, `tool_startup.py` will reject that source for missing `PACKAGE_FILES`. Exit 20 would still satisfy the check even if `run_injection_pass` stopped refusing a bound scanner without an audit entry. Start with the complete installed scanner, disable only its exported `audit` callable, and refresh the fixture digest. Confirm the initializer ran and the installed audit degraded. Keep the good installation as a control.

I checked the plan and committed sources. I ran no permanent tests. The new dispatch and installed behavior remain unverified.
