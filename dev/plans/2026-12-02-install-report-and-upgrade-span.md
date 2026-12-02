# Plan: The install report counts only slots to fill, and `upgrade` says how far back it goes

**Source proposal**: [accepted proposal](../proposals/archive/2026-12-02-claude-v091-install-report-and-upgrade-span.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/conventions.md

## Build summary

A basic install reports 18 slots to fill instead of 20, and `upgrade --plan` and `--stage` tell a project more than two minor releases behind that it should go one release at a time.

Board step 1 of v0.9.1 is a separate plan; this one is board rows 8 and 9. Accepted by the Maintainer, standard tier ("Accept, show 18 (Recommended)"; upgrade warns, never refuses).

## What exists

- `print_report` in `install/_scaffold/install.py` builds its slot list from the slots each written file carries before any fill, and splits out slots whose module is absent (the `suppliers` table). It is called once, in `cli.py`, before the module-merge pass.
- `install_onboarding` appends a `dev/PLANNING.md` result with no slots and status `installed` (or `dry-run`) only when it rewrote the `onboarding-tasks` slot. Its warn path appends nothing.
- `run_module_merge_pass` returns `ModuleMergeResult` rows (`target_rel`, `slot_name`, status; `inserted` when it filled the slot).
- `upgrade.py` already prints an informational "behind by N" line from `_behind_by_n` (about :5888) and keeps the new version in `meta["new_version"]` (:1921, follows `--to`).
- `tests/test_install_report_slots.py` runs the real `scaffold.py`; `tests/test_quickstart_sequence.py:308-318` compares the quickstart prose with the live count; `tests/test_upgrade.py` holds upgrade tests; `tests/test_upgrade_refuses_hostile_project_data.py` holds hostile-lock cases.

## The work

Interpreter: the `cairn` environment's Python 3.13. Models follow `dev/.cairn/model-selection-mapping.yml`, escalated only by the retry rule. Each chunk is one commit by explicit paths. `install/_scaffold/` is a high-risk surface; the tier is standard (the proposal's reasons: output only for row 8, no new input place and no refusal for row 9). If C2 cannot keep the strict parse below, the tier goes to heavy and the work stops for a Security Review.

| # | Chunk | Starts | Ships |
|---|---|---|---|
| C1 | Row 8, the count | now | `install.py`, `cli.py`, tests, quickstart prose |
| C2 | Row 9, the note | after board step 1's plan is archived | `upgrade.py`, tests |
| C3 | Row 9, the rule in prose | after C2, and after step 1's own 0.7 test passes | `UPGRADE.md`, `tool-usage.md`, `getting-started.md`, `CHANGELOG.md` |
| C4 | Closing runs | after C3 | named tests, prose gates, graph refresh at ship |

**C1.** `print_report` takes one new parameter, the module-merge results. A slot is dropped from the list only on evidence the install produced: `onboarding-tasks` when `installed` holds a second `dev/PLANNING.md` result with no slots and status `installed`; `security-verification` when a merge result for `AGENTS.md > security-verification` has status `inserted` or `already-current`. Evidence missing (warn path, deferred or failed merge) leaves the slot listed. A `--dry-run` fills nothing and lists both. In `cli.py` the `print_report` call moves to just after the merge pass, passing its results. Quickstart prose: 20 to 18. Tests in `tests/test_install_report_slots.py`, each failing on today's code: (a) `onboarding-tasks` slot removed from the `PLANNING.md` template so the substitution skips: still listed; (b) `security-verification` module installed with no merge result for it: still listed; (c) normal install: both dropped, count 18. One case per row, not per profile. Cairn's own `collaborative-team` numbers (22 to 20) are checked by running the profile once.

**C2.** In `upgrade.py`, one small function and one print beside the "behind by N" line, through its printing path, for `--plan` and `--stage`. Compare the lock's recorded version with `meta["new_version"]` (which follows `--to`), not the running Cairn. Parse each with an ASCII-only `[0-9]{1,4}\.[0-9]{1,4}` at the start; any other form (non-ASCII digits, long digit runs, control characters, `unknown`, empty) or any failure prints nothing. Print only the two parsed numbers, the words "beyond the direct span; upgrade one release at a time", and a pointer to the `UPGRADE.md` section. Nothing prints for a differing major, a lock newer than the target, or a gap of two minors or fewer. No stop, no new option or exit code. Tests through `upgrade --plan` and `--stage`: 0.6 lock vs 0.9 prints, 0.7 and 0.8 do not, a `--to` case, a differing major, a downgrade, `unknown`, and a hostile set (non-ASCII digits, 5,000 digits, control characters) beside the hostile-data tests; one case shows `--apply` output unchanged. If the strict parse cannot be kept, stop and reassess the tier.

**C3.** The rule in one sentence in `install/UPGRADE.md` ("Start here"), `docs/tool-usage.md` > "Upgrading an existing install" and the pointer at `docs/getting-started.md`: Cairn upgrades directly from either of the two previous minor releases, and an older project goes one release at a time. The words "0.7 or 0.8" are added only after step 1's 0.7 upgrade test passes; if step 1 narrows its promise, this sentence narrows with it. Until then the general rule only. `CHANGELOG.md` gets one line for each row.

**Doctrine surface.** None. All edits are descriptive (`install/`, `docs/`) and `dev/`; no `docs/methodology/` or `AGENTS.md` change, per `dev/DOCUMENTATION_PLAN.md`.

**Maintainer's list, not an implementer's chunk.** The AST attestation re-anchor for the changed `install/_scaffold/` symbols (`print_report`, `main` in C1; the new function in C2). The plan author first checks the frozen-test manifests; `tests/test_install_report_slots.py` guards `print_report`, so it gains cases and loses none.

## Scope check

The same as the proposal, as the Maintainer accepted it. Preserved. Row 8 shows 18 (the Maintainer's choice, replacing "leave 2 counted" of 2026-10-26). Row 9 warns and never refuses. Not in scope: any refusal for an old lock; changing `verify_integrity`'s own list.

## Shown working

C1: the three report cases above, run once, plus `tests/test_quickstart_sequence.py` (prose against the live count); one scratch install of each profile, read once, to confirm 20 to 18 and 22 to 20. C2: the named `tests/test_upgrade.py` cases and the hostile cases, each failing on current code. C3 and the prose: `python tests/check_cairn.py`. No scientific result is touched, so no scientific check applies. Graph evidence is refreshed once before archive on the hosts available then, per `dev/rules/testing.md`; no graph run before the Maintainer says ready to ship.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
plan's *Scope* must name the doctrine-surface touched (or an explicit
"no doctrine surface").
<!-- cairn:end documentation-tier-home -->

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates for prose. Keep canonical runtimes and standing project checks in their
existing homes.


<!-- cairn:end verification-commands -->

## Plan review -- Claude Sonnet 5.5 (Reviewer, ordinary pass) -- 2026-12-02

Reviewed commit: `af85ff11`

**Verdict**: REVISE (three fixes to the plan text; no redesign, tier stays standard)

**Conclusion first.** C1 and C3 are sound. C2 as written cannot be built: it compares against `meta["new_version"]`, which exists only on the `--stage` path and does not follow `--to`. The "AST attestation re-anchor" Maintainer step no longer exists, so the plan should drop it. C1's new parameter is the smallest way to get 18, with two conditions below.

**Foundations**

1. **What already exists?** The "behind by N" string `drift` is built once in `upgrade.py` (about :5946) and printed by `_print_upgrade_report` (:1499) for both `--plan` and `--stage`. A second note fits that same path. The slot-fill evidence for `onboarding-tasks` is already in `installed` (a second `dev/PLANNING.md` result, status `installed`, no slots; `install.py` :1646-1652 region), so that row needs no parameter.
2. **Is the arc complete?** Two gaps: `install/_scaffold/SECURITY_MUTATIONS.md` has a row per guarded reader (line 114 is `_behind_by_n`), and the new lock-version parse needs a row there; and C1's move of `print_report` changes one error path (finding 4).
3. **Is there a simpler set of changes?** C2 can drop `meta` entirely (finding 1). C1's parameter is the least change (finding 3).

**Findings**

1. **Blocking (C2): the comparison source does not exist as described.** `meta` is built inside `_write_stage` (`upgrade.py` :1642 onward; `new_version` at :1926), which runs only for `--stage`; `--plan` has no `meta`. And `_cairn_version(cairn_root)` (`lockfile.py` :185) reads the running checkout's `CITATION.cff`, not the `--to` ref's, so it does not "follow `--to`". The proposal's Response 7(a) made the same claim. Fix: compare with `_cairn_version(cairn_root)` called in `cmd_upgrade` beside the `drift` line (the running version, as the proposal's first draft said), and state that under `--to <ref>` the note is about the running Cairn, not the ref. Reading the ref's version would add a `git show <ref>:CITATION.cff`, a new outside read; do not add it. Then the "a `--to` case" test becomes: `--to` given, note still compares against the running version. Also the plan's "`ModuleMergeResult` (`target_rel`...)" is `target_path` in `slotmerge.py` :333.
2. **Blocking: the "AST attestation re-anchor" is gone; remove it from the plan.** What it was: the Maintainer-signed gate that fingerprinted `install/_scaffold/` symbols (archived plans call it the "AST baseline"; the Maintainer re-anchored it after engine edits). The accepted proposal `dev/proposals/archive/2026-12-01-claude-retire-the-signed-test-gate.md` removed it, and I confirmed the gate manifest, the AST attestation module and the re-pin tool are absent from the tree; `dev/rules/protected-surfaces.md` has no AST paragraph. So this change needs no re-anchor, no Maintainer step and no "frozen file" check. The proposal's "the plan re-anchors" line and the plan's "Maintainer's list" paragraph are stale; delete the paragraph and put nothing in its place.
3. **Frozen and protected tests.** No test is frozen now. What remains is the protected-surfaces exemption from promise-only cuts: `tests/test_upgrade_refuses_hostile_project_data.py` is named as a guard in the shipped `install/_scaffold/SECURITY_MUTATIONS.md` (:112, :113), and `tests/test_upgrade.py` appears in `tests/security_manifest.py`, so both only gain cases and lose none. `tests/test_install_report_slots.py` is not named in `SECURITY_MUTATIONS.md`, `SAFETY.md` or `security_manifest.py`; it is exempt only because it tests `print_report` on a high-risk surface. State this, in place of "frozen-test manifests".
4. **C1: is the new `print_report` parameter the least change? Yes, with conditions.** Only `security-verification` needs it: the merge runs after the report today. I ran a scratch `solo-greenfield` install (non-interactive, `cairn` env Python): the report prints 20 and 1, then `[inserted] AGENTS.md > security-verification`, so the evidence is real in a non-interactive run. Alternatives are larger (read the files back; edit slots in `cli.py` before the call). Conditions: (a) make it keyword-only with a default of `None`, so the three test files that call `print_report` directly and the `__init__` re-export keep working, and `None` means "no evidence, slot listed"; (b) the move changes one path: on `DuplicateSlotError` (`cli.py` :711) `main` returns 2 and today the report has already printed; after the move it would not. Either keep that error path printing the report (call it before returning) or say in the plan the report is skipped there. (c) `--dry-run` returns before `print_report` in `cli.py` (:511-535), so "a dry run lists both" is only reachable by a direct call; drop that sentence or make it a note, not a test. The merge status `customized`, `conflict-deferred`, `missing-slot` and `missing-target` leave the slot listed, which matches "evidence missing".
5. **C1 tests.** Case (a) and (b) as written ("slot removed from the template", "stub merge pass") are hard to do through the real `scaffold.py`. Call `print_report` directly with a hand-built `installed` list (no second `PLANNING.md` result; no merge result), as that file already does for such cases. Keep case (c) through the real install. One more check the plan names correctly: `tests/test_quickstart_sequence.py` reads the count from the report text, so moving the report below the "Module-merge pass" lines does not break it.
6. **C2 safety and tier.** Standard holds if the strict parse holds; the parse reads one lock string `upgrade` already reads, adds no refusal, and prints only the two numbers. The hostile cases go in `tests/test_upgrade_refuses_hostile_project_data.py`, and add one row to `SECURITY_MUTATIONS.md` beside `_behind_by_n` (line 114) for the new function; neither is in the plan's file list. Note that `_apply_upgrade` already refuses a non-printable `new_version` (line 115), so hostile input may already stop earlier on `--apply`; the note's own parse still must not depend on that.
7. **Plan size and C3.** The plan is 1,083 words against the 1,000-word target; deleting the AST paragraph and shortening C2's list brings it under. C3's gating on step 1's own 0.7 test is right; I did not check step 1's current state.

**Coverage.** *Covered:* the plan against the accepted proposal (header, Decision, Response); `print_report`, `install_onboarding`, `cli.py` :510-720, `slotmerge.ModuleMergeResult`, `upgrade.py` :1488-1503, :1638-1648, :1915-1930, :5857-5990 and :6015-6024; `lockfile._cairn_version` and `_behind_by_n`; `SECURITY_MUTATIONS.md` :111-116; the gate-retirement proposal and the absence of its files; one scratch install under the session scratchpad (nothing in the repo). *Not covered:* no pytest, graph or upgrade was run; I did not read the full body of `tests/test_install_report_slots.py` beyond its header and helpers; step 1's code state; the `UPGRADE.md`, `tool-usage.md` and `getting-started.md` sections C3 edits.
