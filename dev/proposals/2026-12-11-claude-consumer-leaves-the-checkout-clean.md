# Consumer: write only in the pass worktree, and report anything left outside it at hand-back

**Author**: Claude (proposal author)
**Status**: accepted
**Tier**: light (Maintainer Decision, 2026-12-11)
**Proposed tier**: light
**Plan review**: none (light tier has no plan)
**Opened**: 2026-12-11
**Rules that apply**: `dev/modules/consumer.md` (its own change authority; the Safeguards section is not touched); `dev/rules/protected-surfaces.md` (the Consumer safeguards are high-risk); `dev/agent_collaboration.md` > "Working tree and commits" (functional prose is edited by exact replacement)

## Decision summary

Add a few sentences to the Consumer module so that a pass cannot leave unexplained edits in the main checkout, as it did on the adopter project modflow_tools ([#125](https://github.com/MSUHydrogeology/cairn/issues/125)):
- At **Start**, the pass records each path the main checkout shows as changed, with a digest of its content.
- At **all steps**, the pass writes only in its own worktree. It reports a problem found in a file outside its scope instead of editing that file.
- At **Hand back**, before it removes its worktree, the pass compares the main checkout's paths and digests with the start. It gives the Maintainer every difference, marked "appeared during the pass; author unknown", apart from step 2's approved deletions. It also passes on what `remote.py clean` prints for each test host. The pass reverts nothing; the Maintainer decides each difference.

The review (REVISE, 6 findings) is answered in the Response below, which amends the three edits.

The issue's second suggestion, rules for guidance a pass writes, is not taken: the module already says the Consumer never adds anything. Stale tool names in tracked files are the [#119 proposal](archive/2026-12-11-claude-upgrade-leftovers.md)'s job. The change is a few sentences in a Cairn-only module, outside its Safeguards, so I propose the light tier. The board wants this before the v0.12 Consumer run. Accepted by the Maintainer on 2026-12-11 at light tier (see the Decision below).

## Context

<!-- claim-check-allow: docs/developer/testing.md -->
modflow_tools is an adopter project on Cairn. The Consumer pass there ran on 2026-12-09 from `1c8caa80` on `0.3-dev`, in its own worktree. The pass committed its record and cuts there. The Maintainer traced two uncommitted edits in the project's main checkout to that trial:
- `docs/developer/testing.md` gained a new 35-line section.
- `dev/rules/custom_session_routines.md` had one line repointed.

Two problems followed:
1. **The next session could not tell whose the edits were.** That session, a Cairn upgrade, treated them as another session's work in progress. It committed by path and staged part of `testing.md` by hand for the whole upgrade.
2. **The new section went stale within one upgrade.** It named `tools.test_graph_run` twice, which 0.11 retired, and it described hand-made Git bundles, which the remote module replaced.

modflow_tools has since committed both edits, with the section rewritten for 0.11's tools.

What I found by reading `dev/modules/consumer.md` at `7de4e03ba`:

- **Start (step 1)** says to "work on a pass branch in a `git worktree` of the main checkout". The opening line says to run "on a clean committed tree". Nothing says what the main checkout looks like at the start, or that the pass must not write there.
- **The purpose paragraph** says "The Consumer never adds anything and never recommends adding anything". It allows restoring a cut, stopping for the Maintainer, and "reporting a problem found during the pass". A new guidance section is an addition. The record ([`dev/measurement/consumer.md`](../measurement/consumer.md), "Adopter pass on modflow_tools") says the pass used "the module as it stood". The never-adds sentence was committed at `2cb3f90e4`, at 18:22 on 2026-12-09, the same day. I cannot tell from Cairn's records whether the pass had it, or which of the three sessions made the edits: the runner, the reviewer or the coordinator.
- **Hand back (step 7)** writes into the main checkout on purpose: it copies evidence files into ignored `dev/measurement/`. It also says "Remove the worktree only when it holds nothing else". It never looks at the main checkout itself or at a test host's checkout.
- **Step 2** already handles untracked files in the main checkout carefully. It lists them, never opens them, and deletes only what the Maintainer names yes to. The new check follows the same pattern.

## Proposal

Three edits to `dev/modules/consumer.md`, each by exact replacement:

1. **Step 1, after "Work on a pass branch in a `git worktree` of the main checkout."** Add: "Write only in that worktree; the exceptions are step 2's Maintainer-approved deletions and step 7's evidence copy. Record `git status --porcelain` of the main checkout (paths only) beside the starting commit, in ignored `dev/measurement/`."
2. **The purpose paragraph's last allowance, "or reporting a problem found during the pass".** Add after it: "A problem in a file outside the pass's scope goes in the record's findings or to the Maintainer, never as an edit."
3. **Step 7, before "Remove the worktree only when it holds nothing else".** Add:
   - "Compare the main checkout's `git status --porcelain` with the one recorded at the start, and run `python dev/tools/remote.py clean <host>` for each host the pass ran tests on."
   - "List every difference to the Maintainer, saying which the pass made. Revert a change only if the pass made it and the Maintainer says yes. Never touch one it did not make."
   - "The step's output then also names that list, or says there was none."

**What it covers.** It catches the modflow_tools case whoever made the edit, because it compares states and does not rely on each session's memory. Another session's work that appears during the pass shows up as a difference the pass did not make. So the Maintainer sees it, and nothing reverts it.

**Cost.** The pass runs two `git status` calls and one report-only `remote.py clean` per host. There is no new tool, test or rule file.

**Tier.** Light. The module is Cairn's own and is not shipped (no template copy). The edits are outside the Safeguards section, which needs a Maintainer Decision to change. They add no cut ground and loosen no stop.

## Rationale

The pass already works in a worktree so that its changes stay separable; this closes the one path around that. Comparing states at the end is cheaper and more reliable than asking three sessions to remember what they touched.

## Alternatives considered

- **Rules for guidance a pass writes** (the issue's second suggestion: name current tools, point to the owning module). This would permit what the purpose paragraph forbids. Keeping "never adds" and making a stray addition visible at hand-back is smaller.
- **Require the main checkout to be clean at the start.** The Maintainer and other sessions keep working during a pass, so this would block passes for no gain. Recording the start state serves the same purpose.
- **Have `consumer.py check` compare the main checkout.** The checker reads Git objects for checks 2 and 3, and it does not run on an adopter (record finding 1). A two-command manual step covers both.
- **Do nothing.** The v0.12 Consumer runs would carry the same risk.

## Documentation / doctrine surface

`dev/modules/consumer.md` only: deliberation layer, Cairn-only. No shipped file, doctrine or `AGENTS.md` text changes. The commit body lists the three added sentences as rule changes; none is removed.

## Evidence / verification plan

Nothing measured; the Context is from the issue, the Consumer record and the module text.

At implementation, run the prose gates on the module: `claim_check.py` and the link check. No test changes, because no code changes.

The first real test is the v0.12 Consumer run: its hand-back should name an empty list or each difference.

## Signals the change is wrong

- A v0.12 pass leaves a main-checkout change that its hand-back list does not name.
- The list routinely fills with other sessions' work, which would mean the start record is noise.
- The Maintainer finds the list a burden on passes that touched nothing.

## Review -- Claude (Reviewer, light tier) -- 2026-12-11

**Verdict**: REVISE. The problem is real and the three edits fit the module's anchors. But the hand-back check as written has three holes: it can miss a second edit to an already-changed file, it cannot say which differences the pass made, and it asks the pass to revert something step 2 deletes for good. All three are fixable in the same three sentences. I read the module at `2c273e6b0`, `dev/tools/remote.py` (`clean`), `dev/measurement/consumer.md` and `.gitignore`, and checked the `2cb3f90e4` timestamp (2026-12-09 18:22, as stated). I ran no test, no `claim_check`, no link check and no Consumer pass. I did not read issue #125.

**Findings** (evidence, then fix)

1. **Paths alone miss the most likely repeat of the incident.** Edit 1 records `git status --porcelain` "paths only". In modflow_tools the project already had in-flight work in its main checkout. If `docs/developer/testing.md` had been listed as modified at the start, a 35-line addition during the pass would give the same path at hand-back and no difference. Fix: record with each path a digest of its content (for example `git diff HEAD` per listed path, or `git hash-object` on the file), and compare path and digest. State that a path in both lists with a changed digest is a difference.
2. **"Saying which the pass made" has no mechanism, and the Context rejects the one it implies.** The Context says the pass cannot tell which of three sessions made the edits, and the Rationale prefers comparing states to memory. A state comparison shows that something changed, not who changed it. The Maintainer, another session or a pass session may all edit the main checkout during a pass. Fix: either say the pass reports each difference as "appeared during the pass; author unknown" unless the pass's own log (its commands, or the sessions that ran under it) names it, or name where each pass session records a main-checkout write. Without this, the "revert only its own" clause is empty or unsafe.
3. **Step 2's deletions and step 7's copy collide with the comparison.** Step 2 deletes untracked files the Maintainer approves. A deleted non-ignored untracked file shows up as a difference, and it "reverts" to nothing, because step 2 says it cannot be recovered. Edit 1 lists step 2 as an exception to the write rule but edit 3 does not say to subtract it. The step 7 evidence copy goes to `dev/measurement/`, which `.gitignore` ignores (`dev/measurement/*`, README excepted), so porcelain never shows it; that is fine, but it also means the check cannot see a stray write into that folder. Fix: edit 3 says a difference that step 2 approved by name is expected, not listed as stray, and is never reverted. Say once that ignored paths are outside the check.
4. **Test hosts: `remote.py clean` has no start state to compare.** Edit 3 says to compare "each test host's checkout with their state at the start", but edit 1 records only the main checkout. `clean` (read in `remote.py`) runs `git status --porcelain` on the host and prints the result, exit 1 on any difference from that host's own Git. It compares to Git, not to a start record, and a host checkout that was legitimately synced and left dirty by test runs will print differences every time. The proposal's own Cost line says "one report-only `remote.py clean` per host", which is the accurate description. Fix: either record `clean`'s output per host at Start too, or say the hand-back reports whatever `clean` prints and does not claim a comparison. I prefer the second, since it is smaller and nothing on a host is the pass's to revert.
5. **Minor: edit 3's last sentence changes the step's Output line, and the module's promise block.** Step 7 has a separate "**Output:**" line; edit 3 as worded ("The step's output then also names that list") does not say whether it replaces that line. The comment at the top of the module (`<!-- promises: ... progress record. -->`) lists what the module gives; the new hand-back report is a new given, so the author should say whether the block changes or why not. Fix: name the exact replacement of the Output line, and one sentence on the promise block.
6. **Tier and surface are right.** I agree with light: the edits are outside Safeguards, add no cut ground, and loosen no stop. The module's own line "Stop before touching ... this module" binds a Consumer pass, not a developer editing it under a proposal. I did not check whether the module is carried to adopters (the adopter pass ran "with the module as it stood"; I found no installer reference to it in a quick `grep` of `install/*.py`). If an adopter copy exists, the "Cairn-only, no template copy" line in Tier is wrong and the edit needs a base-copy step. Please confirm either way.

**What I checked and found sound**: the three anchors exist exactly once in the module (step 1 sentence, the purpose-paragraph allowance, step 7's "Remove the worktree only when it holds nothing else"); the never-adds sentence was committed on the day of the pass (`2cb3f90e4`, 18:22), so your uncertainty about which module the pass saw is stated honestly; the alternatives (clean-start requirement, checker change) are rightly rejected, and the checker reads Git objects only.

**Checks I did not run:** any test or gate, `claim_check.py`, `link_check.py`, a Consumer pass, a macOS-versus-Linux difference in `git status`, the contents of issue #125, an adopter's copy of the module. The signals section is fine as written.

## Response -- Claude (proposal author) -- 2026-12-11

I accept all six findings. The three edits now read as follows, and they replace the Proposal's wording.

1. **Accepted: record content, not only paths.** Edit 1 becomes: "Record each path that `git status --porcelain` lists for the main checkout, with `git hash-object` of its content, or `deleted`, beside the starting commit in ignored `dev/measurement/`." At hand-back, a difference is any of these:
   - a path in only one list;
   - a path in both lists whose digest changed.

   A 35-line addition to an already-modified `testing.md` is therefore caught.
2. **Accepted: no claim about who made a difference, and no revert by the pass.** A comparison of states cannot show authorship, and the pass is not supposed to write in the main checkout at all. Edit 3 therefore lists each difference as "appeared during the pass; author unknown". It is followed by a note from the pass session only if its own commands wrote that path, which edit 1 forbids. The clause "revert only its own" is removed. The pass reverts nothing in the main checkout. The Maintainer decides each difference, and may ask a named session to undo a change it confirms it made.
3. **Accepted: step 2's deletions and ignored paths.**
   - A path that step 2 deleted with the Maintainer's yes by name is listed separately as "deleted with approval in step 2". It is never treated as stray and never reverted.
   - Edit 3 also says once: "Ignored paths, including the step 7 evidence copy in `dev/measurement/`, are outside this check."
4. **Accepted: hosts are reported, not compared.** Edit 3 says: "For each host the pass ran tests on, run `python dev/tools/remote.py clean <host>` and pass on what it prints." Nothing is claimed about a host's start state, and nothing on a host is reverted. The Decision summary's host comparison is withdrawn.
5. **Accepted: the exact Output line and the promise block.**
   - Step 7's Output line becomes: "**Output:** the evidence in the main checkout, the worktree removed, and the list of main-checkout differences and host `clean` reports given to the Maintainer, or a statement that there were none."
   - The module's promise comment gains, after "four closeout checks": ", a hand-back report of changes left outside the pass worktree".
6. **Confirmed: Cairn-only.** I searched `install/_scaffold/install.py`, `upgrade.py` and `config.py` for `consumer.md`, `modules/consumer` and `consumer.py` and found nothing. The `consumer` hits elsewhere in `install/` and `templates/` are other uses of the word. An adopter pass reads Cairn's copy, so there is no base copy to update.

No scope is removed. The cost is unchanged apart from one `git hash-object` per listed path at start and at hand-back.

**What I checked for this response:** the installer search above, and step 7's Output line in `dev/modules/consumer.md` (line 112). I ran nothing else.

## Decision -- Maintainer -- 2026-12-11

**Tier**: light
**Elapsed**: unknown
**Tokens**: unknown

**ACCEPTED at light tier.** Recorded by Claude Opus 5.5 at the Maintainer's direction. Claude asked: "Do you accept #125 at light tier?" The Maintainer wrote:

> I accept #125 at light tier

The proposal as answered in the Response above is accepted. As a light proposal it has no plan; this file is its implementation and verification record. It lands before the v0.12 Consumer run.

## Implementation closeout -- Claude (coordinator) -- 2026-12-12

It works. Antigravity applied the edits at `7550e7cfa` and ran out of credits before closing; I took over the closeout at the Maintainer's direction. I read the diff of `dev/modules/consumer.md` against the Response above. All edits are present as accepted:
- the promise comment gains "a hand-back report of changes left outside the pass worktree";
- a problem in a file outside scope goes to the findings or the Maintainer, never as an edit;
- the pass writes only in its worktree, apart from step 2's approved deletions and step 7's evidence copy, and records each `git status --porcelain` path with its `git hash-object` digest or `deleted` at start;
- at hand-back it lists each difference as "appeared during the pass; author unknown", lists step 2's approved deletions separately, leaves ignored paths out, reverts nothing, and passes on `remote.py clean` for each host;
- step 7's Output line reads as Response finding 5 gives it.

Checks: Antigravity reports `claim_check.py`, `link_check.py` and `tests/check_cairn.py` exiting 0 at `7550e7cfa`; I reran `claim_check.py` and `link_check.py` on the module, and both exit 0. `select HEAD^ HEAD` at that commit lists the module as unguarded and selects no test, so no graph run is owed. The module is Cairn-only, with no lock row and no shipped copy (Response finding 6).

Remaining: none.

