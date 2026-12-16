# Size reads to the file while keeping the byte limit

**Author**: Codex (Implementation)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-15
**Reviews**: none yet
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Use the size of the open file to choose how many bytes to request. Keep every file check and the caller's limit.

## Context

At `4e6538ce6` the graph checks every file against the release commit. Its 256 MiB limit makes Python reserve that much for even a short file. On Windows a 4,615-byte file took 256 MiB of peak Python allocation in a disposable checkout.

## Proposal

In `read_regular_bytes`, after the existing size check, request the observed size plus one byte for a bounded read. The extra byte detects growth. If a file grows, distinguish a limit violation from a changed file as before. Keep unbounded reads, identity checks, and callers unchanged.

## Rationale

The shared reader already measures the open file. Using that measurement avoids a large allocation at every call. The shipped Python copy requires a proposal. The same files and byte counts must be accepted or refused, so the light tier fits.

## Alternatives considered

Leaving it alone costs minutes per checkout on Windows. Lowering the limit could reject valid files. Changing just the graph would duplicate the reader's size checks.

## Documentation / doctrine surface

Update [the reader](../tools/_bounded/files/__init__.py), [its shipped copy](../../templates/skills/_lib/_bounded/files/__init__.py), and the corresponding lock entry. No command, policy, or test selection rule changes.

## Evidence / verification plan

On Windows Python 3.13.17, 24 files took 6.09 seconds through the reader with the graph limit and 0.029 seconds with the individual file sizes as limits. Every digest matched. Repeat with the revised reader and original limit. Probe empty, exact, oversized, changed, and linked files. Compare both copies, verify integrity, and run the graph-selected checks.

## Signals the change is wrong

A changed file returns bytes, an oversized read loses its distinct exception, or a small stable file still needs a buffer the size of the limit.

## Scope delta

Preserved.

## Review -- Codex (GPT-6.3 Astra) -- 2026-12-15

**Tier**: usual

Small files can avoid the large allocation while keeping the release check intact. At `29a776070` I traced the 256 MiB limit from `dev/tools/_git_read/__init__.py` through `dev/tools/_test_graph/core/release.py` line 378. Both reader copies have identical bytes. I did not run tests or reproduce the Windows timings.

**Finding 1.** Distinguish both kinds of growth in the planned probe. In `read_regular_bytes`, suppose the open file measures 2 bytes and the limit is 10 bytes. If it grows to 11 bytes before the read, the proposed request returns only 3 bytes. A length check alone would report a changed file and lose `RegularFileTooLarge`. The existing test in `tests/test_session_contained.py` starts with an oversized file. On seeing the extra byte, check the open descriptor's size again before reporting a generic change. Probe growth from 2 to 11 bytes and from 2 to 3 bytes under that same limit. Require the named exception only in the first case and no returned bytes in either.

**Foundations**

1. **Should this happen as framed?** The observed size already bounds the bytes a stable file can supply.
2. **How does it fit the project?** The shared reader owns the limit and file checks. Preserving those checks and refusal types supports light treatment.
3. **Best alternative.** Reading in fixed chunks also bounds each allocation but adds a loop and assembly cost.
4. **What would show it wrong.** A changed digest, a misclassified refusal, or a peak allocation still tied to the limit on small files.
