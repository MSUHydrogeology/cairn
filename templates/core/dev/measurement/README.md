# `dev/measurement/` — project self-instrumentation
Written in [Cairn Plain Language 1.1](../agent_collaboration.md).

<!-- promises: Explains Meter consent, step assignment, cost reports and archive closeout. Keeps the archive instructions under What belongs here. -->

For plan work, [declare the step before work starts](#declare-the-step-before-work-starts). To set up Meter, see [consent](#meter-consent) and [project prices](#price-the-projects-models). To investigate gaps, [read the report](#read-the-meter-report).

## What belongs here

### Archive a plan

1. Declare the archive step with `python dev/tools/intent.py stage --plan <old-plan-path> --step archive --json` and save its single JSON line in a scratch file.
2. Run `python dev/tools/archive.py --refresh-meter <plan-paths>` to preflight the batch and request one refresh under existing consent. Report the archiver's warning if current costs could not be verified.
3. Commit the archive move. A failed archive commit leaves the step active.
4. In the same run, pass the saved line on stdin to `python dev/tools/intent.py stage --plan <old-plan-path> --close-archive`. An unrelated commit can arrive before this close.

Declare proposal drafting and review against the exact proposal path. The archive table labels proposal rows by source and preserves earlier measured rows when the current report is incomplete. When a proposal leads to several plans, identify the one that carries these costs and mark each other plan `**Proposal costs**: omit` when opening it.

Archive selects all matching plan and eligible proposal rows before the display limit. If Meter cannot return them within its byte limit, the archive warns and preserves saved costs. For each table, the attribution percentage counts all recorded project replies on UTC days with measured work on this plan or its included proposal. The numerator counts replies assigned to any plan or proposal on those days. Days with no matching work drop out. Without dates, the table shows no rate. Test time and test files belong to the step, so count them once across its model rows.

### Linked worktrees

Meter reports on the exact registered checkout. If a linked worktree is unconfigured, the archiver uses the verified main checkout's report when that checkout is registered. This recovers only costs already attributed to the main checkout. A saved report reads the ledger without collection. An explicit refresh reads the sources and projects covered by existing consent once per batch.

A linked worktree can share its claim log while Meter reads that checkout's local stage log. For a chat launched in the worktree, use `python dev/tools/intent.py --log-path dev/intents.jsonl stage` from its root and use the same log override when closing the archive step. A chat launched in the main checkout still has its usage there.

### Other measurement records

* **Agent turnaround pilot** — The coordinator saves the JSON from `python dev/tools/intent.py stage --plan <plan> --step <step> --json` and a unique dispatch ID before launch. On return, pipe one JSON line to `python dev/tools/archive.py --record-turnaround` with `stage` (the saved stage object), `id` (32 lowercase hex digits), `model` (the requested model), `tier` and `elapsed_ms` (from the coordinator's monotonic clock). The recorder requires macOS or Linux and an ignored `agent-turnaround.jsonl` in this directory. The archive shows summed turnaround and dispatch count separately from usage.
* **Aggregate lifecycle metrics** — The collector defines the store's name and format. Dated exports and other derived results belong in `snapshots/`.
* **Operational ledgers** — A tool appends a record as work happens. Ignore generated ledgers in Git. Keep the reader with the project's tools so it can report earlier measurements without repeating the work.

## Meter consent

Collect only after the person has reviewed the exact provider-log roots and projects and explicitly agreed. Installation creates no consent file or ledger. Meter reads version 1 of `~/.cairn/meter.json` in the account's home folder. On Mac and Linux the account determines that folder independently of `HOME`. Meter checks the contents of the file, not its author.

After consent, replace the example paths and Git remote with the approved values. A source names its tool (`codex`, `claude` or `antigravity`). Each project names its absolute checkout path and Git remote as written.

```json
{
  "version": 1,
  "enabled": true,
  "sources": [{
    "alias": "codex-main",
    "tool": "codex",
    "root": "/approved/absolute/provider-log-root"
  }],
  "projects": [{
    "alias": "project",
    "path": "/approved/absolute/project-path",
    "remote": "git@host:team/project.git"
  }]
}
```

Meter keeps usage records in the private ledger at `~/.cairn/meter/ledger.json`. Collection writes nothing into a project. Archiving a plan writes aggregate costs into the plan. Recurring work and cost depend on the selected logs and are unmeasured. The first refresh marks the start of collection. It does not count earlier replies. `python dev/tools/meter.py --json` checks configuration only. It exits 5 even when enabled and working. Use `python dev/tools/meter.py refresh --json` for a collection receipt.

A Windows working folder recorded by a `codex` source can differ from its checkout path in Windows Subsystem for Linux (WSL). The consent file can include up to 64 exact mappings under `workdir_maps`, for example `[{"source":"codex-main","workdir":"C:\\Work\\sample","project":"project"}]`. The label must differ from project paths. Meter compares it as text for that source only. It never opens the label as a path or writes it to the ledger or reports. A map change does not reassign saved events.

The command in `dev/tools/meter.py` loads three built-in readers from `dev/tools/_meter/providers/`. Each translates one log format. The shared code in `dev/tools/_meter/core/` checks consent, reads the approved files, assigns replies to plans and calculates costs. Choosing a source in the consent file selects an installed reader.

### Collection limits and recovery

Meter skips links under approved source roots. A refresh resumes from a verified complete line and can read limited earlier context. It checks the file through the end of the read before saving usage. `rebuild --json` uses the same collection path and does not backfill older logs. Meter no longer reads usage exported to the project’s measurement folder.

Meter normally combines older replies into daily totals after 14 days or earlier to keep about 50,000 individual events. It keeps the plan, step and assignment status. Older totals may lack the cause of a missing assignment. Recent recovery preserves direct counts, established assignments and daily totals. A fresh conflict can invalidate an inherited link.

| Receipt | What it means |
|---|---|
| `disabled` or `unavailable` | Missing configuration disables collection. Invalid configuration makes it unavailable. Check consent before changing it. |
| `catching_up` | A limit or unreadable log interrupted collection. Run `refresh` again and investigate if the same reason persists. |
| `source_too_large` | A copied history from a `codex` source may exceed the 512 MiB verification limit. An `antigravity` line over 8 MiB also prevents reading that log. |
| `ledger_busy` | A live local refresh keeps its lock. A dead or remote run's lease can take 15 minutes to expire. |

Full handoff continues pruning after `ok`, `disabled` or a recognized partial receipt (`catching_up`, `source_too_large`, `retained_recovery_partial`). An unrecognized refresh failure skips both prunes and exits 5. If only the daily display fails, the handoff warns and pruning continues. Overall coverage remains unknown.

Meter writes a temporary file beside the ledger and replaces the ledger atomically. Where file modes apply, the ledger is owner-only. A refresh renews its lock about once a minute. Agent turnaround and test time come from measurements linked to steps. Meter drops old provider command timings when it saves usage.

## Declare the step before work starts

1. From the project root run `python dev/tools/intent.py stage --plan <plan> --step <step>`. Use the exact repository-relative path for a plan or proposal. For work outside plans, use a plain name such as `--plan maintenance --step upgrade`.
2. To check the active declaration, run `python dev/tools/intent.py stage --current`. A claim signals which files you intend to edit. It does not declare a step.
3. If a delegated agent cannot supply its own ID, declare the parent's step before launch and keep it active until the agent returns. A later declaration cannot fill a missing launch step.
4. When the work ends and the session moves on, run `python dev/tools/intent.py stage --plan <plan> --end` after the children return. A child without its own ID must not end the parent's step. The archive close command already ends the archive step.

Use the runtime's native identity when available. The stage stores a one-way SHA-256 fingerprint. If the runtime does not supply an ID, give `--provider`, `--run-kind` and `--run` with the native ID. Only `--provider claude --run-kind agent` needs its parent session, supplied by the environment or `--parent-session`. For a child thread use `--provider codex --run-kind thread`. For a conversation use `--provider antigravity --run-kind conversation`.

A child working on a different plan needs its own declaration. For `--run-kind agent`, launch it in the background and stage it immediately with `--provider claude --run-kind agent --run <agentId> --parent-session <parent session>`. A foreground call returns its ID only when the agent finishes.

The child's own declaration wins. Declare the parent step before launch. A verified launch can keep that step through later switches. A disputed launch or an explicit end by a contributing run stops inheritance. A later parent declaration cannot restart it.

* For `codex`, Meter accepts a direct launch event or a paired `spawn_agent` call and result. The returned task name must match one child's path and recorded parent. Its creation time must fall within the call, with no change of step during launch.
* For `claude`, Meter matches an Agent or Task request with its result. A child can pass a step through one intermediary. For that nested launch, Meter uses the structured child ID when available. Otherwise it can use the final ID and usage block when the child's own log agrees on source, session, project and timing. A copied block could misassign costs if the real launcher is missing. Only the child's log contributes usage.

For a paired launch, Meter can assign retained replies from before the child's first declaration. The declaration must start work on the same plan or proposal in the same project. Meter estimates the earlier step from the parent's step at launch. If the child first declares another document or ends work, those early replies stay unassigned. Meter leaves replies already combined into daily totals alone.

Treat inherited assignments as estimates. Missing records, deeper chains and ambiguous matches can leave replies unassigned. Check the reasons below before requesting recent recovery.

## Read the Meter report

| Question | Command from the registered checkout |
|---|---|
| What was the latest recorded UTC day? | `python dev/tools/meter.py day` reads the saved ledger without collecting. |
| What is assigned and what is missing? | `python dev/tools/meter.py refresh --report` collects under existing consent. Add `--json` for `cairn-meter-report/1`. |
| Can recent assignments be recovered? | `python dev/tools/meter.py refresh --recover-recent --report` rechecks retained evidence within the same limits. |

Read the assigned and recorded counts beside the percentage. The day report uses the latest recorded UTC day. The full report also includes all retained replies. The JSON report gives both counts and the percentage in `attribution.day` and `attribution.all`. The percentage is null when there are no recorded replies. An old assignment gap does not mean collection failed. An interrupted reread still reports `retained_recovery_partial` for that attempt. Other collection failures keep their status and reason. Goodnight uses the full report. Full handoff also runs `day` after its pre-prune refresh.

The full report groups replies and weighted tokens by tool, model and tier for the latest day and session. It also lists plan totals. Look under **Replies tied to no plan, by reason** or in `untied[].causes` in the JSON report. These counts cover the project across recorded days. A missing launch means Meter could not verify the link. A parent without a step at launch needs an earlier declaration next time. Leave replies after an explicit end unassigned unless the run starts another step. A trailing `+` marks a subtotal with unpriced replies.

The internal project summary (`cairn-meter-project/4`) includes `by_plan_step` (up to 200 entries plus an overflow row for display), `by_plan`, `by_tier`, `session`, `untied`, `untied_reasons`, `before_run_tracking` and `stage_skipped_lines`. The archive selects the exact paths before the display limit.

`refresh --report` takes no file input. Meter supplies the fresh aggregate in memory. A test-report, inventory, artifact or label option is a usage error.

## Price the project's models

Use `dev/.cairn/meter-models.json` in the project registered with Meter. Cairn ships no price table. Verify the exact model IDs and standard rates against the provider's published prices. The tier alone does not supply a price. A missing table (`models_config_missing`) leaves counts visible with unknown weights. A refused table (`models_config_refused`) also marks coverage incomplete. Meter limits the read and refuses links and hardlinks. Reader settings such as `tools` belong in the consent file, never the price file.

Each pair is a numerator and denominator in US dollars per million tokens. For example, `[2, 5]` represents $0.40. Divide weighted tokens by one million to estimate the list price. The example below needs actual values in place of the angle brackets.

```
{
  "schema": "cairn-meter-models/1",
  "ratio_version": "cairn-api-token-index/<YYYY-MM-DD, the day you copied the prices>",
  "tiers": ["frontier", "high", "medium", "low"],
  "models": {
    "<model id>": {
      "tier": "<one of the tiers>",
      "prefixes": ["<model id>-"],
      "fresh_input": [<numerator>, <denominator>],
      "cache_read": [<numerator>, <denominator>],
      "output": [<numerator>, <denominator>],
      "cache_write_mode": "<ttl_split or unbilled>"
    }
  },
  "tier_rules": [{"prefix": "<model id prefix>", "tier": "<tier>"}]
}
```

Date `ratio_version` as `cairn-api-token-index/YYYY-MM-DD`. Each model can add a `long_prompt` object with `over_tokens` and the replacement rates. When input exceeds the threshold, those rates apply to the whole request. Fresh and cached input both count toward it.

* Use `unbilled` for logs without a separate write charge in this estimate. Meter treats an omitted write count as zero when fresh input, cached input and output are known. A positive write count stays unpriced.
* With `ttl_split`, supply `cache_write_5m` and `cache_write_1h` pairs at each price level. Writes count toward the input threshold. Do not reuse these fields for different retention periods.
* An unknown required count or price leaves the total unknown. The `codex` reader uses the model selected for the turn. Tiers default to `high`, `medium` and `low`. Optional `tier_rules` match a prefix or a hyphen-separated segment.

Meter applies the current table to individually retained replies when building a report. Daily totals already combined keep their earlier weights. A summary's table date identifies the current table. Archived plans keep their saved figures until explicitly updated.

## How Meter identifies the project

* For `claude` sources, the working folder must match the registered checkout or a folder inside it, and the log must be under an approved root. Meter uses the earliest piece of a reply within a refresh. It does not double-count a finished agent's summary. A summary without a matching transcript marks coverage incomplete.
* For `codex` sources, Meter checks the working folder and compares any recorded repository remote with the configured remote. Meter does not open the project's Git settings for that comparison.
* For `antigravity` sources, Meter searches saved conversation files for registered project paths. Only counts leave this search. It skips `chunks` folders and links. With a stage declaration, exactly one project must be declared and the files must name it. Without a declaration, one named project suffices. If files name several projects, the leader needs at least ten times as many files as the runner-up by default. An incomplete search leaves the project unknown. Default limits are 128 MiB, 20,000 entries and eight folder levels per conversation.

The JSON report flags inferred project matches with `antigravity_project_inferred`. A source no longer listed also gets that label. An unresolved conversation adds `antigravity_unattributed` to every project's JSON diagnostics.

The `antigravity` reader uses one configured `log_filename` per conversation (default `transcript.jsonl`), the top-level `model` and `cache_read_field` (default `cache_read_tokens`, or another field or `null` in the consent file). A refresh can fill a retained reply's unknown cache-read count once per field setting before it becomes part of a daily total.

## Older ledgers

A refresh sets aside `cairn-meter-ledger/6`, `/7` and `/8` in the private ledger folder. It starts a new ledger and leaves the old file unread thereafter. Versions 3 through 5 return `ledger_old_schema`. Moving the old file aside starts a new record at the next refresh. Earlier usage will be absent.

## What does NOT belong here — the membership rule

`dev/measurement/` is **measurement**, and the boundary is two-sided:

* **Not an archive.** Historical / closed records live under `dev/**/archive/`. This folder is live measurement, not a graveyard of finished work.
* **Not framework-adopter state.** The Cairn lockfile, base cache, and `profile.yml` live in `dev/.cairn/` — scaffold-tool / framework-relationship machinery, not process-health measurement.

Two calls that are **tempting but excluded** (the guard made concrete):

* **The work-intent log is active coordination state** — who is editing what, right now — not a kept measurement record. It **stays put** (wherever the coordination tooling homes it), it does not move here.
* **`dev/reflections/` is ephemeral** — per-session, pruned — not a durable measurement record. It **stays put**.

The two-sided exclusion — *not an archive, not adopter state* — is what keeps this folder from becoming a miscellaneous junk drawer. A file that is neither an aggregate metric nor a measurement-feeding operational ledger does not belong here.

New folders under `dev/`, and committed briefs or reports used to evade length limits, require the Maintainer’s permission. This README records purpose; it does not grant permission.
