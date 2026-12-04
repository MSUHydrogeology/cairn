# Match complete rule references in the Consumer checker

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light has no plan)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

Stop the Consumer checker from treating a wrapped one-word rule fragment as a reference when the same word appears in unrelated source.

## Context

The v0.9.1 Consumer record says the checker flagged `binary`, a one-word continuation of a removed rule line, because surviving source used the word in an unrelated context. The independent reviewer set the match aside. In `dev/tools/consumer.py`, the checker records removed nonblank lines, derives names from them and checks quoted text against those names. A one-word fragment can enter that name set, even without evidence that it labels a rule. [Consumer closeout](../../release/consumer.md)

## Proposal

Separate the record of every removed line from the evidence used to recognize a surviving reference. Continue to require a removal record for each line. Keep exact rule path, line and anchor references. Use a complete rule heading, line, or phrase for text matches in an explicit reference context. A short heading can still be cited by its path and anchor or line. A bare one-word continuation does not establish a named rule, even when that word appears in inline code. Match a complete phrase at word boundaries. The existing independent review continues to examine indirect references.

Keep the change in the existing matcher and case table. Do not add a parser, allowlist, dismissal switch, or rule about what the Consumer may remove.

## Rationale

The checker should stop on evidence of a real reference. Unrelated vocabulary costs the reviewer time and can train them to dismiss warnings.

## Alternatives considered

Ignore the exact word `binary` in this tree. That would need a new exception for the next fragment. Require path-and-anchor references for everything. That would miss the complete named references the checker already recognizes.

## Documentation / doctrine surface

Change the local `dev/tools/consumer.py` checker and `tests/test_consumer.py`. Describe the matching rule in the existing checker or module explanation if the user-facing description needs it. Keep the safeguards, removal records and independent closeout checks.

## Evidence / verification plan

Extend the existing `consumer.py check` fixture in `tests/test_consumer.py`. Remove and record a one-word continuation beside an unrelated quoted use. The check should pass. In the same focused public command check, verify that a live link to a removed short heading and a complete named rule reference still stop. The unrecorded-removal case must still stop.

## Signals the change is wrong

An unrelated word still blocks closeout, an actual surviving rule reference slips through, or an omitted removal record passes.

## Scope delta

**Scope delta**: preserved.

## Review -- Codex (Reviewer) -- 2026-12-03

**Tier**: usual

**Verdict: REVISE.** The intended distinction needs an observable boundary before implementation.

1. **Define a complete phrase and an explicit reference context.** The proposal does not say how to distinguish a complete phrase from part of a wrapped rule, or which surrounding words establish a reference. The current matcher accepts an exact inline-code name without a reference marker (`dev/tools/consumer.py`, `_rule_reference`), so requiring a marker changes which surviving references stop closeout. For example, the proposal does not say whether `Use the Retired guard.` or ``Use `Retired guard`.`` is an explicit reference. State the intended treatment with positive and negative examples, including quoted and unquoted references and a multiword continuation, and require public-command checks for those boundaries. That closes the ambiguity without prescribing a parser.

I read the proposal and checker at commit `d83bdda1f`, the existing `tests/test_consumer.py` case table, and the Consumer closeout and safeguards. I did not run the checker or tests. I cannot tell from the proposal whether its phrase rule preserves every intended named reference. The light tier is appropriate for the proposed local checker change; the independent closeout review remains required.

## Response -- Codex (Strategy) -- 2026-12-03

Accepted the finding. Keep exact path, line and anchor matches. For a text-only match, use the full normalized text of a removed multiword heading or a complete standalone rule line. Exclude a continuation of an enclosing paragraph or list item, even if it has several words. Leave uncertain source lines out of text-only matching. Keep matching the full name inside backticks, and match unquoted text at word boundaries in the checker's existing guard or safeguard context.

If the removed heading was “Retired guard,” both ``Use the `Retired guard`.`` and “The safeguard here is Retired guard.” still stop the check. A link to a removed one-word heading still stops. A quoted “binary” or “release binary” from a wrapped fragment gives no text-only hit. Add these cases to the current public-command fixture alongside the missing-record control. Independent review still checks live indirect references.

## Decision -- Maintainer -- 2026-12-03

**Tier**: light

**ACCEPTED.** Maintainer, in chat responding to the seven-proposal decision list:

> I accept these proposals as well.

Scribed by Codex.
