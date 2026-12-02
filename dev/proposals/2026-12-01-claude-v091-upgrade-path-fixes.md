# Fix the 0.7 and 0.8 upgrade path found by two adopters

**Author**: Claude (Developer)
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md` (the installer is a high-risk surface); `dev/agent_collaboration.md` > "Development lifecycle"

## Decision summary

Make the upgrade work end to end for an adopter coming from 0.7 or 0.8: accept a 0.7 layout whose modules are not yet renamed, catch stale intent hooks before the first commit the upgrade asks for, re-render the module inventory and name every slot still holding the old documentation-plan path, print full file lists on request, and document the old `.claude/skills` link and the rules that changed home.

## Context

Two adopters upgraded to 0.9.0 and reported what broke: [#108](https://github.com/MSUHydrogeology/cairn/issues/108) and [#107](https://github.com/MSUHydrogeology/cairn/issues/107) sections 1, 5 to 8 and 10 (issue text read as data). Each item below was read against the code at `2de3f3c2`; none was run. Section 2 (release commit ID) was already partly fixed by `3c6407c4` (the zsh refspec); the rest of it is not in this proposal.

## Proposal

1. **A 0.7 layout blocks the direct upgrade (#108).** `_layout_plan` in `install/_scaffold/upgrade.py` blocks a row when the row's module is not in the lock's roster. A 0.7 lock lists `testing-discipline` and `coordination-tiers`; the catalog names their successors `test-graph` and `work-intents`. Read the roster through the existing successor map (`succeed_retired_modules`, `config.py`) in that check only, so the old paths verify against their historical owner and the existing ancestry and receipt checks still run. Nothing else about the check loosens. Regression test: a v0.7 lock with both old modules selected, read-only plan and apply.
2. **Stale hooks block the upgrade's own commits (#107 s1).** `upgrade --plan` looks at the installed pre-commit and post-commit hooks; if one calls a Cairn tool path that no longer exists, it prints the fix (uninstall and reinstall with the old tool) before the first step that asks for a commit. `install/UPGRADE.md` moves its hooks check ahead of that step, and says the installed 0.8 tool has no `--refresh`. The check only reads hook files; it changes none. The three prep steps asking for three commits is left alone: it is a smaller cost, and letting a step run on its own lockfile change weakens a refusal that guards against unsaved edits.
3. **Retired modules stay in the inventory (s7).** `--apply` re-renders the generated module inventory block from the new roster, using the renderer the installer already has, only between the existing markers, and refuses on the existing marker errors.
4. **Filled slots keep the old documentation-plan path (s8).** The `--plan` message for the 0.8.1 move names each file or slot that still holds the old documentation-plan path, including `documentation-discipline` and `documentation-tier-home` in installed files, not only the two UPGRADE.md names. Read-only; the owner edits.
5. **File lists cut short (s6).** `--plan` and `--stage` keep the six-name cut, and a `--full-list` option prints every name. No change to what they decide.
6. **`.claude/skills` link (s10).** UPGRADE.md gains the steps: check the link points at `.agents/skills`, remove it, run session-start. No code change; the installer keeps preserving the link.
7. **Rules that changed home (s5).** UPGRADE.md gains a table of each 0.9.0 rule that moved out of an `AGENTS.md` section (old section, new home), so an adopter can search for old citations. No checker is added.

## Rationale

Each item removes a step where an adopter had to read installer code or invent a workaround. Items 1 to 5 change installer behavior; 6 and 7 are prose.

## Alternatives considered

- **Doing nothing.** The reported workaround for item 1 needs a second official installer version; most adopters will not find it.
- **A rename pass before layout migration.** Cleaner, but it reorders the upgrade and widens the Security Review. The one-check change reaches the same result.
- **Fix hooks automatically.** Rewriting an adopter's hook files is a write the adopter did not ask for. Print and let them run it.

## Documentation / doctrine surface

`install/UPGRADE.md` (items 2, 4, 6, 7; its promises line is updated), the module inventory block an install carries. No `docs/methodology/` change. Doc routing follows `dev/DOCUMENTATION_PLAN.md`: the upgrade steps are descriptive and live in `install/UPGRADE.md`.

## Evidence / verification plan

Measured so far: only the code reading above; no test or graph run. Planned: one regression test per code item in `tests/test_upgrade.py` (1, 2, 3, 4, 5), each failing on the current code, run by name; prose gates (`python tests/check_cairn.py`, claim check) for items 6 and 7. Item 1's test would catch the real fault, a lock listing the old module names being refused. Not run: any graph, any host other than this Mac. Security Review: whether item 1's roster mapping or item 3's re-render can be made to move, overwrite or follow a link to a file outside the target.

## Signals the change is wrong

A 0.7 lock with an unlisted or mismatched module still plans clean; the new hook check warns on a hook that works; the re-render changes text outside the markers.

## Scope delta

**Scope delta**: degraded. Two parts of the source issues are not taken: letting prep steps chain on their own lockfile change (#107 s1, see item 2), and a checker for citations of moved rules (#107 s5, see item 7). **disposition**: wontfix for the first, defer for the second.

## Review -- Claude (Reviewer, ordinary pass) -- 2026-12-01

**Verdict**: REVISE. The direction (fix the reported upgrade breaks) is taken as given. Items 1, 5, 6 and 7 are sound. Items 2, 3 and 4 each leave a gap that would send the plan back, and the review header is wrong. I read the code at `adf0e8ca` and ran nothing: no test, no graph. Not checked: whether a real v0.7.0 lock passes item 1's source and hash checks (see finding 1).

**Findings** (evidence, then fix)

1. **Item 1 names one check; the code has two reads of the roster, and one write.** `_layout_plan` reads `modules` at `upgrade.py:4662`. It uses it at `:4673` (skip a row whose module is not listed), at `:4695` (block with "lockfile does not match the selected installer owner"), and writes `[*modules, *restore]` into the lock at `:4799`. Fix: map once at `:4662` (`succeed_retired_modules`), and say whether `:4799` then writes the successor names into the lock (this is what `config.py:1631` says upgrade does) or keeps the old ones. Also say that the `:4673` change turns a skipped row into a possible "unlisted copy requires reconciliation" block for a 0.7 install; that is intended, but the test should show it.
2. **Item 1 should say why loosening is safe.** The review rules ask for the attacker, the input and the harm. The input is the lockfile, which a cloned repo controls. The reason it is safe: a lock naming `test-graph` is accepted today, so mapping `testing-discipline` to it grants nothing new, and the ancestry and receipt checks at `:4690-4720` still run. Precedent: `upgrade.py:1274` already does this for the new-file path. Put these two sentences in the proposal; they are the Security Review's starting point.
3. **Item 1's test must use a real 0.7 lock.** `v0.7.0` exists as a tag. A hand-built lock only proves the new mapping, not that `rec["src"]` and the recorded hashes match the catalog rows (`:4695`). Run the test against a lock made from `v0.7.0`, or say the match is unchecked.
4. **Item 2 does not say when the hook is fixed.** In a 0.7 project the hook calls the old tool path, and that path exists until the layout move runs. So "calls a path that no longer exists" is false at `--plan` time. Define the test as "calls an old path listed in `_LAYOUT_MOVES`" (`:4457`). Then give the order: after the move the old tool is gone and the installed 0.8 tool has no `--refresh`, so the print must say what to run before the move (uninstall with the old tool) and what to run after (reinstall with the new one). As written, "uninstall and reinstall with the old tool" does not say which side of the move.
5. **Item 2 adds a hook reader to the installer; reuse the hardened one.** `dev/tools/_intent/hooks.py` already resolves `core.hooksPath` and worktrees, scrubs `GIT_*` variables (`_hooks_query_environment`), opens the hooks directory without following links (`_open_hook_directory`, `_read_hook`) and refuses linked hooks (`_refuse_linked_hook`). Say the installer check does the same: no link following, a size cap, and it prints the hook name, not the hook text (text could carry terminal escape bytes). Item 2 is the proposal's one new place where adopter-controlled files are read, so the Security Review needs this stated.
6. **Item 3 is a write to a tracked, lock-recorded file, and the proposal does not say how the lock follows.** `dev/modules/README.md` is lock-recorded and currently review-only on upgrade (`:595-603`). `_prepare_module_discovery` and `_record_discovery_outputs` (`:2385-2440`) already render this file and record the result; name them as the reuse, since "the renderer the installer already has" is too thin. State also that `_reconcile_generated_blocks` refuses when removing an entry the adopter edited ("removing one refuses so the operator can save its work first", `install.py:1352`). So the refusal list is marker errors plus edited-entry removal; say what `--apply` does then (stop before any write, so no half-applied upgrade). The test should cover an edited retired entry.
7. **Item 4's scan is unbounded as written.** "Names each file or slot that still holds the old path" means `--plan` now reads adopter files. Say which: tracked files from `git ls-files` only, regular files, a size cap, text only, names printed escaped, and that `docs/DOCUMENTATION_PLAN.md` hits in installed (lock-recorded) files are listed apart as "the ordinary upgrade fixes these". `UPGRADE.md:125` already tells adopters to search the two slots by hand; the plan should say whether item 4 replaces that line.
8. **Header: two Security Reviews, old vocabulary.** The rules (`agent_collaboration.md` "Review rules") give heavy one Security Review, at the plan stage when a plan follows. The header asks for one on the proposal (`Review: usual + Security Review`) and another at the plan (`required(Internal + Internal Security Review)`). Fix: `Review: usual`; keep the plan-stage Security Review; drop "Internal", which the one-review rule retired. Heavy itself is right: item 1 changes what the installer accepts.
9. **Small points.** (a) Item 5 should name the shared printer at `upgrade.py:1425` and say `--full-list` is accepted by `--plan` and `--stage` only. (b) The promises line of `UPGRADE.md` (`:3`) needs a clause for the new items; the proposal says it is updated, so list the clause in the plan. (c) Scope delta "degraded" with a "wontfix" for one part is a Maintainer disposition; mark it as proposed, awaiting the Maintainer, not as settled.

**Checks I did not run:** any test, any graph, `python tests/check_cairn.py`, claim check. Every line number above is from reading `adf0e8ca`.
