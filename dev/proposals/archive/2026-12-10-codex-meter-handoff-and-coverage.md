# Print the daily Meter report at handoff and count verified subagents

**Author**: Codex (Strategy)
**Status**: accepted
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-10
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [custom session routines](../../rules/custom_session_routines.md), [testing](../../rules/testing.md)

## Decision summary

The Maintainer accepted the proposal at heavy tier and put implementation on hold. On 2026-12-11 the Maintainer lifted the hold: "Remove the 'implementation is on hold' note in PLANNING." Its plan is [2026-12-11-meter-handoff-and-coverage.md](../../plans/2026-12-11-meter-handoff-and-coverage.md).

Show the day's usage and coverage at handoff, and count verified subagent replies consistently even when the Meter reads them later than the parent. Keep the current consent, output limits and rules for pruning. The changes affect installed Python and how it accepts evidence from private logs.

## Context

I measured a successful `meter.py refresh --report` on Cairn on December 10. The report had 21,570 bytes and 261 lines. The two daily tables ended before line 13. Coverage was on line 260. The [handoff](../../tools/_session/handoff.py) discards the entire report above 16,384 bytes. Even a shorter report loses everything after line 60. That explains how a successful refresh can leave the person with only a warning. I did not rerun the destructive handoff.

We also measured a separate counting error with two synthetic replies, one from a parent and one from its subagent. The parent declared a plan step before launch. We used the existing Codex example in [the Meter tests](../../../tests/test_meter.py) and added a parent reply in a disposable probe with Python 3.13.

| How the Meter read the replies | Day | Session | Plan | Outside plans |
|---|---:|---:|---:|---:|
| Together | 2 | 1 | 2 | 0 |
| Parent first, child on the next refresh | 2 | 1 | 1 | 1 |
| Child first, parent on the next refresh | 2 | 1 | 1 | 1 |
| Expected in each case | 2 | 2 | 2 | 0 |

This measures attribution. It cannot tell us how many real replies went unrecorded. Work outside a plan is legitimate.

## Proposal

**First, make the handoff readable.** Keep the locked pre-prune refresh and its exact receipt check unchanged. Only that result can let pruning proceed. Keep the separate display process. Give it a short, read-only Meter command that uses the saved project aggregate through [the existing cost reader](../../tools/_meter/scan.py) with refresh off. Check current consent and the approved checkout and remote before display. Label the source as the saved ledger. Never run a second collection for display or use an old project export.

Reuse [the report builder](../../tools/_meter/report.py). Print the latest recorded UTC date, reply and weighted token totals, overall coverage and any incomplete status first. Follow with the tool, model and tier table and the plan table, including outside plans. Keep unknown prices visible. Reserve space for a count of omitted rows and a pointer to the full report if the day itself is large. Bound the output at its source by encoded bytes, lines and line length. Keep the handoff's independent limits and display encoding. Preserve the full report command.

For disabled collection, a partial refresh, an unapproved checkout or an unreadable ledger, say what is known using only approved reasons. Never present stale figures as current, print child diagnostics or interpret absence as zero. A display failure has no say in cleanup.

**Second, count a verified child wherever its parent qualifies.** The [session calculation](../../tools/_meter/ledger.py) compares the child's own identity to the parent's session key. Use the verified parent link and the parent's matching scoped identity instead. Count each reply once. Keep genuinely unnamed replies separate.

The [reader](../../tools/_meter/readers.py) already matches a launch to the child's own evidence when both arrive together. Make the same evidence sufficient across refreshes in either order, including further replies from that child. Reuse retained evidence or replay bounded metadata under the existing consent and read limits. Never count replayed usage twice. Require agreement on source, project, provider, parent, child and launch time. Ambiguous, conflicting or missing evidence earns no parent credit. Preserve the [stage rules](../../tools/_meter/stages.py), including a child's own step, a closed stage and a parent changing steps. Keep folded historical totals unchanged.

## Rationale

The person needs the day's figures even as the project accumulates years of plans. A parent and child doing the same work should receive the same credit regardless of when the person checks. Neither improvement requires reading another project or guessing who owned a reply.

## Alternatives considered

Raising the limit postpones the failure. Cutting the first 60 lines loses coverage. Replaying all logs on every refresh adds work and still cannot establish missing evidence. Assigning every untied reply to the active plan would charge unrelated work to it.

## Documentation / doctrine surface

Update the shipped and local Meter and handoff copies together, the install record, [measurement guidance](../../measurement/README.md) and changelog. Keep the current goodnight report and consent rules. No doctrine change. This work adds no automatic worktree consent, stage expiry or claim cleanup.

## Evidence / verification plan

Use the existing Meter and session tests and disposable probes. Show that a long history still prints the day and coverage through the handoff display, and that an oversized day says what was omitted. Check that an invalid receipt still stops both prunes in a disposable checkout. Repeat the table above and check a conflicting link stays unassigned. Check shipped copies match. No live prune, private log fixture or new permanent test is proposed.

## Signals the change is wrong

History can still hide coverage, the display can authorize cleanup, or refresh order changes the totals. A child credited to the wrong project or plan is worse than an unassigned reply.

## Scope delta

**Scope delta**: preserved. This is the opening proposal.

## Review -- Codex (Reviewer, GPT-6.1 Terra) -- 2026-12-10

**Tier**: usual

The proposal would keep the handoff's cleanup authority with its existing receipt while making the day's usage visible and making verified child attribution independent of refresh order. I found no blocking issue in the proposed direction.

I read the proposal at `18e9e32f5`, the handoff receipt and display path, the saved-ledger cost reader, the session calculation, the delegation reader, and the applicable project rules. The existing handoff warns on a partial receipt before the separate display; the saved-ledger reader labels its source and reports unknown coverage. The implementation still needs to preserve those distinctions and prove the proposed ordering and conflict cases. I did not run Meter, a handoff, or the proposed implementation probes; no implementation exists to test. I ran the proposal claim check with Cairn Python 3.13 and it passed.

**Foundations**:

1. **Should this happen as framed?** Yes: the display limit can hide coverage, and attribution should not depend on refresh order when the same evidence is available.
2. **How does it fit the project?** It builds on the existing report builder, saved-ledger reader, delegation evidence and handoff receipt. The heavy tier retains plan-stage Security Review for the changed evidence boundary.
3. **Best alternative.** Keep the current behavior: it avoids new code but leaves long reports unreadable and verified child work misattributed. Raising the output limit alone only postpones the display problem.
4. **What would show it wrong.** A display influencing pruning, stale figures presented as current, replay counting a reply twice, or a child credited to the wrong project or plan would defeat the proposal.

**Rule impact.** I found no proposed weakening or removal of a functional rule. The implementation must reconcile its saved-ledger display with the existing goodnight reporting instructions and preserve consent and receipt checks.

## Response -- Codex -- 2026-12-10

I accept the review. The goodnight reflection still uses its own fresh report. The full handoff reads the saved ledger only after the separate locked refresh. It keeps any partial warning visible and checks the approved project's saved remote against current consent before showing totals. It opens no new Git or provider source for display. I will correct the [measurement guide](../../measurement/README.md) where it says every partial result stops pruning. The code already allows three named partial results. This corrects the description and leaves the check unchanged.

For subagents, the plan must show that one verified pair gives the same session and plan counts in all three orders above, that a later child reply counts once, and that conflicting evidence earns no parent credit. No review finding remains open.

## Decision -- Maintainer -- 2026-12-10

**Tier**: heavy

**ACCEPTED.** The Maintainer wrote in chat

> accept it, but don't implement.
