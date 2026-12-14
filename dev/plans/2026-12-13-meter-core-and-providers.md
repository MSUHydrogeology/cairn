# Plan: Separate Meter's provider readers from its accounting

**Source proposal**: dev/proposals/archive/2026-12-13-codex-meter-core-and-providers.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-13
**Reviews**: none yet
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

Proposed paths:
- `dev/tools/_meter/core/`
- `dev/tools/_meter/providers/`

Build three related pieces and switch the launcher and installer together. Mirror the complete package in `templates/skills/_lib/_meter/`. Keep `meter.py` and its twin as launchers. Use explicit package-relative imports, one Session reference from the root, no path search or external plugin loader. Preserve launcher patch forwarding and the unavailable result on a missing or linked package. Keep old internal paths out of the new imports.

1. **Readers.** In `dev/tools/_meter/providers/` register the three provider packages by name, with their input shapes, settings and supported evidence. Split `readers.py` and `launches.py` into each provider's `reader.py` and `dev/tools/_meter/core/` module `facts.py`. Keep source validation, failed-stream handling, deduplication and final record shapes shared. Keep Codex turn and owner checks, Claude nested identities and cache times, and Antigravity conversation fields. No raw identifier or conversation text reaches stored facts.
2. **Collection.** Separate `scan.py` and `linereader.py` from `cli.py`. Move the conversation search to Antigravity's `attribution.py`, copied history to Codex's `forks.py`. The core alone authorizes access, meters bytes, advances bookmarks and decides whether to count an observation. Use one total allowance across new work, context and recovery. Preserve platform checks, source order and exact reasons for partial or refused reads.
3. **Accounting.** Separate saved validation, aggregation and storage into `validation.py`, `aggregation.py`, `ledger.py`. Dispatch copied-history validation and inferred-project warnings through the registry, including where a source is no longer configured. Keep separate rules for retained conflicts. Reuse `stages.py`, `delegation.py`, `config.py`, `pricing.py`, `summary.py` and `report.py`. Select rules by evidence, never provider names. Keep scope hashes, timing boundaries, previous ledger versions, consent and project pricing unchanged. Preserve the distinction between a missing ledger on refresh and on a saved read.
4. **Delivery.** Update the skills mappings, retired destinations and layout rows in `install/_scaffold/config.py` and `install/_scaffold/layout_catalog.py`, the lock and package guidance. Check all removed destinations against v0.11.0 and the development tree. Use the existing retirement process for unedited copies. Leave the scientific starter without Meter. Update moved guards and public promises, recursive install checks and starter exclusions. Update guide paths if needed and record delivery in the changelog and board at completion.

## Scope check

Same as accepted. One switch keeps the package and both install catalogs consistent. No doctrine surface, schema change, extra consent or change to Session. No custom handling of adopter edits.

## Shown working

* Compare saved reports on identical retained evidence and prices in memory. Compare assignments, reasons, reply counts and weighted totals. Record only aggregates. Measure physical lines including the launcher, counting installed twins once.
* In temporary projects make the old Meter write the ledger and bookmarks. Append synthetic logs for all three providers. Run old and new refreshes from identical state and compare usage, assignments, reasons and bookmarks. Repeat without appending. Exercise retained recovery, copied logs, disputed launches, estimated steps and missing evidence. Check saved reads without scanning.
* Install fresh and upgrade an unedited v0.11.0 copy. Inspect recursive relative paths, removal of old destinations, locks and identical installed files. Check archive costs, handoff, scientific starter exclusions and unavailable results on missing or linked packages. Run the standing prose gates.
* Use Cairn Python on Mac. Run affected existing Meter and caller tests through `test_graph.py run --files` on the committed code, with `coverage BASE HEAD`. Keep security checks and negative controls. No new permanent test files or scientific results.

## Plan review -- Codex (Reviewer) -- 2026-12-13

**Foundations**

1. **What already exists?** I checked the planned symbols against `readers.py`, `scan.py`, `ledger.py`, `config.py` and Session's read helpers. The dispatcher, bounded reads and three ledger reads already exist; the registry and shared ledger helper are new.
2. **Is the arc complete?** The plan names both package copies, installer catalogs, launcher, handoff and archive. The provider decisions and line-count explanation below need explicit coverage.
3. **Is there a simpler set of changes, including fewer tests?** Reusing the current normalized records, bounded reads and existing tests is the lighter route I found that still delivers the accepted separation. I did not run tests.

**Findings**

1. The accepted proposal requires the core to be free of decisions based on provider names, including settings, and requires a fourth provider to need only its reader, registration and shipping records. The plan says to reuse `config.py`, `stages.py` and `delegation.py` and select rules by evidence, but it does not say how to move their existing provider decisions. For example, `config.py:223` validates Antigravity settings, `stages.py:319` selects providers for corroboration, and `delegation.py:43` takes provider-specific alias sets. Explicitly route settings and corroboration capabilities through the registry, retaining the existing evidence limits, and check these modules for remaining provider-name decisions. This closes the gap without prescribing a new saved format.
2. The accepted proposal's rationale requires a before-and-after physical line count and an explanation of any growth. The plan's first “Shown working” bullet asks only to measure lines. Add the comparison and explanation of growth to the recorded evidence, using the stated counting boundary.

## Plan review -- Codex (Security Review) -- 2026-12-13

**Foundations**

1. **What already exists?** I checked the graph's fixed lookup, Meter's log dispatcher, and Session's `open_directory` and `read_regular_bytes`. Meter can keep its dispatcher, held-directory reads and bounded ledger reads.
2. **Is the arc complete?** The installer and launcher move together. The plan needs to specify who opens Antigravity files and how the launcher checks the newly nested packages.
3. **Is there a simpler set of changes, including fewer tests?** Keep the existing path checks and check the new package level through the existing launcher refusal test. I read the source at `f822515de` and ran no Meter tests.

**Findings**

1. The plan specifies package-relative imports and promises the linked-package refusal. `dev/tools/tool_startup.py:95` checks only the outer package and its initializer. The refusal test in `tests/test_meter_split.py:138` also covers only the outer package. The new core and provider directories are import locations inside that unchecked boundary. Require the launcher to check the known nested package paths before importing them. Extend the existing launcher check to confirm a linked nested package returns the usual unavailable receipt and runs no code from the linked location.
2. The Antigravity search currently opens and verifies directories and files itself (`dev/tools/_meter/scan.py:199`, `:257`, `:318`). Moving that whole function would give the provider an opening path of its own despite the accepted requirement that providers request context through core controls. Specify that the core keeps the approved root, held-directory opens and shared byte and entry accounting. The provider can match and rank evidence that those controls supply. Keep the existing incomplete-search refusal when a required read fails or reaches its limit.
