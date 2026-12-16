# Size reads to the file while keeping the byte limit

**Author**: Codex (Implementation)
**Status**: accepted
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-15
**Reviews**: proposal usual 624db86a4 (Codex, 2026-12-15)
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Decision summary

Use the size of the open file to choose how many bytes to request. Keep every file check and the caller's limit.

## Context

At `4e6538ce6` the graph checks every file against the release commit. Its 256 MiB limit makes Python reserve that much for even a short file. On Windows a 4,615-byte file took 256 MiB of peak Python allocation in a disposable checkout.

## Proposal

In `read_regular_bytes`, after the existing size check, request the observed size plus one byte for a bounded read. If the extra byte appears, check the size of the open file again. Reject growth past the limit as oversized and growth within it as a changed file. Keep unbounded reads, identity checks, and callers unchanged.

## Rationale

The shared reader already measures the open file. Using that measurement avoids a large allocation at every call. The shipped Python copy requires a proposal. The same files and byte counts must be accepted or refused, so the light tier fits.

## Alternatives considered

Leaving it alone costs minutes per checkout on Windows. Lowering the limit could reject valid files. Changing just the graph would duplicate the reader's size checks.

## Documentation / doctrine surface

Update [the reader](../../tools/_bounded/files/__init__.py), [its shipped copy](../../../templates/skills/_lib/_bounded/files/__init__.py), and the corresponding lock entry. No command, policy, or test selection rule changes.

## Evidence / verification plan

On Windows Python 3.13.17, 24 files took 6.09 seconds through the reader with the graph limit and 0.029 seconds with the individual file sizes as limits. Every digest matched. Repeat with the revised reader and original limit. Probe empty, exact, oversized, changed, and linked files. Compare both copies, verify integrity, and run the graph-selected checks.

## Signals the change is wrong

A changed file returns bytes, an oversized read loses its distinct exception, or a small stable file still needs a buffer the size of the limit.

## Scope delta

Preserved.

## Review outcomes

1. Taken. The proposal distinguishes both kinds of growth. Probe a two-byte file that grows to three bytes or eleven bytes under a ten-byte limit. Only the latter should raise `RegularFileTooLarge`.

## Decision -- Maintainer -- 2026-12-15

**Tier**: light

**ACCEPTED.** The Maintainer directed the shared reader change after the Windows comparison.

> Please do so that Windows can take a short period of time to test

## Implementation verification -- Codex -- 2026-12-15

At `2852df7f7` the original 24-file Windows sample took 0.040 seconds under the unchanged limit, down from 6.09 seconds at `4e6538ce6`. Both runs hashed 410,257 bytes with Python 3.13.17. Peak Python allocation for a 4,615-byte file fell from 256 MiB to about 16 KiB. A separate checkout check verified 1,877 files in 30.3 seconds and repeated in 1.8 seconds.

Disposable probes on Mac Python 3.13.13 and Windows Python 3.13.17 checked empty, exact, oversized, missing, shrinking, and growing files. Only growth past the limit raised `RegularFileTooLarge`. Mac also refused a linked file. The two copies matched and installer integrity verified 239 records. I corrected the timing script after it first tried the removed probe folder for checkout verification.

The selector named five development files. I left their graph refresh for the approved module move and the cut so the same files run against their final definitions. I ran no permanent test for this measurement.
