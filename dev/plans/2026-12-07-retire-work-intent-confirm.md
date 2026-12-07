# Plan: Retire interactive work-intent commit confirmation

**Source proposal**: dev/proposals/archive/2026-12-07-codex-retire-work-intent-confirm.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-07
**Rules that apply**: [protected surfaces](../rules/protected-surfaces.md), [testing](../rules/testing.md) and [working agreements](../rules/working-agreements.md).

## Build summary

Remove the interactive confirmation prompt and keep warning and opt-in blocking for work-intent commit checks.

## What exists

The self-hosted and installed conflict engines share the same config reader, staged-path overlap decision and block message. The confirmation branch alone opens a terminal. The existing override can proceed with a specific commit after the warning. The [incident retirement](archive/2026-12-07-retire-incident-tracking.md) recorded the already-failing terminal opener and the headless refusal.

## The work

In both engine copies, remove the prompt, its terminal opener and private test exports. Keep the existing `warn` and `block` values. Map the exact old `confirm` value to `block` in the existing reader, through both configuration paths. This preserves the old default refusal of a fresh overlap without a terminal and lets a project choose `warn` explicitly. Keep the fallback for unknown or unreadable values and the existing commit-specific override. Preserve the known-different-session and freshness conditions, staging checks, warnings and hook install behavior. Remove references to the prompt in both CLI and facade copies.

Update both work-intent module guides and Cairn's coordination guide. Preserve consent for attributing another author's uncommitted changes. Close the v0.10.1 planning row and add an Unreleased entry at archive.

## Scope check

The [decision](../proposals/archive/2026-12-07-codex-retire-work-intent-confirm.md) authorizes retiring interactive confirmation and the testing associated with it. This plan uses the old blocking outcome for an existing confirmation setting. It makes no new setting, command or migration tool.

## Shown working

- Search live code, tests, rules and shipped files for the removed prompt, private helpers and supported mode list. Test the search against the previous code. Retire only checks unique to the prompt. No protected roster change is planned.
- Keep coverage in [the existing work-intent hook tests](../../tests/test_intents.py) at the Git commit boundary. Exercise a fresh overlap from another session under warning and blocking, and verify the existing explicit override. Verify that an old confirmation setting follows blocking without a prompt and that a session can commit its own claimed file. Exercise the legacy and canonical config locations and a stale claim in a disposable repo where standing tests do not cover them.
- Check the shipped and self-hosted twins and run the focused graph file under the Cairn interpreter. Use the scoped claim, link, snippet and neutrality checks for changed prose. Record the committed coverage comparison. Release certification retains its normal schedule.

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
