# Consumer module in ordered steps

**Author**: Claude Opus 5.5 (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Tier**: light (Maintainer Decision, 2026-12-08)
**Plan review**: none (light)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/protected-surfaces.md` (the Consumer safeguards are a high-risk surface; this proposal does not change them), `dev/rules/testing.md`

## Decision summary

Rewrite `dev/modules/consumer.md` as seven numbered steps, each ending with the output it must leave, and add five things the v0.10.1 pass showed were missing: a pass is all of its parts, a test candidate list the reviewer agrees before cuts, one list of what the pass must stop before, the rule-cuts proposal and its Decision on the pass branch, and where evidence lives and when it is deleted. The progress row gets a named word-count command and counts collected test IDs. The Safeguards section, the four checks, the checker and the rule trial are unchanged. Accepted at the light tier; the Response gives the current wording.

## Context

The v0.10.1 pass (merged in `c9c96e171`, record in `dev/release/consumer.md`) finished, but only after five problems:

1. **The pass was split.** My briefs to the first agents added "make no rule cut" and an off-limits order the module does not hold. The first agent did plan retirement only and reported the pass done. Nothing in the module says a pass is plan retirement, test cuts and a rule-cuts proposal together, so the agent had no text to check my brief against.
2. **The first test-cut agent cut nothing.** It ran a shallow duplicate scan, treated test families the module does not protect as off limits, and treated the missing candidate list as a blocker. A second agent built the list (262 functions introduced `v0.8.0..v0.9.0`, 12 renames kept, 242 compared, 9 pairs, 1 duplicate) and found the one cut. The module never asks for that list, and line 9's "agree with the independent reviewer on the scope" names no artifact to agree on.
3. **What the pass may not touch is in three places** (module lines 13, 17 and 53) plus the Safeguards list, and none says that everything else is in scope.
4. **The rule-cuts proposal sat on `0.11-dev` while the cuts sat on the pass branch.** The sweep's link to the proposal broke on the branch (review finding, fixed in `c661fd722`), and `dev/rules/planning-board.md:21` conflicted at merge.
5. **Evidence had no home after the worktree went.** The module says to keep evidence "under ignored `dev/measurement/`" but not in which checkout. I copied the v0.10.1 files to the main checkout before removing the worktree; that was my call, not a rule. The v0.9.1 and v0.10 evidence is not in the main checkout. Nothing says when evidence may be deleted.

Also, the progress row's word count has no command. I could not reproduce the 71,909 recorded for v0.10; the same scope by `wc -w` gives 72,511 at `fa087784d`.

## Proposal

Reorder the module into the steps below by moving its existing paragraphs, by exact text, under numbered headings. Add only the sentences marked **New**. Each step ends with an **Output** line.

1. **Start.** Existing lines 5, 9 and 11 (trigger, start commit, boundary). **New:** "A pass is steps 2 to 6 together. Do not report a pass done after any one of them. A brief that limits a step does not change this; if a brief and this module disagree, stop and ask the Maintainer." **New:** "Work on a pass branch in a `git worktree` of the main checkout." Output: start commit and boundary tag in the record.
2. **Retire archived plans.** The existing section, unchanged. Output: the plan-retirement line.
3. **List test candidates.** **New:** "List every test function introduced between the previous pass's boundary and this one, following renames. For each, record its file, its nearest same-behavior test if any, and whether the step 4 limits cover it. Keep the list under ignored `dev/measurement/` and record its counts. The independent reviewer agrees the scope from this list before any cut. A missing list is work to do, not a reason to stop." Output: the list and its counts in the record.
4. **Make test cuts.** Existing lines 13 (first three sentences), 15 and 17, and check 4's agreed fault set. **New**, one paragraph replacing the scattered limits: "The pass may not touch a failing test, a file an open plan is changing, this module, the checker, `tests/security_manifest.py`, the security tier entry in `pyproject.toml`, or anything under Safeguards. A test covered by the protected-surface rule may be cut only after its Security Review. Everything else on the list is in scope." **New:** "A step that cuts nothing records the list it checked and the reason for each kept candidate in one line per family." Output: sweep lines, or the no-cut line.
5. **Propose rule cuts.** Existing line 13 (last two sentences). **New:** "Write the rule-cuts proposal on the pass branch so its links, Decision and cuts merge together. After the Decision, make the cuts there by exact replacement." Output: the proposal, its Decision and the rule sweep lines.
6. **Close out.** The existing "Closeout checks" and "Run the checker" sections, unchanged. **New:** the word-count command, for the progress row's before and after:

   ```sh
   git ls-tree -r --name-only C -- AGENTS.md RULES.md dev/agent_collaboration.md dev/rules templates \
     | grep -E '^(AGENTS\.md|RULES\.md|dev/agent_collaboration\.md|dev/rules/[^/]+\.md|templates/.+\.md)$' \
     | while read -r f; do git show "C:$f"; done | wc -w
   ```

   Output: the progress row, with the existing "Progress" text moved here.
7. **Hand back.** **New:** "Before removing the pass worktree, copy its `dev/measurement/` evidence files to the main checkout's `dev/measurement/`, named `consumer-<version>-*`. Keep them until the next pass closes, then delete them; the committed record is the lasting copy. The Maintainer merges the pass branch." Output: evidence in the main checkout; the worktree removed only when it holds nothing else.

The Safeguards and Optional rule trial sections stay as they are, after step 7.

**What it touches.** `dev/modules/consumer.md` only. No tool, test or template changes: `tests/test_consumer.py` uses a stand-in module, and the checker reads no module text. The release procedure's "After the tag" already points to the module and needs no edit.

**Cost.** About 15 new lines; the moved text keeps its length. The step headings give later passes and reviewers one place to check each output.

**What could go wrong.** A moved paragraph could lose a cross-reference. Four anchors have incoming links: `#start-and-make-cuts` (two proposals), `#retire-archived-plans` (an archived proposal), `#run-the-checker-for-checks-2-and-3` (the Consumer record) and `#safeguards` (`protected-surfaces.md`). Each keeps working, through an unchanged heading or an explicit `<a id>`. The reviewer checks every incoming link with `link_check.py`.

## Rationale

Each addition answers a failure from this pass with the smallest sentence that would have prevented it. Ordered steps with outputs let an agent see what is left, and let the reviewer check a list instead of reconstructing one.

## Alternatives considered

- **Fix only my briefs.** That covers problem 1 but not problems 2 to 5, which no brief causes.
- **Move the word count into `consumer.py`.** It would remove the shell command, but would add code and a test to keep. The command is short.
- **Leave evidence in the pass worktree and report it**, as the accepted graph-store proposal says for recorded results. That keeps the worktree around indefinitely; copying the few files is lighter and keeps them in one known place.
- **Do nothing.** The next pass would likely repeat problems 1 and 2.

## Documentation / doctrine surface

`dev/modules/consumer.md` is deliberation-layer guidance under `dev/`. No `AGENTS.md`, `docs/` or template change. The Safeguards section is untouched, so no Security Review is due.

## Evidence / verification plan

The numbers above come from the v0.10.1 record and `git` at the commits named. Verification: `claim_check.py` and `link_check.py` on the edited module; a reviewer diff showing every existing sentence kept, by `dev/tools/prose_diff.py` between the current and the new module. No tests, as this is prose.

## Signals the change is wrong

The next pass still stops after one part, cuts nothing without a list, or loses its evidence.

## Scope delta

None.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-08

No blocking findings. Five points to fix before the Decision. The word-count command is sound: at `fa087784d` it prints 72511, matching the record. No tests were run (prose only).

1. **The step 4 limits paragraph drops existing sentences.** The proposal says every existing sentence is kept, but the new paragraph removes line 13's "Stop before touching..." sentence and line 17's "off limits even after Security Review" sentence. "Stop" (stop and ask) becomes "may not touch", and the Security Review carve-out for safeguard items is stated less clearly. Name the sentences the paragraph replaces, or keep "stop", so the `prose_diff.py` check has a defined expected result. Take care here: this is the one place the change brushes the Safeguards.
2. **Scope is agreed twice.** Step 1 moves line 9 as written (reviewer agrees "the scope" at the start). Step 3 says the reviewer agrees scope from the list, which does not exist until step 3. Edit line 9 as it moves: test scope is agreed at step 3; collection settings and hosts stay at step 1.
3. **The history rule is split awkwardly.** Line 11 (boundary tag, "use Git history to establish when the item was introduced") goes to step 1 but governs steps 3 and 4. Step 3's "between the previous pass's boundary and this one" is ambiguous; state the lower bound as "the boundary the previous pass recorded" and say how a first pass with no previous boundary bounds its list.
4. **The incoming-anchor plan is incomplete.** `link_check.py` supports an explicit `{#id}` heading suffix (line 135); the proposal says `<a id>`, so confirm that form is accepted or use `{#...}`. Numbering the headings changes their slugs, so `#start-and-make-cuts` (two proposals) and `#retire-archived-plans` (one archived proposal) need explicit ids. `#start-and-make-cuts` now spans steps 1 and 4; say which it lands on. Confirm `link_check.py` passes on the archived proposal.
5. **Step 5 ordering.** Line 13 requires the Decision before the cuts, so say who records the Decision on the pass branch, and where the board row and proposal links point while the branch is unmerged (the v0.10.1 broken link). Step 7's "The Maintainer merges the pass branch" repeats Safeguards 2.

Smaller: say in one line that the proposal adds text to a module the pass itself may not edit (a developer change, so allowed). Name the evidence-deletion trigger (the next pass's Consumer record row). The progress row also needs a test-function count command (v0.10.1 used `ast`); add it or say it is left as is. Tier `light` is right; no Security Review is due if finding 1 is fixed as above.

## Response -- Claude Opus 5.5 (Developer) -- 2026-12-08

All five findings and the smaller points are accepted. Current wording:

1. **Step 4 keeps both sentences.** Line 13's third sentence becomes: "Stop before touching a failing test, a file an open plan is changing, this module, the checker, `tests/security_manifest.py`, the security tier entry in `pyproject.toml`, or anything listed under Safeguards. Everything else on the candidate list is in scope." Line 17 moves to step 4 whole, so "remain off limits to the Consumer even after Security Review" stays. `prose_diff.py` should show one changed sentence (line 13's third), and the additions marked New, and no other loss.
2. **Scope is agreed once.** As line 9 moves to step 1, "agree with the independent reviewer on the scope and applicable collection settings and hosts" becomes "agree with the independent reviewer on the applicable collection settings and hosts. The test scope is agreed at step 3."
3. **Step 3's range.** "List every test function introduced after the boundary the previous pass recorded in the Consumer record and up to this pass's boundary, using the history rule in step 1. A first pass, with no earlier boundary, lists every test function introduced before its boundary." For v0.10.1 that is the range `v0.8.0..v0.9.0` it used.
4. **Anchors.** Use the `{#id}` heading suffix, which `link_check.py` reads (its `_EXPLICIT_ANCHOR_RE`). `## 2. Retire archived plans {#retire-archived-plans}`. Both incoming `#start-and-make-cuts` links cite the rule-cut sentence, so that id goes on step 5: `## 5. Propose rule cuts {#start-and-make-cuts}`. `### Run the checker for checks 2 and 3` and `## Safeguards` keep their headings. `link_check.py` runs over the whole tree, archived proposals included, after the edit.
5. **Step 5 and step 7.** Step 5 adds: "The developer who scribes the Maintainer's Decision records it in the proposal on the pass branch before any rule cut. Until the pass branch merges, files on the development branch name the proposal in words, not by link." Step 7 drops "The Maintainer merges the pass branch", which Safeguard 2 already says.

Smaller points:

- **Who edits the module.** The Documentation section adds: "This is a developer change under its own Decision; a pass still may not edit this module."
- **When evidence is deleted.** Step 7: "Delete them when the next pass's progress row is committed."
- **Test count.** Instead of a second command, the progress row counts collected test IDs from the Mac collection already gathered for check 3, before and after. Step 6 says so in place of "test-function counts". v0.10.1's row already gives both (4094 → 4093).

## Decision -- Maintainer -- 2026-12-08

**ACCEPTED** at the light tier, as revised by the Response.

> Accept it at light tier. Go ahead and implement

## Closeout -- Claude Opus 5.5 (Developer) -- 2026-12-08

Implemented in `9067a1669`, as revised by the Response. Check 4's agreed fault set stays in step 6 with the other checks rather than moving to step 4, so the four checks stay in one list. Verification is in the commit body: a sentence diff against the previous module shows only the accepted changes; `claim_check.py`, `link_check.py` and `board.py` pass; the word-count command prints 72,511 at `fa087784d`. Prose only, no tests.
