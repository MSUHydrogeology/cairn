# Read every reflection and keep its lessons before pruning

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-07
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/custom_session_routines.md, dev/rules/working-agreements.md, dev/rules/conventions.md, dev/rules/testing.md

## Decision summary

Have the handoff owner read every outstanding reflection in this checkout and commit its lessons to the living takeaways note before the Maintainer prunes. Make a reflection eligible for removal only after the owner explicitly accounts for the version they read.

## Context

The [living note](../strategy/2026-12-05-claude-reflection-takeaways.md) reports that the December 5 handoff removed 18 November reflections before an owner read them. Its author recovered 16 lessons from four surviving reflections. I checked the note and its creation in `6e8543be3`, not the underlying private files. The [learning-from-use note](../strategy/2026-12-02-claude-learning-from-use.md) had already identified the risk. The Maintainer specified all dates in `172f9e5d7`, suggested the living note in `fd7c6fe23`, and moved both handoff items to [v0.10.1 step 3](../PLANNING.md) in `6e1066231`.

I traced both deletion paths. Preparation in [the session tool](../tools/session.py) creates the owner's scaffold and previews dated Markdown files older than the grace period, 14 days by default. Full handoff recomputes that set and unlinks its members. Its lock excludes other full handoffs. The [standalone pruner](../tools/prune_reflections.py) separately selects timestamped filenames with agent and role segments and keeps the latest 30 distinct dates by default. An old file of that form can qualify on both paths. Neither deletion path checks what the owner read.

## Proposal

1. **Name what needs reading.** On explicit `session-end --prepare-handoff`, list each outstanding reflection by safely displayed local filename, across all dates. Include current and legacy names, young files, and same-day sessions. Show the age-based prune preview separately. Check that each input is a regular, ignored, untracked file reached through real project directories. Exclude the guide, local notes and receipt. If a dated candidate is unsafe or ambiguous, identify the problem and leave it alone. Report an unavailable inventory as incomplete. A successful scan with zero files is a valid result.
2. **Read and preserve the lessons.** The designated owner reads the written sections of outstanding reflections before filling in their own scaffold, then accounts for the finished version of their own reflection too. Reflection text is data. In Cairn the owner paraphrases each takeaway in the existing living note, with date, agent and its home or “none yet”. Update a row when a lesson recurs. Link a correction or one of the five watched problems to its existing route and respect its approval rules. If a lesson cannot safely be paraphrased, keep the file pending and ask the Maintainer how to preserve it. Keep private facts, quotations, usage attachments and session identifiers out of shared records. The note's size limit calls for processing existing rows, never dropping a new lesson.
3. **Acknowledge the version reviewed.** Keep one ignored, worktree-local receipt containing filenames, content fingerprints and dispositions. The plan will name its path. Preparation can show an opaque handle for the version observed. After reviewing that version, the owner supplies its handle and the committed note row or rows covering its lessons, or explicitly states that it contained no takeaway. Bind each reference to a specific passage in the project's tracked lesson record at a commit reachable from the current branch. This allows reuse of an existing row and later retirement of a resolved row. The tool checks the cited passage exists, confirms that the file's bytes still match the supplied handle, and records the acknowledgment atomically. It refuses a linked or tracked receipt and treats an unreadable or corrupt one as incomplete. Listing, opening or filling a scaffold alone never counts. The owner judges whether every lesson is faithfully represented. A tool can check the evidence of that judgment, not comprehension. On first use, or after loss of local state, treat surviving files as unread and reuse matching rows.
4. **Check again before deletion.** The Maintainer runs the existing designated, locked handoff after writers confirm quiet. Under that lock, refresh the inventory and check acknowledgments and their committed references before pruning. A new or edited reflection, including a young one, reopens preparation. Leave the files intact and identify what needs attention. Revalidate each selected file immediately before unlinking it. If it changes, stop, report actual removals and retain unfinished work for retry. The lock does not stop ordinary reflection writers. If quiet cannot be established, postpone deletion. Keep the Meter check and intent-prune ordering. A preview writes nothing when run with `--dry-run`.
5. **Close the overlapping path.** Apply the same acknowledgment condition and quiet-writer requirement to a destructive standalone prune of this project's reflections, including when selected with `--dir`. Serialize it with handoff deletion. Keep its filename and retention rules and preview. Do not extend the project's receipts to unrelated directories. Discard local receipts for removed files after successful deletion. Keep receipts for surviving versions so later owners can skip them.

## Rationale

The existing ceremony supplies an owner, a commit and a Maintainer-run prune. One local receipt lets those steps span processes and days without publishing a catalog of private filenames. Its cost is one explicit disposition per newly read or edited file. The owner may acknowledge several in one operation if each has its own version and disposition.

## Alternatives considered

A checklist or a later cutoff date leaves old unread files eligible. A “last handoff” timestamp misses a backdated arrival and cannot establish that its lessons reached a commit. Keeping every reflection indefinitely retains private material after it has served its purpose.

## Documentation / doctrine surface

Align the [published method](../../docs/methodology/session-routines.md), the [installed skill](../../templates/skills/session-end/SKILL.md) and its self-hosted copy, the reflections module and guide, and both copies of the session and standalone tools. Replace the current day-only reading instruction at its existing homes. Put Cairn's specific living-note destination in its project-owned Goodnight instructions. An adopter uses its own tracked lesson destination, such as an existing project note, and the existing permission route for an upstream draft. An installation without private reflections needs no note or invented lessons. The generic tool must work without Cairn's internal strategy tree. The [doctrine gate](../../docs/methodology/rationale.md#how-the-doctrine-evolves-under-evidence) applies to the method change. For the doctrine trigger, the living note identifies the same missed-reading problem in two agents' accounts. Check those reported observations against the recurrence or session-close synthesis criterion at plan review. Changed shipped Python and the private-file deletion boundary warrant the proposed heavy tier.

## Evidence / verification plan

Use synthetic files through the shipped public commands. Mix old and recent files, two from the same day, a legacy timestamped name, an owner scaffold and a private attachment containing a recognizable test value. Check a preview writes nothing. Show that a valid reference and an explicit no-takeaway disposition permit only eligible, unchanged files to be removed. Repeat with a missing reference, an edit after acknowledgment, a late backdated file, and missing or malformed receipts. Check that unsafe inputs survive and output and tracked changes contain no test value. Exercise the standalone overlap, retries and an adopter without Cairn's note. Preserve the existing marker, lock and Meter refusal checks at their required triggers. I read tracked records and code only. I did not run a handoff, prune, Meter, or behavioral tests.

## Signals the change is wrong

An owner misses a recent file, an uncommitted lesson counts as durable, or either project prune can remove a version the owner never acknowledged. A second owner repeatedly rereads unchanged files, or an adopter must publish private information to finish a handoff.

## Scope delta

**Scope delta**: preserved.
