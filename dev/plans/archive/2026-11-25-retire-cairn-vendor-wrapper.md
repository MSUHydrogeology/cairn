# Plan: Retire Cairn's tracked vendor wrapper

**Source proposal**: dev/proposals/archive/2026-11-24-terra-step3-tightening.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-25
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Build summary

Remove the tracked Claude wrapper from Cairn's own checkout and record the retirement with the same command adopters use.

The shared entry stays in AGENTS.md. A client that needs a wrapper can keep a local, regular wrapper that imports that entry.

## Source proposal

Complete the self-hosted wrapper part of item 1 following the guarded skill-copy transition in item 2. The shipped vendor wrapper remains available to adopters.

## Scope

In the Step 3 worktree, verify the tracked root `CLAUDE.md` is an ordinary clean file and the installation record names that file as its sole wrapper. Remove the tracked file and use the documented ordinary `upgrade --retire-wrapper CLAUDE.md` against this checkout. It must mark only its existing lockfile row as intentionally absent. Never force or hand-edit the lock. Keep the root managed wrapper absent in this checkout.

Keep AGENTS.md as the shared entry and OPERATOR.md as the operator route. Replace the legacy wrapper link and owner references in the developer index and rules, update source-owned Promises, and omit the retired root from the graph's explicit source list. Keep applicable orientation, model names on spawn, and durable handoff rules in their existing shared homes. Document that a client needing a local wrapper can use a client-supported uncommitted file that imports AGENTS.md outside Cairn's root-level wrapper discovery, with no root-level Markdown file that imports AGENTS.md. Do not generate another wrapper here or change the installer, release checks, the shipped wrapper template or an adopter's files.

**Reuse.** The existing adopter retirement command already records intentional absence and prevents later upgrade or verification from restoring the wrapper. The existing entry and role routes cover the tool-neutral instructions. No new code or test file.

### Documentation / doctrine surface

Cairn-only developer index and local rules; the existing vendor addendum remains the entry pointer. Retired wrapper content remains in Git.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Retire the verified clean wrapper and reconcile remaining references | Plan reviews and copy transition implemented | Self-hosted layout, lock record and guidance |
| C2 | Review the exact lock and navigation changes, verify and archive | Ordinary and Security Code Reviews | Evidence and board closeout |

## Acceptance criteria

- C1. The self-hosted tracked wrapper is absent, no substitute root wrapper is created, and the ordinary retire command changes just the known wrapper record. Existing adopter template and routes survive. No active documentation sends a reader to the removed file.
- C2. The installed lock checker classifies that absence as intentional and the upgrade planner does not queue a replacement. A contributor can reach the shared entry and its client-wrapper guidance without the retired file.

## Verification

Use `python install/scaffold.py upgrade --target . --retire-wrapper CLAUDE.md` without force after inspecting the clean ordinary tracked file and the existing wrapper record. Compare the exact lock diff, trace the retirement check in `install/verify_integrity.py`, and read the ordinary `upgrade --target . --plan` output for wrapper status. Run focused changed-document claim/link checks and use the existing `tests/test_retire_wrapper.py` public case only if the actual routes cannot establish the result. No pin, release, full graph or broader test command.

## Plan review -- Codex (ordinary Reviewer) -- 2026-11-25

**Reviewed commit**: 116ba28fec3bdfbd80ab2d452fb564be63842ae2
**Obligation**: Internal
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes: retire only Cairn's tracked wrapper after the copy transition, preserving the adopter template and shared entry; Scope and C1 match item 1 of the accepted Step 3 proposal.
2. **Best alternative.** Reuse the ordinary wrapper-retirement command and its intentional-absence record rather than invent a local exception; `install/UPGRADE.md` documents the command, and `install/verify_integrity.py` recognizes the retired record.
3. **What would show it wrong?** An upgrade restoring the root wrapper, a broken link to it in active navigation, or a changed adopter template would defeat the plan; C1–C2 require those outcomes to remain absent and Verification inspects the planner and guidance.

**Rules weakened or lost?** Scope retains orientation, model names on spawn and durable handoff duties in shared homes, and keeps the agent-directed entry and operator routes. Existing references in `dev/README.md`, `dev/rules/testing.md` and `dev/rules/conventions.md` are covered by its developer-index and rules reconciliation; installer and documentation references to adopter `VENDOR.md` remain applicable.

**Coverage.** Static read of plan, accepted source, current wrapper, developer references, retirement guide, and verifier; no tests, command execution, live lock modification or Security Review. Elapsed: unknown. Tokens: unknown.

## Plan review -- Codex Security Review -- 2026-11-25

Reviewed commit: 116ba28fec3bdfbd80ab2d452fb564be63842ae2

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised

**Foundations**

1. **Should this happen as framed?** Yes. The pinned tree has a regular tracked CLAUDE.md and the lock has one core/VENDOR.md row naming it. The ordinary command checks ownership, absence and dirty lock state before recording retirement.
2. **Best alternative.** Use the existing no-force route and compare the resulting lock diff. Both the planner and integrity checker require the exact retired wrapper shape and an absent recorded destination.
3. **What would show it wrong?** A differently named root Markdown wrapper can be found by the resolver through its @AGENTS.md import and can block the retire command. A different basename alone does not establish a separate local wrapper route.

**Required clarification.** In Scope, specify that any optional client-supported uncommitted wrapper must be outside the root-level wrapper discovery used by Cairn. A supported client-local file outside that discovery can import AGENTS.md. Do not suggest another root Markdown wrapper or name an unverified client path. Keep the managed CLAUDE.md absent and stop on a no-force refusal.

**Functional rules.** The shared entry, operator route and existing adopter safeguards remain in force. The plan gives no new authority over client files or release trust.

**Coverage and limits.** Read the pinned plan, wrapper and lock metadata, retire command, wrapper resolver and planner and verifier predicates. No command execution, client-path validation, tests or tracked edits.

**Elapsed**: unknown. **Tokens**: unknown.

## Response -- Codex (plan author) -- 2026-11-25

The ordinary review accepted. Scope now keeps any local alternate wrapper outside the root-level discovery used by the retirement command. The local route names no unverified client-specific file.

**Disposition**: ready-to-implement

**Elapsed**: unknown. **Tokens**: unknown.

## Code review -- Codex (ordinary Reviewer) -- 2026-11-25

**Reviewed commit**: 72b2558eb4ec6e0af84b12aeb3f1e4c447b2bc19
**Obligation**: Internal
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes: the six-path change removes Cairn's wrapper, marks its one lock record intentionally absent, and routes contributors to the shared entry and operator guide; the adopter template is unchanged in the diff.
2. **Best alternative.** Reuse the existing retire record and planner classification, as implemented; `_compute_upgrade` returns `up-to-date` for an eligible absent retired wrapper when no substitute is discovered, and `verify_integrity.py` recognizes that record.
3. **What would show it wrong?** A planner proposing to restore the absent wrapper, a remaining active navigation link to it, or an altered adopter template would violate C1–C2. The lock diff adds only `adopter_deleted`, the developer index now points to existing entries, and the template is outside the diff.

**Rules weakened or lost?** Shared orientation after context loss, model naming on spawn and durable handoff remain in `dev/agent_collaboration.md`; the developer index states the planned client-wrapper boundary.

**Coverage.** Static read of the exact diff, reviewed plan, navigation and retired-wrapper planner and verifier predicates. No tests, planner run, client-path validation or Security Review; the separate Security Review remains required. Elapsed: unknown. Tokens: unknown.

## Code review -- Codex Security Review -- 2026-11-25

Reviewed commit: 72b2558eb4ec6e0af84b12aeb3f1e4c447b2bc19

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. The pinned tree removes only the tracked root wrapper and adds only `adopter_deleted: true` to the sole existing core/VENDOR.md lock row naming CLAUDE.md.
2. **Best alternative.** Keep the ordinary retirement route and its classifier. The diff changes neither the engine nor the shipped wrapper, and the developer index keeps optional client files outside root wrapper discovery.
3. **What would show it wrong?** A restored root wrapper, a second lock change, or a classifier that accepts a present destination would invalidate retirement. The pinned diff and planner/verifier predicates show the required absence and exact row identity.

**Functional rules.** Shared agent and operator entry, adopter template, and existing authorization and release gates remain in force.

**Coverage and limits.** Read the pinned diff and tree, reviewed Scope, retire command, planner/verifier classifiers and plan history. No Maintainer fence reached. No commands to retire/adopt, integration runs or tests.

**Elapsed**: unknown. **Tokens**: unknown.

## Implementation closeout -- Codex -- 2026-11-25

The ordinary retirement command exited zero on this worktree without override. Its lock change sets only the existing wrapper row's intentional-absence flag. Both reviewers accepted. The ordinary upgrade planner treats the retired wrapper as up-to-date and queues no replacement. The integrity checker reports no discrepancy for the wrapper. Its whole-tree result remains unpassed separately. The tracked checkout layout, changed prose gates and whitespace checks passed.

Two unrelated blocked self-hosted additions from the accepted role and skills work were reviewed as exact matches and recorded through the ordinary hash-bound upgrade route in a separate commit. Their working bytes were preserved, and the subsequent plan no longer reports either collision.

Dispositions: none for this plan. No graph, full test suite, baseline operation or release ran.

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| C2 | gpt-6.2-sol | high | 67 | 6115193.8 | unknown |

Commits: 0 before the archive commit (changed the plan or name it).

**Elapsed**: unknown. **Tokens**: unknown.
