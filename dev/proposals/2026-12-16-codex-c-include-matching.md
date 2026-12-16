# Read C and C++ includes without retrying comment boundaries

**Author**: Codex
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-16
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md)

## Decision summary

Let the shared C and C++ reader match the comments before a header in one pass. Keep each header path, quote flag, source offset, and unresolved result unchanged.

## Context

GitHub reported the same inefficient regular expression in [the installer copy](https://github.com/MSUHydrogeology/cairn/security/code-scanning/12) and [Cairn’s copy](https://github.com/MSUHydrogeology/cairn/security/code-scanning/13) at v0.12.0. I traced both languages to `include_links` in `dev/tools/_source_analysis/languages/c.py`. If no literal header follows several comments, the matcher can try many ways to divide them.

## Proposal

Change the outer repetition in `_HEADER_NAME` from `*` to `?`. The reader already joins continued lines. From the first `/*`, the inner match looks for the first `*/` after which whitespace and a literal header can match. For `#include /* a */ /* b */ "grid.h"`, that is the second closing marker. A plain literal needs no prefix. A macro still leaves the link unresolved.

## Rationale

Every run of comments the old pattern accepts can be read as one span from the first opening marker through the last closing marker it used. The old pattern already allowed that single span. Removing the repeated group removes the alternative divisions. The shipped Python file needs a proposal. Its inputs, outputs, and callers stay the same, so I propose light tier.

## Alternatives considered

Leaving the repetition keeps the excess work. A separate comment parser would duplicate part of the scanner and could change which unusual directives the reader accepts.

## Documentation / doctrine surface

Update the reader, its twin in `templates/modules/default-on/_source_analysis/languages/c.py`, the matching entry in `dev/.cairn/cairn-lock.yml`, and the Unreleased changelog. This record holds the reasoning. No rule, user instruction, or test selection policy changes.

## Evidence / verification plan

Check ordinary, commented, continued, and unresolved includes through both language readers with a disposable probe. Compare their links with the published reader and explicit expected results. Check the two copies, installer integrity, `python dev/tools/quality_check.py` on the template, and the graph’s coverage and selection for the committed change. Use the graph for permanent tests.

## Signals the change is wrong

A changed link, a lost unresolved result, or another way to retry the same comment divisions would invalidate this fix.

## Scope delta

Preserved.

## Review -- Sol -- 2026-12-16

**Tier**: usual

1. **Should this happen as framed?** Removing the repeated group addresses the reported work while preserving the existing grammar. Any successful prefix of several comment groups also fits one span, since the old pattern already let that span extend past earlier closing markers.
2. **How does it fit the project?** The C++ registration in `languages/cpp.py` delegates to `c_reader.include_links`. I compared both installed reader sources byte for byte and traced their lock entry. The proposal changes the matching cost and refreshes the existing digest without changing the Python template's accepted inputs or the lock schema.
3. **Best alternative.** A separate parser could enforce comment boundaries, but would need a compatibility decision for directives the current matcher reads more loosely.
4. **What would show it wrong.** A changed path, quote flag, offset, or unresolved result through either registration would falsify the compatibility claim. I read the two registrations and matcher. I ran no permanent tests for this proposal review.

**Finding.** The Decision summary's “in one pass” overstates what changes. The lazy span in `languages/c.py` still considers candidate closing markers and checks whether a header follows. Replace that phrase with “without retrying how the comments are grouped.”
