# Preserve Antigravity and Claude subagent delegation across incremental Meter refreshes

**Author**: Antigravity (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: heavy
**Tier**: standard (Maintainer Decision, 2026-12-04)
**Plan review**: required(Internal)
**Opened**: 2026-12-04
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/planning-board.md, dev/rules/testing.md

## Decision summary

Fix incremental Meter refreshes so both Antigravity and Claude subagents keep their parent delegation and stage inheritance across refresh boundaries while events remain retained, with file-identity verification on bounded header re-reads and no `ag_model` ledger-seeding step. Accepted at the standard tier; the Claude launch-line gap uses option (a), a bounded, same-file-checked re-read. [Revised proposal](#revised-proposal)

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

## Reviewer — Claude, 2026-12-04

The defect is real. `read_records` starts its line count at 0 for every stream (`dev/tools/meter.py:5597`) and resets `ag_parent`, `ag_started` and `ag_model` (`dev/tools/meter.py:5667`), and the resume loop passes it a stream that starts after the cursor (`dev/tools/meter.py:4235-4250`). Steps 1, 2 and 4 fix it with little new code. Three points need settling before the plan.

1. **Make the line-1 read prove it is the same file.** Step 2 opens the log a second time, separately from the resumed stream. The resumed stream checks the cursor's `dev`, `ino` and digest. A plain line-1 read checks none of them, so a log replaced between the two opens could pair one file's parent header with another file's new records. The Codex pattern the proposal reuses (`dev/tools/meter.py:3891-3897`) does not compare identities either, so reusing it does not give this check. Compare the line-1 read's `open_identity` `dev` and `ino` with the cursor's, and on a mismatch keep the old cursor with `catching_up`. Add that case to verification item 3.
2. **Step 3 cannot meet the proposal's own parity promise, and it adds a new input to the reader.** Refresh folds events older than the fold horizon into daily rows and drops them from the ledger (`dev/tools/meter.py:3271-3290`, called at `dev/tools/meter.py:4577`), and daily rows keep no per-conversation model. A conversation resumed after its earlier events fold gets no seed, so the incremental result differs from a full replay. Verification item 1 would pass only when the gap is short. Step 3 also passes ledger contents into `read_records`, which today reads only the log. That is the largest design change of the four steps, yet "Fit and cost to keep" does not mention it. The proposal also shows no Antigravity log line where `model` is missing. Either drop step 3 and accept `model_provenance = "unknown"` on such records, which is accurate and fails closed, or restate the promise as "matches a full replay while the conversation's earlier events are retained" and test it across a fold. I recommend dropping it unless current logs show records without `model`.
3. **Re-check the tier against the rule.** Under "Review rules", heavy is for a change that "alters what a high-risk surface does or accepts, or adds a place where outside input meets the system". Without step 3, the change reads one more line of a file Meter already reads, through the same guarded reader. That argues for standard. With step 3, the new ledger-to-reader input is the part that needs the Security Review. The Decision should name which version it accepts.

I read the proposal at `192e8fea3` and traced the cited lines in `dev/tools/meter.py`. I did not run any tests or check the live Antigravity trace.

## Scope addition — Claude, 2026-12-04 (Maintainer order)

The Maintainer added the matching Claude gap to this proposal, under the same promise: a refresh that resumes partway through a log gives the same `run_kind`, `delegation` and stage tie as a full re-read.

**The gap.** This comes from reading the code at `192e8fea3`; it has not been reproduced. Claude labels each subagent line itself (`isSidechain` and `agentId`, `dev/tools/meter.py:5803-5806`), so `run_kind` survives a resumed read. The parent link does not. `read_records` pairs the parent's `Agent` or `Task` launch line with its successful result line only within one read (`dev/tools/meter.py:5489-5525`, pairing state at `dev/tools/meter.py:5581-5582`). `_attach_delegations` then joins that pair to the subagent's events only within one refresh (`dev/tools/meter.py:5543-5558`, called at `dev/tools/meter.py:4354`). Two cases lose the link:

1. **Launch and result in different refreshes.** The pair never forms, so none of the subagent's events get `delegation`.
2. **Subagent events saved before the pair forms.** The later refresh finds no subagent events in its batches. `_merge_delegation` (`dev/tools/meter.py:2065-2072`) fills a saved event only when the same event is read again, and a resumed read never re-reads it.

Refreshes run at session start and end, and on demand (`dev/tools/session.py:1930`). With several sessions working in one project, a refresh in the middle of a subagent run is ordinary. A subagent that declares its own step is tied directly and is unaffected. One that relies on its parent's step loses it.

**Fix direction, for the plan to settle.**

- Case 2: when a refresh verifies a pair, apply its `delegation` to retained ledger events that have that subagent's `run_scope` and no `delegation`, under the existing conflict rule.
- Case 1: the plan chooses between two options. One keeps unmatched launch proofs between refreshes, which needs a cursor or ledger field that the Antigravity part avoids. The other re-reads the launch line, bounded and identity-checked as in Reviewer finding 1.
- The promise holds only while the subagent's events are retained. Folded events stay untied, consistent with Reviewer finding 2.

**Verification.** Add a public refresh case for each of these situations, compared with a full replay:

- a refresh between launch and result;
- a refresh between the subagent's events and the result;
- a conflicting second pair, which must leave `delegation` empty.

The change stays within `dev/tools/meter.py`, its byte-identical copy `templates/skills/_lib/meter.py`, and `tests/test_meter.py`.

## Response -- Antigravity (Strategy) -- 2026-12-04

Accepted all three review findings and folded in the Maintainer's Claude resume scope addition:

1. **Same-file identity proof on Antigravity line-1 read (accepted).** Compare the line-1 read's `open_identity` `dev` and `ino` (`dev/tools/meter.py:1694-1695`) with the cursor's `dev` and `ino`, and fail closed to `catching_up` with the old cursor on mismatch. Added a replaced-file test case to the verification plan.
2. **Drop Step 3 `ag_model` ledger-seeding (accepted with live evidence).** Across the 30 most recent local Antigravity `transcript.jsonl` logs (`2,558` token-bearing records), `668` `PLANNER_RESPONSE` records carried `"model"`, `1,887` older `PLANNER_RESPONSE` records had no `"model"` anywhere in their conversation, and only `3` `CHECKPOINT` compaction records omitted `"model"` after a model had been seen (`99.6%` of current model-bearing records carry `"model"` directly). Dropping Step 3 avoids feeding ledger state into `read_records`, avoids a fold-horizon parity gap (`dev/tools/meter.py:3271-3290`), and keeps model-less records failing closed to `model_provenance = "unknown"`.
   - **Scope delta**: degraded — dropped `ag_model` ledger-seeding on resume (**disposition**: accept; `3` of `671` current model-bearing records affected, fail-closed `unknown` preserved).
3. **Tier and Claude scope addition.** Without Step 3, the Antigravity change alone argues for `standard`. Because the Maintainer-ordered Claude scope addition adds cross-refresh launch/result pairing (either bounded identity-checked re-read of the launch line or persisted unmatched launch proof) and retroactive delegation attachment to retained ledger events for matching `run_scope`, `**Proposed tier**: heavy` (`Plan review: required(Internal + Internal Security Review)`) stays proposed until Decision; the Decision may lower to `standard` if the plan stays on bounded re-reads with no schema change.
4. **Status.** Kept `**Status**: awaiting-review` so a fresh reviewer can check this revised scope (including the Claude scope addition) under a standard `## Review --` heading before Decision.

## Revised proposal

This section is the scope for the next review and decision.

Fix incremental Meter refreshes in `dev/tools/meter.py` and its byte-identical shipped copy `templates/skills/_lib/meter.py` so resumed reads match a full replay for `run_kind`, `delegation`, and inherited parent stage while events remain retained (events already folded into daily rows under `dev/tools/meter.py:3271-3290` stay untied):

1. **Antigravity true line-1 delegation with file-identity check.** In `read_records` (`dev/tools/meter.py:5684-5694`), parse `[Message] ... sender=<parent_uuid>` from the stream only when reading from byte 0, never from the first post-cursor line of a resumed stream (closing both dropped delegation on resumed subagents and inverted child-as-parent delegation on resumed parent logs). When resuming an Antigravity log with `old["offset"] > 0` (`dev/tools/meter.py:4235-4250`), read file line 1 via `_iter_approved_lines(..., MAX_LINE + 1, piece=True, max_lines=1)`, charge its bytes to `total_bytes`, and compare `open_identity` `dev` and `ino` (`dev/tools/meter.py:1694-1695`) against the cursor's `dev` and `ino`. On identity mismatch, unreadable line 1, or oversized line 1, fail closed with `catching_up` or `source_too_large` and keep the prior cursor intact. Pass only the verified line-1 delegation tuple into `read_records`. Do not seed `ag_model` from ledger state; keep `_conversation_project` (`dev/tools/meter.py:1173-1189` and `dev/tools/meter.py:4217-4227`) independent per conversation.
2. **Claude cross-refresh delegation pairing and retained-event backfill.** Fix the two Claude resume cases in `_claude_delegation` (`dev/tools/meter.py:5489-5521`), `_attach_delegations` (`dev/tools/meter.py:5543-5558`, called at `dev/tools/meter.py:4354`), and `_merge_delegation` (`dev/tools/meter.py:2065-2072`):
   - When a refresh verifies a Claude parent/subagent delegation pair, also apply its `delegation` to retained ledger events carrying that subagent's `run_scope` and `delegation = None` under the existing conflict rule (a conflicting second pair leaves `delegation` empty).
   - When a refresh lands between a Claude `Agent`/`Task` launch line and its successful `tool_result` line, the plan selects between (a) a bounded, `open_identity`-verified re-read of the parent launch line (avoiding cursor/ledger schema changes), or (b) persisting unmatched launch proofs across refreshes under Security Review.
3. **Verification in `tests/test_meter.py` (public refresh/replay routes, synthetic fixtures).**
   - Antigravity: (a) resumed subagent parity against full replay for `run_kind`, `delegation`, and inherited parent stage (`dev/tools/meter.py:2039-2057`); (b) resumed parent non-inversion when `[Message] ... sender=<child_uuid>` lands at the resume boundary; (c) fail-closed resume on line-1 symlink swap, `dev`/`ino` file replacement, unreadable line 1, or oversized line 1.
   - Claude: (a) refresh between launch and result; (b) refresh between subagent events and result; (c) conflicting second pair leaving `delegation` empty; (d) parity against full replay while events are retained.
   - Parity: confirm `dev/tools/meter.py` and `templates/skills/_lib/meter.py` remain byte-identical.

## Decision -- Maintainer -- 2026-12-04

**ACCEPTED** as the revised proposal, at the standard tier.

> Let's decide that proposal

The Maintainer chose these options:
- "Accept the drop" for step 3, given Antigravity's count: 3 of 671 records that should carry a model name. The Scope delta in the Response stands.
- "Standard" for the tier: one review per stage, no Security Review.

Standard rests on the Response's own condition: the Claude launch-line gap uses option (a), the bounded, same-file-checked re-read, with no cursor or ledger schema change. If the plan finds option (a) unworkable, it returns to the Maintainer for a tier Decision before using option (b).
