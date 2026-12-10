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
