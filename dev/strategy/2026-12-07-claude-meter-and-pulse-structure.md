# Meter and Pulse: what serves the purpose, and how to build it

**Author**: Strategy (Claude)
**Model**: claude-opus-5-5
**Date**: 2026-12-07
**Status**: promoted (→ dev/plans/archive/2026-12-08-meter-and-pulse-split.md)
**Type**: design-exploration
**Surfaces this would feed**: a v0.11 plan for the `dev/PLANNING.md` row "Revisit the Meter and the Pulse tool" (v0.11 step 1); the v0.10.1 row for [#112](https://github.com/MSUHydrogeology/cairn/issues/112) only where noted

## Summary

**Why there are two files.** `~/.cairn/meter/ledger.json` is the Meter's
private store for the account: replies under hashed keys, log bookmarks
and stage records.
`dev/measurement/meter.json` is a counts-only copy for one project, so that
`archive.py` and Pulse need not open that store. The split buys a privacy
boundary. It costs a second format, about 450 lines re-checking a file the
Meter just wrote, and a copy that goes stale (hence #112's "refresh before
archiving"). The boundary does little work: `archive.py` already reads the
consent file in the home folder.

**Recommendation:** one tool, the Meter, with one store, the ledger.

Pulse and `meter.json` go away; archive, session-end and the budget guard
ask the Meter, which reuses code Cairn ships. The package is `_meter/`,
about 5,700 lines down from 8,187 (estimate). Replies with no plan get
counted by reason. Ledger history and privacy promises stay. Start after
v0.10.1.

## The purpose

The Maintainer called the two files "near unmaintainable, even by AI"
(`f97399497`). On 2026-12-07 they set the purpose (verbatim): "Basically, we
want a tool that reports costs to develop plans. It shouldn't be bloated. It
should work across at least our three agent types. It should put tables in
each plan at archive, and summarize at the end of a session." Later the
same day: "all of pulse should go away, and everything should be part of
Meter, with a unified design. It probably needs to be split into separate
components", and "bulky protected reads should not happen, and we should
re-use existing machinery that Cairn ships for this".

The four jobs are:

- **J1:** report plan costs.
- **J2:** work across Codex, Claude and Antigravity.
- **J3:** put a cost table in each plan at archive (`archive.py`).
- **J4:** summarize at session end.

## Method

Measured at `bf1293ff9` with `ast`, `git log --follow` and `git grep -l
-F` over all tracked files, shipped ones included. The search found a known
positive. I ran no test, Meter, Pulse or graph. `~` marks an estimate.

## Findings

### How well the Meter is built

Inputs are bounded, failures end in closed receipts, and 31 tests drive
the real command line for all three providers. But `read_records` is 764
lines, nests 9 blocks deep and interleaves the three providers. Four more
functions run 224 to 359 lines.

### What each part is for

| Part | Lines | Jobs |
|---|---|---|
| Meter: command line and receipts | 330 | J1, J4 |
| Meter: consent and model settings | 780 | J1, J2 |
| Meter: log discovery, Antigravity project search | 370 | J2 |
| Meter: stages | 240 | J1 |
| Meter: lock, writes, line reader | 565 | J1, J2 |
| Meter: ledger checks, merge, 14-day fold | 1,200 | J1 |
| Meter: scan, Codex fork proof, refresh | 975 | J2 |
| Meter: provider readers, pricing, sub-agent links | 1,590 | J1, J2 |
| Meter: report writer | 240 | J3, J4 |
| Pulse: usage reader, report versions 1–4 | 620 | J3, J4 |
| Pulse: usage rendering | ~125 | J4 |
| `archive.py`: cost table (lines 118–425) | 308 | J3 |
| Pulse test comparison, with its rendering | ~700 | none |
| Pulse artifact reader | 370 | none |
| Meter "waits" checks | ~150 | none |
| Meter `requested_accounts` | ~40 | none |

### Parts that serve none of the four jobs

- **Test comparison:** named only in the measurement READMEs, `pulse.py`
  and one archived plan; no routine uses it.
- **Artifact reader:** used only by `tests/audit_report.py`, which does not
  ship.
- **Waits:** new ledgers hold none.
- **`requested_accounts`:** undocumented and untested, and it filters
  nothing. Keep accepting the key.

**Decided (Maintainer, 2026-12-07, verbatim):** "Remove the test report
comparison and the artifact reader from Pulse." The rest of Pulse goes
with `meter.json`; its rendering becomes the Meter's report.

### Machinery Cairn already ships

| Meter's own | Shipped equivalent |
|---|---|
| `_read_limited`, `_read_account_json` | `git_read._checked_bytes` |
| `_is_link` | `git_read._is_reparse` and `session.py`'s link checks |
| `_write_beside_and_rename` | `session._write_replacing` |
| `_take_lock` | `session.HandoffLock`, if it fits |
| `_capture_project_stages` | `_intent/record_io.read_log` (work-intents only) |

Reuse means giving these helpers public names.

### Replies with no plan

The Maintainer asked (2026-12-07, verbatim) that I "address the unassigned
replies--if any such remain after the 0.10.1 updates".

**Measured** from committed files at `1972616b4`:

- 17 of the 28 archived cost tables say "No measured rows match this
  plan". All 17 postdate the first stage record (2026-11-24), and the
  newest reports 8,294 replies with no plan.
- All 17 have stage records naming their exact path, so the path is not
  the cause.
- 16 of the 17 are Codex plans, yet nine other Codex plans got rows.
- 99 of 643 stage records give a bare plan name. `archive.py` matches only
  exact paths, so those never reach a table.

**From the code, not traced:** `_tie_instant` leaves a reply untied in
these cases:

- its run has no stage, or the stage's run key differs from the Meter's;
- two stages of the run share a timestamp;
- the reply precedes the run's first stage;
- the project, run or time is unknown.

Stale saved reports add misses. Which case dominates needs the Meter's
data, which I did not read.

**Design response:**

- If untied replies remain after v0.10.1, `report.py` counts them by
  reason.
- `stages.py` resolves bare plan names and archived paths.
- Sessions that declared no plan show as "outside plans", not as lost.

## Recommendation: one Meter, in components

The package is `_meter/`, beside `meter.py`. Line counts are estimates.

| Component | Holds | Jobs | Lines |
|---|---|---|---|
| `meter.py` | command line, receipts | all | ~300 |
| `config.py` | consent, model weights | J1, J2 | ~700 |
| `ledger.py` | load, version check, merge, 14-day fold | J1 | ~800 |
| `stages.py` | tie replies to plan steps | J1 | ~240 |
| `scan.py` | find logs, bookmarks, project search, fork proof | J2 | ~1,300 |
| `linereader.py` | bounded incremental line reader | J2 | ~420 |
| `codex.py`, `claude.py`, `antigravity.py`, `events.py` | one reader per provider | J1, J2 | ~1,500 |
| `report.py` | plan rows, session summary | J3, J4 | ~400 |

`archive.py` keeps placing the table; its usage rows come from `report.py`.

| Step | Work |
|---|---|
| 1 | **Seams:** one test patch point that reaches moved code; an in-process call into the Meter for `archive.py`. |
| 2 | **Remove** the four parts that serve none. |
| 3 | **Unify the output:** build `report.py` on the ledger, with untied reasons and plan-name resolution, and switch archive and session-end to it. Retire `pulse.py` and `meter.json`. |
| 4 | **Reuse** the shipped machinery above, and slim the ledger check (see the open questions). |
| 5 | **Moves:** config, line reader, stages, ledger and scan. |
| 6 | **Provider readers:** rewrite `read_records` as one reader per provider, one provider per commit, last. |

**Defect for v0.10.1:** `meter.py` loads `pulse.py` at import, outside
`main`'s `try`, so a missing `pulse.py` gives a traceback.

**Cost (estimated):**

- Steps 2 to 4 change what adopters see and need a proposal.
- Step 4 also touches `git_read.py` and `session.py`.
- Step 6 and the slimmed ledger check should weigh the heavy review tier.

**Risks:**

- Tests that no longer reach moved code; step 1 comes first for this reason.
- A ledger-version bump would cost adopters their history.
- Removed flags break adopter scripts that pass them.

**Where #112 touches this, left to v0.10.1:**

- Step 3 gives "refresh before archiving" for free; keep any v0.10.1
  version small. Proposal-stage steps belong in `stages.py`.

## What changes for adopters

**What changes:**

- `dev/tools/pulse.py` is retired. A `_RETIRED_INSTALLS` row lets
  `upgrade --remove-retired` delete an unedited copy.
- `dev/measurement/meter.json` is no longer written. `upgrade.py`'s
  onboarding check, which tests for that file, needs another signal.
- `refresh --report` loses the test, artifact and label flags. Its JSON
  record replaces `cairn-pulse/1`, and the session-end skill text changes.
- Archiving with the Meter on refreshes the ledger first.

**What stays:**

- `meter.py`'s commands (`rebuild` as an alias), exit codes and receipt.
- The consent file (`requested_accounts` ignored) and `meter-models.json`.
- The ledger (`cairn-meter-ledger/9`) with its history.
- The cost-table format.
- The privacy promises: consent-only reads, counts only in output, closed
  failures.

**Upgrade note (draft):** "Pulse is retired and `dev/measurement/meter.json`
is no longer written; archive and session-end ask the Meter directly. Run
`upgrade --remove-retired` to delete an unedited `dev/tools/pulse.py`. Your
ledger and consent file are unchanged."

## Open questions

- **Slimming the ledger check:** about 740 lines re-check a file only the
  Meter writes. A version check, a shape check and a digest kept beside the
  ledger might save ~400 lines. Existing ledgers still need one full check.
  The proposal settles this. Disposition: the plan's step 7 (4b) was marked droppable and was dropped; the full ledger check stays.
- **J4:** is a per-session cost wanted, beyond project totals? Disposition: yes; built as the "This session" table in `report.py` (plan code review C1).
