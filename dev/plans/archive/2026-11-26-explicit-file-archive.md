# Plan: Archive the exact files named

**Source proposal**: dev/proposals/archive/2026-11-26-codex-meter-plan-closeout.md
**Status**: archived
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
object to both HEAD and the index. Require matching regular-file Git
modes in HEAD and stage zero. Use normalized literal paths and
disallow duplicates and archive destination collisions. Keep the root
and parent directories link-free. Recheck inspected source and
destination route before writing. Write the complete bytes to an
exclusive temporary sibling and publish atomically without replacing
an existing destination. Remove only the tool's temporary file after a
failed publish. Recheck the source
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
one interrupted publication that leaves no partial destination. No live
Meter refresh, outside source reads,
or broad test run. Compare changed prose with its targeted checks and
obtain both code reviews.

## Plan review -- Codex (ordinary Reviewer) -- 2026-11-26

**Reviewed commit**: 1e46704ec85e5f474a401451f585adc47d6e3972
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. The command moves only named eligible files and fills plan costs from a saved report, leaving readiness decisions and the archive commit with the caller.
2. **Best alternative.** Reuse the existing Git reader and aggregate parser, with no discovery or new collection. One command covers the requested moves and cost entry without an archive hook.
3. **What would show it wrong?** Moving an unnamed file, overwriting a destination, losing a source during failure or recording unavailable usage as zero would defeat the outcome. The focused disposable checks name these cases.

**Rules weakened or lost?** None identified. Existing lifecycle decisions, adopter guidance and release duties remain.

**Coverage and limits.** Static read of the committed plan against the accepted explicit-file scope. No tests, filesystem probes or Security Review. Elapsed: unknown. Tokens: unknown.

## Plan review -- Codex Sol (Security Review) -- 2026-11-26

Reviewed commit: 1e46704ec85e5f474a401451f585adc47d6e3972

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Yes once the plan checks committed file type and publishes only complete destinations. A Git blob ID verifies bytes, and identical bytes can represent a symlink or regular file.
2. **Best alternative.** Verify the named committed source and publish one completed temporary sibling without overwrite. Keep the final source check and report interrupted progress.
3. **What would show it wrong?** Accepting a committed symlink as a regular file, overwriting a destination, or exposing an unfinished archive file after a refused move would violate Scope.

**Blocking.** After the HEAD and index comparison, add: “Require regular-file Git modes at HEAD and stage zero, and require those modes to match.” Replace “Publish each destination exclusively and finish writing before removing its source” with: “Write the complete destination bytes to an exclusive temporary sibling, preserve ordinary mode, then publish atomically without replacing an existing name. Remove only this invocation's temporary file on failure. A failed publish leaves no partial archive file.” Use the existing interruption control to check that no partial destination appears.

**Rules weakened or lost?** The correction preserves explicit selection, lifecycle authority and the existing consent and export checks.

**Coverage.** Static read of the committed plan and accepted proposal. No tests, file moves or Meter data reads. Elapsed and tokens: unknown.

**Author response.** Applied the exact regular-file mode and complete
no-overwrite publication checks. The interruption case verifies the
incomplete destination stays absent. Elapsed and tokens: unknown.

## Implementation -- Codex -- 2026-11-26

Code review candidate: `68ef3e5e44d7994e02bbdcea23bbe6a22dc54007`.
One positional list selects all moves. The command preserves adjacent
files, reads the saved aggregate once, checks every candidate and
publishes each completed file without overwriting.

Nine focused cases passed with macOS Python 3.13.13. They covered a
mixed batch, a weighted cost, unknown costs with malformed, disabled
or foreign data, and five refusal paths. An interrupted second move
left the first complete and the second in place. Only the saved
fixture and affected ready-state case were repeated after corrections.
Claim, link and diff checks passed. No full suite or native Windows check.
Elapsed and tokens: unknown.

**Benefit versus cost**: worth it -- one explicit command; the focused
checks took about 11 seconds across batches. Remaining burden is one
Cairn-local command. Revisit if the archive layout changes.

## Code review -- Codex (ordinary Reviewer) -- 2026-11-26

**Reviewed commit**: 68ef3e5e44d7994e02bbdcea23bbe6a22dc54007
**Verification record**: 2028758efb470d7a0e9c30aca5551e5f798adc07
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. The command takes only explicit positional files, checks their ownership and readiness, and prints moves for the existing archive commit. The template tells the caller how to use it.
2. **Best alternative.** Reuse the Git reader and saved aggregate parser, as implemented. A single preflight and no-overwrite publication avoid discovery and leave board and link work with the existing process.
3. **What would show it wrong?** Moving an unnamed file, replacing an archive destination, losing a source on interruption or reporting unavailable usage as zero would defeat the plan. The recorded focused cases cover the mixed batch, refusals, interruption and unknown costs.

**Rules weakened or lost?** None identified. Lifecycle decisions and the scoped archive commit remain with the caller.

**Coverage and limits.** Static read of the committed command, template and verification record. No tests or probes rerun, native Windows check or Security Review. Elapsed: unknown. Tokens: unknown.

## Code review -- Codex Sol (Security Review) -- 2026-11-26

Reviewed commit: 68ef3e5e44d7994e02bbdcea23bbe6a22dc54007

Verification record: 2028758efb470d7a0e9c30aca5551e5f798adc07

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Yes after the two narrow fixes below. The code compares the Git modes and blob IDs and checks the exact source bytes (`dev/tools/archive.py:64`, `dev/tools/archive.py:174`).
2. **Best alternative.** Keep the same-directory temporary file and exclusive publication. Reuse the consent-gated, bounded and validated export read (`dev/tools/archive.py:110`, `dev/tools/archive.py:215`).
3. **What would show it wrong?** Source deletion without the exact complete destination, or a table example in a review being rewritten as closeout (`dev/tools/archive.py:141`, `dev/tools/archive.py:215`).

**Blocking.** Apply the mode through the live temporary descriptor where available. Verify the temporary path names the created regular file before linking and verify the destination still names that complete file just before removing the source on both platforms. On failure remove only a temporary file that still matches the created identity. Keep the source when either identity check fails.

Restrict table replacement to an unfenced top-level table in the closeout context. Keep examples and review quotations unchanged. Append the closeout when no matching table exists, and refuse ambiguity. Cover the two faults in the focused fixture.

**Rules weakened or lost?** The corrections preserve explicit selection, existing eligibility and consent, and the surrounding record.

**Coverage.** Static read of source and destination checks, publication, export handling and recorded macOS cases. No probes, tests, file moves or live export read. Elapsed and tokens: unknown.

## Implementation closeout -- Codex -- 2026-11-26

The command accepts the exact named lifecycle sources and companions,
preserves their unrelated content, and records plan costs only from the
existing saved export. The ordinary review accepted. Commit `edd3df28`
closed both Security Review findings: it uses the existing Markdown
scanner to protect quoted prose and confirms the complete publication
before removing the source.

The four affected cases passed in 4.06 seconds with Python 3.13.13 on
macOS. Ten distinct targeted cases passed across the implementation and
review work. Native Windows and the full suite were outside this check.
No issue was assigned. One approved Meter refresh made the saved
project export available for this closeout.

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| implementation | gpt-6.2-sol | high | 118 | 9549979.2 | unknown |

Commits: 11 before the archive commit (changed the plan or name it).
