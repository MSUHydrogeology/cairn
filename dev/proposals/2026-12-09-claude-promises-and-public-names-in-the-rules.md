# Promise blocks and public names, in the rules agents read

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/conventions.md`

## Decision summary

Put one standing Maintainer order into the rules, so briefs stop carrying it: a function or method called from outside its module, file or class is public, and a code review checks that new or changed public functions carry a `Promises:` block. The promise requirement for private functions is dropped for now (see Maintainer direction). Two sentences change in `dev/rules/conventions.md` and the plan template pair.

## Context

The Maintainer's orders, verbatim:

> "Could you please revisit the code you've written to make sure you are writing promise blocks?"

> "Also, if a private function is called elsewhere it really should be made public--and it should get promises in any case"

> "Well, that standing memory sounds like it belongs in the briefing rules"

Placement, verbatim: "The private function called elsewhere isn't a testing rule, it's a coding guideline, and belongs there."

`dev/agent_collaboration.md` > "The review loop": "If agents need more every time, fix the rules, not the brief."

Today `dev/rules/conventions.md` > "Code style" says to record public behavior in a `Promises:` list, and says nothing about private names called from elsewhere. The plan template's "Code review" section has no questions. `dev/rules/testing.md` already says a callable's inputs, outcome and refusals go in a `Promises:` list, and that a private helper's internal checks carry none; that stays as it is.

## Proposal

1. `dev/rules/conventions.md` > "Code style", one bullet: "A function or method called from outside its module, file or class is public: give it no leading underscore. A call from a test does not count." `conventions.md` has no shipped twin.
2. `dev/plans/_template.md` > "Code review", and its twin `templates/core/dev/plans/_template.md`. After "One review of the code, in the same form.", add: "Does every new or changed public function carry a `Promises:` block, and is any function or method called from outside its module, file or class (not counting tests) still named private?" The two templates differ, so the exact old text is quoted per file at implementation. The commit refreshes the `cairn-lock.yml` hash of the twin, which is not verbatim.

Whether existing private names already called elsewhere get renamed is a separate sweep.

## Rationale

The order recurs in briefs. Putting it where implementers and code reviewers already read stops the repeat. Two sentences cover naming and checking.

## Alternatives considered

Do nothing and keep briefing it: the cost recurs every spawn. Require promise blocks on private functions too: the Maintainer chose not to yet.

## Documentation / doctrine surface

Developer rules and one shipped template pair: `dev/rules/conventions.md`, `dev/plans/_template.md`, `templates/core/dev/plans/_template.md`. No `docs/methodology/` or protected surface changes.

## Evidence / verification plan

Prose only; nothing measured and no tests added. At implementation, read the edited sentence in each file in place, refresh the lock hash with the repo's lock command, and run `python tests/check_cairn.py` for links.

## Signals the change is wrong

Agents rename helpers public because a test reaches them, or promise blocks on public functions only restate the name.

## Scope delta

**Scope delta**: degraded
- The `Promises:` block on every private function, and the "How tightly to promise" change, are removed from the first version. **disposition**: defer (Maintainer: "Let's not do that yet.")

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

## Maintainer direction -- 2026-12-09

> "I don't know about the promises on private functions. Let's not do that yet."

> "In coding guidelines, that's a function called by another outside its module, file, or class."

## Response -- Claude Sonnet 5.5 (Developer) -- 2026-12-09

- **R1** (private-symbol-promise row would fire on every compliant function): **disposition: wontfix**. It came from the private-function promise requirement, which is dropped, so the row's meaning is unchanged. No fix made.
- **R2** (twins are not copies; lock hashes): **disposition: accept**. Proposal 2 now says the old text is quoted per file and that the commit refreshes the lock hash of the non-verbatim twin. The testing.md twin no longer changes, so only the plan template twin carries a hash.
- **R3** (tests count as "another module"): **disposition: accept**. The conventions bullet and the review question now carry a clause that a call from a test does not count.

## Decision -- Anthony Kendall (Maintainer) -- 2026-12-09

**Tier**: light

**ACCEPTED.** The Maintainer's words, verbatim, answering "Do you accept the proposal as written?" at 371b8c36b:

> "Yes, I do"

## Implementation -- Claude Opus 5.5 (Developer) -- 2026-12-09

- `bd8265427`: the bullet in `dev/rules/conventions.md` > "Code style" and the question in both plan templates' "Code review" sections, as worded above. Each sentence was read in place.
- `016b657ea`: the lock row for `dev/plans/_template.md`.
- `python tests/check_cairn.py`: one issue, a stale declaration in `dev/plans/2026-12-09-benchmarking-guide.md`, which this change did not touch.
- The rename sweep of existing private names is separate work, as the proposal says.
