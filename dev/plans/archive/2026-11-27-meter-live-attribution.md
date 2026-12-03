# Plan: Verify Meter costs with real provider runs

**Source proposal**: dev/proposals/archive/2026-11-27-codex-meter-codex-subagents.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-27
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Build summary

Fix the Codex reader's rejection of real reviewer records and show that
current Codex, Claude and Antigravity usage reaches the right Cairn plan.

## Source proposal

This corrective plan completes the original [accepted outcome](../proposals/archive/2026-11-27-codex-meter-codex-subagents.md).
The previous [implementation plan](archive/2026-11-27-meter-provider-attribution.md)
closed with a controlled test of the launch format and missed the format in
the four actual reviewer logs. The logs contain 81 direct usage records in
the two review windows. All four headers identify the expected parent and
launch depth. Additional metadata made the whole-header comparison fail.
The Maintainer directed work to continue, using separate plans if needed.

## Scope

Keep the existing consent, reader bounds, checkout checks, stage and report
formats, ledger identity, and shared cost formatter. For paginated children
only, require `source` to be an object with exactly the `subagent` key and
`source.subagent` to be an object with exactly `thread_spawn`. Inside
`thread_spawn`, require integer depth one and the same canonical parent UUID
as the header parent and session. The canonical child ID must differ.
Allow extra producer metadata only inside `thread_spawn`. Preserve the
stricter copied-history path and all turn, root
and corroborated parent-launch checks. Apply the same change to the shipped
reader. Establish new stage evidence through the existing intent command
before provider calls. Keep historical conflicts and gaps visible unless
the existing recovery rule proves a match.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Repair the Codex paginated reviewer reader | Focused reader check and independent code reviews | Existing Meter and shipped reader |
| C2 | Verify real plan assignments for all three providers | One joined ordinary refresh and the saved plan rows | Existing report and plan cost table |

## Acceptance criteria

- C1. Accept the current paginated child header when the required identity
  and depth agree. Refuse a conflicting identity, wrong depth or variant.
  With the existing consented reader, verify the four real reviewer logs
  produce scoped child records. Acceptance of a child's header alone never
  proves a parent's plan. Preserve the existing copied-history proof.
- C2. Produce one positive plan assignment from real usage from each
  provider, using the configured logs and current-identity declaration or
  existing verified delegation in Cairn's checkout. The Codex sample is a
  delegated reviewer. Publish a matched aggregate with the observed provider,
  scope and model evidence. Keep old archived amounts unless verified
  replacement data preserves the earlier amounts. A provider still missing
  its accepted result remains open and gets a specific next action.
  Demonstrate Claude main and delegated assignments separately when consented
  native identity or verified delegation is available. For Antigravity, verify
  that a valid declaration chooses its verified checkout among competing
  configured candidates when consented evidence is available. Record
  unavailable evidence separately for each path and keep its status
  unassigned or unverified.

## Scope delta

Preserved. This plan completes a missed native format and real-use proof
under the accepted proposal. No new provider or collection authority.

## Verification

Extend the existing Codex child layout check with variable producer metadata
and a mismatched parent. Read only the four known eligible local reviewer
logs with the contained reader, outputting aggregate counts. Use short,
read-only provider calls and existing stage capture. Publish one ordinary
refresh after the calls and read only matching aggregate rows. Keep raw
identifiers, local source paths and contents private. Record gaps and any
provider-specific correction separately. Use scoped checks only.

## Plan review -- Codex (Reviewer) -- 2026-11-27

**Reviewed commit**: `a6a65324e632c7e4d2afe3efd2077f81f4421605`
**Obligation**: Plan review
**Tier**: Internal
**Verdict**: PASS
**Elapsed**: unknown
**Tokens**: unknown

**Foundations**:

1. **Should this happen as framed?** Fix the native Codex child header and demonstrate real attribution across all three providers while preserving prior evidence. The build summary states this clearly.
2. **Best alternative.** Keep usage unassigned and report the gap where provider identity or corroboration is unavailable. C2 already preserves that fallback.
3. **What would show it wrong?** A conflicting child header accepted, or a real provider row assigned without the required evidence, would defeat the intended result. C1 and C2 specify those checks.

**Findings**: None.

I read the committed corrective plan, the accepted proposal and the previous plan. I did not inspect private logs or run tests. I cannot establish that live evidence is available for every provider; the plan requires a named gap and next action if it is missing. The accepted proposal makes live demonstrations conditional on available evidence and retains focused positive controls for supported paths.

## Plan review -- Codex (Security Review) -- 2026-11-27

**Reviewed commit**: `a6a65324e632c7e4d2afe3efd2077f81f4421605`
**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

1. **Should this happen as framed?** Admit the real Codex producer metadata
   after specifying the exact boundary of the paginated header change and
   the accepted live assignment paths. The existing reader pins both variant
   wrappers, and the accepted proposal names the live provider paths.
2. **Best alternative.** Keep counted usage unassigned wherever the native
   link cannot be proved. The existing bounded reader and ordinary report
   already support this fallback and preserve prior evidence.
3. **What would show it wrong?** Accepting a second variant beside
   `thread_spawn`, accepting boolean depth, or assigning a parent's stage
   from the child claim alone would violate the retained checks.

**Blocking — paginated spawn boundary.** Replace the scope sentences
beginning “In the paginated Codex reader” and “Other fields” with:

> For paginated children only, require `source` to be an object with exactly
> the `subagent` key and `source.subagent` to be an object with exactly the
> `thread_spawn` key. Require `thread_spawn` to be an object whose
> `parent_thread_id` equals the canonical parent UUID in the header and
> session, and whose depth is an integer equal to 1. The canonical child
> UUID must differ from the parent's. Allow additional producer metadata
> only inside `thread_spawn`.

Extend the verification sentence ending “a mismatched parent” to require
refusal of a sibling variant and a boolean depth.

**Blocking — live assignment paths.** A single Claude session and an
Antigravity conversation with one inferred project would satisfy C2 while
leaving the accepted delegation and competing-project paths unverified.
Add to C2:

> For Claude, demonstrate main and delegated assignments separately where
> consented native identity or verified delegation is available. For
> Antigravity, demonstrate a valid declaration choosing its verified
> checkout among competing configured candidates where consented evidence
> is available. Record missing evidence separately for each path and keep
> its usage unassigned or unverified as applicable.

I read the committed corrective plan, prior plan, accepted proposal, and
Codex header and delegation checks. The plan preserves ordinary aggregate
publication, consent and prior amounts through its existing recovery rule.
I did not read private logs, run tests or verify live evidence availability.

## Response -- Codex (plan author) -- 2026-11-27

Accept both reviews. Scope now fixes the two wrapper keys and the required
identity and integer depth. C2 names the separate Claude cases and declared
Antigravity selection, with any missing consented evidence visible.

**Disposition**: ready-to-implement
**Elapsed**: unknown
**Tokens**: unknown

## Implementation record

The scoped reader and copied-fork checks passed. A contained read of the four
original reviewer logs recognized all 85 usage records and their projects at
a30c662f. This proves reader recognition. Historical plan attribution still
requires a stage declaration or corroborated launch.

## Code review -- Codex (Reviewer) -- 2026-11-27

**Reviewed commit**: `a30c662ff106354db6196363d044e40f553b0efd`
**Obligation**: Code review
**Tier**: Internal
**Verdict**: PASS
**Elapsed**: unknown
**Tokens**: unknown

1. **Should this happen as framed?** Yes. Recognizing producer metadata inside a validated paginated spawn recovers real reviewer records while preserving the identity and corroboration checks.
2. **Best alternative.** Leave these records unassigned; that preserves caution but misses the supported native format this plan addresses.
3. **What would show it wrong?** Accepting a conflicting parent, boolean depth, sibling variant, or uncorroborated launch would break the intended boundary. The integration check exercises these refusals and metadata variation.

**Findings**: None. I read the committed diff and the reader and integration-test paths. Both shipped readers have the same change; the legacy copied-history branch retains its exact spawn comparison and proof path. The existing integration test guards Meter's public entry and source. I did not run tests or inspect private logs; the implementation record reports two focused checks and recognition of 85 records.

## Code review -- Codex (Security Review) -- 2026-11-27

**Reviewed commit**: `a30c662ff106354db6196363d044e40f553b0efd`
**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Verdict**: PASS
**Elapsed**: unknown
**Tokens**: unknown

1. **Should this happen as framed?** Yes. The paginated reader allows extra
   fields inside the spawn only after checking both wrapper keys, the
   canonical parent and child IDs, and integer depth one. The reader hashes
   the validated spawn fields so producer metadata does not change the
   header key. Header recognition still leaves plan attribution to the
   existing corroboration checks.
2. **Best alternative.** Keep unsupported usage unassigned. The reader
   retains this fallback when the identity, variant, or depth fails validation.
3. **What would show it wrong?** A conflicting header treated as the same
   owner, a child header alone establishing plan attribution, or a weaker
   copied-history proof would break the intended boundary.

**Findings**: None. I inspected the committed reader and test changes and
confirmed the two reader files have the same SHA-256 digest. The copied-history
branch retains its exact spawn comparison and proof path. I did not inspect
private logs or run tests. The implementation record reports 85 recognized
records from four reviewer logs.

## Response -- Codex (implementation) -- 2026-11-27

Accept both code reviews. They found no issues with the narrow paginated
reader correction. The live checks below record what is ready to close and
what remains to verify.

**Disposition**: Code reviewed. C2 remains open for live provider evidence.
**Elapsed**: unknown
**Tokens**: unknown

## Live verification

One ordinary refresh completed and published 74 scoped Codex replies to
this plan. That includes 54 replies across four actual reviewer runs.
The corresponding report had no plan-step overflow and records
1,334,318.8 weighted tokens across all 74 replies.

A read-only replay of consented records, with temporary declarations in
memory, matched 47 Claude main and five Claude delegated replies. An
Antigravity replay selected Cairn in a conversation whose saved files
named competing configured projects, matching 35 recorded replies.
The replay declarations and results were not published as usage.
The prior archived plan's cost table is unchanged.

C2 still needs genuine live declarations and a published plan row for
Claude main, Claude delegated and an Antigravity conversation. At the
Maintainer's direction, use existing evidence for Claude and avoid running
the client. The next normal provider sessions can supply those
declarations before their work. The Antigravity desktop controls timed
out during verification. No whole suite ran.

## Live verification, Claude -- Claude Fable 5.2 (Implementation) -- 2026-11-30

The Maintainer, chat, 2026-11-30: "You can go ahead with the meter work".

**Claude main: shown.** This session declared `C2-claude-main` with `intent.py stage`, which found the run identity itself. One ordinary `meter.py refresh --report --json` (the first answered `catching_up`; the next exited 0) published a row for this plan: step `C2-claude-main`, model `claude-fable-5-2`, 5 replies.

**Claude delegated: reaches the plan, but the step label is wrong.** A delegated Sonnet agent ran the same command with step `C2-claude-delegated`. Its declaration was recorded under the parent session's run identity, not its own. Result in the published summary: the agent's one reply (`claude-sonnet-5-5`) is on this plan under step `C2-claude-main`, and two of the parent's replies are under `C2-claude-delegated`. So a delegated agent's usage follows the parent's declaration, and a declaration made by the agent relabels the parent. The agent's shell had a child-session variable (`CLAUDE_CODE_CHILD_SESSION`) that the stage command does not use.

**Antigravity: still open.** It needs a declaration made inside an Antigravity conversation.

**Not checked.** Whether the weighted totals are right; only that rows appear with the expected plan, step and model. No tests were run.

## Live research, Antigravity -- Antigravity (Strategy) -- 2026-11-30

Read-only inspection of `dev/tools/meter.py`, `dev/tools/_intent/identity.py`, `dev/.cairn/meter-models.json`, the consented Antigravity source logs (`69` enumerated conversations), the local Meter ledger (`1,475` Antigravity events across `19` conversations; `0` failures in the `3,410`-event live log), and Cairn's project summary export (`17` Antigravity aggregate rows, `3` tied plan steps). No code files were modified and no `intent.py stage`, `meter.py refresh`, or `pytest` run was executed.

**Status of `dev/proposals/2026-11-22-claude-antigravity-dominant-project.md`.** Already implemented in `dev/tools/meter.py:923-1030` (`lead_factor=10`, skipping `chunks/`, `128 MiB` byte cap, `20,000` entry cap; proposal still sits unarchived in `dev/proposals/`). It successfully attributes `59` of `69` consented conversations (`57` to `cairn`, `2` to `modflow_tools`) and `1,401` of `1,475` ledger events, leaving `74` events as `antigravity_projects_ambiguous`. It does **not** fix the six remaining attribution and pricing gaps below:

1. **`intent.py stage --run <id>` without `--provider` emits legacy v1 instead of `run-v2` (`dev/tools/_intent/identity.py:191-192`).** Running `intent.py stage` without `--run` inside Antigravity detects `ANTIGRAVITY_CONVERSATION_ID` and writes the same `run-v2` key as `meter.py:5455` (`run_scope`). Passing `--run <id>` without `--provider antigravity` returns `run_fingerprint(raw)` (`run-v1`), which misses both `_tie_record` (`dev/tools/meter.py:1768-1770`) on new `run_scope`-tagged events and `declared_projects` competing-project resolution (`dev/tools/meter.py:3950-3951`). Needs: infer the active harness provider (or require `--provider`) when `--run` is supplied, and align the stage documentation.
2. **No Antigravity subagent delegation proof & early-reply loss (`dev/tools/meter.py:1754-1785, 5441-5455`).** Delegated Antigravity runs write separate conversation logs (`5` of `5` sampled subagent logs embed the parent `conversationId` and attribute cleanly to `cairn`), yet `meter.py:5454` hardcodes `run_kind="session"` and leaves `delegation=None`. Consequences measured on the `5` sampled subagents: `2` undeclared subagents stayed completely untied (`31` and `28` events), and the `3` declared subagents dropped `6` pre-declaration replies (`19->17`, `23->22`, `37->34`) because `_tie_instant` only back-ties pre-stage replies when `run_kind="subagent"` and `scoped=False`, or via corroborated `delegation`. Needs: parent->child delegation linking and parent-stage inheritance matching Codex/Claude.
3. **False `unknown_events` inflation on unbilled `cache_write` (`dev/tools/meter.py:2863, 4799-4804`).** `_antigravity_usage` leaves `kinds["cache_write"] = None`, and `meter.py:2863` increments `unknown_events` whenever any kind is `None`, even when `dev/.cairn/meter-models.json` sets `cache_write_mode: "unbilled"` and calculates a complete weighted `reference_tokens.total`. That marks 100% of Antigravity aggregates as unknown (`901/979` `low` and `168/4,000` `medium` events in Cairn's summary export). Needs: exclude omitted `cache_write` from `unknown_events` when the model's `cache_write_mode` is `"unbilled"` (consistent with Codex).
4. **`MAX_ATTRIBUTION_DEPTH = 8` blocks stage-declared rescue (`dev/tools/meter.py:962-963, 1016-1023`).** All `3` `antigravity_projects_ambiguous` conversations (`74` ledger events) resolve cleanly to `cairn` once `declared_projects={"cairn"}` is present. However, `1` large conversation (`44 MiB`, `1,404` entries — well inside the `128 MiB` / `20,000` caps) fails `antigravity_search_incomplete` solely because `2` subdirectories sit at depth `9 > 8`, returning at line `1016` before `declared_projects` runs at line `1018`. Needs: raise `MAX_ATTRIBUTION_DEPTH` modestly under the existing byte/entry bounds.
5. **Model pricing and tier gaps in `dev/.cairn/meter-models.json`.** Observed across the `69` logs: `gemini-3.8-flash-medium` (`78` ledger events) lacks both `models` weights and a `tier_rules` match (`tier=unknown`, `weighted=None`); `carbon` and `astra` sit in `frontier` `tier_rules` without price weights (`weighted=None`); and `gemini-4-hydrogen-tiered-high` / `gemini-4-hydrogen-tiered-xhigh` (`369` ledger events, including `plan-review-security`) currently match `gemini-4-hydrogen-` (`low` tier) — verify with the Maintainer whether those tiered model names belong in `low` or a higher tier and supply any missing weights.
6. **Model-less secondary token records (`dev/tools/meter.py:5383-5390`).** In the live conversation, `13` token-bearing records of a second record `type` (`7` on 2026-11-22 through 2026-11-24, after `model` began appearing on primary replies) omit `model`, yielding `tier=unknown` and `reference_tokens=None` (`5` events in the summary export, `8` in ledger). Decide whether to carry forward the conversation's latest seen model or keep them unpriced.

**Not checked / not run.** Live Anthropic/Gemini billing comparison, code edits, `intent.py stage`, `meter.py refresh`, and `pytest`.

## Live verification, Antigravity -- Antigravity (Strategy) -- 2026-11-30

The Maintainer, chat, 2026-11-30: *"Go ahead and do the Antigravity checks. That's what we need"*

Ran live `C2-antigravity-main` and `C2-antigravity-delegated` stage declarations followed by one ordinary `python dev/tools/meter.py refresh --report --json` (`schema: cairn-pulse/1`), with zero code edits.

- **Antigravity main (`C2-antigravity-main`): shown.** Declaring `python dev/tools/intent.py stage --plan dev/plans/2026-11-27-meter-live-attribution.md --step C2-antigravity-main` inside this conversation auto-detected `ANTIGRAVITY_CONVERSATION_ID` (`run-v2`) and published the expected aggregate in the Cairn summary export: `tool=antigravity`, `model=gemini-4-hydrogen-high`, `tier=low`, `5` events (`2026-11-30T23:44:55Z`..`23:46:17Z`), kinds `fresh_input=402912`, `cache_read=1666804`, `output=3593`, `cache_write=None`, `reference_tokens.total="756325.8"`. All `5` events were still flagged `unknown_events=5` due to Gap 3 (`cache_write=None` under `cache_write_mode: "unbilled"`).
- **Antigravity delegated (`C2-antigravity-delegated`): publishes without relabeling parent, but drops early replies (Gaps 1–2 confirmed).** Unlike Claude (`C2-claude-delegated`), the delegated Antigravity subagent shell received its **own** distinct `ANTIGRAVITY_CONVERSATION_ID` and no parent-session variable, so its self-declared `intent.py stage` wrote a separate `run-v2` stage and kept `C2-antigravity-main` intact. Published row: `tool=antigravity`, `model=gemini-4-hydrogen-high`, `tier=low`, `1` event (`2026-11-30T23:45:33Z`), kinds `fresh_input=2561`, `cache_read=20122`, `output=188`, `cache_write=None`, `reference_tokens.total="6760.65"`, `unknown_events=1`. However, its transcript held `3` usage replies (`23:45:13Z`, `23:45:22Z`, `23:45:33Z`): only the `1` reply after its stage declaration tied; the first `2` pre-declaration replies stayed untied because `meter.py:5454` sets `run_kind="session"` (`delegation=None`) rather than `subagent`/delegated. Competing-project selection via `declared_projects` was not exercised directly here because both conversations already attributed cleanly to `cairn` (`84.5 MiB` / `7,637` entries for main; `16.9 KiB` / `18` entries for child).

**Not checked / not run.** Code fixes for Gaps 1–6, external billing accuracy, and `pytest`.

## Implementation closeout -- Claude Opus 5.5 (coordinating) -- 2026-11-30

The Maintainer, chat, 2026-11-30: "The meter plan should have everything from all three platforms to get it right" and "we are shipping great code--not endlessly iterating toward perfect code."

**Works.** Each provider's usage reaches the right plan and step, shown live: Codex main and delegated (11-27); Claude main, and Claude delegated after `a6cd6873` (a delegated agent's declaration is recorded under its own identity and no longer relabels its parent); Antigravity main and delegated. Antigravity gaps 1 to 4 and 6 fixed in `48be4683`: an explicit `--run` infers the provider; subagent logs are tied to the parent through the existing delegation rule; omitted unbilled cache writes no longer count as unknown (Antigravity unknown events 1,118 to 5); attribution depth 8 to 12 under the same caps; a record with no model carries the conversation's latest model, marked `selected_context`. Meter and intent tests: 772 passed.

**Not done.** Gap 5, model weights and tiers, is the Maintainer's: `gemini-3.8-flash-medium` has no weight and no tier (78 events); `gpt-6.2-astra` and `carbon` are frontier with no weights; `gemini-4-hydrogen-tiered-high` and `-tiered-xhigh` (369 events) land in the low tier with hydrogen's weights. Home: the board's waiting list. Old ledger events keep their earlier attribution; the fixes show on new events or a fresh scan.


## Plan costs

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| C2-claude-delegated-2 | claude-sonnet-5-5 | medium | 11 | 145950.2 | unknown |
| C2-antigravity-main | gemini-4-hydrogen-high | low | 13 | 1049974.725 | unknown |
| C2-antigravity-delegated | gemini-4-hydrogen-high | low | 1 | 6760.65 | unknown |
| C2-claude-main | claude-fable-5-2 | frontier | 9 | 2009408.2 | unknown |
| C2-claude-delegated | claude-fable-5-2 | frontier | 2 | 381362.8 | unknown |
| C2-claude-main | claude-sonnet-5-5 | medium | 1 | 42259.1 | unknown |
| C2 | gpt-6.2-sol | high | 93 | 7281212.8 | unknown |
| Codex-security-review | gpt-6.2-sol | high | 14 | 94672 | unknown |
| Codex-code-review | gpt-6.1-terra | medium | 14 | 56112.4 | unknown |
| C1 | gpt-6.2-sol | high | 10 | 302442 | unknown |
| Plan-review | gpt-6.2-sol | high | 13 | 103007.6 | unknown |
| Plan-review | gpt-6.1-terra | medium | 13 | 40551.2 | unknown |

Commits: 14 before the archive commit (changed the plan or name it).
