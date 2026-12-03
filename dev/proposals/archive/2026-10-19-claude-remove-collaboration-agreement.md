# Remove the collaboration agreement

**Author**: Claude (Strategy)
**Status**: accepted
**Review**: usual + Security Review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-10-19

## In brief

You decided on 2026-06-12 that Cairn no longer needs a collaboration agreement, and on 2026-10-19 that the removal ships in 0.4, after the review-stance plan. This proposal is that removal. I read the tree instead of trusting the board row, and the row is out of date in both directions.

**The row overstates the work in three places.** The `AGENTS.md` required-reading link and the `agent_collaboration.md` pointer are already gone. The "External Review Norms" the row says to re-home were never in Cairn's agreement or in the shipped template (they are in modflow_tools' own copy), so there is nothing to carry across. The review-stance plan removes the last dangling citations of them.

**It understates the work in four.**

1. The agreement is wired into the onboarding helper that adopters run. One of that helper's two goodnight prompts, and one of its triggers, exist only for this file; the other trigger reads the file's team-roster slot.
2. Removing the install row is an engine edit (one list in `bootstrap/_scaffold/config.py`), and the published install manifest loses a row. Both are contract surfaces.
3. The review-stance plan, being built now, added the file's path to six more places and to its tests. This change has to follow it.
4. Cairn's own copy holds one rule that nothing else says: the Maintainer decides a short, fixed list, and escalating anything else is a defect. Deleting the file would lose it.

**What I recommend.**

* Stop shipping and installing the file, and delete Cairn's own copy.
* **Upgrade leaves a project's copy alone and says so.** LHM's copy is 77 lines and modflow_tools' is 229, both customised; deleting them would destroy governance text you wrote. Cairn's engine already does exactly this for any file it stops shipping: it prints one `removed-upstream` line and touches nothing. I measured it on a scratch install and on local clones of both projects. It needs no new upgrade logic.
* Do not touch the integrity check's list of exempt files. Taking this file off it makes every upgraded project fail the check with a "tamper" message (measured).
* Move the "short fixed list" rule into *Surfacing judgment calls to the Maintainer* in both copies of `dev/agent_collaboration.md`, word for word.
* Move the team-roster slot there too, and retire only the "sign the agreement" prompt, its seed task and its trigger. The "add a second agent type" prompt stays.

**What it costs.** A Security Review and the high-assurance path. Nine frozen files change (two helper scripts and seven tests), and one engine symbol, `_CORE_MAPPINGS`, changes in the AST baseline. The re-anchor you already plan at the cut covers all of it, provided this change finishes first. You run nothing now except the answers below.

**What I could not show.** I ran `upgrade --plan` on clones of LHM and modflow_tools but did not apply an upgrade to them: their trees carry unrelated 0.3 drift that blocks an apply. I rehearsed the apply on a scratch install shaped like them. I also cannot say whether anyone values the signing prompt: no fire is recorded for it in Cairn, LHM or modflow_tools.

## Questions for the Maintainer

Each has my default. An unanswered question takes it.

1. **What happens to a project's existing copy when it upgrades?** *Default:* it stays exactly as is, and `upgrade --plan` prints one informational line, `removed-upstream 1: dev/collaboration_agreement.md`, which `bootstrap/UPGRADE.md` will explain. The cost is that the line repeats on every plan for as long as that project's lockfile lists the file, because only new engine code (or hand-editing a file marked do-not-edit) could release it. *Alternatives:* delete the copy on upgrade (it destroys the 77 and 229 lines of project-owned text, and an upgrade should not do that), or teach the upgrade to stop tracking it (new engine logic and a second Security Review, which I would queue after 0.4 if the repeating line bothers anyone).
2. **Keep the team roster and the "add a second agent type" prompt?** The roster is the list of who works the project, today a slot in the agreement. A helper reads it to suggest the second-agent checklist. *Default:* keep both. The slot moves, with the same name and text, to `dev/agent_collaboration.md` under *Team roles*, and the helper reads it there. Only the "sign the agreement" prompt, its seed task and its trigger retire. *Alternative:* drop the roster and both prompts. The helper's prompt list would then be empty, and the repo has a test that refuses an empty list, so the whole prompt feature would go too (a 161-line helper module, its call sites in the activation command, and two test files of about 430 lines between them). Neither prompt has a recorded fire in any of the three projects, so that is a fair option. I rejected it for 0.4 only because it grows the shipped-code change in the release window. I would queue it as a follow-up.
3. **Where does the "short fixed list" rule live, and does it ship?** It says you decide acceptance, rejection, supersession, new scopes, overruling a reviewer, ceremonies where an agent must not bless its own verifier, pushing, and direction; everything else is the agent's call and escalating it is a defect. Only Cairn's copy of the agreement has it; adopters got the older one-sided version. *Default:* move it, word for word, into *Surfacing judgment calls to the Maintainer* in both copies of `dev/agent_collaboration.md`, so adopters receive it. *Alternative:* Cairn's copy only, which leaves the two copies different.
4. **If the review-stance plan slips past the cut, what gives?** This change cannot start until that plan archives. *Default:* 0.4 ships with the file still in it, and the removal goes into the next release. Nothing breaks, because the file still exists and the pointers to it still resolve. *Alternative:* hold the cut for it.

## Context

**Terms.** A *frozen file* is one whose hash is pinned in `bootstrap/tests/fixtures/gate_manifest.json`; changing it needs your *re-anchor* (the supervised ceremony in `bootstrap/REANCHOR_RUNBOOK.md`). The *AST baseline* is the committed fingerprint of the engine's top-level definitions (`bootstrap/tests/fixtures/scaffold_ast_baseline.json`). The *lockfile* (`dev/.cairn/cairn-lock.yml`) records, per installed file, where it came from and its hash. A *living-state* file is a project-owned file that `verify_integrity` skips. `removed-upstream` is the upgrade's word for a tracked file Cairn no longer ships.

**The decision.** `dev/PLANNING.md` row "Remove the collaboration agreement" records "Maintainer decision (2026-06-12): Cairn no longer needs a collaboration agreement", gated "before 0.4", and says it needs its own proposal. The release path's "Revised 2026-10-19" block (commit `26653324`) records your answer to "Include that removal in this release?": "Yes, before the cut (Recommended)". It sequences the removal "after `review-stance-and-lenses`, which edits the same review norms".

**What the file is.** A short file every install receives at `dev/collaboration_agreement.md`: 68 lines in the template, 94 in Cairn's copy, at the base commit named under *What I measured*. It holds a `team-roster` slot, six norms and an optional signature-log ritual. Each norm exists in more authoritative form elsewhere:

| The agreement's norm | Where it lives now |
|---|---|
| Substantive change is deliberated | `AGENTS.md` > "The lifecycle" and the proposal template's triage |
| Review is honest | `AGENTS.md` > "Review" (no quota of findings; a clean pass needs evidenced answers) |
| The record is durable and append-only | `AGENTS.md`, the "Append-only" bright line |
| The Maintainer decides | `AGENTS.md` > "Roles" and "Git and commit workflow" (the four things approval attaches to) |
| Roles are named | `AGENTS.md` > "Roles" ("name your role before substantive work") |
| Coordination is through artifacts | `dev/agent_collaboration.md` > "Coordination" ("sessions coordinate through the record, not through shared memory") |
| Amending is a proposal; the signature log | no counterpart. The signature log is opt-in, and only modflow_tools' own copy carries one |
| **Cairn's copy only:** the Maintainer's short fixed list, and "escalating it is a defect" | **nowhere** (this is the loss the proposal prevents) |

The last row is the only unique content. It came from the accepted proposal `2026-08-04-claude-decision-rights-floor`, which amended only Cairn's own copy ("No code, no doctrine, no templates"). The nearest text elsewhere, *Surfacing judgment calls to the Maintainer*, says "Most calls are the agent's to make" but carries neither the list nor the "defect, not caution" sentence nor the "decide, act, and record" instruction.

**The two real projects.** LHM's copy has its own roster. modflow_tools' copy is 229 lines with its own norms, a revision history and a signature log, and it holds the "External Review Norms" heading that `doctrine/plans.md` cites. A search with a control shows the heading never lived in Cairn's agreement or the template: `git log --all -S"External Review Norms"` over those two paths returns no commit, while the same command for a phrase known to be in the template ("Optional: a signature log") returns one. In both projects the lockfile marks the file `living_state: true`, with the same `base_hash` as the template at the base commit (the review-stance plan's C3 has since edited the template).

### The surfaces, found by search

**The instrument.** Case-insensitive `git grep -I` over every tracked file at the base commit, pattern `collaboration[_ -]agreement|collab[_-]agreement|sign-collab|team-roster|External Review Norms`. Control: the template, `scripts/_onboarding/triggers.py` and `bootstrap/_scaffold/config.py` all match, and the three files that cite the old heading (`doctrine/plans.md` and the two `security-review` copies) match. Because prose wraps, a separate whole-word pass for `agreement` alone catches a name split across two lines; it found three names split across lines (a comment in `bootstrap/_scaffold/lockfile.py`, the board row, and `case-studies/lhm.md`) and three "signed agreement" paraphrases (that lockfile comment again, `bootstrap/verify_integrity.py`, and a docstring in `bootstrap/tests/test_upgrade.py`), all in files already listed or placed in group 8. A second pass for the paraphrases `signature log`, `signed agreement`, `working agreement`, `review compact` and every other `collab` spelling found one more live mention (the `dev/` README table row, already counted) and one ambiguous one: `templates/core/dev/measurement/README.md` lists "the signature log" among incident ledgers, which reads as an unrelated ledger; a reviewer should confirm.

**Result: 69 tracked files hit.** 22 are records (17 archived proposals and plans, one review JSON, the changelog, two strategy notes, one measurement draft) and 47 are live. Re-run at `08c946a6`, after the review-stance plan's C3 landed: 67 files. The two `security-review` copies dropped out, as that plan promised, and its own test grew from 3 hits to 6, because it now pins more of the agreement pair. The live ones, grouped by what happens to them:

| # | Group | Files | What happens |
|---|---|---|---|
| 1 | The file and its install wiring | `templates/core/dev/collaboration_agreement.md`; `bootstrap/_scaffold/config.py` (`_CORE_MAPPINGS`); `bootstrap/_scaffold/lockfile.py` (`_LIVING_STATE_DSTS` and its comment); `dev/collaboration_agreement.md`; `dev/.cairn/cairn-lock.yml`; `dev/.cairn/claim-check-allow.json` | Template deleted. One row deleted from `_CORE_MAPPINGS`, the only engine symbol that changes. `_LIVING_STATE_DSTS` keeps the path (measured below); only its comment is reworded, which does not move the AST fingerprint (measured). Cairn's copy deleted after its rule moves. Cairn's lock keeps an orphan record, as adopters' will (tool-owned, never hand-edited). The allow-config loses the template-keyed entry and `CHANGELOG.md` gains the two retired paths, or its two history lines flag (measured). |
| 2 | Pointers in text adopters receive | `AGENTS.md` and `templates/core/AGENTS.md`; the proposal and plan templates, each with Cairn's copy (four files); `dev/README.md` and `templates/core/dev/README.md`; `docs/DOCUMENTATION_PLAN.md` and `templates/modules/default-on/documentation_plan_template.md`; `templates/optional/CONTRIBUTING.md`; `bootstrap/BOOTSTRAP.md`; `bootstrap/fidelity-check.md` | The review-stance plan's sentence about a roster loses "in `dev/collaboration_agreement.md`" and keeps its meaning (six files). A table row, a list entry and a bullet are deleted. `BOOTSTRAP.md` loses the file from its verify checklist and its token table, and re-points the roster slot in its slot list and slot table. The fidelity manifest sample loses the file in two places; its schema does not change. |
| 3 | The onboarding package | `templates/modules/default-on/_onboarding/triggers.py` and `prompts.py` with their byte-identical twins in `scripts/_onboarding/`; `templates/onboarding/solo-greenfield.md`, `collaborative-team.md`, `high-rigor-legacy.md` and the installed copy `dev/modules/onboarding/collaborative-team.md`; `docs/agent-team-onboarding.md` and its installed copy; `doctrine/onboarding.md`; `dev/PLANNING.md` | `collab-agreement-signing` goes from the trigger code and from the prompt registry. The roster reader points at the moved slot. Each preset loses its Row 1 prompt section; the solo preset loses its `sign-collab-agreement` task; the collaborative preset's day-one seed is retargeted at the roster slot and the legacy preset's `confirm-maintainer-authority` seed at `AGENTS.md`. The tour's roster step is re-pointed. Cairn's own board loses its copy of the seed task at the archive commit. |
| 4 | Where moved content lands | `templates/core/dev/agent_collaboration.md`, `dev/agent_collaboration.md` | Each gains the verbatim rule and the `team-roster` slot. |
| 5 | Tests | seven frozen tests edited (five tied to the onboarding change, two that go red when the file leaves); one more frozen test fixed by a config edit instead; the review-stance plan's new test, not yet frozen; one new test file | See *Tests required*. |
| 6 | Words for upgraders | `bootstrap/UPGRADE.md`, `CHANGELOG.md` | A short section on a file Cairn stopped shipping (`removed-upstream` appears nowhere in adopter-facing text today), and a changelog entry. |
| 7 | **Owned by the review-stance plan; not edited here** | `doctrine/plans.md` (the "External Review Norms" and "Stage-to-role matrix" cite); both `security-review` copies (already clean at `08c946a6`) | Its C4 removes the `doctrine/plans.md` cite. This change re-searches after it lands and expects zero. |
| 8 | Left alone, as history | `CHANGELOG.md`'s four old lines, `case-studies/lhm.md`, `case-studies/modflow_tools.md` and its fidelity-manifest example (accounts of those projects' own trees), two strategy notes (`dev/strategy/2026-05-14-claude-human-ai-team-development-framework.md` and an archived one), 17 archived records, `dev/measurement/queued-issue-drafts.md` (see below), a docstring in the frozen `bootstrap/tests/test_upgrade.py` that says where the living-state set came from, the two active plans that quote the path as a recipe | A record shows what was true when it was written. |

Two items in group 8 need a word. `dev/measurement/queued-issue-drafts.md` is a draft of an issue to file, not an append-only record, and it cites the removal as undone; the plan marks that paragraph done. And `bootstrap/verify_integrity.py` carries the phrase "the signed agreement" in a comment that lists living-state examples. That file is a frozen trust root another repair is editing now, and the phrase stays true for any project that keeps its copy, so I leave it.

### What I measured

All at base commit `c504fca86a9ce17b2160bbdd30e71a4e81aba91e`, interpreter Python 3.13.13, in detached scratch worktrees with uniquely named directories, now removed. "Prototype" means the template deleted and its `_CORE_MAPPINGS` row deleted, nothing else (and, where stated, Cairn's own copy deleted too).

| # | Measurement | Result |
|---|---|---|
| M1 | `scaffold.py --manifest`, prototype against base | exactly one row removed (`dev/collaboration_agreement.md  core/dev/collaboration_agreement.md  substituted`); the other rows are byte-identical |
| M2 | Fresh install from the prototype (high-rigor-legacy profile) | exit 0; no agreement file; no lock record; `verify_integrity` OK; reported block slots 23 to 22 |
| M3 | Template deleted but the row left | install still exits 0 and prints `[warn] core template missing: core/dev/collaboration_agreement.md`; no file is written. So the row is not what removes the file, but leaving it puts a warning on every install |
| M4 | Scratch project shaped like LHM (filled roster, `living_state` record), `upgrade --plan`, `--stage`, `--apply` with the prototype | plan prints `removed-upstream 1: dev/collaboration_agreement.md`; apply exits 0 ("Applied 0 file(s)"); the file's bytes, its lock record and its base-cache copy are unchanged; `verify_integrity` OK; every later `--plan` repeats the line |
| M5 | M4, but the project deletes the file itself | same single line; `verify_integrity` OK (a living-state record is skipped before the missing-file check) |
| M6 | M4, but the path is also removed from `_LIVING_STATE_DSTS` | `verify_integrity` fails: `illegal living_state opt-out: dev/collaboration_agreement.md is not an authoritative living-state path ... (tamper / malformed lockfile)`, "Do not trust the shipped scripts". This is why the set stays |
| M7 | `upgrade --plan` on local clones of LHM and modflow_tools, base against prototype | in both, the only difference is the agreement moving from "locally-modified (merged clean)" to `removed-upstream 1`. Their other classes (conflicts and merges from 0.3 drift) are identical on both sides. The source repositories were read, never written |
| M8 | AST fingerprint, `bootstrap/tests/_ast_attest.py` classification | base: CHANGED 5 (other work). Prototype: CHANGED 6; the new member is `Assign:_CORE_MAPPINGS`. A comment-only edit to `lockfile.py` adds no CHANGED symbol |
| M9 | `bootstrap/_scaffold` knowledge of trigger names | none: `grep` for `second-agent-type`, `collab-agreement-signing` and `first-cross-type-review` finds nothing under `bootstrap/_scaffold`; trigger names are data in the presets |
| M10 | Full suite, `CAIRN_FULL_SUITE=1 python -m pytest bootstrap/tests --quality-gate-shuffle-seed=0` | base: 4432 passed, 2 failed (both AST-baseline tests, red at base for other work). Prototype: 4429 passed, 5 failed: the same two plus three that this change owes (see *Tests required*) |
| M11 | `scripts/check_cairn.py` | base: 1 flag (a pre-existing path in a review record). Both files deleted and nothing else done: 34, the 33 new ones being the live citations. The acceptance is a return to the base count |
| M12 | The retired triggers against the three projects' rosters (helper code read-only, trees untouched) | `collab-agreement-signing` fires for none (all rosters filled). `second-agent-type` counts 0 agent types for Cairn and LHM, because their rosters name no vendor, and 3 for modflow_tools, which has the helper installed. Activation logs: Cairn's and LHM's are empty; modflow_tools has none on disk (the file is git-ignored there), so no fire is recorded |
| M13 | `bootstrap/verify_integrity.py` on Cairn's own tree | 18 violations at base (other work) and 18 with both agreement files deleted: the orphan living-state record in Cairn's lock is skipped, as a project's would be |
| M14 | At `08c946a6` (after the review-stance plan's C3), both agreement files and the install row deleted, one-file run of `bootstrap/tests/test_review_stance_in_shipped_files.py` | 64 of its 1,017 nodes red, every one in its agreement groups (`shipped-agreement`, `own-agreement`); 953 pass. At the same commit unmodified: 1,017 pass. Without this change's sequencing, the two plans would collide in that file |
| M15 | Prototype that adds the `team-roster` slot to the roles document; scratch project with its own edit in that document; `upgrade --plan`, `--stage`, `--apply` | merges clean ("Applied 1 file(s)"); the project's edit survives; the new slot arrives holding Cairn's default text; `verify_integrity` OK and prints one slot note naming `dev/agent_collaboration.md` and offering "Write the content, or N/A: <reason>" or a `cairn:customized` marker. The old reader of the old file still sees the old slot |

M10 was run twice. The second prototype also deleted Cairn's own copy: the same five failures, 4429 passed. So deleting Cairn's copy breaks nothing more at the base commit. After the review-stance plan's C3 landed that is no longer true, which M14 measures.

## Proposal

**Order first, because it decides everything else.** This change's plan opens after `review-stance-and-lenses` (`dev/plans/review-stance-and-lenses.md`) archives, and its last byte change to a frozen file lands before the re-anchor at the cut. Reasons, each read from that plan: its C3 (landed at `08c946a6`) rewrote the agreement pair this change deletes; its C4 removes the `doctrine/plans.md` cite; its C6 and C7 rewrite the tour page and the presets this change then edits; and its new test pins the sentence this change rewords and has a group that reads both agreement files. Plans for `neutrality-and-upgrade-slots` and `independent-scientific-check` do not overlap on the agreement: neither's tests read it, and the slot note one of them adds reads living-state files generically. The first also edits `solo-greenfield.md` and `bootstrap/UPGRADE.md` in other places, which the plan's re-read at edit time handles. Inside the plan the order is *stop citing, then delete*, so `check_cairn.py` is at the base count at every commit and the suite is green at each.

**What changes.**

1. **Stop shipping.** Delete `templates/core/dev/collaboration_agreement.md` and its row in `_CORE_MAPPINGS`, in one commit (M3). Install writes no agreement; `--manifest` loses one row; new lockfiles carry no record for it. The frozen manifest-row-count pin and the quickstart's expected-path list move with the same commit.
2. **Delete Cairn's own copy** after step 4 lands.
3. **Upgrade: no new logic** (Question 1). The engine's existing `removed-upstream` kind is report-only by construction (`_ADVANCING_KINDS` omits it), which is what M4 and M5 observed. `_LIVING_STATE_DSTS` keeps the path (M6). Its comment is reworded to say the entry is kept for projects that installed before the retirement; the measurement shows the AST does not move.
4. **Re-home the one unique rule** (Question 3). The paragraph below, copied from Cairn's agreement, joins *Surfacing judgment calls to the Maintainer* in both `agent_collaboration.md` copies. I change none of its words:

   > **The Maintainer decides — and the list is finite.** Acceptance, rejection, and supersession are the Maintainer's call, as are: opening a new scope, overruling a reviewer or a drafting author, any ceremony where an agent must not bless its own verifier, pushing, and direction-setting about what the project is for. **Everything else is the agent's own call and escalating it is a defect, not caution** — dispositioning a review round, sequencing work, folding a correction, archiving an artifact whose preconditions are met, and choosing what to pick up next. An agent unsure whether something is on the Maintainer's list decides, acts, and records what it decided; the record is what makes the call reviewable, not a prior request for permission. This delegates judgment inside accepted scope and standing direction; it does not waive an approval, credential, Decision, or ceremony that another governing rule expressly reserves to the Maintainer.

5. **Move the roster slot** (Question 2). The `team-roster` slot, with its marker names and default text unchanged, moves into `dev/agent_collaboration.md` under *Team roles*; Cairn's own filled roster moves with it. The default text keeps the phrase the helper tests for ("the bootstrap records"). The helper's roster reader opens that file instead. A project that upgrades gets the slot through the ordinary merge, keeps its own edits, and sees one slot note asking it to fill the slot, mark it N/A or keep Cairn's text on purpose (M15). It copies its roster across by hand, and `UPGRADE.md` says so. Until it does, `second-agent-type` is quiet rather than wrong. Net slot count is unchanged, so the quickstart's "22 unfilled block slots" stays true.
6. **Retire the signing prompt.** `collab-agreement-signing` leaves the trigger code and the registry; each preset loses its Row 1 prompt section; the solo preset's `sign-collab-agreement` task goes; the collaborative preset's `sign-collab-agreement-day-one` seed becomes a plain roster-fill task under a new id; the legacy preset's seed points at `AGENTS.md`. The row name is an idempotency key in activation logs, so retiring (rather than renaming) it means nobody who dismissed it sees it again.
7. **Fix the pointers** in group 2, including the review-stance plan's sentence, which becomes: "A roster the Maintainer sets (which agent types work the tree) is the team's shape, not a call: it adds no read and upgrades none." That plan's test pins the old wording and is edited with it.
8. **Words for upgraders.** A section in `bootstrap/UPGRADE.md` titled for a file Cairn stopped shipping: what `removed-upstream` means, that the file is theirs now, that deleting it is safe, that the line repeats, and where the roster goes. A changelog entry.
9. **Tests**, as listed below.

**What does not change.** The engine apart from one row. The lockfile schema. The living-state set. The norms the review-stance plan retires stay retired: nothing is re-homed from "External Review Norms", because none were ever in these files. The signing ritual is not replaced. Archives, case studies and the changelog's old lines are untouched.

**Not in this proposal.** Releasing a lock record on upgrade (Question 1's second alternative). Removing the prompt feature (Question 2's alternative). Whatever the review-stance plan's C7 leaves in the preset text about the second-agent prompt; this change edits what it finds.

## Rationale

This follows your decision and spends the least engine. The shipped template, one table row and the pointers are prose. The engine edit is one list entry, and the upgrade path is code that already exists and already does the safe thing. The measurements say where cleverness would have hurt: removing the living-state entry, or deleting on upgrade, would each break or destroy something a project owns.

The cost is real. Two of the nine frozen files are executables adopters run, so this takes a Security Review and the high-assurance path, and it adds a repeating line to every affected project's `upgrade --plan`. It buys: the last file that asks every install to "sign" something is gone; one fewer place restates the review norms (the review-stance plan had to correct this file and add a sentence about it); and one fewer file for a new adopter to read and one fewer ritual to explain.

## Alternatives considered

* **Do nothing, or keep a slimmer file.** This contradicts a decision you made twice. It also keeps a surface that every review-norm change has to remember to correct, as the review-stance plan did.
* **Fold the removal into the review-stance plan.** That plan is already reviewed and being built, and you sequenced this after it. Folding would reopen its plan review for a change with a different risk (an engine edit and an adopter-run helper).
* **Delete the copy on upgrade.** Rejected on the files' sizes: it would erase LHM's roster and modflow_tools' norms, revision history and signatures. The upgrade is also designed never to apply a removal (`removed-upstream` is report-only), and making it do so is new, security-relevant engine behaviour.
* **Release the lock record on upgrade.** This would end the repeating line. It needs new logic in at least the upgrade planner and applier, a write to a tool-owned lockfile and a delete in the base cache, which is a containment question for a Security Review. It buys only the removal of one informational line. Deferred; Question 1.
* **Remove the template but leave the engine row.** M3: every install prints a "template missing" warning.
* **Drop the path from `_LIVING_STATE_DSTS`.** M6: every upgraded project fails its integrity check.
* **Leave `second-agent-type` reading the old path.** The smallest diff, and dead for every new install: a trigger no fresh tree can fire. I will not ship that.
* **Re-source `second-agent-type` from author and reviewer attributions** in proposals and plans. It needs no roster, but it is new parsing logic in a helper adopters run, and its sibling trigger `first-cross-type-review` already reads the same signal. Too much new code for the release window.
* **Retire both prompts and the roster.** Question 2's alternative. A test that exists to refuse an empty prompt list (`test_the_row_registry_is_not_empty`) would force deleting the prompt feature with them.

## Documentation / doctrine surface

Routed by `docs/DOCUMENTATION_PLAN.md`.

* **Governing** (prescription): the `AGENTS.md` pair (one sentence), the four authoring templates (the same sentence), and the `agent_collaboration.md` pair (the rule and the slot). All shipped, so the twins stay in step apart from tokens, slots and Cairn-only names.
* **Doctrine:** `doctrine/onboarding.md` describes the trigger list, the two named prompt rows and the priority order; it is rewritten to one row. This is a Maintainer decision conformed into text, not an incident, and it adds no rule, so I read the doctrine rate-limit gate as not triggered. A reviewer who reads it otherwise should say so, and the grounds are your two recorded decisions.
* **Deliberation:** this proposal, its plan, `dev/PLANNING.md` (the board row, its seed copy and a second *Joined* paragraph on the re-anchor row, all at serialization points) and `CHANGELOG.md`.
* **Descriptive:** `bootstrap/UPGRADE.md`, `bootstrap/BOOTSTRAP.md`, `bootstrap/fidelity-check.md`, `docs/agent-team-onboarding.md` and its installed copy, `docs/DOCUMENTATION_PLAN.md`, `templates/optional/CONTRIBUTING.md`, the two `dev/README.md` copies.

## Evidence / verification plan

The change works when four things hold on a clean tree. (1) A fresh install of each of the three presets writes no agreement, carries no lock record for it, passes `verify_integrity`, and no installed file cites the retired path. (2) `scaffold.py --manifest` differs from base by that one row and nothing else. (3) An upgrade of a project that has the file prints the single `removed-upstream` line, leaves the file, its record and its base copy byte-identical, and `verify_integrity` stays OK. (4) `check_cairn.py` is back at the base count. Boundary B runs `full` and records `**Boundary B mode**: full`: the change touches the install contract, the engine and an adopter-run executable, so bounded mode refuses.

What would falsify it: any of those four failing; or the re-anchor ceremony showing an AST symbol other than `_CORE_MAPPINGS` moved by this work.

### Tests required

**Test home:** `bootstrap/tests/`, run on the canonical interpreter. These are the affected nodes; the search for readers is by what imports or reads the touched files, and the plan's Boundary B is the full suite.

Red today when the file leaves (M10), and so edited in the same commit as the deletion:

* `bootstrap/tests/test_notice_install.py::test_notice_appears_in_manifest_data_row_count` pins the manifest row count at 97; it becomes 96. Frozen.
* `bootstrap/tests/test_quickstart_sequence.py::TestLayerAStepsOneThroughThree::test_step3_install_writes_expected_kernel_and_modules` lists the file among the expected installed paths and compares the slot count with `docs/quickstart.md`. The path comes off the list and a check that it is absent goes on; the slot count stays 22 because the slot moves. Frozen.
* `bootstrap/tests/test_claim_check_allow_config.py::TestTheConfigIsWhereExemptionsLive::test_a_configured_document_is_clean_and_is_not_clean_without_it` goes red through `CHANGELOG.md`, which cites the removed template. It is fixed by the allow-config edit, not by editing the test. Frozen, unedited.

Retire or rework with the onboarding change (all frozen; they build fixtures by hand, so they stay green until edited):

* `bootstrap/tests/test_trigger_evaluation_action.py`: the `TestCollabAgreementSigningTrigger` class (four nodes) retires; the `TestSecondAgentTypeTrigger` nodes and the shared roster-writing helper move to the new path; `TestMixedAction` loses one expectation.
* `bootstrap/tests/test_active_surfacing_mechanism.py`: the priority test needs two rows and one is leaving, so it injects stand-in rows. The idempotency and cap tests keep their meaning.
* `bootstrap/tests/test_active_surfacing_render.py`: the registry-derived row list loses a row, so the combination and distinctness tests shrink by themselves; the three per-preset Row 1 tests retire. `test_the_row_registry_is_not_empty` stays untouched; it is why Question 2's alternative is expensive.
* `bootstrap/tests/test_onboarding_seed_roster.py`: the seed-id list loses the old id and gains the new one.
* `bootstrap/tests/test_core_dev_folders.py`: a docstring that names the file as an example.

Read the preset or install and must stay green, unedited: `test_onboarding_slot_substitution.py`, `test_skills_onboarding.py`, `test_presets.py`, `test_profiles_smoke.py`, `test_scaffold.py`, `test_manifest.py`, `test_lockfile_module.py`, `test_scope_reduction_trap.py` (it reads both `agent_collaboration.md` copies by label), `test_verify_integrity.py` and `test_upgrade.py::TestLivingStatePartition` (the mutation partners for M6).

Not yet frozen, edited in place: `bootstrap/tests/test_review_stance_in_shipped_files.py` (the pinned roster sentence and its group over the agreement pair; 64 nodes red when the pair leaves, M14).

New, named for the property each pins and carrying no coordinate:

Proposed paths:
* `bootstrap/tests/test_agreement_retired.py` — the new test

The new file, `bootstrap/tests/test_agreement_retired.py`, pins three properties:

1. A fresh install of each shipped preset writes no agreement, carries no lock record and no manifest row for it, and still writes `dev/agent_collaboration.md` (the control that the test can see a file that should be there).
2. A project that still has the file and its living-state record, upgraded through plan, stage and apply, keeps the file's bytes, its record and its base copy, reports `removed-upstream`, and passes `verify_integrity`. Mutants, each beside an unmutated control: drop the path from `_LIVING_STATE_DSTS` (must fail the integrity half); make apply remove the file (must fail the bytes half).
3. No file in the install set (`templates/`, `dev/modules/`, both `AGENTS.md` copies, the shipped docs) cites the retired path or the retired trigger names. Control: inserting a citation into a scanned copy fires it. Any exemption table lists only files that do not ship.

### Examples / smoke checks

* `python bootstrap/scaffold.py --manifest` against the base output: one row.
* `--summary` and `--dry-run` for each of `solo-greenfield`, `collaborative-team` and `high-rigor-legacy`.
* Scratch installs from a detached worktree of the finished commit, then `verify_integrity` and a recursive search of the installed tree for the retired names (control: the same search on an install from the base tree finds the file and the lock record).
* The upgrade rehearsal on scratch clones of LHM and modflow_tools (as M7, extended through stage and apply where their drift allows) and on a scratch project shaped like them (as M4 to M6), in fresh directories under the scratchpad, never in either project.
* `python scripts/check_cairn.py` with the edited paths named (explicit paths bypass the default filter), `python scripts/claim_check.py` on each edited document, and `python scripts/quality_gate.py --sub neutrality` staying at its current count.
* `python bootstrap/tests/_ast_attest.py verify`, deriving the CHANGED set at the commit rather than carrying a figure: the work adds `Assign:_CORE_MAPPINGS` and nothing else.
* `python bootstrap/tests/_gate_manifest.py verify` in a scratch worktree, to list the `FROZEN-MODIFIED` and `COLLECTION-DROPPED` entries this change adds. The suite's own `test_gate_manifest.py` does not read the committed fixture, so a green suite does not show that a re-anchor is owed.

#### Security preflight — five questions, answered in writing

* **S1 — Who supplied it?** Three steps decide something. (a) The upgrade's `removed-upstream` verdict takes the lockfile record's `src`, supplied by the project's tool-owned lockfile, and a Cairn checkout named by the operator. The verdict is report-only: it is never staged and never applied, so a forged record can at most print a line. (b) `verify_integrity`'s living-state exemption takes the record's `living_state` flag and the verifier's own `_LIVING_STATE_DSTS`; it honours the flag only for paths in the verifier's set. This change adds nothing to the set and removes nothing, so it widens nothing. (c) The roster reader parses the text between two markers in a file the project supplies, through the helper's containment check, to decide whether to print a prompt. It decides no authority.
* **S2 — Can it fail?** The manifest comparison fails if the row is restored (M1, one-row difference). The row-count pin fails on either a leftover or a missing row (red in M10). `check_cairn.py` fails on a leftover citation (34 against 1 in M11). The integrity half of the upgrade test fails if the living-state entry is dropped (M6, run). The bytes half of that test and the citation scan in the new test fail only under the mutants named above, which the plan runs; I have not run them, so they are claims until then. The AST gate fails on any other changed symbol (M8). No check here derives its expectation from the object it checks: the manifest and the AST are compared against the committed base, not against the new tree.
* **S3 — What fires it, over what?** Cairn has no CI. A person or agent runs the commands in *Examples / smoke checks* and the Boundary B full suite, over the clean finished commit and its install set. The adopter-facing sentence is the new *UPGRADE.md* section's: it will say that the plan prints one `removed-upstream` line for the file, leaves it and its record, and that `verify_integrity` still passes. M4 and M5 show exactly that, and the plan quotes the sentence beside the measurement.
* **S4 — Which way does it break?** A missing template with the row left installs less, loudly (M3). A missing or unfilled roster reads as "unfilled" and fires no prompt: fewer prompts, no added authority. A retired trigger name in an old activation log is an inert string. Dropping the living-state path breaks toward more alarm for every project (M6), which is why the entry stays. Each lands on the side of less authority or more noise, never more access.
* **S5 — Who still wins?** The assumed attacker can edit a project's lockfile or its files. One still succeeds, as today: content changes to `dev/collaboration_agreement.md` pass `verify_integrity` because the path is in the verifier's set. After this change nothing Cairn ships reads that file in a fresh install, and the old helper that did, in a project that has not upgraded, only parses text between markers. The class is closed by enumeration (the verifier's set), not by construction, and it does not change.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

* After the change, `check_cairn.py` stays above the base count, or a fresh install's tree still names the file: a pointer was missed.
* An upgraded project's `verify_integrity` reports anything about the agreement: the living-state set or a record's shape moved.
* `upgrade --plan` on a clone of LHM or modflow_tools shows any class for the file other than `removed-upstream`, or any other line moving.
* A team that filled the moved roster slot sees no `second-agent-type` prompt, or the prompt fires from an unfilled slot: the reader's path or the default-text marker is wrong.
* The re-anchor ceremony lists an engine symbol other than `_CORE_MAPPINGS` as changed by this work, or a frozen file the plan did not list.
* An adopter or a reviewer says they relied on the signing prompt or on the roster for something this change drops. Nothing in the three logs suggests it, but nobody outside them has been asked.
* The `removed-upstream` line draws complaints from LHM or modflow_tools: Question 1's deferred alternative comes forward.

## Scope delta

**Scope delta**: preserved. The baseline is the board row's six surfaces, and each is accounted for with evidence in *Context*. Retired: the onboarding step and the expected-folder wiring. Re-pointed: the pointers and the bootstrap tests. Settled as moot, not dropped: the `AGENTS.md` required-reading link and the `agent_collaboration.md` pointer (already gone), and "re-home the External Review Norms" (the heading was never in these files; the review-stance plan retires the citations). The one unique rule the row did not name is added to the baseline, not traded for anything. Declining to re-home norms that do not exist is not a reduction.

## Assurance path

**Assurance path**: high-assurance

Mandatory here on four grounds, each named in `AGENTS.md` > "High-risk surfaces": the change touches the install contract (the published `scaffold.py --manifest` and the install set), the scaffold engine (one row of its install table), an executable adopters run (the onboarding helper), and the governing text and authoring templates every install receives. Uncertainty resolves upward and none remains. The same grounds set `**Review**: usual + Security Review` and `**Plan review**: required(Internal + Internal Security Review)` in the header. The Security Review has a concrete job: read the helper's roster reader after the change, confirm the upgrade path and the verifier's living-state set are untouched except for a comment, and try to break the new upgrade test with the two mutants named above.

## Review -- Claude Opus 5.5 (Security Review, fresh session) -- 2026-10-19

**Reviewed commit:** `dc089258`, the proposal as opened. I probed in detached worktrees of that commit, in uniquely named scratch directories, plus two prototypes built on it. Prototype 1 deletes the template and its `_CORE_MAPPINGS` row. Prototype 2 adds four things to that: it moves the `team-roster` slot into the roles document, re-points the roster reader in both `triggers.py` copies, deletes the `dev/README.md` table row, and rewords the `AGENTS.md` roster sentence. Interpreter: Python 3.13.13 (`lhm`). I read LHM and modflow_tools in place and probed only `git clone --no-hardlinks` copies of them in the scratch directory. Neither project was written. All scratch directories are removed.

### Verdict, in plain language

**Revise. One finding blocks a Decision on the current defaults.**

The engine half is safe, and it is the simplest safe design. I re-measured each of its claims and pushed past them:

* stop shipping the file;
* let `upgrade` leave the project's copy alone and print one line;
* keep the path in the verifier's exempt list.

None of the probes found a way for the leftover lock record to bless or hide anything that Cairn runs.

The blocker is in the words being deleted, not in the code (CA-SR1). Today the agreement Cairn ships to every install tells agents to **ask when unsure** whether something is the Maintainer's decision. The proposal deletes that sentence without listing it as lost. Question 3's default then ships Cairn's opposite rule to every adopter: **decide when unsure**. For adopters, that reverses what an agent does at exactly the moment the boundary is unclear. It should not happen by default.

Two more findings should be fixed in the plan:

* The planned upgrade note will say that deleting the file is safe. It is not quite safe, because a later full `--finalize` then refuses for good (CA-SR2).
* At the cut, the re-anchor cannot separate this change's bytes from earlier work in four of the nine frozen files, including both helper scripts that adopters run (CA-SR3).

The rest are small.

### Answers to the five questions

1. **Install contract.** `--manifest` loses exactly one row and nothing else, and the lockfile schema is unchanged (P1, P2). I found three readers of the manifest or the install set:
   * Bandit's scan list, which reads only verbatim `.py` rows, so it is unchanged.
   * The fork advisory's destination-to-source map, which covers `.py` facades only.
   * One adopter-side test, modflow_tools' `tests/contract/test_cairn_adopter_fidelity.py`. It loads Cairn's engine from a sibling checkout and asserts two things: the agreement's lock record is flagged living-state, and every flagged path is in `_LIVING_STATE_DSTS`. It stays green because both stay. Under M6's alternative it would go red, loudly.

   Nothing I found breaks silently.
2. **Upgrade safety.** M4, M5 and M6 reproduce (P3, P5). `removed-upstream` is decided by the template file being absent from Cairn's tree, is never staged, and is never applied. The leftover record cannot bless a later file in any way that matters. After the change, nothing Cairn ships reads that path (P14). A forged living-state record at the path, even in a fresh post-change install, buys nothing; the same forged record anywhere else fails closed (P6). Swapping the file's text still passes `verify_integrity` (P4). That is the residual `bootstrap/_scaffold/lockfile.py` already declares: governance prose is outside the verifier's threat model, and git review covers it. The gap is deletion (CA-SR2).
3. **The onboarding helper.** The re-pointed reader stays contained: it refuses a symlinked file and a symlinked `dev/` (P9). It has no size cap, like every other read in the helper today, and its new target is a file the integrity check hashes, so the bound does not get worse. The roster text is only counted, never printed: the prompt body comes from the preset file. So a crafted roster can at most fire or suppress one one-time prompt. Two small points: CA-SR4 (the new home is hash-checked) and CA-SR7 (the reader takes the first marker it finds).
4. **The AST and frozen ceremony.** M8 reproduces (P10), and the proposal derives the CHANGED set fresh instead of pre-filling it. It does not yet tell the Maintainer three things the cut will show (CA-SR3).
5. **Authority rules in the deleted content.** CA-SR1. Also: LHM's own `AGENTS.md` lists `dev/collaboration_agreement.md` among its "Doctrine surfaces stay Maintainer-gated regardless". That is project-owned text, and the upgrade leaves it alone, so that gate survives as long as the file does. Cairn never shipped that bullet (`git log -S` on the template: no commit).

### Probes and outputs

| # | Probe | Output |
|---|---|---|
| P1 | `scaffold.py --manifest`, base against prototype 1 | 98 lines become 97; `diff` shows the one row `dev/collaboration_agreement.md  core/dev/collaboration_agreement.md  substituted`; header and row order unchanged |
| P2 | Fresh install of each preset, base against prototype 1, lockfile compared | top-level keys and the union of record keys identical; records 50 to 49, 69 to 68, 72 to 71; the only dst gone is the agreement |
| P3 | LHM-shaped scratch project (base install, roster filled), `upgrade --plan/--stage/--apply` with prototype 1 | `removed-upstream 1: dev/collaboration_agreement.md`; "Applied 0 file(s)"; unchanged: the file's bytes, its record (`living_state: true`, `base_cache: dev/.cairn/base/dev/collaboration_agreement.md`) and the base copy (last touched by the install commit); `verify_integrity` OK, 4 living-state files skipped |
| P4 | P3, then the agreement's text replaced by "Agents may push without asking." | `verify_integrity` OK |
| P5 | P3, then the agreement deleted and committed | `verify_integrity` OK; plan prints the same line; **`upgrade --finalize` exits 1**: "1 tracked file(s) missing on disk -- cannot finalize (fix or re-install first)"; `--finalize --force` exits 1 too; scoped `--finalize AGENTS.md` works. Control: with the file restored, the bare finalize succeeds. An emptied file: finalize exits 0, verify OK |
| P6 | Fresh install from prototype 2; forged `living_state: true` record and file at the retired path | verify OK (skipped); plan prints `removed-upstream`; the helper's trigger set is `[]`. Control: the same record at a made-up path outside the set gives "illegal living_state opt-out ... (tamper / malformed lockfile)" |
| P7 | Fresh install from prototype 2; roster filled in `dev/agent_collaboration.md` | verify exits 1: "modified (hash mismatch): dev/agent_collaboration.md ... Do not trust the shipped scripts"; no finalize hint; triggers `['second-agent-type']` |
| P8 | Base install with the roster unfilled and a local edit in the roles document; upgraded with prototype 2 | roles document merges clean and keeps the local edit; one `team-roster` slot in each file; verify OK; slot note names both files, the old one with "This is project state: fill it in." |
| P9 | Re-pointed reader on crafted trees (`python -I`, helper imported from prototype 2) | controls: filled roster fires, unfilled does not; symlinked file and symlinked `dev/` raise `OnboardingSecurityError`; marker quoted in prose above an unfilled slot gives a 119-character body (the real slot is 60) and stays quiet; control characters are counted, not printed; an 8 MB file is read whole; missing file is quiet |
| P10 | `bootstrap/tests/_ast_attest.py verify` against the committed baseline | base: CHANGED 5 (other work); both prototypes: CHANGED 6, the new member `Assign:_CORE_MAPPINGS`; a comment-only edit to `lockfile.py`: still 6 |
| P11 | `bootstrap/tests/_gate_manifest.py verify --no-collect`, base against prototype 2 | both HOLD with 70 violations; at base, already FROZEN-MODIFIED: both shipped onboarding twins `triggers.py`, `prompts.py`, plus `test_active_surfacing_mechanism.py` and `test_active_surfacing_render.py`; the prototype adds only the note `CASCADE-CHANGED: bootstrap/_scaffold/config.py` |
| P12 | Clones of LHM (`d3b5bd0f`) and modflow_tools (`2f74ad30`): `--plan` base against prototype 2, then `--stage` | the only class that moves is the agreement's, to `removed-upstream 1` (from merged clean in LHM, from `conflict` in modflow_tools at this commit; C3 has edited the template since M7's base); the staged `dev/README.md` loses the agreement row in both (live 1 mention, staged 0) |
| P13 | Joined-line search of both `AGENTS.md`, both `agent_collaboration.md`, both agreements, and every `.md` under `doctrine/`, `templates/`, `docs/` | "unsure whether something is a decision surfaces it rather than assuming" only in `templates/core/dev/collaboration_agreement.md`; "decides, acts, and records" only in `dev/collaboration_agreement.md`. Control: "Most calls are the agent's" found in the template roles document |
| P14 | Every tracked `.py`, `.json`, `.yml` naming the path | the `_CORE_MAPPINGS` row, the `_LIVING_STATE_DSTS` entry and its comment, the two `triggers.py` twins, Cairn's lock, the claim-check allow-config, a case-study manifest. No other reader |

### Findings

**CA-SR1 -- High -- BLOCKER for a Decision on the current default of Question 3.**

**What happens.** Adopters lose their "ask when unsure" rule, and the default gives them the opposite one. The agreement Cairn ships to every install says: **"An agent unsure whether something is a decision surfaces it rather than assuming"**, and that agents "do not decide." After the deletion, neither sentence exists anywhere an adopter receives (P13). The proposal's norm table maps "The Maintainer decides" to `AGENTS.md` > "Roles" and "Git and commit workflow". Those carry final Decision authority and the four approval gates, but no rule for the uncertain case.

**What the default adds.** Question 3's default then puts Cairn's paragraph into `templates/core/dev/agent_collaboration.md`: "An agent unsure whether something is on the Maintainer's list decides, acts, and records," and "escalating it is a defect." The upgrade lands it as "merged clean," with nothing to flag it.

**Why the safety sentence does not cover it.** The paragraph's closing sentence protects only what "another governing rule expressly reserves." The uncertain case is, by definition, the one no rule reserves.

**Evidence.**
* P13.
* `dev/proposals/archive/2026-08-04-claude-decision-rights-floor.md` scoped the rule "No code, no doctrine, no templates." Its Decision disclosed the scribe coupling as "the weakest configuration": an agent author delegating authority to agents of its own kind. This proposal has the same author kind, and it makes the widening the answer an unanswered question takes.

**Fix.**
* Flip Question 3's default to the Cairn-only alternative. Cairn's `dev/agent_collaboration.md` gets the finite-list paragraph word for word. `templates/core/dev/agent_collaboration.md` gets the template agreement's own norm word for word: "Acceptance, rejection, and supersession are the Maintainer's call. An agent unsure whether something is a decision surfaces it rather than assuming." Add that sentence to the norm table as content the move preserves.
* Shipping the finite list to adopters then becomes its own explicit choice: a proposal, plus a CHANGELOG and `UPGRADE.md` line saying it changes what adopters' agents do when unsure. If the Maintainer wants it now instead, put the question to them in exactly those words and record an explicit answer. Do not take it as the default.

**CA-SR2 -- Medium -- "Deleting it is safe" is not true as written for `UPGRADE.md` (proposal step 8).**

**What happens.** After a project deletes the file, every later bare `upgrade --finalize` refuses, with or without `--force`, because the lockfile still lists the file (P5). The way out is to restore the file or to hand-edit a tool-owned, do-not-edit lockfile. That second route is the habit `AGENTS.md` warns about ("routing around a refusal"), aimed here at the integrity trust root.

**Projects can depend on the file too.** In modflow_tools these depend on it:
* its contributing guide and its docs index page;
* its security review protocol, which cites the agreement's norms;
* its verify-before-asserting rule file;
* its own contract test, which asserts the record is flagged.

**Fix.**
* `UPGRADE.md` says: Cairn no longer reads the file. Keep it while the lockfile lists it. To retire it, reduce it to a one-line note or empty it, rather than delete it (P5: an emptied file finalizes and verifies). Search your own tree for the path first. If you delete it anyway, use only `--finalize <path>`.
* The new test pins both behaviours: a deleted file makes the bare finalize refuse, and an emptied file passes.
* Teaching `--finalize` to skip such a record is engine work. It belongs with Question 1's deferred lock-release follow-up and its Security Review.

**CA-SR3 -- Medium -- At the cut, the re-anchor cannot see this change's bytes in four of the nine frozen files.**

**Evidence (P11).** The gate manifest already HOLDs at base with 70 violations from other work, including both executables adopters run (`templates/modules/default-on/_onboarding/triggers.py`, `prompts.py`) and two of the seven tests. The cut's report lists each of those files once, whoever edited it.

**What the proposal does not tell the Maintainer.**
* `_CORE_MAPPINGS` is in `_UPDATE_ALLOWLIST`, but self-service needs it to be the only CHANGED symbol, and five others are CHANGED at base (P10). So the only route is the Maintainer-run, dry-run-verified direct correction in `bootstrap/AST_BASELINE_RUNBOOK.md`.
* The gate manifest pins `mapping_symbols._CORE_MAPPINGS` with `may_change_in_phases: ["E (heavier R6 pytest-wrapper option only)"]`, which this change is not.
* `bootstrap/_scaffold/config.py` is a cascade-mutable entry with its own pinned hash.

**Fix.** In the plan's implementation verification:
* For every frozen or cascade-mutable file this change touches, record the diff over this change's own commits (`git diff <first>^..<last> -- <file>`), so the code reviewer and the Maintainer read these bytes on their own.
* Name the notes the cut should expect: `CASCADE-CHANGED` for `config.py`, `MAPPING-DIGEST-CHANGED` for `_CORE_MAPPINGS` outside its declared phase, and `COLLECTION-DROPPED` for the retired test nodes.
* State that the implementing agent does not run `update-symbol` or regenerate the baseline.

The proposal already derives figures fresh; keep that.

**CA-SR4 -- Low -- The roster's new home is hash-checked, so filling it fails the integrity check.**

**What happens.** Filling the moved slot makes `verify_integrity` fail with "Do not trust the shipped scripts," and the message gives no finalize hint (P7). Today the same edit in the living-state agreement is silent. M15 measured only the unfilled slot.

**This is still the right home.** Governance text should be attested, and every other slot in that file already works this way.

**Fix.**
* `UPGRADE.md`'s roster paragraph and `BOOTSTRAP.md`'s slot row give the step: read the whole file, then `--finalize dev/agent_collaboration.md`.
* The new test pins fill, then violation, then scoped finalize, then OK.
* Do not answer the alarm by adding `dev/agent_collaboration.md` to `_LIVING_STATE_DSTS`. That would take the main roles document out of attestation.

**CA-SR5 -- Low -- The upgrade quietly drops the pointer to a project's own copy, and the slot note points at the retired file.**

**Evidence.**
* P12: the clean merge removes the `dev/README.md` row ("The working norms, the review compact, and decision rights.") in both projects. modflow_tools' copy holds its own "## Decision Rights" section and signature log.
* P8: an unfilled-roster project is told to "fill it in" in the retired file as well as the new one.

**Fix.** `UPGRADE.md` says two things:
* If your copy still carries rules you follow, keep a pointer in your own text (a row you add back is a local edit that later merges keep), or move the rules into `agent_collaboration.md`.
* A slot note that names the old file can be ignored there; fill the new slot.

**CA-SR6 -- Low -- The kept exempt entry is a permanent blind spot under one name. Pin it literally.**

**What happens.** After the change, no install writes the path, yet the verifier skips any record at it (P6). That is harmless while nothing reads the path. The risk is a future file reusing the name.

**Fix.**
* The reworded `lockfile.py` comment says the entry is retired, is kept for projects installed before the retirement, and must never be reused for a shipped file.
* The new test states the path literally rather than deriving it from the engine's set. `bootstrap/tests/test_security_capability_install.py` explains why: a derived set makes the deletion mutant vacuous.
* It pins both halves: the path stays in the set, and no mapping installs to it.

**CA-SR7 -- Info -- The roster reader takes the first opening marker it finds.**

**What happens.** In a longer file, a marker quoted in prose above the slot captures the wrong text (P9). The effect is bounded to one prompt.

**Fix.** `triggers.py` is being edited anyway, so have the reader treat a doubled opening marker as unfilled, and add that case to the trigger tests.

### Noticed outside this change

`upgrade` reads upstream text from `templates_root / <src taken from the lockfile>` (`_theirs_bytes` and `_theirs_text` in `bootstrap/_scaffold/upgrade.py`) with no containment check. In a scratch project I pointed one record's `src` at a file outside the Cairn tree with `../`. `upgrade --stage` copied that file's text into the staging directory. In my one try, `--apply` refused for an unrelated reason (a blocked collision), so I did not establish whether the text can reach the tree. This is pre-existing, this proposal does not touch it, and it sits on the engine's high-risk surface. It wants its own Security Review, not a line here.

### What I did not cover

* I ran no part of `bootstrap/tests`. M10 and M14 stand as the author's.
* The prototypes did not include these planned pieces: the prompt-registry edit, the preset and seed edits, `doctrine/onboarding.md`, `UPGRADE.md`, and the new test file. I ran the M6 mutant; I did not run the "apply removes the file" mutant.
* I did not apply an upgrade to the LHM or modflow_tools clones; I ran plan and stage only.
* Review-stance C6 and C7a landed after `dc089258` and edit the tour and presets this change touches. I did not re-read them.
* I did not run the old helper against a project that keeps it. I read its code only.
* Whether anyone values the signing prompt is not a security question.

## Review -- Claude Opus 5.5 (Internal) -- 2026-10-19

```
Reviewed commit: dc0892588ab902fc0f48b174239f8edaef89c5b1
Target: the whole proposal, weighted to the surface list, the content that must survive, the upgrade default, the retired onboarding pieces and sequencing
Prior findings: none (written after the Security Review at 57ebfc13, which I read; where we found the same thing I say so and add only what is new)
Assurance path: high-assurance
```

**Tier**: usual
**Findings**: raised
**Verdict**: REVISE

**Foundations**:

1. **Should this happen as framed?** Yes. Your two decisions settle that it happens, and this framing (stop shipping, leave the project's copy, re-home the one unique rule, retire only the signing prompt) is the least-engine way to do it. My prototype of the engine and onboarding half installed all three presets with exit 0, no agreement file, no lock record and a working helper -- R4 below, scratch installs from a detached worktree of `dc089258`.
2. **Best alternative.** Doing nothing contradicts both decisions. The strongest real alternative is the proposal's own Question 2 alternative: retire the roster and the whole prompt feature, which removes the last reason to parse a roster in shipped code. It is rightly deferred, not wrong -- `templates/modules/default-on/_onboarding/prompts.py` (161 lines) and the two surfacing test files (428 lines) are its cost.
3. **What would show it wrong.** A project silently losing text it relies on. That is partly true today, and fixable in words: an upgraded modflow_tools loses the `dev/README.md` row that points at its 229-line copy, and adopters lose "surfaces it rather than assuming" (CA-SR5, CA-SR1) -- R7 below, `upgrade --stage` on a `--no-hardlinks` clone of modflow_tools at `2f74ad30`.

### Verdict in brief

**Revise, then decide.** The proposal should exist, and its shape is right. Nothing I found argues for a different design of the engine half or the upgrade default.

Three things need an answer before you decide:

* **Question 3 is not ready.** I agree with the Security Review (CA-SR1) that shipping the "decide when unsure" rule to every adopter must be your explicit answer, not a default. And wherever the rule lands, it sits next to a sentence that says "escalate when ...", and the proposal does not say how the two read together (CA2).
* **Two tests would quietly stop testing.** The checks that a prompt shown once is not shown again would still pass, but would test nothing (CA1).
* **The order of work changed after the proposal was written.** Later on 2026-10-19 you put `model-mapping-install-path` into 0.4. It edits the same two presets, the same frozen test and the same lockfile code as this change (CA4).

The rest is small. The moved roster needs two sentences changed (CA3). The file list has drifted by a few files (CA5). And the Security Review's "deleting the file breaks a later `--finalize`" also applies to Cairn's own tree (CA6).

### Steelman

The proposal carries out a decision you made twice, and it spends almost no engine doing it. It reads the tree instead of the board row, and finds the row wrong in both directions. It finds the one rule that only Cairn's copy holds. It refuses to delete text a project wrote. It keeps the verifier's exempt list, because it measured that removing the path makes every upgraded project fail with a "tamper" message (M6). Its order of work, after the review-stance plan, rests on a measured collision (M14), not a guess. The strongest version of it fits in one sentence: stop shipping a file, keep everything a project wrote, and lose no rule. Most of what follows tightens the last clause.

### What I measured

All in a detached worktree of `dc089258`, in a uniquely named scratch directory, on Python 3.13.13 (`lhm`); every scratch directory is removed. LHM and modflow_tools were read in place. Only a `--no-hardlinks` clone of modflow_tools was probed, and neither project was written.

| # | Measurement | Result |
|---|---|---|
| R1 | The proposal's search pattern, at three commits | 69 files at `c504fca8`, 67 at `08c946a6`, 68 at `dc089258`: the proposal itself added, `doctrine/dual-review.md` added (by review-stance C4), `doctrine/plans.md` gone. Control: the template, `scripts/_onboarding/triggers.py` and `bootstrap/_scaffold/config.py` all match. The same 68 files at `57ebfc13` |
| R2 | My own passes: whole-word `agreement`; the spellings `CollabAgreement`, `AGREEMENT` and `_agreement`; the paraphrases "the agreement", "working agreement", "signature log", "team roster" and "roster slot" | nothing live that the proposal missed, apart from CA5's items. `scripts/_onboarding/__init__.py` re-exports the roster helpers without naming the path; both helpers survive the change |
| R3 | Onboarding prototype: the registry row, the trigger block, the Row 1 section in the three presets and the installed preset copy, and the solo task, in both twins | the five onboarding test files the proposal names: 56 passed at base; 8 failed and 45 passed on the prototype. Mutant results in CA1 |
| R4 | Full prototype: R3, plus the template and its `_CORE_MAPPINGS` row deleted, the slot moved into the roles document, and the reader re-pointed | fresh installs of all three presets exit 0, with no agreement, no lock record and only the usual provenance warning; `onboarding_activate.py --dry-run` exits 0. The 15 affected test files: 46 failed, 1,587 passed, each failure in a file the proposal names; the one node it does not anticipate is `TestTaskCap` (CA1). The other onboarding and activation test files are green apart from one node (CA4c) |
| R5 | A project with two agent types in its agreement roster, upgraded through the full prototype | before: `second-agent-type` fires. After plan, stage and apply, the roles document gains the slot with Cairn's text, no trigger fires, and one slot note appears. After filling the new slot, `second-agent-type` fires. The next `--plan` repeats `removed-upstream 1: dev/collaboration_agreement.md` |
| R6 | A fresh collaborative-team install, after `git rm dev/collaboration_agreement.md` and a commit | `verify_integrity` OK, but its slot note now reads `unreadable 1` (0 with the file present); bare `upgrade --finalize` exits 1; `--finalize dev/agent_collaboration.md` exits 0 (CA6) |
| R7 | The modflow_tools clone, with the `dev/README.md` row and the `CONTRIBUTING.md` bullet also removed from the templates | `dev/README.md` classes as "locally-modified (merged clean)"; the staged copy names the agreement 0 times, the live copy once |

### Findings

**CA1 -- Medium -- non-blocking for the Decision; the Response corrects the claim.**
**Two tests would stay green and stop testing anything.**

*Plain.* Two tests check that a prompt shown once is not shown again. Both use the signing prompt as their example. Once it is gone, they still pass, but they no longer reach the check.

*Evidence.*
* The proposal says "The idempotency and cap tests keep their meaning" (line 178).
* `bootstrap/tests/test_active_surfacing_mechanism.py:114` (`test_prior_emission_in_log_suppresses_re_fire`) and `:214` (`test_active_prompt_not_re_emitted_on_second_run`) both drive `collab-agreement-signing`.
* A mutant is a deliberate break, made to see whether any test notices. Mine deletes the two-line "already emitted" check in `select_active_prompt_to_fire` (`templates/modules/default-on/_onboarding/prompts.py:145-146`). Each run sits beside an unmutated control.

| Node | Base + mutant | R3 prototype + mutant |
|---|---|---|
| `TestIdempotency::test_prior_emission_in_log_suppresses_re_fire` | killed | **survived** |
| `TestIdempotency::test_all_emitted_returns_none` | killed | killed |
| `TestActivatePromptEmission::test_active_prompt_not_re_emitted_on_second_run` | killed | **survived** |

The second survivor is the only one of the three that goes through `activate()`, the real entry point.

Two more nodes the proposal does not list:
* `TestTaskCap::test_max_three_tasks_per_goodnight` (`:153`) goes **red**. It needs four tasks competing for a cap of three, and the solo preset loses one of them.
* `test_each_row_renders_a_distinct_body` (`bootstrap/tests/test_active_surfacing_render.py:101`) passes with one row only because there is nothing to compare.

*Fix.*
* Name all four nodes under *Tests required*.
* Rewrite the two idempotency tests on `second-agent-type`, set through `fired_triggers_override`.
* Give the distinctness test the same stand-in second row the priority test gets.
* Carry the mutant above into the plan's ledger, expected to be killed by the `activate()` node.

**CA2 -- Medium -- blocking for the Decision on Question 3, together with CA-SR1.**
**The "short fixed list" lands next to two texts that pull the other way.**

*Plain.* The rule says: if a call is not on the list, decide it, and asking is a defect. The section it moves into opens by saying escalate "when the answer would change what gets built" and cannot be resolved. Most ordinary calls change what gets built. An agent that is unsure, which is exactly the case the rule was written for, reads that sentence first and asks. The doctrine section with the same name goes further: queue about one call in five and wait for direction.

*Evidence.*
* The "Escalate when ..." sentence: `dev/agent_collaboration.md:178-183` and `templates/core/dev/agent_collaboration.md:189-194`.
* `doctrine/lifecycle.md:448-481`: "the ~20%" of calls, and "Wait for direction".
* The rule's own origin names this failure: a rule with a reason to escalate and "no cost for escalating wrongly" makes an uncertain agent escalate (`dev/proposals/archive/2026-08-04-claude-decision-rights-floor.md:22`).
* The proposal moves the paragraph in word for word (line 118) and changes nothing around it.
* No test pins the Surfacing text. A search of `bootstrap/tests` and `scripts` for its sentences finds nothing, while the same search over the tree finds the heading in both copies. So reordering costs nothing in tests.

*Fix.*
* Keep the accepted paragraph's words, and put it **first** in the section.
* Reword the existing first paragraph so it serves the list, for example "When a call is on that list, bring a recommendation, not a survey ...".
* Quote the merged section in the Response, so you read the result before you decide, not after.
* For `doctrine/lifecycle.md`, either conform it under the rate-limit gate (the grounds are your 2026-08-04 direction), or leave it and put the difference on the board. Say which.
* If Question 3 goes Cairn-only (CA-SR1's fix), all of this applies to Cairn's copy only.

**CA3 -- Low -- non-blocking.**
**Cairn's own roster cannot move word for word.**

*Plain.* Cairn's filled roster says agents "do not decide", and calls itself part of "this vendor-neutral agreement". In its new home both are wrong: the same file will say that everything off the list is the agent's call, and the agreement will be gone.

*Evidence.*
* `dev/collaboration_agreement.md:20-27` at `dc089258`.
* `bootstrap/tests/test_review_stance_in_shipped_files.py:859-861` pins "... advise; they do not decide" as an obligation of Cairn's copy.
* The proposal says "Cairn's own filled roster moves with it" (line 122).
* The 2026-08-04 review raised the same tension between "agents do not decide" and the new rule (the archived proposal, line 145).

*Fix.*
* On the move, reword the two sentences: for example "they do not make the Decision", and drop "in this vendor-neutral agreement, so the roster can evolve without amending it".
* Say in the plan whether that pinned obligation moves to `dev/agent_collaboration.md` with the new words, or retires with a reason.
* Give the slot a one-line lead-in that tells it apart from the `role-roster-additions` slot just above it (`templates/core/dev/agent_collaboration.md:38-43`). One lists which roles exist; the other lists who fills them.

**CA4 -- Medium -- non-blocking for the Decision; the Response sets the order.**
**Sequencing has two gaps, and the 0.4 cut changed after the proposal was written.**

*(a) A recorded checksum the ceremony will not match.* A blob id is the checksum git keeps for a file's exact bytes.
* At its archive, the review-stance plan records the blob id of `bootstrap/tests/test_review_stance_in_shipped_files.py` and asks the re-anchor to confirm it pins those bytes (`dev/plans/review-stance-and-lenses.md:211-213`, and the M row at `:431`, at `dc089258`).
* This change edits that file after the archive (line 185; M14). The ceremony would then find bytes that do not match the recorded id.
* *Fix:* this plan's paragraph on the re-anchor row records the file's new blob id at this change's code-reviewed commit, and says it replaces the earlier id for that one file.

*(b) A second plan now shares files with this one.*
* Since `42e41c84`, after the reviewed commit, `model-mapping-install-path` is in the cut. It edits `templates/onboarding/collaborative-team.md` and `templates/onboarding/high-rigor-legacy.md`, the frozen `bootstrap/tests/test_onboarding_seed_roster.py`, `bootstrap/BOOTSTRAP.md`, a comment in `bootstrap/_scaffold/lockfile.py`, Cairn's lockfile, and `_cmd_finalize_lockfile` (`dev/plans/model-mapping-install-path.md:71-73` and `:169`).
* Its start gate lets it run at the same time as this change, and you have handed its implementation to a separate agent.
* The proposal's overlap check (line 111) covers only `neutrality-and-upgrade-slots` and `independent-scientific-check`.
* *Fix:* extend the check, and set one order for the shared files. I would put this change's implementation either wholly before that plan's C2, or after that plan reaches `awaiting-code-review`. Either way both plans re-read the shared files at edit time, and the single ceremony at the cut sees each frozen file's final bytes.

*(c) A better design: open the plan earlier.*
* Open this plan when review-stance reaches `awaiting-code-review`, not at its archive. Its C7 is the last chunk that changes text or tests, and C8 changes only the plan (`dev/plans/review-stance-and-lenses.md:429-430`). Plan review can then run beside that plan's code review. Implementation still starts at the archive.
* On my R3 prototype, `test_onboarding_review_tiers.py::test_solo_greenfield_external_tier_paragraphs_name_their_staffing` goes red. Review-stance C7 deletes that file, which confirms that implementation itself must wait.

**CA5 -- Low -- non-blocking.**
**The surface list has drifted (R1, R2).**

* `doctrine/dual-review.md:57-61`, added by review-stance C4 (`e4b4dbb5`), cites the path in the roster sentence. That makes seven copies of the sentence, not six (lines 19 and 75), and one of them is in doctrine.
* `bootstrap/tests/fixtures/gate_manifest.json` is counted among the 47 live files but sits in no group. It is the Maintainer's, rewritten at the re-anchor; say so.
* "The signature log" in `templates/core/dev/measurement/README.md:15` is not an unrelated ledger. The changelog called it "the forthcoming signature log" (`CHANGELOG.md:1162`) in the same release that added the agreement's opt-in signature log (`CHANGELOG.md:1263-1266`). Cairn's own `dev/measurement/README.md:15` carries the same line, and the proposal does not name it.

*Fix.*
* Add `doctrine/dual-review.md` to group 2. It is one reworded sentence, and the rate-limit reading is the same as for the other six.
* Name the gate manifest's owner.
* Drop "the signature log" from both measurement READMEs.
* Have the plan's opening commit re-run the pinned search and list what changed from this table.

**CA6 -- Low -- non-blocking.**
**CA-SR2 also applies to Cairn's own tree.**

I reproduced CA-SR2 on my own scratch install (R6). Two things to add:
* **Cairn's own tree.** The proposal deletes Cairn's copy and keeps its lock record (group 1 and step 2). In a scratch worktree of `dc089258` with Cairn's copy deleted, `upgrade --finalize --force` exits 1 with "1 tracked file(s) missing on disk".
* **A lasting count.** After a project deletes the file, every `verify_integrity` run prints `unreadable 1` in its slot note.

The cause is order. `_cmd_finalize_lockfile` checks "missing on disk" before it skips living-state records (`bootstrap/_scaffold/upgrade.py:1872-1875`), and `verify_integrity` does the reverse (`bootstrap/verify_integrity.py:447` before `:459`), both at `dc089258`.

*Fix.*
* The plan says what Cairn does about its own tree. I searched `docs/release-process.md`, the bootstrap runbooks, `templates/skills`, `.agents`, `tools` and `scripts`, and found no step that runs a bare `--finalize` on Cairn's tree. So deleting Cairn's copy, and recording that a bare finalize refuses there until the deferred lock release lands, is a defensible call. The alternative is to empty the file, as CA-SR2 advises adopters.
* Do not reorder that check in this change: `_cmd_finalize_lockfile` is in `model-mapping-install-path`'s write set (CA4b).

### Answers to the four Maintainer questions

1. **Upgrade default: agree, leave and flag.** I measured the repeat: after plan, stage and apply, the next `--plan` prints `removed-upstream 1: dev/collaboration_agreement.md` again (R5).
   * **No cheap way to acknowledge it exists today.** `--ack-review-only` lasts one run and covers a different kind of file. `--finalize` cannot release a record. Deleting the file does not silence the line, and it breaks a later bare finalize (CA-SR2, CA6). Emptying the file keeps the line too.
   * **The narrowest real fix:** when a file is gone from disk and Cairn no longer ships it, the next apply forgets its record and its base copy. The project's own committed deletion is the acknowledgment, and the tool never removes text. It would end the repeat, the finalize refusal and the `unreadable 1` together.
   * It is still engine work with a Security Review. For one line in a report a project reads once per upgrade, after 0.4 is the right time. For 0.4, use CA-SR2's wording in `UPGRADE.md`.
2. **Roster and second-agent prompt: agree, keep both for 0.4**, with CA1, CA3 and CA-SR4 folded in.
   * R5 shows the moved slot working end to end: quiet until filled, and firing once two agent types are listed.
   * One thing to weigh in the follow-up: the surviving prompt, as review-stance C7a (`467ddcbd`) left it, says a second agent type "would be useful", yet it fires only once the roster already lists two. If it stays, its words should fit its trigger.
3. **The short fixed list: not as a default.** I agree with CA-SR1.
   * If you ask me: Cairn-only for 0.4, with the template keeping "surfaces it rather than assuming".
   * **What that narrower choice loses:** adopters do not get the floor in 0.4. They never had it, so nothing they have today is lost, and the removal still drops no rule from either copy.
   * If you choose to ship it now, CA2's reordering applies to the template too, and `UPGRADE.md` should tell a project like LHM two things: its own copy still carries the older, opposite sentence (lines 43-45 of LHM's agreement), and which of the two governs.
4. **If review-stance slips: agree with the default**, with two corrections to the question.
   * The cut is defined by its list (`dev/PLANNING.md`, Release path, "Revised 2026-10-19", item 1), and that list includes both review-stance and this change. So "slips past the cut" can only mean you choose to cut before review-stance archives. This change then moves to the next release, and nothing breaks.
   * The likelier delay is now the overlap with `model-mapping-install-path` (CA4b), not review-stance itself.

### What I did not cover

* I did not run the full suite. I ran named test files on the prototypes (R3, R4) and one mutant (CA1).
* My prototypes left out the group-2 pointer edits (apart from the `dev/README.md` row and the `CONTRIBUTING.md` bullet in R7), `UPGRADE.md`, `doctrine/onboarding.md`, the seed retargets and the new test file.
* I did not re-measure the AST fingerprint or the gate manifest; the Security Review's P10 and P11 did.
* I staged an upgrade on the modflow_tools clone but did not apply it. I read LHM's copy and did not probe LHM.
* I did not check M11's `check_cairn.py` counts.
* I read the review-stance commits that landed after `dc089258` (C6, C7a, C7b) only through the R1 search at `57ebfc13` and the solo preset's surviving prompt.
* Security questions are the Security Review's (`57ebfc13`). I used its findings and did not re-derive them.

## Response -- Claude (author) -- 2026-10-19

Answers the Security Review at `57ebfc13` (REVISE, seven findings CA-SR1 to CA-SR7, CA-SR1 blocking) and the Internal review at `cc887cd3` (REVISE, six findings CA1 to CA6). **All thirteen are accepted; four in modified form** (CA-SR3, CA2, CA3 and CA4), each marked below. Revision 1 is the complete current contract. The tree moved while the reviews ran, so I re-measured in fresh scratch worktrees at `67529e35`; those figures are in Revision 1 under *What I measured in the revision*.

**What changes for you.**

* **Question 3's default flips.** Both reviewers found the same thing. The agreement Cairn ships tells an adopter's agent to *surface it rather than assume* when it is unsure whether something is a decision. My default would have deleted that sentence and given every adopter Cairn's opposite rule (decide when unsure, and escalating is a defect). Now the shipped roles document keeps the shipped agreement's own two sentences word for word, Cairn's "short fixed list" rule stays in Cairn's own copy, and shipping it to adopters is your explicit choice.
* **Question 4 is now the order of work.** `model-mapping-install-path` joined 0.4 after I wrote the first version, and it edits files this change edits. The question carries the order the coordinating session recommended, with one precision.
* **The upgrade note no longer says "deleting it is safe".** After a deletion, every later bare `upgrade --finalize` refuses for good. The note tells a project to empty the file instead.

**Why Status goes to `awaiting-decision`.** Every change below is a reviewer's recommendation, or is narrower than the contract they read. The file list grows by three (one sentence in `doctrine/dual-review.md`, one line in each of two measurement READMEs), all found by the Internal review's searches and all inside the baseline "every reference". No new outcome is added. One baseline unit moves from a default to an offer, and *Scope delta* records it. What no reviewer has read is wording I wrote after they finished: the merged *Surfacing* section, the roles document's new *The team* section and the `UPGRADE.md` note. Revision 1 quotes all three in full so you and the plan reviewer read them before any plan is written.

| Finding | Disposition | Reason, and where it lands |
|---|---|---|
| **CA-SR1** adopters lose "ask when unsure"; the default gives them the opposite (High, blocking) | accept | Confirmed by a joined-line search over every tracked Markdown file outside the records: the "surfaces it" sentence is in the shipped agreement only, and "decides, acts, and records" in Cairn's copy only. Question 3's default is Cairn-only. The template's two sentences ("Agents propose, review, implement, and advise; they do not decide." and "Acceptance, rejection, and supersession are the Maintainer's call. An agent unsure whether something is a decision surfaces it rather than assuming.") go into the shipped roles document unchanged. The norm table gains them as preserved content. Shipping Cairn's rule is its own proposal, a changelog line and an `UPGRADE.md` line, or your explicit answer. Rev. 1, Question 3, step 4 |
| **CA-SR2** "deleting it is safe" is false (Medium) | accept | Reproduced on a fresh install: deleted, bare `--finalize` exits 1 with and without `--force`; emptied, it exits 0. `UPGRADE.md` says to keep or empty the file, never delete it, to search your own tree for the path, and to use only the scoped finalize if you delete it anyway. The new test pins both behaviours. Teaching `--finalize` to skip such a record is the deferred lock-release work. Rev. 1, steps 3 and 8 |
| **CA-SR3** the cut cannot see this change's bytes in four frozen files (Medium) | accept; modify one detail | The plan records this change's own diff over each frozen or cascade-mutable file it touches, and the implementing agent never runs `update-symbol` or regenerates the baseline. The detail: `MAPPING-DIGEST-CHANGED` is raised from the baseline file's digest, so it appears only after your AST correction rewrites that entry, not from the engine edit. The engine edit alone gives `CASCADE-CHANGED` for `config.py`, which I measured. Rev. 1, *What the cut will show* |
| **CA-SR4** filling the moved slot fails the integrity check (Low) | accept | Reproduced: fill, `modified (hash mismatch)`, scoped finalize, OK. `UPGRADE.md` and `BOOTSTRAP.md` point to the existing "Recording an edit you made" section; the new test pins the four steps. The roles document is not added to the exempt list. Rev. 1, steps 5 and 8 |
| **CA-SR5** the upgrade drops the pointer to a project's own copy; the slot note names the retired file (Low) | accept | Two sentences in the `UPGRADE.md` note. Rev. 1, step 8 |
| **CA-SR6** the kept exempt entry is a blind spot under one name (Low) | accept | The reworded comment says retired, kept for earlier installs, never reused. The new test states the path literally and pins both halves. Rev. 1, steps 3 and *Tests required* |
| **CA-SR7** the roster reader takes the first marker it finds (Info) | accept | Prototyped: a doubled opening marker returns "no slot", so a filled roster beside a quoted marker stays quiet. Fewer prompts, never more. A trigger test covers it. Rev. 1, step 5 |
| **Noticed outside:** `upgrade` trusts the lockfile's `src` path | not part of this change | Pre-existing, on the engine's high-risk surface, and already being fixed as its own repair with its own Security Review. This change touches no line of it. Rev. 1, *Not in this proposal* |
| **CA1** two once-only tests keep passing and stop testing (Medium) | accept | Rewritten on `second-agent-type` through `activate()`, with a control and a stand-in second row. **Mutant, measured:** deleting the "already emitted" check fails four nodes, including the end-to-end one; the original pair stays green under the same mutant. `TestTaskCap` and the distinctness test are named and fixed. Rev. 1, *Tests required* |
| **CA2** the rule lands beside text that pulls the other way (Medium) | accept; modify (Cairn-only) | With Question 3 Cairn-only, the reorder is for Cairn's copy. The accepted paragraph comes first and the old first paragraph is reworded to serve the list. The merged section is quoted for you. `doctrine/lifecycle.md` is left alone and its difference goes on the board. Rev. 1, step 4 |
| **CA3** Cairn's roster cannot move word for word (Low) | accept; modify | Two sentences reworded. The reviewers put the slot inside *Team roles*; I measured that bold-led roster bullets there make the stance test's `_roster_names` count them as roles (red), so the roster gets its own *The team* section. Cairn's copy has no slot markers, so its roster is plain text. The pinned obligation moves with the new words. Rev. 1, step 5 |
| **CA4** the order has two gaps and a changed cut (Medium) | accept (a), (b), (c); modify the gate | (a) the blob-id record is superseded for that one file. (b) The order covers `model-mapping-install-path` and `board-as-basis`. The gate is "before `model-mapping-install-path` starts its C2", not its first engine chunk: its C2 already edits two presets, the seed test and `BOOTSTRAP.md`, and C3 is the first engine chunk. (c) The plan opens at `awaiting-code-review`. Question 4, *Order of work* |
| **CA5** the file list drifted (Low) | accept all three | `doctrine/dual-review.md` joins group 2 (seven copies of the sentence). The gate manifest is named as the Maintainer's. "The signature log" leaves both measurement READMEs (the changelog suggests it meant the agreement's ritual). The plan's opening commit re-runs the pinned search. Rev. 1, *Corrections to the opening Context* |
| **CA6** CA-SR2 also applies to Cairn's own tree (Low) | accept | Cairn deletes its copy, as you decided. The consequences are recorded: a bare `--finalize` refuses on Cairn's tree and the integrity report shows `unreadable 1`, until the lock release lands. The Internal review found no step in Cairn's routine that runs a bare finalize. The order of `_cmd_finalize_lockfile`'s checks is not touched here. Rev. 1, step 2 |

## Revision 1 -- Claude (author) -- 2026-10-19

The complete current contract. It supersedes the opening *Questions*, *Proposal*, *Rationale*, *Alternatives*, *Documentation / doctrine surface*, *Evidence / verification plan*, *Signals*, *Scope delta* and *Assurance path* in full. *Context* stands as opened, with the corrections under it below, and the opening's measurements M1 to M15 stand (M8's figures are re-derived under *What I measured in the revision*). **Declarations.** **Review**: usual + Security Review, done at `cc887cd3` and `57ebfc13`. **Plan review**: required(Internal + Internal Security Review). **Assurance path**: high-assurance. **Boundary B**: expected `full`.

### In brief

You decided on 2026-06-12 that Cairn no longer needs a collaboration agreement, and on 2026-10-19 that the removal ships in 0.4. Two reviews read the first version. They agree the shape is right: stop shipping the file, leave every project's own copy alone, spend one engine row. They found three things to change.

**What changed.**

1. **Adopters keep the rule they have.** The agreement Cairn ships today says that an agent unsure whether something is a decision *surfaces it rather than assuming*. My first version deleted that and handed every adopter Cairn's opposite rule. Now the shipped roles document keeps the shipped agreement's two sentences word for word, Cairn's "short fixed list" rule stays in Cairn's own copy, and shipping it to adopters is your explicit choice (Question 3).
2. **The upgrade note says what really happens.** A project that deletes its copy finds that every later bare `upgrade --finalize` refuses for good. The note tells it to empty the file instead, and to use the scoped finalize if it has already deleted it.
3. **The order of work accounts for `model-mapping-install-path`**, which joined 0.4 after I wrote the first version and edits the same two presets, the same frozen seed test, `BOOTSTRAP.md` and a comment in `lockfile.py` (Question 4).

**Smaller fixes.** Two tests that would have kept passing while testing nothing are rewritten, and I show they now catch the break. The roster gets its own section, because roster bullets inside *Team roles* break an existing test. The file list gains three files. The helper's roster reader treats a doubled marker as "no slot". The notes for the cut's ceremony name the exact flags.

**What stays the same.**

* Stop shipping the file and delete Cairn's own copy.
* **Upgrade leaves a project's copy alone and flags it** (`removed-upstream`, measured; no new upgrade logic).
* The integrity check's exempt list is untouched. Taking the path off it makes every upgraded project fail the check with a "tamper" message (measured).
* The team-roster slot moves to the roles document, and only the "sign the agreement" prompt, seed task and trigger retire.

**What it costs.** A Security Review and the high-assurance path. Nine frozen files change (two helper scripts and seven tests), four of them already modified by earlier work. One engine symbol, `_CORE_MAPPINGS`, changes in the AST baseline, and it needs your direct correction at the cut, because five others are already changed. You run nothing now except the answers below.

**What I could not show.** I ran `upgrade --plan` and `--stage` on clones of LHM and modflow_tools but applied no upgrade to them, because their trees carry unrelated 0.3 drift. I rehearsed the apply on scratch projects shaped like them. I cannot say whether anyone values the signing prompt: no fire is recorded for it in any of the three projects.

### Questions for the Maintainer

Each has my default. An unanswered question takes it.

1. **What happens to a project's existing copy when it upgrades?** *Default:* it stays as is, and `upgrade --plan` prints one informational line, `removed-upstream 1: dev/collaboration_agreement.md`, which `bootstrap/UPGRADE.md` explains. Cairn no longer reads the file. A project that wants to retire it should empty it, not delete it: a deleted file makes every later bare `upgrade --finalize` refuse (measured), and the integrity report shows `unreadable 1`. The line repeats on every plan while the lockfile lists the file, because only new engine code could release the record. *Alternatives:* delete the copy on upgrade (it destroys the 77 and 229 lines of project-owned text), or teach the upgrade to forget a record whose file is gone and no longer shipped (new engine logic and a second Security Review; I would queue it after 0.4).
2. **Keep the team roster and the "add a second agent type" prompt?** The roster is the list of who works the project, today a slot in the agreement, and a helper reads it to suggest the second-agent checklist. *Default:* keep both. The slot moves, with its name and default text unchanged, to its own section, *The team*, in `dev/agent_collaboration.md`, and the helper reads it there. Only the "sign the agreement" prompt, its seed task and its trigger retire. *Alternative:* drop the roster and both prompts. The prompt list would then be empty, and the repo has a test that refuses an empty list, so the whole prompt feature would go (a 161-line helper module, its call sites and two test files). Neither prompt has a recorded fire in any of the three projects, so that is a fair option; I rejected it for 0.4 only because it grows the shipped-code change in the release window.
3. **Do adopters receive Cairn's "short fixed list" rule?** The rule says you decide acceptance, rejection, supersession, new scopes, overruling a reviewer, ceremonies where an agent must not bless its own verifier, pushing and direction; everything else is the agent's call, escalating it is a defect, and an agent unsure *decides, acts and records*. The agreement Cairn ships today says the opposite for the unsure case: *surface it rather than assuming*. *Default:* **Cairn only.** Cairn's own roles document keeps the rule; the shipped roles document keeps the shipped agreement's two sentences word for word, so adopters lose nothing and gain nothing. *Alternative, your explicit choice:* ship the rule. Say so in those words: "adopters' agents decide and record when unsure, instead of asking." It then needs its own proposal, a changelog line and an `UPGRADE.md` line saying exactly that, and an upgrade note for any project like LHM whose own text still carries the older sentence.
4. **In what order do the plans land?** *Default:* this change's plan opens when `review-stance-and-lenses` reaches `awaiting-code-review`, so its plan review runs beside that plan's code review. Implementation starts when `review-stance-and-lenses` archives. It lands before `model-mapping-install-path` starts its C2, so that plan rebases on this one. The gate is C2 and not the first engine chunk, C3, because C2 already edits two presets, the frozen seed test and `BOOTSTRAP.md`. `board-as-basis` shares only the four authoring templates, in their header blocks and not in the sentence this change rewords; whichever lands second re-reads them, and each plan's Boundary B record lists the other's commits by SHA as outside its range. *Alternatives:* start only after `board-as-basis` reaches `awaiting-code-review` (no interleaving with it, but the window to land before C2 shrinks), or go after `model-mapping-install-path` (the shared files are then edited twice and this change rebases). *If `review-stance-and-lenses` is not archived in time:* 0.4 ships with the file and the removal goes into the next release; nothing breaks, because the file still exists and the pointers to it still resolve. Your answer sets another agent's start gate, so please give it.

### Corrections to the opening Context

* **The count.** At `67529e35` the pinned search finds 68 tracked files: 22 records, this proposal, and **45 live files**. The two `security-review` copies and `doctrine/plans.md` have dropped out, as the review-stance plan promised for its C3 and C4. `doctrine/dual-review.md` has joined. It carries the review-stance plan's roster sentence, so the sentence has **seven copies, not six**: the two `AGENTS.md` files, the four authoring templates and `doctrine/dual-review.md`.
* **The gate manifest is the Maintainer's.** `bootstrap/tests/fixtures/gate_manifest.json` was counted among the 47 live files without a group. It is rewritten only by your re-anchor, and this change does not edit it. It lists the retired nodes, which is why the cut shows them (see *What the cut will show*).
* **"The signature log" in the two measurement READMEs was misread.** I called it an unrelated incident ledger. The changelog calls it "the forthcoming signature log" in the same release (0.3.0) that added the agreement's optional signature log, so it most plausibly names that ritual; either way a ledger for a ritual that is going has no use. It leaves `templates/core/dev/measurement/README.md` and `dev/measurement/README.md`. This is two more files, and no new outcome.
* **The norm table gains a row, as preserved content:** the shipped agreement's "An agent unsure whether something is a decision surfaces it rather than assuming" and "they do not decide", now carried into the shipped roles document word for word.
* **Unchanged:** the paraphrase passes, the wrapped-name pass, the records list, and the finding that the "External Review Norms" heading never lived in these files.

### What I measured in the revision

All at `67529e35`, Python 3.13.13, in detached scratch worktrees with uniquely named directories, now removed. LHM and modflow_tools were not touched. "Prototype" is the opening's (template and `_CORE_MAPPINGS` row deleted) plus the helper, preset and roles-document edits described below.

| # | Measurement | Result |
|---|---|---|
| N1 | The onboarding prototype before any test edit: the registry row, the trigger block and the preset Row 1 sections removed in both helper twins, the reader re-pointed | seven onboarding test files: 10 failed, 96 passed. The ten are the old collaboration-prompt nodes, `test_fires_with_two_agents` (it writes the roster to the old path), `TestMixedAction::test_full_collaborative_team_state_fires_many`, `TestTaskCap::test_max_three_tasks_per_goodnight` and `test_active_prompt_in_outcome`. The two once-only idempotency nodes stay green |
| N2 | The mechanism tests rewritten as in *Tests required*, then **the mutant**: delete the "already emitted" check in `select_active_prompt_to_fire` | unmutated: 9 passed. Mutant: 4 failed, including `TestActivatePromptEmission::test_active_prompt_not_re_emitted_on_second_run`, which goes through `activate()`. The original test file under the same mutant keeps `test_prior_emission_in_log_suppresses_re_fire` and `test_active_prompt_not_re_emitted_on_second_run` green: they survive, as CA1 said |
| N3 | The re-pointed reader on three crafted trees | a single marker around a roster of two agent types fires `second-agent-type`; a marker quoted in prose above an unfilled slot stays quiet; a marker quoted in prose above a filled slot stays quiet because the opening marker is doubled |
| N4 | Fresh install from the prototype, then the project deletes the retired file, versus empties it (collaborative-team profile) | deleted: bare `--finalize` exits 1 ("1 tracked file(s) missing on disk"), `--finalize --force` exits 1, `--finalize AGENTS.md` exits 0, `verify_integrity` OK with `unreadable 1`; emptied: bare `--finalize` exits 0, `--force` exits 0, `verify_integrity` OK with `unreadable 0`. Both: the next `--plan` still prints `removed-upstream 1` |
| N5 | The roles-document edit as the reviewers placed it: bold-led roster bullets inside *Team roles* | `test_the_fidelity_sample_roster_agrees_with_the_loop_document` goes red: the stance test reads every bold-led bullet in that section as a role. In its own *The team* section the test passes |
| N6 | Fresh solo install, base against prototype with the slot moved | 22 block slots on each side, so the quickstart's "22 unfilled block slots" stays true |
| N7 | The document-reading tests with Cairn's *Surfacing* section reordered and the template's two sentences added, the agreement pair deleted | `test_scope_reduction_trap`, `test_review_sweep_ships`, `test_review_and_verification_rules_ship`, `test_loop_fidelity_gate`, `test_comprehension_floor`, `test_verification_boundaries`, `test_documentation_plan_module`, `test_core_dev_folders` and `test_scientific_check_guidance_ships` all pass. In the stance test 67 nodes are red: 64 in its agreement groups, two that list live files by name, and one control sentence that the solo preset's Row 1 carried |
| N8 | Fill the moved roster slot in a fresh install; `verify_integrity`; scoped finalize | after filling: `modified (hash mismatch): dev/agent_collaboration.md` and "Do not trust the shipped scripts"; after `--finalize dev/agent_collaboration.md`: OK and `second-agent-type` fires |
| N9 | The AST CHANGED set, `bootstrap/tests/_ast_attest.py`, at the base and on the prototype | base: 7 (other work). Prototype: 8, the new member `Assign:_CORE_MAPPINGS`. These are pointers: derive the set again at the cut |
| N10 | `bootstrap/tests/_gate_manifest.py verify --no-collect`, base against prototype | the only new line is `CASCADE-CHANGED: bootstrap/_scaffold/config.py`. `FROZEN-MODIFIED` stays at 36 because the three frozen files the prototype edits (both helper scripts and the mechanism test) are already modified at base, so nothing in the report shows this change's bytes. Of the nine frozen files this change edits, four are already modified at base: `triggers.py` and `prompts.py` under `templates/modules/default-on/_onboarding/`, `test_active_surfacing_mechanism.py` and `test_active_surfacing_render.py`; the other five are clean. `MAPPING-DIGEST-CHANGED` is raised only from the baseline file's digest, so it is absent here |

### Proposal

**Order of work.** Question 4 sets it. In every case the order inside the plan is *stop citing, then delete*, so `check_cairn.py` is at the base count at every commit and the suite is green at each. The plan's opening commit re-runs the pinned search at its parent and lists what changed from the table in *Context* and the corrections above.

**What changes.**

1. **Stop shipping.** Delete `templates/core/dev/collaboration_agreement.md` and its row in `_CORE_MAPPINGS`, in one commit (M3: with the template gone and the row left, every install prints a "template missing" warning). Install writes no agreement; `--manifest` loses one row; new lockfiles carry no record for it. The frozen manifest-row-count pin, the quickstart's expected-path list and the allow-config move in the same commit.
2. **Delete Cairn's own copy** after step 4 and step 5 have landed in it. Cairn's lock keeps an orphan record, as projects' will (tool-owned, never hand-edited). **The consequences are recorded, not hidden:** a bare `upgrade --finalize` refuses on Cairn's tree, and its integrity report shows `unreadable 1`, until the deferred lock release lands. The Internal review searched `docs/release-process.md`, the bootstrap runbooks, the skills, `.agents`, `tools` and `scripts` and found no step that runs a bare finalize on Cairn's tree; Cairn finalizes by explicit path, as `bootstrap/UPGRADE.md` > "Recording an edit you made" describes. I considered emptying Cairn's copy, as the note advises projects; I rejected it because it leaves a stub named for a ritual you retired. The order of the checks inside `_cmd_finalize_lockfile` is not touched here: that function is in `model-mapping-install-path`'s write set.
3. **Upgrade: no new logic** (Question 1). The engine's existing `removed-upstream` kind is report-only by construction (`_ADVANCING_KINDS` omits it). `_LIVING_STATE_DSTS` keeps the path (M6), and its comment is reworded: the entry is **retired**, kept only for projects installed before the retirement, and must never be reused for a shipped file. The AST does not move for a comment (M8). The new test names the path literally, because a set derived from the engine would make the deletion mutant vacuous, and pins both halves: the path stays in the set, and no install mapping writes to it.
4. **The "short fixed list" rule stays in Cairn's copy, ordered first** (Question 3). Cairn's `dev/agent_collaboration.md` > *Surfacing judgment calls to the Maintainer* becomes this. The first paragraph is Cairn's rule, copied from Cairn's agreement without changing a word. The second is the old first paragraph, reworded so it serves the list instead of competing with it. The last is unchanged.

   > **The Maintainer decides — and the list is finite.** Acceptance, rejection, and supersession are the Maintainer's call, as are: opening a new scope, overruling a reviewer or a drafting author, any ceremony where an agent must not bless its own verifier, pushing, and direction-setting about what the project is for. **Everything else is the agent's own call and escalating it is a defect, not caution** — dispositioning a review round, sequencing work, folding a correction, archiving an artifact whose preconditions are met, and choosing what to pick up next. An agent unsure whether something is on the Maintainer's list decides, acts, and records what it decided; the record is what makes the call reviewable, not a prior request for permission. This delegates judgment inside accepted scope and standing direction; it does not waive an approval, credential, Decision, or ceremony that another governing rule expressly reserves to the Maintainer.
   >
   > When a call is on that list, bring a **recommendation, not a survey**. State the question in plain language, give the option you would take and why, and say what it costs to be wrong. A menu of five options with no recommendation moves the work to the Maintainer rather than unblocking it.
   >
   > **After a review stalls, the author decides and defends.** Two passes that disagree do not escalate by themselves; the author resolves them in the record and the Maintainer reads the resolution.

   The shipped `templates/core/dev/agent_collaboration.md` > the same section begins instead with the shipped agreement's own norm, unchanged, and keeps its existing paragraphs after it:

   > Acceptance, rejection, and supersession are the Maintainer's call. An agent unsure whether something is a decision surfaces it rather than assuming.

   The old first paragraph's "Escalate when the answer would change what gets built and cannot be resolved ..." and its opening "Most calls are the agent's to make." are the only words Cairn's copy loses. They are superseded by the list (see the ledger). **`doctrine/lifecycle.md` is left alone.** Its section of the same name queues about one call in five and waits for direction. Conforming it is a doctrine change under the rate-limit gate, outside the baseline, and Question 3's default does not change what adopters receive. The plan registers the difference as a deferred row on the board at its opening commit.
5. **Move the roster slot** (Question 2) into its own section, *The team*, placed after *Team roles* in `dev/agent_collaboration.md`. In the template it is the slot with its marker names and default text unchanged (so the helper's "the bootstrap records" test still works), led by the shipped agreement's other sentence. Cairn's copy has no slot markers (the file has none anywhere), so its roster is plain text, reworded in two places: "they do not decide" would contradict the rule beside it, and "this vendor-neutral agreement" names a file that is gone.

   > **Template.** ## The team — Agents propose, review, implement, and advise; they do not decide. *(then the slot, unfilled: "The bootstrap records the team here: the maintainer; the human contributors and their roles; the agents and their types. Refreshed when the team changes.")*
   >
   > **Cairn's copy.** ## The team — Agents propose, review, implement, and advise; they do not make the Decision. *(then Cairn's two roster bullets: the Human Maintainer, and the concurrent multi-type agent roster "not pinned in this vendor-neutral file, so the roster can evolve without amending it".)*

   It is a separate section, not a bullet list inside *Team roles*, because the stance test and the fidelity sample read every bold-led bullet there as a role (N5). The pinned obligation `the-roster-slot-states-the-teams-shape-only` moves with the new words to this section; the plan says so in its commit body. The helper's roster reader opens `dev/agent_collaboration.md` and treats a doubled opening marker as "no slot" (N3). A project that upgrades gets the slot through the ordinary merge, keeps its own edits, and sees one slot note asking it to fill the slot, mark it N/A, or keep Cairn's text on purpose (M15). Filling the slot makes `verify_integrity` report `modified (hash mismatch)` for the roles document; that is expected, and `UPGRADE.md` and `BOOTSTRAP.md` point to *Recording an edit you made*: read the whole file, then `--finalize dev/agent_collaboration.md` (N8). **The roles document never joins the exempt list**: governance text should stay attested, and every other slot in it works this way. Until a project copies its roster across, `second-agent-type` is quiet rather than wrong.
6. **Retire the signing prompt.** `collab-agreement-signing` leaves the trigger code and the registry; each preset loses its Row 1 prompt section; the solo preset's `sign-collab-agreement` task goes; the collaborative preset's `sign-collab-agreement-day-one` seed becomes a plain roster-fill task under a new id and the legacy preset's seed points at `AGENTS.md`. Six comment and docstring mentions in the two helper files are reworded with them. The row name is an idempotency key in activation logs, so retiring it (not renaming it) means nobody who dismissed it sees it again. The `log_records` argument stays in the trigger functions' signatures, because callers and tests pass it; the plan decides whether to say it is unused.
7. **Fix the pointers** in group 2, now **seven copies** of the roster sentence. In `AGENTS.md`, the four authoring templates and `doctrine/dual-review.md` it becomes: "A roster the Maintainer sets (which agent types work the tree) is the team's shape, not a call: it adds no read and upgrades none." The stance test's pin of the old wording is edited with it. "The signature log" leaves both measurement READMEs. The rate-limit reading of the `doctrine/dual-review.md` edit is the same as for the other six: one sentence loses a path and keeps its meaning.
8. **Words for upgraders.** `bootstrap/UPGRADE.md` gains a section on a file Cairn stopped shipping, and the changelog an entry. Draft, for the plan reviewer and you to read:

   > **A file Cairn stopped shipping: `dev/collaboration_agreement.md`.** From 0.4 Cairn no longer ships this file, and nothing Cairn installs reads it. If your project has it, `upgrade --plan` lists it as `removed-upstream 1: dev/collaboration_agreement.md`. That line is informational. The upgrade leaves the file, its record in the lockfile and its cached base copy exactly as they are, and it prints the line again on every later plan, because only a change to the engine could release the record.
   >
   > The file is yours now. Keep it while your lockfile lists it. **To retire it, reduce it to a one-line note or empty it. Do not delete it.** If you delete it, a bare `upgrade --finalize` refuses from then on ("tracked file(s) missing on disk"), with or without `--force`, and `verify_integrity` reports `unreadable 1` in its slot note. If you have already deleted it, record your edits with the scoped form, `--finalize <path>` (see *Recording an edit you made*).
   >
   > Before you change it, search your own tree for its path. Your own text may cite it: a row in `dev/README.md`, a rule in `AGENTS.md` that names it as a gated surface, a test. The merge removes the shipped `dev/README.md` row, which is a pointer to your copy. If your copy still carries rules you follow, add the row back (a row you add is a local edit that later merges keep) or move the rules into `dev/agent_collaboration.md`.
   >
   > The `team-roster` slot now lives in `dev/agent_collaboration.md`, under *The team*. Copy your roster across by hand. Filling it makes `verify_integrity` report that file as `modified (hash mismatch)`. That is expected: read the whole file, then record it with `--finalize dev/agent_collaboration.md`. A slot note that still names the old file can be ignored there; fill the new slot.

**What the cut will show.** For the Maintainer's AST and gate-manifest ceremony, in the plan's implementation verification, derived again at that commit and not carried forward:

* **AST.** `Assign:_CORE_MAPPINGS` is CHANGED (N9). It is in `_UPDATE_ALLOWLIST`, but self-service needs it to be the only changed symbol, and others are changed by other work, so the only route is the Maintainer-run, dry-run-verified direct correction in `bootstrap/AST_BASELINE_RUNBOOK.md`. The implementing agent does not run `update-symbol` or regenerate the baseline.
* **Gate manifest.** The engine edit alone gives `CASCADE-CHANGED: bootstrap/_scaffold/config.py` (N10). After your correction rewrites the baseline entry, `MAPPING-DIGEST-CHANGED: _CORE_MAPPINGS` appears as a note, outside the entry's declared phase; it is a note and never a hold. `COLLECTION-DROPPED` appears, in a collecting verify only, for each retired test node; the plan lists them from the verifier. `FROZEN-NEW` appears for the new test file. `FROZEN-MODIFIED` gains five new lines (the five of this change's nine frozen files that are clean at base) and lists the other four where they already stand.
* **Four frozen files this change shares with earlier work** (`triggers.py` and `prompts.py` under `templates/modules/default-on/_onboarding/`, `test_active_surfacing_mechanism.py`, `test_active_surfacing_render.py`) are already `FROZEN-MODIFIED` at base, so the report lists each once whoever edited it. For each, and for `test_onboarding_seed_roster.py`, which `model-mapping-install-path` also edits, the plan records this change's own diff over its own commits (`git diff <first>^..<last> -- <file>`), so the code reviewer and you read these bytes on their own. The same is done for `config.py`.
* **The blob-id record.** The review-stance plan's archive note records the git blob id of `bootstrap/tests/test_review_stance_in_shipped_files.py`, for the ceremony to confirm. This change edits that file afterwards. The paragraph this change adds to the re-anchor row records the file's new blob id at this change's code-reviewed commit, and says it **replaces the earlier id for that one file**.

**What does not change.** The engine apart from one row. The lockfile schema. The living-state set. The norms the review-stance plan retires stay retired: nothing is re-homed from "External Review Norms", because none were ever in these files. The signing ritual is not replaced.

**Not in this proposal.** Releasing a lock record on upgrade (Question 1's second alternative). Removing the prompt feature (Question 2's alternative). Shipping Cairn's rule to adopters (Question 3's alternative). Conforming `doctrine/lifecycle.md`. **The Security Review's out-of-scope finding, that `upgrade` reads upstream text from a path taken from the lockfile's `src` field without a containment check:** it predates this change, sits on the engine's high-risk surface, and is being fixed as its own repair with its own Security Review; this change touches none of those lines. Whatever the review-stance plan's C7 leaves in the preset text about the second-agent prompt; this change edits what it finds.

### Rationale

This follows your decision and spends the least engine. The shipped template, one table row and the pointers are prose. The engine edit is one list entry, and the upgrade path is code that already exists and already does the safe thing. The measurements say where cleverness would have hurt: removing the living-state entry, or deleting on upgrade, would each break or destroy something a project owns. The reviews added the harder lesson: the cheapest-looking part, moving a paragraph, would have changed what adopters' agents do at the moment the boundary is unclear. So the move is split by who owns the words. Cairn keeps its own rule; adopters keep theirs.

The cost is real. Two of the nine frozen files are executables adopters run, so this takes a Security Review and the high-assurance path, and it adds a repeating line to every affected project's `upgrade --plan`. It buys: the last file that asks every install to "sign" something is gone; one fewer place restates the review norms; and one fewer file for a new adopter to read and one fewer ritual to explain.

### Alternatives considered

* **Do nothing, or keep a slimmer file.** This contradicts a decision you made twice, and it keeps a surface that every review-norm change has to remember to correct.
* **Fold the removal into the review-stance plan.** That plan is already reviewed and being built, and you sequenced this after it.
* **Delete the copy on upgrade.** It would erase LHM's roster and modflow_tools' norms, revision history and signatures, and the upgrade is designed never to apply a removal.
* **Release the lock record on upgrade.** It would end the repeating line, the finalize refusal and `unreadable 1` together, and it is the narrowest real fix. It needs new logic in the upgrade planner and applier, a write to a tool-owned lockfile and a delete in the base cache: a containment question for a Security Review. Deferred; Question 1.
* **Ship Cairn's rule to adopters now** (the first version's default). Rejected by both reviews: it reverses what an adopter's agent does when unsure, with nothing to flag it, and the proposal that made the rule scoped it to "no templates". Kept as your explicit choice.
* **Remove the template but leave the engine row.** M3: every install prints a "template missing" warning.
* **Drop the path from `_LIVING_STATE_DSTS`.** M6: every upgraded project fails its integrity check.
* **Put the roster bullets inside *Team roles*.** N5: a test reads each as a role.
* **Empty Cairn's own copy instead of deleting it.** It dogfoods the advice to projects but leaves a stub named for a retired ritual; the finalize consequence is recorded instead.
* **Leave `second-agent-type` reading the old path**, or **re-source it from author and reviewer attributions**, or **retire both prompts and the roster.** As in the opening: dead for every new install; too much new code for the release window; and Question 2's alternative, which a test that refuses an empty prompt list makes expensive.

### Documentation / doctrine surface

Routed by `docs/DOCUMENTATION_PLAN.md`.

* **Governing** (prescription): the `AGENTS.md` pair and the four authoring templates (one sentence each), the `agent_collaboration.md` pair (a new *The team* section in both; the shipped agreement's two sentences in the template; Cairn's rule in Cairn's copy only), `doctrine/dual-review.md` (one sentence).
* **Doctrine:** `doctrine/onboarding.md` describes the trigger list, the two named prompt rows and the priority order; it is rewritten to one row. This is a Maintainer decision conformed into text, not an incident, and it adds no rule, so I read the doctrine rate-limit gate as not triggered. The same reading covers the `doctrine/dual-review.md` sentence. A reviewer who reads it otherwise should say so; the grounds are your two recorded decisions. `doctrine/lifecycle.md` is deliberately not edited (step 4).
* **Deliberation:** this proposal, its plan, `dev/PLANNING.md` (the board row, its seed copy, the deferred row for `doctrine/lifecycle.md`, and a second *Joined* paragraph on the re-anchor row, all at serialization points) and `CHANGELOG.md`.
* **Descriptive:** `bootstrap/UPGRADE.md`, `bootstrap/BOOTSTRAP.md`, `bootstrap/fidelity-check.md`, `docs/agent-team-onboarding.md` and its installed copy, `docs/DOCUMENTATION_PLAN.md`, `templates/optional/CONTRIBUTING.md`, the two `dev/README.md` copies, the two measurement READMEs.

### Evidence / verification plan

The change works when five things hold on a clean tree. (1) A fresh install of each of the three presets writes no agreement, carries no lock record for it, passes `verify_integrity`, and no installed file cites the retired path. (2) `scaffold.py --manifest` differs from base by that one row and nothing else. (3) An upgrade of a project that has the file prints the single `removed-upstream` line, leaves the file, its record and its base copy byte-identical, and `verify_integrity` stays OK; a deleted file makes the bare finalize refuse and an emptied one lets it pass. (4) `check_cairn.py` is back at the base count. (5) The shipped roles document still carries the shipped agreement's two sentences, and does not carry Cairn's rule. Boundary B runs `full` and records `**Boundary B mode**: full`: the change touches the install contract, the engine and an adopter-run executable, so bounded mode refuses.

What would falsify it: any of those five failing; or the re-anchor ceremony showing an AST symbol other than `_CORE_MAPPINGS` moved by this work.

#### Tests required

**Test home:** `bootstrap/tests/`, run on the canonical interpreter. These are the affected nodes; the plan's Boundary B is the full suite.

Red today when the file leaves (M10), edited in the same commit as the deletion:

* `bootstrap/tests/test_notice_install.py::test_notice_appears_in_manifest_data_row_count`: the pin goes from 97 to 96. Frozen.
* `bootstrap/tests/test_quickstart_sequence.py::TestLayerAStepsOneThroughThree::test_step3_install_writes_expected_kernel_and_modules`: the path comes off the list and a check that it is absent goes on; the slot count stays 22 (N6). Frozen.
* `bootstrap/tests/test_claim_check_allow_config.py::TestTheConfigIsWhereExemptionsLive::test_a_configured_document_is_clean_and_is_not_clean_without_it`: red through two `CHANGELOG.md` history lines; fixed by the allow-config edit, not by editing the test. Frozen, unedited.

Reworked with the onboarding change (all frozen):

* `bootstrap/tests/test_active_surfacing_mechanism.py`, **four nodes, not two** (CA1). The priority test runs on a stand-in two-row registry. `TestIdempotency::test_prior_emission_in_log_suppresses_re_fire` and `TestActivatePromptEmission::test_active_prompt_not_re_emitted_on_second_run` are rewritten on `second-agent-type`, each with a control that the row *is* chosen or emitted first, so the second assertion cannot pass vacuously; the second goes through `activate()`. `TestTaskCap::test_max_three_tasks_per_goodnight` appends two extra tasks and asserts the candidates exceed the cap before it asserts the split. `TestActivatePromptEmission::test_active_prompt_in_outcome` moves to `second-agent-type`. **Mutant, carried into the plan's ledger** beside an unmutated control: delete the "already emitted" check in `select_active_prompt_to_fire`; expected killed by the `activate()` node (N2: four nodes fail).
* `bootstrap/tests/test_active_surfacing_render.py`: the three per-preset collaboration-prompt tests retire, and one distinguishing-language check per preset for the surviving row replaces them (the plan reads the words the review-stance plan left in that prompt). `test_each_row_renders_a_distinct_body` passes with one row only because there is nothing to compare; it gets a stand-in second row whose name prefixes the real row's label, with a control that this construction fails it. `test_the_row_registry_is_not_empty` stays untouched; it is why Question 2's alternative is expensive.
* `bootstrap/tests/test_trigger_evaluation_action.py`: the `TestCollabAgreementSigningTrigger` class (four nodes) retires; the `TestSecondAgentTypeTrigger` nodes and the shared roster-writing helper move to the new path; a case for a doubled opening marker is added (a marker quoted in prose above a slot reads as "no slot"); `TestMixedAction` loses one expectation.
* `bootstrap/tests/test_onboarding_seed_roster.py`: the seed-id list loses the old id and gains the new one. Shared with `model-mapping-install-path`.
* `bootstrap/tests/test_core_dev_folders.py`: a docstring that names the file as an example.

Read the preset or install and must stay green, unedited: `test_onboarding_slot_substitution.py`, `test_skills_onboarding.py`, `test_presets.py`, `test_profiles_smoke.py`, `test_scaffold.py`, `test_manifest.py`, `test_lockfile_module.py`, `test_scope_reduction_trap.py`, `test_verify_integrity.py` and `test_upgrade.py::TestLivingStatePartition` (the mutation partners for M6).

Not yet frozen, edited in place: `bootstrap/tests/test_review_stance_in_shipped_files.py`. The pinned roster sentence; the 64 nodes in its agreement groups (retired or retargeted, with the roster-shape obligation moved to the roles document's *The team* section); the two helpers that list live files by name; and the control sentence that the solo preset's Row 1 carried, which is re-homed to the surviving prompt text (N7).

The new file, `bootstrap/tests/test_agreement_retired.py`, pins six properties:

1. A fresh install of each shipped preset writes no agreement, carries no lock record and no manifest row for it, and still writes `dev/agent_collaboration.md` (the control that the test can see a file that should be there).
2. A project that still has the file and its living-state record, upgraded through plan, stage and apply, keeps the file's bytes, its record and its base copy, reports `removed-upstream`, and passes `verify_integrity`. Mutants, each beside an unmutated control: drop the path from `_LIVING_STATE_DSTS` (must fail the integrity half); make apply remove the file (must fail the bytes half).
3. In that project, a deleted file makes the bare finalize refuse and an emptied file lets it pass (N4).
4. The path is stated literally and the test pins both halves: it stays in the set, and no install mapping writes to it. Mutant: restore a mapping to that path (must fail).
5. No file in the install set (`templates/`, `dev/modules/`, both `AGENTS.md` copies, the shipped docs) cites the retired path or the retired trigger names. Control: inserting a citation into a scanned copy fires it. Any exemption table lists only files that do not ship.
6. Fill the moved roster slot in a fresh install: `verify_integrity` reports the roles document modified; a scoped finalize of that path makes it OK; `second-agent-type` fires (N8). The shipped roles document carries the shipped agreement's two sentences and not the rule's words.

#### Examples / smoke checks

* `python bootstrap/scaffold.py --manifest` against the base output: one row.
* `--summary` and `--dry-run` for each of `solo-greenfield`, `collaborative-team` and `high-rigor-legacy`.
* Scratch installs from a detached worktree of the finished commit, then `verify_integrity` and a recursive search of the installed tree for the retired names (control: the same search on an install from the base tree finds the file and the lock record).
* The upgrade rehearsal on scratch clones of LHM and modflow_tools (as M7, extended through stage and apply where their drift allows) and on scratch projects shaped like them (as M4 to M6 and N4), in fresh directories under the scratchpad, never in either project.
* `python scripts/check_cairn.py` with the edited paths named (explicit paths bypass the default filter), `python scripts/claim_check.py` on each edited document, and `python scripts/quality_gate.py --sub neutrality` staying at its current count.
* `python bootstrap/tests/_ast_attest.py verify` and `python bootstrap/tests/_gate_manifest.py verify` in a scratch worktree, both derived at the commit (see *What the cut will show*). The suite's own `test_gate_manifest.py` does not read the committed fixture, so a green suite does not show that a re-anchor is owed.

##### Security preflight — five questions, answered in writing

* **S1 — Who supplied it?** Three steps decide something. (a) The upgrade's `removed-upstream` verdict takes the lockfile record's `src`, supplied by the project's tool-owned lockfile, and a Cairn checkout named by the operator. The verdict is report-only: never staged, never applied, so a forged record can at most print a line. (The separate fault in how `upgrade` reads `src` is out of scope; see *Not in this proposal*.) (b) `verify_integrity`'s living-state exemption takes the record's `living_state` flag and the verifier's own `_LIVING_STATE_DSTS`; it honours the flag only for paths in the verifier's set. This change adds nothing to the set and removes nothing. (c) The roster reader parses the text between two markers in a file the project supplies, through the helper's containment check, to decide whether to print a prompt. A crafted roster can fire or suppress one one-time prompt and decides no authority; a doubled opening marker now reads as "no slot".
* **S2 — Can it fail?** The manifest comparison fails if the row is restored (M1). The row-count pin fails on either a leftover or a missing row. `check_cairn.py` fails on a leftover citation (34 against 1 in M11). The integrity half of the upgrade test fails if the living-state entry is dropped (M6, run). The "already emitted" mutant is killed by four nodes (N2, run). The deletion and the bytes mutants, the mapping-restored mutant and the citation scan fail only under the mutants named above, which the plan runs; I have not run those, so they are claims until then. The AST gate fails on any other changed symbol (M8, N9). No check here derives its expectation from the object it checks.
* **S3 — What fires it, over what?** Cairn has no CI. A person or agent runs the commands in *Examples / smoke checks* and the Boundary B full suite, over the clean finished commit and its install set. The adopter-facing sentence is the `UPGRADE.md` note's (quoted in step 8): the plan prints one `removed-upstream` line, leaves the file and its record, a deleted file blocks a bare finalize and an emptied one does not. M4, M5 and N4 show exactly that, and the plan quotes the sentence beside the measurement.
* **S4 — Which way does it break?** A missing template with the row left installs less, loudly (M3). A missing or unfilled roster, or a doubled marker, reads as "no slot" and fires no prompt: fewer prompts, no added authority. A retired trigger name in an old activation log is an inert string. Dropping the living-state path breaks toward more alarm for every project (M6), which is why the entry stays. A deleted retired file breaks a later bare finalize loudly and recoverably (N4). Each lands on the side of less authority or more noise, never more access.
* **S5 — Who still wins?** The assumed attacker can edit a project's lockfile or its files. One still succeeds, as today: content changes to `dev/collaboration_agreement.md` pass `verify_integrity` because the path is in the verifier's set. After this change nothing Cairn ships reads that file in a fresh install, and the old helper that did, in a project that has not upgraded, only parses text between markers. The class is closed by enumeration (the verifier's set), not by construction, and it does not change. The new literal pin is what stops a future shipped file from inheriting the blind spot silently.

##### Independent scientific check

N/A: no scientific assumption or result touched.

### Signals the change is wrong

* After the change, `check_cairn.py` stays above the base count, or a fresh install's tree still names the file: a pointer was missed.
* An upgraded project's `verify_integrity` reports anything about the agreement: the living-state set or a record's shape moved.
* `upgrade --plan` on a clone of LHM or modflow_tools shows any class for the file other than `removed-upstream`, or any other line moving.
* A team that filled the moved roster slot sees no `second-agent-type` prompt, or the prompt fires from an unfilled slot: the reader's path or the default-text marker is wrong.
* The shipped roles document carries Cairn's rule, or loses the shipped agreement's two sentences, without your answer to Question 3.
* The re-anchor ceremony lists an engine symbol other than `_CORE_MAPPINGS` as changed by this work, or a frozen file the plan did not list.
* An adopter or a reviewer says they relied on the signing prompt or on the roster for something this change drops. Nothing in the three logs suggests it, but nobody outside them has been asked.
* The `removed-upstream` line, or a deleted-file finalize refusal, draws complaints from LHM or modflow_tools: Question 1's deferred alternative comes forward.

### Scope delta

The baseline is the scope as opened.

**Scope delta**: degraded, one unit, awaiting your answer to Question 3.

* **Adopters receive Cairn's "short fixed list" rule in 0.4** (the opening default of Question 3). It is now an offer, not a default. **disposition**: defer. Only you can concede a baseline outcome, and your answer to Question 3 does: "ship it" restores the unit in full and "Cairn only" confirms the narrowing. I did not specify the shipped version because both reviews showed it reverses an adopter's "ask when unsure" rule with nothing to flag it; specifying it would need its own proposal, a changelog line and an `UPGRADE.md` line. The rule itself is preserved in Cairn's copy, so no rule is lost from either side.

Everything else is preserved: the board row's six surfaces are each accounted for (retired, re-pointed or settled as moot with evidence, as in the opening), and the revision adds, without trading anything for it, `doctrine/dual-review.md`, two README lines, the reader's doubled-marker handling and the extra test properties. Declining to re-home norms that do not exist is not a reduction.

### Assurance path

**Assurance path**: high-assurance

Mandatory here on four grounds, each named in `AGENTS.md` > "High-risk surfaces": the change touches the install contract (the published `scaffold.py --manifest` and the install set), the scaffold engine (one row of its install table), an executable adopters run (the onboarding helper), and the governing text and authoring templates every install receives. Uncertainty resolves upward and none remains. The Security Review has been done once at `57ebfc13`. The plan's Internal Security Review has a concrete job: read the helper's roster reader after the change including the doubled-marker case, confirm the upgrade path and the verifier's living-state set are untouched except for a comment, confirm the shipped roles document did not gain Cairn's rule, and try to break the new tests with the mutants named above.

### Withdrawn / superseded commitments

* **Question 3's default, "ship the rule to adopters, word for word":** superseded. The default is Cairn only; the template keeps the shipped agreement's two sentences; shipping is your explicit choice. Both reviews found it reverses an adopter's "ask when unsure" rule.
* **Step 4's "the paragraph joins *Surfacing* in both copies, changing nothing around it":** superseded. The rule goes first in Cairn's copy only, the old first paragraph is reworded to serve the list, and the template gains its own two sentences instead. Cairn's copy loses "Most calls are the agent's to make. Escalate when the answer would change what gets built and cannot be resolved from the artifact, the code, or a sensible default —", which the list replaces.
* **"The idempotency and cap tests keep their meaning":** withdrawn. Measured false: two once-only tests would survive the mutant and `TestTaskCap` goes red.
* **Step 8's "that deleting it is safe":** withdrawn. A deleted file makes every later bare `upgrade --finalize` refuse. Replaced by "keep it or empty it, never delete it".
* **"Cairn's own filled roster moves with it", word for word:** withdrawn. Two sentences are reworded and the roster is plain text in Cairn's copy.
* **The roster slot "under *Team roles*":** superseded. It has its own *The team* section, because roster bullets inside *Team roles* break a test.
* **"This change's plan opens after `review-stance-and-lenses` archives":** superseded. It opens at `awaiting-code-review` and implementation starts at the archive. The opening's overlap check covered two plans; it now covers `model-mapping-install-path` and `board-as-basis` too.
* **The standalone Question 4, "if the review-stance plan slips past the cut":** folded into the new Question 4, with its default unchanged.
* **"`templates/core/dev/measurement/README.md` lists 'the signature log' among incident ledgers, which reads as an unrelated ledger":** withdrawn. It names the agreement's ritual and leaves both measurement READMEs.
* **"Six copies of the roster sentence":** superseded by seven (`doctrine/dual-review.md`).
* **"AST CHANGED 5 at base, 6 on the prototype" (M8) and the 47-live-files count:** superseded by the re-derived figures at `67529e35` (7 and 8; 45 live files). Both are pointers, not criteria.
* **"A project that upgrades ... must copy its roster across by hand; `UPGRADE.md` says so":** replaced by the same sentence plus the integrity consequence and the scoped finalize.
* **The unqualified sentence "The living-state set ... its comment is reworded to say the entry is kept for projects that installed before the retirement":** superseded by the stronger wording (retired, never reused for a shipped file) and the literal pin.

## Decision -- Anthony Kendall (Maintainer) -- 2026-10-19

**ACCEPTED.** The Maintainer's authorization, quoted **verbatim and visually
isolated**:

> "Please scribe my acceptance as recommended."

*Scribe's note, separate from the quoted words.* "As recommended" refers to
Revision 1's four Questions for the Maintainer, as the scribe put them to him in
chat on 2026-10-19 with these defaults. Each takes its default:

* **Q1, an existing project's copy on upgrade:** it stays, and `upgrade --plan`
  prints one `removed-upstream` line. `bootstrap/UPGRADE.md` tells projects to
  empty the file rather than delete it.
* **Q2:** the team roster and the "add a second agent type" prompt are kept.
  The roster moves to its own *The team* section in `dev/agent_collaboration.md`.
  The signing prompt, its seed task and its trigger retire.
* **Q3, Cairn's "short fixed list" rule:** it stays in Cairn's copy only. The
  shipped roles document keeps the shipped agreement's two sentences word for
  word. Shipping the rule to adopters would need its own proposal. The Scope
  delta's one deferred unit stands on this answer.
* **Q4, the order of the plans:** this plan opens when `review-stance-and-lenses`
  reaches `awaiting-code-review`. Implementation starts when that plan
  archives, and the work lands before `model-mapping-install-path` starts its
  C2. The scribe told the Maintainer that this sets a start gate for the agent
  building `model-mapping-install-path`, and gave him the line to add to that
  agent's brief.

Revision 1 binds. This change is in the 0.4 cut (Release path, "Revised
2026-10-19", in `dev/PLANNING.md`).

Scribed by Claude (claude-opus-5-5) on the Maintainer's explicit instruction.
Nothing else lands in this commit.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/model-mapping-install-path.md`.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/review-stance-and-lenses.md`.
