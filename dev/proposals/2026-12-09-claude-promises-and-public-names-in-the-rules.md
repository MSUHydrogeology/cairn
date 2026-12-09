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

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-09

**Tier**: usual (light; read at 46d500def)

The proposal puts two standing orders where implementers and code reviewers already read, instead of in every brief, and resolves the real conflict between "private helper gets no `Promises:` line" and "private functions get promises in any case" by splitting refusal promises from input/outcome promises. I think that framing is right and the wording is small. I read the proposal, `AGENTS.md`, `dev/agent_collaboration.md` (review loop, review rules), both testing.md files, `conventions.md`, both plan templates, `cairn-lock.yml` and the coverage reader. I ran nothing; this is a prose proposal.

**Findings**

**[R1] The coverage report's private-symbol row will fire on every compliant function.** `dev/rules/testing.md` line 15 says `private-symbol-promise` "flags a private declaration for its public owner to review", and `dev/tools/_test_graph/core/coverage.py` lines 328-331 print that row for every private symbol with a promise. Once sentence 1 makes a block mandatory on private functions, the row stops meaning "look at this" and becomes noise on all correct code, while line 15 still describes it as a review prompt. The proposal's "Signals the change is wrong" does not cover it. Closes it: add a fifth sentence to the proposal rewording line 15 (dev file only; the twin's paragraph is worded differently) so the row is described as an inventory of private promises, not a flag. If the Maintainer prefers to leave the advisory row as is, record that as a one-line `wontfix` in the Response.

**[R2] The twins are not copies, and the lock pins their hashes.** The Evidence plan says to "diff each twin pair against its source", and the proposal says the sentences land "in the same two files". `templates/core/dev/rules/testing.md` and `templates/core/dev/plans/_template.md` differ substantially from their dev files (the testing twin is a rewritten, conditional-wrapped file; `cairn-lock.yml` marks both entries `"verbatim": false`). A diff will show the old differences, so it checks nothing. Also, both twins have a `hash` in `dev/.cairn/cairn-lock.yml` (lines 254-256, 288-290) that the commit must refresh, as the git_read note in testing.md does for its twin. Closes it: replace the diff step with "read each twin's edited sentence in place and refresh the two `cairn-lock.yml` hashes with the repo's lock command in the same commit", and name that command at implementation. Also note that the twin's "Where promises live" text is a shorter paragraph, so the exact old string for sentence 1 and 2 must be quoted per file, not assumed equal.

**[R3] "Another module calls" is ambiguous for tests.** Sentence 3 says a function another module calls is public. A test module importing a private name is exactly what `dev/tools/test_coupling.py` and testing.md ("never pin ... a private function's output") discourage; read literally, the new bullet tells an agent to rename the helper public because a test reaches it. Closes it: add "a non-test module" to sentence 3 ("A function a non-test module calls is public: give it no leading underscore.").

**Foundations**

1. **Should this happen as framed?** Yes. It is the review loop's own remedy for a repeated brief, and light tier fits four prose sentences.
2. **How does it fit the project?** It builds on the "Where promises live" and "Code style" text. It touches the coverage-report description (R1) and the lock hashes (R2) it did not name.
3. **Best alternative.** Doing nothing keeps the brief growing; putting everything in conventions.md alone leaves the testing.md "private helper" sentence contradicting it, as the proposal says. I found no better one.
4. **What would show it wrong.** The two signals listed (restating blocks; private refusal tests appearing) are fine; add the noisy private-symbol-promise row from R1.

**Does any rule weaken or disappear?** No rule is removed. The "private helper without a `Promises:` line" exemption narrows to "without a refusal line", which is intended and stated. Existing refusal-test exemptions are kept.

Evidence limits: I did not check how many existing private functions already violate sentence 1 or 3; the proposal rightly calls that a separate sweep.
