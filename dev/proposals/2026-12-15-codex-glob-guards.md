# Let a guard name the files a test checks with a glob

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Proposed tier**: standard, with one Security Review of the protected-test changes at plan stage
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: none yet
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md), [Working agreements](../rules/working-agreements.md)

## Decision summary

Let every test language use path patterns such as `templates/**/*.md` to guard matching files as the project changes.

Retire trailing-slash guards and replace the reason `folder` with `inventory`. The pattern says which files count. The reason says why the test needs them. Approve the corresponding selection changes and one plan-stage Security Review covering protected guards. Keep the graph’s existing rules for changes to each matched file.

## Context

The [release sweep](../release/evidence/v0.11.1-sweeps-2026-12-14.md#c--promises-guards-and-outcomes) found six tests with folder guards broader than their checks. [The link test](../../tests/contract/test_cairn_prefix_links.py) reads Markdown. [The security lint test](../../tests/test_security_lint.py) checks Python scan coverage and runs Bandit. Both guard all of `templates/`. A new Markdown guide should reach the link test without selecting the Python scan through this guard. A newly shipped Python tool should do the reverse.

At `5b7b1bfa2` I counted 287 tracked template files with `git ls-files`, including 75 Markdown and 186 Python files. I found 17 `folder` reason lines in 15 test modules. Those are source counts. I have no timing measurement.

## Proposal

Use a repository-relative glob, a pattern matched against complete paths with forward slashes. For example, the link test would declare

```text
Guards:
- templates/**/*.md

Whole-file guard reasons:
templates/**/*.md — document
```

- `*` matches zero or more characters within a path component. A whole component `**` matches zero or more directory levels. Thus `templates/*.md` stays at one level, `templates/**/*.md` includes that level and every deeper one, and `templates/**` includes every file below that folder.
- Use a literal directory prefix. Match case and dotfiles consistently on every host. Keep existing path limits. Reject absolute paths, parent traversal, malformed stars, unsupported pattern syntax and wildcards in symbol or `Calls:` entries. Keep literal paths, dotted names and member guards working as today.
- Every pattern must describe the collection the test checks. Keep `document`, `program`, `copy` and `computed-load`. Use `inventory` when the assertion checks which paths exist, for example the [module roster](../../tests/test_module_roster.py). Prefer a function or exact path for a single subject. Copying setup alone still earns no guard.
- Reasons stay explanatory. An inventory guard can still select its test on a matching content edit. Making labels change selection would make a mistaken label capable of hiding an edit. For a test that also reads contents, give the applicable content reason.

**One shared decision.** Readers extract the declaration. Use the shared [declaration grammar](../tools/_source_analysis/scan.py) and one language-independent matcher in the graph core. Resolve each distinct pattern against each side’s graph inputs separately, without scanning the working disk. Reuse the existing whole-file handling for each match. Selection, lookup, coverage and saved result keys must agree on the members. Keep the pattern visible in diagnostics. A plugin needing concrete paths, including [MATLAB](../tools/_test_graph/languages/matlab/runner.py), uses the same matches and retains its origin checks.

A new match, deletion or rename changes the set, including the first and last match. An empty set is valid and visible in coverage. Unreadable inputs keep the existing refusal behavior. No expansion of configured inputs, extra caller depth, new results format or forced full rerun. Refresh the shared reader facts version when the stored declarations change.

**Migration.** Replace every live trailing-slash guard in Cairn, including examples and fixtures, in this delivery. Check each assertion before narrowing. Preserve a complete collection with `dir/**` when genuinely needed. For a narrower check use its pattern or precise existing owners. Keep all independent security checks. Record which changes stop selecting each affected test and why.

For adopters, show the old path, test and replacement in the upgrade instructions and graph diagnostics. Change both the guard and its reason. The project owns its tests. Never rewrite them automatically. An old or malformed pattern must give an actionable error for the affected test before a pass can be saved or reused. No silent fallback or permanent second spelling.

## Rationale

The [guard index](../tools/_test_graph/core/guards.py) already connects a folder to individual paths. The [result keys](../tools/_test_graph/core/keys.py) already record whole-file inputs. Sharing the matching rule avoids maintaining a different wildcard language in each plugin. The costs are a one-time migration, matching work on each comparison and maintaining consistent diagnostics.

## Alternatives considered

Keeping broad folders repeats unrelated work. Listing today’s files misses tomorrow’s additions. A full shell pattern language adds escaping and platform differences. Treating `inventory` as a names-only mode would introduce a second type of saved input.

## Documentation / doctrine surface

Update the local and shipped testing rules, test graph guides, Sweep C in the release process, [Testing](../../docs/testing.md), [Upgrade](../../install/UPGRADE.md) and Unreleased. Keep the rule in the testing layer and examples in the guides. Update shipped code twins and lock records together. No installer behavior or general lifecycle change.

## Evidence / verification plan

Extend the [existing folder selection check](../../tests/unit/test_test_graph_select.py) to compare a matching edit with an unrelated edit, including a nested path. Use disposable trees for empty sets, renames, retired spelling and saved-pass reuse. Compare results to explicit file guards on each side. Check one native route against the same choices. Use existing reference models for language evidence. Inspect the affected protected guards and preserve their checks. Run coverage and only the selector’s applicable files through the graph. Check prose, twins and installed integrity. I ran no permanent tests for this proposal.

## Signals the change is wrong

A matching addition leaves a stale pass green. A nonmember changes the key through the glob. A host, language, report or runner sees different matches. An old guard disappears silently. Any of these requires correction before migration.

## Scope delta

Preserved. No accepted scope has been removed.

## Review -- Codex GPT-6 (independent Proposal Reviewer) -- 2026-12-15

**Finding — Dotfiles and path limits conflict.** The proposal says patterns match dotfiles while retaining existing path limits. `dev/tools/_source_analysis/scan.py:63` rejects declaration path components that start or end with a dot. A pattern such as `templates/**/*.md` could therefore match a tracked `.hidden.md` even though that file cannot be named as a literal guard. Specify whether the existing limits govern pattern spelling, matched paths, or both, and add an example and a check for a dotfile under a guarded directory. This closes the ambiguity without choosing a policy for the Maintainer.

**Foundations**

1. **Should this happen as framed?** Narrower collections address the named mismatch between folder guards and tests that read only one type of file. The proposal also preserves collection membership changes in saved results.
2. **How does it fit the project?** The shared grammar and core guard index are existing places for declaration and resolution. `dev/tools/_test_graph/core/keys.py:133` currently hashes folder members, so changing membership and result keys together matters.
3. **Best alternative.** Keep the current folder guards. That avoids migration but retains selection for unrelated changes and does not express the intended collection precisely.
4. **What would show it wrong?** A matching new file leaves a saved pass reusable, a nonmatching file changes the pattern's key, or one reader sees a different membership from selection.

**Coverage:** I read the proposal, applicable review and testing rules, the declaration grammar, and the guard and result-key paths. I did not inventory every migration site, run graph tests, or verify native language routes; those remain implementation checks. I did not perform the separately proposed plan-stage Security Review.
