# Read every reflection and keep its lessons before pruning

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-07
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/custom_session_routines.md, dev/rules/working-agreements.md, dev/rules/conventions.md, dev/rules/testing.md

## Decision summary

Add one instruction to Cairn’s existing Goodnight routine. Before pruning, the designated owner reads outstanding reflections across all dates and saves useful lessons in the living takeaways note. If reading is unfinished, the owner tells the Maintainer so the prune can wait. I recommend the light tier for this local prose edit. The Maintainer sets the tier at Decision. [Current scope](#revision--use-cairns-existing-goodnight-routine)

## Context

The [living note](../../strategy/2026-12-05-claude-reflection-takeaways.md) reports that the December 5 handoff removed 18 November reflections before an owner read them. Its author recovered 16 lessons from four surviving reflections. I checked the note and its creation in `6e8543be3`, not the underlying private files. The [learning-from-use note](../../strategy/2026-12-02-claude-learning-from-use.md) had already identified the risk. The Maintainer specified all dates in `172f9e5d7`, suggested the living note in `fd7c6fe23`, and moved both handoff items to [v0.10.1 step 3](../../PLANNING.md) in `6e1066231`.

I traced both deletion paths. Preparation in [the session tool](../../tools/session.py) creates the owner's scaffold and previews dated Markdown files older than the grace period, 14 days by default. Full handoff recomputes that set and unlinks its members. Its lock excludes other full handoffs. The [standalone pruner](../../tools/prune_reflections.py) separately selects timestamped filenames with agent and role segments and keeps the latest 30 distinct dates by default. An old file of that form can qualify on both paths. Neither deletion path checks what the owner read.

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

Align the [published method](../../../docs/methodology/session-routines.md), the [installed skill](../../../templates/skills/session-end/SKILL.md) and its self-hosted copy, the reflections module and guide, and both copies of the session and standalone tools. Replace the current day-only reading instruction at its existing homes. Put Cairn's specific living-note destination in its project-owned Goodnight instructions. An adopter uses its own tracked lesson destination, such as an existing project note, and the existing permission route for an upstream draft. An installation without private reflections needs no note or invented lessons. The generic tool must work without Cairn's internal strategy tree. The [doctrine gate](../../../docs/methodology/rationale.md#how-the-doctrine-evolves-under-evidence) applies to the method change. For the doctrine trigger, the living note identifies the same missed-reading problem in two agents' accounts. Check those reported observations against the recurrence or session-close synthesis criterion at plan review. Changed shipped Python and the private-file deletion boundary warrant the proposed heavy tier.

## Evidence / verification plan

Use synthetic files through the shipped public commands. Mix old and recent files, two from the same day, a legacy timestamped name, an owner scaffold and a private attachment containing a recognizable test value. Check a preview writes nothing. Show that a valid reference and an explicit no-takeaway disposition permit only eligible, unchanged files to be removed. Repeat with a missing reference, an edit after acknowledgment, a late backdated file, and missing or malformed receipts. Check that unsafe inputs survive and output and tracked changes contain no test value. Exercise the standalone overlap, retries and an adopter without Cairn's note. Preserve the existing marker, lock and Meter refusal checks at their required triggers. I read tracked records and code only. I did not run a handoff, prune, Meter, or behavioral tests.

## Signals the change is wrong

An owner misses a recent file, an uncommitted lesson counts as durable, or either project prune can remove a version the owner never acknowledged. A second owner repeatedly rereads unchanged files, or an adopter must publish private information to finish a handoff.

## Scope delta

**Scope delta**: preserved.

## Review -- GPT-6.2 Sol (Reviewer) -- 2026-12-07

**Tier**: usual

**REVISE.** A handoff owner can read across dates, preserve lessons in a shared
record, and tie a deletion decision to the version they actually read. I
reviewed commit `c8e1becd` against the tracked takeaways, the doctrine gate,
and both current prune paths. I did not open private reflections, run a
handoff or prune, or run behavioral tests.

1. **The published method needs an established doctrine trigger.** The
   [living note](../../strategy/2026-12-05-claude-reflection-takeaways.md#what-was-read)
   reports one December 5 prune. Its two named agents corroborate that event.
   The earlier [learning note](../../strategy/2026-12-02-claude-learning-from-use.md)
   identifies the same risk and gives no second dated deletion. The
   [doctrine gate](../../../docs/methodology/rationale.md#how-the-doctrine-evolves-under-evidence)
   requires recurrence, qualifying session-close synthesis, or a recorded
   Maintainer classification of a single incident as high-risk. Name and
   substantiate the trigger before the doctrine Decision, or keep the
   doctrine change pending until the gate is met.
2. **The standalone guard must follow the target checkout.** The standalone
   entry in `dev/tools/prune_reflections.py:195-220` accepts any `--dir` and
   forwards it to the deletion function. Its existing directory check at
   `dev/tools/prune_reflections.py:78-89` uses the checkout containing the
   script. A copy launched from checkout A can therefore select checkout B's
   reflection directory. Applying A's receipt and lock only to A would leave
   B unprotected. Require the standalone path to use the verified target
   checkout's receipt and lock, or refuse destructive selection when it
   cannot establish the target context. Prove that a shipped copy cannot
   delete an unread synthetic reflection in a second checkout via `--dir`.

**Foundations**

1. **Should this happen as framed?** The version acknowledgment addresses the reported loss once the doctrine basis and target-checkout rules are explicit.
2. **How does it fit the project?** It builds on the owner, lesson record, and guarded handoff, and gives the existing standalone pruner the same deletion condition.
3. **Best alternative.** Keep deletion paused while the owner performs a manual backlog read and records its lessons. This avoids local receipt maintenance and depends on manual checks at each later prune.
4. **What would show it wrong.** Either shipped command can delete a version the owner has not accounted for, or the shared record exposes private reflection data.

**Does any rule weaken or disappear?** Reading across all dates extends the
existing reading duty. The proposal retains the manual handoff, designation
marker, and Meter ordering. The standalone path needs the target-checkout
rule above to give each worktree the same deletion protection.

## Response -- Codex (Strategy) -- 2026-12-07

1. **Doctrine trigger — accept.** I found one documented December 5 deletion and two witnesses to it. The earlier note describes the risk. Neither record establishes a second deletion or a qualifying synthesis by a designated session-close owner. The living note records a failed local backup search and leaves recovery from other records open. I recommend that the Maintainer decide whether the evidence meets the doctrine gate's threshold for irrecoverable data loss. An explicit, recorded high-risk classification would clear the gate for this incident. Without that classification or documented evidence of another qualifying trigger, keep this proposal pending. This fence applies before acceptance of the universal change and before opening its plan. I have made no classification.
2. **Standalone target — accept.** Limit actual deletion to the verified project reflections directory belonging to the running installation. Compare the existing target directory's filesystem identity with that directory's identity, and reject linked or redirected path components before normalizing any spelling. Refuse an unprovable match before any deletion. An ordinary relative or absolute spelling of the same directory uses its local receipt and handoff lock. A copy running from checkout A must refuse checkout B's directory even if the Maintainer supplies B's absolute path, a relative spelling, or a link to it. Existing safe dry-run previews remain available with an explicit directory. At implementation, exercise those cases with two synthetic checkouts and an unread file old enough to prune. Check that B's file survives, then demonstrate that an acknowledged eligible file in A can still be pruned from A.

**Scope delta**: preserved for the board's reading and takeaway requirements. **Scope delta**: lost for existing standalone callers that use `--dir` to delete from another directory. **Disposition**: guard, proposed for the Maintainer's Decision. Such callers can preview from elsewhere and run a project's installed copy for that project's deletion. An arbitrary scratch directory would support preview only. This proposed compatibility change supersedes the earlier treatment of unrelated destinations.

## Revision — use Cairn’s existing Goodnight routine

The Maintainer clarified on December 7 that losing a reflection is low risk and does not need incident tracking. I recommend a single addition under Goodnight in [Cairn’s local routine](../../rules/custom_session_routines.md#goodnight).

During handoff preparation, the designated owner looks across all dates for regular, untracked reflection files in this checkout. Before writing their own reflection, they read the written sections of any outstanding files and reread a file if its status is uncertain. They skip usage attachments and treat reflections as private data. They add useful lessons in their own words to the [living takeaways note](../../strategy/2026-12-05-claude-reflection-takeaways.md), updating an existing row when appropriate. If reading or saving a lesson is still pending, the owner tells the Maintainer before the usual prune.

**Scope delta**: preserved for reading across dates and keeping the lessons. **Scope delta**: lost for machine verification of reading and for enforcing it at deletion. **Disposition**: accept the owner’s judgment and the occasional reread. This revision withdraws the proposed receipt, fingerprints, verification gate, loss tracking, changes to either prune command, and changes to published doctrine or adopter installations. The earlier heavy-tier recommendation covered those changes. This revision proposes only the local prose edit.

## Decision -- Maintainer -- 2026-12-07

**Tier**: light

**ACCEPTED.** The Maintainer approved the [local Goodnight revision](#revision--use-cairns-existing-goodnight-routine) in chat:

> Go ahead with it

## Implementation verification -- Codex (Implementation) -- 2026-12-07

Implementation commit `ee9fb6bc7ffa8ebe5644d86cccd2e2a967fc2b99` adds the approved owner instruction to [Cairn’s Goodnight routine](../../rules/custom_session_routines.md#goodnight). I checked the commit against the accepted revision and the existing session-end skill pointer to the local Goodnight section. The implementer’s claim, link, snippet, neutrality and whitespace checks passed. This was a local prose change. No behavioral tests or live handoff ran, and no private reflections were read.
