# Plan: The install report counts only slots to fill, and `upgrade` says how far back it goes

**Source proposal**: [accepted proposal](../proposals/archive/2026-12-02-claude-v091-install-report-and-upgrade-span.md)
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/conventions.md

## Build summary

A basic install reports 18 slots to fill instead of 20, and `upgrade --plan` and `--stage` tell a project more than two minor releases behind that it should go one release at a time.

Board step 1 of v0.9.1 is a separate plan; this one is board rows 8 and 9. Accepted by the Maintainer, standard tier ("Accept, show 18 (Recommended)"; upgrade warns, never refuses).

## What exists

- `print_report` in `install/_scaffold/install.py` builds its slot list from the slots each written file carries before any fill, and splits out slots whose module is absent (the `suppliers` table). It is called once, in `cli.py`, before the module-merge pass.
- `install_onboarding` appends a `dev/PLANNING.md` result with no slots and status `installed` (or `dry-run`) only when it rewrote the `onboarding-tasks` slot. Its warn path appends nothing.
- `run_module_merge_pass` returns `ModuleMergeResult` rows (`target_path`, `slot_name`, status; `inserted` when it filled the slot).
- `cmd_upgrade` builds the informational "behind by N" string `drift` once from `_behind_by_n`, and `_print_upgrade_report` prints it for both `--plan` and `--stage`. `_cairn_version(cairn_root)` (`lockfile.py`) reads the running checkout's `CITATION.cff`.
- `tests/test_install_report_slots.py` runs the real `scaffold.py`; `tests/test_quickstart_sequence.py:308-318` compares the quickstart prose with the live count; `tests/test_upgrade.py` holds upgrade tests; `tests/test_upgrade_refuses_hostile_project_data.py` holds hostile-lock cases.

## The work

Interpreter: the `cairn` environment's Python 3.13. Models follow `dev/.cairn/model-selection-mapping.yml`, escalated only by the retry rule. Each chunk is one commit by explicit paths. `install/_scaffold/` is a high-risk surface; the tier is standard (the proposal's reasons: output only for row 8, no new input place and no refusal for row 9). If C2 cannot keep the strict parse below, the tier goes to heavy and the work stops for a Security Review.

| # | Chunk | Starts | Ships |
|---|---|---|---|
| C1 | Row 8, the count | now | `install.py`, `cli.py`, tests, quickstart prose |
| C2 | Row 9, the note | after board step 1's plan is archived | `upgrade.py`, tests, `SECURITY_MUTATIONS.md` row |
| C3 | Row 9, the rule in prose | after C2, and after step 1's own 0.7 test passes | `UPGRADE.md`, `tool-usage.md`, `getting-started.md`, `CHANGELOG.md` |
| C4 | Closing runs | after C3 | named tests, prose gates, graph refresh at ship |

**C1.** `print_report` gets one new keyword-only parameter, the module-merge results, default `None` (meaning no evidence, so the slot stays listed; existing direct callers and the `__init__` re-export keep working). A slot is dropped only on evidence the install produced: `onboarding-tasks` when `installed` holds a second `dev/PLANNING.md` result with no slots and status `installed`; `security-verification` when a merge result for `AGENTS.md > security-verification` (`target_path`, `slot_name`) has status `inserted` or `already-current`. Any other merge status, or a missing result, leaves it listed. In `cli.py` the `print_report` call moves to just after the merge pass, passing its results. On the `DuplicateSlotError` path the report is still printed before `main` returns 2, called with no merge results. `--dry-run` returns before the report, so it needs no rule. Quickstart prose: 20 to 18. Tests in `tests/test_install_report_slots.py`, each failing on today's code: (a) a direct `print_report` call with an `installed` list that has no second `PLANNING.md` result: `onboarding-tasks` is listed; (b) a direct call with no merge result: `security-verification` is listed; (c) a normal install through `scaffold.py`: both dropped, count 18. One run of `collaborative-team` confirms 22 to 20.

**C2.** In `upgrade.py`, one small function and one print beside `drift`, through the same printing path, for `--plan` and `--stage`. In `cmd_upgrade` compare the lock's recorded version with `_cairn_version(cairn_root)`, the running Cairn. Under `--to <ref>` the note is about the running Cairn, not the ref: reading the ref's version would add a Git read, so it is not added. Parse both with an ASCII-only `[0-9]{1,4}\.[0-9]{1,4}` at the start; any other form (non-ASCII digits, long digit runs, control characters, `unknown`, empty) or any failure prints nothing. Print only the two parsed numbers, "beyond the direct span; upgrade one release at a time", and a pointer to the `UPGRADE.md` section. Nothing prints for a differing major, a lock newer than the running version, or a gap of two minors or fewer. No stop, option or exit code. Add one row to `install/_scaffold/SECURITY_MUTATIONS.md` beside `_behind_by_n` for the new function. Tests through `upgrade --plan` and `--stage`: 0.6 lock prints; 0.7, 0.8 do not; `--to` given, still the running version; differing major; downgrade; `unknown`; hostile locks (non-ASCII digits, 5,000 digits, control characters) in `tests/test_upgrade_refuses_hostile_project_data.py`; `--apply` output unchanged. If the strict parse cannot be kept, stop and reassess the tier.

**C3.** The rule in one sentence in `install/UPGRADE.md` ("Start here"), `docs/tool-usage.md` > "Upgrading an existing install" and the pointer at `docs/getting-started.md`: Cairn upgrades directly from either of the two previous minor releases, and an older project goes one release at a time. The words "0.7 or 0.8" are added only after step 1's 0.7 upgrade test passes; if step 1 narrows its promise, this sentence narrows with it. Until then the general rule only. `CHANGELOG.md` gets one line for each row.

**Doctrine surface.** None. All edits are descriptive (`install/`, `docs/`) and `dev/`; no `docs/methodology/` or `AGENTS.md` change, per `dev/DOCUMENTATION_PLAN.md`.

**Protected tests.** Only the exemption from promise-only cuts remains. `tests/test_upgrade_refuses_hostile_project_data.py` (named in `SECURITY_MUTATIONS.md`) and `tests/test_upgrade.py` (in `security_manifest.py`) only gain cases. `tests/test_install_report_slots.py` is exempt only because it tests `print_report`, a high-risk surface; it gains cases and loses none.

## Scope check

The same as the proposal, as the Maintainer accepted it. Preserved. Row 8 shows 18 (the Maintainer's choice, replacing "leave 2 counted" of 2026-10-26). Row 9 warns and never refuses. Not in scope: any refusal for an old lock; changing `verify_integrity`'s own list.

## Shown working

C1: the three report cases above, run once, plus `tests/test_quickstart_sequence.py` (prose against the live count); one scratch install of each profile, read once, to confirm 20 to 18 and 22 to 20. C2: the named `tests/test_upgrade.py` cases and the hostile cases (with `SECURITY_MUTATIONS.md` read once), each failing on current code. C3 and the prose: `python tests/check_cairn.py`. No scientific result is touched, so no scientific check applies. Graph evidence is refreshed once before archive on the hosts available then, per `dev/rules/testing.md`; no graph run before the Maintainer says ready to ship.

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

## Plan review response -- Claude (Developer) -- 2026-12-02

Findings 1 to 7 accepted and folded in place above; none is open, so the status is ready-to-implement.

1. C2 compares with `_cairn_version(cairn_root)` called in `cmd_upgrade` beside `drift`. Under `--to` it is the running Cairn, stated in the plan; the `--to` test says so. `target_rel` corrected to `target_path`. The accepted proposal's Response 7(a) said the comparison follows `--to`; the plan supersedes it, and the Decision (warn, never refuse) is unchanged.
2. The AST re-anchor paragraph is deleted; nothing replaces it.
3. Protected tests stated as the reviewer found them.
4. The parameter is keyword-only, default `None`. The `DuplicateSlotError` path still prints the report, with no merge results. The dry-run sentence is gone.
5. Tests (a) and (b) call `print_report` directly; (c) runs the real install.
6. The `SECURITY_MUTATIONS.md` row and the hostile cases are in C2's files and tests.
7. C3 is unchanged and still waits on step 1's own 0.7 test. The plan is under the word target.

## Code review of C1 -- Claude Sonnet 5.5 (Reviewer, ordinary pass) -- 2026-12-02

Reviewed commit: `e467725a`

**Verdict**: ACCEPT (one non-blocking note)

**Conclusion first.** A slot is dropped only on evidence the install produced, the moved report call changes only where the report prints, and the three pins moved to the numbers the plan names. `tests/test_install_report_slots.py` passes (12) in a scratch worktree at the commit, with the cairn env Python. No graph or other test was run.

**Findings**

1. **Drops need real evidence (ok).** `onboarding-tasks` drops only when `installed` holds two or more `dev/PLANNING.md` rows and one has no slots and status `installed`. `install_onboarding` appends exactly that row only after it wrote changed text to the slot (dry-run rows say `dry-run`; an unchanged or unseeded board adds none). `security-verification` drops only for a merge row on `AGENTS.md` with that slot and status `inserted` or `already-current`; `customized`, `conflict-deferred`, `missing-slot`, `missing-target` and `None` keep it listed. The new tests cover each of those, for both slots.
2. **Moved call changes no other output or exit path (ok, one edge).** Between the old and new spot there is only the merge pass, so the only visible change is order: the "Module-merge pass" lines now print before the report. The `DuplicateSlotError` branch prints the report (no merge results) before the error and `return 2`, as before. The three other callers of `print_report` (the tests) still work, since the parameter is keyword-only with a default.
3. **Non-blocking edge.** `slotmerge.py` :144 raises the parent `ModuleMergeError` (unclosed `cairn:merge-content` block), which `cli.py` does not catch. Before the move the report had printed before that traceback; now it does not. That is a template-authoring fault an adopter cannot reach, so I leave it; no change asked.
4. **Evidence for the onboarding drop is positional-free (note).** It does not tie the second row to `install_onboarding`'s result list; today no other writer adds a slot-less `PLANNING.md` row, so the rule holds. No change asked.
5. **Pins (ok).** solo-greenfield 20 to 18; its total 21 to 20 in the module-removal case (one of the two dropped slots is `onboarding-tasks`; the removed-module slot count is unchanged); collaborative-team 22 to 20. No case removed; `docs/quickstart.md` reads 18.
6. **High-risk files.** The edits to `install/_scaffold/install.py` and `cli.py` add no path, write, or refusal; the report only reads rows already built. No security trigger.

**Coverage.** *Covered:* the full diff of `e467725a`, `install_onboarding`'s row creation, `slotmerge.py` raise sites, all `print_report` callers, the 12 tests. *Not covered:* the plan's one-time scratch install of each profile (I trusted the commit body and the pinned counts), the rest of the suite, and the graph.

**Sequencing note (coordinator, 2026-12-02).** C2 started once step 1's plan reached ready-to-archive (f24a8f03, last fix 08568d1b) rather than at its archive, which waits only on closing graph runs at ship. The wait existed to keep two plans from editing install/_scaffold/upgrade.py at once; that was met. A lighter mechanism, same outcome.

## Code review of C2 and C3 -- Claude Sonnet 5.5 (Reviewer, ordinary pass) -- 2026-12-02

Reviewed commits: `c09be0d1` (C2), `974674f3` (C3)

**Verdict**: ACCEPT (two non-blocking notes)

**Conclusion first.** The note only warns: it adds no refusal, stop, option or exit code. The parse is strict and the hostile lock cases print nothing. The 15 C2 cases pass in a scratch worktree at `974674f3`. Against the parent of `c09be0d1` (with the C2 tests copied in) 3 fail and 12 pass, so the three positive cases are shown to need the change; the 12 that pass there are "prints nothing" cases and pass on code with no note, which is expected. Run with the cairn env Python 3.13, `-n0`, the named tests only. No graph.

**Findings**

1. **Warn only (ok).** `_release_span_note` returns a string or `None`. `cmd_upgrade` passes it to `_print_upgrade_report` for `--plan` and `--stage` and does nothing else with it; the `--apply` path never reads it, and `test_apply_output_has_no_span_note` pins that. No `return`, `raise` or exit-code branch was added. New refusals: none, so the attacker-input-harm-model analysis of "Review rules" is not owed. The only new input read is `lock["cairn_version"]`, a string `upgrade` already reads.
2. **Strict parse (ok).** `_SPAN_VERSION` is `[0-9]{1,4}\.[0-9]{1,4}(?:\.[0-9]{1,4})?` used with `fullmatch`, so a trailing newline, escape sequence, fullwidth digit, 5,000-digit run, `unknown` and `""` all fail the match and print nothing. A non-string lock value returns `None` first. `int()` only sees matched ASCII digits. Only the two integers are printed, never lock text. The hostile test checks no traceback, no note, no `\x1b`, no fullwidth digit, on both `--plan` and `--stage`.
3. **Full-string match (ok, differs from the plan's words).** The plan said "at the start"; the implementer chose a full match and recorded it. That is the stricter reading and I accept it. On this branch `CITATION.cff` holds `version: "0.9.0"`, so the running Cairn parses as 0.9 and the note works here (the tests assert "this Cairn is 0.9"). A `-dev` or other suffix on the running version would turn the note off silently; the file holds no such suffix now. Non-blocking: a release process that adds a suffix to `CITATION.cff` would need this function changed.
4. **Band (ok).** Same major, saved minor at least three below: 0.6 prints; 0.7, 0.8, 0.9, 0.10 (newer) and 1.6 (other major) do not. A saved version newer than the running one prints nothing. `--to HEAD` still names the running version, as the plan's review response required.
5. **SECURITY_MUTATIONS.md (ok).** One row beside the neighbouring entries, in the file's three-column form, naming the function, the check and the property.
6. **C3 prose (ok, one note).** The same sentence is in `install/UPGRADE.md` "Start here", `docs/tool-usage.md` and `docs/getting-started.md`, and the "0.7 or 0.8" words follow the C3 gate (the commit cites step 1's passing test; I did not check step 1's state). The note's text and the prose agree on the band. Non-blocking: `UPGRADE.md` and `tool-usage.md` say "the two previous minor releases before 0.9", which goes stale at the next minor release; a one-word fix then. The `tool-usage.md` line was added as one long unwrapped line, unlike the lines around it. The CHANGELOG has the row 8 and row 9 lines under Minor changes and says "warns only and never refuses", which matches the code.
7. **Commit claims.** The C3 commit reports `check_cairn.py` exit 1 on one issue in another session's plan file; I did not run it.

**Coverage.** *Covered:* the full diffs of both commits, `_cairn_version` in `lockfile.py`, `CITATION.cff`, the 15 C2 cases at the commit, the 3 failing and 12 passing cases at the parent. *Not covered:* the rest of `tests/test_upgrade.py`, `check_cairn.py`, the graph, step 1's 0.7 test, and the C4 closing runs.

## Implementation closeout -- Claude (Developer) -- 2026-12-02

**Works.** C1 `e467725a` (install report counts slots to fill), C2 `c09be0d1` (release-span note), C3 `974674f3` (one-release-at-a-time sentence and changelog lines). The named tests pass: C1 and quickstart, 15 tests; C2, 15 cases. The review at `710492d85` accepted C2 and C3. This closeout folds its two notes: the C3 sentence states the general rule and names 0.7 and 0.8 only as the example at 0.9, and the `tool-usage.md` line is wrapped.

**Sequencing.** C2 started after board step 1 reached ready-to-archive (`f24a8f03`, last fix `08568d1b`), not at its archive. The wait guarded conflicting edits to `install/_scaffold/upgrade.py`; that conflict was gone, so the outcome is the same. The Maintainer-facing record is the coordinator's note in the review above.

**Gates.** `tests/check_cairn.py` exits 1 on one issue in another session's plan, `dev/plans/archive/2026-12-02-selector-trusts-narrow-guards.md:85` (one cited test path does not resolve). This plan does not touch that file. A review-ID advisory sits at `CHANGELOG.md:272`, outside this plan's lines.

Remaining: C4 closing runs: the named tests, the prose gates, and the graph refresh at ship. Home: `dev/PLANNING.md` rows 8 and 9, held for the Maintainer's ship order.

Remaining: one scratch install each of the minimal and team profiles, read once to confirm 20 to 18 and 22 to 20; the pinned tests cover the counts, not a separate scratch run. Home: the C4 closing runs above.

Remaining: a running version with a suffix such as `-dev` turns the release-span note off silently; the parse is a full-string match. Home: `dev/PLANNING.md` rows 8 and 9, to revisit when a release adds a suffix to `CITATION.cff`.

**Closing run (2026-12-02).** Recorded on the Mac graph: 121 test files, 120 green in the approved run plus the one fixed in b0b674902, so every ordinary test file is green at b0b674902; the eight release-only files and the Linux and Windows hosts run at certify.

## Plan costs

Saved Meter report age 400 min. Overall coverage is unknown. Recent attribution recovery was partial. 7870 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown |

Commits: 11 before the archive commit (changed the plan or name it).
