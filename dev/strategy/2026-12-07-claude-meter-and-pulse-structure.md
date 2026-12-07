# Meter and Pulse: what serves the purpose, and how to build it

**Author**: Strategy (Claude)
**Model**: claude-opus-5-5
**Date**: 2026-12-07
**Status**: draft
**Type**: design-exploration
**Surfaces this would feed**: a v0.11 plan for the `dev/PLANNING.md` row "Revisit the Meter and the Pulse tool" (v0.11 step 1); the v0.10.1 row for [#112](https://github.com/MSUHydrogeology/cairn/issues/112) only where noted

## Summary

About 1,500 of the two tools' 8,187 lines serve none of the Maintainer's
four jobs (estimate), mostly in Pulse. I recommend:

- Retire Pulse as a separate tool.
- Remove its test-report and artifact readers.
- Fold its usage reader into the Meter.
- Split the Meter into `_meter/` beside `meter.py`, as `_intent/` sits
  beside `intent.py`.

The order is seams, then removals, then moves, with the provider-reader
rewrite last. The result is about 6,500 lines (estimate). Ledger history
and the privacy promises stay. Start after v0.10.1.

## The purpose

The Maintainer called the two files "near unmaintainable, even by AI"
(`f97399497`). On 2026-12-07 they set the purpose (verbatim): "Basically, we
want a tool that reports costs to develop plans. It shouldn't be bloated. It
should work across at least our three agent types. It should put tables in
each plan at archive, and summarize at the end of a session."

The four jobs are:

- **J1:** report plan costs.
- **J2:** work across Codex, Claude and Antigravity.
- **J3:** put a cost table in each plan at archive (`archive.py`).
- **J4:** summarize at session end.

## Method

Measured at `bf1293ff9` with Python's `ast` (sizes), `git log --follow`
(history) and `git grep -l -F` over all tracked files, including what ships
under `templates/` and `install/`. The search found the known positive
`--artifact-input` in `dev/measurement/README.md`. The
`templates/skills/_lib/` copies are byte-identical. I ran no test, Meter,
Pulse or graph. A `~` marks an estimate.

## Findings

### How well the Meter is built

**Built well:** inputs are bounded, every failure ends in a closed receipt
that never echoes a path, and the 31 tests in `tests/test_meter.py` drive
the real command line for all three providers, so they survive moves.

**Built badly:**

- `read_records` is 764 lines, nests 9 blocks deep and branches on
  `tool ==` throughout, so changing one provider means reading all three.
  Its inner function `verify_project` is dead.
- Four more functions run 224 to 359 lines.
- The report format is written in `meter.py` but checked in `pulse.py`,
  and `archive.py` uses their private names.
- **Defect (found by reading):** `meter.py` loads `pulse.py` at import
  (line 79), outside `main`'s `try`. If `pulse.py` is missing, the result
  is a traceback, not the promised closed answer.
- It has grown from 1,500 to 6,309 lines since 2026-11-06.

### What each part is for

| Part | Lines | Jobs |
|---|---|---|
| Meter: command line and receipts | 330 | J1, J4 |
| Meter: consent and model settings | 780 | J1, J2 |
| Meter: log discovery and Antigravity project search | 370 | J2 |
| Meter: stages (tying replies to plan steps) | 240 | J1 |
| Meter: lock, write-and-rename, bounded line reader | 565 | J1, J2 |
| Meter: ledger checks, merge, 14-day fold | 1,200 | J1 |
| Meter: scan, Codex fork proof, refresh | 975 | J2 |
| Meter: provider readers, pricing, sub-agent links | 1,590 | J1, J2 |
| Meter: report writer | 240 | J3, J4 |
| Pulse: usage reader, report version 4 | ~420 | J3, J4 |
| Pulse: usage rendering | ~125 | J4 |
| `archive.py`: cost table, turnaround, test time (lines 118–425) | 308 | J3 |
| **Serves none:** Pulse JUnit and test-inventory comparison, labels, their rendering and flags | ~700 | — |
| **Serves none:** Pulse artifact snapshot reader | 370 | — |
| **Serves none:** Pulse reading report versions 1 to 3 | ~200 | — |
| **Serves none:** Meter provider-timing ("waits") checks, inside the ledger part | ~150 | — |
| **Serves none:** Meter `requested_accounts`, spread through the readers | ~40 | — |

### Parts that serve none of the four jobs

- **Test comparison.**
  - Users: `--junit-report` and `--tier-inventory` appear only in the two
    measurement READMEs (one ships), `pulse.py` and one archived plan. No
    skill, rule or session step passes them.
  - Lost: a manual comparison of two test runs; adopter use is unknown.
- **Artifact reader.**
  - Users: only `tests/audit_report.py --pulse-input` and one test. Neither
    ships.
  - Lost: Cairn's audit pulse of review files.
- **Report versions 1 to 3.**
  - Users: none. `meter.json` is rewritten each refresh, and `archive.py`
    accepts only version 4.
  - Lost: showing a stale file without refreshing.
- **Waits.**
  - Users: none. New ledgers hold none.
  - Lost: nothing shown. A few lines stay to drop an old ledger's waits.
- **`requested_accounts`.**
  - Users: none; it is undocumented and untested. It filters nothing and
    only marks replies unproven.
  - Lost: nothing. Keep accepting the key, so consent files still load.

**Decided (Maintainer, 2026-12-07, verbatim):** "Remove the test report
comparison and the artifact reader from Pulse."

**Pulse need not remain a separate tool.** Only its usage reader and
rendering serve the four jobs, and they belong to the Meter.

## What changes for adopters

**What changes:**

- `dev/tools/pulse.py` stops shipping. A `_RETIRED_INSTALLS` row lets
  `upgrade --remove-retired` delete an unedited copy.
- `refresh --report` loses the test, artifact and label flags; passing one
  is a usage error.
- `refresh --report --json` prints a usage-only record instead of
  `cairn-pulse/1`, and the session-end skill text changes with it.
- Saved reports of versions 1 to 3 are no longer read; the next refresh
  rewrites them.

**What stays:**

- `meter.py` with its commands, exit codes and `cairn-meter-refresh/1`.
- The consent file, with `requested_accounts` ignored.
- `meter-models.json`.
- The ledger (`cairn-meter-ledger/9`, reader `cairn-source-readers/9`)
  and its history. A version change would force adopters to set the ledger
  aside, and since `rebuild` does not back-fill, they would lose that
  history.
- `meter.json` version 4 and the archive cost tables.
- The privacy promises: consent-only reads, no paths or log text in output,
  closed failures.
- New files are standard-library only, verbatim, loaded with `importlib`
  from beside `meter.py`, and installed only with the Meter. A missing
  component gives the closed answer.

**Upgrade note (draft):** "Pulse is retired; its usage report is part of
`meter.py refresh --report`. The test-report and artifact inputs are
removed. Run `upgrade --remove-retired` to delete an unedited
`dev/tools/pulse.py`. Your usage ledger and consent file are unchanged."

## Options

1. **Do nothing:** keeps the bloat.
2. **Split everything, change nothing:** this note's first draft; it moves
   about 1,500 lines that serve no job.
3. **Remove, fold, then split** (recommended).

## Recommendation

Name the package `_meter/`, beside `meter.py`. Steps run smallest first.

| Step | Work | Kind |
|---|---|---|
| 1 | **Seams, no behaviour change:** one test patch point for clock, home and limits that reaches moved code; fix the import crash; a public reader for `archive.py`. | small change |
| 2 | **Remove:** the test comparison and the artifact reader (both decided), then report versions 1 to 3, waits and `requested_accounts`. Update both measurement READMEs, the session-end skill and `tests/audit_report.py`. | removal |
| 3 | **Fold:** Pulse's remaining usage reader and rendering join the report writer in `_meter/report.py` (~700 lines). Retire `pulse.py`. | fold |
| 4 | **Leaf moves:** `config.py` (~750), `files.py` (lock, write-and-rename, line reader, ~565), `stages.py` (~240). | move |
| 5 | **Ledger and scan:** `ledger.py` (~1,050) and `scan.py` (~1,350). | move |
| 6 | **Provider readers:** rewrite `read_records` as `codex.py`, `claude.py` and `antigravity.py` over a shared event record, one provider per commit. Remove the dead inner function. | rewrite |

**Result (estimate):** about 6,500 lines, down from 8,187, with `meter.py`
a launcher of about 300 and no part over about 1,350. The bulk left is J2:
reading three providers' logs incrementally without double counting.

**Cost (estimated):**

- Steps 2 and 3 change what adopters see, so they need a proposal.
- Steps 4 and 5 are low-tier moves, each with one standard review.
- Step 6 is high-tier design in a reader of private logs; it should weigh
  the heavy review tier.
- Each new file needs a `_SKILLS_MAPPINGS` row, a lockfile entry and a
  place in `tests/test_meter.py`'s "Guards" list.
- Graph refreshes will exceed ten files, so each needs the Maintainer's
  approval.

**Risks:**

- A moved function might not see a patched limit, so a test could pass
  without reaching the code. That is why step 1 comes first.
- An accidental ledger-version bump would cost adopters their history.
- Merge conflicts with the v0.10.1 fixes; start after that cut.
- Removed flags break adopter scripts that pass them (use unknown).

**Where #112 touches this, left to v0.10.1:**

- Its archive refresh and cost table (J3) use the private names step 1
  replaces; #112 settles what `archive.py` needs first.
- Its proposal-stage steps change stage attribution and perhaps the report
  format. A version 5 should land before step 3.
- The v0.12 budget guard will read the Meter through step 1's reader.

## Open questions

- J4: today's report gives project totals by day and plan step, not this
  session's cost. Is a per-session figure wanted? It would be new work.
- Retiring the upgrade of schema 6 to 8 ledgers is a Maintainer decision,
  outside this work.
