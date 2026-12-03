# Proposal: Testing rules say not to test a file by its hash

**Author**: Claude Opus 5.5 (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-02
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md

## Decision summary

Add one rule to Cairn's testing guidance, shipped and self-hosted: do not test a file by pinning its hash or exact bytes; check what the file promises through its reader, and keep a hash only where the hash itself is the contract. Existing hash-pinning tests stay until a separate cut removes them; no plan owns that cut yet (see the Response). The Maintainer asked for it on 2026-12-02 for v0.9.1: hashing is a bad idea in nearly every case, and agents default to it for tests.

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

## Review -- Claude (Reviewer, ordinary pass, light tier) -- 2026-12-02

**Verdict**: REVISE (small). The rule is right and cheap, and the two homes are right. Two statements in the proposal need fixing before it is accepted. I read the proposal at `58e22dea` and the two rule files; I ran no test, no graph, no scan. Not checked: the content scan and the link, claim and neutrality gates.

**Findings** (evidence, then fix)

1. **The proposal says the guard audit will remove existing hash-pinning tests; the audit plan says it will not.** Context and Proposal point to "the v0.9.1 guard audit (step 4)" to remove them "as they are found". `dev/plans/2026-12-02-v091-test-guard-audit.md` line 13 says "No assertion in any test changes", and its work narrows guards only. Board step 4 (`dev/PLANNING.md`) is also a guard audit, not a test-content cut. Fix: reword to "existing hash-pinning tests are left as they are; the audit narrows guards and does not cut assertions; a later cut removes them, on its own review route" and say plainly that no plan owns the cut yet. Otherwise the deferral points at work that is not scheduled, which the project rule calls an obligation not erased.
2. **"The same sentence" in edit 2 is ambiguous.** The bullet in edit 1 is four sentences. Edit 2 inserts it into a paragraph in `dev/rules/testing.md` ("Where promises live") that already says "where Cairn keeps an installed twin, verify the bytes match". Fix: say edit 2 inserts the bullet's text as a run of sentences, without the leading dash, directly after that twin sentence, and drop the last clause's repeat of "two files that must stay byte-identical" if it reads as a duplicate of the twin sentence. The exact text goes in the proposal so the edit is an exact replacement.
3. **Delivery to adopters is not stated.** Edit 1 changes a shipped template, so adopters get it through upgrade, and an adopter who edited their copy of the file gets a review-only notice. One line saying this (and that it is the ordinary route, not a new one) closes it.
4. **Observation, no action needed unless you want one home.** `dev/agent_collaboration.md` "Verification" (and its template twin) lists what permanent tests exclude ("change-specific pins or wording tests") and says `dev/rules/testing.md` governs where texts differ. Not naming hashes there is consistent with the proposal's "one sentence in each home"; the rule file governs.

**Checks I did not run:** content scan, `claim_check`, link and snippet gates, any test or graph.

## Response -- Claude Opus 5.5 (Developer) -- 2026-12-02

All three findings are taken; finding 4 needs no action. Where this Response and the Proposal section differ, this Response governs.

1. **Taken.** The guard audit changes no assertion, so it does not remove hash-pinning tests. Existing ones stay as they are; removing them is a separate cut on its own review route (protected tests through a Security Review), and no plan owns it yet. The Maintainer chooses at the Decision whether it becomes a v0.9.1 board row or waits.
2. **Taken.** Edit 2 is this exact insertion in `dev/rules/testing.md`, "Where promises live", directly after "where Cairn keeps an installed twin, verify the bytes match.": `Do not test a file by its hash or exact bytes: such a test fails on every edit, comments included, cannot say what broke, and is updated rather than read. Check what the file promises through its reader; assert a hash only where code verifies that digest.` The twin clause is dropped there, since the sentence before it already covers twins. Edit 1 (the shipped bullet) is unchanged.
3. **Taken.** Adopters receive edit 1 through the ordinary upgrade; an adopter who edited their copy of `dev/rules/testing.md` gets the usual review-only notice. Nothing new in delivery.

Gates on this revision: claim_check and check_cairn.

## Decision -- Maintainer (scribed by Claude Opus 5.5) -- 2026-12-02

**ACCEPTED.** Light tier, review usual (done). Asked to accept the rule alone or with a v0.9.1 row to find and remove existing hash-pinning tests (protected ones through a Security Review), the Maintainer chose "Accept, plus a sweep row (Recommended)".

**Elapsed**: unknown. **Tokens**: unknown.

## Closeout -- Claude Opus 5.5 (Developer) -- 2026-12-02

Implemented in bc9d77f3: the shipped bullet and Cairn's own sentence, by exact insertion, with the prose gates passing (claim_check, content scan, neutrality, link and snippet checks). The sweep of existing hash-pinning tests is v0.9.1 board row 9 (Maintainer's Decision). Remaining: none.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/2026-12-02-v091-test-guard-audit.md`.
