# Proposal: Testing rules say not to test a file by its hash

**Author**: Claude Opus 5.5 (Developer)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-02
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md

## Decision summary

Add one rule to Cairn's testing guidance, shipped and self-hosted: do not test a file by pinning its hash or exact bytes; check what the file promises through its reader, and keep a hash only where the hash itself is the contract. The Maintainer asked for it on 2026-12-02 for v0.9.1: hashing is a bad idea in nearly every case, and agents default to it for tests.

## Context

The shipped testing rule (`templates/core/dev/rules/testing.md`, "What to keep") already deletes "change-specific pins" and "wording pins", but it never names hashing, and agents writing tests reach for `sha256(file) == ...` or a whole-file byte comparison as the quickest assertion. Such a test fails on every edit, comments included; its failure says the file changed, not what broke; and the usual repair is to paste the new digest, so the test is updated without being read. Cairn's own graph keys are hashes, but they decide what reruns; they are not assertions.

Cairn has legitimate hashes: digests that shipped code verifies (the lockfile, the `git_read.py` digest its callers embed), and byte-identical twins between `dev/tools/` and `templates/`. The rule keeps those.

## Proposal

1. In `templates/core/dev/rules/testing.md`, "What to keep", insert one bullet after "Prefer properties to snapshots":

   > - Do not test a file by its hash or exact bytes. Such a test fails on every edit, comments included, cannot say what broke, and is updated rather than read. Check what the file promises through its reader instead. Assert a hash only where the hash is itself the contract: a digest that code verifies, or two files that must stay byte-identical.

2. In Cairn's own `dev/rules/testing.md`, "Where promises live", insert the same sentence after the sentence about installed twins, so Cairn's developers read it too.

Both edits are exact insertions; no existing rule text changes. Existing hash-pinning tests are not swept here: the v0.9.1 guard audit (step 4) and later cuts remove them as they are found, under their own review routes (protected tests through a Security Review).

## Rationale

The rule names a habit the existing "change-specific pins" wording does not catch, at the point where an agent writes a test. One sentence in each home costs little to keep.

## Alternatives considered

- **A check that refuses hash assertions in tests.** Rejected: hashes have legitimate uses, and a check would invite exceptions; the rule is enough.
- **Sweep existing hash tests now.** Deferred to the guard audit, which already reads every test.

## Documentation / doctrine surface

Shipped template prose (`templates/core/dev/rules/testing.md`) and Cairn's rule file. Prose-only template changes are not a high-risk surface (`dev/rules/protected-surfaces.md`). A CHANGELOG Unreleased line.

## Evidence / verification plan

Prose gates only: claim, link, snippet and neutrality checks, and the content scan on both files. No tests run.

## Signals the change is wrong

Agents stop checking byte-identical twins or verified digests because they read the rule as a ban on all hashes.

## Scope delta

None.
