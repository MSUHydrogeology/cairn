# Plan: Retire Cairn's tracked vendor wrapper

**Source proposal**: dev/proposals/archive/2026-11-24-terra-step3-tightening.md
**Status**: awaiting-plan-review (ordinary and Security reviewers)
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

Keep AGENTS.md as the shared entry and OPERATOR.md as the operator route. Replace the legacy wrapper link and owner references in the developer index and rules, update source-owned Promises, and omit the retired root from the graph's explicit source list. Keep applicable orientation, model names on spawn, and durable handoff rules in their existing shared homes. Document that a client needing a local wrapper can use a client-supported uncommitted file that imports AGENTS.md without recreating the managed root name. Do not generate another wrapper here or change the installer, release checks, the shipped wrapper template or an adopter's files.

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
