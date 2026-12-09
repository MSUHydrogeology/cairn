# Pin `repo_root.py` in the security dispatcher's list and the audit's roster

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`, `dev/rules/conventions.md`

## Decision summary

Add `repo_root.py` to the security verification dispatcher's immutable list and to the Python audit's integrity roster, so an edited copy makes the check degraded instead of running unchecked.

## Context

The residual register in `dev/strategy/2026-08-05-codex-security-strategy.md` (row added at `3d993e697`) says `repo_root.py` runs before any hash check: the dispatcher's child (the content scan) and `run_security_audit.py` load it at start, and it is in neither the dispatcher's immutable list nor the audit's integrity roster. The content-scan merge Security Review found it and called it outside that plan. The Maintainer's words, verbatim, on the small fix of adding `repo_root.py` to both lists:

> "Yeah, go ahead with that"

## Proposal

1. In the `content-security` registry entry of `templates/modules/default-on/run_security_verification.py`, add `repo_root.py` to `additional_immutable_paths`, so the dispatcher hash-checks it before launching the child.
2. In `templates/modules/team-gated/run_security_audit.py`, add it to the `content-security` row of `_MODULE_APPARATUS`, so a missing, unrecorded or edited copy is DEGRADED.
3. Add the lock rows the lockfile needs for it under that module, then close the register row.

**Ordering with the content-scan merge** (`dev/plans/2026-12-09-one-content-scan-tool.md`). That plan edits the same two places: its step 3 removes the `content_scan.py` line from `additional_immutable_paths` and changes the runner path; its step 4 drops the runner row from the roster. This change waits for that plan's steps 3 and 4 to land, then adds one line to each list at the tip. Doing it first would put an edit inside lines the merge rewrites; the merge's plan says it neither causes nor worsens this gap, so waiting costs nothing. If the merge slips, this can go first as two one-line additions, and the merge re-reads at the tip.

**Reviews.** The registry's own comment (lines 315 to 332 of the template) says the registry, its schema and every entry are a high-risk Security-Review surface, and a change to it needs the review it names. So this change takes the heavy tier, with one Security Review at the plan stage.

Two questions for that review: the shared template `templates/skills/_lib/repo_root.py` and the copies in `dev/tools/` and `tests/_repo_root.py` (is the pinned copy the one the child loads, and do the twins need the same lock row?), and whether the pin leaves the tiny load-before-hash gap inside the helper itself (the dispatcher hashes it before the child runs, so the child's load is checked; the audit's own import at start is not, and may need the roster check to run before it imports).

## Rationale

An unchecked file that decides which tree every scan reads can point the scan at a clean tree. Two list entries close it with the mechanism both checks already use.

## Alternatives considered

Do nothing and keep the register row (the gap stays open). Fold it into the content-scan merge (it widens a plan that already passed review).

## Documentation / doctrine surface

Descriptive and deliberation layers only: the register row closes, `CHANGELOG.md` gains a line, and the `content-security` module page's file list is updated if it names the roster. Nothing in `AGENTS.md` or `docs/methodology/`.

## Evidence / verification plan

Not run yet; the plan sets the exact commands. Intended: the registry and audit tests gain one case each, an edited `repo_root.py` makes the dispatcher leg and the audit DEGRADED. No tests for prose.

## Signals the change is wrong

The registry fails on import (a duplicate or repeated path), or a clean install reports DEGRADED because the lock row is missing.

## Scope delta

None.
