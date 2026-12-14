# Plan: Separate Meter's provider readers from its accounting

**Source proposal**: dev/proposals/archive/2026-12-13-codex-meter-core-and-providers.md
**Status**: implementing
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-13
**Reviews**: plan usual c5ddd2bef (GPT-6.1 Terra, 2026-12-13); plan security 82689ee3a (GPT-6.2 Sol, 2026-12-13)
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Conventions](../rules/conventions.md), [Testing](../rules/testing.md), [Meter consent](../measurement/README.md#meter-consent)

## Build summary

Three built-in readers translate logs for one Meter core while existing installations keep their settings, bookmarks, costs and reports.

## What exists

Meter already has normalized reply dictionaries, checked streams, a single assignment rule and a package loaded by launcher path. The [graph readers](../tools/_test_graph/languages/__init__.py) show how to look up a fixed reader. Use this pattern with Meter's own records. The two tools interpret different evidence. Session already supplies checked file operations, locking and display. Keep Meter's log stream for append and resume. [Session's open_regular](../tools/_session/contained.py) checks size and modification on exit. That would also change what the project search accepts during a write, so keep its bounded read through the folder handle.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `provider_for` | New fixed lookup. Promises: Resolve only the three shipped providers, without importing anything named by configuration. |
| `read_records` | Extend existing dispatcher. Promises: One normalized batch from approved input, retaining existing limits, conflicts and privacy. |
| `decode` | Extract one implementation per reader. Promises: Interpret only that provider's records, emitting reply and launch evidence without opening a log. |
| `finish` | Extract provider-specific completion where needed. Promises: Return only corroborated evidence from a completed batch. |
| `read_ledger_bytes` | Extract the three ledger reads. Promises: Read only the named ledger with Session's existing link policy and size bound. |
| `_merge_usage` | Extract shared conflict handling where both merge paths have the same rule. |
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

## Review outcomes

Plan review `c5ddd2bef`

1. Taken. The work names which decisions move to the registry and the check for remaining provider branches.
2. Taken. Shown working requires a line count comparison and an explanation of growth.

Security Review `82689ee3a`

1. Taken. Delivery checks nested package paths before imports and exercises a linked package.
2. Taken. Collection keeps approved folders, reads, limits and incomplete search handling in the core.

## Plan change -- Maintainer -- 2026-12-13

> Okay, I need to head to bed. Please continue through to completion and archival. Fix that failing test, please. Also, refresh the meters for all of the archived plans in this version. Thank you!

> Be sure this plan also handles updating tests, keeping all guards using our current rules. Also, be sure that new promises are written.

The release test failed at three local dictionary lookups in the readers. Step 5 handles those calls. Refresh the release's archived cost tables separately after this plan's archive so that its own costs are included.
