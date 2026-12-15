# Plan: Finish the upgrade with working tools

**Source proposal**: dev/proposals/archive/2026-12-15-codex-upgrade-guidance.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: none yet
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/working-agreements.md

## Build summary

Help agents resolve retained tool edits and obsolete callers before they retire any files.

## What exists

The [trials](../release/evidence/v0.12.0-upgrade-trials-2026-12-15.md) found compatible hashes alongside incompatible code. The installer already compares verbatim files, classifies security transitions, lists old paths and selects commands from a retirement table. Its old-path report prints up to twenty matches per section unless the agent requests the full list. The installer should keep doing those jobs without running project code.

**Planned symbols.** None. Reuse the report, command registry, file classifications and comparisons. No new functions or public names.

## The work

1. **Report**. In `install/_scaffold/lockfile.py`, describe the recorded revision in the equality and distance messages. In `install/_scaffold/upgrade.py`, use the existing locally modified file classification to warn about retained code in the plan and stage. Include package members. Point to comparison and post-apply checks. Use the existing security transition to prompt a review of old onboarding offers. Include actionable reminders at apply. Preserve the escaped detail and every existing disposition.
2. **Callers**. In `install/_scaffold/config.py`, correct both self-audit mappings. In the old-path report distinguish the dispatcher invocation and the named-file scanner. Check the selected source before recommending a replacement. Put executable callers ahead of historical Markdown in the matches already found, without reordering reads. Retain skipped paths, the full list, output escaping and all byte, file and path limits. Keep command hints separate from executable instructions. Never execute target files. Retain every refusal, hash, receipt and write boundary.
3. **Guide**. In `install/UPGRADE.md`, rewrite the workflow in the order an agent acts. Remove repeated advice and put each exception beside the action it changes. Cover the 0.11 route, intermediate commit guidance, both verification launchers and the three content commands. Explain how to compare retained code, carry local changes forward and finalize only reviewed paths. Use a full preview before retirement. Search preserved code outside filled slots and untracked automation separately. Cover tests, scripts, hooks, slots, skipped files, moved settings, stale onboarding offers and old graph commands. Check graph startup and guard match counts, including roots. Explain conversion in linked worktrees, backups and unnamed skips. Remove the blank line before the last conditional ends in `templates/core/dev/agent_collaboration.md`. Keep all instructions and conditional markers.
4. **Verify and record**. Update both sides of the protected source-program check in `tests/security/test_git_read_routes.py` and the matching expectation in `tests/test_drift_surfacing.py`. Keep the positive and negative controls, existing Guards and all test cases. Adjust public Promises with the behavior. Extend the related Unreleased entry in `CHANGELOG.md` and cross off the work in `dev/PLANNING.md` at closeout.

## Scope check

All four trial findings and graph migration guidance. No change to doctrine, graph selection, onboarding choices, stored evidence, installer permissions or sibling projects. No new refusal. This is a protected installer change with a single plan-stage Security Review.

## Shown working

Use Cairn Python 3.13 on Mac. Check disposable projects through the upgrade command. Retain a modified graph component, show the warning, repeat the preview after apply, confirm the edited bytes and the limits on finding old calls outside slots and try the graph after reconciliation. Include both historic runner paths, dispatcher and file scanner, a security transition, a late caller after twenty prose matches and the full list. Check the rendered guide for both lifecycle settings. Check graph conversion and coverage against the trial evidence and a disposable example. Run prose claims, links, snippets, neutrality and whitespace checks.

Use `test_graph.py select 5338d25c2 HEAD` and `coverage 5338d25c2 HEAD` on the committed change. Run the fewest selected development files needed through the graph, including the existing protected Git check when selected. No release-only files, permanent additions or scientific work.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Codex GPT-6 -- 2026-12-15

**Foundations**

1. **What already exists?** I traced plan and stage to `_print_upgrade_report` and plan and apply to `_old_path_lines`. The existing classifications and retirement labels cover both runner locations.
2. **Is the arc complete?** The proposal and trials are covered, with two gaps in the advice an agent sees.
3. **Is there a simpler set of changes, including fewer tests?** Keep the existing checks. The disposable preview and a direct read can settle both points.

1. **Put the caller check before removal.** At `9fd649887`, `install/_scaffold/upgrade.py` lines 7207–7232 print the removal command before listing callers or skipped files. An agent following the preview could remove the helper that the trial test needs. Apply Plain Language 10, “Put conditions and warnings before the step they apply to”. Move the command below the report and condition it on reviewing the full list and resolving remaining callers, including those outside the scan. Check that order in the late-caller example. Keep the printed command and labels together under “Files Cairn stopped shipping” as `tests/test_installer_state_checks.py` lines 2918–2935 require.
2. **Describe the count precisely.** In `install/_scaffold/lockfile.py`, `_behind_by_n` counts commits reachable from the selected revision but absent from the recorded one. I got zero from `git rev-list --count 9fd649887..938ddd706` even though the revisions differ. Describe that one-way count in the distance message. Reserve a match for the equality branch. This needs no extra Git reads.

I reviewed the committed sources and trial evidence. I did not run permanent tests or try an upgrade.

## Plan review -- Codex GPT-6 (Security Review) -- 2026-12-15

The replacement text also controls whether the installer may delete an old security tool. I traced the plan at `9fd649887` through the installer and compared the tagged runners with the current scanner. I ran a temporary Python 3.13 probe on both table entries. I ran no upgrade or permanent tests.

**Foundations**

1. **What already exists?** The bounded reader reports escaped paths and fixed labels in `install/_scaffold/upgrade.py:6352-6423`. No new symbols are planned.
2. **Is the arc complete?** The guide and report need the same mode choices for both old programs.
3. **Is there a simpler set of changes?** Keep the table edit to one appended argument per runner. Use fixed advice without parsing or printing project commands.

**Findings**

1. **Important. Preserve the first word.** In `install/_scaffold/upgrade.py:1223-1225`, the trusted table identifies security tools by the first word of the replacement. My probe found that adding a leading `python` changes the first word for both runners, bypassing the checks at lines 3767-3777 and 3927-3931. A project could then remove a shipped runner before its replacement was ready. In `install/_scaffold/config.py` lines 733 and 751 use exactly `dev/tools/security.py content --audit`. A direct read settles this.
2. **Important. Preserve the caller’s mode.** Project text is user-controlled. The report at `install/_scaffold/upgrade.py:6414-6423` collects names, which cannot establish the arguments. In v0.11.0, the scanner (see line 1661 of `git show v0.11.0:templates/modules/team-gated/content_scan.py`) accepts both audit modes as well as files. Show that existing flags survive the move. A dispatcher caller of either program needs `--dispatcher` alone. Combining it with `--audit` scans nothing and returns 2 (`templates/modules/team-gated/_security/content/__init__.py:2000-2006`). Include both calls in the same disposable preview.
