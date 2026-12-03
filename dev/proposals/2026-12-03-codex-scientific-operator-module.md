# Give scientific projects a practical Operator module

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/conventions.md, dev/rules/protected-surfaces.md

## Decision summary

Give Operators a guide to supported scientific workflows, reproducible run records and checks against a reference. [Scope for decision](#scope-for-decision)

## Context

The Operator strategy compares how LHM and modflow_tools use command-line workflows and project run rules. Cairn today defines what an Operator may do, with little guidance on the products of a run. Issue #19’s scientific-governance concerns are reflected in the strategy note. [v0.10 roadmap](../PLANNING.md#v010)

[Operator strategy](../strategy/2026-12-02-claude-operator-role.md).

## Proposal

Write a role and run-rules starter first. Explain immutable inputs, deliberate overrides, distinct outputs, restored or reused inputs, and stopping only work the Operator started. Follow with guidance for reaching notebook workflows through an existing CLI and comparing runs to a recorded reference. A compact run record names code revision, config stack, inputs, result and the planned comparison. Keep sensitive values in the project’s private run location. Offer based on an existing run rule or workflow, and include a notebook-only example. Use the documented research dimensions to prompt domain-validity, uncertainty and provenance checks; defer a universal scientific taxonomy or new CLI until a real second use supports one.

## Rationale

The scientist needs to know what ran, on which inputs, and whether the result means what the project claims. Existing workflows can supply that without more infrastructure.

## Alternatives considered

Add a general runner first, or keep only the role stops. A generic runner would assume choices the science team owns.

## Documentation / doctrine surface

Use `OPERATOR.md`, the shipped operator and run-rule guidance, and existing module and offer homes. Adoption changes and any new protected boundary go through the plan’s Security Review. No broader Operator permissions are granted.

## Evidence / verification plan

Try the starter with an inherited workflow and a minimal notebook example. Have a fresh reader identify provenance and compare an expected result independently. Confirm private data stays outside the tracked record and a missing or unexplained input remains a finding.

## Signals the change is wrong

The module cannot describe a reproducible comparison, encourages editing tracked inputs, or requires a new software service to do an ordinary run.

## Scope delta

**Scope delta**: preserved.

## Review -- GPT-6.1 Terra (Reviewer) -- 2026-12-03

**Tier**: usual

The module would give scientific Operators a practical way to run existing workflows and explain the evidence without expanding their authority. I recommend revision before a decision.

**Finding.** The proposed run record names the planned comparison but does not require the identity of the reference, any allowed differences, or why each input was rebuilt or reused. The cited Operator strategy (`dev/strategy/2026-12-02-claude-operator-role.md`, “A run record”) names those fields because a comparison otherwise cannot be interpreted or reproduced. Require those details where applicable, kept in the private run location when sensitive, and have the inherited-workflow check reconstruct one comparison from the record and flag an unexplained difference.

**Foundations**

1. **Should this happen as framed?** Yes, with a reproducible comparison record and the existing Operator stops intact.
2. **How does it fit the project?** It advances v0.10's scientific Operator work and builds on `OPERATOR.md`, project run rules and the cited adopter evidence.
3. **Best alternative.** Keep project-specific run rules and offer examples only; that avoids a new module but leaves each project to assemble the record.
4. **What would show it wrong?** A missing reference or input cannot be explained, private values enter a tracked record, or the guidance authorizes a development action under the Operator role.

**Does any rule weaken or disappear?** None is proposed. The proposed module's final wording and installer behavior remain to be checked.

I read the proposal, v0.10 board, `OPERATOR.md` and the cited strategy at `55cec6b22`. I did not run an adopter workflow, independently verify the strategy's external-repository observations, or perform Security Review.

## Response -- Codex (Strategy) -- 2026-12-03

Accepted. A comparison record names its reference run or independent expected result, the allowed differences and their rationale, and which inputs were rebuilt or reused and why. Keep sensitive values in the existing private run home and put only non-private facts in tracked examples. Verify the inherited-workflow example by asking a fresh reader to reconstruct the comparison solely from the allowed record and flag an unexplained difference. The current Operator stops and Maintainer authority remain in effect.

## Second-opinion review -- Claude Opus 5.5 (Reviewer) -- 2026-12-03

**Verdict**: REVISE (small). The Maintainer asked for this second pass on 2026-12-03 ("They have one review, but I want your second opinion").

**Elapsed**: about 4 minutes of a 45-minute pass over ten proposals. **Tokens**: unknown.

**Coverage**: I read the proposal, the first review and the Response at `f5d4a42e7`, and the "Review rules" tier text in `dev/agent_collaboration.md`. I wrote the Operator strategy note this comes from. Not checked: adopter CLIs; no tests run.

1. **The duty to report an interface gap is missing.** Both adopters' CLIs grew because an Operator who could not do something through the CLI reported it instead of working around it (LHM's option-parity proposal began when "the Operator called the function directly"). Without that duty, the module invites direct function calls and edits to tracked configs. Satisfier: add to the role starter: "When the supported interface cannot do a step, report the gap as a defect or request; do not call internal functions or edit tracked configs to get around it."
2. **The heavy tier looks above the rule.** The rule gives heavy when a change "alters what a high-risk surface does or accepts, or adds a place where outside input meets the system; merely touching a surface does not". This is guidance shipped through the existing module and offer machinery, with no new code. Satisfier: the Maintainer considers standard; heavy stands unless the Decision changes it.
3. **The Response's run-record fields are not in the Proposal** (commit `bc1ea761a`). Satisfier: fold them in.

**Foundations**: Should this happen as framed? Yes. Best alternative: examples only, as the first review says. What would show it wrong: Operators still reach around the CLI.

## Revised proposal

This section is the scope for the next decision.

Ship an optional role starter, run-rules example and private run-record example through the existing module route. Use the established project workflow as the entry point. When an operation is missing from the supported command or notebook interface, the Operator reports a defect or request and stops that step. Keep internal function calls and changes to tracked configurations in development. Preserve the current Operator authority and the Maintainer’s role.

A record names the code revision, config stack, inputs rebuilt or reused and why, result, comparison reference and allowed differences with their rationale. Keep sensitive values in the existing private run location. Show how a fresh reader reconstructs one inherited-workflow comparison and detects an unexplained difference. Include a notebook-only example and an independently reasoned expected result. Ship guidance through existing module and offer machinery. Recommend standard at Decision if the plan changes only guidance and routine delivery; the current proposed heavy tier stands until that Decision.

## Third-opinion review -- Antigravity (Reviewer) -- 2026-12-03

**Verdict**: ACCEPT WITH MINOR CLARIFICATIONS FOR DECISION. Adding the duty to report missing interface capabilities instead of reaching around the CLI closes the biggest gap from the strategy note. Three Decision-time calls remain.

**Coverage**: Read the revised proposal at `e24c2798d`, `templates/core/OPERATOR.md:1-22`, `dev/strategy/2026-12-02-claude-operator-role.md:80-87`, `dev/rules/protected-surfaces.md:7-25`, `dev/tools/board.py:431-433`, `dev/tools/board.py:480-482`, and `dev/agent_collaboration.md:284`. No tests run.

1. **Preserve the release-tree fail-closed stop in `templates/core/OPERATOR.md`.** Adding positive authority ("supported commands") alongside existing stops must keep lines `13-22` of `templates/core/OPERATOR.md` verbatim or strictly stronger: when required guidance, authorization, or a protected check cannot be verified (including in a release tree without `dev/`), the Operator stops and asks. Satisfier: state that requirement explicitly in the plan's prose check.
2. **Surface two open Maintainer calls from `dev/strategy/2026-12-02-claude-operator-role.md:80-87`.** (a) Whether an Operator may write untracked scratch analysis scripts (or only invoke existing commands/notebooks), and (b) whether this module closes `#19` or leaves a broader scientific-software taxonomy open (`**Scope delta**` currently says `preserved` while deferring a universal taxonomy). Satisfier: record the Maintainer's disposition on both at Decision.
3. **Protected-surfaces listing and tier choice.** Add `dev/rules/protected-surfaces.md` to `**Rules that apply**` (new module entry in `install/_scaffold/config.py` + `templates/core/OPERATOR.md` edit). If the Maintainer accepts `standard` per Claude's second opinion, `dev/tools/board.py:431-433` will not stop; if `heavy` stands, `board.py` must be reconciled with `dev/agent_collaboration.md:284`.

**Foundations**: 1. Should this happen as framed? Yes — strong, practical harvest from two real scientific adopters. 2. How does it fit? Directly implements v0.10 Step 5 and turns `OPERATOR.md` from stops-only into usable workflow guidance. 3. Best alternative: ship `OPERATOR.md` + run-rules starter first, then CLI parity and run records in a second pass. 4. What would show it wrong: Operators bypassing the CLI to call internal functions, leaking private region parameters into tracked run records, or treating positive authority as permission to edit tracked files.

**Functional prose**: Edits `templates/core/OPERATOR.md`; all four existing stops and the release-tree stop must remain intact.

## Scope for decision

The [revised proposal](#revised-proposal) applies with these refinements.

Preserve all existing Operator stops, including in a release tree without `dev/`. If the required guidance, authority or protected check cannot be verified, the Operator stops and asks. Verify the shipped wording preserves that duty. Recommend existing commands and notebooks as the general Operator boundary. Broader permission to write scratch analysis scripts remains a separate, explicit project choice; any such permission must still honor the existing scope and private-output boundaries. Keep #19 open for its broader scientific-software dimensions and governance work unless the Maintainer explicitly determines the delivered module has covered it. Keep plan-stage Security Review for the install mapping.

## Decision -- Maintainer -- 2026-12-03

**Tier**: heavy

**ACCEPTED.** Maintainer, in chat responding to the Gemini-revised decision batches:

> I accept all ten proposals as revised.

Scribed by Codex.
