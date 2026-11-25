# Tighten Cairn's working guidance

**Author**: Terra (ordinary proposal author)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy — the work changes the installed layout and guidance governing authority.
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-24
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/conventions.md, dev/rules/working-agreements.md, dev/rules/planning-board.md
**In brief**: Give each role a shorter route through Cairn's rules and carry the agreed working guidance to adopters.

## Decision summary

Cairn's entry and record templates repeat guidance, while some rules and model guidance remain Cairn-only. For v0.9, give operators and developers their own short routes, copy skills, block symbolic links throughout Cairn's own repository, simplify the templates, and ship the agreed board and model guidance. State when an agent may carry out a Maintainer's instruction or delegated decision, and close an issue in the plan that finishes it. This changes installed files and upgrade behavior; implementation must preserve existing safeguards and adopter changes. The Maintainer decides the exact boundary of delegated decisions and whether an ordered push may be executed by an agent; the recommendation is a specific, recorded delegation, not a general transfer of authority. Meter-based retirement of manual token fields remains conditional on real-use evidence and the existing private-source opt-in; if that evidence is unavailable or insufficient, keep the fields and report the gap.

## Context

The Step 3 rows in `dev/PLANNING.md` name these outcomes. `RULES.md` routes Cairn's work today; `dev/rules/planning-board.md` contains the standing direction to close issues when development completes. The model mapping in `dev/.cairn/model-selection-mapping.yml` has four tiers; the shipped model-selection module and stub need the same tier framework. `dev/tools/session.py` describes skills fan-out and its ignore-file seed. The archived meter plan records that real-use comparisons and token-field retirement remain unmeasured and require private-source opt-in. The accepted Consumer proposal is separate; its suggestion of a test ladder and expiring rules is not itself authorization for either mechanism.

## Proposal

Develop these v0.9 outcomes on the Step 3 branch while the reviewed Step 2
candidate awaits terminal approval. Plan each independently finishable
outcome with its existing review obligations. Signing remains release work.

The Maintainer directed this order in chat on 2026-11-25: "So we can just
continue with Step 3".

1. Make the entry file smaller and route by role: retain universal bright lines and exact stop conditions there, put operation in an operator page and development in a page under `dev/`, and retire root `RULES.md`. Inventory each current rule and its destination before moving it; preserve its force and a working route for each role. Retire Cairn's tracked vendor wrapper in favor of the same wrapper convention offered adopters.
2. Replace Cairn-created skill links with copies across supported harnesses. Keep one source of truth and refresh copies safely during upgrades and session start. Preserve local changes. The Cairn checkout currently has a local `.claude/skills` link. Before replacing an existing link, check its parent paths without following links, verify its supported harness location and canonical target, and establish Cairn ownership from the installation record. If legacy records cannot establish ownership, preserve the link. The repository check still fails on it. Record the checkout owner's separate wait for proof of ownership, authorization to migrate or removal by that owner. No automatic exemption or deletion is allowed. Remove the session-start ignore-file edit when no longer needed. Make symlinks and Windows junctions a blocking error across Cairn's own tracked tree and working checkout, outside Git metadata. Check Git entry types even when checkout settings render a symlink as a regular file, and inspect local entries without following links. Use existing local and release checks as the enforcement points. Adopter upgrades use the copy mechanism and preserve adopter-owned files; this proposal sets the repository-wide rule for Cairn itself. Define and verify behavior on macOS, Linux and Windows.
3. Give each proposal and plan one human-facing summary, while retaining whatever compact board field its reader requires without repeating the substance. Update templates, board readers and documentation together. In plan disposition, close an issue when the plan completes its work, with evidence of closure; an unavailable issue service is a separately owned wait, not a reason to claim closure.
4. The Maintainer may expressly delegate execution of a push or remote handoff cleanup for a named actor, exact refs or artifacts, and stated limits. The Maintainer chooses what to push. Re-anchoring, signing and merging remain Maintainer actions. A Decision remains the Maintainer’s unless the accepted Decision explicitly names a delegable class and narrow limits. Preserve every existing gate and record the delegation before acting. This proposal leaves the selection of any delegable class to the Maintainer.
5. Carry the applicable planning-board rules and four model tiers, including frontier task mappings, to the installed guidance and stub. Keep adopter-specific model choices configurable and maintain vendor neutrality in shipped doctrine. Reconcile existing installations through the supported upgrade path.
6. Compare real v0.9 meter closeouts with the existing authorized sources only after the required private-source opt-in. If the comparison establishes adequate coverage and accuracy, replace manual token fields with the meter-derived record; otherwise retain them and surface the evidence gap. Preserve elapsed-time reporting and unknown values where evidence is missing.

No new test ladder, automatic rule expiry or other process is proposed. Local measurements and the Consumer have their own proposals.

## Rationale

A short entry point makes the right instructions easier to find; role pages avoid making operators load development procedure. Copies avoid link-specific setup. A single summary and timely issue closure reduce repeated work, while explicit delegation prevents an instruction to act being mistaken for authority to decide.

## Alternatives considered

Keep the current routes and wrappers. This avoids migration, but leaves duplicate summaries, link maintenance and the gap between Cairn's own board and model guidance and what adopters receive. An automatic expiry for new rules would add a process before evidence shows it is needed.

## Documentation / doctrine surface

Universal prescriptions belong in `AGENTS.md`; role-specific procedures belong in the operator and development routes; plans and proposals remain in `dev/`; descriptive documentation belongs in `docs/`. Update corresponding installed templates, upgrade and install records, and the lifecycle skills together. Preserve the published methodology's existing authority and review requirements when changing its descriptions.

Proposed paths:
- `OPERATOR.md` — role-specific operating route.

## Evidence / verification plan

Inventory current rules and show where each goes, including Maintainer-only actions and refusals. Compare installed and upgraded trees with a fresh install, including locally modified skills and each supported platform. Show that board summaries remain readable, completed issues have closure evidence, and the shipped tier guidance matches the agreed framework. Record the comparison's coverage and limits; a missing rule, lost local edit, unauthorized action, or false meter attribution falsifies the outcome.

### Tests required

Reuse affected install, upgrade, session, board and model-selection checks; add only a public-behavior check where existing coverage cannot expose a changed promise. Exercise copy refresh with a locally modified destination and a supported upgrade. Use disposable fixtures for the repository rule: a plain tree passes, a tracked symlink fails even when checked out as a file, and an untracked symlink or native Windows junction fails without opening its target. A link at the supported location and target without verified ownership remains in place, and the repository rule still fails. Show that an order covering one ref grants no authority over another ref or over signing.

### Examples / smoke checks

Run the prose-integrity gate and relevant scaffold summary, dry-run and manifest checks. Follow the operator and developer routes from a fresh install and check the plan-to-issue closure path using a safe example.

#### Security preflight

1. Skill source, installed copies and local edits come from the project and its harness configuration; upgrade reads existing adopter files. The target tree can therefore supply input to the overwrite decision.
2. Use existing containment and upgrade negative controls; the plan must demonstrate a modified skill is preserved and a path escape is rejected. No new check has yet been run.
3. The implementation plan must name the exact install and upgrade commands, selected inputs and adopter-facing promise, then demonstrate they agree; these are not established by this draft.
4. An unreadable, conflicting or unsafe destination must stop the affected copy, preserving local data and granting no additional authority.
5. A malicious actor who can edit an accepted skill source can still supply harmful instructions; copying does not authenticate its content.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

A role cannot find a required rule, an upgrade loses an adopter edit, summaries still repeat the same content, issue closure is asserted without evidence, or the guidance permits an action beyond its delegation.

## Scope delta

**Scope delta**: preserved.

## Assurance path

**Assurance path**: high-assurance. The proposal changes the install contract, skill copies and authority guidance.

**Elapsed**: unknown. **Tokens**: unknown.


## Review -- GPT-6.1 Terra -- 2026-11-25

Reviewed commit: `31e7046db8c578af2a356b7c764f97c8a06e8452`

**Tier**: usual
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: about 3 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Role routes and preserving safeguards address the stated problem, but the link migration and repository rule conflict. -- Proposal 1–3.
2. **Best alternative.** Keep current links until a safe migration is established; this avoids removing an unowned link but leaves the requested no-link outcome incomplete. -- Proposal 2.
3. **What would show it wrong?** A lost local edit, unowned link removed, or required link check wrongly passing would falsify it. -- Tests required.

**Blocking.** Proposal 2 requires every local symlink or junction to fail the repository check, yet preserves a supported legacy skill link when ownership is unprovable. That preserved link makes the required check fail. Specify its fail-closed disposition and separately owned migration wait, without silently exempting it or authorizing removal. Distinguish a preserved unresolved link from a completed no-link outcome.

**Rules weakened or lost?** The proposed inventory requires each existing rule and its force to remain; the actual comparison is still implementation evidence. Consumer rule comparison remains separate from summary and closeout work.

**Coverage.** Static read of both proposals, template, board and session skill handling. No tests, implementation or Security Review.

## Review -- GPT-6.2 Sol -- 2026-11-25

**Reviewed commit**: `31e7046db8c578af2a356b7c764f97c8a06e8452`
**Tier**: Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

1. **Should this happen as framed?** Yes, with an explicit delegation ceiling. Verified ownership and no-follow parent checks protect the skill migration in Proposal item 2.
2. **Best alternative.** Keep the existing Maintainer-only signing and merge authority and describe precisely what execution can be delegated. See `RULES.md`, line 10.
3. **What would show it wrong?** A canonical target alone authorizes replacement, or a push instruction authorizes another ref or signing. See Proposal items 2 and 4.

**Blocking.** The phrase “without the corresponding authority” leaves the ceiling open. Replace item 4's recommendation with:

> The Maintainer may expressly delegate execution of a push or remote handoff cleanup for a named actor, exact refs or artifacts, and stated limits. The Maintainer chooses what to push. Re-anchoring, signing and merging remain Maintainer actions. A Decision remains the Maintainer’s unless the accepted Decision explicitly names a delegable class and narrow limits. Preserve every existing gate and record the delegation before acting.

Add under Tests required: “Show that an order covering one ref grants no authority over another ref or over signing.”

**Coverage.** Static read of scope, proposal template, and the existing authority rule. The wording above preserves the remaining authority restrictions. No tests or implementation review.


## Response -- Codex (coordinator) -- 2026-11-25

Usual blocking finding accepted. A legacy skill link of uncertain ownership stays
in place, fails the repository check and is a separately owned migration wait.
The checks distinguish an unresolved link from a completed migration.

Security blocking finding accepted. Item 4 now names the exact delegation
ceiling. The focused example checks that a single-ref order grants no other
ref or signing authority. The Consumer comparison remains on its own row.

**Elapsed**: unknown. **Tokens**: unknown.

### Withdrawn / superseded commitments

The open-ended authority phrase is replaced by the named limits above.


## Decision -- Maintainer (scribed by Codex) -- 2026-11-25

**Tier**: heavy

**ACCEPTED.** Chat, 2026-11-25.

> Yes I accept it with your recommendations.

The accepted delegation applies to a named agent executing a specific push
already chosen by the Maintainer or cleaning up a specific remote handoff
the Maintainer has authorized. Record the actor, action, exact refs or
artifacts, and limits before execution. The Maintainer retains Decisions,
signing, re-anchoring, and merging.

**Elapsed**: unknown. **Tokens**: unknown.
