# Plan: Give shared services and language plugins clear owners

**Source proposal**: dev/proposals/archive/2026-12-15-codex-package-initializers.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: plan usual 261448ad6 (Codex, 2026-12-15); plan security 338e9a118 (Codex, 2026-12-15); code usual 46cbcd4f2 (Codex, 2026-12-15)
**Rules that apply**: [Conventions](../../rules/conventions.md), [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md), [Environments](../../rules/development-environment.md)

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

1. In `dev/tools/_bounded/process/`, keep `run` and `run_text` as the entry points. Move shared types, the grace period, and file supervision to `supervision.py`. Bind inspection once. Have jobs and the platform modules import the shared types from their owner. Defer those imports in supervision until the package has bound the types and WindowsJob. In `_git_read/`, give `state.py` the limits, forms, results, and sole callback. Import these before workers. Keep the injected services and literal package lists at the roots.
2. In `_meter/providers/`, put lookup and dispatch in `registry.py`. Keep each format in its provider. In `_source_analysis/`, put operation reuse in the existing `facts.py`, import it before readers, and keep reader selection visible. In `_test_graph/languages/`, retain the plugin guide and public imports. Put naming and lazy selection in `registry.py` and memoization, fact calls, and serialization in `fact_cache.py`. Keep the graph and reader formats unchanged.
3. Mirror all changes under `templates/skills/_lib/` and `templates/modules/default-on/`. For each runnable commit update the applicable mappings in `install/_scaffold/config.py` and `layout_catalog.py`, the independent fixed service lists in Security core and `dev/release/security_check.py`, and the upstream lock. Use the installer’s existing ownership and no-overwrite checks. Keep its initial verification intact.
4. Retarget the exact moved Guards in Git reads, graph selection, MATLAB reader, and native runner tests. Point interpreter substitutions at their owner. Check captured fixtures, default installs, and release checks for incomplete copies. Keep program checks, denials, and controls. Add the provider registry to `USAGE_TOOLS` in `tests/release/test_scientific_starter.py` so the starter still checks that Meter stays out.

## Scope check

First of four plans. This plan carries proposal costs. Security loading and content follow, then the sweep and the remaining commands. No doctrine change, new dependency, global loader, test selection rule, or saved format change.

## Shown working

- Compare exports, signatures, shared types, nested reuse, and cancellation across two independent loads. Compare saved fact bytes, result keys, decisions, and selection on identical disposable inputs with the old and new tools. Check a cold and warm lookup and a rejected damaged entry. Load both platform modules from a fresh capture. Run the process service with two output files and a combined cap of ten bytes. Require completion for five bytes each, overflow for six each, and a collected child for both.
- Use disposable fresh installs and upgrades from the baseline, with content alone and full Security. Verify integrity and exercise installed tools. Compare the whole destination before and after a refused occupied member. Load captured services without disk sources. Omit a member and its digest with a good disk copy present, then alter one member under its old digest. Require refusal before execution. Exercise Git worker capture and keep the independent release checks.
- Run Code Map on the symbol table, compare shipped pairs, check coverage, and run the prose gates. Use the graph selector and batch applicable checks with the other plans, including Git reads, process supervision, Meter, the readers, and graph selection. Keep release-only checks at the cut.

## Implementation evidence

I checked `7ad62aa79` against `8e2c025d8` on macOS with Cairn Python 3.13.13. Code Map read all 51 planned symbols. I compared 51 existing public callables across the five packages, including their signatures where available. The disposable graph selected only the test guarding the changed function. Both result keys and all 4,894 saved bytes matched. The warm cache reused 18 entries without a write. I checked rejection after altering a saved value, nested reuse and expiry, and lookup for all ten registered runners.

I loaded two independent readers and both process backends from captured bytes without disk sources. Each reader shared its types and cancellation callback internally. Setting one callback left the other reader unaffected. The Windows worker bootstrap completed a Git read on macOS. I did not test Windows job enrollment. With good disk copies present, removing either new service file and its digest or changing its bytes under the old digest stopped loading before package code ran. With a ten-byte combined limit, the child completed at five bytes per stream and reported overflow at six. Both returned an exit code and successful cleanup.

`python -B dev/tools/test_graph.py coverage 9010bc24d 7ad62aa79` returned 1 with 87 candidate tests and no incomplete comparison. It flagged a missing constructor Promise in both copies. I added it in `cd38244c2` and checked that the graph reader returned it for both. I removed trailing blank lines in `ad405a3ee`. I compared all 15 shipped pairs with the lock. The layout check passed and integrity verified 245 files. The coordinator owns the joint install, upgrade, collision, and graph checks after all four moves. I ran no permanent tests or release checks.

At `ad405a3ee` the coordinator checked fresh installs and upgrades from `d5be34fe9` with Cairn Python 3.13.13 on macOS. Integrity matched 80 files for scientific-starter and 235 for solo-greenfield in both trials. The coordinator occupied both new paths in the first profile and all five in the second. Staging named every conflict and added only its usual ignore entry outside scratch. Apply refused and left the installed tree and lock unchanged. The graph launcher worked with `-B` after a failed invocation with `-I`.

## Implementation closeout -- Codex -- 2026-12-15

The package split preserves the common services and the graph’s selection and saved results on the inputs checked above. The 13 changed tool initializers went from 9,968 lines to 1,768. I checked the final installed inventory at `7145250b5`. All 208 installed Python tool files with a Cairn copy matched it. The three installer-only tools have no such copy. Fresh installs and upgrades from `d5be34fe9` matched 84 records for the scientific starter and 254 for the full installation. The installer refused all six and 24 occupied destinations respectively, with the installed files and lock unchanged.

I grouped the four package plans under the Maintainer’s approval to run the required tests above ten. I ran `test_graph.py select d5be34fe9 7145250b5`, checked the host graphs, and previewed the ordinary files. The selection contributed 66 files on Mac and 55 on each VM. Each host also needed three stale results for the claim configuration, Meter ledger, and package loader. I ran `test_graph.py run --cross-platform --files` with those lists at `6d6a26b6d` using Cairn Python 3.13.13 on Mac and Linux and 3.13.17 on Windows.

The first run found the same stale process reference on all three hosts. The selector for `6d6a26b6d..f583cb71e` named the corrected Security stack test and the guard on the test inventory. Both passed on all three hosts, 211 cases each on Mac and Linux and 210 on Windows. The final lists covered 69 files on Mac, 58 on Linux, and 58 on Windows. Windows skipped the six Meter files listed in `tests/graph_accepted.txt`. The existing interpreter skip stayed in place. Release-only files belong to the cut.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-16 UTC was 63.9% (1,459 of 2,282 recorded replies assigned to a plan or proposal). Meter collection incomplete (source_too_large). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

Agent turnaround sums the observed dispatches and shows their count. Timing uses the requested model. Meter usage comes from separate observations.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Combined graph and installation checks | gpt-6.3-astra | frontier | 16 | 1269912.8 | none | unknown | none |
| Joint graph refresh after the package moves | gpt-6.3-astra | frontier | 4 | 255583.2 | 957.3 s | unknown | 67 |
| Independent code review of shared packages and loading | gpt-6.3-astra | frontier | 32 | 3501729.6 | none | 350.892 s (1 run) | none |
| code-review | gpt-6.3-astra | frontier | 25 | 1254064 | none | unknown | none |
| implementation | gpt-6.3-astra | frontier | 72 | 4368920.8 | none | unknown | none |
| Implement shared packages | gpt-6.3-astra | frontier | 21 | 1329305.2 | none | 570.293 s (1 run) | none |
| Fold shared package reviews | gpt-6.3-astra | frontier | 5 | 333024.8 | none | unknown | none |
| plan-security-review | gpt-6.3-astra | frontier | 20 | 1119367.2 | none | unknown | none |
| plan-review | gpt-6.3-astra | frontier | 16 | 587843.6 | none | unknown | none |
| Security reviews from shared services through commands | gpt-6.3-astra | frontier | 10 | 674299.6 | none | 572.696 s (1 run) | none |
| Plan reviews from shared services through commands | gpt-6.3-astra | frontier | 8 | 421904 | none | 478.358 s (1 run) | none |
| Design shared package layout | gpt-6.3-astra | frontier | 25 | 1789955.2 | none | unknown | none |
| Plan shared packages | gpt-6.3-astra | frontier | 1 | 59805.6 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-15-codex-package-initializers.md&#58; Record heavy acceptance | gpt-6.3-astra | frontier | 4 | 225758 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-15-codex-package-initializers.md&#58; revision | gpt-6.3-astra | frontier | 2 | 224509.2 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-15-codex-package-initializers.md&#58; proposal | gpt-6.3-astra | frontier | 42 | 3963100 | none | unknown | none |

Commits: 12 before the archive commit (changed the plan or name it).

## Review outcomes

1. Taken. Defer platform imports until their shared types are bound. Exercise both on first load.
2. Taken. Extend the starter’s existing Meter exclusion inventory.
3. Taken. Check the combined limit at and above the cap with a disposable child.

## Code review -- Codex -- 2026-12-15

I found no change to graph decisions, supervision limits or cancellation behavior in the code I compared at `9010bc24d` and `ceca22bac`.

**Foundations**

1. **What already exists?** I compared Python syntax trees across the changed tools, excluding docstrings. The saved cache, runner selection, provider dispatch and cancellation functions retain their bodies. The process changes rename the file runner and defer imports. Searches for `set_cancel_check` and `_combined_size` found one owner each.
2. **Is the arc complete?** I verified all 15 tool copies against their templates and lock hashes. I traced the added paths through install mappings, both fixed service lists and Git worker startup. Both backends import the same result and exception classes. I found Promises on the changed public definitions and no outside caller of a moved private function.
3. **Is there a simpler set of changes, including fewer tests?** I found no redundant test. The guards and interpreter substitution follow the definitions. The starter exclusion and release substitution checks now cover more files. I found no relaxed refusal, limit or skip.

planned symbols checked: all 51 rows from `ProcessError` through `owner_hash`, including both implementations of `reuse_source_analysis` and `source_fact`. The unlisted `FactCache.__init__` moved intact with its class. I checked the constructor Promise added after the coverage report. A search for `python_version` assignments and Code Map’s `--recommend` results for the class showed no second implementation to reuse.

I read the handoff coverage summary and the reported cold and warm results, damaged cache refusal and combined output checks. I did not repeat those trials, run permanent tests or check native Windows behavior. The joint graph results were pending.
