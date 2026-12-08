# Plan: Rebuild the Meter as one tool in components and retire Pulse

**Source proposal**: dev/proposals/archive/2026-12-07-claude-meter-and-pulse-split.md
**Status**: revising-plan
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

Proposed paths:
- `templates/skills/_lib/_meter/` (new package, one file per component)
- `dev/tools/_meter/` (its byte copy)
- `tests/test_meter_split.py`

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
- **A rule that will reverse.** `load_models_config` refuses a table inside any approved `projects` or `sources` folder. A project-owned price file lies inside a project folder.
- **Neighbours.** The light proposal "Have every tool find its folder through `repo_root.py`" also edits `meter.py` and `pulse.py` (`__file__` uses). The new launcher uses `tool_dir()` from the start, so that plan should skip them. The test regroup plan for the Meter follows this one.

## The work

Every step is its own commit, copies the template folder to `dev/tools/` in that commit, and runs `cmp -r`. Moved bodies are cut and pasted, shown byte-identical in the commit. Deliberate edits are named here.

1. **Measure, no code.** With `ast`, list the tests that read private names of `meter.py` and `pulse.py`, every `__file__` use, and every caller above. On one synthetic log per provider (reuse the `tests/test_meter.py` fixtures) record the receipt, the report and the ledger bytes, kept outside the repo, as the "before" for the closeout.
2. **Launcher, package and seams.** Create `templates/skills/_lib/_meter/` (installed as `dev/tools/_meter/`) with a temporary `core.py` holding all of `meter.py`'s body unchanged; `meter.py` becomes the launcher, copying `session.py`'s load, refusals and write-forwarding facade, with the folder from `tool_dir()`. It holds one test patch point for the clock, account home and limits that reaches moved code. A launcher that cannot load `_meter/` or `pulse.py` gives the closed answer (exit 5, no traceback); named test in `tests/test_meter_split.py`. Add one public in-process call, `meter.plan_costs(root, refresh)`, for `archive.py`; archive keeps its present reads until step 6. Add install rows for each file (`_SKILLS_MAPPINGS`, `layout_catalog.py`, lockfile, the upgrader's CRLF check as for `git_read.py`), a place in the "Guards" lists of `tests/test_meter.py` and `tests/test_replacement_tools.py`, and widen the byte-copy sentence in `protected-surfaces.md`.
3. **Remove what serves none of the four jobs** (report plan costs; Codex, Claude and Antigravity; a table in each plan at archive; a session-end summary). One commit each: the test comparison and artifact reader (with `audit_report.py`'s `--pulse-input`, the two `security_check` exemption rows and the XML sentence in `python-security.md`); report versions 1 to 3; the provider "waits" checks; the effect of `requested_accounts` (key still accepted); the in-place upgrade of ledgers of schema 6 to 8. A ledger older than `cairn-meter-ledger/9` is not read; the Meter starts a new one and rebuilds it from the logs on disk. Each commit lists the output differences. The `refresh --report` test, artifact and label flags become usage errors.
4. **The price file (amendment).**
   - *Where.* `dev/.cairn/meter-models.json` in the project, format `cairn-meter-models/1` unchanged. The Meter reads the table from the checkout whose refresh or report runs (the one `projects` in the consent file names), through the bounded checked read, no links, 256 KB. Reply weights for other projects in the same ledger follow that table, as the account file did; projects that share an account should keep their files equal, and the report says which table's date it used. The account file `~/.cairn/meter-models.json` is no longer read; the consent key `models_config` is still accepted and ignored.
   - *Reversed rule.* The old bar against a table inside a project folder stays for `sources` (log folders) and is lifted only for this one exact path.
   - *Missing file or missing model.* Counts are shown, weighted tokens read `unknown`, and the table says "no price file" or names the count of replies whose model has no price; never a zero.
   - *Remove* `BUILTIN_MODELS_CONFIG`, the `"builtin"` source and `models_config_builtin`.
   - *Install and upgrade.* A second board task beside `_meter_task_block` (its own marker and ledger entry): "Fill the price file with the models and rates this project pays", with the format and field list in the measurement README, shown as a skeleton with angle-bracket placeholders that is not valid JSON, so no example can pass for real prices. No file ships. Upgrade adds a "check the price file is current" task when the Meter is offered and no open one exists. Cairn's own `dev/.cairn/meter-models.json` stays as Cairn's filled copy.
   - *Docs.* Rewrite "the weights are built in" and "about the list price in US dollars" in `dev/measurement/README.md`, `templates/core/dev/measurement/README.md` and `docs/measuring-costs.md`: the figure follows whatever prices the adopter filled in.
5. **Unify the output.** Build `report.py` on the ledger: replies and weighted tokens for the day and for this session, by tool, model and tier, and by plan or proposal, with untied work as its own row counted by reason, a coverage line, bare plan names and archived paths resolved, sessions with no declared plan shown as "outside plans". `refresh --report` prints this table; `--json` stays for tools (the `cairn-pulse/1` record is replaced). Then, one commit each:
   - `archive.py` (both copies) switches to `meter.plan_costs`, which refreshes the ledger first, and stops reading `meter.json` and `meter._PULSE`.
   - `_session/handoff.py` runs `refresh --report` for `session-end --handoff` and prints the child's bounded output through `encode_display`; the receipt check before the prune stays. This touches the security-reviewed handoff child; its own commit.
   - The session-end skill and `custom_session_routines.md` (Goodnight rule) replace the hand-written-tables wording with "run the report".
   - Retire `pulse.py` and the `meter.json` writer (`_write_summary`); `_RETIRED_INSTALLS` row for `dev/tools/pulse.py` with digests for every tag that shipped it, compared by script, and an upgrade test; `upgrade.py`'s "Turn on the usage meter" check reads the consent file (a small regular file with `"enabled": true`) instead of `meter.json`; drop the `.gitignore` and `claim-check-allow.json` entries.
6. **Reuse shipped machinery, one reviewed swap each**, each checking the Meter's fixed bounds still hold (size caps, no-follow, reparse refusal, lock takeover time): `git_read._checked_bytes` and `_is_reparse` (give them public names), `_session/contained._write_replacing`, `HandoffLock` only if its lease and takeover behaviour match `_take_lock`. A swap that loosens a bound is dropped with the reason.
7. **4b: slimmer ledger check.** Replace the field-by-field check (about 740 lines) with a version check, a shape check and a digest kept beside the ledger; a ledger with no digest gets the full check once. Ordinary review, no Security Review (Maintainer, 2026-12-07). Droppable without affecting the rest.
8. **Moves, one commit each, bodies byte-identical:** `config.py`, `linereader.py`, `stages.py`, `pricing.py`, `ledger.py`, `scan.py`, `readers.py` (`read_records` unchanged, dead inner function included), `report.py` already exists. Delete `core.py` when empty. A move that needs a schema or reader-version bump stops and is reported.
9. **Closeout checks, once.** (a) Before and after receipt, report and ledger bytes identical on the step 1 logs, except the differences listed in steps 3 to 5. (b) Break one function in each component and see a test fail, then undo. (c) A planted `_meter/` linked outside the root and a missing one are refused. (d) Scratch upgrade removes an unedited `dev/tools/pulse.py`. (e) Prose gates on edited Markdown. Graph runs over ten files need the Maintainer's yes with host, file count and time, run through the graph runner with `/Users/kendal30/conda_envs/cairn/bin/python`.

Doctrine surface: `dev/measurement/README.md` and its template, `docs/measuring-costs.md`, `dev/rules/custom_session_routines.md`, `dev/rules/protected-surfaces.md` (byte-copy sentence), the session-end skill, `python-security.md`, `CHANGELOG.md` (one Unreleased line and the upgrade note), the `dev/PLANNING.md` row. No `AGENTS.md` change. High-risk surfaces: the installer rows, `upgrade.py`, `_session/handoff.py`, `git_read.py`.

Upgrade note (draft): "Pulse is retired and `dev/measurement/meter.json` is no longer written; archive and session-end ask the Meter directly. Cairn ships no prices: fill `dev/.cairn/meter-models.json` (the board task shows the format). Run `upgrade --remove-retired` to delete an unedited `dev/tools/pulse.py`. A ledger of schema 6 to 8 is started fresh from the logs on disk."

## Scope check

The same as the accepted proposal and its Amendment (heavy tier). Differences, none dropping scope: step 6 omits the `record_io.read_log` swap, because that module is optional; the price file is read from the running checkout, which settles the Amendment's question about one ledger serving several projects; the print at `session-end --handoff` comes from the board row. The Amendment's "stays" list keeps `meter-models.json`; the format stays, its source moves.

## Shown working

- Receipt, report and ledger identical before and after on one synthetic log per provider, apart from listed differences.
- A broken function in each component fails a test; a missing, linked or outside `_meter/` and a missing `pulse.py` give the closed answer.
- A planted price file that is a link, over the size cap or invalid is refused; a missing file and an unpriced model give counts and `unknown`, never zero.
- Archive and session-end print the table from the ledger with no `meter.json` present.
- Scratch upgrade removes an unedited old `pulse.py` and offers the price-file task once.
- Prose gates: `python dev/tools/claim_check.py`, `python dev/tools/link_check.py`, `python tests/check_cairn.py`.

## Plan review -- Claude (Plan reviewer) -- 2026-12-08

Scope matches the accepted proposal and its Amendment (heavy tier), and the "What exists" list is accurate where I checked it: `meter.py` calls `_PULSE` and `BUILTIN_MODELS_CONFIG` as described, `archive.py` reads `meter._PULSE` and `dev/measurement/meter.json`, `upgrade.py` tests for `meter.json` (line 2817), and `dev/release/security_check.py` and `tests/test_security_check.py` carry the Pulse XML exemption. I read the code with `grep` and ran no tests. Findings (four; none changes scope):

1. **Retiring `pulse.py` breaks the Meter, and the plan does not say where the shared pieces go.** `meter.py` uses `_PULSE.RATIO_VERSION_FORM` (3 places, checking ledger and aggregate version strings), `_PULSE._fraction_text` (5 places, writing token ratios) and `_PULSE.register_arguments` and `run_pulse` (the report path). Step 5 deletes `pulse.py` after `report.py` replaces `run_pulse`, but nothing names a new home for `RATIO_VERSION_FORM` and `_fraction_text`. Fix: step 1 lists every `_PULSE.` use; step 2 or 5 moves those two into a named component (`pricing.py` or `ledger.py`) before the retirement commit, and the launcher's "cannot load `pulse.py`" answer is removed in that same commit.
2. **Closeout check (a) cannot hold after step 4 as written.** It requires receipt, report and ledger bytes identical to the "before", but step 4 removes `BUILTIN_MODELS_CONFIG`, so on the step 1 fixtures every weighted-token figure turns `unknown` unless the fixture project carries a price file. `tests/test_meter.py` also mentions the models config (5 places) and will fail the same way. Fix: step 1 saves the "before" with a fixture project whose `dev/.cairn/meter-models.json` is a copy of the built-in table, and step 4 lists the no-file case as a listed difference rather than a regression.
3. **The retirement list misses places that name `pulse.py`.** Found by `grep`: `dev/.cairn/root-count-allow.json` line 61 (a launcher row for the Pulse sibling lookup), `tests/test_scientific_starter.py` line 41 (`USAGE_TOOLS` lists `dev/tools/pulse.py`), `config.py` line 2050 (a filter on both tool names), `dev/.cairn/cairn-lock.yml` (the lockfile row), and `.agents/skills/session-end/SKILL.md` (a second copy of the skill the plan edits). Also `tests/audit_report.py` loads `pulse.py` at import (lines 68 to 82), so its loader must go in the step 3 commit that removes `--pulse-input`, not with the step 5 retirement, or the tool fails on import in between. Fix: add these to steps 3 and 5.
4. **Price source when this checkout has no price file is undefined.** The ledger is account-wide, but the table is read from whichever checkout runs the refresh. Plausible failure: checkout A has a file and weights held replies; checkout B has none and refreshes next; the plan says B shows `unknown`, but not whether B rewrites weights A already stored. Fix: one sentence in step 4 that a refresh without a table leaves stored weights untouched and only reports `unknown` for replies it newly reads (or the opposite, if intended), with a named test. For the Security Review: the lifted bar applies to a file a cloned project controls, so the exact-path check should compare the resolved path and refuse any linked parent, not only the final name.

Length: the plan is 1,854 words against the 1,000-word target in the memory guidance; steps 3 and 5 could each lose their sub-lists to the commit bodies when you fold these in.

**Foundations** (one line each):

1. **What already exists?** The session split supplies the launcher, link refusals and install rows; `git_read` and `_session/contained` supply the bounded read and write; the plan reuses them and rightly drops the `record_io.read_log` swap.
2. **Is the arc complete?** Callers (`archive.py`, `handoff.py`, `upgrade.py`), install rows, docs and the retired-install digests are named; the `_PULSE` helper home (finding 1) and the extra `pulse.py` mentions (finding 3) are the gaps.
3. **Is there a simpler set of changes?** No for the end state. Step 7 is already marked droppable, which is the right lever if the plan must shrink.

Not run: any test, the upgrade scratch check, or the Security Review (a separate pass).

Disposition: findings 1 to 4 are for the plan author to fold in; the plan goes to `revising-plan`.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
