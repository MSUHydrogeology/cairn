# Preserve Antigravity subagent delegation and model context across incremental Meter refreshes

**Author**: Antigravity (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-04
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/planning-board.md, dev/rules/testing.md

## Decision summary

Fix incremental Meter refreshes of Antigravity `transcript.jsonl` logs so resumed reads evaluate parent-delegation headers only from file line 1 (never from the first newly appended line) and carry forward prior conversation model context without changing the ledger or cursor schema.

## Context

Antigravity assigns each delegated subagent its own `ANTIGRAVITY_CONVERSATION_ID` (verified in a live subagent trace on 2026-12-04), distinct from its parent conversation. Meter handles fresh full-file reads of Antigravity logs properly: `read_records` in `dev/tools/meter.py:5685-5694` parses `[Message] ... sender=<parent_uuid>` from line 1, marks the conversation's usage events as `run_kind = "subagent"` (`dev/tools/meter.py:5776-5777`), and attaches `delegation = {"parent_scope", "started_at"}` (`dev/tools/meter.py:5779-5780`) so `_tie_record` (`dev/tools/meter.py:2039-2057`) can inherit the parent's active stage when the subagent has not declared its own stage.

However, incremental refreshes in `dev/tools/meter.py:4235-4250` resume a previously read Antigravity log from `old["offset"]` past line 1, while `read_records` (`dev/tools/meter.py:5667-5694`) initializes `ag_parent`, `ag_started`, and `ag_model` to `None` and runs the `sender=<parent_uuid>` regex whenever `line_ordinal == 1` of the *resumed stream*. This creates a two-way defect whenever a Meter refresh happens mid-conversation or before a subagent is revived:

1. **Dropped delegation on resumed subagents.** Replies appended to a subagent log after an earlier refresh get `ag_parent = None`, `run_kind = "session"`, and `delegation = None`, so they stop inheriting the parent conversation's stage.
2. **Inverted delegation on resumed parent conversations.** In Antigravity, a subagent's reply to its parent arrives as a `[Message] ... sender=<child_uuid>` system message. If a parent conversation resumes right at that newly appended line, `line_ordinal == 1` matches the child UUID and misclassifies the parent's subsequent replies as a subagent of its own child.
3. **Dropped model fallback on resumed logs.** In the same loop (`dev/tools/meter.py:5703-5712`), `ag_model` resets to `None` on resume, so a resumed usage record that omits `"model"` drops to `model_provenance = "unknown"` even when an earlier line in that conversation already named a model.

Under `dev/rules/planning-board.md:34`, a meter that does not work as designed is a defect in the release being cut.

## Proposal

Fix incremental Antigravity refreshes in `dev/tools/meter.py` and its byte-identical shipped copy `templates/skills/_lib/meter.py` without changing the ledger or cursor schema:

1. **Gate delegation parsing to true file line 1.** In `read_records` (`dev/tools/meter.py:5684-5694`), parse `[Message] ... sender=<parent_uuid>` from the stream only when reading from byte 0 (not on a resumed mid-file stream). Accept an explicit, pre-parsed delegation tuple (or header line) for resumed Antigravity reads so mid-file `[Message]` lines in a parent conversation can never set `ag_parent` or invert delegation.
2. **Bounded line-1 header read on Antigravity resume.** When resuming an Antigravity log with `old["offset"] > 0` (`dev/tools/meter.py:4235-4250`), read only file line 1 using the existing bounded reader pattern Codex already uses (`dev/tools/meter.py:3891-3897`: `_iter_approved_lines(..., MAX_LINE + 1, piece=True, max_lines=1)`), charging its bytes to `total_bytes` and applying the same symlink/O_NOFOLLOW/`MAX_LINE` caps and fail-closed handling (`catching_up` / `source_too_large` leaving the prior cursor intact if line 1 cannot be read). Derive `(ag_parent, ag_started)` from that line-1 read alone and pass it into `read_records` for the resumed batch.
3. **Seed `ag_model` on resume from prior conversation state.** When resuming an Antigravity conversation, seed `ag_model` from the most recent non-null model already recorded for that conversation's `run_scope` in the ledger (falling back to `None` if none exists), so resumed usage lines that omit `"model"` keep `selected_context` provenance consistent with a full-file read.
4. **Preserve fail-closed project attribution.** Keep `_conversation_project` (`dev/tools/meter.py:1173-1189` and `dev/tools/meter.py:4217-4227`) independent per conversation rather than silently inheriting `project_alias` from `ag_parent`. A subagent whose own files never name an approved project remains `antigravity_project_not_named` rather than widening inferred project ownership.

**Fit and cost to keep.** Reuses `_iter_approved_lines` and existing ledger fields (`run_scope`, `delegation`, `model`), adds no new cursor or ledger schema version, touches only `dev/tools/meter.py`, `templates/skills/_lib/meter.py`, and `tests/test_meter.py`, and keeps runtime overhead to at most one bounded line-1 read per growing Antigravity log per refresh.

## Rationale

Incremental refresh must produce the same `run_kind`, `delegation`, and `model` classification as a fresh full-file replay. Reading true line 1 on resume closes both the dropped-parent and inverted-parent bugs simultaneously without introducing schema migration risk.

## Alternatives considered

- **Do nothing.** Leaves mid-run refreshes and revived Antigravity subagents dropping parent-stage attribution, and leaves resumed parent logs vulnerable to inverted child-as-parent classification whenever a subagent reply lands at a resume boundary.
- **Persist `ag_parent`, `ag_started`, and `ag_model` inside the cursor.** Avoids a line-1 read on resume, but alters the cursor schema (`_CURSOR_FIELDS`), requires migration/validation changes, and carries more long-term schema complexity than reusing the existing bounded one-line read pattern.
- **Also inherit `project_alias` from the parent conversation.** Could attribute subagents that never mention a workspace path, but widens project inference across separate conversation trees; deferred unless real usage shows unattributed subagents are common.

## Documentation / doctrine surface

No change to `AGENTS.md`, `docs/`, or `dev/DOCUMENTATION_PLAN.md` (this fixes an implementation defect in an existing documented Meter contract). Update `dev/tools/meter.py` and keep `templates/skills/_lib/meter.py` byte-identical. Because `templates/skills/_lib/meter.py` is a shipped Python template reading untrusted local provider logs, `dev/rules/protected-surfaces.md` applies and the plan takes an Internal Security Review.

## Evidence / verification plan

**Observed evidence (2026-12-04):**
- Code inspection of `dev/tools/meter.py:4235-4250` and `dev/tools/meter.py:5667-5712` confirmed resumed reads start `line_ordinal` at `1` on the first post-cursor line with `ag_parent = ag_started = ag_model = None`.
- Live Antigravity subagent trace (`01905a2a-0a1c-45e2-a02b-09c7deff0af7`) confirmed subagents receive a distinct `ANTIGRAVITY_CONVERSATION_ID`, line 1 of the subagent `transcript.jsonl` matches `[Message] ... sender=<parent_uuid>`, and the subagent's reply to the parent arrives in the parent log in the same `[Message] ... sender=<child_uuid>` form.

**Verification in `tests/test_meter.py` (public refresh/replay routes, synthetic fixtures):**
1. **Resumed subagent parity**: refresh a synthetic Antigravity subagent log mid-run, append a second reply (including one omitting `"model"`), refresh again, and assert the incremental ledger matches a fresh full-file replay on `run_kind`, `delegation`, `model`, `model_provenance`, and inherited parent stage.
2. **Resumed parent non-inversion (negative control)**: refresh a synthetic parent conversation, append a `[Message] ... sender=<child_uuid>` line followed by a parent usage record, refresh again, and assert the parent's resumed event stays `run_kind = "session"` with `delegation = None` (never inverted to a subagent of its child).
3. **Fail-closed line-1 error on resume**: verify that a symlink swap, unreadable line 1, or oversized line 1 during resume leaves the prior cursor intact and reports the existing `catching_up` / `source_too_large` reason rather than emitting misclassified events.
4. **Shipped parity**: confirm `dev/tools/meter.py` and `templates/skills/_lib/meter.py` remain byte-identical.

## Signals the change is wrong

Incremental refresh and fresh replay of the same Antigravity logs disagree on `run_kind`, `delegation`, stage tie, or `model`; a parent conversation is ever marked `run_kind = "subagent"` after receiving a subagent message; or a line-1 read bypasses the existing byte, line-length, or symlink guards.

## Scope delta

**Scope delta**: preserved.
