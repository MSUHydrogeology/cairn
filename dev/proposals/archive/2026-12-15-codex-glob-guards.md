# Let a guard name the files a test checks with a glob

**Author**: Codex (Strategy)
**Status**: accepted
**Tier**: standard, with one Security Review of the protected-test changes at plan stage
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: proposal usual 60e0b3be5 (Codex GPT-6, 2026-12-15)
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md), [Working agreements](../../rules/working-agreements.md)

## Decision summary

Let every test language use path patterns such as `templates/**/*.md` to guard matching files as the project changes.

Retire trailing-slash guards and replace the reason `folder` with `inventory`. The pattern says which files count. The reason says why the test needs them. The Maintainer approved the corresponding selection changes and one plan-stage Security Review limited to protected guard changes. Keep the graph’s existing rules for changes to each matched file.

## Context

The [release sweep](../../release/evidence/v0.11.1-sweeps-2026-12-14.md#c--promises-guards-and-outcomes) found six tests with folder guards broader than their checks. [The link test](../../../tests/contract/test_cairn_prefix_links.py) reads Markdown. [The security lint test](../../../tests/test_security_lint.py) checks Python scan coverage and runs Bandit. Both guard all of `templates/`. A new Markdown guide should reach the link test without selecting the Python scan through this guard. A newly shipped Python tool should do the reverse.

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
- Start a pattern with a literal directory. The 240-character limit and restrictions on leading or trailing dots apply to the declaration itself. Match case exactly on every host. Reject absolute paths, parent traversal, malformed stars, unsupported pattern syntax and wildcards in symbol or `Calls:` entries. Keep literal paths, dotted names and member guards working as today.
- Match only paths the graph already admits. Do not reapply declaration spelling rules to matched names. Stars include leading dots. Thus `templates/**/*.md` includes the [README under .cairn](../../../templates/core/dev/.cairn/README.md) and would also match a file named `.hidden.md` under templates. Existing exclusions and link checks still apply.
- Every pattern must describe the collection the test checks. Keep `document`, `program`, `copy` and `computed-load`. Use `inventory` when the assertion checks which paths exist, for example the [module roster](../../../tests/test_module_roster.py) checking `templates/modules/*/*.md`. Prefer a function or exact path for a single subject. Copying setup alone still earns no guard.
- Reasons stay explanatory. An inventory guard can still select its test on a matching content edit. Making labels change selection would make a mistaken label capable of hiding an edit. For a test that also reads contents, give the applicable content reason.

**One shared decision.** Readers extract the declaration. Use the shared [declaration grammar](../../tools/_source_analysis/scan.py) and one language-independent matcher in the graph core. Resolve each distinct pattern against each side’s graph inputs separately, without scanning the working disk. Reuse the existing whole-file handling for each match. Selection, lookup, coverage and saved result keys must agree on the members. Keep the pattern visible in diagnostics. A plugin needing concrete paths, including [MATLAB](../../tools/_test_graph/languages/matlab/runner.py), uses the same matches and retains its origin checks.

A new match, deletion or rename changes the set, including the first and last match. An empty set is valid and visible in coverage. Unreadable inputs keep the existing refusal behavior. No expansion of configured inputs, extra caller depth, new results format or forced full rerun. Refresh the shared reader facts version when the stored declarations change.

**Migration.** Replace every live trailing-slash guard in Cairn, including examples and fixtures, in this delivery. Check each assertion before narrowing. Preserve a complete collection with `dir/**` when genuinely needed. For a narrower check use its pattern or precise existing owners. Keep all independent security checks. Record which changes stop selecting each affected test and why.

For adopters, show the old path, test and replacement in the upgrade instructions and graph diagnostics. Change both the guard and its reason. The project owns its tests. Never rewrite them automatically. An old or malformed pattern must give an actionable error for the affected test before a pass can be saved or reused. No silent fallback or permanent second spelling.

## Rationale

The [guard index](../../tools/_test_graph/core/guards.py) already connects a folder to individual paths. The [result keys](../../tools/_test_graph/core/keys.py) already record whole-file inputs. Sharing the matching rule avoids maintaining a different wildcard language in each plugin. The costs are a one-time migration, matching work on each comparison and maintaining consistent diagnostics.

## Alternatives considered

Keeping broad folders repeats unrelated work. Listing today’s files misses tomorrow’s additions. A full shell pattern language adds escaping and platform differences. Treating `inventory` as a names-only mode would introduce a second type of saved input.

## Documentation / doctrine surface

Update the local and shipped testing rules, [test author guidance](../../../tests/README.md#label-whole-file-guards), test graph guides, Sweep C in the release process, [Testing](../../../docs/testing.md), [Upgrade](../../../install/UPGRADE.md) and Unreleased. Keep the rule in the testing layer and examples in the guides. Update shipped code twins and lock records together. No installer behavior or general lifecycle change.

## Evidence / verification plan

Extend the [existing folder selection check](../../../tests/unit/test_test_graph_select.py) to compare a matching edit with an unrelated edit, including a nested path. Use disposable trees for empty sets, renames, retired spelling and saved-pass reuse. Compare results to explicit file guards where the literal spelling is valid. Add a dotfile and a file under a hidden directory in the disposable tree. Check that both match and change the saved key while an excluded path does neither. Check one native route against the same choices. Use existing reference models for language evidence. Inspect the affected protected guards and preserve their checks. Run coverage and only the selector’s applicable files through the graph. Check prose, twins and installed integrity. I ran no permanent tests for this proposal.

## Signals the change is wrong

A matching addition leaves a stale pass green. A nonmember changes the key through the glob. A host, language, report or runner sees different matches. An old guard disappears silently. Any of these requires correction before migration.

## Scope delta

Preserved. No accepted scope has been removed.

## Review outcomes

1. Taken. The proposal separates declaration limits from matching and adds a check for hidden paths. Nine of the 75 tracked Markdown templates at `5b7b1bfa2` sit below dot-prefixed directories. A matcher that skipped them would drop real inputs.

## Decision -- Maintainer -- 2026-12-15

**Tier**: standard

**ACCEPTED.** The Maintainer authorized one plan-stage Security Review limited to the protected guard changes.

> "Accept at standard tier and authorize the focused review"
