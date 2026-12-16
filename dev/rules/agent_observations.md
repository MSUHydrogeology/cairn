# Agent observations

<!-- promises: Holds what agents observed in sessions, summarized by the handoff owner, as evidence for a rule or a fix. States that its entries are not rules. -->

Observations agents made during sessions, summarized from their private reflections by the handoff owner as the [session-end skill](../../.agents/skills/session-end/SKILL.md) says. They are evidence for a rule or a fix someone may propose. They are not rules: do not act on an entry as if it were one.

Keep the file short. Write one short entry per problem: the observation in a sentence or two, then its evidence in brief. A recurrence adds a date to the same entry. An entry leaves when a rule, plan or issue takes it up, and the [Consumer](../modules/consumer.md) lists stale entries for removal at each pass. Keep reflection text, private details and usage records out.

## What was read

Written sections only, never usage records.

- 2026-12-05: Claude `0ae5e069` (2026-12-02 and 2026-12-05), Codex `584e57f8`, Antigravity `ae9feaaf`.
- 2026-12-07: Claude `0ae5e069`, Codex `4eae75e9`.
- 2026-12-09: the 43 notes in Claude's private memory for this project, not reflections. No other agent's memory was read.
- 2026-12-10. Read ten reflections dated December 2, 5, 7, 9 and 10 across the linked checkouts, including the earlier release handoff and both December 9 sessions.
- 2026-12-16. Checked 14 dated reflections across two checkouts. Thirteen had written sections and one was an empty scaffold. Skipped usage attachments.
- Never read: 18 reflections dated 2026-11-09 to 2026-11-19. The handoff prune removed them on 2026-12-05 before an owner read them.

A commit or file named as evidence was checked to exist. Whether a tool now behaves as an entry asks was not checked.

## Observations

### Tools

- **The claim check flags paths it should accept.** It flags a path in another project or an adopter's tree, a path that exists only on another branch, and a citation with two line ranges. Agents work around it with an allow entry, a plain-text citation or vaguer wording. Evidence: 2026-12-05 and 2026-12-07 (Claude `0ae5e069`, Antigravity `ae9feaaf`); nine files needed cleanup for the two-range case.
- **Claims can mislead concurrent workers.** Sessions can share a claim identity, and the same path on different branches can trigger an overlap. An ordinary reviewer claim still appeared on December 16 after the Code Map plan was archived on December 13 in `5eb3a9922`. Earlier reports came on December 5, 7, 9, 10, and 15, 2026.
- **Checking several documents takes a loop.** The claims command takes one file while the link and snippet commands accept a list. Observed December 15 and 16, 2026, in [the claims command](../tools/_prose/claims.py).
- **The daily usage tables can be missing at handoff.** One session received no report on December 15. On December 16 a source exceeded a [Meter read limit](../measurement/README.md). The receipt did not say which limit applied.
- **The archive tool accepts only settled or promoted strategy notes.** Folding one draft note into another and archiving it took three commits. Evidence: seen by 2026-12-05.
- **On a Mac, a temporary checkout under `/tmp` gives a path warning** until commands run from `/private/tmp`. Evidence: seen by 2026-12-05.

### Releases

- **Release and development branches can drift apart unnoticed.** Two late commits missed a release on December 5. On December 16, 2026, the next branch had the new DOI at `0b9809cb6` but still described v0.11 as current. The updated board was on `master` at `58728becb`.
- **A quiet release check is hard to distinguish from a stalled one.** Earlier runs waited for the graph writer. On Windows the v0.11.0 release check and spot check each used several minutes of CPU before printing progress. Observed December 5 and 10, 2026, during the cuts of v0.10.0 and `ec567b59e`.

### Judgment

- **Agents extend a Maintainer instruction further than it was given.** When the Maintainer changes one property, ask before applying the change to a second. A "let's do X" about the work at hand applies to that moment; change a rule only when the Maintainer says to change the rule. Evidence: seen by 2026-12-05; Maintainer, 2026-12-07.
- **A handoff can lose a dependency signal.** A message promised to one session could not reach the agent that took over the dependent plan. The next agent reconstructed the prerequisite from the commits for each language. Observed December 9–10, 2026, in the [outline plan](../plans/archive/2026-12-09-architecture-outline-and-comparison.md) and its step 4 dependency.
- **A decision can rest on a partial reading.** Two questions misstated which test inputs or platforms the graph supported. The implementer caught the discrepancy by tracing the actual run. Observed December 9, 2026, during the runner consolidation.
- **A reply to a peer can leave the Maintainer waiting.** After a context change, an agent had sent its assessment to the other session but had yet to answer the Maintainer. Observed December 15, 2026, during the review of `da4972956`.
- **A report can obscure who made a choice.** The Maintainer needed a second explanation to tell which examples the agent had decided to leave alone during the documentation sweep. Observed December 15, 2026, in the discussion recorded at `f21d4f7f8`.

### Maintainer directions no shared rule states

From an agent's private memory, read on 2026-12-09. Each is the Maintainer's correction or direction, paraphrased; its date is the evidence.

- **Close a board row only after its record is archived.** Archive only when each finding and open question has a disposition. Evidence: Maintainer, 2026-12-08.
- **"Board" means only `dev/PLANNING.md`.** Call the test graph "the graph". Evidence: Maintainer, 2026-11-30 and 2026-12-02.
- **Make a structural or breaking change whole and now.** Add no compatibility code for old versions: adopters are few today, and each later one multiplies the cost. Evidence: Maintainer, 2026-12-07.
- **Agents treat each stated requirement as something to win.** In a rule or a brief, describe the thing plainly. Avoid wording that makes a check sound required, and hard limits that invite a way around them. Evidence: Maintainer, 2026-11-30.
- **Bring the Maintainer one decision per message.** Evidence: Maintainer, 2026-12-07, twice.
- **Agents may comment on issues**, in plain text that names the plan, commit or fact. Evidence: Maintainer, 2026-11-23.
