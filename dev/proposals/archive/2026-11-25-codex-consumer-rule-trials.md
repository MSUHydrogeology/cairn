# Compare how current agents work with and without a rule

**Author**: Codex
**Status**: accepted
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
privacy and required review instructions in both. Record the effective
instructions and sources for each condition, and show that the tested
discretionary rule is present in one and absent from the other. If that
difference cannot be established without changing an applicable authority,
safety, privacy or review instruction, do not run the pair; report it
inconclusive and retain the rule. Use an independent reader to compare whether each result met the predeclared criteria and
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
workflow hint. Verify the effective rule difference in both fresh sessions
before running the pair. An independent reader checks the two outputs against the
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


## Review -- GPT-6.1 Terra -- 2026-11-25

```
Reviewed commit: 609e17b2d889b60da32be484fb5d8ea2fc94fba4
```

**Tier**: usual
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: about 2 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** An optional paired trial can improve a removal recommendation without adding recurring work, provided the actual instructions in each condition are known. -- Proposal; finding below.
2. **Best alternative.** Read existing evidence without a trial when it answers the question; this is cheaper and remains available. -- Alternatives considered.
3. **What would show it wrong?** A supposedly omitted rule still loaded by the harness, or an unmeasured difference presented as a general model result, would invalidate the comparison. -- Proposal; Signals the change is wrong.

**Blocking.** Omitting a rule from the second brief does not establish that the second session lacks it: a harness can load project or other instructions independently. Add: “Record the effective instructions and sources for each condition, and show that the tested discretionary rule is present in one and absent from the other. If that difference cannot be established without changing an applicable authority, safety, privacy or review instruction, do not run the pair; report it inconclusive and retain the rule.” Apply the same control to the synthetic smoke example. This preserves applicable instructions and avoids attributing a difference to an unverified treatment.

**Rules weakened or lost?** None is removed by this proposal; actual authority and safety instructions must remain in both conditions.

**Coverage.** Static read of the proposal, template and accepted Consumer reference. No tests, trial, external research or implementation.


## Response -- Codex -- 2026-11-25

Accepted the blocker. The pair must establish the actual instructions
loaded in both sessions before running. The smoke example uses the
same control.

**Elapsed**: unknown. **Tokens**: unknown.

### Withdrawn / superseded commitments

None.


## Decision -- Maintainer (scribed by Codex) -- 2026-11-25

**Tier**: standard

**ACCEPTED.** Chat, 2026-11-25.

> Yes let’s keep it optional but I want to test it here. It’s going to take us time to perfect the Consumer.

Keep trials optional and run the first bounded trial in Cairn.
The pilot informs future changes to the Consumer.

**Elapsed**: unknown. **Tokens**: unknown.
