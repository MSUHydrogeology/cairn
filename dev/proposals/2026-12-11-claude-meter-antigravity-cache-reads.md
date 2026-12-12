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
