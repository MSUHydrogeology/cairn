# Add an optional name argument to `greet`

**Author**: Maintainer
**Status**: accepted
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-05-22
**Reviews**: proposal usual 3f1c2a9b7 (Reviewer, 2026-05-22)
**Rules that apply**: bright lines only

## Decision summary

Let `greet` say hello to a named person, keeping "world" as the default.

> This is a deliberately tiny, illustrative proposal for the `examples/minimal/` walkthrough. It shows the *shape* of a Cairn record at the smallest scale, after its review was folded in. Its commit IDs are placeholders: no real review, Decision or commit occurred. See the example `README.md` for the narrated trace.

## Context

The toy `greet` CLI always greets `"world"`. A user asked to greet a named person.

## Proposal

Add an optional `name` argument, `greet(name="world")`, returning `"Hello, <name>!"`. The CLI passes `sys.argv[1]` through when present and ignores any further arguments. The change lands with a test covering the default and the named case.

## Alternatives considered

* **Do nothing.** The user keeps editing the source to change the name.
* **A required argument.** Breaks every existing call; rejected.

## Evidence / verification plan

`test_greet.py` checks that `greet()` still returns `"Hello, world!"` and that `greet("Ada")` returns `"Hello, Ada!"`.

## Signals the change is wrong

Any existing caller of `greet()` gets a different greeting.

## Review outcomes

1. Taken: the Proposal says the CLI uses the first argument and ignores any others; the review asked what `python greet.py Ada Lovelace` prints.

## Decision -- Maintainer -- 2026-05-22

**Tier**: light

**ACCEPTED.** The Maintainer's words, verbatim:

> "I accept the proposal at light tier"

## Implementation verification -- Agent -- 2026-05-22

Commit `8d2e41c07` added the `name` argument to `greet.py` and its two checks to `test_greet.py`. `python -m pytest test_greet.py` passed both checks, and `python greet.py Ada` printed `Hello, Ada!`. A separate commit, after this record, archived the proposal.
