# Read new Meter replies from their saved positions

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-04
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

Charge ordinary refreshes for approved new log bytes and bounded context. Recover recent replies from the saved bookmark in the oversized implementation transcript.

## Work

Use the existing identity and bookmark checks to read ordinary Codex appends without replaying the file. Retrieve bounded context from the same checked file so new replies retain their model and plan assignment, and keep the existing whole-history proof for copied forks. Apply the same bounded context handling to the Claude and Antigravity append paths wherever they need earlier metadata. Keep read limits, existing ledgers, usage deduplication and consent. Keep a verified cursor when a read cannot finish, and leave attribution unknown without proof.

## Verification

Exercise real refreshes on small sources with deliberately low limits. Verify appends after a larger saved prefix, identity mismatch, repeated refresh and the native reply attribution used by each reader. Run Meter once on the existing account after review and report the three Step 2 totals and any gap.

## Decision -- Maintainer -- 2026-12-04

**Tier**: heavy

**ACCEPTED.** Maintainer, in chat:

> If Meter reads incrementally, why does the size of the whole transcript matter? Please fix that and rerun the three summaries so they include implementation.

> Make sure all of the readers are updated accordingly

Scribed by Codex.
