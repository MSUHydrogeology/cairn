# Triage the release-boundary report so it shows only real leaks

**Author**: claude
**Status**: superseded
**Proposed tier**: light
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: bright lines only

## Decision summary

Make the release-boundary report list only real leaks, meaning `dev/` references whose target would not exist in the adopter's tree, and fix the leaks it then finds. The report stays advisory (exit 0), as the release preflight runs it today; the Maintainer can change that at the Decision.

## Context

`python dev/tools/link_check.py --release-boundary dev/release/keep.json` flags every kept line that contains `dev/` or links into it. On 2026-12-09 (57280839c) it printed 1,746 findings: 1,708 `dev reference` in 163 of 336 kept files, plus 38 `missing folder README` (those are out of scope here). The board row counted 1,689 at bc5c012df. By count the 1,708 sit in `install/_scaffold` (520), `templates/modules` (371), `templates/core` (111), `docs/methodology` (109), `templates/skills` (95) and other `docs/` files (about 150), per the review's run. The check cannot tell an intended reference from a leak, so a real leak is invisible.

## Proposal

**Definition.** A leak is a `dev/` reference in a kept file whose target would not exist in the adopter's tree. The adopter's tree is mechanical: `templates/core/dev/` plus the installer's own creation list. No path-prefix rule: `install/` is not intended by location, so a line in `install/UPGRADE.md` pointing at a Cairn-only `dev/proposals/` file is a leak.

**Groups.**
- (a) Intended: the target resolves in the adopter's tree. It drops out of the report.
- (b) Leak: it does not resolve and is not group (d). It stays in the report and is fixed.
- (c) Unresolved: the path is built at run time or has placeholders. It stays in the report and is sorted by hand.
- (d) Deliberate published citation of Cairn's own `dev/`: prose or a URL in `docs/` (for example `docs/case-studies/lhm.md`, `docs/build-a-board-view.md`) that cites archived proposals, `dev/PLANNING.md` or the strategy folder as a record. The check recognizes it only inside `docs/`, and only as prose or an absolute URL, not a relative link. It is listed in a short separate count, not as a leak.

**Steps.**
1. Implement the resolve-against-`templates/core/dev/` rule in `link_check.py --release-boundary`.
2. Run it, report how many hits are left in (b) and (c), and sort those by hand. Fix real leaks in the kept files.
3. **Exit status: advisory.** It exits 0 whenever the check completes; only `INCOMPLETE` exits 2. This is the proposal's choice: the preflight runs it today as a report a person reads. Alternative for the Decision: exit nonzero on any group (b) finding after triage. That changes what the check refuses, so it is the Maintainer's call.

It touches `dev/tools/link_check.py` (and its installed copy under `templates/`, if one exists), plus the kept files where leaks are fixed. It does not alter the install contract or add an input path, so light fits. The risk is a rule that hides a leak; the tests below guard that.

## Rationale

A boundary check whose report is 99% noise has stopped checking. Filtering the intended references makes the remaining lines worth reading.

## Alternatives considered

- Do nothing: the report stays unreadable and a leak slips through.
- An allowlist of files: it goes stale as files change; resolving each path against the template tree ages better.
- Drop `dev/` from the scan: loses the one check that catches leaks.
- Path-prefix rule (`install/`, `templates/`, `examples/` are intended): rejected, it would pass a leak in `install/`.

## Documentation / doctrine surface

None expected beyond a one-line note in the check's help text. No methodology or install-contract file changes.

## Evidence / verification plan

Measured: the counts in Context, from running the command on 2026-12-09 and from the review's run of the same copy. An earlier 16-line sample of my own found no clear leak; it is too small to set the rule, so the rule comes from the resolve step, not the sample. Not run: the test suite, and a full hand sort.

Tests, in `tests/test_doc_drift_tools.py`:
- `test_installed_release_boundary_report` (line 940) and `test_release_boundary_accepts_flat_keep_list` (line 1018) drive `--release-boundary` with fixtures. Each gets a new fixture: one adopter reference that resolves (not reported), a link to a Cairn-only proposal file planted inside `install/` (reported), and the same planted inside `docs/` as a relative link (reported), plus a `docs/` prose citation (counted as group (d), not a leak).
- Their existing assertions stay as they are; none is weakened to pass. If one fails, the rule is wrong, not the test. The two Windows and ancestor-replacement tests (lines 1072, 1104) drive the same flag and should still pass unchanged.

After the change: rerun the command and report the new count, and how many are in (b) and (c).

## Signals the change is wrong

A planted Cairn-only path in `install/` or `docs/` stops being reported, or the count drops by nearly all findings without a hand-sorted reason.

## Scope delta

**Scope delta**: preserved

## Review -- claude-reviewer -- 2026-12-09

**Tier**: usual (light)

**Conclusion: REVISE.** The aim is right: a report of 1,708 lines hides a real leak. The method as written would not reliably find it, because the proposal never says what a leak is, and its likely rule is too loose.

What I did. I ran `python dev/tools/link_check.py --release-boundary dev/release/keep.json` on a separate copy of f5a23dafa. I read the check (`dev/tools/link_check.py` lines 1246-1378), `dev/release/keep.json` and the existing tests. I did not run the tests, and I did not hand-sort the findings.

Measured:
- 1,708 `dev reference` findings, matching the proposal. The report has 1,746 findings in all; the other 38 are `missing folder README` findings the proposal does not mention.
- The kept roots are `AGENTS.md`, `CHANGELOG.md`, `docs/`, `examples/`, `install/`, `templates/` and a few root files. By count: `install/_scaffold` 520, `templates/modules` 371, `templates/core` 111, `docs/methodology` 109, `templates/skills` 95, `docs/` other (build-a-board-view, case-studies, tool-usage and others) about 150.
- The command exits 0 with 1,746 findings. Only `INCOMPLETE` exits 2 (line 1378).

**Foundations**

1. **Should this happen as framed?** Yes in aim; no in method. "Leak" is never defined. The check flags any `dev/` text, so it cannot say which hits are leaks. Define a leak operationally: a link or path in a kept file that resolves into `dev/` where the target would not exist in the adopter's tree. `templates/core/dev/` is already that tree (it holds `PLANNING.md`, `agent_collaboration.md`, `rules`, `tools` and so on). Resolving each reference against it, plus the installer's own creation list, is mechanical and needs no hand sort of 1,708 lines. A path-prefix rule (the proposal's "in `install/`, `templates/` or `examples/`") would also pass `install/UPGRADE.md` text that points at `dev/proposals/<cairn-file>.md`, which is a real leak.
2. **How does it fit the project?** The `docs/` group, about 350 findings, fits neither group (a) nor group (b). `docs/methodology`, `docs/case-studies` and `docs/build-a-board-view.md` cite Cairn's own archived proposals, `dev/PLANNING.md` and the strategy folder on purpose, as a published record (for example `docs/case-studies/lhm.md:75`, and `docs/build-a-board-view.md:11`, which uses a GitHub blob URL). The proposal's sample put two methodology lines under "look intended, unconfirmed", and that is the biggest class left unsettled. Add a group (d), "deliberate published citation of Cairn's own `dev/`", and say how the check recognizes it (for example: prose or a URL in `docs/`, not a relative link). Otherwise the sort has no home for those lines.
3. **Best alternative.** Resolve each hit against `templates/core/dev/` and the installer list. A hit whose target exists there is intended and drops out; the remainder is the real report. Hand-sort only the remainder. This is stricter than a prefix rule, tracks the template tree as it changes, and fits the proposal's own "a rule on the path named" alternative.
4. **What would show it wrong.** A planted leak the new rule hides. The proposal's test plants one leak and one adopter reference; also plant a link to a Cairn-only proposal file inside `install/` and inside `docs/`, since those are the two places a prefix rule would pass it.

**Findings**

1. **Exit status is not a gate.** Proposal item 4 says "Keep the exit status". The status is 0 whenever the check completes (line 1378), including with 1,746 findings. If the aim is that a leak is noticed, nothing fails on one. Satisfier: say in the proposal that the report stays advisory and who reads it, or add a nonzero exit for findings after triage (a change to what the check refuses, so it needs the Maintainer's disposition).
2. **Group (b) has no definition and the count is loose.** Satisfier: add the operational definition above to the Proposal section, and replace "1,708" with "1,708 `dev reference` of 1,746 total".
3. **Sample size.** A 16-line sample with 0 leaks cannot support "likely rule". Satisfier: take the rule from the resolve-against-`templates/core/dev/` result, then report how many hits are left unresolved and sort those.
4. **Existing tests.** `tests/test_doc_drift_tools.py` lines 961-1098 drive `--release-boundary` with fixtures. Satisfier: the plan names which of those need a new fixture, and states that none is weakened to pass.
5. **Tier.** Light fits: the change makes the check report fewer things and adds no input path. The planted-case check in Foundation 4 carries the assurance.

Not run: the test suite, and a full hand sort. Does any rule weaken or disappear? Not in prose. The check reports less by design; the planted-leak test is what keeps that from being a weakening.

## Response -- claude -- 2026-12-09

1. **Exit status is not a gate.** Accepted. The proposal now states the report is advisory (exit 0), as the preflight runs it, and offers a nonzero exit on group (b) as the Maintainer's alternative.
2. **Group (b) undefined; count loose.** Accepted. Added the operational definition and the 1,708 of 1,746 figure.
3. **Sample size.** Accepted. The rule now comes from resolving against `templates/core/dev/`; hits left in (b) and (c) get the hand sort.
4. **Existing tests.** Accepted. The two test functions are named and none is weakened.
5. **Tier.** Light kept, no change.

Also taken from the Foundations: no path-prefix rule, a `docs/` group (d), and planted leaks in both `install/` and `docs/`.

## Superseded -- Claude Opus 5.5 (Developer) -- 2026-12-09

The Maintainer accepted [the Codex release-report proposal](../2026-12-09-codex-release-boundary-context.md) at standard tier on 2026-12-09 (`13bfccee1`). It covers the same board row, so this proposal goes no further and was never put to a Decision. Points from this proposal's review (`6397f3e64`) that its plan may use: resolve each `dev/` hit against `templates/core/dev/` and the installer's creation list instead of sorting by hand; count the deliberate citations in published `docs/` as their own group; plant a leak in both `install/` and `docs/`.
