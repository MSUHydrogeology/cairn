# Plan: Keep known Java test targets when type resolution is partial (#133, plan 3 of 5)

**Source proposal**: [Java reader scope in the amended #133 decision](../proposals/archive/2026-12-11-claude-matlab-reader-reach.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Proposal costs**: omit
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md), and [Agent collaboration](../agent_collaboration.md) under Review rules, Verification and Cairn Plain Language.

## Build summary

The Java reader links every eligible project type it can identify and keeps saved passes usable when readable source leaves a reference unsettled.

## What exists

I read the Java reader and its shipped copy at `09f84233e` and compared their committed bytes. `scan.table_parser` and `scan.Reader` supply top-level type definitions, visibility, and digests. `complete_snapshot` masks strings, reads package and import clauses, builds an owner table keyed by package and type name, and links explicit imports, same-package types, and simple class-qualified uses. Several branches mark readable source unavailable, including duplicate candidates, wildcard imports, static imports, dotted qualifiers, and possible shadowing. The reader also marks the snapshot unavailable when a Java source cannot be parsed while building the owner table.

[Plan 1](archive/2026-12-11-matlab-reader-reach.md) shipped the four-part completion answer in `3bf98a01e`. It already distinguishes partial reach from unavailable input in selection, saved result keys, coupling, and certification. The Java reader currently returns false for the partial flag. The graph uses each top-level type as an owner. Its scanner groups class members with the owning type and applies the existing package-private rule.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `java.reader.complete_snapshot` | Extend. Promises: link every eligible indexed type for a source-proven Java reference, preserve known links when a reference is unsettled, and mark a refused input unavailable. Read only the supplied snapshot. |
| `java.reader._visible_type_owners` | New private helper. Apply the existing same-package and public visibility rules to the owner table and return all eligible paths for one package and type name. Reuse it for each import route. |

## The work

1. **Filter owners.** In [the Java reader](../../dev/tools/_test_graph/languages/java/reader.py) and [its shipped twin](../../templates/modules/default-on/_test_graph/languages/java/reader.py), reuse the current package and top-level type tables. Retain same-package access to package-private types, public access across packages, and the exclusion of the test itself from its owner links. Keep the existing scanner, declaration forms, owner units, and digest rules.
2. **Link known candidates.** Keep explicit import and same-package links. Find a documented type use or qualifier through the current source masks and type-position checks. Resolve a proved fully qualified use by its exact package and type. For an ordinary wildcard import, consider eligible types of that package whose names the accepted use spells. If several eligible files own a name, keep each target. When a static import proves a project top-level owner, retain the class link. The scanner still does not resolve individual static or nested members. Keep known links from the other references in the file. Preserve the file/type links and existing dependency key shape.
3. **Separate uncertainty.** Give a partial answer for readable uses the scanner still cannot settle, such as unsupported nested or static access or an unresolved shadowed qualifier. Preserve uncertainty when competing candidates leave the actual reach unknown, even as the reader links each candidate. Retain unavailable for a refused test or an input the existing Java source scan cannot read. Keep the conservative check for unreadable Java sources in the owner snapshot. Package declarations and companion top-level types cannot be inferred from a pathname. Existing external names without a project owner add no links. Read no new paths and leave coverage credit and runner acceptance to the core.

Update the Java paragraph in [the module page](../modules/test-graph.md) and [its shipped twin](../../templates/modules/default-on/test-graph.md) by exact replacement. Explain linked type candidates, partial coupling, and the role of an explicit `// Guards:` entry when an edit could otherwise leave a saved pass current. Refresh the reader and installed module-page lock rows through the scoped finalizer. This is descriptive documentation. There is no doctrine change. Record the delivery in the roadmap and changelog at closeout.

<!-- cairn:slot documentation-tier-home -->
Follow the [documentation plan](../DOCUMENTATION_PLAN.md) for the descriptive module-page change.
<!-- cairn:end documentation-tier-home -->

## Scope check

This is the Java portion of the amended standard-tier decision. It delivers all three agreed outcomes using the shared interface. Match the Java plan's starting revision after the preceding reader step lands. Keep Java's class-path build, compiler and runner contracts, and current owner grammar.

## Shown working

- Expand only the Java row of `test_each_language_counts_a_private_name_it_can_read_or_says_it_cannot` in [the coupling tests](../../tests/test_test_graph_coupling.py). Give `WildcardTest` two eligible same-named types in different packages and keep its explicit guard on an unrelated file. A promise edit to each owner must select it. Use the existing `ShadowTest` to check null reach, a `partial:` line, and an empty `key_mismatch(key, key)`. Keep the other-package variable case at zero. At the end of the same fixture, replace one required Java source with unreadable bytes and check that its importing test reports unavailable and its key does not match itself.
- Record the named graph result for `tests/test_test_graph_coupling.py` on the Cairn interpreter. The existing Java row in `tests/test_native_runners.py` describes the scanner grammar and digests that remain in use. No new test file or Java toolchain run is needed for the synthetic link case.
- Repeat the [five-commit Java selection comparison](archive/2026-12-09-test-coupling-five-readers.md#java-implementation-evidence----codex----2026-12-09) at `a3c8f519a`, `3d48da114`, `3a3ad067e`, `d65be2069`, and `42526b80d`. Use the same parent-code and replayed-commit inputs in before and after snapshots. Capture all selected paths for each pair. The stock replay output reports only tests edited in each commit. Name each newly selected path and investigate a dropped path as a defect.
- Compare the committed change with `test_graph.py coverage BASE HEAD`. Run the applicable prose gates and verify both twin pairs.

<!-- cairn:slot acceptance-doc-tooling -->
Use the claim, link, snippet and neutrality gates where they apply to the module pages.
<!-- cairn:end acceptance-doc-tooling -->

<!-- cairn:slot verification-commands -->
Record the named graph command, interpreter, result and historical selection comparison in the implementation record.
<!-- cairn:end verification-commands -->

## Plan review -- <reviewer> -- <YYYY-MM-DD>

## Code review -- <reviewer> -- <YYYY-MM-DD>

Record the planned symbols checked and the evidence for selection and saved-key behavior.

## Implementation closeout -- <agent> -- <YYYY-MM-DD>

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
