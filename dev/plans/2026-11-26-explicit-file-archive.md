# Plan: Archive the exact files named

**Source proposal**: dev/proposals/archive/2026-11-26-codex-meter-plan-closeout.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-26
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Build summary

Add one Cairn-only command that archives the plans, proposals, strategy
notes and related files listed on its command line. Fill a plan's cost
table from Meter's saved report. Print the moves for the agent's
existing board and link update.

## Source proposal

Implement the accepted explicit-file tool. The caller supplies each
document and each owned companion. The move neither decides lifecycle
readiness nor stages or commits files.

## Scope

Add `dev/tools/archive.py` with positional file names only. Place every
file at the same path under its kind's `archive/`. Accept a dated primary
Markdown file directly in one of the three active directories. A
companion must be its exact sibling `--appendix.md` or a file below its
same-stem directory. Require that primary in the same invocation.
Perform no discovery. Check the plan header for `ready-to-archive`,
proposal header for its terminal state and recorded Decision, and the
strategy header for `settled` or `promoted`. Reject living references.
Preserve proposal and strategy bytes, including review history.

Preflight all names and destinations. Use the existing safe Git reader
for the current root, HEAD tree and stage-zero index entries. Read each
named regular file with its no-link helper and compare its Git blob
object to both HEAD and the index. Use normalized literal paths and
disallow duplicates and archive destination collisions. Keep the root
and parent directories link-free. Recheck inspected source and
destination route before writing. Publish each destination exclusively
and finish writing before removing its source. Recheck the source
before removing it. A refusal before writing leaves all sources in
place. A later failure prints completed and pending paths and retains
the original or complete destination, without rolling back another
writer's files. Preserve ordinary file mode.

For at least one selected plan, use Meter's existing enabled consent
and configured current-project selection. Read only the fixed saved
project export once and validate it with Pulse's existing closed
parser, including exact project alias and schema. Filter directly on
each selected active plan. Render literal aggregate step/model/tier,
reply, weighted and test-wait values, and snapshot age and coverage.
Absent or invalid figures stay unknown. Replace the one status header
and the recognized closeout cost table. Append the cost table when no
closeout cost table exists. Refuse ambiguous status or multiple
recognized tables. Retain all other bytes, including review records.

**Reuse.** `git_read.py` already provides Git selection, no-program
reads and no-link file reads. `meter.py` supplies consent and project
matching. `pulse.py` validates the existing aggregate. The board and
link checker report or check results, and neither moves files.

Proposed paths:
- `dev/tools/archive.py`

### Documentation / doctrine surface

Add one Cairn-specific instruction to `dev/plans/_template.md` at cost
closeout. The adopter template and governing rules keep their current
procedure. The new script owns its public Promises and the focused
test adds the corresponding Guards.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Implement the explicit-file move and saved cost table, document the invocation and verify | Both plan reviews | Cairn development tool |

## Acceptance criteria

A single call with explicit names moves one eligible document of each
kind and both companion shapes. Unlisted files stay in place. An
eligible plan has a literal cost table or an explicit unknown. A wrong
state, linked file, changed input or existing destination refuses.
Partial failure preserves the files and identifies unfinished paths.

## Scope delta

**Scope delta**: preserved.

## Verification

Use a focused command group with disposable Git, a synthetic saved
report, and named controls for inactive consent, malformed cost data,
invalid state, uncommitted or linked inputs, destination collision and
one interrupted move. No live Meter refresh, outside source reads,
or broad test run. Compare changed prose with its targeted checks and
obtain both code reviews.
