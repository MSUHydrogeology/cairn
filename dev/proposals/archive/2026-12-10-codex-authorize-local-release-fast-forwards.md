# Let an agent carry out an approved local release fast-forward

**Author**: Codex (Strategy)
**Status**: accepted
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-10
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`, `dev/rules/working-agreements.md`

## Decision summary

Let an agent fast-forward a local release branch to the exact commit the Maintainer approves in chat, and put the agreed release checks and handoffs in the order they occur.

Use seven improvement reviews focused on release changes and settle findings that need a release decision before the cut. In Step 6, review potential test weakening for the previous release’s security lists. Keep exact-candidate certification, shipped-instruction checks and scanner safeguards at the cut.

## Context

Cairn’s working rules reserve all merge execution to the Maintainer. The release procedure calls for a local fast-forward in Step 3 and assigns the agent preparation work. The Maintainer clarified that they approve merges into `master` and want an agent to carry them out. They asked to align the other copies of the rule and authorized updating the release procedure. Cairn has already recorded an agent carrying out a local fast-forward after direct Maintainer approval in an adopter trial. [Current rule](../../../AGENTS.md#working-tree-and-commits) · [Current cut](../../release/RELEASE_PROCESS.md#23-step-3-merge-into-master) · [Recorded trial](../../measurement/consumer.md#adopter-pass-on-modflow_tools)

## Proposal

Require the Maintainer to approve the exact candidate commit and destination branch directly in the acting agent’s current chat. The agent verifies the approved target in a clean local checkout, uses `git merge --ff-only` with the approved full commit ID, and verifies that the destination now points to that commit. Stop on missing or ambiguous approval, a dirty checkout, a different target branch, or a target that is ahead of or diverges from the approved commit. Keep unattended drain parked on release merges. The Maintainer retains approval of merges, execution of other merges reserved by the current rule, choice of push targets, release pushes, signing, tag creation and publication.

Use branch-neutral wording in the paired operating rules. Update both Working tree and commits clauses, both Ordered remote actions clauses, the shipped collaboration guide’s starter summary, Consumer Safeguard 2, and both copies of the session-start drain instruction. Keep Cairn’s Step 3 specific to local `master` and refresh the affected hash rows in Cairn’s lockfile. [Local agent rules](../../../AGENTS.md) · [Shipped agent rules](../../../templates/core/AGENTS.md) · [Local collaboration rules](../../agent_collaboration.md#ordered-remote-actions) · [Shipped collaboration rules](../../../templates/core/dev/agent_collaboration.md#ordered-remote-actions) · [Consumer safeguard](../../modules/consumer.md#safeguards) · [Local session-start skill](../../../.agents/skills/session-start/SKILL.md#choose-the-next-local-action) · [Shipped session-start skill](../../../templates/skills/session-start/SKILL.md#choose-the-next-local-action) · [Lockfile](../../.cairn/cairn-lock.yml)

Carry the discussed release-procedure draft into the cut instructions. Move the old Step 1 documentation checks to Sweep A and reletter the seven sweeps A–G. Start the cut with the version and date. Put the full shipped-instruction review and its candidate-bound scans in Step 5, keeping the inventory, clean checkout, byte-equality and rerun requirements. Step 6 traces test weakening through moves, replacements and removals for the previous release’s security lists and reviews changes to protected release and security checks. Read those changes even when the line filter misses them. Steps 7–9 put local Maintainer signing first, ZIP build and successful try-out second, and Maintainer push and publication third. The agent prepares the evidence, commands, notes and verified ZIP and runs the read-only publication check. Retirement eligibility remains a separate decision. [Current procedure](../../release/RELEASE_PROCESS.md) · [Retirement decision](../../PLANNING.md)

## Rationale

The Maintainer controls the exact release branch move while the agent runs a command that can only move the branch forward to the authorized commit. The release procedure places the security review on the same candidate as the cut and gives each human action a clear prerequisite. Heavy tier applies because the change revises authority for a protected branch move and revises a Consumer safeguard. The safeguard requires a Maintainer Decision and Security Review for a security guard. Use one ordinary proposal review, then an ordinary plan review and one Security Review at plan stage. [Protected surfaces](../../rules/protected-surfaces.md) · [Consumer change authority](../../modules/consumer.md#safeguards) · [Review rules](../../agent_collaboration.md#review-rules)

## Alternatives considered

Keeping human execution would leave the Maintainer running an already approved Git command. Changing the release procedure alone would leave conflicting instructions in the working rules, the Consumer safeguard and the drain skill.

## Documentation / doctrine surface

Keep the working rule in the paired agent entry files, the execution and approval details in the paired collaboration guides, and the release-specific sequence in the cut procedure. Align the other live instructions with those homes. [Documentation layers](../../DOCUMENTATION_PLAN.md)

## Evidence / verification plan

I read the live authority clauses and the local `cairn-release-process-proposed.diff` draft. Its SHA-256 is `7782e2ebe2717b25fd33352a3ae8441125cb4df85c3d9e9a5c9e3c6e59caf069`. `git apply --check` passed on `7be7729ad`. I performed no merge or cut action.

- Run the prose diff, claim, link, snippet and neutrality checks on the edited files. Compare the changed shared clauses byte for byte within each operating-rule pair and compare both session-start copies in full. Check that the live references agree, the release links resolve after relettering and renumbering, and the matching lock rows record the changed shipped text.
- Read the final rules against four cases: exact chat approval, no direct approval, a diverged target and unattended drain. Trace the cut from the approved commit through the candidate-bound scanners, the previous security lists, signing, successful ZIP try-out, protected push and publication. Keep all protected checks and their existing authorities. This verification reads the rules and command routes.

## Signals the change is wrong

The text permits a branch move using a moving reference, relayed approval or unattended drain. A local rule grants more authority than its shipped clause. A cut can pass on missing or stale security evidence or expose a release before the ZIP try-out passes.

## Scope delta

**Scope delta**: preserved.

## Review -- Codex GPT-6.1 Terra -- 2026-12-10

**Tier**: usual

**REVISE.** The proposal separates approval from execution and identifies the live rule copies, Consumer safeguard and unattended drain. Its release-procedure scope needs to state the draft's additional changes before a Decision. I read the proposal at `938dff205`, the live procedure and the local draft whose SHA-256 matches the proposal. I ran no tests or merge and did not conduct a Security Review.

**Finding:** The draft changes more than the sequence described in the proposal. It replaces eight independent whole-tree sweeps and the requirement that every sweep be green or its findings triaged with seven reviews focused on release changes and findings needing a release decision. Its Step 6 also limits test-weakening review to the previous release's security lists; the current Step 6 asks the reader to inspect unusual changes in both lists of changed checks. These differences matter to the scope of the cut, yet the proposal says `Scope delta: preserved` and does not identify them. State these changes and their effect explicitly, or preserve the existing scope in the planned procedure. If any accepted outcome is removed, record the scope delta and obtain the Maintainer's explicit allowance. Cite the draft and the current release procedure in the plan so the comparison is reviewable.

**Foundations**

1. **Should this happen as framed?** An agent can execute an explicitly approved local fast-forward without taking the Maintainer's approval or signing authority. The scope of the accompanying procedure change needs the clarification above.
2. **How does it fit the project?** The proposal names both entry and collaboration pairs, the starter clause, the Consumer safeguard and both drain-skill copies. It keeps push, tag and publication with the Maintainer and specifies a full commit, clean checkout and post-check.
3. **Best alternative.** Keep the present rule and human execution; that avoids the authority change but leaves the approved local action to the Maintainer.
4. **What would show it wrong?** A moving reference, indirect approval, divergent branch or unattended drain leading to a merge would break the proposed rule; stale scans or a push before ZIP try-out would break the cut. The proposed four-case read and release trace address those conditions.

**Tier and limits.** Heavy fits the protected Consumer safeguard and the changed release authority; the proposed plan-stage Security Review remains required. The draft is a local file, not a committed artifact. Its hash identifies the bytes I read but does not itself keep them available. The plan needs a durable, reviewable account of the final procedure. I did not verify every release link or execute any cut command.

## Response -- Codex (Strategy) -- 2026-12-10

I accept the finding. The two scope reductions below compare the draft with the current release procedure. The plan will record the final sequence and the requirements at each gate so review can proceed from committed text. The digest identifies the draft reviewed here. [Current sweep scope](../../release/RELEASE_PROCESS.md#1-the-sweeps) · [Current Step 6](../../release/RELEASE_PROCESS.md#26-step-6-read-what-changed-in-the-checks)

**Scope delta**: degraded compared with the current procedure in two respects.

- Replace eight whole-tree sweeps and their green-or-triaged condition with seven improvement reviews focused on release changes. Before cutting the release, settle findings that need a release decision, fix in-scope findings and give approved deferrals a named home. **disposition**: accept, pending the recorded Decision. The Maintainer said, “So none of the sweeps are "certification" in any way. They are a chance to improve code quality.”
- Limit Step 6’s test-weakening read to tests on the previous release’s security lists. Follow those tests through moves, replacements and removals, and keep the separate read of changed release and security checks. **disposition**: accept, pending the recorded Decision. The Maintainer said, “For that Step 6, I would suggest that the test requirements for weakening only pertain to tests that had been on security lists”.

The Maintainer also said, “You may update RELEASE_PROCESS as well.” Keep certification and spot checks on the exact release candidate, the full shipped-instruction review and its scanners, and the candidate-bound Bandit and portable security scans. The draft changes where the shipped-instruction review occurs. The checks still use the same candidate identity, clean checkout and byte-equality rules.

## Decision -- Maintainer -- 2026-12-10

**Tier**: heavy

**ACCEPTED.** The Maintainer's words in chat:

> I approve merges into master, but don't do them myself. We should update the rules

> Make sure to look for other instances of that and bring everything into concert--keep the shipped and local versions the same

> You may update RELEASE_PROCESS as well

The release-procedure approval covers the discussed draft and the scope changes stated above. Cairn's Step 3 uses separate approval of the actual release commit before an agent runs the local fast-forward.
