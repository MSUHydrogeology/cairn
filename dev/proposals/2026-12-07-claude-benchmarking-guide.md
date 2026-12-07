# Benchmarking guide: how well does the code perform?

**Author**: Claude Sonnet 5.5 (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Rules that apply**: bright lines only

## Decision summary

Cairn adds one short shipped guide for benchmarking (measuring speed and memory against the code's own earlier numbers), offered to a project when a benchmark folder exists or a change claims a speed or memory effect. It is text only: no tool, no new check, and nothing in the test graph.

Proposed paths: `templates/modules/team-gated/benchmarking.md` (the module and its install wiring are the plan's to name).

## Context

The Maintainer, 2026-12-07: "'unit testing' 'benchmarking' and 'validation' are three separate ideas." The strategy note [Benchmarking and validation](../strategy/2026-12-07-claude-benchmarking-and-validation.md) found that only modflow_tools has a benchmark practice (an opt-in pytest marker, about 30 s in all, wall time and peak memory written to JSON, a compare tool that flags a change over 25%, and a tracked baselines page naming commit and machine). LHM records each step's wall time with `--timings` and forbids overlapping runs while timing, but keeps no baseline. On 2026-12-07 modflow_tools had to move 76 ignored benchmark outputs out of `tests/` because they stopped the graph from recording ([#113](https://github.com/MSUHydrogeology/cairn/issues/113)). Nothing in Cairn today tells a project how to time its code.

## Proposal

One guide, about 400 words, with these parts:

1. **What it answers.** Benchmarking compares the code with its own earlier numbers, on the same machine and environment. It is not unit testing (does a piece behave) and not validation (is the science right); it is a measurement, and a measurement is noisy.
2. **Method.** Fixed cases at two or three sizes, so scaling shows; each repeated; the noise measured before any threshold is set; machine and environment recorded; overlapping runs never timed.
3. **Where things live.** Raw outputs stay outside Git and outside every test folder. Headline numbers, commit and machine go in a tracked baselines page. The run record is the one the scientific-operator guide already ships.
4. **Who judges a slowdown.** The developer reports it; the Maintainer weighs the trade-off. A threshold flags a change, it never blocks one.
5. **Left to each project:** its cases, sizes, thresholds, tools and reference machine.

**Offer trigger.** The guide is offered when a benchmark folder or marker exists, or a proposal claims a speed or memory change.

**Not in the test graph.** The graph picks the few tests a promise edit touches and stores pass or fail. A benchmark is a noisy number whose reference goes stale when the machine changes, which no promise hash sees. Putting it there would also put its outputs in a folder the graph walks, which is the #113 failure.

**What it touches.** One new template file and the module list that offers it, so the install manifest changes; no Python. **Cost to keep:** one page, reviewed when a project's practice differs from it.

## Rationale

Without the guide, an agent asked to "make it faster" has no stated way to show it did. The guide gives the same method to every adopter and puts the one working practice (modflow_tools') where others can use it.

## Alternatives considered

- **Do nothing.** Each project invents its own; the next ignored-output problem repeats.
- **Guide plus a compare tool.** Deferred: one adopter has a tool. Revisit when a second needs the same one.
- **Put it in the test graph.** Rejected, as above.
- **Merge with the validation guide.** Rejected: they share only the run record, which already ships.

## Documentation / doctrine surface

A new shipped template (descriptive layer for adopters), the module list, and a one-line pointer from the scientific-operator guide. No change to `AGENTS.md`, the rationale or any rule file. It adds a shipped file, so the install manifest and fidelity manifest change, which is why the tier is standard rather than light. Doc tier routing follows [`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md).

## Evidence / verification plan

Measured so far: nothing by me. Every number above comes from the strategy note, which read the adopters' documents and ran nothing. The plan will check the guide against modflow_tools' baselines page and compare each figure the guide quotes with its source. The implementer runs the prose gates (`tests/check_cairn.py`) and the scaffold `--manifest` dry run; no test suite is needed for text. It touches no scientific result.

## Signals the change is wrong

- A second adopter's timing practice fits none of the five parts.
- Agents read the guide's thresholds as pass or fail gates.
- No project opens the guide after two releases.

## Decisions the Maintainer must make

1. **Scope** (strategy note, question 3): does benchmarking cover whole-model runs (LHM's step timings), or only code components as modflow_tools does (it leaves the MODFLOW solver out by design)? Recommendation: both, with the guide saying which the project chose.
2. **Reference machine** (question 5): which machine holds a project's baseline when agents work on several? Recommendation: the project names one and the baselines page records it.
3. **Order**: this guide second, after validation, as the note recommends. Say so if you want it first.
