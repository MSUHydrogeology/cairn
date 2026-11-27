<!-- The plan template. Copy only the opening header and operative section
     headings (`Build summary` through `Verification`) below the rule into
     `dev/plans/<YYYY-MM-DD>-<slug>.md`, replace every prompt with your answer
     (or `N/A`), and re-read this file before writing or revising; its word
     budgets and copy rules change. -->

# Plan template

<!-- Promise owner: `templates/core/dev/plans/_template.md` owns the installed template's summary and record contract. -->

A non-trivial accepted standard/heavy proposal opens a plan. Light has no plan,
even for multi-area or wide work. The accepted proposal holds its own checks;
the arc owner joins related work at the selected integration point. The plan
says how the work happens and how you will know it worked; it does not
re-argue the decision.

Release-side content should cite deliberation by date and topic, not by a
`dev/` path; development guides may cite development records.

## Lifecycle

```
awaiting-plan-review -> revising-plan -> ready-to-implement
  -> implementing -> awaiting-code-review <-> revising-code
  -> ready-to-archive -> archived
```

Each status names **who holds it next**. Opening a plan archives its source
proposal in the same commit. Name the plan
`<YYYY-MM-DD>-<slug>.md`, using its opening date. Plans need no folder by
default; shared tests, scripts, and assets stay in their canonical homes.

**Reviews, responses and decisions append and are never edited. The four
operative cells — Scope, Sequence, Acceptance criteria, Verification — remain
editable throughout active work.**

**Revise operative text in place.** A proposal Response revises the proposal's
current text; reviews, earlier responses and decisions remain appended. A plan
response disposes of findings and points to corrected plan cells.
Substantive plan changes during implementation stop affected and dependent
work, return the plan to `revising-plan`, and use the amendment record below.
Wording or status edits that change no obligation need no amendment review;
missing design returns to the existing operative cells.

**Plan amendments.** Append a `## Plan change -- <author> -- <date>` entry
with `**Prior reviewed commit**`, `**Replacement commit**`, `**Affected cells
and dependencies**`, `**Change**`, `**Reason**`, and `**Required obligations**` (exact `Internal` and/or `Internal Security
Review` strings, joined with ` + `).
IDs are full 40- or 64-hex Git object IDs. The revision commit may use `this
commit` for Replacement commit while status is `revising-plan`; the next
plan-only metadata-fill commit replaces that marker with the revision SHA in
the same entry before review. This fill is not another revision. The first
Prior reviewed commit is the original full-review target; later ones name the
preceding amendment replacement, never a review or disposition commit. Affected
work stays stopped until the ID is bound, reviews and author disposition are
complete, and the plan returns to `ready-to-implement`.

List affected operative headings and dependent chunk IDs as a comma-separated
set without duplicates; each review repeats that exact set. Each required
obligation gets one `## Plan amendment review -- <reviewer> -- <date>` record
with the same prior/replacement pair and set, one `**Obligation**` (`Internal`
or `Internal Security Review`) and one `**Verdict**` (`ACCEPT` or `REVISE`).
The first prior ID must match the full ID in the original plan review;
subsequent entries link directly to the preceding replacement. Preserve the
original review and all prior amendment records. A short legacy `Reviewed
commit` remains valid for ordinary review, but cannot establish an amendment
baseline, so that chain stops rather than guessing.

Every attempt needs a complete, unambiguous set of reviews. A latest set with
REVISE selects only author revision while status is `revising-plan`. A
successor must name that rejected replacement as its prior, carry forward the
union of unresolved affected entries and required obligations, and add its own
changes. Its reviews are fresh; no earlier ACCEPT transfers. Missing, extra,
duplicate, conflicting, mismatched, narrowed or skipped records stop selection.
The latest revision is actionable only after every required review is ACCEPT
and its paired author Response records `**Disposition**: ready-to-implement`.
Security Review passes across all replacements count toward the existing cap;
a successor does not reset it. The advisory reader compares committed text and
record order without Git or SHA ownership proof; consistently forged IDs are
not detectable. Changed Verification or dependencies cannot inherit approval.

**Deviating from an accepted plan takes the Maintainer's word** — new scope, a
contract review never saw, an acceptance criterion you cannot meet, **or
accepted scope removed**. Removal counts in both directions: accepted scope is
a floor, and a reviewer cannot create authority to narrow by calling the
remainder out of scope.

A defect fix made under the defect-fix rule
(`AGENTS.md` > "Working tree and commits") is not new scope.

**The Waiting line.** When a plan's next move becomes the Maintainer's, write
one header line, `**Waiting on Maintainer**: <what>`, in the header block,
beside Status, and delete it when they answer. Use it for an actual decision or
permission question in opened work, an unexpected authority stop, a `defer`
batch, or a deviation request. Do not plan routine approval or passive calendar
waits as Maintainer-gated final chunks; queue those outcomes before opening
their work. Keep
`<what>` under 48 characters, the board's cell width; the detail stays in the
plan. The colon sits outside the bold, exactly as shown: with the colon
inside the bold the board does not read the line. `python dev/tools/board.py --maintainer` lists
every artifact that carries it.

## Review

**One stance at every stage.** A review is by a fresh reviewer who did not
write the work, on the work's side: it makes the work better by questioning
its foundations, and it answers in writing. No agent picks a kind of review.
A plan review is fresh-context and one round: the fold carries the plan to
`ready-to-implement`, and there is no second plan-review pass, except for scope the Maintainer adds (`dev/agent_collaboration.md` > "Review rules"). Plan review and
code review each ask three questions:

* **Plan review.** *Should this happen as framed?* The Decision settled the
  premise. Does the plan deliver it? *Best alternative:* a simpler path to the
  same outcomes. *What would show it wrong:* the result showing it cannot
  deliver.
* **Code review.** *Should this happen as framed?* Does it really do what it
  claims? Try to break it, in order to fix it. *Best alternative:* a simpler or
  safer build, if any. *What would show it wrong:* the input or case that breaks
  it, and what was tried; Answer 3 points to evidence briefly and names any
  remaining uncertainty.

For functional-prose changes, plan and code reviews also ask: **Does any rule
weaken or disappear?** This is a reading question, not a fourth Foundations
answer.

Each pass opens with a **Foundations** block of three lines, one answer per
question, each ending in the file, line, reasoning or direct check that backs it. Each
answer states its point in a sentence; it may also point to a finding. Question
3 names what would show it wrong even when there are no findings.
 "No defects found" is allowed only with the three answers
evidenced and the gaps named.

Code review's floor is not the implementing agent, and it never reopens the Decision.

For test additions or removals, the reviewer asks: **Are permanent tests
limited to external promises worth their runtime (the Pareto 80/20 rule), with
developmental and private-helper tests removed?** This is a coverage question,
not a fourth Foundations answer.

**More distance is the Maintainer's call, and only theirs.** See `dev/agent_collaboration.md` > "Review rules".

A plan whose surface calls for security treatment declares `Plan review:
required(Internal + Internal Security Review)`. Only an appended `## Plan review`
pass whose `**Obligation**` line matches clears it, never an ordinary Internal
pass. No tool reads that line: the next reviewer, the code reviewer and the
Maintainer check it.

**Write for the reader.** Follow Cairn Plain Language (the section of `dev/agent_collaboration.md`): conclusion first, and measured, assumed and expected claims kept apart.

**Rules that apply.** List the rule file paths from the `RULES.md` routing table that apply, never rule text, or write `bright lines only`. A rule that applies but is not listed is still followed; add it to the line. The line never narrows a review, a Security Review trigger or a protected-surface obligation. Reviewers compare it with Scope.

## Keep the plan short

A plan is one file by default: reviews, responses and records are appended to it. Keep what goes in it small. Create a separate artifact only when evidence genuinely needed for implementation or an existing required safety or security ceremony cannot reasonably fit in the concise record or its canonical home. Explain why and cite it in the plan. Do not create sidecars for reviewer convenience or to evade a length limit. Reviews accept concise summaries and may verify when necessary.

* **Count words, not lines — never unwrap lines to look short.** Target an
  opening plan body of **1,000 words (~6 KB)**, `## Acceptance criteria` of
  **150 words per chunk** (state what must hold when the chunk is done, not
  line-by-line code instructions), and each appended review pass or response to
  **300 words (~2 KB)**; these are targets, not trimming triggers. The opening
  budget binds the opening draft. After review, add only what accepted findings
  require, and name the finding for each addition in the response. Wrap prose
  normally; long unwrapped lines save zero
  tokens. When shortening, cut repeatable detail before explanation and shorten
  the Build summary last; a modest clarity-preserving overrun is preferable to
  obscure compression.
* **Never copy template boilerplate or later-stage sections.** Copy only the
  operative headings (`## Build summary` through `## Verification`), replace
  prompts and slot blocks with your plan's specifics (or a one-line `N/A`), and
  do not copy template instructions or the `## Implementation closeout`, `## Plan review`,
  and `## Code review` sections until those lifecycle steps occur.
* **Scripts and task briefs stay out.** A checker lives in a script or a test
  file, not in the plan. Put temporary briefs, drafts and script scratch output
  in the ignored dev/scratch/ folder; keep durable conclusions in existing
  records. Cite a committed task brief by path and commit.
  The plan carries the criterion and the result, not the code behind them.
* **A log entry is a pointer.** Commit bodies hold the facts. The entry names
  the commit and adds only a decision, a finding, or a departure from the
  criteria.
* **Cite evidence concisely.** Point to what was read or checked directly and state
  the result; do not copy probe inventories or mutation-by-mutation results
  into lifecycle records.
* **Read by section.** Give each pass, log or record its own `##` heading,
  titled by what it holds and when it was written. Readers list them with
  `grep -n '^## ' <plan>` and read only the sections the job needs.

## Forward-reference paths

A path that does not exist yet trips `claim_check`. Declare it instead — the
literal `Proposed paths:` line, no blank line before the first bullet, one
physical line per bullet. Drop a line once its path resolves.

**The summary.** Begin `Build summary` with one plain sentence on its own
line. Use the rest of the section for material details; the board displays
that first sentence.

---

# Plan: {{short title}}

**Source proposal**: {{dev/proposals/archive/...}}
**Status**: awaiting-plan-review
**Plan review**: {{required(Internal) | required(Internal + Internal Security Review)}}
**Opened**: {{YYYY-MM-DD}}
**Rules that apply**: {{rule file paths from the developer rule index | bright lines only}}
## Build summary

In a few ordinary-language sentences, state the accepted result and the
material outputs this plan will produce or change. Do not repeat the technical
inventory in Scope. This is a reading aid: if it conflicts with operative
Scope, correct the summary to match the accepted work.

## Source proposal

One paragraph: what the proposal decided. The plan executes it.

## Scope

What this plan does and, where it is not obvious, what it deliberately does
not. Name the surfaces it touches.

State the specific useful result and why it advances the accepted objective.




**Reuse.** What existing code does this reuse or generalize? Where did you
search for near-duplicates (query or path, and what it found)? "None" needs a
named search; for no code added, write `N/A: no code added`. A near-duplicate
does a job existing code already does under another name or with a small
change; intentional copies pinned as identical are not near-duplicates.

### Documentation / doctrine surface

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
plan's *Scope* must name the doctrine-surface touched (or an explicit
"no doctrine surface").
<!-- cairn:end documentation-tier-home -->

## Sequence



One row per chunk, at most five (plan review checks this; larger work becomes several plans): what it does, what gates it, roughly what it ships. Mark a
chunk MAINTAINER-GATED or MAINTAINER-ONLY only when an actual decision or
permission is load-bearing to carry out accepted work. Do not use a fence for a
routine approval or passive calendar wait.



A fence is for a Decision or permission needed to carry out accepted scope, not a routine human-run trust or release operation. A plan reaches
`ready-to-archive` after its agent-owned scope, required reviews, applicable
checks, findings and dispositions are complete. Track a human operation in a separate,
named standalone board wait with its owner, evidence and link to the
implementation; do not create a release plan. Keep its result unpassed until
its evidence exists. A reviewed baseline awaiting a specifically named human
operation remains unpassed; an unexplained integrity failure remains
implementation work.
Do not make a routine human-run trust or release operation a final plan chunk
or a condition of completion.
Missing checks, defects and functional or scientific evidence stay in the
implementation. Archive is not permission to activate or release; an issue
closes at its fixing commit, not at release. Where `dev/tools/intent.py` and
Meter are installed, declare each active step with `python dev/tools/intent.py stage --plan <plan> --step <step>`
from the agent executing it, using the [Meter instructions](../measurement/README.md) if the runtime does not supply its ID.

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | | | |

## Acceptance criteria

Make completion observable against the useful result in Scope. Per chunk, each
criterion is falsifiable; do not substitute a count of files or checkboxes for
evidence that the outcome works. A criterion you cannot imagine failing is not
one.



Add a test only for a behavior that no existing test covers, and then one. A fix
needs none if an existing test would have caught the fault. Separate temporary developmental checks
(deleted before archive) from permanent promise tests (often none when an
existing public promise check covers the branch); do not request a permanent
test only because the implementation changed.

A security-touching plan re-answers the five security-preflight
questions only where its chunking changes an answer — most often S2
(which existing negative control applies, or which new check demonstrates a
failing case) and S3 (which gate command fires the check).

**An independent scientific check is accepted scope.** If the proposal names
one, it becomes an acceptance criterion. A replacement qualifies only if it
fails under the error the original names. If nothing qualifies, dropping the
check is a scope reduction under *Scope delta* and needs the Maintainer's
quoted allowance. Saying that the result now rests on the implementation does
not settle it. When the check fails for real during implementation, one line
records whether anything else would have shown the error.




  <!-- cairn:slot acceptance-doc-tooling -->
  Cairn's doc surface is mostly hand-authored Markdown read on GitHub;
  the doc tooling is drift-prevention, not generation:
  - **Snippet-sync** — `python dev/tools/sync_doc_snippets.py` pulls
    fenced blocks from runnable example sources into docs; update the
    source, then run the sync (never hand-edit a synced block).
  - **Prose-integrity gate** — `python tests/check_cairn.py` resolves
    every internal Markdown link / anchor and every claim-path; it is
    the doc smoke for any Markdown change.
  - **Link check** — `python dev/tools/link_check.py` for the broader
    cross-reference sweep.
  There is no schema-render generator; a plan that introduces one names
  its source + render command here.
  <!-- cairn:end acceptance-doc-tooling -->

## Scope delta

**Accepted scope is a floor.** The baseline is the scope as accepted by the
proposal, and dropping an outcome it committed to is a deviation exactly as
adding one is. Sequencing is free — moving work between chunks of a live plan
owes nothing — but delivering less does not. Work handed to a plan that is not
open yet is a `defer`, with a board row listing the items. When the accepted
text assigns that work to the later plan, the `defer` line quotes that
assigning sentence and the Decision, which is the authorization; a plan that
simply fell short has no assignment to quote, and its remainder goes to the
Maintainer.



If scope is reduced, declare it here — one grouped record, not a set of roadmap
rows, and each entry blocks archive until dispositioned:

**Scope delta**: preserved | degraded | lost

One line per removed unit, each carrying its own
`**disposition**: <accept | guard | wontfix | defer>` — a group-level home is a
location, not a decision. Say what was dropped, why specifying was rejected in
favour of cutting, and quote the Maintainer's allowance. Declining a proposed *expansion* is not a
reduction — it was never in the baseline. A chunk's own fence bounds this pass,
not the accepted proposal.

## Verification

For each plan, name changed caller-visible promises, public entry points and
outputs. Update each changed promise in the source that owns it, including
Markdown. When an owner moves, carry its declarations with it and update
affected `Guards:` references. The rule on tests is in
`dev/agent_collaboration.md` > "Verification".
Permanent tests guard external promises; temporary development probes leave
before archive. Forward behavior needs a direct check before completion: something that would
fail if it were wrong was read, run or checked; a run is one kind and is not required.
Forward structure can be checked on committed structure. Missing or failed required evidence keeps work open.
Preserve required security checks and reviews, scientific independent error and
positive controls, and release operations.



<!-- cairn:slot verification-commands -->
Run applicable standing prose gates for prose. Keep canonical runtimes and standing project checks in their
existing homes.


<!-- cairn:end verification-commands -->

Code review remains an independent required review. Reviewers may use committed
code and existing evidence when adequate, reserving a fresh probe for a specific
uncertainty. Tree certification and trust ceremonies retain their existing
authorized triggers and required checks.

<!-- Later-stage sections — do NOT copy into a new plan; append each
     section only when that lifecycle step occurs. -->

## Implementation closeout -- <agent> -- <YYYY-MM-DD>

*Appended at archive-preparation (`docs/methodology/lifecycle.md` > "Archive
precondition" and `docs/methodology/plans.md` > "Lasting-truth migration
doctrine").* Say in a few lines whether each acceptance criterion held. Say in one line what was not checked; tests that were not run need no list and no home, and wait for certification.
Give every leftover one of four outcomes: fix it; reject it with a one-line reason;
put a short, pickable follow-up on `dev/PLANNING.md` in one or two lines; or
file an issue when it needs more detail.
Write each item of work remaining as its own `Remaining: <what>`, ending `Home: <roadmap row, issue, proposal or the Maintainer's quoted word>`. An empty Home means the plan is not ready to archive. A deferral of accepted scope or of a required check has the Maintainer's quoted word as its Home; a Home an agent creates alone (an issue or a roadmap row) covers only a follow-up that defers neither. Record lessons in `dev/reflections/`; a sub-agent hands each to the
coordinating session, whose handoff summary turns it into a rule or board line
or prunes it. Use `Remaining: ... Home: <short board row or issue>` for an
ordinary queued follow-up. Record a `Dispositions: ...` line for each formal
disposition or deferral:
`accept` (fixed in scope), `guard (<path>::<node>)` (the executing check that
keeps a fixed follow-up durable; never a comment),
`wontfix` (rejected with a one-line reason; ineligible if it
reaches an adopter, blocks a release, needs a Decision, or was named by a
closed artifact's disposition block without Maintainer approval), or `defer`
(deposited on `dev/PLANNING.md`, in an issue, or in an open plan, with the Maintainer's
verbatim authorization and reason: needs a decision, belongs to in-motion
work, or exceeds the cost bar). Present `defer` requests as one batch and set
`**Waiting on Maintainer**: <what>` in the header until answered; an archiving
plan carries no Waiting line and leaves no item homed only in an archived
file. For an issue completed by this plan, record the fixing commit and the
evidence that it was closed. If an issue remains open because an external
service or authority must act, name that owner and the wait. Drain never
performs remote writes; use the already authorized issue-closure route outside
drain when available.

**Plan costs.** At archive preparation, if Meter is installed and collection
is enabled, run `python dev/tools/meter.py refresh --report --json` once from
the configured checkout for the whole batch. Reuse a successful report that
already covers the work. If the execution environment needs permission to
write Meter's private ledger or configured exports, use its usual approval
for this specific refresh. Fill the table using the matching plan and step rows
in the sanitized report. Keep only the table fields, with no times of day or
run IDs. Record `unknown` for unavailable figures, give the reason briefly,
and continue archiving.

In Cairn's own checkout, run `python dev/tools/archive.py <files>` with the
exact documents and any companion files you want to move. It fills plan cost
tables from the saved report and prints the new paths for your link and board
updates. Use the usual scoped archive commit.

| Step | Model | Tier | Replies | Weighted | Wait |
|---|---|---|---|---|---|
| C1 | unknown | unknown | unknown | unknown | unknown |

## Plan review -- <reviewer> -- <YYYY-MM-DD>

Target 300 words for this pass, preserving its verdict, findings and coverage gap.
Explain any over-target pass in its coverage line.
Record elapsed time and reported or defensibly estimated token use; write
`unknown` when unavailable.

Open every pass with its basis, so a later reader knows what was actually read:

```
Reviewed commit: <full commit id>
```

**Obligation**: <the one clause this pass clears>
**Tier**: <Internal | Internal Security Review>
**Findings**: <raised | none>

*On a read the Maintainer called, replace the Tier line with these two, with the Maintainer's
words beneath them, verbatim and apart:*

**Tier**: External
**Called by**: Maintainer -- Decision at <commit>

**Foundations** (the plan row; one line per answer, each ending in the file,
line, reasoning or direct check that backs it):

1. **Should this happen as framed?** <the Decision settled the premise; does the plan deliver it> -- <evidence>
2. **Best alternative.** <a simpler path to the same outcomes> -- <evidence>
3. **What would show it wrong.** <the result showing it cannot deliver> -- <evidence>

When the plan changes functional prose, also answer the reading question:
**Does any rule weaken or disappear?**

An H3 inside another pass does not count as a pass of its own — a heading at
the left margin is what the checker reads.

## Code review -- <reviewer> -- <YYYY-MM-DD>

Target 300 words for this pass, preserving its verdict, findings and coverage gap.
Explain any over-target pass in its coverage line.
Record elapsed time and reported or defensibly estimated token use; write
`unknown` when unavailable. Report what was read and checked directly and any
unresolved or unmeasured cases concisely.

Code review's floor is not the implementing agent; a fresh session clears it. It
never reopens the Decision. Self-committed by its author; blocking findings move
the plan to `revising-code`, and the implementer's answer carries it to
`ready-to-archive`. Code review is one round after the plan's last chunk (a plan
may name one earlier review point for a high-risk chunk that later chunks build
on). A blocking finding closes with exact words or code, or a failing test only when words cannot show the fault
(`dev/agent_collaboration.md` > "Review rules"); no second pass re-reads a fix.
Same basis block, with the range made explicit:

```
Reviewed commit: <full commit id>
```

**Foundations** (the code row; one line per answer, each ending in the file,
line, reasoning or direct check that backs it):

1. **Should this happen as framed?** <does it really do what it claims; try to break it, in order to fix it> -- <evidence>
2. **Best alternative.** <a simpler or safer build, if any> -- <evidence>
3. **What would show it wrong.** <the input or case that breaks it, and what was tried> -- see the review evidence (`dev/agent_collaboration.md` > "The review sweep")

When the reviewed change edits functional prose, also answer the reading
question: **Does any rule weaken or disappear?**

For test changes or removals, also answer: **Does every removed caller-visible
fault remain caught by a retained promise check through its public entry
point?**

**Waiting-line check.** `git log -p` on the plan must show a Waiting line for
each fenced chunk whose fence became the next move inside the reviewed range,
and for each deviation request made in it. A fence the range did not reach is
not checked, and one whose wait is declared on a marked board row is checked
there. A missing line is a finding, recorded in
`dev/measurement/maintainer-view-misses.md`.
