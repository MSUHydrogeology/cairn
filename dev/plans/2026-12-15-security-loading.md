# Plan: Load Security packages from checked sources and share one content scanner

**Source proposal**: dev/proposals/archive/2026-12-15-codex-package-initializers.md
**Proposal costs**: omit
**Status**: awaiting-code-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: plan usual e6c0c87d9 (Codex, 2026-12-15); plan security 9cda0f97e (Codex, 2026-12-15)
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
4. Split content into `text.py`, `selection.py`, and `report.py`. Keep CLI and audit sequencing and explicit public exports in the initializer. Include all members in content and audit inventories. In `archive.py`, `_intent/conflict.py`, and `tests/check_cairn.py` use startup's package reader with the correct installed or template origin. Preserve absent and failed check notices, hit refusal before writes, and the documentation gate's required scanner. Read the Git reader and verified-source marker from the root of the captured package. Refuse a missing verified reader before any disk lookup.

Register core and content additions under mandatory content-security in `install/_scaffold/config.py` and as unchanged paths in `install/_scaffold/layout_catalog.py`. Refresh `dev/.cairn/cairn-lock.yml`, package descriptions, and affected `install/SAFETY.md` references. Keep the verifier designation on both channels.

## Scope check

Preserved. No doctrine surface. The sweep plan expands both sweep lists and worker inputs. The remaining commands plan expands its package lists. Keep every existing limit and independent check at its trigger.

## Shown working

- Move Guards, source checks, temporary trees, and planted markers with their definitions. Compare public signatures and within-load exception identities. Exercise all content modes, suppression and baseline cases, staged and archive hits, and documentation scans through `tests/test_content_scan.py`, `tests/test_security_stack.py`, `tests/test_intents.py`, `tests/test_archive.py`, and `tests/test_check_cairn_content.py`. Follow the live Unicode tables and computed-load Guard in `tests/test_session_encoder.py`. Move the scanner Guards in `tests/test_generated_output_scan.py` and `tests/test_skills_security.py`.
- Probe named dispatch including both network entries and policy parsing with absent or conflicting disk sources. Exercise a relative import during initialization. In audit and `tests/test_security_verification.py` fixtures omit a member and its digest despite a good disk copy, then change bytes under the old digest. Require refusal before a planted marker runs and success after restoration. Retain the release comparison and policy substitution checks in `tests/release/test_security_check.py`. Exercise actual file selection with a captured reader and a missing verified reader. Keep the complete scanner in the mixed-install case, disable just its audit callable and refresh its fixture digest. Show it loaded and degraded, with a working installation as control.
- Carry complete packages through `tests/test_security_net.py`, `tests/test_security_finding_confidentiality.py`, `tests/security/test_git_read_routes.py`, and `tests/release/test_portable_security_sweeps.py`. Check the release scan inventory and twin lists in `tests/test_security_lint.py` and `tests/test_reference_scripts.py`.
- Check twins, manifest, and integrity in fresh and staged then applied upgrades for content alone and full Security. An occupied new destination must leave it, the old package, and lock untouched. Use graph selection and coverage on committed changes, resolve missing Promises, and record commands, interpreters, results, and gaps. Run standing prose gates and applicable installer safety checks.

## Implementation evidence

I committed the command loader in `601862cd8` and the scanner in `5b3968f59`. With Cairn Python 3.13.13 on macOS I ran temporary probes through `security.py`. Each of the six captured commands returned the planted result with its argument tail intact. An initializer imported a captured network member despite a conflicting disk copy. Policy parsing loaded neither facade. The audit and Python plugin shared one exception class.

I compared the 15 public scanner declarations with the previous initializer. A verified scan selected tracked files with conflicting disk sources and failed with exit 2 without its reader. I checked staged findings and both archive loaders. Removing each lock record for `core/loading.py` and `content/text.py`, then changing each file under the old digest, made audit return 20 before the Git marker ran. Restoring each input let the marker run. The shipped copies and hashes matched. I checked both verifier designations, layout, prose, documentation, and whitespace.

The coordinator checked fresh installs and upgrades from `d5be34fe9` at `5b3968f59` with Cairn Python 3.13.13. Integrity matched 84 scientific-starter and 239 solo-greenfield records. All six and nine occupied destinations respectively were detected without changing installed files. The installed scanner distinguished clean and flagged text.

`python -B dev/tools/test_graph.py coverage ceca22bac 5b3968f59` listed 76 candidate files, no incomplete comparison, and no missing Promises. Its nine new uncovered rows are self-hosted declarations. Tests guard their shipped definitions and compare the copies. The coordinator owns grouped graph runs. I ran no permanent tests, Windows checks, or release checks.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Review outcomes

1. Taken. Bind both values on the content package and exercise selection against conflicting files.
2. Taken. Preserve the encoder comparison and move the scanner Guards to their owners.
3. Taken. Keep the mixed installation loadable so the no-audit case still tests the missing entry.

## Code review -- Codex -- 2026-12-15

**Finding 1. Restore the check for runner code executing during import.** In `tests/test_security_verification.py` lines 1988–1992 at `5828fd189`, `_install_hostile_runner` moves the script inside `main`. A verifier that imports a runner before rejecting its binding could now pass the marker check at line 2205. I found no such execution in the current verifier.

I reproduced the difference on Mac Python 3.13.13 with a disposable marker and the committed startup loader. After import, before calling `main`, the marker existed with the original fixture and was absent with the revised one. Both wrote it by the end of `main`. Keep the original package source, append the script at module scope, then define the former zero-returning `main`. That version restored the import marker in my probe. Keep the existing positive controls and refusal assertions.

**Foundations**

1. **What already exists?** I traced `load_command` to startup’s `load_source_package`. The new helper selects the captured subset and binds dependencies. The existing loader restricts imports from initialization onward.
2. **Is the arc complete?** I compared `ceca22bac` with `5828fd189`, verified 14 tool pairs and lock hashes, and traced both network entries, verified reader refusal, release sweep inputs and the three scanner callers. I found Promises on the changed public definitions and no outside calls to moved private functions.
3. **Is there a simpler set of changes, including fewer tests?** The existing fixture can cover early execution. I found no other weakened check, limit or skip.

planned symbols checked: all 15 groups from `loading._load_command_sources` through `report.degraded_details`. The constructors moved with `_AuditPaths` and `AuditError`. Name searches and Code Map showed no duplicate to reuse.

I read the handoff coverage summary. I ran no permanent, Windows or release tests.
