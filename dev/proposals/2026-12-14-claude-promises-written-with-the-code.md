# Promise blocks are written with the code

**Author**: Claude (coordinator)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

A public function, class or code file gets its promise block in the commit that creates it or makes it public, including a move into a new file. The handoff check implementers already run, `test_graph.py coverage BASE HEAD`, lists the change's own public names and code files that lack one, and the rules say so where code is written, in Cairn and in the shipped templates.

## Context

The Maintainer, 2026-12-14: "I feel like this is endemic, new code not getting the promise blocks. I feel like that means our rules or templates are not adequate to the task." And: "I also have had to manually tell the agents to write them after they forgot."

What prompted it: `templates/modules/team-gated/_architecture/consumer/checks.py` landed with no file promise block. `tests/unit/test_test_graph_select.py` failed on it ("guarded whole with no promise block; add the block"). That file is an environment-check (canary) test, so a graph run of an unrelated change at `0c7d2d3d6` accepted no environment and recorded nothing.

Measured at `809659e27` by reading each commit since 2026-12-08 (Python outside tests, examples and shipped copies):
- 840 functions and classes became public. 379 (45%) carried a `Promises:` block in the commit that made them public. 87 commits made public names without one.
- Moves count as new names. One split commit, `1d1bb4843`, made 130 names public in new files, 107 without blocks; without it, about half carried blocks.
- Several misses made a private helper public or moved a function, for example `d0c748a79` "Make the session kernel's shared helpers public" (5 of 5 without blocks).
- `coverage --current` at that commit lists 29 public names and 60 files still missing promises, so most gaps were closed later by separate commits; 25 commits since 2026-12-01 name promises in a catch-up subject.
- Planned work does better: the project environment settings plan listed its two new public functions with their promises, and both landed with them (`e5eb2bbb6`).

Where the rules ask today:
- The plan template's "Planned symbols" asks for each new public function's `Promises:` text. Light-tier work, defect fixes and follow-up commits have no plan, and the template does not mention a name made public or moved.
- The code review asks "Does every new or changed public function carry a `Promises:` block". It runs after the commit, so a miss becomes a correction cycle; light work has no code review.
- `dev/rules/testing.md` > "Where promises live" describes the block's form. It does not say when to write it.
- `dev/rules/testing.md` says: "At implementation handoff, run `python -B dev/tools/test_graph.py coverage BASE HEAD` once for the committed change and resolve incomplete comparisons." For `d0cf94a9e..2a2af9a26` that report named only the tests the change reaches; it did not name the two classes `Blob` and `RuleLoss` added there without blocks. Only `coverage --current` reports missing blocks, for the whole repository, as advisory rows no step asks anyone to read.

## Proposal

1. **The handoff report names the change's own gaps.** `coverage BASE HEAD` also prints `missing-file-promise` and `missing-symbol-promise` rows, as `--current` prints them, limited to code files added in the range and to public names that are new or newly public in it (a renamed or moved name counts as new where it lands). It reuses the `--current` inventory. The rows are advisory: exit status and selection are unchanged.
2. **The rule says when.** `dev/rules/testing.md` > "Where promises live" gains one sentence: write a public function's or class's `Promises:` block, or a code file's top-of-file block where one belongs, in the same commit as the code; making a private name public or moving it into a new file counts as writing it. The handoff sentence becomes "… and resolve incomplete comparisons and the missing promises it lists."
3. **The implementer reads it where it works.** `dev/agent_collaboration.md`, beside "Implementers run existing tests only through the test graph", gains one sentence pointing to that rule: write promise blocks with the code, and read the handoff report's missing-promise rows.
4. **Plans name moved and newly public symbols.** The plan template's "Planned symbols" covers a name made public or moved into a new file, not only new ones.
5. **Adopters get the same.** The shipped `templates/core/dev/rules/testing.md`, `templates/core/dev/plans/_template.md` and the module page twin carry the same wording where they carry the passage; `dev/agent_collaboration.md` is Cairn's own and its sentence ships only if the templates hold the same passage.

What it touches: `dev/tools/_test_graph/core/coverage.py` and its twin, the coverage tests in their existing files, the three prose files and their shipped counterparts, and the module page's `coverage` description and its twin. No new check blocks a commit or a run.

What could go wrong: the report lists a name that needs no promise, such as a public name only the project's own code calls. `dev/rules/testing.md` > "How tightly to promise" still governs what the block says; a one-line block is enough for such a name.

## Rationale

The rules already want the blocks; what fails is timing. Planned work, where the template asks before coding, mostly gets them; unplanned and moved code does not, and the only reminder comes after the commit. Putting the reminder in the report implementers already run at handoff, and one plain sentence where code is written, moves it before the commit without adding a gate.

## Alternatives considered

- **A pre-commit or test gate that refuses a public name without a block.** It becomes a target to satisfy with empty blocks and adds machinery that constrains agents; the existing whole-file test already shows how a hard failure lands on unrelated work.
- **Ask in every implementer brief.** The accepted proposal behind `46d500def` moved this out of briefs into the rules; briefs stay one line.
- **Do nothing.** The catch-up commits and Maintainer reminders continue.

## Documentation / doctrine surface

Deliberation layer: `dev/rules/testing.md`, `dev/agent_collaboration.md`, `dev/plans/_template.md`. Descriptive: `dev/modules/test-graph.md` on what `coverage BASE HEAD` reports, and its twin. Shipped: `templates/core/dev/rules/testing.md`, `templates/core/dev/plans/_template.md`, `templates/modules/default-on/test-graph.md`. No change to `AGENTS.md`.

## Evidence / verification plan

Measured: the counts above, by a read-only script over `git log -M` and `git show` at `809659e27`, and `coverage --current` and `coverage d0cf94a9e 2a2af9a26` at the same commit.

Shown working, through the graph's existing coverage tests:
- In a range that adds a public function without a block, `coverage BASE HEAD` prints a `missing-symbol-promise` row for it; with a block, none.
- A name made public by a rename, and a function moved into a new file, are listed; an unchanged public name elsewhere is not.
- A new code file with no functions and no top-of-file block is listed.
- Exit status is unchanged when rows are printed.

Prose: claim, link and neutrality gates on each changed Markdown file; twins byte-identical where they are twins.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-14

Read the proposal against `coverage.py`, `dev/rules/testing.md`, the plan template and their shipped twins. I measured nothing: I re-checked that `Blob` and `RuleLoss` exist in `checks.py` at `2a2af9a26`, and I did not reproduce the 840, 379 or 87 counts.

1. **Timing is not moved (claims, placement).** The Rationale says the report moves the reminder "before the commit". But `coverage BASE HEAD` runs on the committed change at handoff, the same point as the code review the proposal calls too late. Only the one prose sentence acts before the commit, and the plan template's sentence already does that for planned work. Satisfier: reword the Rationale to say the rows cut a miss to a correction commit at handoff, or let the rows be requested on the uncommitted tree.
2. **Output stream and exit status are unspecified (production path).** `report` sends candidate tests to stdout and `new`/`advisory`/`incomplete` rows to stderr, and returns 1 when `new` is nonempty. Rows added to stdout could break whatever reads the test list. Rows added as `new` would change the exit status. Satisfier: say they print on stderr at the `advisory` level and stay out of `new`, and name a test for the stream.
3. **Adopters never meet the report (consistency).** `templates/core/dev/rules/testing.md` has no handoff sentence and no `coverage BASE HEAD`; line 21 names only `--current`. Item 5 says "where they carry the passage", so the adopter edit is empty as worded. Satisfier: name the shipped sentence that gains `BASE HEAD` and the missing-promise rows.
4. **A shipped file is missing from the surface list (consistency).** `templates/core/dev/agent_collaboration.md` line 161 holds the "Implementers run existing tests" passage, so item 3 ships. Add it to "What it touches" and the doctrine list.
5. **Overlapping uncommitted edits (placement).** `dev/modules/test-graph.md` and its twin already have uncommitted changes from another writer. Satisfier: claim them and read first.
6. **Evidence is not reproducible (claims).** The measuring script is not kept. Satisfier: record its command, or label the counts "read by hand".

Not checked: a graph run of the new rows; the Markdown gates.
