# Plan: Separate Meter's provider readers from its accounting

**Source proposal**: dev/proposals/archive/2026-12-13-codex-meter-core-and-providers.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-13
**Reviews**: plan usual c5ddd2bef (GPT-6.1 Terra, 2026-12-13); plan security 82689ee3a (GPT-6.2 Sol, 2026-12-13); code usual 5cfe98a1c (GPT-6 Codex, 2026-12-13)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Conventions](../../rules/conventions.md), [Testing](../../rules/testing.md), [Meter consent](../../measurement/README.md#meter-consent)

## Build summary

Three built-in readers translate logs for one Meter core while existing installations keep their settings, bookmarks, costs and reports.

## What exists

Meter already has normalized reply dictionaries, checked streams, a single assignment rule and a package loaded by launcher path. The [graph readers](../../tools/_test_graph/languages/__init__.py) show how to look up a fixed reader. Use this pattern with Meter's own records. The two tools interpret different evidence. Session already supplies checked file operations, locking and display. Keep Meter's log stream for append and resume. [Session's open_regular](../../tools/_session/contained.py) checks size and modification on exit. That would also change what the project search accepts during a write, so keep its bounded read through the folder handle.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `provider_for` | New fixed lookup. Promises: Resolve only the three shipped providers, without importing anything named by configuration. |
| `read_records` | Extend existing dispatcher. Promises: One normalized batch from approved input, retaining existing limits, conflicts and privacy. |
| `decode` | Extract one implementation per reader. Promises: Interpret only that provider's records, emitting reply and launch evidence without opening a log. |
| `finish` | Extract provider-specific completion where needed. Promises: Return only corroborated evidence from a completed batch. |
| `read_ledger_bytes` | Extract the three ledger reads. Promises: Read only the named ledger with Session's existing link policy and size bound. |
| `merge_usage` | Share conflict handling where both merge paths have the same rule. |
| `verify_forks`, `copied_history` | Separate batches by provider and select saved evidence by format, even after a source is removed. |
| `session_block` | Group a session's replies and report unnamed replies separately. |
| `_read_increment`, `_read_context_log` | Reuse the bounded reads. Select resume and context needs from registered capabilities. |

## The work

Build three related pieces and switch the launcher and installer together. Mirror the complete package in `templates/skills/_lib/_meter/`. Keep `meter.py` and its twin as launchers. Use explicit package-relative imports, one Session reference from the root, no path search or external plugin loader. Preserve launcher patch forwarding and the unavailable result on a missing or linked package. Keep old internal paths out of the new imports.

1. **Readers.** In `dev/tools/_meter/providers/` register the three provider packages by name, with their input shapes, settings and supported evidence. Split `readers.py` and `launches.py` into each provider's `reader.py` and `dev/tools/_meter/core/` module `facts.py`. Keep source validation, failed-stream handling, deduplication and final record shapes shared. Keep Codex turn and owner checks, Claude nested identities and cache times, and Antigravity conversation fields. No raw identifier or conversation text reaches stored facts.
2. **Collection.** Separate `scan.py` and `linereader.py` from `cli.py`. Move conversation matching and ranking to Antigravity's `attribution.py`, copied history to Codex's `forks.py`. The core alone authorizes access, meters bytes, advances bookmarks and decides whether to count an observation. Use one total allowance across new work, context and recovery. Keep Antigravity file and directory opens under the approved root in the core. Count its search bytes and entries centrally and refuse incomplete evidence. Preserve platform checks, source order and exact reasons for partial or refused reads.
3. **Accounting.** Separate saved validation, aggregation and storage into `validation.py`, `aggregation.py`, `ledger.py`. Dispatch copied-history validation and inferred-project warnings through the registry, including where a source is no longer configured. Keep separate rules for retained conflicts. Reuse `stages.py`, `delegation.py`, `config.py`, `pricing.py`, `summary.py` and `report.py`. Select rules by evidence, never provider names. Keep scope hashes, timing boundaries, previous ledger versions, consent and project pricing unchanged. Preserve the distinction between a missing ledger on refresh and on a saved read.
4. **Delivery.** Update the skills mappings, retired destinations and layout rows in `install/_scaffold/config.py` and `install/_scaffold/layout_catalog.py`, the lock and package guidance. Check all removed destinations against v0.11.0 and the development tree. Use the existing retirement process for unedited copies. Leave the scientific starter without Meter. Update moved guards and public promises, recursive install checks and starter exclusions. Update guide paths if needed and record delivery in the changelog and board at completion.

5. **Promises and guards.** Give each new or changed public symbol its own `Promises:` block. Move existing promises to the functions that deliver them. Treat calls from another production module as public. Update Meter and caller tests to guard the exact promises their assertions exercise. Check the moved guard names with graph coverage. Retain whole-file guards only for documents, programs, copies or computed loads and state the specific reason. Keep protected checks intact. Rename local `requests` mappings in the moved readers so Bandit recognizes that they are dictionaries. Run the existing release security file through the graph without weakening its scanner.

The registry owns settings validation, folder mapping support, resume behavior and the forms of launch evidence a reader can supply. Use these in configuration, stage assignment and delegation. Keep provider names out of core decisions. Check the known core and provider package directories and initializers before importing them. Extend the existing launcher refusal check with a linked nested package and confirm its code never runs.

## Scope check

Same as accepted. One switch keeps the package and both install catalogs consistent. No doctrine surface, schema change, extra consent or change to Session. No custom handling of adopter edits.

## Shown working

* Compare saved reports on identical retained evidence and prices in memory. Compare assignments, reasons, reply counts and weighted totals. Record only aggregates. Measure physical lines including the launcher, counting installed twins once.
* In temporary projects make the old Meter write the ledger and bookmarks. Append synthetic logs for all three providers. Run old and new refreshes from identical state and compare usage, assignments, reasons and bookmarks. Repeat without appending. Exercise retained recovery, copied logs, disputed launches, estimated steps and missing evidence. Check saved reads without scanning.
* Install fresh and upgrade an unedited v0.11.0 copy. Inspect recursive relative paths, removal of old destinations, locks and identical installed files. Check archive costs, handoff, scientific starter exclusions and unavailable results on missing or linked packages. Run the standing prose gates.
* Use Cairn Python on Mac. Run affected existing Meter and caller tests through `test_graph.py run --files` on the committed code, with `coverage BASE HEAD`. Keep security checks and negative controls. No new permanent test files or scientific results.

Compare with 7,525 lines before the split, explain growth and inspect the core for provider-specific decisions. Code Map's planned-symbol leads included the existing dispatcher and Session file reads. Both are reused.

## Implementation evidence

I used Cairn Python 3.13.13 on Mac. At `9878ba0cf` the launcher and 26 modules total 7,982 lines, up 457 from `43ce91f27`. I counted 259 more docstring lines, 65 more import lines, 100 more blank lines and 25 more comment lines. The split adds 14 files, including the fixed registry and separate readers. The core sees normalized evidence. A disposable second history provider received only its own batches and saved proof format. A separate layout probe found the expected log in an alternate folder.

Nine temporary old and new refresh comparisons agreed on receipts, ledger bytes, bookmarks and saved reports. They covered all three sources, no append, recovery, copied history, estimated steps and disputed launches. A first integration attempt shadowed the Session lookup. I renamed it `session_kernel` and repeated the comparison. The real saved reports agreed on all 2,565 rows and 90,402 replies. Session read 29 lines from the saved day report.

Fresh and upgraded installations matched all 26 package files. The unedited v0.11.0 upgrade removed its eight old modules. The scientific starter excluded Meter. All 27 local and installed source pairs matched, and installer integrity matched 193 recorded files.

`test_graph.py coverage 4c4bf3364 21b83148e` completed with exit 1 for uncovered symbols and uncertain moves. It reported no incomplete comparison or unresolved Meter guard. I traced the old ledger’s aggregation, validation and recovery to `aggregation.py`, `validation.py` and `ledger.py` in both copies. The other moves were graph helpers now in `paths.py`. All 52 Meter symbol guards resolved. The current inventory found public constructors and iteration missing promises. After I corrected those, `coverage --current` reported no missing, private or shared Meter promises. I left unguarded internal work under the public checks.

I used `python -B dev/tools/test_graph.py run --new-environment --retry -n 2 --files` in a clean linked checkout after concurrent edits interrupted a run. I included the six admission files and `tests/test_meter.py`, `tests/test_meter_readers.py`, `tests/test_meter_split.py` and `tests/release/test_security_check.py`. At `0ff3b9b03` the admission run found 55 fixture failures. I updated the stale selection fixture calls without changing any assertion. At `c825a7f1a` all 454 admission cases passed. The next batch passed 182 cases including Bandit. One native-mark fixture lacked the graph’s startup helper. I supplied the helper and root marker, keeping all variants and checks. At `7a0c05d48` the retry of that file passed all 86 cases with six warnings. I checked remaining caller guards directly and left the wider refresh to the usual batch. I did not run other hosts.

I checked the saved graph by file. The command, reader and installation tests passed at `c825a7f1a`, and the release security file passed at `7a0c05d48`, all with zero skips. The six admission files used the rest of the ten-file allowance. For the other edited callers I used the [direct check rule](../../agent_collaboration.md#verification). I compared consent, stage capture, lock contention, report names, all three intent fingerprints and all 19 model entries with the old Meter. I checked the starter in a real installation. I did not run the separate config, ledger, report, stages, intent, model selection or scientific starter files.

The claim, link, snippet, neutrality and whitespace gates passed. Code Map’s `--recommend` pointed back to the shared stage key, usage values and dispatcher. The readers use those owners. It found no private symbol shared between Meter modules.

## Review outcomes

Plan review `c5ddd2bef`

1. Taken. The work names which decisions move to the registry and the check for remaining provider branches.
2. Taken. Shown working requires a line count comparison and an explanation of growth.

Security Review `82689ee3a`

1. Taken. Delivery checks nested package paths before imports and exercises a linked package.
2. Taken. Collection keeps approved folders, reads, limits and incomplete search handling in the core.

Code review `5cfe98a1c`

1. Taken. Implementation evidence records the saved passes, standing gates and direct caller checks. I kept the graph run within the ten-file limit.
2. Taken. I repeated the comparison through the submitted commit and resolved the ten move warnings by checking the destinations in both copies.

## Plan change -- Maintainer -- 2026-12-13

> Okay, I need to head to bed. Please continue through to completion and archival. Fix that failing test, please. Also, refresh the meters for all of the archived plans in this version. Thank you!

> Be sure this plan also handles updating tests, keeping all guards using our current rules. Also, be sure that new promises are written.

The release test failed at three local dictionary lookups in the readers. Step 5 handles those calls. Refresh the release's archived cost tables separately after this plan's archive so that its own costs are included.

## Plan change -- Maintainer -- 2026-12-13

> But the shared core doesn't know how Codex works, right? That sounds like vendor-specific behavior in a core. It's fine to have `forks.py` but there should be room for other providers, right?

> When you are done with the meter, could you create a nice stylistically-similar graphic to the test_graph in documentation showing how this meter is structured?

I removed the assumption that the first provider with copied history or conversation settings handles all such sources. Each provider supplies its layout and tells the core whether a resumed read needs the header. The [cost guide](../../../docs/measuring-costs.md) now shows the three readers, shared accounting and reports.

## Implementation closeout -- Codex -- 2026-12-13

The three readers now use one accounting core. I found no change in the measured reports, bookmarks or upgrade results. The graph recorded the repaired security check and the selection fixture. The archive refresh follows this move so it includes this plan.

## Plan costs

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

Agent turnaround sums the observed dispatches and shows their count. Timing uses the requested model. Meter usage comes from separate observations.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | gpt-6.3-astra | frontier | 7 | 228102.4 | none | unknown | none |
| code-revision | gpt-6.3-astra | frontier | 18 | 2166537.6 | none | unknown | none |
| code-review | gpt-6.3-astra | frontier | 14 | 1460051.2 | none | unknown | none |
| code-review | gpt-6.1-terra | medium | 11 | 83713 | none | 100.158 s (1 run) | none |
| verification | gpt-6.3-astra | frontier | 47 | 4515875.2 | 346.3 s | unknown | 10 |
| implementation | gpt-6.3-astra | frontier | 192 | 14297035.2 | 281 s | unknown | 6 |
| implementation | gpt-6.2-astra | frontier | 60 | 3515713.6 | 281 s | 472.175 s (2 runs) | 6 |
| implementation | gpt-6.1-terra | medium | 150 | 920398.4 | 281 s | 935.364 s (3 runs) | 6 |
| implementation | gpt-6.2-sol | high | 46 | 730900.8 | 281 s | 544.944 s (1 run) | 6 |
| plan-revision | gpt-6.3-astra | frontier | 3 | 311176 | none | unknown | none |
| plan-review | gpt-6.2-sol | high | 20 | 284195.6 | none | 117.572 s (1 run) | none |
| plan-review | gpt-6.3-astra | frontier | 20 | 2011564.8 | none | unknown | none |
| plan-review | gpt-6.1-terra | medium | 11 | 61765.6 | none | 65.869 s (1 run) | none |
| plan | gpt-6.3-astra | frontier | 10 | 1005857.6 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-codex-meter-core-and-providers.md&#58; decision | gpt-6.3-astra | frontier | 3 | 299660.8 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-codex-meter-core-and-providers.md&#58; proposal-revision | gpt-6.3-astra | frontier | 4 | 363940.8 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-codex-meter-core-and-providers.md&#58; proposal-review | gpt-6.3-astra | frontier | 11 | 941132.8 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-13-codex-meter-core-and-providers.md&#58; proposal-review | gpt-6.1-terra | medium | 17 | 89970.2 | none | 77.504 s (1 run) | none |
| dev&#47;proposals&#47;2026-12-13-codex-meter-core-and-providers.md&#58; proposal | gpt-6.3-astra | frontier | 10 | 955384 | none | unknown | none |

Commits: 22 before the archive commit (changed the plan or name it).
