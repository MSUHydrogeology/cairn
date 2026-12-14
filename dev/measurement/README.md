# `dev/measurement/` — project self-instrumentation

This folder holds the records a project keeps to **measure its own process
health** — aggregate lifecycle metrics and the operational ledgers that feed
them.

## What belongs here

* **Plan costs at archive.** Declare the archive step with
  `python dev/tools/intent.py stage --plan <old-plan-path> --step archive --json`
  and save its single JSON line in a scratch file. Run
  `python dev/tools/archive.py --refresh-meter <plan-paths>` to preflight the
  batch and request one refresh under the existing consent. Commit the archive
  move. In the same run, pass the saved line on stdin to
  `python dev/tools/intent.py stage --plan <old-plan-path> --close-archive`.
  An unrelated commit can arrive before this close. A failed archive commit
  leaves the stage active. Report the archiver's warning if current costs
  could not be verified.

  Declare proposal drafting and review against the exact proposal path. The
  archive table labels proposal rows by source and preserves earlier measured
  rows when the current report is incomplete. When a proposal leads to
  several plans, identify the one that carries these costs and mark each
  other plan `**Proposal costs**: omit` when opening it.

  The report belongs to the exact checkout registered with Meter. If a linked
  worktree is unconfigured, the archiver uses the verified main checkout's
  report when that checkout is registered. This recovers only costs already
  attributed to that project; it does not attribute worktree usage to it.
  The archive requests all matching plan and eligible proposal rows before the display limit. If the Meter cannot return them within its byte limit, the archive warns and preserves saved costs.
  The full report counts replies by cause, such as a missing launch or an ended step. Older daily totals without that detail stay unclassified.
  A saved report reads the ledger without collection. An explicit refresh reads
  the sources and projects covered by existing consent, once per batch.
  A linked worktree can share its claim log while Meter reads that checkout's
  local stage log. For a chat launched in the worktree, use
  `intent.py --log-path dev/intents.jsonl stage` from its root and use the
  same log override when closing the archive step. A chat launched in the
  main checkout still has its usage there.

* **Agent turnaround pilot** — the coordinator captures `intent stage --json`
  and a unique dispatch ID before launch. On return, it pipes one JSON line to
  `python dev/tools/archive.py --record-turnaround` with `stage` (the saved
  stage object), `id` (32 lowercase hex digits), `model` (the requested model),
  `tier` and `elapsed_ms` (from the coordinator's monotonic clock). The recorder
  requires macOS or Linux and an ignored `agent-turnaround.jsonl` destination
  in this directory. The archive reports summed turnaround and the number of
  observed dispatches alongside Meter's separate usage measurements.

* **Aggregate lifecycle metrics** — a structured metrics store when a collector
  owns one, plus a **`snapshots/`** subdirectory for dated exports or secondary
  derived outputs. *The store's exact filename and format are owned by the
  metrics tooling, not fixed by this convention: reserve the slot, not the
  name.*
* **Machine-appended operational ledgers, and the readers that render them** —
  a tool appends one line
  per event, accumulated as work happens, with a companion reader that renders
  the accumulation for a human without re-running whatever produced it. Reserve
  the slot for both halves, and note that they are not kept the same way: the
  ledger is a regenerated **output**, so it belongs in the project's ignore
  rules like any other generated file, while its reader is source and lives
  with the project's other tooling. The reason to keep one at all is that a
  figure which must be re-measured every time it is wanted *will* be
  re-measured every time it is wanted, and lost again in between.

* **Opt-in Meter collection** — `tools/meter.py` reads consent from
  `~/.cairn/meter.json` in the account's home folder (not the `HOME` variable,
  on Mac and Linux); installation creates no configuration or ledger. It reads
  only what the file lists, and only counts leave a log (an `antigravity` source
  also has the saved text files in each conversation folder searched for project
  paths; only how many files name each listed project leaves). The file's content is
  checked, not who wrote it. The config is version 1 with `enabled`, `sources`,
  and `projects`. A source names an alias, a tool (`codex`, `claude`, or
  `antigravity`) and the absolute root to scan; a project names an alias, its
  absolute path and its Git remote, taken as written. For example, replace
  these paths and remote with the locations you intend to include:
  ```json
  {
    "version": 1,
    "enabled": true,
    "sources": [{
      "alias": "codex-main",
      "tool": "codex",
      "root": "/absolute/path/to/provider-data"
    }],
    "projects": [{
      "alias": "cairn",
      "path": "/absolute/path/to/project",
      "remote": "git@host:team/project.git"
    }]
  }
  ```

  Windows Codex Desktop logs name the Windows folder, which no WSL project path
  equals. To count that usage for a project, add an optional `workdir_maps`
  list (up to 64 entries). Each entry names a `codex` source alias, one exact
  Windows folder label and a project alias, for example
  `{"source": "codex-main", "workdir": "C:\\Users\\someone\\Work\\sample", "project": "cairn"}`.
  The label is compared as text for that source only: it is never opened, joined
  to a path or written to the ledger, summary or report, and it must not equal a
  project path. A map change does not re-attribute events already in the ledger.

  The bare `python dev/tools/meter.py --json` command checks only whether
  configuration is disabled, enabled or unavailable; it does not collect. `meter.py`
  with no command exits 5 whenever the Meter is not disabled, including when it is
  enabled and working, because this command collects nothing; use `refresh` to check collection.
  `python dev/tools/meter.py refresh --json` reads only configured source roots
  (skipping links), updates the ledger at
  `~/.cairn/meter/ledger.json`. It writes nothing into any project: the report
  (usage counts, usage dates, model names and plan names) is built from the
  ledger when asked, and an older `dev/measurement/meter.json` export is no longer
  written or read. Where the system has file modes only you can read the
  ledger. The ledger is written beside its place and renamed in (the temporary
  file is named `.cairn-write-*`). The lock is renewed about once a minute while
  a run goes on. A live run on this machine is never taken over; a lock whose run
  died, or sits on another machine, is taken over once its lease is 15 minutes old,
  so a run killed mid-way can make the next say `ledger_busy` until then. `rebuild --json` takes the same path; neither is scheduled.
  Counting starts at a source's first run: the Meter records where each log ends
  and counts nothing before that, and `rebuild` does not back-fill, except that
  each refresh fills a held Antigravity reply's unknown cache-read count once per
  field setting before its day folds. Later runs
  resume from the last verified complete line and read limited earlier context
  where attribution needs it. Meter checks the file through the end of the
  read before recording new replies. Copied Codex forks still need the bounded
  whole-history proof. Use `refresh --recover-recent --report --json`
  to recheck attribution of recent replies already in the ledger.
  This uses the same consent and read limits. It preserves direct counts,
  established assignments, and folded totals. The report marks partial
  recovery when retained evidence cannot be verified or assigned.
  Agent and test durations use measurements linked to intent stages. Meter
  refresh removes old provider command timing from its ledger when it saves
  usage. The report shows provider timing as unknown, including for older
  saved Meter reports.
  Usage events older than 14 days (or beyond
  50,000) are folded into daily totals keeping `(plan, step, tie_status)`
  attribution instead of per-artifact splits. A run
  that stopped at its limit or could not open a log prints `meter partial:
  catching_up` and exits 5; run `refresh` again until it prints `ok`. A Codex
  log that needs a whole-history proof can still exceed the 512 MiB limit
  (`meter partial: source_too_large`). An Antigravity log with a line over
  8 MiB is also skipped.
  While the receipt is `ok`, `disabled`, or a named partial reason
  (`catching_up`, `source_too_large`, or `retained_recovery_partial`),
  `python tools/session.py session-end --handoff` continues the prunes; unrecognized
  failures skip both prunes and exit 5. The summary lists
  `incomplete` among its coverage reasons and the report's coverage line names
  the incomplete reasons. An older ledger is refused with
  `ledger_old_schema`; move `~/.cairn/meter/ledger.json` aside to start a new one.
  A Claude record counts toward a project when its own working folder is the
  project's or lies inside it and its log is under an approved root. The Meter
  does not open the project's Git settings, so `current_local_verified` and
  `proven` mean that the folder matched; a Codex log that names its repository
  is still compared with the remote in the config. A Claude reply logged in
  several pieces is dated by its earliest piece, unless the pieces fall in two
  refreshes. Summaries of finished sub-agents are not counted; one that cannot
  be tied to a read transcript prints INCOMPLETE for every project until the
  ledger is replaced (a new ledger counts nothing before its first refresh).
  Missing configuration stays disabled, and invalid configuration is
  unavailable. Aggregate coverage remains globally unknown; the output does not
  claim complete project history.

  Meter uses a recorded plan step for the run or its verified parent
  (`python dev/tools/intent.py stage --plan <plan> --step <step>`, storing only
  a one-way SHA-256 `run` fingerprint). Let the agent running the step use
  its native session identity. When the runtime does not supply it, use
  `--provider`, `--run-kind` and `--run` with the provider's native ID.
  A delegated sub-agent also needs `--parent-session`. Where a runtime's sub-agent cannot supply its own ID, its parent declares its step before launching it and keeps that step until the sub-agent returns; the Meter then ties the sub-agent's replies to that step. If the parent switches steps, the Meter keeps the launch step only when the parent and child records agree on one launch in the same approved project. A child message alone cannot carry that assignment across a switch. Conflicting evidence or an explicit end by either run stops inheritance. A later parent declaration cannot restart it. The child's own declaration takes precedence. A background sub-agent's Agent call returns its `agentId` at launch, so the parent may instead stage it with `--provider claude --run-kind agent --run <agentId> --parent-session <parent session>`; a foreground call returns the ID only when the sub-agent ends, so it cannot be staged in time. A sub-agent on a different plan replies to the parent's plan until it is staged, so start such a sub-agent in the background and stage it at once. When a step's work is done and the session goes on to other work, run `python dev/tools/intent.py stage --plan <plan> --end` after any sub-agent launched under that step returns (replies after `--end` are untied, including a running sub-agent's); a delegated sub-agent without its own ID must not run `--end`. For work outside any plan, declare a plain name such as `--plan maintenance --step upgrade`, and use `stage --current` to check this run's active or ended step. Each summary (`cairn-meter-project/4`)
  replaces `artifact` with `plan`, `step`, and `tie_status` (`"tied"`,
  `"untied"`, or `"before_run_tracking"`), adds `by_plan_step` (capped at 200
  entries plus an `other` overflow rollup for display), `by_plan`, `untied`, `untied_reasons`,
  `before_run_tracking`, `stage_skipped_lines`, and `session` (the latest session), and
  keeps capability `tier`, `by_tier` rollups, and weighted totals: its tokens priced at
  the model maker's public list prices, in US dollars per million tokens, from
  the project's own price file (`dev/.cairn/meter-models.json`, schema
  `cairn-meter-models/1`). Cairn ships no prices: each project fills its own
  file, and a project's file weights only that project's replies. The Meter
  reads it like the stage log: no links, no hardlinks, a bounded read. A
  project with no file gets counts and `unknown` weighted tokens, reported as
  `models_config_missing`; a refused file (a link, a `tools` block, bad shape
  or too large) is reported as `models_config_refused`. A missing file does not
  mark the report incomplete; a refused file does. Reader settings for Antigravity live in the optional
  `tools` key of the consent file `~/.cairn/meter.json`, never in a project
  file. Weighted tokens divided by 1,000,000 is about the list price in US dollars.

  The file's shape (angle brackets mark what you fill in; this is not valid JSON
  until you do):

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
  The Meter refuses a `ratio_version` that does not match `cairn-api-token-index/YYYY-MM-DD`.
  A weighted total is a reference figure for comparing work, never a bill; the
  table leaves out taxes, subscriptions and introductory prices (Gemini 4 Argon's,
  which ends 2026-11-30, is not used). A request whose prompt is over a model's
  long-prompt limit (100,000 tokens for Claude Haiku 5.5, 272,000 for the OpenAI
  models listed) takes that model's higher weights. A model with `cache_write_mode`
  set to `"unbilled"` prices omitted `cache_write` counts as `0` once
  `fresh_input`, `cache_read`, and `output` are known (leaving non-zero writes
  `unknown`). A model missing from the table gets counts and no weighted total.
  A reply with an unknown count gets no total, and no figure at all where the
  model has a long-prompt level. A Codex reply is weighted by the model its turn
  had selected. Configurable `tiers` default to `["high", "medium", "low"]`,
  while Cairn configures `["frontier", "high", "medium", "low"]` (putting Fable,
  Astra, and Carbon in `frontier`), plus `prefix` and hyphen-split `segment`
  rules. When the table changes, the ledger keeps working: replies still held
  one by one are weighted by the new table at the next refresh, and a day already
  folded keeps the weighting of its day. The table date on a summary names the
  current table; a day folded earlier may carry an earlier one. For an
  `antigravity` source, the Meter reads only the configured single
  `log_filename` per conversation (`transcript.jsonl`, skipping duplicates),
  extracts top-level `model` and the configured `cache_read_field`
  (defaulting to `cache_read_tokens` unless the consent file names another field or `null`), and weights matching models accordingly. The report
  prints each tool, model and tier with its replies and weighted tokens
  (`unknown` without a price).
  Older `v3`–`v5` ledgers are refused with `ledger_old_schema`, while
  `cairn-meter-ledger/6`, `/7` and `/8` are renamed aside in `~/.cairn/meter/`
  (owner-only, never read) and a new ledger is built from the logs on disk.

  An `antigravity` conversation counts toward the listed project that the most
  of its own saved files name, when that project's file count is at least ten
  times the next project's; if only one project is named, one file is enough.
  It counts toward no project if no project leads that clearly, if no file
  names one, if the search hits a limit (128 MiB, 20,000 entries or 8 folder
  levels per conversation) or if it cannot read a file. A folder named `chunks`
  holds copies, so the search skips it without opening it.
  A project's report then carries `antigravity_project_inferred`, because
  matching text is an inference, not proof; a row whose source is no longer
  listed gets the same label. While any such conversation is
  unattributed, every project's report carries `antigravity_unattributed`, and
  its coverage line names it, because those tokens
  may belong to any project.

  To refresh and print the usage report, run
  `python dev/tools/meter.py refresh --report` (add `--json` for the same record as
  JSON, `cairn-meter-report/1`). The report joins only the
  current configured project from that successful refresh; if the current
  directory is unconfigured or ambiguous, usage remains unknown. Partial and
  failed refreshes return a closed status and reason, never an older report.
  The default `refresh --json` receipt is unchanged; full handoff prints the
  latest day from the saved ledger with `python dev/tools/meter.py day`, while
  Goodnight keeps `refresh --report`.

  `refresh --report` takes no file input: Meter supplies the fresh aggregate
  in memory, and a test-report, inventory, artifact or label option is a usage
  error. The report groups replies and weighted tokens for the latest day and for
  every plan, by tool, model and tier, with replies tied to no plan counted
  separately by reason, in plain columns with no `|`.

## What does NOT belong here — the membership rule

`dev/measurement/` is **measurement**, and the boundary is two-sided:

* **Historical evidence.** The [release evidence index](../release/README.md#historical-snapshot)
  identifies the Git revisions that preserve Cairn’s closed measurement records.
* **Not framework-adopter state.** The Cairn lockfile, base cache, and
  `profile.yml` live in `dev/.cairn/` — scaffold-tool /
  framework-relationship machinery, not process-health measurement.

Two calls that are **tempting but excluded** (the guard made concrete):

* **The work-intent log is active coordination state** — who is editing what,
  right now — not a kept measurement record. It **stays put** (wherever the
  coordination tooling homes it), it does not move here.
* **`dev/reflections/` is ephemeral** — per-session, pruned — not a durable
  measurement record. It **stays put**.

The two-sided exclusion — *not an archive, not adopter state* — is what keeps
this folder from becoming a miscellaneous junk drawer. A file that is neither an
aggregate metric nor a measurement-feeding operational ledger does not belong
here.

