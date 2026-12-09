# Plan: Rebuild the Meter as one tool in components and retire Pulse

**Source proposal**: dev/proposals/archive/2026-12-07-claude-meter-and-pulse-split.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Build summary

Cairn's usage Meter becomes a short launcher over a folder of single-purpose component files, Pulse and the project's `meter.json` copy go away, the price table moves out of the code into a file the adopting agent fills, and archive and session-end print their tables from the ledger.

## What exists

Measured 2026-12-08 with `grep` on top-level `def` lines and `wc -l`; nothing run. Cited by name because other implementers are editing the installer files.

- **Sizes.** `templates/skills/_lib/meter.py` is 6,318 lines and `pulse.py` 1,878. `dev/tools/` holds byte copies of both. `read_records` (the three provider readers) is still the largest function and moves unchanged.
- **The model to copy is the session split, which is done.** `session.py` is a launcher over `_session/`: it loads the package by path from its own folder, refuses a link, an outside folder or a missing package, and forwards test patches to moved code. It gets its folder from `repo_root.tool_dir()`, so a project `tools/` folder is never chosen. Rows for each file sit in `_SKILLS_MAPPINGS` (`install/_scaffold/config.py`) and the `skills` rows of `layout_catalog.py`.
- **Shared helpers are real now but private-named.** `_session/contained.py` holds `_write_replacing`, `_read_regular_bytes` and `_assert_within`; `_session/lock.py` holds `HandoffLock`; `git_read.py` holds `_checked_bytes` and `_is_reparse`. The Meter has its own `_read_limited`, `_read_account_json`, `_is_link`, `_write_beside_and_rename` and `_take_lock`.
- **`_intent/record_io.read_log` cannot replace `_capture_project_stages`.** `_intent/` belongs to the team-gated `work-intents` module; the Meter ships to every adopter. The proposal's list included it; this plan drops that swap for that reason.
- **Who calls the Meter.** `archive.py` loads it by path (`_meter_checkout`, `_read_costs`, `_refresh_costs`) and reads `meter._PULSE` and `dev/measurement/meter.json`. `_session/handoff.py` runs `meter.py refresh --json` as a child (`_meter_refresh_before_prune`) and parses the `cairn-meter-refresh/1` receipt. `upgrade.py` (`_meter_task_block` use) offers the "Turn on the usage meter" board task unless `dev/measurement/meter.json` exists. `tests/audit_report.py` (does not ship) loads `pulse.py` for its `--pulse-input` mode. `dev/release/security_check.py` and `tests/test_security_check.py` carry an exemption row for Pulse's one XML parse (the test comparison).
- **The price table is copied into the code.** `BUILTIN_MODELS_CONFIG` in `meter.py` is a copy of `dev/.cairn/meter-models.json`; `load_models_config` falls back to it when `~/.cairn/meter-models.json` is absent. That file does not ship to adopters today. The table is applied account-wide, at refresh, to every reply still held one by one; a folded day keeps its weights.
- **A bar kept, narrowed.** `load_models_config` refuses a table inside any approved `projects` or `sources` folder, on purpose (the 2026-11-22 review called it repository config injection). The file also holds the Antigravity reader settings (`tools`). Step 4 lifts the bar for prices only, per project.
- **Neighbours.** The light proposal "Have every tool find its folder through `repo_root.py`" also edits `meter.py` and `pulse.py` (`__file__` uses). The new launcher uses `tool_dir()` from the start, so that plan should skip them. The test regroup plan for the Meter follows this one.

## The work

Every step is its own commit, copies the template folder to `dev/tools/` in that commit, and runs `cmp -r`. Moved bodies are cut and pasted, shown byte-identical in the commit. Deliberate edits are named here; the commit body lists each output difference.

1. **Measure, no code.** With `ast`, list the tests that read private names of `meter.py` and `pulse.py`, every `__file__` use, every `_PULSE.` use, and every caller above. On one synthetic log per provider (reuse the `tests/test_meter.py` fixtures) record the receipt, report and ledger bytes, kept outside the repo, as the "before". The fixture project carries a `dev/.cairn/meter-models.json` copied from the built-in table, so step 4 does not change the "before".
2. **Launcher, package and seams.** Create `templates/skills/_lib/_meter/` (installed as `dev/tools/_meter/`) with a temporary `core.py` holding `meter.py`'s body unchanged; `meter.py` becomes the launcher, copying `session.py`'s load, refusals and write-forwarding facade, folder from `tool_dir()`. One test patch point for the clock, account home and limits reaches moved code. A launcher that cannot load `_meter/` or `pulse.py` gives the closed `unavailable` receipt (exit 5, never `partial`, since `partial` lets the prune go on); named test in `tests/test_meter_split.py`. Add the public call `meter.plan_costs(root, refresh)`; archive keeps its reads until step 5. Add install rows (`_SKILLS_MAPPINGS`, `layout_catalog.py`, lockfile, the upgrader's CRLF check as for `git_read.py`), the "Guards" lists of `tests/test_meter.py` and `tests/test_replacement_tools.py`, and the byte-copy sentence in `protected-surfaces.md`.
3. **Remove what serves none of the four jobs**, one commit each: the test comparison and artifact reader (with `tests/audit_report.py`'s `--pulse-input` and its `pulse.py` loader in the same commit, the two `security_check` exemption rows and the XML sentence in `python-security.md`); report versions 1 to 3; the "waits" checks; the effect of `requested_accounts` (key still accepted; when non-empty the report says once it is no longer honoured); the in-place upgrade of ledgers of schema 6 to 8. An older ledger is renamed aside in `~/.cairn/meter/`, owner-only, before the new one is written, and is never read; the new one is rebuilt from the logs on disk. The `refresh --report` test, artifact and label flags become usage errors.
4. **The price file (Amendment).** One file per project, `dev/.cairn/meter-models.json`, format `cairn-meter-models/1` for prices and tiers; no file ships; `BUILTIN_MODELS_CONFIG`, the `"builtin"` source and `models_config_builtin` go.
   - *Each project's file weights only that project's replies.* A refresh reads the file of each consented project by that project's consent path. A project with no file, a refused file or an unpriced model gets counts and `unknown`, never zero, and its stored weights are not touched by another checkout's refresh. Replies tied to no project get counts only. A folded day keeps its weights. Named test: two projects, one file, one none.
   - *The file may not set how logs are read.* The project file refuses a `tools` block. Reader settings (the Antigravity file, cache-read field and bounds) move to an optional key in the consent file `~/.cairn/meter.json`, with the same checks, else the validator's defaults; Cairn's own file loses its `tools` block and the Antigravity change is a listed difference.
   - *Read like the stage log.* Same walk as `_capture_project_stages`: refuse a link at the project folder, `dev`, `dev/.cairn` and the file, compare the resolved path, then the bounded no-follow read (256 KB, one link only). A refused file is reported "refused", not "no price file". The old bar against a table inside a project folder stays for log folders; `~/.cairn/meter-models.json` and the consent key `models_config` are accepted and ignored.
   - *Install and upgrade.* A board task beside `_meter_task_block` (own marker and ledger entry) asks the agent to fill the file; the format is a skeleton in the measurement README with angle-bracket placeholders that is not valid JSON. Upgrade adds a "check the price file" task when the Meter is offered and none is open. Cairn's own copy stays.
   - *Docs.* Rewrite "built in", "adapter field settings load from" and "about the list price in US dollars" in `dev/measurement/README.md`, its template and `docs/measuring-costs.md`.
5. **Unify the output.** `report.py` on the ledger: replies and weighted tokens for the day and this session, by tool, model, tier and plan, with untied work counted by reason, a coverage line, bare plan names and archived paths resolved, and "outside plans". It and `plan_costs` first select the project the consent file names for this checkout, then group; a test with two projects holding the same plan name. The table has no `|` columns. `refresh --report` prints it; `--json` stays. Then one commit each:
   - `archive.py` (both copies) uses `plan_costs`, which refreshes first; it stops reading `meter.json` and `meter._PULSE`.
   - `_session/handoff.py` keeps its `refresh --json` child and receipt check unchanged; afterwards a second child runs the report, its result never changes the prune decision, and its bounded output is printed line by line through `encode_display`.
   - The session-end skill (and its `.agents/skills/session-end/SKILL.md` copy) and the Goodnight rule in `custom_session_routines.md` say "run the report".
   - Move `RATIO_VERSION_FORM` and `_fraction_text` from `pulse.py` into the pricing part of `core.py` first; then delete `pulse.py` and the launcher's `pulse.py` check; `_RETIRED_INSTALLS` row for `dev/tools/pulse.py` (digests for every tag that shipped it, by script) with an upgrade test; also remove the Pulse entries in `dev/.cairn/cairn-lock.yml`, `dev/.cairn/root-count-allow.json`, `install/_scaffold/config.py` (the tool-name filter and the mapping) and `layout_catalog.py`, and `USAGE_TOOLS` in `tests/test_scientific_starter.py`. Stop writing `meter.json`; keep Cairn's `.gitignore` line and delete the Maintainer's old export only on their word.
   - `upgrade.py` stops testing for `meter.json` and reads nothing from the home folder: a project without the `meter` ledger entry gets the "Turn on" task once, as `METER_TASK_MARKER` already ensures.
6. **Reuse shipped machinery, one reviewed swap each**: `git_read._checked_bytes` and `_is_reparse` (public names), `_session/contained._write_replacing`, `HandoffLock`. Each swap must keep the Meter's size caps, no-follow, one-link-only read, owner-only (`0o600`) synced write and lock takeover time, or it is dropped with the reason; `_is_reparse` is stricter on Windows cloud placeholders, named in its commit.
7. **4b: slimmer ledger check** (version, shape, digest beside the ledger; full check once for a ledger with no digest). Ordinary review, no Security Review (Maintainer, 2026-12-07); droppable.
8. **Moves, one commit each, byte-identical:** `config.py`, `linereader.py`, `stages.py`, `pricing.py`, `ledger.py`, `scan.py`, `readers.py` (`read_records` unchanged). Delete `core.py` when empty. A move that needs a schema or reader-version bump stops and is reported.
9. **Closeout, once.** (a) Before and after bytes identical on the step 1 fixtures, except listed differences. (b) Break one function per component and see a test fail. (c) A planted `_meter/` linked outside the root, a missing one, and a linked price file are refused. (d) Scratch upgrade removes an unedited `dev/tools/pulse.py`. (e) Prose gates. Graph runs over ten files need the Maintainer's yes with host, file count and time, using `/Users/kendal30/conda_envs/cairn/bin/python`.

Doctrine surface: `dev/measurement/README.md` and its template, `docs/measuring-costs.md`, `dev/rules/custom_session_routines.md`, `dev/rules/protected-surfaces.md` (byte-copy sentence), the session-end skill, `python-security.md`, `CHANGELOG.md` (one Unreleased line and the upgrade note), the `dev/PLANNING.md` row. No `AGENTS.md` change. High-risk surfaces: the installer rows, `upgrade.py`, `_session/handoff.py`, `git_read.py`.

Upgrade note (draft): "A ledger of schema 6 to 8 is set aside, not deleted, and a new one is built from the logs on disk. `requested_accounts` is no longer honoured. Pulse is retired and `dev/measurement/meter.json` is no longer written; archive and session-end ask the Meter directly. Cairn ships no prices: fill `dev/.cairn/meter-models.json` (the board task shows the format). Run `upgrade --remove-retired` to delete an unedited `dev/tools/pulse.py`."

## Scope check

The same as the accepted proposal and its Amendment (heavy tier). Differences, none dropping scope: step 6 omits the `record_io.read_log` swap, because that module is optional; each project's price file weights only its own replies and carries no reader settings, which settles the Amendment's question about one ledger serving several projects (Security Review S1); the print at `session-end --handoff` comes from the board row. The Amendment's "stays" list keeps `meter-models.json`; the format stays, its source moves.

## Shown working

- Receipt, report and ledger identical before and after on one synthetic log per provider, apart from listed differences.
- A broken function in each component fails a test; a missing, linked or outside `_meter/` and a missing `pulse.py` give the closed answer.
- A planted price file that is a link, in a linked folder, over the size cap, invalid or carrying `tools` is refused and reported as refused; a missing file and an unpriced model give counts and `unknown`, never zero; one project's file never changes another project's figures.
- Archive and session-end print the table from the ledger with no `meter.json` present.
- Scratch upgrade removes an unedited old `pulse.py` and offers the price-file task once.
- Prose gates: `python dev/tools/claim_check.py`, `python dev/tools/link_check.py`, `python tests/check_cairn.py`.

## Plan review -- Claude (Plan reviewer) -- 2026-12-08

Scope matches the accepted proposal and its Amendment (heavy tier), and the "What exists" list is accurate where I checked it: `meter.py` calls `_PULSE` and `BUILTIN_MODELS_CONFIG` as described, `archive.py` reads `meter._PULSE` and `dev/measurement/meter.json`, `upgrade.py` tests for `meter.json` (line 2817), and `dev/release/security_check.py` and `tests/test_security_check.py` carry the Pulse XML exemption. I read the code with `grep` and ran no tests. Findings (four; none changes scope):

1. **Retiring `pulse.py` breaks the Meter, and the plan does not say where the shared pieces go.** `meter.py` uses `_PULSE.RATIO_VERSION_FORM` (3 places, checking ledger and aggregate version strings), `_PULSE._fraction_text` (5 places, writing token ratios) and `_PULSE.register_arguments` and `run_pulse` (the report path). Step 5 deletes `pulse.py` after `report.py` replaces `run_pulse`, but nothing names a new home for `RATIO_VERSION_FORM` and `_fraction_text`. Fix: step 1 lists every `_PULSE.` use; step 2 or 5 moves those two into a named component (`pricing.py` or `ledger.py`) before the retirement commit, and the launcher's "cannot load `pulse.py`" answer is removed in that same commit.
2. **Closeout check (a) cannot hold after step 4 as written.** It requires receipt, report and ledger bytes identical to the "before", but step 4 removes `BUILTIN_MODELS_CONFIG`, so on the step 1 fixtures every weighted-token figure turns `unknown` unless the fixture project carries a price file. `tests/test_meter.py` also mentions the models config (5 places) and will fail the same way. Fix: step 1 saves the "before" with a fixture project whose `dev/.cairn/meter-models.json` is a copy of the built-in table, and step 4 lists the no-file case as a listed difference rather than a regression.
3. **The retirement list misses places that name `pulse.py`.** Found by `grep`: `dev/.cairn/root-count-allow.json` line 61 (a launcher row for the Pulse sibling lookup), `tests/test_scientific_starter.py` line 41 (`USAGE_TOOLS` lists `dev/tools/pulse.py`), `config.py` line 2050 (a filter on both tool names), `dev/.cairn/cairn-lock.yml` (the lockfile row), and `.agents/skills/session-end/SKILL.md` (a second copy of the skill the plan edits). Also `tests/audit_report.py` loads `pulse.py` at import (lines 68 to 82), so its loader must go in the step 3 commit that removes `--pulse-input`, not with the step 5 retirement, or the tool fails on import in between. Fix: add these to steps 3 and 5.
4. **Price source when this checkout has no price file is undefined.** The ledger is account-wide, but the table is read from whichever checkout runs the refresh. Plausible failure: checkout A has a file and weights held replies; checkout B has none and refreshes next; the plan says B shows `unknown`, but not whether B rewrites weights A already stored. Fix: one sentence in step 4 that a refresh without a table leaves stored weights untouched and only reports `unknown` for replies it newly reads (or the opposite, if intended), with a named test. For the Security Review: the lifted bar applies to a file a cloned project controls, so the exact-path check should compare the resolved path and refuse any linked parent, not only the final name.

Length: the plan is 1,854 words against the 1,000-word plan target; steps 3 and 5 could each lose their sub-lists to the commit bodies when you fold these in.

**Foundations** (one line each):

1. **What already exists?** The session split supplies the launcher, link refusals and install rows; `git_read` and `_session/contained` supply the bounded read and write; the plan reuses them and rightly drops the `record_io.read_log` swap.
2. **Is the arc complete?** Callers (`archive.py`, `handoff.py`, `upgrade.py`), install rows, docs and the retired-install digests are named; the `_PULSE` helper home (finding 1) and the extra `pulse.py` mentions (finding 3) are the gaps.
3. **Is there a simpler set of changes?** No for the end state. Step 7 is already marked droppable, which is the right lever if the plan must shrink.

Not run: any test, the upgrade scratch check, or the Security Review (a separate pass).

Disposition: findings 1 to 4 are for the plan author to fold in; the plan goes to `revising-plan`.

## Security Review -- Claude Opus 5.5 (Internal Security Reviewer) -- 2026-12-08

Read at `9d69a78c3` with the proposal (Decision and Amendment), the archived proposal of 2026-11-22 that created the price file, and the Internal plan review. I ran no tests. Line numbers are in `templates/skills/_lib/` unless named. Seven findings and one minor note; S1 to S3 matter most.

**[S1] One project's price file would set figures for the whole account, and the file also holds the log-reader settings.** Step 4 reads `dev/.cairn/meter-models.json` from the running checkout and applies it to every held reply in the account ledger, other projects included; a folded day keeps those weights for good. The same file carries `tools.antigravity` (`meter.py` line 634): which file in each Antigravity conversation folder is read, which field counts as cache reads, and how many entries and bytes are read. Cairn's own file sets all five. The bar the plan lifts was put there on purpose: the 2026-11-22 Security Review (SB1) called a table inside a project "repo config injection". Who and how: anyone who can change a consented project (a collaborator's repository, a checked-out pull-request branch) makes an edit that reads as a price update; the next refresh rewrites other projects' figures, and archive writes them into those projects' committed plan tables. That person could also edit `dev/tools/meter.py`, which runs too, so the gain is a change that is reviewed as data; the likelier failure is honest, a collaborator's project with different rates. Closes it: (a) a project's file weights only that project's replies; other projects keep their stored weights until a refresh reads their own file by their consent path (this also settles the Internal review's finding 4); (b) the project file refuses `tools`, and the reader settings move to the consent file `~/.cairn/meter.json` as an optional key with the same checks, or fall back to the built-in defaults with the Antigravity cache-read change listed as an output difference; (c) read the file as `_capture_project_stages` (`meter.py` line 1317) reads `dev/intents.jsonl`: no link at the project folder, `dev`, `dev/.cairn` or the file, then the bounded no-follow read; a refused file is reported as refused, not as "no price file". Step 4's docs rewrite also covers where "adapter field settings load from" (`dev/measurement/README.md` lines 186 to 187, template lines 85 to 86).

**[S2] The new report and `meter.plan_costs` must keep to one project.** Today archive reads a per-project export and refuses one for another project (`dev/tools/archive.py` `_read_costs`, line 146). Step 5 reads the account ledger directly, and the plan does not say that `report.py` or `plan_costs` select the running checkout's project. Plausible failure: the session-end table, which agents copy into tracked notes, lists another, perhaps private, project's plan names; or `plan_costs` matches a bare plan name and adds a same-named plan from another project to a public cost table. Closes it: one sentence in step 5 that both select the project the consent file names for this checkout before grouping by plan, and one test with two projects holding the same plan name.

**[S3] The handoff change should leave the receipt check alone, and the table cannot go through `encode_display` whole.** `_meter_refresh_receipt` (`_session/handoff.py` line 157) accepts exactly one line of closed JSON, promises not to relay child output, and the prune runs only on its answer. If `refresh --report` replaces that child, either the check breaks or table text sits beside the receipt. `encode_display` escapes `|` and the newline (`_session/encoder.py` lines 30 to 36), so a Markdown table becomes one line of `\x7c`; that invites a second, looser encoder. Closes it: keep the `refresh --json` child as it is; after it, run the table as a second child whose result never changes the prune decision, and print its bounded output line by line through `encode_display`, in columns without `|`. The launcher's closed answer for a missing `_meter/` (step 2) is the `unavailable` receipt, never `partial`, since a partial receipt lets the prune continue.

**[S4] Step 6's list of bounds to keep misses two.** (a) The Meter's account read refuses a hard-linked file (`st_nlink != 1`, `meter.py` line 445); `git_read._checked_bytes` has no such check. (b) The Meter writes its ledger owner-only (`0o600`) and syncs it (`meter.py` lines 1366 and 1373); `_session/contained._write_replacing` creates `0o666` less the umask, keeps an old file's mode and does not sync. After step 3, adopters with an old ledger get a new one, so the first write is readable by other users unless `~/.cairn/meter` is already `0o700`. Closes it: add "one link only" and "owner-only, synced write" to step 6's list; by the plan's own rule both swaps are then dropped unless the shared helper keeps them. Also, `git_read._is_reparse` refuses every Windows reparse point, where `_is_link` refuses only links and mount points; the swap would refuse cloud-file placeholders. That is stricter, not looser, but it can stop counting; name it in the commit.

**[S5] Upgrade would read the account folder for the first time.** `install/_scaffold/upgrade.py` reads nothing under the home folder today (`grep` for home lookups found none); step 5 makes this high-risk file read `~/.cairn/meter.json`. The `meter` ledger entry and `METER_TASK_MARKER` already stop a repeat offer (line 2814). Closes it, simplest: drop the file check, so a project without the ledger entry gets the "Turn on" task once. If the check stays, it uses the Meter's fixed-home, no-link, one-link, size-capped read and treats any failure as "not enabled".

**[S6] "Starts a new one" must not overwrite the old ledger.** `meter.py` promises (line 11) "Refuses a usage ledger of an old schema, and keeps it as it was." Step 3 does not say whether a schema 6 to 8 ledger is replaced in place; it holds the only copy of usage whose logs are gone. Closes it: rename the old file aside in `~/.cairn/meter/`, owner-only, before writing the new one, and say so in the upgrade note.

**[S7] Dropping the effect of `requested_accounts` widens what is counted, silently.** Today a requested account filter the Meter cannot prove marks those replies unknown (`meter.py` lines 5571 to 5573). After step 3, all usage in the approved sources is counted and tied to projects even when the consent file asks for one account. Closes it: when the key is non-empty, the report says once that it is no longer honoured, and the upgrade note says so.

Minor: dropping `dev/measurement/meter.json` from Cairn's own `.gitignore` leaves the Maintainer's existing export (581,614 bytes, measured 2026-12-08) open to `git add`; keep the line or delete the file in the retirement commit. Adopters keep their line, since `seed_gitignore` only appends.

**Foundations**
1. **What already exists?** `_capture_project_stages` already reads a project file with no link at any level (S1); the receipt check and `encode_display` are the shipped handoff guards (S3); `_read_account_json` and `_write_beside_and_rename` set the bounds step 6 must keep (S4).
2. **Is the arc complete?** On the security side, yes with S1 to S7 and the Internal review's finding 4.
3. **Is there a simpler set of changes?** S5's drop is simpler than the plan; otherwise no.

**Briefing for the Maintainer.** S1 is the one design choice. The Amendment put prices in the project and left the several-projects question to the plan. Taking (a) and (b) keeps the 2026-11-22 rule that no repository sets how account logs are read; declining them accepts that any consented project's file, edited by its contributors, sets figures for every project. S2, S3, S4 and S6 are a sentence each; S5 removes a check; S7 is wording.

**Not checked.** Any run; Windows behaviour of the price-file walk; whether the session filter in `report.py` can name the current session for every provider; step 7, whose Security Review the Maintainer waived (2026-12-07).

## Response -- Claude Sonnet 5.5 (Plan author) -- 2026-12-08

Revised once; 1,000 words was not reached (the steps carry the security terms), but the sub-lists in steps 3 and 5 shrank.

Plan review: 1 accepted (step 1 lists `_PULSE.` uses; step 5 moves `RATIO_VERSION_FORM` and `_fraction_text` before `pulse.py` is deleted, with the launcher check). 2 accepted (step 1 fixture carries a price file). 3 accepted (step 3 takes the `audit_report.py` loader; step 5 lists lock, root-count, `config.py`, `layout_catalog.py`, `USAGE_TOOLS` and the skill copy). 4 accepted, settled by S1: each project is weighted by its own file; a refresh never touches another project's weights; the path check compares the resolved path.

Security Review: S1 accepted, settled by the plan author as the Amendment leaves it: (a) per project, (b) `tools` refused and reader settings move to the consent file, (c) read like the stage log. The Antigravity default change is a listed difference. S2 accepted (step 5). S3 accepted (handoff keeps the receipt child; table is a second child, line by line, no `|`; missing `_meter/` gives `unavailable`). S4 accepted (step 6 list). S5 accepted by taking the simpler drop. S6 accepted (step 3, upgrade note). S7 accepted (step 3, upgrade note). Minor: keep Cairn's `.gitignore` line; the old export is deleted only on the Maintainer's word.

## Closeout -- Claude Sonnet 5.5 (Implementer) -- 2026-12-08

Steps 1 to 5 and 8 landed as separate commits; core.py is deleted. Steps 6 and 7 were dropped: each swap would have changed the Meter's no-follow, size-cap or lock behaviour, and step 7 was marked droppable. Schema 3 to 5 stays refused.

Checked by hand, with no test file run: the fixture receipts and export are byte-equal to the step 1 "before"; the ledger differs only in `ratio_version` and `ratio_index` (None). A linked or missing `_meter/` gives the closed `unavailable` receipt; a linked price file gives `models_config_refused`. A scratch upgrade removed an unedited `dev/tools/pulse.py` and its lock record.

Listed differences: untied work is split into two reasons; the "test waits" line is gone; the Antigravity cache-read default is None because Cairn's file lost its `tools` block (a `tools` key in `~/.cairn/meter.json` restores it; that file was not edited); `models_config_refused` counts as incomplete coverage; the old `meter.json` export is left on disk for the Maintainer's word.

Remaining: closeout check (b), breaking one function per component and seeing a test fail. Home: the batch run after the board's Step 3.

Batch-run fixes (2026-12-08), all in tests; `meter.py` and `_meter/` are unchanged. `tests/test_meter_split.py` read `_package.core`, which step 8 deleted; the two tests now read `config` (`_fixed_user_home`, `_now_utc`) and `scan` (`_main`). `tests/test_meter.py`: the launcher loads its package once, so a limit that `run_meter` passed on (`MAX_LINE`, `MAX_BATCH_BYTES`, `MAX_RUN_READ_BYTES`) stayed set for the next refresh in the same test; `run_meter` now puts the limits back and forwards that. `read_export` set the home and clock on a copy of the launcher's names, which `plan_costs` no longer reads; it now sets them on the module that defines `plan_costs`. Five `test_meter.py` tests and two `test_meter_split.py` tests failed from these; the roster tier for `test_meter_split` is recorded with the tiers commit.

Remaining: every test file this plan edited (`tests/test_meter.py` (including the new this-session test), `tests/test_meter_split.py`, `tests/test_archive.py`, `tests/test_session_launcher_security.py`, `tests/test_scientific_starter.py`, `tests/test_upgrade_layout_migration.py`, `tests/test_upgrade_removes_retired_files.py`, `tests/test_module_board_offers.py`, `tests/test_install_time_onboarding.py`) and `tests/check_cairn.py`; none was run. Home: the batch run after the board's Step 3.

Remaining: the graph run. Home: the batch run after the board's Step 3.

## Code review -- Claude Sonnet 5.5 (Code reviewer) -- 2026-12-08

Read at `7e0a603b1` against the plan, the accepted proposal and the Security Review. I ran no test file. Two findings; one needs the Maintainer.

**[C1] The "this session" figure of the report was dropped without a Scope delta.** The accepted proposal's Decision 2 says "Per-session figure: wanted, as part of `report.py`" (`dev/proposals/archive/2026-12-07-claude-meter-and-pulse-split.md` lines 76 and 99), and its Amendment point 3 (line 113) specifies a table "for the day and for this session". Plan step 5 repeats "for the day and this session". `templates/skills/_lib/_meter/report.py` builds only `day_by_tool`, `day_by_plan` and `all_by_plan`; the closeout lists "no per-session table" under "Listed differences". `dev/agent_collaboration.md` > "The scope-reduction trap" asks for a `**Scope delta**` and the Maintainer's explicit allowance for a lost outcome; neither is in the closeout, and a reviewer cannot grant it. The Security Review also flagged this as unchecked (whether the session can be named for every provider). Closes it: the Maintainer either allows the drop (then the closeout names it as a Scope delta and the session-end and Goodnight text, which say "the day's tables", stay as written) or sends step 5 back for the session table.

**[C2] The closeout leaves three items without a home.** The template (`dev/plans/_template.md`) asks for each leftover as `Remaining: <what>`, ending `Home: <...>`. The closeout names three items not done: closeout check (b) (break one function per component and see a test fail), the test files and `tests/check_cairn.py`, and the graph, each "held for the Maintainer's batch", and it names no home. Separately, step 6 and step 7 were dropped; step 6 allows a drop "with the reason" and the closeout gives it, and step 7 is marked droppable, so neither is a scope loss. Closes it: add `Remaining:` lines with the board's Step 3 batch as the home.

Minor, documentation only (fix by exact replacement; no re-review owed):
- `templates/core/dev/measurement/README.md` says a missing and a refused price file "neither marks the report incomplete". In `_meter/report.py` `_REPORT_BENIGN_REASONS` lists `models_config_missing` but not `models_config_refused`, so a refused file prints under "incomplete:", which is the closeout's stated intent. The README sentence is wrong for the refused case.
- The same README (lines 68 and 81) and `dev/measurement/README.md` (line 155) still mention "waits" and `wait.by_plan_step`; the waits checks were removed in step 3, and `ledger.py` line 1426 writes only an empty `wait` stub.

**What I tried to falsify, and what held.**
- *Moves are byte-identical.* With `ast`, I compared every top-level function, class and constant of the pre-split `meter.py` (`06a9866e5^`) with the package. 22 differ. All trace to a listed step-3, 4 or 5 edit: `validate_config_bytes` and `_validate_reader_settings` (the `tools` key), `validate_models_config_bytes` (no `tools`), the per-project `models` argument through `_recompute_aggregates`, `_add_rows`, `_merge_rows`, `_fold_events`, `_project_export` and `_new_ledger`, `_PULSE._fraction_text` becoming `_fraction_text`, the removed legacy and `waits` fields, and `read_records` losing only the `account_filter_requested` branches. No other body changed. `templates/` and `dev/tools/` copies are identical (`diff -r`, `diff`).
- *Price file refusals (planted bad input, `/Users/kendal30/conda_envs/cairn/bin/python -I` on a scratch folder, `_read_project_models` from `dev/tools/meter.py`).* A valid copy of Cairn's file gives `ok`; no file gives `absent`; a `tools` block, a linked file, a hard-linked file, a linked `dev/.cairn` folder, a 300 KB file and a FIFO each give `refused`. A refused file is never reported as absent. Weights are looked up per project by its consent path (`load_project_models`, `_models_for`), so another checkout's refresh cannot change a project's weights.
- *Old ledger.* `_set_aside_old_ledger` runs under the ledger lock, renames (never rewrites) a schema 6 to 8 ledger to `ledger-schema-N-<stamp>.json`, sets `0o600` first, and never reads it again. A direct read settles it.
- *Retired install.* The four digests in the `pulse.py` `_RETIRED_INSTALLS` row match `v0.8.0`, `v0.8.1`, `v0.9.0` (and `v0.9.1`) and `v0.10.0` (and `v0.10.1`) by `git show <tag>:... | shasum -a 256` and by blob id; no other tag shipped it.
- *Handoff.* `_meter_report_after_refresh` reads only stdout, caps at 16 KB, 60 lines and 200 characters, prints through `encode_display`, and its `None` result only warns; the pre-prune refresh child and receipt check are unchanged.
- *Launcher.* A missing or linked `_meter/` reaches `_closed_unavailable` (exit 5, never `partial`) when run as a script; the facade and `_forward_patches` follow `session.py`.
- *Upgrade.* The home-folder read is gone; the "Turn on" task is offered once through the ledger entry and marker, and the price task is offered on the same terms.

**Uncertain or not checked.**
- Not run, held for the Maintainer's batch: every test file, `tests/check_cairn.py`, the graph and closeout check (b). I cannot say the 311-line `tests/test_meter.py` change is green.
- A project that already has a price file still gets the "Fill in the usage meter's price file" board task once on upgrade, because the upgrade does not look at the project. Plan step 4 says only "when the Meter is offered and none is open", so this is as planned; the wording reads oddly for Cairn-like projects.
- Antigravity events already held with `account_filter_unproven` stay unknown in a retained ledger until rebuilt; this affects only a consent file that set `requested_accounts`. `READER_VERSION` was not bumped, which step 8 allows only if no reader behavior changed; step 3 changed what `read_records` does for that one setting, and the report note says so.
- `_set_aside_old_ledger` calls `os.chmod` on the ledger path before the rename, which follows a link. The folder is owner-only in the account home, so I rate this negligible.
- Windows behavior of the price-file walk.

**Foundations**
1. **What already exists?** The session split's launcher and the stage log's no-link walk are reused as the plan said; the `record_io.read_log` and shared-helper swaps were dropped with stated reasons.
2. **Is the arc complete?** All but the per-session table (C1).
3. **Is there a simpler set of changes?** No; the components are single-purpose and the moves are verbatim.

## Response -- Claude Sonnet 5.5 (Implementer) -- 2026-12-08

C1 accepted and built, not dropped. The report now has a "This session" table by tool, model and tier. "This session" is the run of the latest retained reply that carries a session run key, with sub-agent replies scoped to it (`_session_block` in `_meter/ledger.py`, `session_by_tool` in `_meter/report.py`; the project aggregate gains a `session` key and keeps its schema name). Replies with no run key made between that session's first and last reply (a provider that cannot name its session) are counted on a line under the table with the stated reason, never added to the session and never dropped. With no retained reply that names a session the report says so. The closeout's "no per-session table" difference is removed. Checked on the step 1 fixture: receipts are byte-equal to before, the export differs only by the new `session` key, and the table prints.

C2 accepted: each held-back check now has a `Remaining:` line with its Home. Both README slips fixed by exact replacement: a refused price file does mark the report incomplete, and the `waits` and `wait.by_plan_step` mentions are gone. Steps 6 and 7 stay as dropped, as the review found no scope loss.

## Archive closeout -- Claude Sonnet 5.5 (Implementer) -- 2026-12-08

Test evidence: the Step 3 batch at 87feb6360 (114 of 128 files), the 13-file and 16-file reruns at 35abd704e and the 2-file run at a15eece25, all green, so all 128 files are green at a15eece25. This closes every Remaining line above that waits on the batch run; no test was run for the archive.

Closeout check (b), breaking one function per component and seeing a test fail, was not run; the green batch and the code review are the evidence, and it has no further home. The Maintainer, 2026-12-08: "No need to run the Meter check".

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Recent attribution recovery was partial. 10885 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| archive | claude-sonnet-5-5 | medium | 2 | 31464.1 | none | unknown |
| closeout | claude-opus-5-5 | high | 7 | 414682.6 | none | unknown |
| 9 | claude-sonnet-5-5 | medium | 48 | 906971 | none | unknown |
| code review | claude-opus-5-5 | high | 3 | 173727.8 | none | unknown |
| code-review | claude-sonnet-5-5 | medium | 3 | 68837.4 | none | unknown |
| code review | claude-sonnet-5-5 | medium | 26 | 671793.9 | none | unknown |
| 8 | claude-sonnet-5-5 | medium | 33 | 1383146.2 | none | unknown |
| 5 | claude-sonnet-5-5 | medium | 103 | 3806287.1 | none | unknown |
| 4 | claude-sonnet-5-5 | medium | 62 | 1920745.9 | none | unknown |
| implement | claude-opus-5-5 | high | 6 | 307447.2 | none | unknown |
| 3 | claude-sonnet-5-5 | medium | 74 | 2849046.1 | none | unknown |
| 2 | claude-sonnet-5-5 | medium | 31 | 846489.8 | none | unknown |
| 1 | claude-sonnet-5-5 | medium | 23 | 551431.9 | none | unknown |
| implement | claude-sonnet-5-5 | medium | 5 | 152579.1 | none | unknown |
| revise plan | claude-opus-5-5 | high | 10 | 473879.4 | none | unknown |
| plan revision | claude-sonnet-5-5 | medium | 4 | 142451.2 | none | unknown |
| plan authoring | claude-sonnet-5-5 | medium | 12 | 650728.8 | none | unknown |
| plan-security-review | claude-opus-5-5 | high | 47 | 2298048.4 | none | unknown |
| plan Security Review | claude-opus-5-5 | high | 7 | 1066246 | none | unknown |
| plan review | claude-sonnet-5-5 | medium | 12 | 271486.5 | none | unknown |
| plan review | claude-opus-5-5 | high | 5 | 496058.8 | none | unknown |
| dev&#47;proposals&#47;2026-12-07-claude-meter-and-pulse-split.md&#58; plan authoring | claude-sonnet-5-5 | medium | 3 | 96603.8 | none | unknown |
| dev&#47;proposals&#47;2026-12-07-claude-meter-and-pulse-split.md&#58; plan authoring | claude-opus-5-5 | high | 2 | 157526.8 | none | unknown |

Commits: 21 before the archive commit (changed the plan or name it).
