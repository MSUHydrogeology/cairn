# Plan: Save Code Map's per-file analysis

**Source proposal**: dev/proposals/archive/2026-12-12-codex-code-map-file-facts.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Author**: Codex (Implementation)
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md), [Conventions](../../rules/conventions.md)

## Build summary

Give Code Map one optional cache of valid per-file results so repeat scans can skip parsing unchanged files.

## What exists

`dev/tools/code_map.py` owns the bounded walk. `_walk` reuses identical Python bytes within the run and sends the outline's source batch through `_reader_lines` and `_reader_worker`. These are the two places to reuse saved facts. `dev/tools/_session/contained.py` has `read_regular_bytes`, `assert_not_linked`, and `write_replacing`. Use those for local cache I/O. The test graph's `persisted_facts` and `FactCache` show how to handle missing and invalid data, version the format, and cap saved entries. They live in the optional graph package, so Code Map cannot depend on them.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `code_map._cache_directory` | Private. Verify that the caller's directory is private and lies outside the scan's admitted source paths. Use the existing containment checks. |
| `code_map._file_fact_key` | Private. Key each analysis request by source contents, format, producer version, interpreter and mode or settings, with a relative path for reader summaries. Reuse the existing byte digest where available. |
| `code_map._valid_file_fact` | Private. Check that a saved success has the same fields and bounds as a valid worker result. Share the existing reader result checks. |
| `code_map._read_file_facts` | Private. Read bounded, versioned JSON through the existing regular-file helper and verify its entries checksum. Treat bad or unavailable data as a cache miss. |
| `code_map._write_file_facts` | Private. Keep valid successes within the cap, compute their checksum using the existing JSON encoder, and publish the cache atomically. |

**Promise owners.** Add a `Promises:` list to `main` for the CLI contract. Given source and an optional `--cache-dir`, return bounded scan output, reuse only matching valid analysis, and scan normally if the cache is unusable. Update `scan_worker` to promise that the source walk remains read-only and reports incomplete analysis when it hits a limit. Move the applicable outward promises from the module docstring onto these public symbols and preserve them in the shipped copy. New private helpers get short job descriptions. Any new public symbol gets its own `Promises:` list for its inputs, outcome, and meaningful refusals.

I ran `code_map.py --planned` on an archive of `3dce5ed10` using Cairn Python 3.13.13 on the Mac. It returned leads for all five symbols in 32.4 seconds and reported an incomplete scan at the parser limit. I verified `read_regular_bytes` and `persisted_facts` directly. The former supplies the bounded read, and the latter is a precedent for local persistence. The directory lead `create_report_dir` allocates report directories, a different job from checking an existing private cache directory.

## The work

1. **Add the opt-in cache.** In `dev/tools/code_map.py`, accept `--cache-dir DIR` and use one fixed filename, `facts.json`. In Git projects the caller supplies the private `code-map` directory in the verified common Git directory. An ordinary checkout uses `.git/code-map/facts.json` and linked worktrees share it. The walk already excludes `.git`. Admit the cache only if it is outside the files of this scan and private to the caller. A linked, unsafe, unverified or unwritable location leaves the scan usable. Reuse the standalone session helpers. Preserve the no-Git, no-cache call and keep the test graph optional. Cap the byte and entry counts. Check a SHA-256 checksum of the entries encoded with `_json_bytes` before reusing them. Publish by replacing the single file after rechecking its directory, so an interrupted or concurrent save leaves a complete cache or a miss. A lost cache entry only costs another parse.
2. **Reuse the existing results.** Look up the Python result in `_walk` after reading and hashing the source. Reuse the existing parser on a miss. Keep reader hits in their original positions in the isolated batch. Pass either valid saved facts or source bytes to the existing worker. Use the same per-file and total limits for both. Key Python facts by the Code Map facts version. Keep the installed reader's facts version lookup inside the optional reader path. Do not use a worktree name or absolute source path as a key. Charge cached facts to the existing file, byte, node and symbol counts in scan order. Time limits follow elapsed time. A row that cannot fit the remaining limits takes the existing refusal path. Save validated successes from partial scans. Keep error rows, ranking, output escaping and scan completeness rules as they are.
3. **Ship the same tool and document the option.** Match `templates/modules/team-gated/code_map.py` to the local copy. Update [the shipped architecture guide](../../../templates/modules/team-gated/architecture-review.md) and [the Code Map guide](../../../docs/code-map.md) with the opt-in path, a linked-worktree example, and uncached behavior. Refresh the existing install lock rows by the installer finalize route and check integrity. Add one Unreleased changelog line. No governing doctrine changes.

## Scope check

The standard-tier [Decision](../../proposals/archive/2026-12-12-codex-code-map-file-facts.md#decision----maintainer----2026-12-12) covers this private opt-in cache. Code Map owns its file independently of the test graph. The shared v0.12 reader core, graph selection and results remain outside this plan. Step declarations and claims precede each edit.

## Shown working

- On one committed Cairn snapshot, run `--outline` cold with an empty private cache and warm with the same cache. Record wall time, scan status, how many Python files and reader inputs actually went to a parser, and the Mac load. A budget-limited cold run can leave good entries for the next run.
- On one small disposable tree, use the public CLI for complete uncached and warm scans. Compare the outline and suggestions, ignoring timing. Change one source file and see it analyzed again. Rename a reader input and change a producer version in a disposable copy, and see each miss. Then lower the existing node and symbol limits in that tool copy and compare warm and uncached refusals and counts, including a reader hit followed by a miss.
- In the same probe, plant a linked cache and check that the scan works and leaves the target's bytes alone. Keep a valid cache, change a saved symbol name without updating the checksum, and check that the CLI produces the uncached result. Remove the optional graph package from the disposable install and compare Python CLI behavior with and without the cache. Check that a linked worktree can share the cache. Use a narrow native Windows check for the cache-path behavior.
- Run the existing `tests/test_code_map_outline.py` and `tests/security/test_code_map.py` through the Mac graph after the implementation commit, compare the tool copies, and use `install/verify_integrity.py` for the installed rows. Run the prose gates on changed docs. The new checks above are disposable. No whole-graph run.
- Match each permanent test's `Guards:` to the promises or inputs it actually checks. Prefer a symbol guard. For a whole-file guard, choose one of `document`, `program`, `copy`, or `computed-load`. The separate `folder` label applies only when the test reads every file in the folder. Under `Whole-file guard reasons:`, use one `<path> — <label>` line per guard. The named tests already guard the public CLI and keep their existing protected checks. The disposable cache probes supply evidence for the cache behavior. At implementation handoff, run `python -B dev/tools/test_graph.py coverage BASE HEAD` once and resolve incomplete comparisons. [Approved guard labels](../../proposals/archive/2026-12-12-claude-direct-use-guards.md#proposal)

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

Agent turnaround sums the observed dispatches and shows their count. Timing uses the requested model. Meter usage comes from separate observations.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | gpt-6.2-sol | high | 11 | 721882.8 | none | unknown | none |
| code-review-response | gpt-6.2-sol | high | 33 | 2131194.2 | 161 s | unknown | 2 |
| code-review | gpt-6.2-sol | high | 40 | 1328624 | none | 180.983 s (1 run) | none |
| implementation | gpt-6.2-sol | high | 125 | 3540628.2 | 161.8 s | 609 s (1 run) | 2 |
| guard-labels | gpt-6.2-sol | high | 6 | 139709.2 | none | unknown | none |
| promises-and-guards | gpt-6.2-sol | high | 6 | 132929.2 | none | unknown | none |
| plan-review-response | gpt-6.2-sol | high | 7 | 162107.6 | none | unknown | none |
| plan-review | gpt-6.2-sol | high | 10 | 199354.4 | none | unknown | none |
| planning | gpt-6.2-sol | high | 15 | 328326 | none | unknown | none |
| plan-review | gpt-6.1-terra | medium | 18 | 117758 | none | 124.591 s (1 run) | none |
| implementation | gpt-6.1-terra | medium | 79 | 347220.4 | 161.8 s | 1015.2 s (1 run) | 2 |

Commits: 11 before the archive commit (changed the plan or name it).

## Plan review -- Codex (independent Internal Plan Reviewer, GPT-6.1 Terra) -- 2026-12-12

**Finding 1: Check budgets on cache hits.** The plan requires hits to spend the existing limits, but its disposable comparison uses complete scans. `dev/tools/code_map.py:1233-1263` checks remaining Python node and symbol limits, and `_reader_worker` spends a separate remaining symbol allowance in batch order. A warm scan could skip those charges and still pass the listed complete-scan comparison and the existing uncached limit checks. Add a disposable public-CLI probe that primes facts, lowers the available node and symbol limits in a disposable tool copy, and compares warm and uncached refusal and counts, including reader hits interleaved with misses.

**Finding 2: Detect valid-shaped corruption.** The plan validates fields and bounds but does not require an integrity check on saved facts. `dev/tools/_test_graph/languages/__init__.py` uses `_entries_digest` to detect changed entries that still parse as JSON. A changed symbol name or node count can pass a shape check and alter advice or budget accounting. Include a checksum over the saved entries, treat a mismatch as a miss, and use a disposable public-CLI probe that changes a valid-shaped saved value without updating the checksum and confirms the uncached result.

**Finding 3: Exercise the optional installation.** The architecture module installs `code_map.py` separately from the optional graph (`install/_scaffold/config.py:2084-2096`), while `_reader_worker` loads `_test_graph` (`dev/tools/code_map.py:707-718`). The named tests copy the local tools, including the graph. A new unconditional reader-version import could make even Python scans fail when the graph is absent. Add a disposable public-CLI check with the graph package absent, both without a cache and with a private cache, and confirm the existing Python behavior and fallback remain usable.

I reviewed plan commit `0d7906bcd`, the accepted proposal, the worker and walk paths, the containment helpers, the graph facts cache, the module install specification, and the named tests. I repeated the plan's reuse search by reading its leads and searched for cache and reader-version implementations; `FactCache` provides a checksum precedent but remains an optional-package dependency. I did not run tests, a Code Map scan, or a platform probe. Actual cache performance and Windows path handling remain unmeasured.

**Foundations:**

1. **What already exists?** The walk already hashes source and reuses identical Python bytes in one outline scan; the isolated reader batch and containment helpers supply reusable machinery.
2. **Is the arc complete?** The plan covers the accepted common Git location, invalidation inputs, source-read boundary, installed twin and partial-scan reuse. The three checks above address gaps in preserving those outcomes.
3. **Is there a simpler set of changes, including fewer tests?** Keep the existing focused tests and combine the missing cases into disposable public-entry probes. Keep the cache independent of the graph package.

## Response -- Codex (Implementation) -- 2026-12-12

All three findings are addressed in the work and verification steps. The same disposable fixture now checks limits on warm hits, valid-shaped corruption against the entries checksum, and Python operation without the optional graph. The plan keeps the two existing focused test files and calls for no new permanent tests.

## Implementation evidence -- Codex (Implementation) -- 2026-12-12

Implementation commit `28d81f29f` keeps the Code Map copies identical and updates only the Code Map hash in the install lock. Installer integrity verified all 160 recorded files. Commit `96e4db35` documents the opt-in cache, its shared Git directory, and the Windows fallback.

On an archive of `28d81f29f` with Cairn Python 3.13.13 on the Mac, the cold outline ran for 32.64 seconds and reached the parser deadline after 372 of 443 Python files. A second scan reused the partial cache and completed in 16.93 seconds. The fully warm scan completed in 4.05 seconds. The one-minute Mac load averages for the three runs were 8.20–9.59, 9.02–9.59, and 7.16–7.35. A separate instrumented copy counted 256 Python parser launches and no reader calls on the cold run, 73 Python and 555 reader calls on the next run, and no Python parser launches and four reader calls on the fully warm run.

The disposable Mac probes used the committed implementation and instrumented only a copy. Uncached and warm output matched apart from time measurements. One source edit, a reader path rename, and a producer version change triggered the expected misses. Warm hits and mixed hits and misses preserved the node and symbol refusals. Linked and checksum-damaged cache files took the uncached path. Python reuse worked without the optional graph package. A linked worktree reused the original checkout's facts. One source file in each of Python, MATLAB, JavaScript, Julia, Rust, R, C, C++, Fortran, and Java produced an outline entry and a cold reader call. The warm ten-language scan launched no parser or reader. This probe measured reuse, with no separate speed estimate by language.

Native Windows ARM64 using Cairn Python 3.13.17 preserved the uncached Python output and left a cache sentinel unchanged. The standalone Windows adapter cannot verify that the proposed directory is private, so it skips cache access on that host.

The Mac graph recorded both named Code Map test files green under Cairn Python 3.13.13, with 42 cases passed and four skipped in 59.91 seconds. `test_graph.py coverage 28d81f29f^ 28d81f29f` exited 0 with no incomplete comparison. No permanent test or guard changed. I ran no whole-graph check.

## Code review -- Codex (independent Internal Code Reviewer, GPT-6.2 Sol) -- 2026-12-12

**Finding 1. Keep the reader fallback when version discovery fails.** In `dev/tools/code_map.py:1029`, cache opt-in loads the optional reader package in the scan worker to get its facts version. An import-time `SyntaxError` escapes this lookup and loses the Python results. Without the cache, the isolated batch reports a reader error and keeps those results. Let failed version discovery fall through to that batch, and check that a disposable reader installation that fails to import returns the same analysis and diagnostic with either cache setting.

**Finding 2. Preserve the explicit plan input.** Cache admission at `dev/tools/code_map.py:1333` considers the scan root. The cache write at line 1588 precedes the explicit `--planned` read at line 1598. If these paths name the same file, a cached scan can replace the supplied plan before reading it. Refuse caching when the destination overlaps that input and verify the plan bytes and leads survive.

**Finding 3. Give adopters the linked-worktree example.** The public guide gives the command, while `templates/modules/team-gated/architecture-review.md` describes the shared directory without showing how to find it. Add the example to the shipped guide as step 3 requires.

I reviewed `28d81f29f`, `96e4db35`, and `bfa745aa7`. I checked `main` and `scan_worker` as the public promise owners, private helper scope, matching copies and lock hash, and the unchanged tests and guards. I read the recorded Mac probes and the coordinator's native Linux Python 3.13.13 check. I ran no behavioral checks. Windows evidence covers the uncached fallback.

**Foundations**

1. **What already exists?** The bounded traversal, worker limits, containment helpers and graph facts format provide the needed machinery.
2. **Is the arc complete?** Hits spend the node and symbol budgets in scan order. The fallback and input-preservation cases above remain open.
3. **Is there a simpler set of changes?** Keep the private store and exercise the two failures with disposable CLI probes.

## Response to code review -- Codex (Implementation) -- 2026-12-12

1. **Accepted.** Commit `e38842e82` keeps reader-version discovery inside the existing isolated worker. In a disposable copy, an optional reader that failed during import left the same Python outline and reader diagnostic for uncached, cold-cache, and warm-cache calls.
2. **Accepted.** The same commit skips caching if the cache destination aliases the explicit plan input. The public CLI promise states that the plan input is preserved. Disposable probes preserved plan bytes through exact and case-aliased names, left an absent same-name plan absent, and let a distinct plan populate the cache.
3. **Accepted.** Commit `e1521c18` gives adopters a runnable linked-worktree example in the shipped guide.

Planned symbols checked: `_cache_directory`, `_file_fact_key`, `_valid_file_fact`, `_read_file_facts`, and `_write_file_facts`. They remain private. The worker and path-check helpers added to support them are private too. The public changes are on `main` and `scan_worker`. The shipped twin and install records matched again after the review fixes.

On the same Cairn source snapshot with the repaired committed tool and populated cache, macOS Python 3.13.13 completed `--outline` in 4.17 seconds, `--planned` in 3.93 seconds, and `--recommend` in 7.01 seconds. All three had zero diagnostics and matched the prior complete outline on comparable fields. The one-minute load moved from 5.40 to 6.84. On a disposable ten-language fixture the repaired tool again produced all ten cold reader witnesses and no warm parser or reader calls. On native Linux with Cairn Python 3.13.13, the earlier committed cache run wrote a private cache, parsed its one Python file once cold and zero times warm, and matched uncached output apart from timing.

## Implementation closeout -- Codex (Implementation) -- 2026-12-12

The Code Map cache, both guides, install lock, and Unreleased note are committed. All three code review findings were addressed. The final Mac graph rerun under Cairn Python 3.13.13 passed 42 cases and skipped four in the same two Code Map files, in 61.55 seconds. The coverage comparison from the implementation base through `e38842e82` exited 0 with no incomplete comparison. The cache works on macOS and Linux. The verified Windows path remains uncached. No permanent test or guard was added.

## Windows scope correction -- Codex (Implementation) -- 2026-12-12

**Scope delta**: degraded at the original archive. A working uncached scan on Windows did not deliver the plan's cache there. I archived without obtaining a disposition for that gap. **Disposition**: corrected in `86f6a3ac2`.

The Maintainer directed this change in chat.

> I mean, remove the restriction on private directory

> We have dealt with this before, that is not an appropriate level of security for Cairn

The correction removes the cache directory ownership and privacy requirements on all hosts. Windows now uses its existing handles for an ordinary NTFS directory while reading and atomically replacing the cache file. Code Map keeps the existing scan limits, cache validation, and protection for scanned files and explicit plan inputs.

The same disposable public CLI probe used the committed tool bytes on macOS and Linux with Cairn Python 3.13.13 and native Windows ARM64 with Cairn Python 3.13.17. Each host wrote and reused `.git/code-map/facts.json`, and each warm `--changed` scan recorded zero Python parser seconds. The Mac and Linux cache directories had mode `0775`. The Python and JavaScript outlines matched without and with caching. An explicit plan named `facts.json` kept its bytes, and a directory among the scanned files remained unwritten.

The two named Mac graph files went green on Cairn Python 3.13.13 with 42 cases passed and four skipped in 60.22 seconds. The committed coverage comparison exited 0 with no incomplete comparison. Installer integrity verified all 160 recorded files.

## Cache-build time allowance -- Codex (Implementation) -- 2026-12-12

The Maintainer asked for more time to build the cache. Commit `d124291e5` gives parsing 60 seconds when the cache directory is admitted. Passing `--cache-dir` gives the command 90 seconds so it has time to finish the scan and write the cache. The ordinary scan still uses 30 seconds for parsing and 60 seconds for the command. The small CLI check also confirmed the 30-second parser limit when the supplied cache directory is missing.

On a fresh archive of that commit, Cairn Python 3.13.13 on macOS completed the first `--outline` scan in 45.39 seconds and reported 41.21 seconds of parsing. It parsed all 443 Python files and wrote a 6.9 MB cache. The warm scan completed in 3.82 seconds. The source records and outline matched, and both runs had zero diagnostics. The warm scan reported 14 additional omitted bytecode directories created by the tool's Python imports during the cold run. One-minute Mac load at the start was 8.19 for cold and 6.58 for warm.

The existing Code Map timeout test file went green in the Mac graph with Cairn Python 3.13.13. It passed 36 cases and skipped four. The committed coverage comparison exited 0.

## Automatic Git cache -- Codex (Implementation) -- 2026-12-12

The Maintainer directed this change in chat.

> Yes, make caching automatic in Git checkouts

Commit `b64845aa1` uses the existing Git reader to find the shared Git directory. Code Map creates its own cache directory there when needed. Plain `--planned` and the other scan modes use it without an extra flag. An explicit `--cache-dir` overrides it. A standalone folder keeps its uncached path unless the caller supplies a cache directory.

Disposable public CLI checks on Mac and Linux with Python 3.13.13 and Windows ARM64 with Python 3.13.17 used the committed tool bytes. In each case the bare CLI created and reused the default cache, and a linked worktree used the same file. The override wrote to its specified directory, and the standalone scan created no cache. Installer integrity verified all 160 files.

The final Mac graph run on Cairn Python 3.13.13 passed 42 cases and skipped four across the two named Code Map files. The committed coverage comparison exited 0 with no incomplete comparison.
