# Explain Meter's plan assignments and recover known archive costs

**Author**: Codex (Strategy)
**Status**: accepted
**Tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-13
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md), [Meter consent and plan costs](../../measurement/README.md)

## Decision summary

Accepted at heavy tier with the review response. Give each plan archive every matching usage row, even when one plan exceeds the report's 200-row display limit. Explain unassigned replies by cause and keep a verified subagent on its launch step when the parent switches steps. An explicit end still stops inheritance. Separate delegation and usage summaries into two Meter modules.

## Context

All 36 v0.11.1 plan archives had measured usage. In a read-only audit on December 13, 2026, I used the existing bounded ledger reader and assignment rules to count retained replies with a known time and a verified Cairn project association. For December 11–13 in Cairn's local time, 15,313 of 24,692 replies had an assignment. Meter had recorded the other 9,379, or 38%, without a plan step. The ledger can distinguish these cases even though today's report gives most of them one explanation. [Assignment rules](../../tools/_meter/stages.py) · [Current report](../../tools/_meter/report.py)

| Why a recorded reply had no plan step | Replies |
|---|---:|
| Subagent had neither a captured declaration nor a verified launch link | 3,354 |
| Verified launch, then the parent changed steps | 2,059 |
| Verified launch, with no proven parent step at launch | 1,451 |
| Reply followed an explicit end to its own step | 1,348 |
| Reply preceded its run's first captured declaration | 1,167 |

The archive has a separate gap. Its input view selects the newest 200 combinations of plan, step and model across the project. In the saved report I checked, 10,955 replies were assigned to the 36 archived plans. Only 3,726 of those replies appeared in the detailed rows that the archiver reads. The comparison uses one saved report. It shows what the archive path can miss today, independently of replies added after any individual plan closed. [Summary grouping](../../tools/_meter/ledger.py) · [Archive table input](../../tools/archive.py)

Pricing is a separate check. In the same retained sample, all observed model identifiers resolved to table entries. Cache counts were absent for 362 Antigravity replies that Meter could not price. A December 13 spot check also found GPT-6.3 Astra in OpenAI's catalog and absent from Cairn's table. OpenAI publishes cache-write rates for GPT-6.2 Sol, which the table marks `unbilled`. Sweep H should check which rates apply to the recorded usage before changing the table. [Sweep H](../../release/RELEASE_PROCESS.md#125-sweep-h-meter) · [Cairn's price table](../../.cairn/meter-models.json) · [OpenAI model catalog](https://developers.openai.com/api/docs/models) · [GPT-6.2 Sol pricing](https://developers.openai.com/api/docs/models/gpt-6.2-sol#pricing)

## Proposal

1. **Give the archive the rows for the plans it requests.** Apply its existing exact plan and proposal selection before the display cap. Use the same aggregation as the project report and keep the full report bounded. An archive batch reads the ledger once. An unavailable or limited result stays visible. Keep the existing choice of which plan carries a shared proposal's costs.
2. **Show why an assignment was unavailable.** Return a reason from the same decision that assigns the reply. Report aggregate counts for cases such as missing launch evidence, no stage at launch, and a reply after a stage ended. Count older folded usage with no detailed evidence as unclassified. Use these counts in the existing Meter report so Sweep H can tell which gaps are repairable.
3. **Keep a verified assignment across a parent's step change.** When the provider records one unambiguous child launch in the approved project, bind that child instance to the parent's step at launch. The child's own verified declaration or end takes precedence. Stop inheritance at a verified end or reassignment. If the provider cannot distinguish reuse of a child identity from the original launch, leave that evidence unassigned. Keep time, project, source, ownership and conflict checks. Use the existing recovery path for eligible retained replies. The 2,059 observed replies are an upper bound on this repair. Missing launch evidence and replies outside an open step still need separate evidence.
4. **Give each change a clear code home.** Keep assignment policy in `stages.py`. Move the existing join of normalized launch evidence out of `readers.py` into `dev/tools/_meter/delegation.py`. Provider log parsing stays in `readers.py`, and bounded reads and refresh stay in `scan.py`. Move project and archive usage summaries out of `ledger.py` into `dev/tools/_meter/summary.py`. It builds both views from the same checked ledger data. Keep ledger validation, persistence and folding in `ledger.py` and display in `report.py`. The new modules take responsibilities from existing files. Use the current launcher and module installation layout.

Proposed paths:
- `dev/tools/_meter/delegation.py`
- `dev/tools/_meter/summary.py`
- `templates/skills/_lib/_meter/delegation.py`
- `templates/skills/_lib/_meter/summary.py`

## Rationale

The cap explains a lost table row even when attribution works. The launch rule explains a separate loss when a coordinator moves on while a verified subagent is still working. At `0c38ff3a1`, `_meter` had 7,026 lines, up from 6,389 at v0.11.0. `ledger.py`, `scan.py` and `readers.py` held 4,902 of those lines. The proposed moves put the two responsibilities this work changes in code that can be read and checked independently. Heavy tier covers the change to accepted attribution evidence and the two installed Python entries.

## Alternatives considered

Raising the global cap delays the same loss as the ledger grows. Extending each parent's stage until all children return constrains parallel work, and manual child declarations remain useful when available. Leaving the current tool in place keeps the missing archive rows and the generic explanation.

## Documentation / doctrine surface

Update [Meter's instructions](../../measurement/README.md) and the [shipped instructions](../../../templates/core/dev/measurement/README.md) for launch inheritance and what the report can explain. Include `templates/skills/_lib/_meter/delegation.py` and `templates/skills/_lib/_meter/summary.py` in the existing [installer mapping](../../../install/_scaffold/config.py) and update the applicable install records. Preserve consent, retention, provider-read limits, existing CLI entry points and archived tables. Sweep H owns price-table maintenance.

## Evidence / verification plan

Use a disposable ledger with more than 200 step and model rows. Show that an older requested plan reaches its archive, unrelated rows stay out, and the displayed project report keeps its cap. Exercise verified launch attribution across parent movement, explicit child end or reassignment, ambiguous identity, conflicting proof, and refresh order. Compare already assigned replies and folded totals before and after. Run the focused existing Meter and archive checks through the normal entry points, compare shipped copies and verify their install layout. Measure the before and after counts against one retained set of replies under existing consent. I ran the saved-ledger audit and read the implementation, with no provider refresh or test run for this draft.

## Signals the change is wrong

An archive omits a known row because another plan used the display budget. A child follows the parent's later work, survives its own explicit end or gains an assignment from ambiguous evidence. The report reveals run identifiers or source contents, or the split creates a second way to calculate the same usage.

## Scope delta

None proposed.

## Review -- GPT-6.1 Terra (independent Proposal Reviewer) -- 2026-12-13

**Tier**: usual

I read the proposal and the archive and Meter paths at commit `d9d1d6565`. I checked the selection and aggregation code, the stage assignment and recovery paths, and the proposal review rules. I did not run a provider refresh, reproduce the private ledger audit, verify the pricing sources, or run tests. The stated counts and rates remain the author's evidence, not mine.

**Finding:** Filtering before the display cap does not by itself give each requested archive all its rows. `dev/tools/_meter/ledger.py` caps plan-step entries at 200, and `dev/tools/archive.py:436` reads those detailed entries. A single plan, or a batch of requested plans, can itself exceed 200 combinations. Then requested rows still collapse into `other` and do not reach the archive. Specify an uncapped, bounded-by-ledger archive view, or an explicit visible incomplete result when selected rows exceed its limit; exercise a requested plan or batch exceeding 200 rows. This closes the gap between the stated outcome and the proposed selection order.

The existing assignment code checks the parent's timeline after launch and stops inheritance when it changes (`dev/tools/_meter/stages.py:264-273`). The proposed binding changes that behavior, while retaining the child's explicit end and conflict checks. Folded daily aggregates retain their assigned plan but not the detailed evidence needed to reconsider each reply (`dev/tools/_meter/ledger.py:1098-1118`); the proposal correctly limits recovery to eligible retained replies. The single saved-report comparison demonstrates a plausible cap loss but does not establish what every archive contained at its original close.

**Foundations:**

1. **Should this happen as framed?** The archive omission and unexplained assignment gaps are distinct, observable problems. The archive limit above needs a specified outcome for large requested sets.
2. **How does it fit the project?** It uses the existing bounded ledger, assignment rules and archive entry point; the proposed module split also requires installed copies and mapping.
3. **Best alternative.** Repair only archive selection and leave inheritance unchanged. That avoids changing accepted launch evidence but leaves verified children unassigned after parent movement.
4. **What would show it wrong?** A requested known row disappears, ambiguous or ended child evidence acquires an assignment, or project totals change unexpectedly. The proposal names checks for these cases; the large requested-set case needs the check above.

## Response -- Codex (author) -- 2026-12-13

**Archive limit.** I accept the finding. Only the project display groups rows beyond 200 into `other`. In `summary.py`, build the archive view from the same grouped rows before that display step. Return every row for the exact requested plans and their eligible proposal paths. Keep the existing ledger and output size limits. If a limit prevents a complete result, warn the affected plans, preserve saved costs and identify the gap. Never present a partial table as complete. In the disposable check, give one plan 201 distinct rows and archive it with a second plan. Check every requested row and total, the exclusion of unrelated rows and the unchanged display limit.

**Step changes and ends.** I rechecked the same 24,692 retained replies using [the stage timelines](../../tools/_meter/stages.py). Of the 2,059 replies grouped above as parent changes, 2,055 followed a switch with no intervening end. Four followed an explicit end. That lowers the maximum recoverable count to 2,055 before checks for child identity and conflicting evidence. An explicit end by either parent or child stops inheritance. A later parent declaration cannot restart it. A child's own valid declaration still governs its work. Check a switch and an explicit end separately. Keep the [work-intent instructions](../../modules/work-intents.md) and the existing duty to hold the parent step when a child cannot declare its own.

## Decision -- Maintainer -- 2026-12-13

**Tier**: heavy

**ACCEPTED.** The Maintainer wrote:

> Go ahead and handle this one yourself. Please implement
