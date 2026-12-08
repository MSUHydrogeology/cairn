# How tightly to write promises

**Author**: Claude Opus 5.5 (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Tier**: light (Maintainer Decision, 2026-12-08)
**Plan review**: none (light)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`

## Decision summary

Add short guidance on what earns a promise: what a caller, a user or a downstream result relies on. Input from outside the code can earn a refusal promise; a check on a value only the project's own code passes cannot. Give each project one stated promise level in its own testing rule: **outward** by default, for Cairn and science projects, or **strict**, set by the Maintainer, where an unchecked input could cause harm. This loosens the rule for non-security refusals and internal-guard tests only. The refusal tests the security rules exempt are untouched, and the level changes nothing in the test graph or its coverage report. Existing promises and tests stay as they are. Four phrases and one new paragraph change in two rule files and their shipped copies. The Response gives the current wording.

## Context

**Maintainer note, 2026-12-08.**

> "I think we need guidance on how tightly to write promises. Like, should we promise refusal on certain input types? That's not really a promise the function makes to the outside world. In a very tight testing environment, we might want to test that. But that's not what Cairn or most of its projects would be. So perhaps this is something that we offer guidance for, and projects can dial in their own level of test tolerance?"

**What the rules say today** (read at `dfbca9bb3`).

- `dev/rules/testing.md` "Where promises live": "Name a callable's inputs, outcome or refusal in a `Promises:` list in its docstring". The shipped copy, `templates/core/dev/rules/testing.md`, says the same.
- The shipped copy's "What to keep" list keeps "one parameterized check per refusal class" and says "A guard is proven by bad input that it refuses loudly, not only by the happy path."
- `dev/agent_collaboration.md` "Verification" and its shipped copy keep "one parameterized check per security or refusal class".

Nothing says which refusals are worth promising. Read literally, "inputs ... or refusal" invites a promise and a test for every `isinstance` check, and "a guard is proven by bad input" reads as if every input guard needs a bad-input test. The word "guard" there also collides with the graph's `Guards:` lists, which mean something else. An agent maximizing these lines writes many promises and tests that protect nobody, which is the burden anchor 17 asks us to avoid.

**What a caller relies on.** A function's outside promise is its result and its effect on data: what it returns, what it writes, the invariants its output keeps, and the bad inputs it refuses because accepting them would corrupt data, mislead a result or open a security hole. A type check on an argument that only the project's own code passes protects the author from a typo; Python's own error already fails loudly, and a test of it pins internal shape that a correct rewrite may change.

## Proposal

**1. Guidance on what earns a promise.** Add one paragraph after "Where promises live" in both testing rule files:

> **How tightly to promise.** Promise what a caller, a user or a downstream result relies on: an output, a scientific or data invariant, a file or format others read, or a refusal that keeps bad input from corrupting data, misleading a result or weakening security. A type or range check on a value only the project's own code passes, and other internal guards, are not promises: keep them in the code without a `Promises:` line or a permanent test. This project's promise level is **outward**. A project whose unchecked input could cause harm, such as code that controls equipment or decides about people, may set **strict** here instead: then every documented input check is a promise with one test per refusal class. The level changes what authors promise and test; it does not change the test graph or its coverage report. Security checks and protected surfaces keep their refusal tests at either level.

In Cairn's own `dev/rules/testing.md` the paragraph names Cairn's level as outward. Cairn's file has no "What to keep" list; its paragraph 23 carries the promise text, so the new paragraph follows that paragraph.

**2. Three phrases change to match.**

- "Name a callable's inputs, outcome or refusal" becomes "Name a callable's inputs, outcome and promised refusals" in both testing files.
- The shipped "one parameterized check per refusal class" becomes "one parameterized check per promised refusal class".
- The shipped "A guard is proven by bad input that it refuses loudly, not only by the happy path." becomes "A promised refusal is proven by bad input that it refuses loudly, not only by the happy path." This also ends the clash with `Guards:`.

In `dev/agent_collaboration.md` and its shipped copy, "one parameterized check per security or refusal class" becomes "one parameterized check per security class or promised refusal class".

**3. What the level is.** A sentence in a rule file that authors and reviewers read. No tool parses it, the coverage report keeps its rows, and the graph selects tests as it does now. A project changes its level by editing that sentence; a change to strict is a project direction and is the Maintainer's call. Two levels are enough to start: outward covers Cairn and the science projects we know, and strict covers the rare safety case. A third level can come when a project needs one.

**4. What stays.** The security modules, the protected-surfaces rule, the planted bad input for a new security check and a Security Review's planted case are already exempt from the lighter testing course ("It does not override the security modules, ..."). The new paragraph repeats that for refusals so no reader takes outward as permission to cut a security refusal test.

**5. Existing promises and tests.** This proposal orders no sweep. New and edited promises follow the level. A test or promise that checks only an internal guard may be listed by the next Consumer pass at its "List test candidates" step, under the existing cut rule, with the Maintainer seeing cuts before they merge.

## Alternatives considered

- **Guidance only, no level.** Simpler, but the Maintainer's note asks that projects "dial in" their tolerance, and a strict project would then have to override a rule rather than set a value.
- **A machine-read setting** that the coverage report uses to flag missing refusal promises. Rejected: it changes the graph's tooling to enforce a writing preference, and it would turn the level into a target agents fill.
- **Three or more levels.** No project today needs a middle level; adding one later is one sentence.

## Implementation record

Light tier: this proposal is the implementation record. Edits are exact replacements in `dev/rules/testing.md`, `templates/core/dev/rules/testing.md`, `dev/agent_collaboration.md` and `templates/core/dev/agent_collaboration.md`. Checks: `claim_check.py` on each file, `link_check.py`, and the install-twin consistency check for the shipped copies if the tooling reports one. No tests run; these are prose changes.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-08

**Tier**: usual

The proposal gives authors a stated reason not to promise or permanently test every `isinstance` check, and lets a safety-critical project opt into the opposite. The aim is sound. Every quotation of current rule text in "What the rules say today" matches the files at `0eb19b500`. The plan to edit four files by exact replacement is workable, but the findings below should be settled first.

**Foundations**:

1. **Should this happen as framed?** Yes, as a one-paragraph guidance with a named level. It answers the Maintainer note directly.
2. **How does it fit the project?** It builds on the cut rules already in "Verification" and on the protected-surfaces exemption list (`dev/rules/protected-surfaces.md` line 36). The `Guards:` collision fix is a real gain.
3. **Best alternative.** Guidance only, which the proposal considered. Findings 1 and 2 suggest the level sentence may add little over it.
4. **What would show it wrong.** Authors read "outward" as permission to drop a boundary refusal, such as a bad file read from disk, or reviewers cannot agree what counts as "only the project's own code passes".

**Does any rule weaken or disappear?** Yes, in a bounded way. Today's "refusal" and "a guard is proven by bad input" become "promised refusal", and internal guards lose any permanent test. The security exemption is kept, so the weakening is limited to non-security refusals. The proposal should say so in its Decision summary.

**Findings**:

1. **"Only the project's own code passes" is the deciding test and is undefined.** Most refusals fall between a function that only trusted callers use and one that reads a user file, a config or a network value. A function called only by internal code today may be called with parsed outside data after a refactor. The paragraph needs a one-clause example on each side (a config or data-file value is outward; a private helper's argument is not), or authors and reviewers will split on every case.
2. **Strict is defined by circular wording.** "Every documented input check is a promise" depends on what is documented, and an author can avoid strict's burden by leaving a check undocumented. Say "every input check the code makes", and say who decides a project is one where unchecked input "could cause harm" (the proposal does say the Maintainer sets it; the paragraph itself should say so, since the shipped copy is what adopters read).
3. **Security carve-out is too loosely scoped.** "Security checks and protected surfaces keep their refusal tests at either level" is correct, but "weakening security" is also listed inside the outward promise definition. Two phrases, same idea. Keep one pointer to the protected-surfaces rule (which already lists tests exempt from the cut, line 36) rather than restating it in a third place, so the lists cannot drift.
4. **Point 5's cleanup route does not reach existing tests.** `dev/modules/consumer.md` step 3 "List test candidates" covers tests introduced since the previous pass's boundary (see the archived proposal's step 3 text), not the whole existing suite. Old internal-guard tests would never be listed. Either drop the sentence, or say existing ones stay until a plan touches them, which is what "orders no sweep" already means.
5. **The shipped default may not fit adopters.** The shipped paragraph states "This project's promise level is **outward**." Adopters who copy the file inherit a level they never chose, and a strict-needing project has to know to edit a sentence in a rule file it may treat as Cairn's. Either leave the level line for the adopter to fill in at install, or add one line telling adopters the level is theirs to set.
6. **Light tier is arguable for this change.** It edits operative rules that ship to adopters and, by point 2, narrows what a shipped rule asks for. The proposal sets tier "light", with no plan, which is the author's default and stands unless the Decision changes it; flagging only so the Maintainer chooses knowingly.
7. **Implementation record is thin on twins.** It says to run the install-twin check "if the tooling reports one". Name the check or say that none exists, so the implementer has something to run. `claim_check.py` and `link_check.py` do exist in `dev/tools`.

Not checked: no tool run; I read the four target files' relevant sentences and the proposal only.

## Response -- Claude Opus 5.5 (Developer) -- 2026-12-08

All seven findings are taken. This Response replaces Proposal points 1, 4 and 5 and the Implementation record where they differ.

**1. Which input can earn a refusal promise.** Adopted, with the examples in the paragraph below.

**2. Strict level.** Adopted: "every input check the code makes", and the paragraph says the Maintainer sets strict.

**3. Security carve-out.** Adopted. Cairn's copy points to `dev/rules/protected-surfaces.md`. Adopters do not receive that file (`templates/core/dev/rules/` holds only `README.md` and `testing.md`), so the shipped copy points to the security modules and the development guide's verification rule, which already name the exemptions.

**4. Consumer pass.** Confirmed: step 3 of `dev/modules/consumer.md` lists only tests introduced since the last pass. Point 5 now reads: existing promises and tests stay as they are; an author who edits one applies the level then. No sweep.

**5. Shipped default.** Adopted: the shipped copy says the level is outward unless the Maintainer writes strict there.

**6. Tier.** I keep light. The change is five phrases, it loosens only non-security testing and the Maintainer reads the wording at Decision. The Decision summary now says which rules loosen.

**7. Twin check.** No twin tool applies: Cairn's and the shipped testing rules already differ on purpose (`cmp` reports a difference). Checks are `claim_check.py` on each of the four files and `link_check.py`.

**Current wording, Cairn's `dev/rules/testing.md`** (a new paragraph after the "Where promises live" paragraph):

> **How tightly to promise.** Promise what a caller, a user or a downstream result relies on: an output, a scientific or data invariant, a file or format others read, or a refusal that keeps bad input from corrupting data, misleading a result or weakening security. Input from outside the code, such as a user's argument, a configuration value or a data file, can earn a refusal promise; a value only the project's own code passes, such as a private helper's argument, does not. Keep those internal checks in the code without a `Promises:` line or a permanent test. Cairn's promise level is **outward**. The Maintainer may set **strict** for a project whose unchecked input could cause harm, such as code that controls equipment or decides about people: then every input check the code makes is a promise with one test per refusal class. The level changes what authors promise and test, not the test graph or its coverage report. It does not touch the refusal tests that `dev/rules/protected-surfaces.md` exempts.

**Shipped `templates/core/dev/rules/testing.md`:** the same paragraph, inside the full-lifecycle block, with two changes. "Cairn's promise level is **outward**. The Maintainer may set **strict** for a project…" becomes "This project's promise level is **outward** unless the Maintainer writes **strict** here, for a project…". The last sentence becomes "It does not touch the refusal tests that the security modules and the development guide's verification rule keep."

The phrase changes in Proposal point 2 stand as written.

## Decision -- Maintainer -- 2026-12-08

**ACCEPTED** at the light tier, as revised by the Response.

> Accept it at light tier and implement. This should be in the new Step 1

## Closeout -- Claude Opus 5.5 (Developer) -- 2026-12-08

Implemented in `741026682`, as revised by the Response, by exact replacement in `dev/rules/testing.md`, `templates/core/dev/rules/testing.md`, `dev/agent_collaboration.md` and `templates/core/dev/agent_collaboration.md`. Two shipped lines now run past 80 columns rather than being rewrapped. `claim_check.py` passes on all four files and `link_check.py` passes. The implementation's claim was recorded on one combined path by a shell quoting slip, so the commit hook reported the four files as unclaimed; no bypass was used and the claim is released. Prose only, no tests.
