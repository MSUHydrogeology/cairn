# Report missing promises and guards in the test graph

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/testing.md, dev/rules/conventions.md

## Decision summary

Extend the test graph's read-only coverage report to flag missing file and public-symbol promises, possible shared contracts, private declarations, and promises with no explicit test guard.

## Context

`python -B dev/tools/test_graph.py coverage --current` reports unguarded declarations it can already see. A function or file with no declaration cannot appear there as an unguarded promise. The Maintainer asked to check “not just functional files, but functional symbols (not private ones). Also, check that private functions don't have promises.” The December 3 board snapshot recorded 93 unguarded declarations and a rough count of 8 of 114 code-root Python files and 56 of 159 shipped and rule Markdown pages without declarations. These were different inventories. The plan should establish a baseline using the rules below. [Roadmap](../../PLANNING.md#v010)

## Proposal

Extend `coverage --current` using the existing tracked roots, source parser, declaration index and guard resolver. Report four actionable groups: functional file missing its promise, public functional symbol missing its promise, private symbol with a promise, and declaration owner without a resolved explicit guard. Keep incomplete inspection visible. Keep the current tree comparison and test selection behavior.

A functional file provides shipped or maintained behavior, such as a Python entry point, a live rule, or a template that establishes adopter behavior. Deliberation records, history and empty package markers carry no separate file promise. Use the configured roots and existing install mapping where needed to distinguish intended inputs from unrelated files. Report ambiguous classifications for review before asserting complete coverage. A functional file's promise describes its role as a file. It does not stand in for its public symbols.

Use the graph's existing qualified-name and export analysis for public functions, methods, and classes with their own contract. Include a language hook such as a constructor when callers rely on its behavior. Skip nested implementation helpers and avoid requiring another promise on an alias that resolves to its owning definition. A private symbol has a private name or lives inside a private owner. Private promises are findings for the developer to route to the public owner while preserving the behavior and its guard.

Use the current guard resolver for coverage by owner. Show when a whole-file or folder guard supplies the link, so a reader can check whether its scope is justified. A resolved guard shows which named test can be inspected. It cannot establish that assertions cover every sentence in an owner's promise. Keep that judgment with the test author and reviewer. Add no promise naming scheme.

Start as an advisory. Report findings without changing the current exit behavior for complete inspection. Do not change test selection, saved results, test run limits, or release gates. The later decision about which findings should block work can use the report's actual gaps and false positives.

## Rationale

The current report tells developers where a written promise lacks a guard. A missing-declaration inventory also shows where Cairn has left behavior unstated and where a private detail has acquired a public-looking contract.

## Alternatives considered

A stand-alone scanner would duplicate source parsing and guard resolution. Enforcing a clean report at once would block work before Cairn has sampled what the report classifies as functional.

## Documentation / doctrine surface

Use `dev/tools/test_graph_coverage.py` and the existing graph entry point, with their installed twins under `templates/modules/default-on/` when changed. Explain the result categories in `dev/rules/testing.md` and the existing test graph usage documentation. Keep this advisory local to normal coverage use. Governing instructions and certification requirements keep their current meaning.

## Evidence / verification plan

Extend the existing public coverage fixture in `tests/test_test_graph_port.py`. Show a missing file declaration, a missing public symbol, a private promise, and an unguarded declaration. Include a resolved guard and import-only mention, a justified file guard, a re-export, and incomplete inspection. Check a maintained Markdown input and an excluded deliberation record. Verify the advisory launches no tests or writes, the installed copies match, and a small selection comparison picks the same test list. Run the report once on Cairn to record the initial categories and sample ambiguous findings. No whole-graph test run.

## Signals the change is wrong

It silently drops unreadable work, reports private helpers as needing public promises, credits imports as explicit guards, or changes which tests the graph runs.

## Scope delta

**Scope delta**: preserved.

## Review -- Codex (Reviewer) -- 2026-12-03

**Tier**: usual

The advisory report addresses a real gap, but its classification rules need reconciliation before a decision. I read the committed proposal, the testing and conventions rules, and the graph's declaration and guard code. I did not run tests or measure the current inventory.

**Finding 1:** The proposal says every public functional symbol needs its own promise, while `dev/rules/testing.md` says a module-level list can own a shared contract. The report could label a correctly shared contract as missing and direct developers to duplicate it. Resolve this by defining how a shared module contract is represented in the report, or explicitly proposing the rule change and its consequences. Add a fixture with a shared contract and two public callables.

**Finding 2:** The proposal includes a constructor when callers rely on it, but defines a private symbol as one with a private name. `__init__` begins with an underscore, while `dev/tools/test_graph.py` `_is_public` treats double-underscore language hooks as public. The same constructor could therefore be both missing a promise and wrongly declaring a private promise. Specify the language-hook exception consistently for both categories and check a promised constructor and a private method in the fixture.

**Foundations**:

1. **Should this happen as framed?** An advisory inventory can expose missing declarations without changing certification. Its classification needs the two clarifications above to avoid misleading users.
2. **How does it fit the project?** It reuses the graph and leaves selection and release gates unchanged. The current testing rule permits a shared module contract, so the report must account for it.
3. **Best alternative.** Keep the existing declaration-only report and review omissions by hand. That avoids classification machinery but does not inventory missing declarations.
4. **What would show it wrong?** Unreadable inputs disappear, import mentions count as explicit guards, or unchanged graph inputs select a different test list. The proposed verification addresses these cases; classification accuracy across the full inventory remains unmeasured.

**Does any rule weaken or disappear?** The proposal says governing instructions and certification keep their meaning. Its per-symbol requirement conflicts with the existing shared-contract option as described in finding 1; the resolution must make that effect explicit.

## Response -- Codex (Strategy) -- 2026-12-03

Accepted both findings. A module-level declaration can still own a shared contract. When a public symbol has no declaration of its own and a module-level declaration may cover it, mark it for shared-contract review. The developer checks whether the module promise actually states what callers rely on. Where it does, keep one declaration and its guard. Where no existing declaration covers the symbol, add the missing promise. The tool does not infer that every public symbol shares the module promise, and this advisory introduces no marker or naming scheme.

Use the graph's existing convention for Python special methods. A callable such as `__init__` can be public when callers rely on its behavior and its enclosing owner is public. An ordinary underscore-prefixed name or a member of a private owner stays private. Test a shared module declaration serving two public callables, a callable with no applicable declaration, a public constructor with a promise and an ordinary private method with a promise. Leave selection and certification unchanged.

## Decision -- Maintainer -- 2026-12-03

**Tier**: standard

**ACCEPTED.** Maintainer, in chat responding to the seven-proposal decision list:

> I accept these proposals as well.

Scribed by Codex.
