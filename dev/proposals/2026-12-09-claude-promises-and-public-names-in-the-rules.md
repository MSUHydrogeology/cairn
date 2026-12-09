# Promise blocks and public names, in the rules agents read

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/conventions.md`

## Decision summary

Put two standing Maintainer orders into the rules, so briefs stop carrying them: every function carries a `Promises:` block, and a function another module calls is public. Three sentences change in three rule files and one shipped twin pair. The private-helper wording in "How tightly to promise" is adjusted so a private function gets a promise block but still no refusal promise for values only the project's own code passes.

## Context

The Maintainer's orders, verbatim:

> "Could you please revisit the code you've written to make sure you are writing promise blocks?"

> "Also, if a private function is called elsewhere it really should be made public--and it should get promises in any case"

> "Well, that standing memory sounds like it belongs in the briefing rules"

Direction on placement, verbatim: "The private function called elsewhere isn't a testing rule, it's a coding guideline, and belongs there."

`dev/agent_collaboration.md` > "The review loop": "If agents need more every time, fix the rules, not the brief."

Read today: `dev/rules/testing.md` > "Where promises live" says a callable's inputs, outcome and promised refusals go in a `Promises:` list, but not that every function has one. `dev/rules/conventions.md` > "Code style" says to record public behavior in a `Promises:` list, and says nothing about private names called from elsewhere. The plan template's "Code review" section has no questions.

**The conflict.** "How tightly to promise" says internal checks on values only the project's own code passes, "such as a private helper's argument", stay "without a `Promises:` line or a permanent test". The Maintainer says private functions "should get promises in any case". They differ on what a promise covers. The outward rule is about refusals: whether a bad argument is rejected. The Maintainer's order is about each function stating what it takes and gives. Both hold if a private function gets a block of inputs and outcome, and the refusal rule stays as it is.

## Proposal

1. `dev/rules/testing.md` > "Where promises live", and its twin `templates/core/dev/rules/testing.md`. After the sentence that names a callable's `Promises:` list, add: "Every function, private ones included, carries a `Promises:` block of its inputs and outcome."
2. Same two files, "How tightly to promise". Change "Keep those internal checks in the code without a `Promises:` line or a permanent test" to "Keep those internal checks in the code without a refusal line in the `Promises:` block or a permanent test". This keeps the outward level and the refusal-test exemptions as they are: the block is required, the refusal promise is not.
3. `dev/rules/conventions.md` > "Code style", one bullet: "A function another module calls is public: give it no leading underscore." Combined with sentence 1, it also gets a promise block. `conventions.md` has no shipped twin, so nothing else changes.
4. `dev/plans/_template.md` > "Code review", and its twin `templates/core/dev/plans/_template.md`. After "One review of the code, in the same form.", add: "Does every new or changed function carry a `Promises:` block, and is any function another module calls still named private?" Each twin pair changes in the same commit.

The reviewer asks sentence 4's question and the implementer reads sentences 1 to 3, so neither needs the order in the brief. Whether existing private names already called elsewhere get renamed is a separate sweep; this proposal only sets the rule.

## Rationale

The orders recur in briefs. Putting them where implementers and code reviewers already read stops the repeat, which is what the review loop asks for. Four sentences is the least that covers writing, naming and checking.

## Alternatives considered

Do nothing and keep briefing it: the cost recurs every spawn. Put the promise requirement in `conventions.md` only: testing.md owns what a `Promises:` block is, and its "private helper" sentence would still contradict it. Require a promise on private functions only when called elsewhere: contradicts "in any case".

## Documentation / doctrine surface

Developer rules and their shipped twins only: `dev/rules/testing.md`, `dev/rules/conventions.md`, `dev/plans/_template.md`, and the two `templates/core/` twins. No `docs/methodology/` or protected surface changes.

## Evidence / verification plan

Prose only; nothing measured and no tests added. At implementation, run `python tests/check_cairn.py` for links, and diff each twin pair against its source.

## Signals the change is wrong

Agents write promise blocks that only restate the function name, or tests start appearing for private helpers' refusals. The first means sentence 1 needs a quality clause; the second means sentence 2 was read too loosely.

## Scope delta

**Scope delta**: preserved
