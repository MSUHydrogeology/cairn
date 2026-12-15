# Plan: Finish the upgrade with working tools

**Source proposal**: dev/proposals/archive/2026-12-15-codex-upgrade-guidance.md
**Status**: ready-to-implement
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: plan usual 5e94c7144 (Codex GPT-6, 2026-12-15), plan security ec9b0e202 (Codex GPT-6, 2026-12-15)
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/working-agreements.md

## Build summary

Help agents resolve retained tool edits and obsolete callers before they retire any files.

## What exists

The [trials](../release/evidence/v0.12.0-upgrade-trials-2026-12-15.md) found compatible hashes alongside incompatible code. The installer already compares verbatim files, classifies security transitions, lists old paths and selects commands from a retirement table. Its old-path report prints up to twenty matches per section unless the agent requests the full list. The installer should keep doing those jobs without running project code.

**Planned symbols.** None. Reuse the report, command registry, file classifications and comparisons. No new functions or public names.

## The work

1. **Report**. In `install/_scaffold/lockfile.py`, describe the recorded revision in the equality and distance messages. Count commits in the selected source absent from the recorded one. Only matching identifiers give the equality message. In `install/_scaffold/upgrade.py`, use the existing locally modified file classification to warn about retained code in the plan and stage. Include package members. Point to comparison and post-apply checks. Use the existing security transition to prompt a review of old onboarding offers. Include actionable reminders at apply. Preserve the escaped detail and every existing disposition.
2. **Callers**. In `install/_scaffold/config.py`, use exactly `dev/tools/security.py content --audit` for both former runners. The first word identifies a security tool. In the old-path report distinguish the dispatcher invocation of either old program from a self-audit or a file list. Use fixed advice, never copied arguments. Check the selected source before recommending a replacement. Put executable callers ahead of historical Markdown in the matches already found, without reordering reads. Retain skipped paths, the full list, output escaping and all byte, file and path limits. Show the removal command after the path list. Condition it on a full preview and a separate check for callers outside the scan. Keep command hints separate from executable instructions. Never execute target files. Retain every refusal, hash, receipt and write boundary.
3. **Guide**. In `install/UPGRADE.md`, rewrite the workflow in the order an agent acts. Remove repeated advice and put each exception beside the action it changes. Give the version table its referenced Start here heading. Cover the released 0.11.0 route, intermediate commit guidance, both verification launchers and the three content modes of the former tools. Explain how to compare retained code, carry local changes forward and finalize only reviewed paths. Use a full preview before retirement. Search preserved code outside filled slots and untracked automation separately. Cover tests, scripts, hooks, slots, skipped files, moved settings, stale onboarding offers and old graph commands. Check graph startup and guard match counts, including roots. Explain conversion in linked worktrees, backups and unnamed skips. Remove the blank line before the last conditional ends in `templates/core/dev/agent_collaboration.md`. Keep all instructions and conditional markers.
4. **Verify and record**. Update both sides of the protected source-program check in `tests/security/test_git_read_routes.py` and the matching expectation in `tests/test_drift_surfacing.py`. Keep the positive and negative controls, existing Guards and all test cases. Adjust public Promises with the behavior. Extend the related Unreleased entry in `CHANGELOG.md` and cross off the work in `dev/PLANNING.md` at closeout.

## Scope check

All four trial findings and graph migration guidance. No change to doctrine, graph selection, onboarding choices, stored evidence, installer permissions or sibling projects. No new refusal. This is a protected installer change with a single plan-stage Security Review.

## Shown working

Use Cairn Python 3.13 on Mac. Check disposable projects through the upgrade command. Retain a modified graph component, show the warning, repeat the preview after apply, confirm the edited bytes and the limits on finding old calls outside slots and try the graph after reconciliation. Include both historic runner paths, dispatcher and file scanner, a security transition, a late caller after twenty prose matches that must precede removal advice and the full list. Check the rendered guide for both lifecycle settings. Check graph conversion and coverage against the trial evidence and a disposable example. Run prose claims, links, snippets, neutrality and whitespace checks.

Use `test_graph.py select 5338d25c2 HEAD` and `coverage 5338d25c2 HEAD` on the committed change. Run the fewest selected development files needed through the graph, including the existing protected Git check when selected. No release-only files, permanent additions or scientific work.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Review outcomes

1. Usual, taken. Show the removal command after the caller report and put the full list and manual checks first. Keep the printed example in the guide.
2. Usual, taken. Explain what the one-way Git count measures. A count of zero alone does not prove equality.
3. Security, taken. Keep the tool path as the first word in both mappings so the existing security retirement checks still apply.
4. Security, taken. Explain the distinct modes of both old programs without interpreting or echoing project commands. Check the dispatcher and audit forms together.
