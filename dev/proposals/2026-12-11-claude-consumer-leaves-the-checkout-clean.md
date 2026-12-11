# Consumer: write only in the pass worktree, and report anything left outside it at hand-back

**Author**: Claude (proposal author)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: none (light tier has no plan)
**Opened**: 2026-12-11
**Rules that apply**: `dev/modules/consumer.md` (its own change authority; the Safeguards section is not touched); `dev/rules/protected-surfaces.md` (the Consumer safeguards are high-risk); `dev/agent_collaboration.md` > "Working tree and commits" (functional prose is edited by exact replacement)

## Decision summary

Add three sentences to the Consumer module so that a pass cannot leave unexplained edits in the main checkout, as it did on the adopter project modflow_tools ([#125](https://github.com/MSUHydrogeology/cairn/issues/125)):
- At **Start**, the pass records which paths the main checkout already shows as changed.
- At **all steps**, the pass writes only in its own worktree. It reports a problem found in a file outside its scope instead of editing that file.
- At **Hand back**, before it removes its worktree, the pass compares the main checkout and each test host's checkout with their state at the start. It gives the Maintainer every difference and says which ones it made. It reverts only its own, and only on the Maintainer's yes.

The issue's second suggestion, rules for guidance a pass writes, is not taken: the module already says the Consumer never adds anything. Stale tool names in tracked files are the [#119 proposal](2026-12-11-claude-upgrade-leftovers.md)'s job. The change is a few sentences in a Cairn-only module, outside its Safeguards, so I propose the light tier. The board wants this before the v0.12 Consumer run.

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
