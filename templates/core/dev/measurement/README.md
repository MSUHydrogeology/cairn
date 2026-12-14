# `dev/measurement/` — project self-instrumentation
Written in [Cairn Plain Language 1.1](../agent_collaboration.md).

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
  rows when the current export is incomplete. When a proposal leads to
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

* **Aggregate lifecycle metrics** — the canonical **structured metrics store**
  (the parseable record a metrics tool reads and writes) plus a **`snapshots/`**
  subdirectory for dated CSV exports or secondary derived outputs. *The store's
  exact filename and format are owned by the metrics tooling, not fixed by this
  convention: reserve the slot, not the name.*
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

* **Opt-in Meter** — Meter does not collect until the person has reviewed
  the proposed provider-log roots and project paths and explicitly enabled
  consent in `~/.cairn/meter.json`. Its private ledger is
  `~/.cairn/meter/ledger.json`; nothing is written into a project, and the
  report is built from the ledger when asked. The recurring work and cost depend on
  selected logs and are unmeasured. `python dev/tools/meter.py refresh --report`
  prints the usage report (add `--json` for the same record as JSON) and joins
  only the current configured project from that successful refresh. Partial or failed runs return a closed
  status and reason; an older report is never used as fallback. `meter.py` with no
  command exits 5 whenever the Meter is not disabled, including when it is
  enabled and working, because this command collects nothing; use `refresh` to
  check collection. Full handoff prints the latest day from the saved ledger
  with `meter.py day` after its locked pre-prune refresh, while Goodnight keeps
  `refresh --report`.
  Add `--recover-recent` to recheck attribution of retained replies.
  That report can include verified totals alongside a partial-recovery label.

  Meter uses a recorded plan step for the run or its verified parent
  (`python dev/tools/intent.py stage --plan <plan> --step <step>`, storing only
  a one-way SHA-256 `run` fingerprint). Let the agent running the step use
  its native session identity. When the runtime does not supply it, use
  `--provider`, `--run-kind` and `--run` with the provider's native ID.
  A delegated sub-agent also needs `--parent-session`. Where a runtime's sub-agent cannot supply its own ID, its parent declares its step before launching it and keeps that step until the sub-agent returns; the Meter then ties the sub-agent's replies to that step. If the parent switches steps, the Meter keeps the launch step only when the parent and child records agree on one launch in the same approved project. A child message alone cannot carry that assignment across a switch. Conflicting evidence or an explicit end by either run stops inheritance. A later parent declaration cannot restart it. The child's own declaration takes precedence. A background sub-agent's Agent call returns its `agentId` at launch, so the parent may instead stage it with `--provider claude --run-kind agent --run <agentId> --parent-session <parent session>`; a foreground call returns the ID only when the sub-agent ends, so it cannot be staged in time. A sub-agent on a different plan replies to the parent's plan until it is staged, so start such a sub-agent in the background and stage it at once. When a step's work is done and the session goes on to other work, run `python dev/tools/intent.py stage --plan <plan> --end` after any sub-agent launched under that step returns (replies after `--end` are untied, including a running sub-agent's); a delegated sub-agent without its own ID must not run `--end`. For work outside any plan, declare a plain name such as `--plan maintenance --step upgrade`, and use `stage --current` to check this run's active or ended step. Each summary (`cairn-meter-project/4`)
  replaces `artifact` with `plan`, `step`, and `tie_status` (`"tied"`,
  `"untied"`, or `"before_run_tracking"`), adds `by_plan_step` (capped at 200
  entries plus an `other` overflow rollup for display), `by_plan`, `untied`, `untied_reasons`,
  `before_run_tracking`, `stage_skipped_lines`, and `session` (the latest session), while
  keeping capability `tier`, `by_tier` rollups, and weighted totals: its tokens priced at
  each model maker's list prices in US dollars per million tokens from the
  project's own price file (`dev/.cairn/meter-models.json`,
  `cairn-meter-models/1`). Cairn ships no prices: fill the file yourself, and
  it weights only this project's replies. The Meter reads it like the stage
  log: no links, no hardlinks, a bounded read. With no file the report gives
  counts and `unknown` weighted tokens (`models_config_missing`); a refused
  file is reported as `models_config_refused`. A missing file does not mark the report
  incomplete; a refused file does. Reader settings for an `antigravity` source live in the optional `tools` key
  of the consent file `~/.cairn/meter.json`, never in a project file.
  Weighted tokens divided by 1,000,000 is about the list price in US dollars.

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
  A weighted total is a reference figure for comparing work, never a bill; a
  table leaves out taxes, subscriptions and introductory prices. A request whose
  prompt is over a model's long-prompt limit (for instance 100,000 or 272,000
  tokens when configured) takes that model's higher weights. A model whose
  `cache_write_mode` is `"unbilled"` prices omitted `cache_write` counts as `0`
  once `fresh_input`, `cache_read`, and `output` are known. A model missing from
  the table gets counts and no weighted total. A reply with an unknown count
  gets no total, and no figure at all where the model has a long-prompt level. A
  reply whose log names the model its turn selected is weighted by that model.
  Configurable `tiers` default to `["high", "medium", "low"]`, with optional
  `prefix` and hyphen-split `segment` tier rules. When the table changes, the
  ledger keeps working: replies still held one by one are weighted by the new
  table at the next refresh, and a day already folded keeps `(plan, step,
  tie_status)` attribution and the weighting of its day. The table date on a
  summary names the current table; a day folded earlier may carry an earlier
  one. For an `antigravity` source, the Meter reads only the configured single
  `log_filename` per conversation (default `transcript.jsonl`), extracts
  optional top-level `model` and the configured `cache_read_field` (defaulting to
  `cache_read_tokens` unless the consent file names another field or `null`), and weights
  matching models accordingly. A refresh also fills a held `antigravity` reply's
  unknown cache-read count once per field setting before its day folds. The report prints each tool, model and tier
  with its replies and weighted tokens (`unknown` without a price). Ledgers at `cairn-meter-ledger/6`,
  `/7` and `/8` are renamed aside in `~/.cairn/meter/` (owner-only, never read)
  and a new ledger is built from the logs on disk; earlier `v3`–`v5` ledgers
  raise `ledger_old_schema`.

  An `antigravity` conversation counts toward the listed project that the most
  of its own saved files name, when that project's file count is at least ten
  times the next project's; if only one project is named, one file is enough.
  It counts toward no project if no project leads that clearly, if no file
  names one, if the search hits a limit (128 MiB, 20,000 entries or 8 folder
  levels per conversation) or if it cannot read a file. A folder named `chunks`
  holds copies, so the search skips it without opening it.
  A project's export then carries `antigravity_project_inferred`, because
  matching text is an inference, not proof; a row whose source is no longer
  listed gets the same label. While any such conversation is
  unattributed, every project's export carries `antigravity_unattributed`, and
  its report shows INCOMPLETE once, on its header line, because those tokens
  may belong to any project. An `antigravity` source also has the saved text
  files in each conversation folder searched for project paths; only how many
  files name each listed project leaves.

  After explicit consent, create the version-1 config at the fixed account
  path with only the approved provider and project paths. The aliases below
  are examples; replace every placeholder with the actual approved value.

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

  `refresh --report` takes no file input: Meter supplies the fresh aggregate
  in memory, and a test-report, inventory, artifact or label option is a usage
  error. The report groups replies and weighted tokens for the latest day and for
  every plan, by tool, model and tier, with replies tied to no plan counted
  separately by reason, in plain columns with no `|`.

## What does NOT belong here — the membership rule

`dev/measurement/` is **measurement**, and the boundary is two-sided:

* **Not an archive.** Historical / closed records live under `dev/**/archive/`.
  This folder is live measurement, not a graveyard of finished work.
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

New folders under `dev/`, and committed briefs or reports used to evade length
limits, require the Maintainer’s permission. This README records purpose; it
does not grant permission.
