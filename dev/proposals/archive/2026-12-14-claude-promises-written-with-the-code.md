# Promise blocks are written with the code

**Author**: Claude (coordinator)
**Status**: accepted
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-14
**Reviews**: proposal usual 1ab08a0dd (Reviewer, 2026-12-14)
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Decision summary

A public function, class or code file gets its promise block in the commit that creates it or makes it public, including a move into a new file. The handoff check implementers already run, `test_graph.py coverage BASE HEAD`, lists the change's own public names and code files that lack one, and the rules say so where code is written, in Cairn and in the shipped templates.

## Context

The Maintainer, 2026-12-14: "I feel like this is endemic, new code not getting the promise blocks. I feel like that means our rules or templates are not adequate to the task." And: "I also have had to manually tell the agents to write them after they forgot."

What prompted it: `templates/modules/team-gated/_architecture/consumer/checks.py` landed with no file promise block. `tests/unit/test_test_graph_select.py` failed on it ("guarded whole with no promise block; add the block"). That file is an environment-check (canary) test, so a graph run of an unrelated change at `0c7d2d3d6` accepted no environment and recorded nothing.

Measured at `809659e27` by a read-only script, not kept: for each non-merge commit since 2026-12-08 that touches Python, `git diff-tree -r -M` names the changed files; for each one outside tests, examples and shipped copies, the public top-level functions and classes at the commit that were not public at the parent's path, and whether each docstring holds `Promises:`. Anyone can repeat it by that method:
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

1. **The handoff report names the change's own gaps.** `coverage BASE HEAD` also prints `missing-file-promise` and `missing-symbol-promise` rows, as `--current` prints them, limited to code files added in the range and to public names that are new or newly public in it (a renamed or moved name counts as new where it lands). It reuses the `--current` inventory. The rows go to standard error with the existing `advisory` rows and stay out of the `new` rows, so the exit status (1 only when `new` rows exist) and selection are unchanged.
2. **The rule says when.** `dev/rules/testing.md` > "Where promises live" gains one sentence: write a public function's or class's `Promises:` block, or a code file's top-of-file block where one belongs, in the same commit as the code; making a private name public or moving it into a new file counts as writing it. The handoff sentence becomes "… and resolve incomplete comparisons and the missing promises it lists."
3. **The implementer reads it where it works.** `dev/agent_collaboration.md`, beside "Implementers run existing tests only through the test graph", gains one sentence pointing to that rule: write promise blocks with the code, and read the handoff report's missing-promise rows.
4. **Plans name moved and newly public symbols.** The plan template's "Planned symbols" covers a name made public or moved into a new file, not only new ones.
5. **Adopters get the same.** `templates/core/dev/rules/testing.md` gains the when-to-write sentence beside its `coverage --current` line (line 21), and a handoff sentence it lacks today: run `python dev/tools/test_graph.py coverage BASE HEAD` once for the committed change and write the missing promises it lists. `templates/core/dev/agent_collaboration.md` gets item 3's sentence beside its own "Implementers run existing tests" passage (line 161), `templates/core/dev/plans/_template.md` item 4's wording, and `templates/modules/default-on/test-graph.md` the module page's.

What it touches: `dev/tools/_test_graph/core/coverage.py` and its twin, the coverage tests in their existing files, `dev/rules/testing.md`, `dev/agent_collaboration.md` and `dev/plans/_template.md` with their shipped counterparts under `templates/core/`, and the module page's `coverage` description and its twin. No new check blocks a commit or a run. The module page and its twin may hold another writer's uncommitted edits; the implementer claims and reads them first.

What could go wrong: the report lists a name that needs no promise, such as a public name only the project's own code calls. `dev/rules/testing.md` > "How tightly to promise" still governs what the block says; a one-line block is enough for such a name.

## Rationale

The rules already want the blocks; what fails is timing. Planned work, where the template asks before coding, mostly gets them; unplanned and moved code does not, and today the reminder comes from a reviewer or the Maintainer. The sentence where code is written acts before the commit. The report acts after it, at handoff, but in the implementer's own session and in front of the implementer, before review and before anyone else's run; the fix is then the implementer's own next commit rather than a correction cycle. Neither adds a gate.

## Alternatives considered

- **A pre-commit or test gate that refuses a public name without a block.** It becomes a target to satisfy with empty blocks and adds machinery that constrains agents; the existing whole-file test already shows how a hard failure lands on unrelated work.
- **Ask in every implementer brief.** The accepted proposal behind `46d500def` moved this out of briefs into the rules; briefs stay one line.
- **Do nothing.** The catch-up commits and Maintainer reminders continue.

## Documentation / doctrine surface

Deliberation layer: `dev/rules/testing.md`, `dev/agent_collaboration.md`, `dev/plans/_template.md`. Descriptive: `dev/modules/test-graph.md` on what `coverage BASE HEAD` reports, and its twin. Shipped: `templates/core/dev/rules/testing.md`, `templates/core/dev/agent_collaboration.md`, `templates/core/dev/plans/_template.md`, `templates/modules/default-on/test-graph.md`. No change to `AGENTS.md`.

## Evidence / verification plan

Measured: the counts above, by a read-only script over `git log -M` and `git show` at `809659e27`, and `coverage --current` and `coverage d0cf94a9e 2a2af9a26` at the same commit.

Shown working, through the graph's existing coverage tests:
- In a range that adds a public function without a block, `coverage BASE HEAD` prints a `missing-symbol-promise` row for it; with a block, none.
- A name made public by a rename, and a function moved into a new file, are listed; an unchanged public name elsewhere is not.
- A new code file with no functions and no top-of-file block is listed.
- The rows print on standard error with the `advisory` rows, not as `new` rows, and the exit status is unchanged when they print.

Prose: claim, link and neutrality gates on each changed Markdown file; twins byte-identical where they are twins.

## Review outcomes

1. Taken: Rationale now says the sentence acts before the commit and the report at handoff, in the implementer's own session; the earlier "before the commit" claim for the report is withdrawn.
2. Taken: item 1 puts the rows on standard error with the `advisory` rows, outside `new`, and the Evidence plan tests the stream and exit status.
3. Taken: item 5 adds the handoff sentence naming `coverage BASE HEAD` to the shipped testing rule.
4. Taken: `templates/core/dev/agent_collaboration.md` is in item 5, the touch list and the doctrine surface.
5. Taken: the touch list tells the implementer to claim and read the module page's uncommitted edits first.
6. Taken: Context states the counting method so it can be repeated, and says the script was not kept.

## Decision -- Maintainer -- 2026-12-14

**Tier**: light

**ACCEPTED.** The Maintainer's words, verbatim, given in chat in answer to "Shall I write this up as a proposal?" after the analysis in Context, before this text was written:

> "Yes, write it up as a proposal. I accept this proposal at the requisite tier. Go ahead with implementation. If decisions need to be made, use this intent and the project rules to do so."

The requisite tier is light: test tooling and prose rules are not on the high-risk list (`dev/rules/protected-surfaces.md`), and the change alters no test selection.

## Implementation verification -- Claude (coordinator) -- 2026-12-14

Implemented in `3301d2850` (the report, in `core/coverage.py` and its shipped twin, with its test in `tests/unit/test_test_graph_select.py`), `dcecc73c6` (the prose in `dev/rules/testing.md`, `dev/agent_collaboration.md`, `dev/plans/_template.md`, `dev/modules/test-graph.md` and their shipped copies), `3304242e4` (lock hashes) and `e66960205` (the new test expected exit 0 where the fixture's unguarded promise makes it 1, today's unchanged behaviour).

Checked:
- Through the graph at `e66960205`, by the implementer: `run --new-environment --files tests/unit/test_test_graph_select.py` passed, six files with the canaries, 456 tests, environment accepted. The test covers a new public name, a name made public by a rename, a move listed where it lands and cleared once it has a block, a new file with no block, an untouched name not listed, the rows on standard error and the exit status.
- By the coordinator at `1a9d24c30`: `coverage d0cf94a9e 2a2af9a26`, the range that added the classes behind this proposal, now prints `missing-symbol-promise` rows for `Blob` and `RuleLoss` in `dev/tools/_architecture/consumer/checks.py` and its twin, on standard error.
- The implementer ran the claim, link and content-scan gates on the eight changed Markdown files.

Not checked: no separate neutrality gate was found or run.

Remaining: the report names public names and new files without blocks. It does not name the case that started this, a whole-guarded file that needs a top-of-file block; `tests/unit/test_test_graph_select.py` still finds that one, after the commit.


Correction -- Claude (coordinator) -- 2026-12-14: the Remaining line above is wrong. `tests/unit/test_test_graph_select.py` counts a whole-guarded Python file as lacking promises when any public function or class in it has none, and the `consumer/checks.py` failure was its public classes `Blob` and `RuleLoss` (fixed in `eb82b1b62` by making them private). The report names those classes, so it catches the case that started this. It does not name an existing file that becomes whole-guarded through a changed `Guards:` list, or a removed block.
