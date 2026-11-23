# Plan: Cost per plan, from the usage meter

**Source proposal**: `dev/proposals/archive/2026-11-22-claude-cost-per-plan.md`
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-23
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/working-agreements.md`, `dev/rules/conventions.md`, `dev/rules/custom_session_routines.md`, `dev/rules/development-environment.md`
**In brief**: Track each reply's run fingerprint, add `intent.py stage` run declarations, migrate `v6`/`v7` ledgers to `v8`, and report usage and test waits by plan and step instead of claims.

## Build summary

This plan replaces the broken claim-window file tie in [`dev/tools/meter.py`](../tools/meter.py) with run-based attribution across Claude, Codex, and Antigravity logs. Agents and sub-agent starters declare `(run, plan, step)` with `intent.py stage`, stored strictly as SHA-256 run fingerprints never printed in exports or pulses. Ledgers bump from `cairn-meter-ledger/7` to `cairn-meter-ledger/8` (migrating both `v6` and `v7` cleanly), project exports bump from `cairn-meter-project/3` to `cairn-meter-project/4` while keeping `tier` and `by_tier`, and plan closeouts gain a meter-derived cost table without times of day. Five chunks execute in a linked worktree (`step1-cost-per-plan`), keeping all shipped twins byte-identical (`cmp`) and lockfile hashes verified.

## Source proposal

Accepted at the **heavy** tier for v0.9 on 2026-11-22 (`dev/proposals/archive/2026-11-22-claude-cost-per-plan.md`, removing the old claim-window tie). Since acceptance, v0.8.1 landed config-driven tiers and the Antigravity reader at `cairn-meter-ledger/7` and `cairn-meter-project/3`; this plan therefore bumps ledger to `v8` (migrating both `v6` and `v7`) and project export to `v4` while preserving `tier` and `by_tier`.

## Scope

In scope:
1. `_intent/` (`identity.py`, `record_io.py`, `cli.py`, `conflict.py`) and `dev/tools/prune_intents.py` + `templates/modules/team-gated/` twins, plus `dev/tools/board.py` + `templates/skills/_lib/board.py` (`_strict_record` / `_next_claim_check` skipping `"stage"` events cleanly).
2. `dev/tools/meter.py`, `dev/tools/pulse.py`, and `templates/skills/_lib/` twins: per-reply & per-wait `(run_key, run_kind)`, non-failing `_stage_snapshot`, `v6`/`v7 -> v8` migration, run-based tie rules, removed claim-window tie, `cairn-meter-project/4` export + Pulse validation/rendering.
3. Targeted tests in `tests/test_intents_tool.py`, `tests/integration/test_prune_tools.py`, `tests/integration/test_meter.py`, `tests/test_meter_claude_usage.py`, `tests/test_meter_usage_free_records.py`, `tests/integration/test_gauge.py`, and `tests/test_board_json_contract.py`.
4. Governing, plan-template, routine, and measurement docs (`AGENTS.md`, `templates/core/AGENTS.md`, `dev/plans/_template.md`, `templates/core/dev/plans/_template.md`, `dev/rules/custom_session_routines.md`, `dev/measurement/README.md`, `templates/core/dev/measurement/README.md`, `CHANGELOG.md`) and `dev/.cairn/cairn-lock.yml` hashes.

Out of scope: changing meter consent/log-reading rules, printing run fingerprints in exports/closeouts, re-anchoring `tests/fixtures/gate_manifest.json` (waits for Step 6 signing), or running the full suite.

**Reuse.** Searches for existing helpers in `dev/tools/meter.py`, `dev/tools/_intent/`, `dev/tools/pulse.py`, and `dev/tools/prune_intents.py` found `_digest`, `_safe_claim_target`, `_short_session_digest`, `_utc_stamp` in `meter.py`, `append_record` and `prune_released_pairs` in `_intent/record_io.py`, `effective_harness_vars` in `_intent/identity.py`, and `_PULSE_LABEL` in `pulse.py`. New code reuses these directly.

### Documentation / doctrine surface

Governing layer (`AGENTS.md` + `templates/core/AGENTS.md`): one sentence beside token tracking on stage declarations and plan closeout tables. Deliberation layer (`dev/plans/_template.md` + twin, `dev/rules/custom_session_routines.md`, `dev/measurement/README.md` + twin): closeout table format without times of day, declaration reminder, and S3 statement (`"a reply counts toward a plan only when the project's own record declares the run that made it"`). Descriptive layer (`CHANGELOG.md`): `## Unreleased` summary. No rule weakens.

## Sequence

Sequential commits C1 -> C5 inside `/Users/kendal30/Code/cairn-wt-cost-per-plan` (`step1-cost-per-plan`), followed by one round of Usual (Medium) + Security (High) code review after C5 and merge back into `0.9-dev`. No chunk uses a Maintainer fence (all decisions settled in accepted proposal).

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Stage declarations & pruners | Plan review | `_intent` `stage` subcommand, safe names, `board.py` strict-log skip, both pruners, twins |
| C2 | Ledger v8, run tagging & tie | Plan review | Per-reply/wait `run_key`/`run_kind`, non-failing `_stage_snapshot`, `v6`/`v7->v8` migration, tie engine |
| C3 | Project export v4 & Pulse | Plan review | `cairn-meter-project/4` export (200-row cap + `other`, `untied`, `before run tracking`), `pulse.py` + twin |
| C4 | Permanent tests (a) & (b) | Plan review | Proposal tests (a)/(b), `intent.py stage`, pruner, pulse, and updated legacy-tie tests |
| C5 | Docs, lockfile & verification | Plan review | `AGENTS.md`, templates, `measurement/README.md`, `CHANGELOG.md`, `cairn-lock.yml`, `verify_integrity.py` |

## Acceptance criteria

**C1 — Stage declarations & pruners.** `python dev/tools/intent.py stage --plan <p> --step <s> [--run <id>]` stamps UTC `ts` itself and appends one `< 512`-byte JSONL line `{"event":"stage","ts":...,"run":"<64-hex>","plan":...,"step":...}` using `_digest`-compatible `sha256(["run", raw_id])`. `--run` hashes the supplied ID; omitted `--run` resolves the current harness session env var (never `CAIRN_AGENT` or static `agent.json`, failing clearly if absent). `plan` and `step` pass safe-name validation (non-empty relative forward-slash names, no `..`/leading `/` or `\\`/drive colon/control chars, bounded length, excluding `"untied"`, `"before run tracking"`, `"other"`). `active_intents`, `conflict_check`, `_strict_record`, and `board.py --next` ignore/validate `"stage"` lines cleanly; both `intent.py prune` (`prune_released_pairs`) and `prune_intents.py` prune `"stage"` lines older than their grace window while skipping malformed/unparseable lines. Twins match with `cmp`.

**C2 — Ledger v8, run tagging & tie.** `LEDGER_SCHEMA = "cairn-meter-ledger/8"`, `READER_VERSION = "cairn-source-readers/8"`. Every reply and wait carries `run_key` (`sha256(["run", raw_run_id])`) and `run_kind` (`"session"` | `"subagent"`; `None` on pre-v8 migrated items): Claude `isSidechain is True` uses `agentId` (`"subagent"`), Claude main thread uses `sessionId` (`"session"`), Codex uses `thread` (`"session"`), Antigravity uses `antigravity_id` (`"session"`). `_capture_project_stages` removes the whole-file refusal on `> MAX_CLAIM_LINE` lines, ignoring `"claim"`/`"release"`, retaining deduplicated valid `"stage"` events across refreshes, and skipping + counting over-long (`> 64 KiB`), malformed UTF-8/JSON, unknown-event, or unsafe `"stage"` lines without raising `Unavailable`. `_load_ledger` migrates `v6` and `v7` in place preserving reply counts, daily sums, and models (`run_key=None`, old claims/mappings dropped). Tie rules match `(project_alias, run_key)`: tie-timestamp ambiguity leaves that run untied; `subagent` replies/waits before first declaration tie to first declaration and later follow latest `declared_at <= instant`; `session` counts only from first declaration onward; `run_key is None` maps to `"before run tracking"`. Claim-window tie removed.

**C3 — Project export v4 & Pulse.** `_project_export` emits `cairn-meter-project/4`, keeping `tier` and `by_tier`, replacing `artifact` with `plan` and `step` (`None` when untied/`before run tracking`), emitting `by_plan_step` (model, tier, events, unknown_events, kinds, reference_tokens, first_at, last_at; capped at `200` rows plus an `other` overflow rollup), `by_plan`, `untied`, `before_run_tracking`, `stage_skipped_lines`, and `wait.by_plan_step` (never printing any `run_key` or raw ID). `pulse.py` supports `/1..4`, enforces identical safe-name checks on `plan`/`step`, and renders plan/step rows, plan totals, untied, `"before run tracking"`, skipped-line count, tiers, and wait breakdowns. Twins match with `cmp`.

**C4 — Permanent tests.** Proposal Tests (a) and (b) pass end-to-end through `_refresh_ledger` (`v6` and `v7` migration + concurrent session/sub-agents, resumed step, undeclared run, same-timestamp tie collision, malformed line, `> 64 KiB` line, unknown event, foreign-project declaration, >200-row cap, wait attribution, zero fingerprints in output). Existing tests asserting old claim-window tie, `by_artifact`, or whole-file refusal on unknown claim lines are updated cleanly while preserving symlink, budget, and unsafe-name refusal tests.

**C5 — Docs & integrity.** Docs reflect `cairn-meter-ledger/8`, `cairn-meter-project/4`, `intent.py stage`, closeout tables without times of day, and S3 wording; `dev/.cairn/cairn-lock.yml` hashes updated cleanly so `python install/verify_integrity.py --target .` and `python tests/quality_gate.py --sub neutrality` exit `0`.

## Scope delta

**Scope delta**: preserved

## Verification

- **Pytest (canonical `/Users/kendal30/conda_envs/lhm/bin/python3.13`, run once after C5):**
  `tests/test_intents_tool.py`, `tests/integration/test_prune_tools.py`, `tests/integration/test_meter.py`, `tests/test_meter_claude_usage.py`, `tests/test_meter_usage_free_records.py`, `tests/integration/test_gauge.py`, `tests/test_board_json_contract.py`, `tests/test_session_routines.py` (for pre-prune / handoff hook parity).
- **Twin parity (`cmp`) & integrity:** every edited file in `dev/tools/` matches its shipped copy (`templates/skills/_lib/`, `templates/modules/team-gated/`); `python install/verify_integrity.py --target .` exits `0`.
- **Gates:** `python tests/quality_gate.py --sub neutrality`, `python dev/tools/sync_doc_snippets.py --check`, `python dev/tools/claim_check.py`, `python tests/check_cairn.py`.
- **Deferred (expected until Step 6):** whole-suite certification (`CAIRN_FULL_SUITE=1`) and `tests/fixtures/gate_manifest.json` re-signing.
- **Not run in worktree:** live private log check on user's real `~/.cairn/meter.json` (run post-merge or left to explicit user run; never commit private counts).
