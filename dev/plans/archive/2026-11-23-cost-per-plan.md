# Plan: Cost per plan, from the usage meter

**Source proposal**: `dev/proposals/archive/2026-11-22-claude-cost-per-plan.md`
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-23
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/working-agreements.md`, `dev/rules/conventions.md`, `dev/rules/custom_session_routines.md`, `dev/rules/development-environment.md`
**In brief**: Track each reply's run fingerprint, add `intent.py stage` run declarations, migrate `v6`/`v7` ledgers to `v8`, and report usage and test waits by plan and step instead of claims.

## Build summary

This plan replaces the broken claim-window file tie in [`dev/tools/meter.py`](../../tools/meter.py) with run-based attribution across Claude, Codex, and Antigravity logs. Agents and sub-agent starters declare `(run, plan, step)` with `intent.py stage`, stored strictly as SHA-256 run fingerprints never printed in exports or pulses. Ledgers bump from `cairn-meter-ledger/7` to `cairn-meter-ledger/8` (migrating both `v6` and `v7` cleanly), project exports bump from `cairn-meter-project/3` to `cairn-meter-project/4` while keeping `tier` and `by_tier`, and plan closeouts gain a meter-derived cost table without times of day. Five chunks execute in a linked worktree (`step1-cost-per-plan`), keeping all shipped twins byte-identical (`cmp`) and lockfile hashes verified.

## Source proposal

Accepted at the **heavy** tier for v0.9 on 2026-11-22 (`dev/proposals/archive/2026-11-22-claude-cost-per-plan.md`, removing the old claim-window tie). Since acceptance, v0.8.1 landed config-driven tiers and the Antigravity reader at `cairn-meter-ledger/7` and `cairn-meter-project/3`; this plan therefore bumps ledger to `v8` (migrating both `v6` and `v7`) and project export to `v4` while preserving `tier` and `by_tier`.

## Scope

In scope:
1. `_intent/` (`__init__.py`, `identity.py`, `record_io.py`, `cli.py`, `conflict.py`) and `dev/tools/prune_intents.py` + `templates/modules/team-gated/` twins, plus `dev/tools/board.py` + `templates/skills/_lib/board.py` (`_strict_record` / `_next_claim_check` skipping `"stage"` events cleanly).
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

**C1 — Stage declarations & pruners.** `python dev/tools/intent.py stage --plan <p> --step <s> [--run <id>]` stamps UTC `ts` itself and appends one `< 512`-byte JSONL line `{"event":"stage","ts":...,"run":"<64-hex>","plan":...,"step":...}` using `meter._digest`-compatible `sha256(json.dumps(["run", raw_id], ensure_ascii=True))` after stripping & rejecting empty, `> 4096`-char, or C0/DEL/C1 control-bearing values (`ord < 32 or 127 <= ord <= 159`). `--run` hashes the supplied ID; omitted `--run` resolves the current harness session env var (never `CAIRN_AGENT` or static `agent.json`, failing clearly if absent). Unified safe-name predicate across C1–C3 rejects empty/`> 2048`-char names (plus total JSONL record `>= 512`B in CLI), leading/trailing whitespace, C0/DEL/C1 control chars, `..`, `\\`, leading `/`, `:`, non-POSIX-normalized paths, and reserved sentinels (`"untied"`, `"before run tracking"`, `"before_run_tracking"`, `"other"`). `_strict_record` closes `"stage"` (`{"event","ts","run","plan","step"}`, rejecting unknown keys like `"mystery"`); `active_intents`, `conflict_check`, and `board.py:_next_claim_check` skip `"stage"` before `record["id"]`. Both `intent.py prune` (`prune_released_pairs`) and `prune_intents.py` prune `"stage"` lines with parseable `ts` older than their grace window and tolerate non-UTF-8 / non-dict lines without crashing (`prune_released_pairs` preserves unparseable lines byte-for-byte). Export stage symbols from `_intent/__init__.py` if needed; twins match with `cmp`.

**C2 — Ledger v8, run tagging & tie.** `LEDGER_SCHEMA = "cairn-meter-ledger/8"`, `READER_VERSION = "cairn-source-readers/8"`, `MAX_RETAINED_STAGES = 100_000`. Every reply and wait carries `run_key` (`sha256(json.dumps(["run", raw_run_id], ensure_ascii=True))`) and `run_kind` (`"session" | "subagent" | "unknown"`; `None` strictly on pre-v8 migrated items): Claude `isSidechain is True` uses `agentId` (`"subagent"`, missing `agentId` -> `run_key=None, run_kind="unknown"` -> `"untied"`), Claude main thread uses `sessionId` (`"session"`), Codex uses `thread` (`"session"`), Antigravity uses `antigravity_id` (`"session"`); missing/blank IDs or `conflicting_binding` clear to `run_key=None, run_kind="unknown"` (`"untied"`, never `"before_run_tracking"`). Binding equality in `_merge_retained_event`/`_merge_normalized_event`/`_merge_wait_rows` checks `(run_key, run_kind)`. `_capture_project_stages` removes the whole-file refusal on `> MAX_CLAIM_LINE` lines while keeping `_is_link`/`S_ISREG`/`MAX_CLAIM_BYTES`, retains deduplicated validated `ledger["stages"]` (`{"stage_key","project_alias","run_key","declared_at","plan","step"}` with `stage_key == _digest("stage", project_alias, run_key, declared_at, plan, step)` up to `MAX_RETAINED_STAGES`, dropped on project removal or remote change), tracks `ledger["stage_skipped_lines"]` (`_safe_alias -> _counter`), skips blank/`"claim"`/`"release"` dicts quietly, and skips+counts torn/`> 64 KiB`/non-UTF-8/bad-JSON/dup-key/`NaN`/non-dict/unknown-event/bad-`"stage"` lines without raising `Unavailable`. `_load_ledger` migrates `v6` and `v7` in place preserving reply counts, daily sums, and models (pre-v8 items get `run_key=None, run_kind=None`, migrated `daily` rows get `tie_status="before_run_tracking", plan=None, step=None, first_at=None, last_at=None`, old claims/mappings dropped). Tie rules match `(project_alias, run_key)`: parsed-UTC same-timestamp collision leaves that `(project_alias, run_key)` `"untied"`; `subagent` replies/waits before first declaration tie to first declaration and later follow latest `declared_at <= instant`; `session` counts only from first declaration onward; waits tie at `_wait_datetime(started_at_ms)`; unknown-time events stay `"untied"`; `run_kind is None` maps to `"before_run_tracking"`. `events`, `daily`, and `aggregates` carry `tie_status ("tied" | "untied" | "before_run_tracking")`, `plan`, `step` (`None` unless `"tied"`), and UTC `first_at`/`last_at` (`None` unless `"tied"`) through folding. Claim-window tie removed.

**C3 — Project export v4 & Pulse.** `_project_export` emits `cairn-meter-project/4`, keeping `tier`, `by_tier`, and `aggregates` (now carrying `tie_status`, `plan`, `step`), replacing `artifact` with `plan` and `step` (`None` unless `tie_status == "tied"`), emitting `by_plan_step` grouped by `(plan, step, model, tier)` using resolved `model`, sorted descending by parsed UTC `last_at` then ascending `(plan, step, model or "")`, capped at `200` rows with overflow summed into `by_plan_step[200]` (`plan="other"`, `step="other"`, `model=None`, `tier="unknown"`, min `first_at`, max `last_at` by parsed instant), `by_plan` (`plan`, `events`, `unknown_events`, `kinds`, `reference_tokens`, `first_at`, `last_at`), `untied` and `before_run_tracking` (`None` or `{events, unknown_events, kinds, reference_tokens}`), `stage_skipped_lines` (`int >= 0`), and `wait.by_plan_step` (tied waits only: `day`, `plan`, `step`, `executions`, `execution_ms`, `wall_wait_ms`), never printing any `run_key` or raw ID. `pulse.py` supports `/1..4`, enforces `(tie_status == "tied") == (plan is not None and step is not None)`, identical safe-name/control/sentinel checks (`"other"` allowed only at `by_plan_step[200]` when `len == 201`), `(plan, step, model, tier, tie_status)` uniqueness, UTC `Z` `first_at <= last_at` by parsed instant, `_inventory_count` on `stage_skipped_lines` (rejecting `bool`), sorted/unique `wait.by_plan_step` bounded by `wait.by_day`, exact cross-sums matching `aggregates`, and `/4` `render_text` output without printing `run_key` or raw IDs. Twins match with `cmp`.

**C4 — Permanent tests.** Proposal Tests (a) and (b) pass end-to-end through `_refresh_ledger` (`v6` and `v7` migration + concurrent session/sub-agents, resumed step, undeclared run, same-timestamp tie collision, malformed line, `> 64 KiB` line, unknown event, foreign-project declaration, >200-row cap + `other` overflow bounds, wait attribution, zero fingerprints in output). Existing tests asserting old claim-window tie or whole-file refusal on unknown claim lines are updated cleanly while preserving protected negative-control tests (`_is_link`, `MAX_CLAIM_BYTES`, `ledger_old_schema`, unsafe names, `"mystery"` `_strict_record`) and adding negative cases for new C1–C3 guards. Delete obsolete private `_build_mappings` tests (`tests/test_meter_claude_usage.py:213-227`) rather than porting.

**C5 — Docs & integrity.** Docs reflect `cairn-meter-ledger/8`, `cairn-meter-project/4`, `intent.py stage`, closeout tables without times of day, and S3 wording; `dev/.cairn/cairn-lock.yml` hashes updated cleanly so `python install/verify_integrity.py --target .` and `python tests/quality_gate.py --sub neutrality` exit `0`.

## Scope delta

**Scope delta**: preserved

## Verification

- **Pytest (canonical `/Users/kendal30/conda_envs/lhm/bin/python3.13`, run once after C5):**
  `tests/test_intents_tool.py`, `tests/integration/test_prune_tools.py`, `tests/integration/test_meter.py`, `tests/test_meter_claude_usage.py`, `tests/test_meter_usage_free_records.py`, `tests/integration/test_gauge.py`, `tests/test_board_json_contract.py`, `tests/test_session_routines.py` (for pre-prune / handoff hook parity).
- **Twin parity (`cmp`) & integrity:** every edited file in `dev/tools/` matches its shipped copy (`templates/skills/_lib/`, `templates/modules/team-gated/`); `python install/verify_integrity.py --target .` exits `0`.
- **Gates:** `python tests/quality_gate.py --sub neutrality`, `python tests/test_security_lint.py`, `python dev/tools/sync_doc_snippets.py --check`, `python dev/tools/claim_check.py`, `python tests/check_cairn.py`, and `AGENTS.md + CLAUDE.md + RULES.md <= 2000` words.
- **Deferred (expected until Step 6):** whole-suite certification (`CAIRN_FULL_SUITE=1`) and `tests/fixtures/gate_manifest.json` re-signing.
- **Not run in worktree:** live private log check on user's real `~/.cairn/meter.json` (run post-merge or left to explicit user run; never commit private counts).

## Plan review -- Gemini 4 Neon (Reviewer) -- 2026-11-23

```
Reviewed commit: 8bfbd4f4e33b727f0593ffe2f4b9b572cdd92fa1
```

**Obligation**: Internal
**Tier**: Internal
**Findings**: raised

**Foundations**:

1. **Should this happen as framed?** Yes — the plan preserves all accepted proposal commitments (items 1–7, Tests (a)–(b), `v6`/`v7` migration, S3 README text, closeout tables without times of day, `Scope delta: preserved`) across five chunks (`<= 5`), except two missing schema details in C2–C3 leave design to a low-tier implementer and risk colliding `untied` with `"before run tracking"` (`dev/plans/2026-11-23-cost-per-plan.md:50-52`, `dev/tools/meter.py:2968-2988`, `dev/tools/pulse.py:411-415`).
2. **Best alternative.** Replace the claim-window tie cleanly with `intent.py stage` run declarations and `cairn-meter-ledger/8` + `cairn-meter-project/4` as framed, keeping `tier`/`by_tier` intact; no simpler path delivers per-step attribution across parallel runs (`dev/proposals/archive/2026-11-22-claude-cost-per-plan.md:31-37`).
3. **What would show it wrong.** Migrated `v6`/`v7` `daily` rows reporting as `untied` instead of `"before run tracking"`, or `pulse.py` rejecting `cairn-meter-project/4` exports on duplicate `(week, day, None, None)` keys or unspecified `by_plan_step` / `wait.by_plan_step` fields (`tests/integration/test_meter.py:5669-5688`, `dev/tools/pulse.py:313-415`).

**Does any rule weaken or disappear?** No — `AGENTS.md`, `dev/plans/_template.md`, and `dev/rules/custom_session_routines.md` keep existing token, closeout, consent, and allowlist rules intact.

**Are permanent tests limited to external promises worth their runtime (the Pareto 80/20 rule), with developmental and private-helper tests removed?** Mostly — C4 tests external promises via `_refresh_ledger`, `intent.py`, `prune`, and `pulse.py`, but should explicitly delete (not port) private-helper `_build_mappings` tests in `tests/test_meter_claude_usage.py:213-227`.

**Findings:**

1. **Blocking (`daily` and `aggregates` tie state, C2–C3):** Migrated `v6`/`v7` ledgers already hold folded `daily` rows (`tests/integration/test_meter.py:5669-5688`), which lack `run_key` and must report once as `"before run tracking"`, whereas `v8` later folds new runs into `daily`. Also `pulse.py:411-415` rejects duplicate `(week, day, plan, step, tool, model, model_provenance, effective_model)` keys, so setting both `untied` and `before run tracking` rows to `(None, None)` collides or merges them.
   *Exact closure:* In C2 after `models (run_key=None, old claims/mappings dropped).` add: `Give daily and aggregates rows tie_status ("tied" | "untied" | "before_run_tracking") plus plan and step (None unless "tied"): v6/v7 migration sets tie_status="before_run_tracking" on all migrated daily rows, while v8 folding preserves (plan, step, tie_status).` In C3 replace ``replacing `artifact` with `plan` and `step` (`None` when untied/`before run tracking`)`` with ``replacing `artifact` with `plan`, `step` (`None` unless `"tied"`), and `tie_status` (`"tied"` | `"untied"` | `"before_run_tracking"`, included in `pulse.py` row uniqueness)``.
2. **Blocking (`cairn-meter-project/4` and `pulse.py` contract, C3):** `pulse.py:302-560` checks exact key sets and cross-sums, and `dev/agent_collaboration.md:289` forbids leaving design to implementation. C3 omits `plan`/`step` from `by_plan_step`'s list, leaves multi-model step grouping, the 200-row truncation sort / `"other"` shape, `by_plan`/`untied`/`before_run_tracking` field sets, and whether `wait.by_plan_step` omits untied waits unspecified.
   *Exact closure:* In C3 replace ``emitting `by_plan_step` (model, tier, events, unknown_events, kinds, reference_tokens, first_at, last_at; capped at `200` rows plus an `other` overflow rollup), `by_plan`, `untied`, `before_run_tracking`, `stage_skipped_lines`, and `wait.by_plan_step` `` with ``emitting `by_plan_step` (grouped by `(plan, step, model, tier)`, sorted by `last_at` descending then `(plan, step, model)`; fields `plan`, `step`, `model`, `tier`, `events`, `unknown_events`, `kinds`, `reference_tokens`, `first_at`, `last_at`; capped at `200` rows with overflow summed into one row `plan="other"`, `step="other"`, `model=None`, `tier="unknown"`), `by_plan` (`plan`, `events`, `unknown_events`, `kinds`, `reference_tokens`, `first_at`, `last_at`), `untied` and `before_run_tracking` (`None` or `{events, unknown_events, kinds, reference_tokens}`), `stage_skipped_lines` (`int >= 0`), and `wait.by_plan_step` (tied waits only: `day`, `plan`, `step`, `executions`, `execution_ms`, `wall_wait_ms`)``.
3. **Non-blocking (Scope / C4):** Add `dev/tools/_intent/__init__.py` (+ twin) to Scope item 1 if `StageRecord`/`write_stage`/`_cmd_stage` are re-exported, and remove `tests/test_meter_claude_usage.py:213-227` (`_build_mappings`) outright.

**Not covered**: Security Review questions (deferred to Argon's `Internal Security Review` pass), executing pytest, and reading `dev/tools/meter.py` lines 201–1009 or 3051–3779 outside claim/tie/export/migration paths. Pass exceeds the 300-word target due to exact closing replacement clauses for two blocking schema findings.

**Verdict**: REVISE
**Elapsed**: ~3 minutes
**Tokens**: unknown

## Plan review -- Gemini 4 Argon (Security Review) -- 2026-11-23

```
Reviewed commit: 3b976e1779667daad95bcd838ede89824a5f1821
```

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised

**Foundations**:

1. **Should this happen as framed?** Yes — the plan preserves the accepted trust boundary (`dev/proposals/archive/2026-11-22-claude-cost-per-plan.md:77-81`), keeps raw run IDs and `run_key` fingerprints out of exports and closeouts, and keeps symlink/8 MiB file guards, except three security and design-completeness gaps in C1–C3 leave ledger DoS bounds, `run_key=None` classification, C1 control-char parity, and `pulse.py` cross-sum/timestamp checks underspecified (`dev/plans/2026-11-23-cost-per-plan.md:48-52`, `dev/tools/meter.py:1575`, `dev/tools/meter.py:2884`, `dev/tools/pulse.py:364`, `dev/tools/pulse.py:543`).
2. **Best alternative.** Keep the framed run-fingerprint tie and close the missing invariants directly in C1–C3; no simpler design preserves S1–S5 across concurrent sessions and sub-agents without reading log content (`dev/proposals/archive/2026-11-22-claude-cost-per-plan.md:50-57`).
3. **What would show it wrong.** A `v8` event missing `agentId` or failing binding checks reporting as `"before run tracking"` instead of `"untied"`, a non-dict JSON or non-UTF-8 line crashing `prune_intents.py`/`prune_released_pairs`, C1 control chars bypassing `meter.py` to fail `pulse.py`, or `stages` growing without a ledger cap (`dev/tools/meter.py:4910-4916`, `dev/tools/_intent/record_io.py:462`, `dev/tools/_intent/record_io.py:478`, `dev/tools/prune_intents.py:96`, `dev/tools/prune_intents.py:166`).

**Does any rule weaken or disappear?** No — `AGENTS.md`, `dev/rules/custom_session_routines.md`, and `dev/rules/protected-surfaces.md` preserve consent, private-data exclusion, closeout, and protected negative-control rules.

**Are permanent tests limited to external promises worth their runtime (the Pareto 80/20 rule), with developmental and private-helper tests removed?** Mostly — C4 aligns with Pareto promises and `dev/rules/protected-surfaces.md:43` (keeping symlink, 8 MiB budget, `ledger_old_schema`, unknown-event `_strict_record`, and unsafe-name refusals while deleting `_build_mappings`), provided C4 plants one negative case for each new C1–C3 guard.

**S1–S5 verification:**

- **S1**: Holds with Finding 2 (`(project_alias, run_key)` scoping plus dropping `stages` on project removal or remote change).
- **S2**: Holds with Finding 2 (`subagent` pre-declaration -> first declaration; `session` -> from first declaration; parsed-UTC same-timestamp collision -> whole run untied; `v8` `run_key=None` stays `"untied"`, never `"before_run_tracking"`).
- **S3**: Holds (`meter.py refresh` over consented sources/projects; exact S3 sentence in `dev/measurement/README.md` + twin).
- **S4**: Holds with Findings 1–2 (line `1025` `> MAX_CLAIM_LINE` refusal removed while keeping `_is_link`/`S_ISREG`/`MAX_CLAIM_BYTES`; per-line skip+count for torn, `> 64 KiB`, non-UTF-8, malformed JSON/duplicate-key/`NaN`, non-dict, unknown-event, or unsafe `"stage"` lines; pruners tolerate non-UTF-8/non-dict lines; `MAX_RETAINED_STAGES` bounds ledger growth).
- **S5**: Holds with Findings 1–3 (`intent.py stage` hashes raw ID with exact `meter._digest("run", raw_id)`, never writes raw IDs; `run_key` stays in private ledger; `cairn-meter-project/4` + `pulse.py` validate UTC `first_at`/`last_at`, safe names, and cross-sums; closeouts omit times of day).

**Findings:**

1. **Blocking (Safe names, `_digest` parity, `_strict_record`, and pruner hostile lines, C1):** `meter.py:1575` misses C1 controls (`128..159`) rejected by `pulse.py:364,543`, C1 omits `"before_run_tracking"` from reserved sentinels, `meter._digest` (`meter.py:4039`) uses default JSON separators `(", ", ": ")` rather than compact JSON, and `record_io.py:462,478` + `prune_intents.py:96,166` crash (`UnicodeDecodeError`/`AttributeError`) on planted non-UTF-8 or non-dict JSON lines (`[]`, `123`).
   *Exact closure:* In C1: (a) replace ``using `_digest`-compatible `sha256(["run", raw_id])`.`` with ``using `meter._digest`'s exact `sha256(json.dumps(["run", raw_id], ensure_ascii=True))` encoding after stripping and rejecting empty, `> 4096`-char, or C0/DEL/C1 control-bearing `--run` / env values.``; (b) replace ``control chars, bounded length, excluding `"untied"`, `"before run tracking"`, `"other"`).`` with ``no leading/trailing whitespace, no C0/DEL/C1 (`ord < 32` or `127 <= ord <= 159`), length `1..2048` (and `< 512`B total record), excluding `"untied"`, `"before run tracking"`, `"before_run_tracking"`, `"other"` — using this exact safe-name predicate across C1–C3).``; (c) replace ``ignore/validate `"stage"` lines cleanly; both `intent.py prune` (`prune_released_pairs`) and `prune_intents.py` prune `"stage"` lines older than their grace window while skipping malformed/unparseable lines.`` with ``validate `"stage"` in `_strict_record` as exact closed keys `{"event","ts","run","plan","step"}` (`[0-9a-f]{64}` `run`, valid ISO `ts`, safe `plan`/`step`, still failing closed on unknown events such as `"mystery"`) while `active_intents`, `conflict_check`, and `board.py:_next_claim_check` skip `"stage"` before `record["id"]`; both `prune_released_pairs` and `prune_intents.py` prune `"stage"` lines with parseable `ts` older than their grace window (keeping unparseable `ts` fail-safe) and handle non-UTF-8 or non-dict JSON lines without crashing (`prune_released_pairs` preserves them byte-for-byte).``.
2. **Blocking (Ledger `v8` `stages`/`stage_skipped_lines`, DoS cap, remote drop, and `v8` `run_key=None` classification, C2):** `_project_export` (`meter.py:2884`) has no filesystem access, yet C2 omits `ledger["stages"]` / `ledger["stage_skipped_lines"]`, `MAX_RETAINED_STAGES`, `_validate_stage`, and remote-change stage pruning. Also C2 maps `run_key is None` to `"before run tracking"`, misclassifying a `v8` Claude `isSidechain is True` reply missing `agentId` (`meter.py:4910-4916`) or a `conflicting_binding`-cleared item as pre-v8 `"before run tracking"` instead of `"untied"`, and omits wait tie instant, unknown-time events, parsed-UTC collision checks, and `daily` `first_at`/`last_at` retention across 14-day folding.
   *Exact closure:* In C2: (a) replace ``(`"session"` | `"subagent"`; `None` on pre-v8 migrated items)`` with ``(`"session"` | `"subagent"` | `"unknown"`; `None` strictly on pre-v8 migrated items)``; (b) replace ``retaining deduplicated valid `"stage"` events across refreshes, and skipping + counting over-long (`> 64 KiB`), malformed UTF-8/JSON, unknown-event, or unsafe `"stage"` lines without raising `Unavailable`.`` with ``preserving `_is_link`/`S_ISREG`/`MAX_CLAIM_BYTES` (8 MiB) refusals while removing line `1025`, storing `ledger["stages"]` (`{"stage_key","project_alias","run_key","declared_at","plan","step"}` with `stage_key == _digest("stage", project_alias, run_key, declared_at, plan, step)`, deduplicated on merge, bounded by `MAX_RETAINED_STAGES = 100_000`, validated via `_validate_stage`, and dropped on project removal or remote change) and `ledger["stage_skipped_lines"]` (per-project `_safe_alias -> _counter`), skipping blank lines and `"claim"`/`"release"` dicts quietly, and skipping + counting torn (no trailing `\n`), `> MAX_CLAIM_LINE`, non-UTF-8, malformed JSON/duplicate-key/`NaN`, non-object, unknown-event, or invalid/unsafe `"stage"` lines without raising `Unavailable`.``; (c) replace `` `run_key is None` maps to `"before run tracking"`.`` with ``same-timestamp collisions check parsed UTC instants after exact-tuple dedup; waits tie at `_wait_datetime(started_at_ms)`; unknown-time events stay `"untied"`; `_merge_retained_event`/`_merge_normalized_event`/`_merge_wait_rows` include `(run_key, run_kind)` in binding checks (clearing conflicts or missing `agentId` to `run_key=None, run_kind="unknown"`); pre-v8 (`run_kind is None`) maps to `"before_run_tracking"` while `v8` `run_key is None` maps to `"untied"`; `daily` rows carry UTC `first_at`/`last_at` (`None` unless `"tied"`) across folding.``.
3. **Blocking (`pulse.py` strict validation and `/4` rendering, C3):** C3 leaves `first_at`/`last_at` UTC validation, overflow `"other"` timestamps, sentinel exclusion on non-overflow rows, `stage_skipped_lines` `bool` rejection, exact cross-sum checks against `aggregates`, and `render_text` updates (`pulse.py:1007,1042` still index `artifact`/`by_artifact`) unspecified.
   *Exact closure:* In C3 replace `` `pulse.py` supports `/1..4`, enforces identical safe-name checks on `plan`/`step`, and renders plan/step rows, plan totals, untied, `"before run tracking"`, skipped-line count, tiers, and wait breakdowns.`` with `` `pulse.py` supports `/1..4`, validates `cairn-meter-project/4` strictly (`(tie_status == "tied") == (plan is not None and step is not None)`; identical C0/DEL/C1 safe-name + non-sentinel checks on `aggregates` (`tied`), `by_plan`, `wait.by_plan_step`, and `by_plan_step` allowing `"other"` solely at `by_plan_step[200]` when `len == 201` with `model=None, tier="unknown"`; UTC `Z` `first_at <= last_at` checked by parsed instant on every `by_plan_step` and `by_plan` row including overflow `"other"` `min`/`max`; `_inventory_count` on `stage_skipped_lines`; sorted/unique `wait.by_plan_step` bounded by `wait.by_day`; exact cross-sums matching `aggregates` across `by_plan_step` grouped by `(plan, step, resolved_model, tier)` sorted by parsed `last_at` desc then `(plan, step, model or "")`, `by_plan`, `untied`, and `before_run_tracking`), and updates `render_text` for `/4` without printing any `run_key` or raw ID.``.
4. **Non-blocking (C4 security guards & gates):** Retain `tests/integration/test_meter.py` symlink/`_is_link`, `MAX_CLAIM_BYTES`, `ledger_old_schema`, and unsafe-name refusal tests (`dev/rules/protected-surfaces.md:43`) alongside `tests/test_intents_tool.py:1346` (`"mystery"` refusal), add one negative case per new C1–C3 guard (`\x9b`, `:`, `..`, reserved sentinels, `CAIRN_AGENT`/static `agent` ignored by `intent.py stage`, tampered `stage_key`/`> MAX_RETAINED_STAGES`, forged `by_plan_step`/`first_at > last_at`/`bool` `stage_skipped_lines`), and run `tests/test_security_lint.py` (Bandit) + `AGENTS.md + CLAUDE.md + RULES.md <= 2,000` word check after C5.

**Not covered**: Runtime execution of pytest, Bandit, or real private provider logs; reading `dev/tools/meter.py` lines 470–994 and 3051–3251 outside claim, ledger, tie, reader, and export paths. Pass exceeds the 300-word target to state S1–S5 verification and exact non-overlapping closure clauses for three blocking security findings.

**Verdict**: REVISE
**Elapsed**: ~7 minutes
**Tokens**: unknown

## Plan review response -- Gemini 4 Argon (Strategy) -- 2026-11-23

Folded all findings from both one-round reviews (`Gemini 4 Neon` Usual Plan Review and `Gemini 4 Argon` Security Plan Review) into Scope, C1–C4, and Verification:

- **Neon F1 (daily & aggregates tie state):** Added explicit `tie_status` (`"tied" | "untied" | "before_run_tracking"`), `plan`, `step`, and UTC `first_at`/`last_at` propagation through `v6`/`v7 -> v8` migration and `_fold_events` into `daily` and `aggregates`, plus `tie_status` in `pulse.py` row uniqueness.
- **Neon F2 (project/4 & Pulse schema):** Pinned exact `cairn-meter-project/4` fields, sorting, `by_plan_step` 200-row + `other` overflow shape (including `first_at`/`last_at` min/max bounds), `by_plan`, `untied`, `before_run_tracking`, `stage_skipped_lines`, and `wait.by_plan_step` contracts.
- **Neon F3 (non-blocking):** Added `_intent/__init__.py` (+ twin) to Scope item 1 and chose deletion of obsolete `_build_mappings` tests (`tests/test_meter_claude_usage.py:213-227`).
- **Argon F1 (C1 stage schema, safe-name & pruners):** Pinned `meter._digest`-identical `["run", raw_id]` hashing, input length/control guards, unified C1–C3 safe-name + C0/DEL/C1 + reserved-sentinel predicate (`"before_run_tracking"` included), closed `_strict_record` validation on `"stage"`, skip-before-`record["id"]` in `active_intents`/`conflict_check`/`board.py`, and byte-preserving non-UTF-8/non-dict handling in pruners.
- **Argon F2 (C2 run_kind, stage storage & skip counters):** Pinned `"unknown"` vs `None` (`None` strictly pre-v8; missing `agentId` or `conflicting_binding` clears to `run_key=None, run_kind="unknown"` -> `"untied"`), retention of `_is_link`/`S_ISREG`/`MAX_CLAIM_BYTES`, `ledger["stages"]` schema + `MAX_RETAINED_STAGES = 100_000` + removal on project delete/remote change, `ledger["stage_skipped_lines"]`, quiet skipping of `"claim"`/`"release"`, parsed-UTC tie collision, wait instant `_wait_datetime(started_at_ms)`, and `(run_key, run_kind)` merge binding equality.
- **Argon F3 (C3 Pulse validation):** Pinned strict `/4` validation (`tie_status` vs `plan`/`step`, C0/DEL/C1 + sentinel checks, `"other"` overflow index/length check, parsed-UTC `first_at <= last_at`, `_inventory_count`, `wait.by_plan_step` bounds, aggregate cross-sums, zero fingerprint leakage).
- **Argon F4 (non-blocking):** Retained protected negative-control tests, added one negative case per C1–C3 guard, and added `tests/test_security_lint.py` plus the `<= 2000`-word instruction-budget gate.

Plan advances to `ready-to-implement`.

## Code review -- Gemini 4 Neon (Reviewer) -- 2026-11-24

```
Reviewed commit: bf01565cb332da7bc4d1b8856e43808c809ae257
```

Range: `9a37f2da..bf01565c` (C1 `4e041d6a`, C2-C3 `be168c8c`, C4 `97b4aeaa`, C5 `65714004`, status `bf01565c`).

**Obligation**: Internal
**Tier**: Internal
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: ~7 minutes
**Tokens**: unknown

**Foundations**:

1. **Should this happen as framed?** Partly — C1–C5 deliver `intent.py stage`, `v6`/`v7 -> v8` migration, run ties, `cairn-meter-project/4` + `pulse.py`, and doc updates, except migrated pre-v8 items (`run_kind=None`) falsely trigger `conflicting_binding` when re-encountering a `v8` record (`dev/tools/meter.py:2588-2594`, `dev/tools/meter.py:2695-2709`).
2. **Best alternative.** Compare `(run_key, run_kind)` in `_merge_retained_event` and `_merge_wait_rows` only when both `prior["run_kind"]` and incoming `run_kind` are non-`None`, keeping `"before_run_tracking"` attribution and project ownership intact while preserving `v8` conflict detection (`dev/tools/meter.py:1840-1852`, `dev/tools/meter.py:2511-2518`).
3. **What would show it wrong.** Re-reading a retained `v7` Claude reply (e.g., a second streaming chunk with matching `requestId`/`message.id`) via `meter._refresh_ledger` wiped `ownership` to `"unknown"`, `project_alias` to `None`, `run_kind` to `"unknown"`, `reasons` to `["conflicting_binding"]`, and `before_run_tracking` to `None` (`dev/tools/meter.py:2588-2612`).

**Does any rule weaken or disappear?** No — `AGENTS.md` + `CLAUDE.md` + `RULES.md` total `1,627` words (`<= 2,000`; `templates/core/AGENTS.md` `1,281`), `dev/measurement/README.md` + twin carry the exact S3 wording, and `AGENTS.md`, `dev/plans/_template.md` + twin, and `dev/rules/custom_session_routines.md` keep token, consent, private-data, and pre-prune refresh rules intact.

**Does every removed caller-visible fault remain caught by a retained promise check through its public entry point?** Yes — `_build_mappings` was removed with its private-helper tests (`tests/test_meter_claude_usage.py:213-227` at `9a37f2da`), while claim-tie tests in `tests/integration/test_meter.py` were ported to `_refresh_ledger`, `_stage_snapshot`, `_project_export`, and `pulse.py` alongside retained symlink (`test_the_work_stages_are_not_read_through_a_link`), `MAX_CLAIM_BYTES` (`dev/tools/meter.py:1031` `_read_limited`), `ledger_old_schema`, unsafe-name, and `"mystery"` `_strict_record` controls.

**Waiting-line check.** `git log -p 9a37f2da..bf01565c -- dev/plans/2026-11-23-cost-per-plan.md` records only status transitions (`ready-to-implement -> implementing -> awaiting-code-review`); `## Sequence` has no Maintainer fences and no deviation requests were made.

**Findings:**

1. **Blocking (Migrated pre-v8 merge collision, C2):** `dev/tools/meter.py:2511-2518` migrates `v6`/`v7` retained events and waits with `run_key=None, run_kind=None`, yet `_merge_retained_event` (`dev/tools/meter.py:2588-2590`) and `_merge_wait_rows` (`dev/tools/meter.py:2695-2700`) treat `run_kind` `None` vs `"session"`/`"subagent"`/`"unknown"` as `conflicting_binding`, wiping project ownership, model, and `"before_run_tracking"` counts whenever a second streaming chunk or `resume_failed_*` re-read touches a retained pre-v8 item.
   *Exact closure:* In `dev/tools/meter.py` (and twin `templates/skills/_lib/meter.py`, updating `dev/.cairn/cairn-lock.yml` and adding a regression check in `tests/integration/test_meter.py`):
   (a) Replace `dev/tools/meter.py:2588-2589` with:
   ```python
       run_conflict = (prior["run_kind"] is not None
                       and incoming["run_kind"] is not None
                       and (prior["run_key"] != incoming["run_key"]
                            or prior["run_kind"] != incoming["run_kind"]))
   ```
   (b) Replace `dev/tools/meter.py:2695-2700` with:
   ```python
           binding = ("thread_key", "session_key", "session_digest", "turn_key",
                      "root_turn_key", "lineage_key", "project_alias",
                      "project_association", "ownership", "model", "model_provenance")
           run_conflict = (prior["run_kind"] is not None
                           and incoming_row["run_kind"] is not None
                           and (prior["run_key"] != incoming_row["run_key"]
                                or prior["run_kind"] != incoming_row["run_kind"]))
           binding_conflict = run_conflict or any(
               prior[field] != incoming_row[field] for field in binding)
   ```
2. **Non-blocking:** Remove unreachable duplicated return block at `dev/tools/meter.py:4240-4242` (and twin); reset `report["pruned_stages"] = 0` in the `FileExistsError` guard at `dev/tools/_intent/record_io.py:701-705` (and twin); drop the stale `_build_mappings` mention at `tests/test_meter_claude_usage.py:6`.

**Covered and not covered.** Checked diff `9a37f2da..bf01565c`, `cmp -s` across all 8 shipped code twins (byte-identical; `dev/plans/_template.md` differs intentionally on Cairn's own slots), `install/verify_integrity.py --target .` (`71` files OK), `tests/quality_gate.py --sub neutrality` (`fail=0`), `dev/tools/sync_doc_snippets.py --check` (`769` docs OK), `tests/test_security_lint.py` (`4 passed`), `dev/tools/claim_check.py`, `tests/check_cairn.py`, `wc -w`, and targeted probes on `v7 -> v8` merge and `pulse._parse_utc_z`. Exceeds the 300-word target to provide exact code replacements and required checks. Not covered: Security Code Review (separate sequential pass by Argon), live private meter logs, re-running the full 9-file pytest suite, `CAIRN_FULL_SUITE=1`, Windows execution, and Step 6 `tests/fixtures/gate_manifest.json` signing.

## Code review -- Gemini 4 Argon (Security Review) -- 2026-11-24

```
Reviewed commit: bf01565cb332da7bc4d1b8856e43808c809ae257
```

Range: `9a37f2da..bf01565c` (C1 `4e041d6a`, C2-C3 `be168c8c`, C4 `97b4aeaa`, C5 `65714004`, status `bf01565c`).

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: ~5 minutes
**Tokens**: unknown

**Foundations**:

1. **Should this happen as framed?** Partly — C1–C5 enforce S1–S5 trust boundaries across `intent.py stage`, `meter.py`, and `pulse.py`, except `_merge_retained_event` (`dev/tools/meter.py:2588-2594`) and `_merge_wait_rows` (`dev/tools/meter.py:2695-2709`) collide on `run_kind=None` vs `v8` incoming records, falsely wiping migrated `v6`/`v7` project ownership and `"before_run_tracking"` attribution into `conflicting_binding`.
2. **Best alternative.** Keep the framed run-fingerprint tie and limit `(run_key, run_kind)` conflict comparison in `_merge_retained_event` and `_merge_wait_rows` to when both `prior["run_kind"]` and incoming `run_kind` are non-`None` (`dev/tools/meter.py:2588-2590`, `dev/tools/meter.py:2695-2700`), preserving both pre-v8 attribution and `v8` conflict detection.
3. **What would show it wrong.** Direct probe of `meter._merge_events` on a `v7`-migrated Claude reply (`run_kind=None`, `ownership="proven"`, `project_alias="sample"`) plus a matching `v8` chunk (`run_kind="session"`) returned `unknown None unknown ['conflicting_binding']`.

**S1–S5 security verification:**

- **S1**: Holds across `v8` (`_tie_instant` keys on `(project_alias, run_key)` and `_merge_stage_history` drops removed/changed remotes at `dev/tools/meter.py:1680-1689` and `dev/tools/meter.py:1720-1739`), subject to Finding 1 for pre-v8 retained merges.
- **S2**: Holds (`subagent` pre-declaration ties to first declaration, `session` from first declaration, parsed-UTC same-instant collision clears to `"untied"`, missing `agentId` / `conflicting_binding` clears to `run_key=None, run_kind="unknown"` -> `"untied"`, waits tie at `_wait_datetime(start)` at `dev/tools/meter.py:3043-3045`).
- **S3**: Holds (`dev/measurement/README.md:127-129` and twin carry exact S3 sentence).
- **S4**: Holds (`_capture_project_stages` retains `_is_link`/`S_ISREG`/`MAX_CLAIM_BYTES`; `_stage_snapshot` skips+counts torn, `> MAX_CLAIM_LINE`, non-UTF-8, bad/dup-key/`NaN` JSON, non-dict, unknown event, and unsafe names; `MAX_RETAINED_STAGES = 100_000` caps ledger growth; pruners tolerate non-UTF-8/non-dict lines).
- **S5**: Holds (`intent.py stage` hashes via `meter._digest`-identical `["run", cleaned]`, never reads `CAIRN_AGENT`/static `agent.json`; `check_conflict=False` appears only at `dev/tools/meter.py:2660` pre-canonicalization while strict in `_load_ledger`/`_validate_wait`; `pulse.py` enforces `/4` cross-sums, `(tie_status == "tied") == (plan is not None and step is not None)`, `"other"` strictly at `[200]` of `201`, UTC `Z` `first_at <= last_at`, `bool` rejection on `stage_skipped_lines`, and zero `run_key`/raw ID leakage).

**Does any rule weaken or disappear?** No — `AGENTS.md` + `CLAUDE.md` + `RULES.md` total `1,627` words (`<= 2,000`; `templates/core/AGENTS.md` `1,281`), `dev/rules/custom_session_routines.md` prohibits recording raw run IDs or `run_key` digests, and `dev/rules/protected-surfaces.md`, `install/`, `tests/security_manifest.py`, `tests/conftest.py`, and `tests/fixtures/gate_manifest.json` have empty diffs across `9a37f2da..bf01565c`.

**Does every removed caller-visible fault remain caught by a retained promise check through its public entry point?** Yes — obsolete private `_build_mappings` tests were removed (`tests/test_meter_claude_usage.py:213-227` at `9a37f2da`) while symlink (`test_the_work_stages_are_not_read_through_a_link`), `MAX_CLAIM_BYTES` (`meter.py:1031`, probed directly), `ledger_old_schema`, unsafe-name, and `"mystery"` `_strict_record` controls remain alongside new C1–C3 negative tests.

**Waiting-line check.** `git log -p 9a37f2da..bf01565c -- dev/plans/2026-11-23-cost-per-plan.md` shows only status transitions (`ready-to-implement -> implementing -> awaiting-code-review`); `## Sequence` declares no Maintainer fences and no deviations occurred.

**Findings:**

1. **Blocking (Pre-v8 merge collision, C2):** Migrated `v6`/`v7` retained items carry `run_kind=None, run_key=None` (`dev/tools/meter.py:2511-2518`), so `_merge_retained_event` (`2588-2590`) and `_merge_wait_rows` (`2695-2700`) misclassify any re-read `v8` chunk or wait as `conflicting_binding`, corrupting project ownership and `"before_run_tracking"` totals.
   *Exact closure:* Apply the `run_kind is not None` guard in `dev/tools/meter.py:2588-2589` and `2695-2700` (+ twin `templates/skills/_lib/meter.py`, `dev/.cairn/cairn-lock.yml`, and a `v7 -> v8` merge regression test in `tests/integration/test_meter.py`), matching the exact replacement already specified in Neon's review (`dev/plans/2026-11-23-cost-per-plan.md:194-212`).

**Covered and not covered.** Checked diff `9a37f2da..bf01565c`, `cmp -s` across all 8 shipped code twins, `install/verify_integrity.py --target .` (`71` files OK), `pytest -q tests/test_security_lint.py` (`4 passed`), `tests/quality_gate.py --sub neutrality` (`fail=0`), `dev/tools/sync_doc_snippets.py --check` (`769` docs OK), `wc -w`, `git diff` emptiness on protected surfaces/manifests, and direct probes on `v7 -> v8` merge collision, `_stage_snapshot` hostile lines, `MAX_CLAIM_BYTES`, and `pulse._parse_utc_z`. Exceeds the 300-word target to document S1–S5 verification, retained security controls, and exact closure reference. Not covered: re-running the 9-file pytest suite, `CAIRN_FULL_SUITE=1`, live private provider logs, Windows execution, and Step 6 `tests/fixtures/gate_manifest.json` re-signing.

## Code review response -- Gemini 4 Neon (Implementation) -- 2026-11-24

Applied and verified fixes in commit `695b32a7` for all blocking and non-blocking findings raised by Gemini 4 Neon (`6c89954d`) and Gemini 4 Argon (`78bfb900`):

- **Pre-v8 merge collision (Blocking F1, Neon & Argon):** Updated `_merge_retained_event` (`dev/tools/meter.py`) and `_merge_wait_rows` (`dev/tools/meter.py`, synced twin `templates/skills/_lib/meter.py`) to check `(run_key, run_kind)` conflicts only when both `prior["run_kind"]` and incoming `run_kind` are non-`None`, keeping migrated `v6`/`v7` ownership and `"before_run_tracking"` totals intact while retaining `v8` conflict detection. Added end-to-end regression test `tests/integration/test_meter.py::test_migrated_v7_event_and_wait_merge_cleanly_with_v8_reread`.
- **Non-blocking fixes (Neon F2):** Removed the unreachable duplicate return block in `dev/tools/meter.py` (+ twin), initialized `report["pruned_stages"] = 0` in the `FileExistsError` guard of `dev/tools/_intent/record_io.py` (+ twin `templates/modules/team-gated/_intent/record_io.py`), and removed the stale `_build_mappings` docstring mention in `tests/test_meter_claude_usage.py`.
- **Verification after `695b32a7`:** Updated `dev/.cairn/cairn-lock.yml` (`dev/tools/meter.py`, `dev/tools/_intent/record_io.py`), `install/verify_integrity.py --target .` (`71` files OK), `cmp -s` across all 8 twin pairs OK, `tests/test_security_lint.py` (`4 passed`), `tests/integration/test_meter.py` + `tests/test_meter_claude_usage.py` + `tests/test_intents_tool.py` (`737 passed, 1 skipped`). Plan transitions to `ready-to-archive`.

## Implementation closeout -- Gemini 4 Neon (Implementation) -- 2026-11-24

All acceptance criteria **C1–C5** hold on branch `step1-cost-per-plan` (`4e041d6a`, `be168c8c`, `97b4aeaa`, `65714004`, `695b32a7`):

- **C1 (`intent.py stage`, `_strict_record`, pruners, twins):** `stage` hashes raw run IDs identically to `meter._digest("run", raw_id)`, ignores `CAIRN_AGENT` and static `agent.json`, enforces unified safe-name/control/sentinel checks, validates `"stage"` strictly, skips `"stage"` in active/conflict/board checks, ages `"stage"` in both pruners while tolerating non-UTF-8/non-dict lines, and matches shipped twins (`cmp -s`).
- **C2 (`ledger/8`, run tagging & tie engine):** Replies and waits record `(run_key, run_kind)`, `_capture_project_stages` preserves link/`S_ISREG`/`8 MiB` guards while skipping+counting invalid lines, `v6`/`v7` ledgers migrate to `v8` cleanly without colliding on pre-v8 `run_kind=None`, and claim-window ties are removed.
- **C3 (`project/4` & `pulse.py`):** Exports emit `cairn-meter-project/4` (`by_plan_step` 200-row + `other` cap, `by_plan`, `untied`, `before_run_tracking`, `stage_skipped_lines`, `wait.by_plan_step`, `tier`/`by_tier`), validated strictly in `pulse.py` with zero `run_key` or raw ID leakage.
- **C4–C5 (tests, docs & integrity):** `1,100 passed, 1 skipped` across the 9 targeted test files at C5 (`65714004`), followed after `695b32a7` by `CMP_8_OK`, `verify_integrity.py --target .` (`71` files OK), `tests/test_security_lint.py` (`4 passed`), and `737 passed, 1 skipped` across `tests/integration/test_meter.py`, `tests/test_meter_claude_usage.py`, and `tests/test_intents_tool.py`; `AGENTS.md + CLAUDE.md + RULES.md = 1,627` words; `dev/measurement/README.md` + twin carry the exact S3 wording.

Not checked in worktree: live private `~/.cairn/meter.json` refresh, `CAIRN_FULL_SUITE=1` (Step 6 certification), Windows execution, and `tests/fixtures/gate_manifest.json` re-signing (Step 6). No accepted scope or follow-up work remains open.

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown |

Commits: 10 before the archive commit (changed the plan or name it).
