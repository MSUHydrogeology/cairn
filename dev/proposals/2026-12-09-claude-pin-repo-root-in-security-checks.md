# Pin `repo_root.py` in the security dispatcher's list and the audit's roster

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`, `dev/rules/conventions.md`

## Decision summary

Add `repo_root.py` to the security verification dispatcher's immutable list and to the Python audit's integrity roster, so an edited copy makes the check degraded instead of running unchecked. What each leg protects: the dispatcher leg is the real protection, because the hash is checked before the child starts. The audit leg is drift-only, like the audit's own file: the audit runs `repo_root.py` before any check, and someone able to swap that file could swap the audit itself.

## Context

The residual register in `dev/strategy/2026-08-05-codex-security-strategy.md` (row added at `3d993e697`) says `repo_root.py` runs before any hash check: the dispatcher's child (the content scan) and `run_security_audit.py` load it at start, and it is in neither the dispatcher's immutable list nor the audit's integrity roster. The content-scan merge Security Review found it and called it outside that plan. The Maintainer's words, verbatim, on the small fix of adding `repo_root.py` to both lists:

> "Yeah, go ahead with that"

## Proposal

1. In the `content-security` registry entry of `templates/modules/default-on/run_security_verification.py`, add `repo_root.py` to `additional_immutable_paths`, so the dispatcher hash-checks it before launching the child.
2. In `templates/modules/team-gated/run_security_audit.py`, add it to the `content-security` row of `_MODULE_APPARATUS`, so a missing, unrecorded or edited copy is DEGRADED.
3. Close the register row. No lock row is added: `repo_root.py` already has one and is always installed. Both lists use the plain `_TOOL_PREFIX + "repo_root.py"` form.

**Ordering with the content-scan merge** (`dev/plans/archive/2026-12-09-one-content-scan-tool.md`). That plan edits the same two places: its step 3 removes the `content_scan.py` line from `additional_immutable_paths` and changes the runner path; its step 4 drops the runner row from the roster. This change waits for that plan's steps 3 and 4 to land, then adds one line to each list at the tip. Doing it first would put an edit inside lines the merge rewrites; the merge's plan says it neither causes nor worsens this gap, so waiting costs nothing. If the merge slips, this can go first as two one-line additions, and the merge re-reads at the tip.

**Reviews.** The registry's own comment (lines 315 to 332 of the template) says the registry, its schema and every entry are a high-risk Security-Review surface, and a change to it needs the review it names. So this change takes the heavy tier, with one Security Review at the plan stage.

**Answers from the tree.** The pinned copy is `dev/tools/repo_root.py`, the one the child loads. The `templates/skills/_lib/repo_root.py` path is only a source-tree fallback, and `tests/_repo_root.py` is Cairn-only, so neither needs a row.

## Rationale

An unchecked file that decides which tree every scan reads can point the scan at a clean tree. Two list entries close it with the mechanism both checks already use.

## Alternatives considered

Do nothing and keep the register row (the gap stays open). Fold it into the content-scan merge (it widens a plan that already passed review).

## Documentation / doctrine surface

Descriptive and deliberation layers only: the register row closes, `CHANGELOG.md` gains a line, and the `content-security` module page's file list is updated if it names the roster. Nothing in `AGENTS.md` or `docs/methodology/`.

## Evidence / verification plan

Not run yet. Planted-edit check: change one byte of `repo_root.py` in a scratch install copy; the dispatcher must give DEGRADED with exit 20, and the audit result is recorded too. The parametrized cases in `tests/test_security_verification.py` (about lines 1738 and 1971 to 1977) are extended with this file. No tests for prose.

## Signals the change is wrong

The registry fails on import (a duplicate or repeated path), or a clean install reports DEGRADED because the lock row is missing.

## Scope delta

None.

## Review -- Claude Sonnet 5.5 (Internal reviewer) -- 2026-12-09

Reviewed commit: `e7cbf2694`

**Conclusion: accept with three small fixes. Tier: heavy is right.** The change alters what a registry entry (a high-risk surface, template lines 315 to 332) accepts, and the registry comment names the review. The need is real: `content_scan_runner.py:91-95` loads `repo_root.py` by path at start, and nothing hashes it.

I read the proposal, the register row (`dev/strategy/2026-08-05-codex-security-strategy.md:73`), the registry and `_bind_runner` (`run_security_verification.py` 315-575), the audit's roster and preflight (`run_security_audit.py` 92-235), `repo_root.py` and `config.py:1307-1308`. I also ran `cmp` on the three copies. I ran no tests. Nothing was run against a planted edit.

1. **Step 3 is already done in this tree.** `dev/.cairn/cairn-lock.yml:649` already holds a row for `dev/tools/repo_root.py` (`verbatim: true`, source `skills/_lib/repo_root.py`), and `config.py:1308` installs it unconditionally with the other skills. So "add the lock rows the lockfile needs" adds none; only the register row and wording change. Satisfier: replace step 3 with "no lock row is added; `dev/tools/repo_root.py` is already recorded, and the new test shows a clean install is not DEGRADED". That also makes the "clean install reports DEGRADED" signal a test, not a hope.
2. **The audit leg is drift detection only, and the proposal should say so.** `run_security_audit.py:92-95` runs `repo_root.py` (through `runpy`) at import, before `integrity_preflight` can read a hash. An edited helper therefore runs first and can return a false root or exit 0 itself. The roster row catches a stale or accidentally edited copy, not a deliberate swap. The proposal's second question guesses this ("may need the roster check to run before it imports") and leaves it open. Satisfier, pick one and write it in: (a) accept drift-only for the audit leg, as the audit already does for its own file (`python-security` row lists `run_security_audit.py`, checked after it has loaded), and say so in the register row; or (b) hash the helper against the lock row before the `runpy` call, with a small stdlib read in the audit's header. (a) is cheaper and has precedent. (b) is only worth it if the Maintainer wants the audit leg to resist a swap. The dispatcher leg is real protection: `_bind_runner` hashes every path before the child launches (lines 534-573). Do not write "closes the gap" for the audit leg under (a).
3. **Answers to the two Security Review questions, from the tree.** The pinned copy is the one the child loads: for an installed tree the runner's `_HERE / "repo_root.py"` is `dev/tools/repo_root.py`, the path the lock records. The `templates/skills/_lib/repo_root.py` fallback is only for a source-tree run and is not an installed path, so it needs no row. `dev/tools/repo_root.py` and the template are byte-identical (`cmp` silent). `tests/_repo_root.py` differs from them (a Cairn-only test helper, not shipped), so the twin needs no lock row. Satisfier: put these two sentences in the proposal in place of the open questions, so the plan does not re-ask.
4. **Ordering text is correct but the pin should not copy `git_read.py`'s special case.** The registry's `git_read.py` line has an odd `tools/git_read.py` branch (template line 336). The new line should be plain `(_TOOL_PREFIX + "repo_root.py")`, as `content_scan.py`'s is. In the audit roster, add the same form beside `_GIT_READ_REL`. Satisfier: one sentence in step 1.
5. **Evidence plan is thin for a security check.** `AGENTS` review rules require a new check to be shown refusing one planted bad input, with the command and result. Satisfier: the plan names it: edit one byte of `dev/tools/repo_root.py` in a scratch install copy, run the dispatcher (expect `DEGRADED`, exit 20, detail naming the path) and the audit (expect DEGRADED from the preflight under (a)); record both. Existing parametrized cases (`tests/test_security_verification.py` 1971-1977, the `git_read` drops near 1738) are the shape to extend; they need one `repo_root.py` member, not a new framework.
6. **Wrong-order risk with the merge plan is low but unguarded.** If the merge plan's step 3 lands after this, the merge's "remove the `content_scan.py` line" edit sits beside the new line; both are single-line edits, so a conflict is trivial. No change needed; noted so nobody blocks on it.

**Not checked:** a planted edit (item 5); the dispatcher and audit tests; the `content-security` module page's file list; whether the Windows path form matters for the roster (it uses `/` strings like its neighbours).

## Decision -- Anthony Kendall (Maintainer) -- 2026-12-09

**Tier**: heavy

**ACCEPTED.** Asked "Do you accept it as written, at heavy tier?", the Maintainer answered, verbatim:

> "Yes"

