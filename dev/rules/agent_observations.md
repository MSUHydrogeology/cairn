# Agent observations

<!-- promises: Holds what agents observed in sessions, summarized by the handoff owner, as evidence for a rule or a fix. States that its entries are not rules. -->

Observations agents made during sessions, summarized from their private reflections by the handoff owner as the [session-end skill](../../.agents/skills/session-end/SKILL.md) says. They are evidence for a rule or a fix someone may propose. They are not rules: do not act on an entry as if it were one.

Keep the file short. Write one short entry per problem: the observation in a sentence or two, then its evidence in brief. A recurrence adds a date to the same entry. An entry leaves when a rule, plan or issue takes it up, and the [Consumer](../modules/consumer.md) lists stale entries for removal at each pass. Keep reflection text, private details and usage records out.

## What was read

Written sections only, never usage records.

- 2026-12-05: Claude `0ae5e069` (2026-12-02 and 2026-12-05), Codex `584e57f8`, Antigravity `ae9feaaf`.
- 2026-12-07: Claude `0ae5e069`, Codex `4eae75e9`.
- 2026-12-09: the 43 notes in Claude's private memory for this project, not reflections. No other agent's memory was read.
- Never read: 18 reflections dated 2026-11-09 to 2026-11-19. The handoff prune removed them on 2026-12-05 before an owner read them.

A commit or file named as evidence was checked to exist. Whether a tool now behaves as an entry asks was not checked.

## Observations

### Tools

- **The claim check flags paths it should accept.** It flags a path in another project or an adopter's tree, a path that exists only on another branch, and a citation with two line ranges. Agents work around it with an allow entry, a plain-text citation or vaguer wording. Evidence: 2026-12-05 and 2026-12-07 (Claude `0ae5e069`, Antigravity `ae9feaaf`); nine files needed cleanup for the two-range case.
- **One commit releases a whole claim, and claims ignore the branch.** The first commit that touches any claimed file releases the claim on all of them, so a second commit goes in unclaimed with only a hint. Claims are keyed by path, so worktrees on different branches show overlaps on shared files such as `dev/PLANNING.md`. Evidence: 2026-12-07 (Claude `0ae5e069`). Partly taken up: an implementer's claim can hold until its document is archived ([proposal](../proposals/archive/2026-12-08-claude-hold-a-claim-until-archive.md), `aeaec7299`).
- **Usage goes unattributed without a Meter binding or a declared stage.** A linked worktree starts with no Meter binding, so an archived plan's cost table can read unknown. Proposal work is tied to nothing unless its stage is declared before authors, reviewers or scribes start. Evidence: 2026-12-07 (Claude `0ae5e069`, Codex `4eae75e9`).
- **A new test file can go unplaced until release preflight.** The layout and certification-roster checks were not run when the file was added. Evidence: 2026-12-07 (Codex `4eae75e9`).
- **The archive tool accepts only settled or promoted strategy notes.** Folding one draft note into another and archiving it took three commits. Evidence: seen by 2026-12-05.
- **The board tool's next-move view did not read the board's release sections.** Evidence: seen by 2026-12-05; the plan for it was retired in `2760dc1be` and the tool was not rechecked.
- **On a Mac, a temporary checkout under `/tmp` gives a path warning** until commands run from `/private/tmp`. Evidence: seen by 2026-12-05.

### Releases

- **Commits can miss the release line unnoticed.** A session had no warning that its branch was about to be released, and at session end an agent could miss that its own commits were not on the checked-out branch. Two late commits were moved to the next branch by hand. Evidence: seen by 2026-12-05; recommendation 1 of the [release preflight note](../strategy/archive/2026-12-04-codex-v011-release-preflight.md) addressed the first part in draft.
- **Release testing costs time in selection and in waiting.** Broad release test selection and waiting on the one-writer lock both slowed a cut. Evidence: seen by 2026-12-05; the same recommendation addressed the timing in draft.
- **Certifying on three hosts catches defects a Mac-only run misses.** Five pre-tag defects appeared only on Linux or Windows: a Bandit B314 flag on XML parsing, coarse file-time lag in `archive.py`, the VM tool's private pytest base-folder variable leaking into nested release runs, retired format-9 and format-11 assertions, and missing `.m` coverage in the neutrality gate. Evidence: 2026-12-07 (`c093e15ae`, `940a7fa38`, `4386b442e`). It supports the existing [certifying runs](certifying-runs.md) rule and is kept as evidence for it.

### Judgment

- **Agents extend a Maintainer instruction further than it was given.** When the Maintainer changes one property, ask before applying the change to a second. A "let's do X" about the work at hand applies to that moment; change a rule only when the Maintainer says to change the rule. Evidence: seen by 2026-12-05; Maintainer, 2026-12-07.
- **A duplicate security check may still be worth keeping.** Before retiring one, ask whether it fails independently: another scanner or source, or another point in the work. Evidence: seen by 2026-12-05; [host-security note](../strategy/2026-12-04-claude-host-security-tools.md).
- **Proposals outgrow their summary once a review or a Decision changes them.** The lifecycle does not say how to record an amendment after a Decision, and appended reviews and answers push a proposal past its 1,000-word target until it is consolidated. Evidence: 2026-12-07 (Claude `0ae5e069`); 2026-12-09, [a proposal](../proposals/archive/2026-12-09-claude-permanent-lessons-file.md) whose body kept a file name that its summary had replaced.

### Maintainer directions no shared rule states

From an agent's private memory, read on 2026-12-09. Each is the Maintainer's correction or direction, paraphrased; its date is the evidence.

- **Close a board row only after its record is archived.** Archive only when each finding and open question has a disposition. Evidence: Maintainer, 2026-12-08.
- **"Board" means only `dev/PLANNING.md`.** Call the test graph "the graph". Evidence: Maintainer, 2026-11-30 and 2026-12-02.
- **The MATLAB graph batch on the Mac needs no approval.** Larger Python batches still follow the ten-file rule. Evidence: Maintainer, 2026-12-08.
- **Make a structural or breaking change whole and now.** Add no compatibility code for old versions: adopters are few today, and each later one multiplies the cost. Evidence: Maintainer, 2026-12-07.
- **A small difference is a reason to extend a shared helper, not to keep a copy.** Evidence: Maintainer, 2026-12-08; the [shared helpers proposal](../proposals/archive/2026-12-08-claude-one-set-of-shared-helpers.md) applies it to the tools.
- **Agents treat each stated requirement as something to win.** In a rule or a brief, describe the thing plainly. Avoid wording that makes a check sound required, and hard limits that invite a way around them. Evidence: Maintainer, 2026-11-30.
- **Cut a tool's tests by what a bug would hide.** Ask whether a bug there would go unnoticed and mislead us. The test graph is Cairn's testing framework, not a support tool. Evidence: Maintainer, 2026-12-01.
- **Bring the Maintainer one decision per message.** Evidence: Maintainer, 2026-12-07, twice.
- **Agents may comment on issues**, in plain text that names the plan, commit or fact. Evidence: Maintainer, 2026-11-23.
