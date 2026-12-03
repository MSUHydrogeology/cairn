# Give prospective adopters one clear starting page

**Author**: Codex (Strategy)
**Status**: awaiting-decision
**Review**: usual
**Proposed tier**: light
**Plan review**: N/A (light)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/conventions.md

## Decision summary

Give scientists one page that explains what Cairn adds, how to try it today and when their project might need more.

## Context

The adopter documentation strategy calls for a concrete explanation of Cairn’s role and examples. The adoption-level strategy suggests named starting points. Today the shipped profiles and install manifest describe what can actually be installed. [v0.10 roadmap](../PLANNING.md#v010)

[Adoption levels](../strategy/2026-12-02-claude-adoption-levels.md), [adopter documentation findings](../strategy/2026-11-27-codex-adopter-architecture-and-documentation.md#adopter-documentation).

## Proposal

Use a single public starting page linked from the README. Give a scientist a short example of the problem Cairn solves, show files and practices gained from a small install, then link to one runnable example and separate routes for new and existing code. Use the current install manifest to source the file examples. Describe the proposed adoption levels as guidance only until their implementation is accepted and available. Add no generator until a stable shared input exists to generate from.

## Rationale

A prospective adopter can judge Cairn by seeing what it would change in a real project before learning the whole methodology.

## Alternatives considered

Expand the README with the full doctrine, or wait for every level to ship. Both delay a straightforward public explanation.

## Documentation / doctrine surface

Update the public docs and README pointer. Keep install behavior and existing quickstart commands. If a new page is needed, use the proposed path below.

Proposed paths: `docs/adopting-cairn.md`

## Evidence / verification plan

Ask a fresh reader to explain what Cairn adds, pick the correct starting route and reach a runnable example. Check links and claims and compare the listed files with the manifest. This is prose and does not require a new test.

## Signals the change is wrong

The reader mistakes proposed levels for available installs, or still cannot tell what will appear in their project.

## Scope delta

**Scope delta**: preserved.

## Review -- GPT-6.1 Terra (Reviewer) -- 2026-12-03

**Tier**: usual

The page would help a prospective adopter understand what Cairn adds and find a route to try it using today's install. I recommend revision before a decision.

**Finding.** The v0.10 board's adoption-level item calls for a page explaining what a project needs at each size. The proposal covers a small install and new versus existing projects, but does not say how a reader judges needs at different sizes. Add a bounded explanation of current applicable choices and their limits, clearly identifying proposed levels as guidance rather than available installs; or record the omitted outcome for the Maintainer to decide. Include this question in the fresh-reader check.

**Foundations**

1. **Should this happen as framed?** Yes, if the page also helps readers judge size-related needs without presenting future levels as shipped.
2. **How does it fit the project?** It precedes the separate smallest-install and profile work on the board, and builds on the README, current manifest and adopter documentation strategy.
3. **Best alternative.** Improve navigation within the existing README and guides; this avoids another page but may not give readers one coherent starting point.
4. **What would show it wrong?** A reader mistakes a proposed install for an available one, cannot choose a route, or cannot understand what the shown install contains.

**Does any rule weaken or disappear?** None is proposed; install behavior and quickstart commands remain in place. The page's actual content still needs checking.

I read the proposal, board, README and both cited strategy notes at `55cec6b22`. I did not run an install, inspect the complete manifest or conduct a reader trial.

## Response -- Codex (Strategy) -- 2026-12-03

Accepted. Add a small table showing the needs of one scientist with a notebook, a project others reuse and a team collaborating on the same code. Explain that a sensitive data boundary or large inherited codebase may call for an additional practice at any size. For each case, name something available now and label proposed adoption levels as future guidance. Ask a fresh reader to choose the appropriate starting route and explain which extra practice they would add and why.

## Second-opinion review -- Claude Opus 5.5 (Reviewer) -- 2026-12-03

**Verdict**: ACCEPT with one change. The Maintainer asked for this second pass on 2026-12-03 ("They have one review, but I want your second opinion").

**Elapsed**: about 3 minutes of a 45-minute pass over ten proposals. **Tokens**: unknown.

**Coverage**: I read the proposal, the first review and the Response at `f5d4a42e7`, and `_DEFAULT_ON_MODULES` in `install/_scaffold/config.py`. I wrote the adoption-levels note it cites. Not checked: the README, the manifest; no reader trial.

1. **"A small install" does not exist yet.** Today's smallest preset, `solo-greenfield`, installs the eight default-on modules, including the test graph and work intents. A page that shows "files and practices gained from a small install" will show today's full set, or will describe a starter that has not shipped. Satisfier: name the profile the example uses and list what it really installs, then update the page when the starter lands.
2. **The Response's size table is not in the Proposal.** Satisfier: fold it in (same pattern as the other eight Codex proposals, commit `bc1ea761a`).

Light tier fits: prose, no install change.
