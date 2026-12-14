# Give Meter a shared core and one reader per provider

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-13
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Conventions](../rules/conventions.md), [Testing](../rules/testing.md), [Meter consent](../measurement/README.md#meter-consent)

## Decision summary

Give each of Meter's three providers a plugin that translates its logs into common facts, and let one shared core count, assign and price the replies. Keep existing commands, consent, saved data and results unchanged.

## Context

At `43ce91f27` I counted 7,525 physical lines in [the launcher](../tools/meter.py) and [its package](../tools/_meter/), counting installed twins once. Three files account for 4,491 lines. [`read_records`](../tools/_meter/readers.py) alone spans 799 lines and interprets all three providers. [`scan.py`](../tools/_meter/scan.py) decides how to find projects, verify copied conversations, resume reads and answer commands. [`ledger.py`](../tools/_meter/ledger.py) checks provider-specific history alongside storage and daily totals.

This makes a provider change hard to contain. For instance, [`stages.py`](../tools/_meter/stages.py) names two providers to decide whether a helper can keep its launch step after a parent switches tasks.

## Proposal

Follow the test graph's [reader lookup](../tools/_test_graph/languages/__init__.py) and [common facts](../tools/_test_graph/core/facts.py). Ship all three readers with every Meter installation. A fixed lookup chooses one from the approved source's tool name. Only Cairn ships executable plugins. A project cannot supply a module path.

Proposed paths:
- `dev/tools/_meter/core/`
- `dev/tools/_meter/providers/`

Put the common code in `dev/tools/_meter/core/` and a folder per tool in `dev/tools/_meter/providers/`. Mirror both under `templates/skills/_lib/_meter/`.

### What a provider supplies

Each provider's `reader.py` describes where to look, interprets its settings and translates a bounded stream into the same kinds of evidence. Include reply identities, timestamps, token counts, models, project clues, launches, copied history and missing or conflicting information. Keep provider-specific details local. Use the existing normalized records as the starting point for `core/facts.py`. This is an in-memory agreement between functions. No second saved format.

| Provider | Work that belongs there |
|---|---|
| Codex | Decode threads, counters, paired calls and child headers. Isolate copied conversation evidence in `forks.py`. |
| Claude | Decode assistant usage, cache durations, nested calls and returned child identities. |
| Antigravity | Describe conversation folders and token fields. Keep the search for project references in `attribution.py`. |

### What the core decides

* `config.py`, `scan.py` and `linereader.py` own consent, approved paths, bounded reads, recovery and bookmarks. Providers request needed context through those controls. A provider cannot expand a read allowance or decide that a failed read counts.
* `delegation.py` checks parent and child evidence together. `stages.py` applies one timing rule. For example, verified evidence from both sides can preserve a launch step across a switch. A child message alone cannot. Keep the existing limits on which evidence qualifies, including for saved links.
* `validation.py` checks saved records. `ledger.py` owns storage and updates. `aggregation.py` reconciles duplicate replies and combines older days. Reuse common merge rules where they agree. Keep the extra checks that protect already saved assignments.
* `pricing.py` prices usage. `summary.py` groups it. `report.py` renders it. `cli.py` handles commands. Keep `meter.py` as the entry for the terminal, [handoff](../tools/_session/handoff.py) and [archive](../tools/archive.py), including `plan_costs`.

Remove the old mixed reader and launch decoder as their jobs move. Keep the core free of decisions based on provider names, including settings, saved history and warnings. Let the registered reader interpret provider-specific fields even when reading a saved ledger. Preserve existing identity calculations and never store raw identifiers or log text.

### Deliver it to adopters

Update the [installer](../../install/_scaffold/config.py), [layout catalog](../../install/_scaffold/layout_catalog.py), lock entries and both copies together. Preserve package loading from the launcher's own folder and the scientific starter's exclusion of Meter. I checked the v0.11.0 tag. Eight installed modules move out of the package root. The package initializer stays. Use the existing retirement mechanism for removed destinations. The Maintainer said “Assume no adopter edits to meter”. No custom migration or forwarding files for those old modules.

## Rationale

A fourth provider should require its reader, registration and shipping records. It should reuse the same accounting rules. Measure lines before and after and explain any growth. Eliminate duplicate decisions where possible. The main risk is changing attribution or counting the same reply twice when an earlier log is read again.

## Alternatives considered

Leaving the files alone avoids an upgrade but keeps provider decisions scattered. Extracting only the 799-line function leaves the scanner, ledger and step lookup dependent on provider names. A general plugin loader adds maintenance and another source of executable code without helping these three readers.

## Documentation / doctrine surface

Keep deliberation in `dev/` and governing rules unchanged. Update the package's developer guidance and the [agent guide](../measurement/README.md) and [installed guide](../../templates/core/dev/measurement/README.md) where paths change. Keep [the cost guide](../../docs/measuring-costs.md) focused on interpreting results. Record the upgrade in the changelog. Shipped Python and installer changes warrant heavy review.

## Evidence / verification plan

I inspected source and install mappings with Cairn Python 3.13.13 on Mac and Git. I have not implemented or timed the split.

* Replay identical retained inputs in memory. Compare assignments, reasons, counts, weighted totals and saved reports. Exercise each provider from synthetic logs through refresh, resume and recovery. Check copied history, a disputed launch, early step estimates and missing evidence.
* Use the graph for affected existing tests. Repoint guards to their owners. [The install test](../../tests/test_meter_split.py) currently lists only top-level files. Compare recursive relative paths so each provider's `reader.py` is checked. Update [the starter check](../../tests/release/test_scientific_starter.py) too.
* Check a fresh installation and an unedited v0.11.0 upgrade, the launcher and handoff, and an archive cost table. Confirm a missing package still reports unavailable. Check that saved reports need no log scan.

## Signals the change is wrong

A provider's log format still changes the core, adding one requires another counting path, identical inputs yield different results, or an upgrade loses recorded work or changes consent.

## Scope delta

None in this initial proposal.

## Review -- Codex (independent Proposal Reviewer) -- 2026-12-13

**Tier**: usual

The proposal aims to give each provider one reader while preserving Meter's accounting and consent. I read the proposal, the launcher, package initializer, scanner, installer retirement catalog and split tests at `7ffbeb489`. I did not run a refresh, an upgrade or tests; the line counts and replay results are not my measurements.

**Finding 1:** The verification plan does not connect the existing saved state to the new refresh path. Comparing identical inputs in memory and reading saved reports without a scan do not show that a new reader resumes an old bookmark without losing or counting a reply twice. `dev/tools/_meter/scan.py:873-915` uses the old cursor and owner to choose append, reread or replay; lines 1171-1184 write and compare the resulting cursor. Add an upgrade check that starts with a ledger and bookmarks produced by the old Meter, appends synthetic provider logs, refreshes with the new Meter, and compares assignments, counts, reasons and cursors with the old Meter on the same inputs. Refresh again without new input and check that totals stay unchanged. Include the retained recovery case where an eligible old cursor is replayed. This makes the promise to keep saved data and results testable across the transition.

**Foundations:**

1. **Should this happen as framed?** The split addresses the mixed reader and provider branches I saw in the scanner and ledger. The state-transition check above is needed to support the unchanged-results claim.
2. **How does it fit the project?** The launcher already loads a private package, and the installer catalogs its individual files. The proposed nested paths must remain installed together and preserve the launcher's unavailable response.
3. **Best alternative.** Extract the mixed reader alone and leave the rest in place. It reduces the immediate move but leaves provider decisions in scanning and saved-history validation.
4. **What would show it wrong?** An old ledger changes assignment or counts after refresh, a second refresh adds the same reply, or a provider change still requires a core accounting branch. I did not establish whether the proposed split can avoid every such branch.
