# Triage the release-boundary report so it shows only real leaks

**Author**: claude
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: bright lines only

## Decision summary

Teach the release-boundary check to tell the adopter's own `dev/` from Cairn's, so its report lists only real leaks, and fix the leaks it then finds.

## Context

`python dev/tools/link_check.py --release-boundary dev/release/keep.json` reports every kept line that contains `dev/` or links into it. On 2026-12-09 (57280839c) it reported 1,708 `dev reference` findings in 163 of 336 kept files. The board row counted 1,689 in 163 files at bc5c012df. The check cannot tell a path that names the adopter's `dev/` on purpose from one that points at Cairn's own development tree. Nobody can read 1,708 lines, so a real leak would be invisible.

## Proposal

1. Hand-sort the findings into three groups: (a) the adopter's own `dev/`, an intended name; (b) Cairn's `dev/`, a real leak; (c) unclear.
2. Fix group (b) in the kept files.
3. Change `link_check.py --release-boundary` so group (a) is not a finding. Likely rule: a reference in `install/`, `templates/` or `examples/` that names a path the installer creates in the adopter tree counts as intended. The exact rule comes from the hand sort, not from this proposal.
4. Keep the exit status and the finding format for what remains.

It touches `dev/tools/link_check.py` and a few kept files. It does not alter the install contract, so it is light. It adds no new place where outside input enters the system. The risk is a rule so loose that it hides a leak, so the rule is checked against the sorted sample, with a leak planted in a test.

## Rationale

A boundary check whose report is 99% noise has stopped checking. Filtering the intended references makes the remaining lines worth reading.

## Alternatives considered

- Do nothing: the report stays unreadable and a leak slips through.
- An allowlist of files: it goes stale as files change; a rule on the path named ages better.
- Drop `dev/` from the scan: loses the one check that catches leaks.

## Documentation / doctrine surface

None expected beyond a one-line note in the check's help text. No methodology or install-contract file changes.

## Evidence / verification plan

Measured: the 1,708 and 163 figures above, from running the command on 2026-12-09. Sorted by hand, every 110th finding (16 lines, a sample, not a full audit):

- 11 of 16 were intended adopter references: `install/_scaffold/*.py`, `install/UPGRADE.md`, `templates/**`, and one fidelity manifest.
- 2 were in methodology docs (`docs/methodology/roles.md:65`, `CHANGELOG.md:115`). Adopters do receive a `dev/` tree and the names match it, so they look intended, but unconfirmed.
- 1 was `examples/scientific-minimal/README.md:47`, linking the example's own archived plan, which exists inside the example, so intended.
- 0 clear leaks in the sample. The sample is too small to say there are none; the full sort is part of the work.

Not run: any other checks. After the change: rerun the command and report the new count; add a test with one planted leak and one adopter reference.

## Signals the change is wrong

A known Cairn-only path (for example a `dev/proposals/` link in a kept file) stops being reported, or the count drops by nearly all findings without a hand-sorted reason.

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
