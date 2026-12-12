# Meter: read Antigravity cache reads by default, and repair replies already held as unknown

**Author**: Claude (proposal author)
**Status**: awaiting-review
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (the Meter is a shipped Python template, copied byte-for-byte to `dev/tools/_meter/`); `dev/rules/custom_session_routines.md` > "Names that may be shown"; `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Review rules" and "Cairn Plain Language"

## Decision summary

Make the Meter read Antigravity's cache-read count by default, and let a refresh fill in a held reply's unknown cache-read count when the current settings can read it.

- **Default.** The consent-file validator defaults `tools.antigravity.cache_read_field` to `cache_read_tokens` instead of none. An explicit `null` in `~/.cairn/meter.json` still turns it off.
- **Repair.** At each refresh, the Meter re-reads, from its start, the transcript of each Antigravity conversation that has held replies with an unknown cache-read count, if the transcript has not changed since the last refresh. Where a re-read reply matches a held one exactly, the Meter fills in only that unknown count. It never changes a known count. A reply whose record has no such field is marked, so it is not re-read again.
- **No ledger change.** The ledger schema and reader version stay as they are, so no ledger is set aside or refused.

"Held" means a reply the ledger still keeps one by one; after 14 days replies fold into daily totals and can no longer be repaired. I propose standard tier (reasons under "Proposal").

## Context

The Maintainer, 2026-12-11: "Please fix it! I really just want the meter to work" and "Yes, write the Meter proposal for v0.11.1". The board's standing direction says a Meter that does not work as designed is a defect in the release being cut.

**How the gap arose.** Meter step 4 (`0ebcaecf8`, 2026-12-08) moved the reader settings from Cairn's price file to the consent file. Cairn's price file had named `cache_read_tokens`. The consent-file validator's default is `None` (`_validate_reader_settings`, `templates/skills/_lib/_meter/config.py` line 212). The commit body lists this as a deliberate output difference. The plan's Security Review, finding S1(b), allowed a fall-back to "the built-in defaults with the Antigravity cache-read change listed as an output difference" (`dev/plans/archive/2026-12-08-meter-and-pulse-split.md`). I found no record arguing that none is the right default; it followed from removing Cairn's `tools` block. The 2026-11-22 lookup found `cache_read_tokens` on 6,235 of 6,235 Antigravity token records, and `dev/rules/custom_session_routines.md` lists the name.

**Effect.** Cairn's price file sets the Gemini models to `cache_write_mode: "unbilled"`, so the cache-read count is the only missing count. A reply with an unknown count gets no weighted total (`_has_unknown_kind`, `pricing.py`). Cairn 0.11.0 (2026-12-10) shipped the same default, so every adopter with an Antigravity source gets unknown weighted tokens for every Antigravity reply. The shipped Meter README says "any configured `cache_read_field`"; nothing tells an adopter to configure one.

**Why held replies stay unknown.** An Antigravity reply's key is a digest of tool, conversation, time, fresh input and output (`readers.py` line 840). It leaves out the cache-read count, so a re-read reply matches its held copy. But no path fills in the count:

- An ordinary refresh resumes each log from its saved position and never re-reads earlier lines.
- `refresh --recover-recent` repairs attribution only. `_recover_retained` (`ledger.py` line 1652) treats any count difference as partial, and skips a reply already tied to a plan step with a known model.
- A plain full re-read would make it worse. `_merge_retained_event` (`ledger.py` line 813) treats a changed count as `conflicting_usage` and sets every count of the reply to unknown for good.
- `rebuild` does not back-fill (`dev/measurement/README.md`).

**What I measured.** I read Cairn's ledger (`~/.cairn/meter/ledger.json`) for counts only, at 2026-12-12 01:06 UTC, after the session's refresh:

| Antigravity replies held one by one | Count |
|---|---|
| Cache-read count known (2026-12-05 to 2026-12-11) | 343 |
| Cache-read count unknown, 2026-12-09 | 28 |
| Cache-read count unknown, 2026-12-11 | 554 |

The 582 unknown replies sit in 6 sessions. Only 5 of the 77 Antigravity file positions in the ledger carry a recovery anchor that is still held; those cover 213 of the 582. So the existing recovery path could reach at most 213, even if it were allowed to fill counts.

**Reported by the session that launched me; I did not repeat these.** Claude added `"tools": {"antigravity": {"cache_read_field": "cache_read_tokens"}}` to the Maintainer's consent file on 2026-12-11, and it passes `validate_config_bytes`. Every token record in the 15 most recent Antigravity transcripts carries `input_tokens`, `output_tokens` and `cache_read_tokens`. After a refresh, the #130 Plan 2 implement step showed 14 newly read Antigravity replies weighted and 45 earlier ones still unknown.

## Proposal

**1. Default the field.** In `_validate_reader_settings`, set the default `cache_read_field` to `cache_read_tokens`. An explicit `null` keeps it off; a record without the field keeps an unknown count, as today.

**2. Repair held unknown cache-read counts at refresh.**

- *Which replies:* held Antigravity replies whose cache-read count is unknown, whose fresh input and output are known, and which carry no `cache_read_field_absent` marker, when the current settings name a field.
- *Which files:* the transcript of each conversation holding such a reply. The conversation id is in the file path (`brain/<id>/transcript.jsonl`) and in the reply's run key. A file is re-read only if its identity, size and times match the saved position, the same test the existing recovery uses. A transcript still growing waits for a later refresh; the ordinary read keeps counting its new replies meanwhile.
- *How:* read the file from byte zero under the same consent, file list and run read limits. For each held reply with the same key, time, fresh input, output and model, fill in the cache-read count. If the re-read record lacks the field, add the marker. Any other difference leaves the held reply as it was.
- *What it never does:* change a known count; pass through `_merge_retained_event`; change a reply's attribution, time or model; read a file the consent file does not list.
- *Attribution:* the Antigravity reader reads no reply without an attribution for its conversation. The plan settles how the repair supplies the held one without changing it, and whether the folder search runs again.
- *Folded days:* cannot be repaired. In Cairn's ledger the earliest affected day is 2026-12-09, which the README's 14-day rule folds about 2026-12-23. I did not trace the fold date in code. The fix and one refresh must land before then to repair all 582.

**3. No ledger change.** Event reasons are checked only by form (`[a-z][a-z0-9_]*`, `_validate_event`, `ledger.py` line 380), so the marker fits the current schema `cairn-meter-ledger/9`. `READER_VERSION` stays `cairn-source-readers/9`: changing it makes every existing ledger `ledger_invalid`.

**4. Documentation.** In `dev/measurement/README.md` and `templates/core/dev/measurement/README.md`, state the default, and say that a refresh fills in an unknown Antigravity cache-read count when the settings can read it and the transcript is unchanged, before the day folds. Add a v0.11.1 changelog line at completion.

**What it touches.** `config.py`, `scan.py` and `ledger.py` under `templates/skills/_lib/_meter/`, with their byte-identical copies under `dev/tools/_meter/`; `tests/test_meter_config.py` (the default assertion at line 31) and `tests/test_meter.py`. It changes no part of the accepted, on-hold [Meter handoff and coverage proposal](2026-12-10-codex-meter-handoff-and-coverage.md), but both edit `scan.py` and `ledger.py`, so their implementers coordinate claims. The Maintainer's consent file needs no change; its explicit field becomes redundant.

**Cost and risk.** Each refresh may re-read idle transcripts that hold unknown replies, until the fill or the marker stops it. Cairn has 6 such sessions; I did not measure their bytes. The read stays under the run read limit, and a refresh that hits it reports `catching_up` as now.

**Tier.** The Meter is a shipped Python template, a high-risk surface. I propose standard, not heavy: the change adds no new input, file or read, and can only turn an unknown count into a known one taken from the same approved file.

## Rationale

The default restores what Cairn read before 2026-12-08, from a field every sampled record carries. The repair turns the 582 held replies into weighted ones with no step from anyone. That includes adopters, whose settings change with the default when they upgrade to 0.11.1.

## Alternatives considered

- **Default only.** The 582 held replies stay unknown until they fold, and the plan cost tables that cover them show unknown weighted tokens. The Maintainer asked for the repair.
- **Extend `--recover-recent` to fill counts.** Someone must know to run it, and its anchor gate reaches 213 of 582.
- **Store a reader-settings fingerprint in the ledger.** This needs a schema change. Schemas 6 to 8 are set aside and the new ledger counts nothing before its first refresh, so it would lose the history this repairs, unless new migration code is written.
- **Re-read every refresh with no marker.** This repeats the read for records that never carry the field.
- **Also re-read the saved part of a growing transcript.** This repairs an active conversation sooner, at the cost of a prefix check against the saved digest. I keep it as the fall-back if review finds the wait too long.

## Documentation / doctrine surface

Descriptive layer only: the two Meter READMEs above and the changelog. No rule, doctrine or `AGENTS.md` text changes. `docs/measuring-costs.md` does not mention reader settings and stays as it is.

## Evidence / verification plan

Measured: the counts above, from Cairn's ledger. Not checked by me: whether Antigravity's `input_tokens` already includes cache reads. If it did, weighting would count them twice. This proposal restores the reading Cairn used before 2026-12-08 and does not settle that.

Checks:
- One permanent test through `meter.py refresh` on a synthetic home, in `tests/test_meter.py`. A reply first read with no field has an unknown count. After a refresh under the default, the count and weighted total are known. A known count stays unchanged, and no reply gains `conflicting_usage`.
- Update the default assertion in `tests/test_meter_config.py`.
- Direct check: after the change, refresh Cairn's ledger and count held Antigravity replies with an unknown cache-read count. Expect 0 in transcripts that are unchanged since the previous refresh.
- Refresh the graph results for the two test files. Run `claim_check.py` on the changed documents.

## Signals the change is wrong

- After a refresh with idle conversations, Cairn's ledger still holds unknown Antigravity cache reads from unchanged transcripts.
- A repair refresh changes any held reply's known count, or any reply gains `conflicting_usage`.
- Refreshes report `catching_up` every time because of repair reads.

## Scope delta

None at opening.

## Review -- Claude (Reviewer, Sonnet 5.5) -- 2026-12-11

**Tier**: standard (agreed; see finding 6)

**Conclusion.** The direction is right: restore the default Cairn used before 2026-12-08, and fill in the unknown counts already held. I found no blocking flaw. I found four gaps in the repair design that the plan would otherwise have to guess at, and two wording corrections. Read at commit `25552ffe5`. I read the code paths the proposal cites. I ran no Meter refresh and no test; no implementation exists. `claim_check.py` on the document passed (rc 0).

**What I measured.** I read `~/.cairn/meter/ledger.json` for counts only (Cairn Python 3, 2026-12-11). Replies with fresh input and output known, cache write unknown and cache read unknown: 28 on 2026-12-09 and 554 on 2026-12-11, 582 in all. This matches the proposal's table. I did not repeat the 343 known figure (my filter was cruder than the proposal's). The ledger holds 44,948 events. I confirmed from code that the validator default is `None` (`config.py` line 212), that Cairn's old price file named `cache_read_tokens` (`git show 0ebcaecf8^:dev/.cairn/meter-models.json` line 220), that the event key leaves out the cache-read count (`readers.py` line 840), and that `_merge_retained_event` turns any count difference into `conflicting_usage` (`ledger.py` line 813).

**Foundations.**
1. *Should this happen as framed?* Yes. The Maintainer asked for it, and a Meter that cannot weight its own tool's replies is a defect.
2. *Fit.* It reuses the ledger schema and the existing re-read machinery. Finding 3 asks the proposal to say so.
3. *Best alternative.* Default only is cheapest, but leaves 582 replies unknown until they fold. The proposal's choice is better. The alternative to compare is finding 2's.
4. *What would show it wrong.* A held reply's known count changing, a reply gaining `conflicting_usage`, or refreshes that never settle. The proposal lists these. Finding 1 is the third.

**Findings.**

1. **Design completeness: the re-read has no stop rule for replies that do not match.** The proposal stops the re-read only when a reply is filled or marked `cache_read_field_absent`. Other cases keep an unknown count and no marker, so an idle transcript is re-read on every refresh, which is the third "signal the change is wrong". Two cases I can name from code: (a) two replies in one transcript with the same time, fresh input and output but different cache-read counts make the re-read itself yield `conflicting_usage` with unknown counts (`readers.py` lines 392-397); (b) the match asks for the same `model`, but a reply's model may come from the conversation's latest named model (`model_provenance` "selected_context", `readers.py` lines 806-815), which can differ between a read from the saved position and a read from byte zero. The count does not depend on the model, and the key already pins the reply. *Satisfier:* in the Proposal, (i) match on key, time, fresh input and output only, and say why model is left out; (ii) after one complete re-read of an unchanged transcript, mark every held reply still unknown with a "repair attempted" reason (one marker covering the absent-field case), so a transcript is read at most once per settings change.

2. **Scope against the Maintainer's goal: the conversation in use is the one left out.** The repair skips any transcript that has grown since the last refresh. 554 of the 582 unknown replies are from 2026-12-11, the day the Maintainer is working in, so a large share likely sits in a transcript that is still growing; I did not check which file. The direct check ("expect 0 in transcripts that are unchanged") would pass while those stay unknown, and the plan cost table for the current plan is the output the Maintainer looks at. The proposal's stated reason for the gate is a prefix check against the saved digest, but that digest hashes only the last complete line before the offset (`linereader.py` lines 204-222, 510), so it is not a proof of the earlier bytes either. The exact match in the fill (finding 1) is what actually protects a held count. *Satisfier:* decide in the Proposal, before acceptance, between (a) re-reading growing transcripts too, filling only exact matches and leaving the tail to the ordinary read, or (b) saying in the Decision summary that a conversation in use waits until idle, and adding a check that reports how many held unknown replies remain after a refresh. Do not leave it as a fall-back "if review finds the wait too long".

3. **Reuse: a parallel re-read path next to the existing one.** `scan.py` already re-reads a file from the start for recovery (`replay`, lines 703-715 and 898-906) and `_recover_retained` already reconciles held replies against it (`ledger.py` line 1652). The proposal rejects extending it because of its anchor gate and because someone must run `--recover-recent`. Those are two switches, not a reason for a second mechanism: the gate (`event_anchor` in `recovery["event_keys"]`) can be replaced by this proposal's own admission test, and the fill can be a count branch beside the attribution branch. *Satisfier:* one sentence in "Proposal" stating that the plan extends the replay path (new admission test run at every refresh, new count-fill branch), or naming what a separate path buys. Related, for the plan: most Antigravity files were started at a mid-file bookmark, so a read from byte zero sees replies that were never counted. Name the guard, and test, that such a reply is never added: only held replies are touched, and `_counts_after_start` still applies.

4. **Claims: the fold date.** The proposal says it did not trace the fold date. The code does: the horizon is the later of today minus 14 days and the saved horizon, and it moves later when more than 50,000 events would stay (`_fold_horizon_day`, `ledger.py` line 1068; `RETAINED_EVENT_TARGET`, `config.py` line 75). The ledger holds 44,948 events, so the 50,000 limit is near. The "about 2026-12-23" date is therefore a latest date, not a safe one. The saved fold horizon is 2026-12-08. *Satisfier:* reword to "no later than about 2026-12-23, sooner if the ledger passes 50,000 events (44,948 on 2026-12-11)", and ship the repair and the first refresh as early as the release allows.

5. **Fail-closed and drift (smaller).** (a) The new marker is a reason on a held event. I did not trace whether event reasons reach the report's "incomplete" list (`report.py` lines 27-35 and 152 list the benign reasons). The plan should check it, and add the marker to the benign list if it does reach it, so a repaired ledger does not print a new warning. (b) The marker records "this field was absent" but not which field name; if the Maintainer later names a different field, held replies marked absent are never retried. The plan should make the marker name the field or state this limit in the README line.

6. **Tier wording.** Standard with an Internal plan review fits. But "adds no new input, file or read" is not accurate: the repair re-reads files, from byte zero, that the ordinary refresh would not read again. They are consent-listed and already read, so I agree this is not a new boundary, and the read stays under the run limit. *Satisfier:* change the sentence to say that, so the tier rests on the true reason.

**Rule impact.** No functional rule is removed or weakened. The default flips from off to on for adopters who have not set a field; the proposal says so and the README line covers it. Existing refusals (consent list, read limit, known counts never changed) are kept.

**Uncertain, not checked:** which transcripts hold the 554 replies and whether they are growing; the byte size of the 6 sessions; whether Antigravity's `input_tokens` already includes cache reads (the proposal flags this itself).
