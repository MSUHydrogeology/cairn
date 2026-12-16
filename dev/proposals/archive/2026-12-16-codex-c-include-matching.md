# Read C and C++ includes without retrying comment boundaries

**Author**: Codex
**Status**: accepted
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-16
**Reviews**: proposal usual 6e15fb56f (Sol, 2026-12-16)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md)

## Decision summary

Let the shared C and C++ reader read the comments before a header without retrying how the comments are grouped. Keep each header path, quote flag, source offset, and unresolved result unchanged.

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

## Review outcomes

1. Taken. The Decision summary distinguishes retrying comment groups from looking for a closing marker followed by a header. The reader still checks candidate closing markers.

## Decision -- Maintainer -- 2026-12-16

**Tier**: light

**ACCEPTED.** The Maintainer's words, verbatim:

> Yes, let's fix it in `master`

The Maintainer directed this fix on the C and C++ reader after seeing the three findings. The default light tier applies because matching preserves what the reader accepts. This does not authorize publishing a change or dismissing alerts.

## Implementation verification -- Codex -- 2026-12-16

I checked commit `8f42825c7` against the published v0.12.0 installer ZIP on macOS with Cairn Python 3.13.13. For nine directives in each language, the registered readers gave the expected offsets, paths, quote flags, and unresolved links. The source summaries matched the ZIP. In both versions the earlier scanner treats two touching block comments as a line comment at their boundary. I recorded [that separate issue](../../upstream/2026-12-16-c-adjacent-comments.md).

The two reader copies matched. Template quality, installer integrity, Bandit, and the graph comparison passed. The selector chose `tests/test_security_lint.py` and `tests/unit/test_install_components.py`. The Mac graph recorded both green with 79 passing cases and reused 134 files. The disposable probe checked include behavior directly. I did not run release-only files, other hosts, or GitHub CodeQL.
