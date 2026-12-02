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
