# Plan: Retire interactive work-intent commit confirmation

**Source proposal**: dev/proposals/archive/2026-12-07-codex-retire-work-intent-confirm.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-07
**Rules that apply**: [protected surfaces](../../rules/protected-surfaces.md), [testing](../../rules/testing.md) and [working agreements](../../rules/working-agreements.md).

## Build summary

Remove the interactive confirmation prompt and keep warning and opt-in blocking for work-intent commit checks.

## What exists

The self-hosted and installed conflict engines share the same config reader, staged-path overlap decision and block message. The confirmation branch alone opens a terminal. The existing override can proceed with a specific commit after the warning. The [incident retirement](2026-12-07-retire-incident-tracking.md) recorded the already-failing terminal opener and the headless refusal.

## The work

In both engine copies, remove the prompt, its terminal opener and private test exports. Keep the existing `warn` and `block` values. Map the exact old `confirm` value to `block` in the existing reader, through both configuration paths. This preserves the old default refusal of a fresh overlap without a terminal and lets a project choose `warn` explicitly. Keep the fallback for unknown or unreadable values and the existing commit-specific override. Preserve the known-different-session and freshness conditions, staging checks, warnings and hook install behavior. Remove references to the prompt in both CLI and facade copies.

Update both work-intent module guides, [Cairn's governing guide](../../agent_collaboration.md#coordination) and the [published coordination method](../../../docs/methodology/coordination.md). Preserve consent for attributing another author's uncommitted changes. Close the v0.10.1 planning row and add an Unreleased entry at archive.

## Scope check

The [decision](../../proposals/archive/2026-12-07-codex-retire-work-intent-confirm.md) authorizes retiring interactive confirmation and the testing associated with it. This plan uses the old blocking outcome for an existing confirmation setting. It makes no new setting, command or migration tool.

## Shown working

- Search live code, tests, rules and shipped files for the removed prompt, private helpers and supported mode list. Test the search against the previous code. Both reviewers found no prompt-only standing test to remove. Keep all existing protected roster entries.
- Retain [the existing work-intent hook tests](../../../tests/test_intents.py) for unclaimed paths, own claims, folder claims and release. Exercise a fresh overlap from another session at the Git commit boundary under warning and blocking. Verify that the existing override lets the commit succeed and still reports the overlapping path. Use a disposable repository to check both configuration locations with the old confirmation setting, the warning fallback for an unrelated unknown value, and a stale claim.
- Check the shipped and self-hosted twins and run the focused graph file under the Cairn interpreter. Use the scoped claim, link, snippet and neutrality checks for changed prose. Record the committed coverage comparison. Release certification retains its normal schedule.

## Plan costs

The worktree had no Meter binding at archive. Backfilled from this repository's verified main-checkout Meter evidence through archive commit `89a1d23b8`. Meter reported partial coverage. Test time and agent turnaround are unknown.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| planning | gpt-6.2-sol | high | 26 | 689041.6 | unknown | unknown |
| internal-plan-review | gpt-6.2-sol | high | 12 | 124451.6 | unknown | unknown |
| Internal Security Review | gpt-6.2-astra | frontier | 6 | 209606.4 | unknown | unknown |
| plan-disposition | gpt-6.2-sol | high | 21 | 564516.8 | unknown | unknown |
| implementation | gpt-6.2-sol | high | 11 | 179410 | unknown | unknown |
| implementation-handoff | gpt-6.2-sol | high | 15 | 407125.6 | unknown | unknown |
| code-review | gpt-6.2-sol | high | 6 | 55318.4 | unknown | unknown |
| closeout | gpt-6.2-sol | high | 4 | 112216.8 | unknown | unknown |
| archive | gpt-6.2-sol | high | 6 | 168415.2 | unknown | unknown |

Commits: 8 before the archive commit (changed the plan or name it).

## Plan review -- Codex (GPT-6.2 Sol, medium) -- 2026-12-07

The plan can deliver the accepted retirement in two engine files and their callers. Clarify the documentation and the Git commit checks before implementation.

1. **What already exists?** Both copies of `_intent/conflict.py` share the same configuration reader and the same refusal and override path. I compared the committed copies and found them identical.
2. **Is the arc complete?** Include `dev/agent_collaboration.md` and `docs/methodology/coordination.md` explicitly. Both list the old mode. Document the compatibility mapping in both work-intent guides and preserve their separate authorship consent rule.
3. **Is there a simpler set of changes?** Map the exact old value in the existing reader and use the existing block path. The canonical and legacy locations already feed that reader.

**Finding.** `tests/test_intents.py` checks a two-session overlap when recording claims. Its Git commit checks cover unclaimed files, own claims, folder claims and release after commit. Clarify that the fresh overlap in warn and block modes, the explicit override, the old value from each config location, and the stale claim need focused Git commit evidence. Reuse the existing fixture and retain the standing tests. I found no prompt helper references in the committed tests, so record that there were no prompt-only tests to remove if the implementation inventory agrees.

**Coverage.** I read the plan, Decision, engine, CLI, facade, guides and tests at `f4723e226`. I checked the retirement search against the existing prompt literal and `/dev/tty`, and searched separately for the old mode in the governing prose. I did not run behavior tests.

## Plan review -- Codex (GPT-6.2 Astra, high) -- 2026-12-07

**Obligation**: Internal Security Review

I found no security blocker. Removing the terminal prompt leaves one existing refusal path for projects that previously selected confirmation.

1. **What already exists?** In `dev/tools/_intent/conflict.py`, both configuration locations feed the same reader. Mapping the exact old string there preserves canonical-file precedence and the warning fallback for other unknown values.
2. **Is the arc complete?** The hook reports other-session overlaps before checking the override. For the planned override case, verify that Git commits and still reports the overlapping path. The same fresh claim without the override provides the refusal case. The existing hook installation safeguards continue to apply.
3. **Is there a simpler set of changes?** Reuse the existing block decision in both engine copies. Its checks already exclude stale claims, own claims and committers without a session token from refusal.

**Coverage.** At `f4723e226` I traced the configuration, warning, override and refusal paths. I checked the prompt search against the terminal opener, read `tests/test_intents.py` and checked the protected roster and `install/SAFETY.md`. I found no standing prompt-only test to retire. I ran no behavior tests. The planned Git commit checks supply the implementation evidence.

## Response to plan reviews -- Codex (Implementation) -- 2026-12-07

Accepted both reviews. The plan names the two live coordination documents and identifies the Git commit checks that need new evidence. The override check includes the overlapping-path warning. No tests dedicated to the prompt were found.

## Implementation evidence

Implementation commit `7040b0120` removed the terminal prompt and its two
private helpers and kept the existing refusal and override. The committed
coverage comparison completed. All five shipped and self-hosted pairs match.
The retirement search found the old prompt at the previous revision and no
live copy after the change. The published and installed guidance describes
the compatibility behavior. The scoped prose checks passed. The content scan
found no flags across 197 audited text files.

Six disposable Git probes under Cairn Python 3.13.13 confirmed that the
exact old setting blocks under both configuration paths. Explicit warning
mode, an unrecognized value, malformed JSON and a stale claim all warned
and allowed the commits.

In a disposable macOS repository with a real controlling terminal, the
old setting immediately refused the commit with the existing block
message. The overlap warning named the staged file. The one-commit override
let Git commit and still showed that warning. The prompt did not appear.

The scoped graph command ran `tests/test_intents.py` on macOS using Cairn
Python 3.13.13. All 16 tests passed in 16.95 seconds, including fresh
overlap in warning and block modes, the override and the committer's own claim.

## Code review -- Codex (GPT-6.2 Sol, medium) -- 2026-12-07

I found no blocker in `7040b0120`. The removal leaves fresh claims subject to
the existing warning and refusal rules. The old setting now refuses an overlap
even when a terminal is available. A committer can still use the explicit override.

1. **What already exists?** Both configuration locations feed the same reader.
   It maps the exact old value to `block` and uses the existing refusal. I traced
   the warning before the override, the claim age check and the session token check.
2. **Is the arc complete?** I checked all five shipped and self-hosted file pairs
   at the implementation commit. Both facades, both private export lists and
   the live guides reflect the removal. The authorship consent rule is intact.
   The standing tests retain their guards and exercise the real Git commit path.
3. **Is there a simpler set of changes?** The existing configuration reader and
   refusal path cover both settings locations. The change needs no migration
   command or separate decision path.

**Coverage.** I read the committed diff and implementation evidence at
`91e62170f`. I checked the retirement search and a separate search for
terminal-prompt language against the earlier code. I checked that the reported
Git probes cover both legacy settings and the warning fallback. The reported
macOS terminal check confirms the override both commits and identifies the
overlapping file. The scoped graph recorded 16 passing cases on Cairn Python
3.13.13. I ran no behavior tests. Native Windows behavior remains unmeasured in
this review and is covered by the routine release schedule.

## Implementation closeout -- Codex (Implementation) -- 2026-12-07

Independent code review `7cb67b060` cleared implementation `7040b0120`.
The scoped graph run, disposable Git and terminal checks, and prose gates
passed. The old setting uses the existing block path. Verification ran on
macOS. The standing release schedule covers the other hosts.
