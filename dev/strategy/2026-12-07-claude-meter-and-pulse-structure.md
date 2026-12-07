# Meter and Pulse: what serves the purpose, and how to build it

**Author**: Strategy (Claude)
**Model**: claude-opus-5-5
**Date**: 2026-12-07
**Status**: draft
**Type**: design-exploration
**Surfaces this would feed**: a v0.11 plan for the `dev/PLANNING.md` row "Revisit the Meter and the Pulse tool" (v0.11 step 1); the v0.10.1 row for [#112](https://github.com/MSUHydrogeology/cairn/issues/112) only where noted

## Summary

**Why there are two files.** `~/.cairn/meter/ledger.json` is the Meter's
private store for the whole account: retained replies under hashed keys,
bookmarks into each provider's logs, and every project's stage records.
`dev/measurement/meter.json` is a counts-only copy for one project, so that
`archive.py` and Pulse need not open that store. The split buys a privacy
boundary. It costs a second format, about 450 lines re-checking a file the
Meter just wrote, and a copy that goes stale (hence #112's "refresh before
archiving"). The boundary does little work: `archive.py` already reads the
consent file in the home folder.

**Recommendation:** one tool, the Meter, with one store, the ledger.

Pulse and `meter.json` go away. Archive, the session-end summary and the
v0.12 budget guard ask the Meter, which answers from the ledger in memory.
The Meter reuses the read, write and lock code Cairn already ships. The
package is `_meter/` beside `meter.py`, and the provider-reader rewrite
comes last. The result is about 5,700 lines, down from 8,187 (estimate).
Ledger history and the privacy promises stay. Start after v0.10.1.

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

**Built well:** inputs are bounded, failures end in closed receipts, and
the 31 tests drive the real command line for all three providers.

**Built badly:**

- `read_records` is 764 lines, nests 9 blocks deep and interleaves the
  three providers. Its inner `verify_project` is dead.
- Four more functions run 224 to 359 lines, and `archive.py` uses private
  names.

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
| Pulse: usage reader, report versions 1–4 | 620 | J3, J4 |
| Pulse: usage rendering | ~125 | J4 |
| `archive.py`: cost table, turnaround, test time (lines 118–425) | 308 | J3 |
| **Serves none:** Pulse JUnit and test-inventory comparison, labels, their rendering and flags | ~700 | — |
| **Serves none:** Pulse artifact snapshot reader | 370 | — |
| **Serves none:** Meter provider-timing ("waits") checks, inside the ledger part | ~150 | — |
| **Serves none:** Meter `requested_accounts`, spread through the readers | ~40 | — |

### Parts that serve none of the four jobs

- **Test comparison.** Its flags appear only in the two measurement
  READMEs (one ships), `pulse.py` and one archived plan; no routine passes
  them. Lost: a manual comparison of test runs.
- **Artifact reader.** Used only by `tests/audit_report.py` and one test;
  neither ships. Lost: Cairn's audit pulse of review files.
- **Waits.** New ledgers hold none, so nothing is lost.
- **`requested_accounts`.** Undocumented and untested; it filters nothing.
  Keep accepting the key so that consent files still load.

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

## Recommendation: one Meter, in components

The package is `_meter/`, beside `meter.py`. Line counts are estimates.

| Component | Holds | Jobs | Lines |
|---|---|---|---|
| `meter.py` | command line: status, `refresh`, `report`; closed receipts | all | ~300 |
| `config.py` | consent, model weights | J1, J2 | ~700 |
| `ledger.py` | load, version check, merge, 14-day fold | J1 | ~800 |
| `stages.py` | tie replies to plan steps | J1 | ~240 |
| `scan.py` | find logs, bookmarks, Antigravity project search, Codex fork proof | J2 | ~1,300 |
| `linereader.py` | bounded incremental line reader | J2 | ~420 |
| `codex.py`, `claude.py`, `antigravity.py`, `events.py` | one reader per provider | J1, J2 | ~1,500 |
| `report.py` | plan cost rows for archive, session summary, project totals | J3, J4 | ~400 |

`archive.py` keeps placing the table ("costs unknown" without the Meter)
and its turnaround and test-time columns; its usage rows come from
`report.py`.

| Step | Work |
|---|---|
| 1 | **Seams:** one test patch point that reaches moved code; an in-process call into the Meter for `archive.py`. |
| 2 | **Remove:** the test comparison and the artifact reader (decided), the waits checks, and the effect of `requested_accounts`. |
| 3 | **Unify the output:** build `report.py` on the ledger and switch archive and session-end to it. Retire `pulse.py` and `meter.json`. |
| 4 | **Reuse** the shipped machinery above, and slim the ledger check (see the open questions). |
| 5 | **Moves:** config, line reader, stages, ledger and scan. |
| 6 | **Provider readers:** rewrite `read_records` as one reader per provider, one provider per commit, last. |

**Defect for v0.10.1:** `meter.py` loads `pulse.py` at import, outside
`main`'s `try`. Fix it there; step 3 removes the load.

**Cost (estimated):**

- Steps 2 to 4 change what adopters see, so they need a proposal.
- Step 4 also touches `git_read.py` and `session.py`.
- Step 5 is low-tier moves.
- Step 6 and the slimmed ledger check are high-tier and should weigh the
  heavy review tier.
- New files need install mappings and a place in the test "Guards" list.

**Risks:**

- **Tests that no longer reach moved code.** Step 1 comes first for this
  reason.
- **A ledger-version bump** would cost adopters their history.
- **Merge conflicts** with the v0.10.1 fixes.
- **Removed flags** break adopter scripts that pass them.

**Where #112 touches this, left to v0.10.1:**

- Step 3's call gives "refresh before archiving" for free. If #112 builds
  it on the saved file, keep that small.
- Proposal-stage steps belong in `stages.py`; rewriting stale tables would
  use `report.py`.

## What changes for adopters

**What changes:**

- `dev/tools/pulse.py` is retired. A `_RETIRED_INSTALLS` row lets
  `upgrade --remove-retired` delete an unedited copy.
- `dev/measurement/meter.json` is no longer written; an old copy is
  git-ignored. `upgrade.py` uses its existence to decide whether to add the
  "Turn on the usage meter" task, so that check needs another signal.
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

- **Slimming the ledger check:** about 740 lines re-check, field by field,
  a file only the Meter writes. A version check, a shape check and a digest
  might replace most of them (~400 lines saved, estimate). A digest added
  inside the ledger would refuse existing ledgers; one kept beside it still
  needs a full check on the first load. The proposal settles this.
- **J4:** today's report gives project totals by day and plan step, not
  this session's cost. Is a per-session figure wanted?
