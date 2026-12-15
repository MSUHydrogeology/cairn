# Plan: Finish the upgrade with working tools

**Source proposal**: dev/proposals/archive/2026-12-15-codex-upgrade-guidance.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: plan usual 5e94c7144 (Codex GPT-6, 2026-12-15), plan security ec9b0e202 (Codex GPT-6, 2026-12-15), code usual 08f34b1ae (Codex GPT-6, 2026-12-15)
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/working-agreements.md

## Build summary

Help agents resolve retained tool edits and obsolete callers before they retire any files.

## What exists

The [trials](../../release/evidence/v0.12.0-upgrade-trials-2026-12-15.md) found compatible hashes alongside incompatible code. The installer already compares verbatim files, classifies security transitions, lists old paths and selects commands from a retirement table. Its old-path report prints up to twenty matches per section unless the agent requests the full list. The installer should keep doing those jobs without running project code.

**Planned symbols.** None. Reuse the report, command registry, file classifications and comparisons. No new functions or public names.

## The work

1. **Report**. In `install/_scaffold/lockfile.py`, describe the recorded revision in the equality and distance messages. Count commits in the selected source absent from the recorded one. Only matching identifiers give the equality message. In `install/_scaffold/upgrade.py`, use the existing locally modified file classification to warn about retained code in the plan and stage. Include package members. Point to comparison and post-apply checks. Use the existing security transition to prompt a review of old onboarding offers. Include actionable reminders at apply. Preserve the escaped detail and every existing disposition.
2. **Callers**. In `install/_scaffold/config.py`, use exactly `dev/tools/security.py content --audit` for both former runners. The first word identifies a security tool. In the old-path report distinguish the dispatcher invocation of either old program from a self-audit or a file list. Use fixed advice, never copied arguments. Check the selected source before recommending a replacement. Put executable callers ahead of historical Markdown in the matches already found, without reordering reads. Retain skipped paths, the full list, output escaping and all byte, file and path limits. Show the removal command after the path list. Condition it on a full preview and a separate check for callers outside the scan. Keep command hints separate from executable instructions. Never execute target files. Retain every refusal, hash, receipt and write boundary.
3. **Guide**. In `install/UPGRADE.md`, rewrite the workflow in the order an agent acts. Remove repeated advice and put each exception beside the action it changes. Give the version table its referenced Start here heading. Cover the released 0.11.0 route, intermediate commit guidance, both verification launchers and the three content modes of the former tools. Check retained edits before staging. Distinguish plain status checks from graph runs. Move project rules before the upgrade commit but follow the common retirement procedure afterwards. Use a full preview before retirement. Search preserved code outside filled slots and untracked automation separately. Cover tests, scripts, hooks, slots, skipped files, moved settings, stale onboarding offers and old graph commands. Check graph startup and guard match counts, including roots. Explain conversion in linked worktrees, backups and unnamed skips. Remove the blank line before the last conditional ends in `templates/core/dev/agent_collaboration.md`. Keep all instructions and conditional markers.
4. **Verify and record**. Update both sides of the protected source-program check in `tests/security/test_git_read_routes.py` and the matching expectation in `tests/test_drift_surfacing.py`. Keep the positive and negative controls, existing Guards and all test cases. Adjust public Promises with the behavior. Extend the related Unreleased entry in `CHANGELOG.md` and cross off the work in `dev/PLANNING.md` at closeout.

## Scope check

All four trial findings and graph migration guidance. No change to doctrine, graph selection, onboarding choices, stored evidence, installer permissions or sibling projects. No new refusal. This is a protected installer change with a single plan-stage Security Review.

## Shown working

On Mac with Cairn Python 3.13.13 I upgraded two disposable projects from tags v0.10.1 and v0.11.0 with installer commit `8669bc3c6` and the collaboration template committed in `952672167`. The first exercised a layout receipt and intermediate commit. Integrity matched 254 and 250 files respectively. Both reports distinguished the runner modes and surfaced old Onboarding offers. The second preview put a Python caller ahead of 24 Markdown references. Its full list kept all 24. An old call outside a retained tool's slots still required manual search.

The second apply preserved a modified graph store module. Integrity passed, a repeat preview flagged the file alongside the matching revision, and conversion failed on the expected missing import. Using the reviewed release code and finalizing just that path restored conversion and current coverage. Both full and starter collaboration guides ended cleanly. The earlier isolated [guard probe](../../release/evidence/v0.12.0-upgrade-trials-2026-12-15.md) covers the missing root. Prose gates passed.

I ran `python -B dev/tools/test_graph.py select 5338d25c2 952672167` and the matching coverage comparison. The selector listed 39 development files. I repeated selection and coverage for the review edits through `93b86f60b`. Both comparisons completed. The last coverage report had 540 uncovered and 28 unresolved-guard advisories, with no missing promises or incomplete comparisons. I chose the six files directly checking the changes and ran `python -B dev/tools/test_graph.py run -n 2 --files tests/security/test_git_read_routes.py tests/test_drift_surfacing.py tests/test_installer_advisory_checks.py tests/test_installer_state_checks.py tests/test_security_capability_install.py tests/unit/test_upgrade_components.py`. The first run passed but withheld all six results when I committed the review edits during the run. On Mac with Cairn Python 3.13.13 the rerun at `93b86f60b` recorded all six green, 371 cases passed in 327 seconds. The runner reported 86 stale files outside this check.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-15 UTC was 67.3% (3,603 of 5,352 recorded replies assigned to a plan or proposal). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

Agent turnaround sums the observed dispatches and shows their count. Timing uses the requested model. Meter usage comes from separate observations.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| verify | gpt-6.3-astra | frontier | 60 | 5166346.8 | none | unknown | none |
| revision | gpt-6.3-astra | frontier | 21 | 2178581.2 | 360.1 s | unknown | 6 |
| code-review | gpt-6.3-astra | frontier | 66 | 5719189.2 | 406.1 s | unknown | none |
| guide | gpt-6.3-astra | frontier | 23 | 1753112.4 | none | unknown | none |
| Report and callers | gpt-6.3-astra | frontier | 18 | 1127907.6 | none | unknown | none |
| implementation | gpt-6.3-astra | frontier | 10 | 451124 | none | unknown | none |
| report | gpt-6.3-astra | frontier | 22 | 1411372.4 | none | unknown | none |
| plan | gpt-6.3-astra | frontier | 43 | 2941265.2 | none | unknown | none |
| plan-security-review | gpt-6.3-astra | frontier | 18 | 970993.2 | none | unknown | none |
| plan-review | gpt-6.3-astra | frontier | 14 | 663239.2 | none | unknown | none |
| report | GPT-6 | medium | unknown | unknown | unknown | 117.248 s (1 run) | unknown |
| callers | GPT-6 | medium | unknown | unknown | unknown | 198.45 s (1 run) | unknown |
| guide | GPT-6 | medium | unknown | unknown | unknown | 311.368 s (1 run) | unknown |
| code-review | GPT-6 | medium | unknown | unknown | unknown | 230.136 s (1 run) | unknown |
| dev&#47;proposals&#47;2026-12-15-codex-upgrade-guidance.md&#58; revision | gpt-6.3-astra | frontier | 13 | 933976 | none | unknown | none |

Commits: 13 before the archive commit (changed the plan or name it).

## Review outcomes

1. Usual, taken. Show the removal command after the caller report and put the full list and manual checks first. Keep the printed example in the guide.
2. Usual, taken. Explain what the one-way Git count measures. A count of zero alone does not prove equality.
3. Security, taken. Keep the tool path as the first word in both mappings so the existing security retirement checks still apply.
4. Security, taken. Explain the distinct modes of both old programs without interpreting or echoing project commands. Check the dispatcher and audit forms together.

5. Code, taken. Keep the old rules file until the upgrade commit and direct agents to the full retirement checks in both the guide and command output.
6. Code, taken. Distinguish a recorded local tool from an unrecorded edit. Verify the previous installation and record only understood edits before staging.
7. Code, taken. Preserve read-only status and plain certify calls, retain run options once and identify the release check separately.

## Implementation closeout -- Codex -- 2026-12-15

The installer now distinguishes recorded revisions from working tools, prioritizes callers and distinguishes scan modes and graph verbs. The guide puts recovery and verification before retirement. I checked the three code review fixes on a disposable 0.11.0 installation with a committed but unrecorded edit. Verification caught the mismatch. Recording only the reviewed tool restored the original installation’s integrity. After upgrade all 250 checked files matched, the old rules file and the local tool remained intact, and the report kept graph status read-only.

The three sibling trials were discarded at the Maintainer’s request. A separate agent will upgrade the projects. I did not run adopter suites, release-only tests, Linux or Windows checks, or check remote links.
