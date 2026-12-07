# Custom session routines

<!-- promises: Defines the attended session-start and session-end routines, including limits on Meter consent and private data access. -->

## Session start

At an attended, explicitly requested session-start, offer the opt-in Meter only
when `dev/tools/meter.py` is installed, no enabled consent config exists, and no
remembered refusal appears in this routine. Show the exact provider-log roots
and project paths proposed for consent, the private ledger at
`~/.cairn/meter/ledger.json`, each sanitized project export path, and that
recurring work and cost depend on the selected logs and are unmeasured. Ask
before creating the consent file. The offer reads no provider logs. Unattended starts make no
offer, private-source read or config write.

If the person declines, remember that choice only if they ask: add a
non-private instruction here to reoffer only on request. Otherwise add nothing.

## Goodnight

**Designated handoff owner.** During handoff preparation, before filling in
your own reflection, look across all dates in this checkout’s `dev/reflections/`.
Use only ignored, untracked regular reflection files reached without following
links. Read the written sections of each outstanding reflection. Reread a file
if you are unsure whether an owner has read it. Skip usage attachments and keep
reflection text private. Add each useful lesson in your own words to the
[living takeaways note](../strategy/2026-12-05-claude-reflection-takeaways.md),
using a paragraph or bullet. When a lesson recurs, update the existing explanation.
Leave out private details.
If you still have reflections to read or lessons to save, tell the Maintainer
before the usual prune so it can wait.

**Usage report, every goodnight (reflection-only included).** When Meter is
installed, run `python dev/tools/meter.py refresh --report --json` once, or use the
result if the session-end skill has already run it. On success, do not paste
the `cairn-pulse/1` record into the reflection; it is too long to read.
Summarize it there as two short tables for the current day: replies and
weighted tokens by tool, model and tier, and by the plan or proposal the work
was tied to, with untied work as its own row. Add the coverage the record
states. For a closed
`partial`, `unavailable` or `disabled` receipt, include only the status and
reason as reported; missing or failed usage is never zero. Do not read an older
`meter.json` export in `dev/measurement/`, pass an aggregate path, or commit a
per-project export. If it exits without a valid pulse or closed receipt, report
unavailable without raw diagnostics. Collection reads only roots and projects in
the consent file `~/.cairn/meter.json`; never create or edit it without the
Maintainer's clear yes. Nothing read from a provider log goes into a plan,
test, fixture, commit, report, chat reply or agent prompt except counts, the
meter's own sanitized output, and names on the list kept in this file; any
other name is counted, never shown. The full-handoff pre-prune refresh remains a separate
locked step. Declaring a plan step is in `dev/agent_collaboration.md` > "Plans
and records". Never record raw run IDs or `run_key`
digests in plans, reports, or commits.

## Names that may be shown

`type`, `message`, `id`, `model`, `usage`, `sessionId`, `requestId`, `cwd`,
`timestamp`, `created_at`, `conversationId`, `conversation_id`,
`isSidechain`, `agentId`, `input_tokens`, `output_tokens`,
`cache_creation_input_tokens`, `cache_read_input_tokens`, `cache_read_tokens`, `cache_creation`,
`ephemeral_5m_input_tokens`, `ephemeral_1h_input_tokens`, `totalTokens`,
`toolUses`, `durationMs`, the frame name `task-id`, and the record type names
`assistant`, `attachment`, `user`, `system`, `progress` and
`file-history-snapshot`. The list is the keys the reader reads and the type
names the plan's tests use, nothing more.
