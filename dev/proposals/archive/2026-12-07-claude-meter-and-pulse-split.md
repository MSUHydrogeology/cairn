# Rebuild the Meter as one tool in components, and retire Pulse

**Author**: Claude Sonnet 5.5 (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-07
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Decision summary

Cairn rebuilds the Meter as one tool with one store, split into components, and retires Pulse and `dev/measurement/meter.json`: archive, the session-end summary and the later budget guard ask the Meter directly, which answers from the ledger. Code the Meter duplicates is replaced by machinery Cairn already ships. The note's estimate of about 5,700 lines from 8,187 assumed a rewrite of the log readers; the Maintainer has set that aside ("we don't need to rewrite the log readers at this time. We just need the code to be organized properly"), so the saving is smaller and not re-estimated. Ledger history in the current format, the consent file and the privacy promises stay; ledgers of schema 6 to 8 are no longer upgraded. The provider readers move as they are, without redesign. It is one plan and starts after v0.10.1 and after the `session.py` split, so it can reuse that split's shared helpers (Maintainer, 2026-12-07). Amended after the Decision (Maintainer, 2026-12-07; see the Amendment at the end): the price table is no longer built into the Meter's code; the Meter reads one price file that the adopting agent fills when install or upgrade prompts for it, and Cairn ships no prices; and the session-end summary is a short table a person can read, printed by the Meter.

Proposed paths: `templates/skills/_lib/_meter/` (new package, one file per component).

## Why

The Maintainer called the two files "near unmaintainable, even by AI". Their purpose, verbatim: "a tool that reports costs to develop plans. It shouldn't be bloated. It should work across at least our three agent types. It should put tables in each plan at archive, and summarize at the end of a session." Then: "all of pulse should go away, and everything should be part of Meter, with a unified design. It probably needs to be split into separate components", and "bulky protected reads should not happen, and we should re-use existing machinery that Cairn ships." Removed by order: the test-report comparison and the artifact reader.

Measured in the [strategy note](../../strategy/2026-12-07-claude-meter-and-pulse-structure.md) (with `ast` and `git grep`, no tests run): `meter.py` is 6,309 lines and `read_records` alone is 764 lines nested 9 deep; `pulse.py` is 1,878 lines; the report format has its writer in one file and its checker in the other. About 450 lines of Pulse re-check a file the Meter just wrote. 17 of 28 archived cost tables say "No measured rows match this plan", so the cost tables are partly empty (the note gives the causes it could and could not trace).

Why two files today: `~/.cairn/meter/ledger.json` is the private account store; `dev/measurement/meter.json` is a counts-only copy for one project. The copy buys a privacy boundary that does little (`archive.py` already reads the consent file in the home folder), and costs a second format and a copy that goes stale.

## Proposal

Package `_meter/` ships from `templates/skills/_lib/_meter/` beside `meter.py`, loaded as `intent.py` loads `_intent/`. `meter.py` shrinks to a command-line launcher (about 300 lines). Components: `config.py`, `ledger.py`, `stages.py`, `scan.py`, `linereader.py`, `pricing.py`, `readers.py` (the provider readers, moved whole), `report.py`. Steps, in order:

1. **Seams, no behaviour change.** One test patch point for the clock, account home and limits that reaches moved code; a public in-process call into the Meter for `archive.py`; a named test that the Meter gives its closed answer when `pulse.py` or `_meter/` is missing.
2. **Remove** what serves none of the four jobs (report plan costs, work on Codex, Claude and Antigravity, a table in each plan at archive, a session-end summary): the test comparison and artifact reader, report versions 1 to 3, the provider "waits" checks, the effect of `requested_accounts` (the key is still accepted), and the in-place upgrade of ledgers of schema 6 to 8. A ledger older than `cairn-meter-ledger/9` is no longer read; the Meter starts a new one and rebuilds it from the provider logs still on disk, so usage whose logs are gone is lost for that adopter. The Maintainer: "Absolutely retire old ledger formats. We don't need to maintain compatibility. There are few if any outside adopters."
3. **Unify the output.** Build `report.py` on the ledger; switch archive and session-end to it; retire `pulse.py` and `meter.json`. It counts replies tied to no plan by reason, resolves bare plan names and archived paths, and shows sessions with no declared plan as "outside plans".
4. **Reuse shipped machinery:** `git_read._checked_bytes`, `git_read._is_reparse`, `session._write_replacing`, `session.HandoffLock` if it fits, `_intent/record_io.read_log`. This needs public names in `git_read.py` and `session.py` (both security-reviewed), so each swap is its own reviewed change and the plan checks the Meter's fixed bounds survive it.
   - **4b, optional.** Replace the field-by-field ledger check (about 740 lines) with a version check, a shape check and a digest kept beside the ledger. A ledger with no digest gets the full check once, so no adopter is refused. The ledger is the Meter's own store and guards nothing; the check only catches a damaged file, which the digest still does. The Maintainer judged (2026-12-07) that this needs no Security Review, so it is an ordinary reviewed step and can be dropped without affecting the rest.
5. **Moves:** config, line reader, stages, pricing, ledger, scan, and the provider readers. `read_records` moves unchanged, with its 764 lines and its dead inner function, and is not redesigned; splitting it by provider is left for a later proposal if wanted.

## What adopters see

**Changes:**
- `dev/tools/pulse.py` stops shipping; a `_RETIRED_INSTALLS` row lets `upgrade --remove-retired` delete an unedited copy.
- `dev/measurement/meter.json` is no longer written. `upgrade.py` uses its existence to decide on the "Turn on the usage meter" task, so that check moves to the consent file.
- `refresh --report` loses the test, artifact and label flags (a usage error if passed); its JSON record replaces `cairn-pulse/1`; the session-end skill text changes with it.
- Archiving with the Meter on refreshes the ledger first.
- A ledger of schema 6 to 8 is no longer upgraded in place; the Meter starts a new one from the logs still on disk.
- A new directory ships. An adopter who edited `meter.py` meets the usual hash conflict, and a launcher that cannot find `_meter/` gives the closed answer, so a half-applied upgrade fails closed.

**Stays:** `meter.py` commands (`rebuild` an alias), exit codes (0 or 5) and the `cairn-meter-refresh/1` receipt; the consent file and `meter-models.json`; ledger `cairn-meter-ledger/9` and reader `cairn-source-readers/9`, with history (a version bump would lose it, and `rebuild` does not back-fill); the cost-table format; consent-only reads, counts-only output, closed failures.

Upgrade note (draft): "Pulse is retired and `dev/measurement/meter.json` is no longer written; archive and session-end ask the Meter directly. Run `upgrade --remove-retired` to delete an unedited `dev/tools/pulse.py`. Your ledger and consent file are unchanged."

## Evidence plan

- **Moved code is still tested.** For each moved component the plan breaks the function on purpose and requires a test to fail. A test that no longer reaches moved code is the main hidden risk, which is why step 1 comes first.
- **Same output.** The Meter's receipts, report and ledger are compared byte for byte, before and after, on one synthetic log per provider, which is enough because no reader logic changes. Steps 2 and 3 change output on purpose; the plan lists each difference.
- **Upgrade.** Each new file needs a verbatim `_SKILLS_MAPPINGS` row, a lockfile entry and a place in the "Guards" lists of `tests/test_meter.py` and `tests/test_replacement_tools.py`, plus a directory mapping in the layout catalog.
- Graph runs over ten files need the Maintainer's yes each time. Not measured yet: everything above except the note's sizes.

## Risks

- Removed flags break adopter scripts that pass them (use unknown). Adopters who used the test comparison lose it; the note found it named only in READMEs and one archived plan.
- A new ledger-version bump would cost adopters their history, as retiring the old formats now does for any adopter still on schema 6 to 8 (few if any, per the Maintainer); each step's reviewer reads the diff for it.
- A moved reader that needs a schema or reader-version bump: stop and report. Cost, estimated: steps 2 to 5 are moves a low-tier implementer can do.

## Why heavy

Step 4 changes `git_read.py` and `session.py`, which are security-reviewed, and the Meter reads provider logs (outside input), so the plan carries one Security Review. Step 4b is not the reason.

## Alternatives

Do nothing (the files grew from 1,500 to 6,309 lines in a month); tidy in place (still one 6,000-line file); package only, keeping Pulse (leaves two formats and the stale copy).

## Decisions the Maintainer must make

You said the rest seems in order; I do not read that as answering these.

1. **Adopter-visible removals** (step 2 and 3 above). Accepting this proposal authorizes them.
2. **Per-session figure.** Today's report gives project totals, not this session's cost. Wanted for the session-end summary, or not? Recommendation: wanted, as part of `report.py`.
3. **Step 4b (ledger check).** Include, or keep the full check. Recommendation: include.
4. **Run approvals** for graph runs over ten files.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-07

Held at `a07b1317f`; its six findings were folded in at `a1b2c49c2`. The short rewrite at `cd65875af` removed the section; this heading records that the review took place.

## Record

Earlier versions of this proposal, with the Reviewer's six findings (all accepted and folded into the sections above) and the Maintainer's two additions, are in git history through `51d6e3461`. Maintainer orders of 2026-12-07, verbatim: "I believe that everything else seems to be in order." and "I think this proposal has gotten huge, so we'll need to re-write it." Later, on the provider readers: "I suspect we don't need to rewrite the log readers at this time. We just need the code to be organized properly." That order removed the earlier step 6 and its separate plan.

## Decision -- Maintainer (scribed by Claude Haiku 5.5) -- 2026-12-07

**Tier**: heavy

**ACCEPTED.** The Maintainer's words, verbatim:

> "I accept all four of the decision as you've recommended them. Please scribe my acceptance of the proposal at the heavy tier"

This settles, as the proposal recommended each:

- Decision 1, adopter-visible removals (steps 2 and 3): accepted. Accepting the proposal authorizes them.
- Decision 2, per-session figure: wanted, as part of `report.py`.
- Decision 3, step 4b (ledger check): included, not dropped.
- Decision 4, run approvals: each graph run over ten files needs the Maintainer's yes, as the proposal's Risks section states. This Decision does not approve any run.

The proposal is accepted at the heavy tier. Its plan is required with an Internal Security Review, and it starts after v0.10.1.

## Amendment after the Decision -- Maintainer (recorded by Claude Fable 5.2, Strategy) -- 2026-12-07

The Maintainer's words, verbatim: "The table shouldn't be built into Cairn. There should just be a file installed that it uses--please put that into the meter rebuild proposal (as a post-decision amendment)" and "And make the upgrade/install thing part of that amendment as well". The second refers to the Maintainer's earlier words, "we need to regularly refresh the prices I suppose. Perhaps that should be an install/upgrade item?" Then, correcting the first record of this amendment, which had the file ride along from Cairn: "I think install and upgrade should prompt the adopting agent to fill the file, not have it ride along from Cairn. The pricing might be very different for adopters". On the session-end report, the same day: "Let's not have metered reports in JSON--I can't read that easily", "Does that need a small change in 0.10.1-dev to make sure it prints the meter as a table instead?" and "Go ahead with option 1 on 0.10.1-dev, and put the 0.11 rebuild note in the right place".

What this adds to the accepted scope:

1. **No table in the code.** Today `meter.py` carries the price table as text (`BUILTIN_MODELS_CONFIG`, a copy of `dev/.cairn/meter-models.json` at `152f6de0`) and uses it when the account has no `~/.cairn/meter-models.json`. The rebuild removes that copy. The Meter reads the table from one file in the project and has no fallback table in its code.
2. **Install and upgrade prompt for the file; Cairn ships no prices.** Install prompts the adopting agent to fill the price file with the models and rates that project pays. Upgrade prompts the agent to check that the file is still current. Neither writes prices of Cairn's own into an adopter's project. Cairn's own `dev/.cairn/meter-models.json` stays as Cairn's filled copy, kept current the same way.
3. **The session-end summary is a table the Meter prints.** Today the Meter's report has two forms and neither can be read by a person: on 2026-12-07 the JSON record was 489,000 characters and the text form was 982 lines, one per usage row since 2026-11-22. In `report.py` (step 3, and the per-session figure of Decision 2), the session-end summary is a short table: replies and weighted tokens for the day and for this session, by tool, model and tier, and by the plan or proposal the work was tied to, with untied work as its own row, and the coverage stated in a line. The JSON stays for tools. Until then, v0.10.1 has agents write those tables by hand in the reflection (`434a8ffed` on `0.10.1-dev`); the rebuild replaces that wording in the session-end skill and Cairn's Goodnight rule.

The plan settles, and its reviews read: where the file lives; what the prompt says and what the agent starts from (the format, and an empty or example file with no prices that could pass for real ones); what becomes of the account file `~/.cairn/meter-models.json`, given that one ledger serves several projects; what the Meter reports when the file is missing or a model is absent from it (today such a model gets counts and no weighted total); and the upgrade note for adopters. The measurement guidance, its shipped copy and `docs/measuring-costs.md` say the weights are built in and that weighted tokens divided by 1,000,000 is about the list price in US dollars; the plan rewrites those sentences, since the figure will follow whatever prices the adopter fills in. The "Stays" list above keeps `meter-models.json`; this amendment changes where the Meter gets it, not its format (`cairn-meter-models/1`).

No release step for prices is needed for adopters, since none ship. Measured: the passages named above, read 2026-12-07. Not checked: whether the 18 prices in Cairn's own table match the makers' current prices.

**Scope delta**: widened by items 1 and 2, on the Maintainer's order; item 3 settles the form of a summary already in scope. Tier unchanged (heavy).
