# Match complete rule references in the Consumer checker

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light has no plan)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

Stop the Consumer checker from treating a wrapped one-word rule fragment as a reference when the same word appears in unrelated source.

## Context

The v0.9.1 Consumer record says the checker flagged `binary`, a one-word continuation of a removed rule line, because surviving source used the word in an unrelated context. The independent reviewer set the match aside. In `dev/tools/consumer.py`, the checker records removed nonblank lines, derives names from them and checks quoted text against those names. A one-word fragment can enter that name set, even without evidence that it labels a rule. [Consumer closeout](../release/consumer.md)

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
