# Compare how current agents work with and without a rule

**Author**: Codex
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-11-25
**Rules that apply**: dev/rules/working-agreements.md, dev/rules/planning-board.md
**In brief**: Give the Consumer a small paired trial to see whether a rule still helps agents do good work.

## Decision summary

When a rule might be outdated, the Consumer compares two fresh agents on the
same task, with the rule in one brief and omitted from the other. It judges
both against the same expected result and compares effort. This adds a short
method to the existing Consumer procedure and uses the existing review
record. A trial costs two agent runs for each model examined and may be
inconclusive. The result supports a recommendation through the current rule
change process.

## Context

Step 3 asks whether today's agents still need a rule. The [accepted Consumer
proposal](archive/2026-11-20-claude-consumer-removal-pass.md) already tells agents to give evidence for removal recommendations
and reserves protected work for its existing review and approval.
The [v0.8 strategic review](../strategy/2026-11-19-claude-v08-strategic-review.md)
proposes small trials for that evidence. This proposal adds the method
requested on the Step 3 board.

## Proposal

In v0.9, add a small optional check to the Consumer's existing evidence
step after that procedure lands. Use it when the Consumer suspects that
a discretionary workflow rule adds effort or misdirects agents. Start with
one representative, reversible task and the current model that normally
uses the rule. Set the observable expected output first.

Use two fresh sessions of the same model and harness, on disposable
copies of the same starting state. Hold the task, available tools and
budget fixed. Give the rule to one session and omit it from the other.
Use synthetic or public material in both. Keep authority, safety,
privacy and required review instructions in both. Use an independent
reader to compare whether each result met the predeclared criteria and
record comparable effort if available. Record the task, model version,
results, cost and limits in the existing Consumer record.

Run a second pair only if another current model is material to the
decision or the first comparison is inconclusive and the Consumer
can name what a repeat will settle. Treat missing or conflicting
evidence as grounds to keep the rule. A useful result supports keeping,
clarifying or proposing removal under the existing rules. The Consumer
may also simply read evidence already available for the task.

## Rationale

Two comparable outputs give a sharper reason to keep or remove a rule
than intuition about a model. A small trial produces evidence about one
task and configuration. Revisit a result when changed models or work
make it relevant again.

## Alternatives considered

Keep qualitative review alone. That is cheaper and remains sufficient
when existing evidence settles the question. An automatic expiry system
would require a new recurring process and could retire a useful rule on
thin evidence.

## Documentation / doctrine surface

Put the optional method in the evidence step of the existing Consumer
procedure in the release guide. Keep its finding in the existing Consumer
record. The procedure launches no tool, new review stage, adopter
requirement or change to a protected rule.

## Evidence / verification plan

### Tests required

N/A. The method changes prose and agent procedure. Run the prose checks
for the edited guide.

### Examples / smoke checks

Run one bounded paired comparison on a synthetic task using a harmless
workflow hint. An independent reader checks the two outputs against the
same predeclared criteria and reads the reported cost and limitations.
A deliberately incomplete example should retain the rule. Record the
findings and their limits in the implementation record.

#### Security preflight

N/A. The proposal preserves the permissions, required reviews and safety
instructions in both conditions and uses disposable copies of public or
synthetic tasks.

### Independent scientific check

N/A. No scientific assumption or result changes.

## Signals the change is wrong

Changed task inputs explain the difference, the independent reader cannot
tell whether either output is usable, results omit their limits, or the
trial becomes a mandatory repeated expense.

## Scope delta

Adds rule-comparison evidence to the accepted Consumer. The original
procedure, protections and decisions remain in force.

## Assurance path

Ordinary. The work adds an optional procedure with a focused trial and
uses the existing review.
