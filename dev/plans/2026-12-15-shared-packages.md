# Plan: Give shared services and language plugins clear owners

**Source proposal**: dev/proposals/archive/2026-12-15-codex-package-initializers.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: none yet
**Rules that apply**: [Conventions](../rules/conventions.md), [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md), [Environments](../rules/development-environment.md)

## Build summary

Separate command selection from supervision, shared state, and caching while keeping callers on the same public imports.

## What exists

At `70def62fd` the five packages already have clear boundaries around operating systems, providers, and language plugins. Within them, the graph’s plugin guide also owns the saved fact format. Git workers import the same cancellation query as their parent. A second copy of that state could leave a cancelled operation running. The file service already shows how to re-export a sibling from an explicitly loaded package.

**Planned symbols.** Reuse these definitions with their full existing Promises. Each group moves together because its members share state or one decision. The rows summarize the contracts and supply missing public Promises. Keep constants with their users and re-export existing public names. No new service or wrapper.

| Symbol | Job |
|---|---|
| ProcessError | Report why launch or supervision failed. |
| ProcessResult | Separate a completed command from failure and retain cleanup status. |
| _stop_group | Stop the owned group before collecting the leader. |
| _combined_size | Count bytes across output files. |
| _wait_bounded | Observe exit, overflow, and deadline without losing ownership. |
| run_files | Expose the former _run_files to run. Supervise file output within the combined limit and deadline. Preserve cleanup failures without hiding the first failure. |
| cancellation_requested | Consult this reader’s callback. |
| set_cancel_check | Set or clear the callback for all paths in this reader. |
| ReadResult | Carry status, output, code, and refusal reason. |
| ReadResult.ok | Require completion and a zero exit. |
| Snapshot | Keep executable or index identity, path, and digest together. |
| provider_for | Return a registered provider or None. |
| copied_history | Resolve a unique proof format even after consent changes. Reject missing or ambiguous formats. |
| verify_forks | Compare histories within a provider and return proofs and conflicts. |
| inferred_project_reasons | Identify inferred project evidence including older rows. |
| unattributed_reason | Return the provider’s reason or None. |
| reuse_source_analysis | Share parses for one nested operation. The graph also shares cached facts. End both scopes on exit. |
| source_fact | Reuse equal arguments inside that operation only. The graph delegates to the source package. |
| TestFiles | Describe a backend’s test filename rules and support folders. |
| TestFiles.declaration_extension | Return the native suffix or an empty string for a custom name check. |
| TestFiles.test_name | Apply the custom check or the declared stem and suffix rules. |
| test_files | Return the registered naming rules or None. |
| source_package | Load this graph’s checked readers independently of Architecture. |
| reader_for | Select the adapter for the shared reader or None. |
| runner_for | Load only the requested registered runner. Raise ValueError for an unknown backend. |
| interpreter_version | Distinguish running Python versions in saved keys. |
| _freeze_config_value | Freeze nested settings for lookup. |
| _reader_config_key | Keep only settings affecting a read. |
| _sort_encoded | Order serialized values consistently. |
| _encode_fact | Encode supported facts. |
| _decode_fact | Restore typed facts and reject malformed values. |
| _bytes_hash | Hash the input bytes. |
| _settings_digest | Hash the selected settings. |
| _entries_digest | Checksum the entries. |
| FactCache | Preserve format, version, checksum, shape, and eviction rules. |
| FactCache.from_data | Return an empty cache on mismatch. |
| FactCache._raw_digest | Reuse input hashes. |
| FactCache._config_digest | Reuse settings hashes. |
| FactCache.entry_key | Distinguish interpreter, operation, reader, path, input, settings, and arguments. |
| FactCache.lookup | Return a hit and value or a miss, dropping corrupt rows. |
| FactCache.store | Save an encoded value and mark the cache dirty. |
| FactCache.to_bytes | Serialize within both limits or return None. |
| attach_fact_cache | Bind the saved cache to an active command. |
| _cached_call | Reuse a fact or calculate it even when caching fails. |
| summarize | Return the reader summary for the given bytes, settings, names, and flags. |
| definition_digests | Return the reader’s opacity flag and definition hashes. |
| block_digests | Return the reader’s Promise hashes. |
| file_digest | Return the reader’s digest or fallback blob. |
| guard_declaration | Return the reader’s declaration or None. |
| test_hash | Return the test hash or None for unavailable or opaque source. |
| owner_hash | Return the named owner’s hash or None, reusing supplied layouts. |

## The work

1. In `dev/tools/_bounded/process/`, keep `run` and `run_text` as the entry points. Move shared types, the grace period, and file supervision to `supervision.py`. Bind inspection once. Import platform helpers after their shared types exist. In `_git_read/`, give `state.py` the limits, forms, results, and sole callback. Import these before workers. Keep the injected services and literal package lists at the roots.
2. In `_meter/providers/`, put lookup and dispatch in `registry.py`. Keep each format in its provider. In `_source_analysis/`, put operation reuse in the existing `facts.py`, import it before readers, and keep reader selection visible. In `_test_graph/languages/`, retain the plugin guide and public imports. Put naming and lazy selection in `registry.py` and memoization, fact calls, and serialization in `fact_cache.py`. Keep the graph and reader formats unchanged.
3. Mirror all changes under `templates/skills/_lib/` and `templates/modules/default-on/`. For each runnable commit update the applicable mappings in `install/_scaffold/config.py` and `layout_catalog.py`, the independent fixed service lists in Security core and `dev/release/security_check.py`, and the upstream lock. Use the installer’s existing ownership and no-overwrite checks. Keep its initial verification intact.
4. Retarget the exact moved Guards in Git reads, graph selection, MATLAB reader, and native runner tests. Point interpreter substitutions at their owner. Check captured fixtures, default installs, and release checks for incomplete copies. Keep program checks, denials, and controls.

## Scope check

First of four plans. This plan carries proposal costs. Security loading and content follow, then the sweep and the remaining commands. No doctrine change, new dependency, global loader, test selection rule, or saved format change.

## Shown working

- Compare exports, signatures, shared types, nested reuse, and cancellation across two independent loads. Compare saved fact bytes, result keys, decisions, and selection on identical disposable inputs with the old and new tools. Check a cold and warm lookup and a rejected damaged entry.
- Use disposable fresh installs and upgrades from the baseline, with content alone and full Security. Verify integrity and exercise installed tools. Compare the whole destination before and after a refused occupied member. Load captured services without disk sources. Omit a member and its digest with a good disk copy present, then alter one member under its old digest. Require refusal before execution. Exercise Git worker capture and keep the independent release checks.
- Run Code Map on the symbol table, compare shipped pairs, check coverage, and run the prose gates. Use the graph selector and batch applicable checks with the other plans, including Git reads, process supervision, Meter, the readers, and graph selection. Keep release-only checks at the cut.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Codex (usual) -- 2026-12-15

Keep the process imports acyclic and preserve the starter profile’s exclusion of Meter. I checked the proposal at `70def62fd` against `d5be34fe9`. I ran Code Map on the table and traced imports and install checks. I ran no permanent tests. Installed behavior remains unverified.

**Foundations**

1. **What already exists?** I found the supervision code in `_run_files`, the cancellation query in the Git reader, and the two distinct scopes in `source_fact` and the graph’s `FactCache`. These moves need no second implementation.
2. **Is the arc complete?** The plan covers both service inventories, copies, and the lock. One release test keeps a separate inventory.
3. **Is there a simpler set of changes, including fewer tests?** Use the existing exclusions and a fresh import in the planned capture probe. Neither needs another test file.

**Findings**

1. `_bounded/process/jobs.py` imports `CLEANUP_SECONDS` and `ProcessError` from the package. The platform modules also import `ProcessResult`, and Windows imports `WindowsJob`. If `supervision.py` loads those modules before returning the types to the initializer, even a definition above its imports is unavailable at the package root. Have the helpers import the types directly from their owner after it defines them, or defer helper imports until the root binds the types. Check a fresh captured load including both platform modules.
2. Add the new Meter provider registry to `USAGE_TOOLS` in `tests/release/test_scientific_starter.py`. Line 110 subtracts that set from the manifest. An unchanged list would expect the new member in a profile that omits Meter and leave its absence unchecked after upgrade. Retain the release trigger.

## Plan review -- Codex (Security Review) -- 2026-12-15

Check the combined output limit through the process service. A child can stay below the limit on each stream and exceed it in total.

**Foundations**

1. **What already exists?** I traced the planned symbols with Code Map and searched for their definitions at `d5be34fe9`. The Git worker already passes each service’s captured bytes and hashes to `load_service`. The literal member list in each package lets startup detect a missing file even when its hash is also missing.
2. **Is the arc complete?** The fixed lists in Security core and `dev/release/security_check.py` cover different entry points. Keep both independent. I traced cancellation from the sweep through the reader to the platform capture functions. The planned two-load comparison should exercise the callback in one reader while the other remains active.
3. **Is there a simpler set of changes, including fewer tests?** Reuse the planned disposable service load for the output check. Keep the existing live descendant control in `tests/security/test_git_read.py`.

**Finding**

1. `test_a_t4_output_is_bounded` in `tests/test_security_stack.py` floods stdout alone. The graph’s native runner merges stderr into stdout. Neither distinguishes a shared limit from two separate limits. In contrast, `_security/verify/__init__.py` passes two files to `run` and reads only stdout afterwards. Losing the sum in `_combined_size` could admit an over-budget reply. In the captured load, send 6 bytes to each file with a 10-byte cap and require `overflow`. At 5 bytes each require completion. Check that the child was collected in both cases.

I reviewed the plan and committed sources. I ran no permanent tests or native workers. The moved code remains unverified.
