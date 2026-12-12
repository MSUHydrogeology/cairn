# Plan: Keep known Julia test targets when module resolution is partial (#133, plan 4 of 5)

**Source proposal**: [Julia reader scope in the amended #133 decision](../proposals/archive/2026-12-11-claude-matlab-reader-reach.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Proposal costs**: omit
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md), and [Agent collaboration](../agent_collaboration.md) under Review rules, Verification and Cairn Plain Language.

## Build summary

The Julia reader keeps links to known module owners and allows saved passes to remain current when readable source leaves an include or member unsettled.

## What exists

I read the Julia reader and its shipped copy at `09f84233e` and compared their committed bytes. `_module_facts`, `_visibility` and `summarize` keep a module as one scanner owner and attach qualified member names. `_masked` and `_includes` recognize literal paths and supported `joinpath(@__DIR__, ...)` expressions. `snapshot_sources` requests configured root-file targets and `snapshot_inputs` requests the setup folder's `Project.toml`. The recursive `_included` supplies visible names, definitions and dependency paths, but merges dynamic, cyclic, unsupported, missing and unreadable cases into one flag. `complete_snapshot` also uses that flag for competing owners, unsupported import clauses and nested chains.

[Plan 1](archive/2026-12-11-matlab-reader-reach.md) shipped the four-part completion answer in `3bf98a01e`. The core already handles partial keys, null reach and the certification count. The existing Julia reader returns false for the partial flag.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `julia.reader._included` | Extend the existing recursive helper. Keep its visited paths, scope and definitions and return separate flags for unreadable required inputs and unsettled source. |
| `julia.reader.complete_owners` | Extend. Promises: keep qualified included member and visibility facts under their existing module owner, and report incomplete owner facts when either input or resolution is incomplete. Use only the supplied snapshot. |
| `julia.reader.complete_snapshot` | Extend. Promises: retain module and include links for every eligible owner, report partial links for unsettled readable forms, and report unavailable for refused required source or package metadata. Track existing dependency paths from the supplied snapshot. |

## The work

1. **Filter owners.** In [the Julia reader](../../dev/tools/_test_graph/languages/julia/reader.py) and [its shipped twin](../../templates/modules/default-on/_test_graph/languages/julia/reader.py), reuse `_module_facts`, `_visibility`, and the existing `_includes` parser and include scope. Relative imports use the current file or a source reached through a supported literal include. A project package import keeps the existing identity check against the supplied `Project.toml` name and its expected `src/Name.jl`. Keep the current reader grammar, the module as the owner unit, and its export and public rules.
2. **Link known candidates.** Collect every eligible owner from the existing module and include tables and keep its current whole-module and supported named links. Preserve included dependency paths and members even when another reference in the same test is unsettled. For `Lib.Sub.member`, keep the proved owner link for `Lib` and use only qualified facts the reader already supplies. Leave a nested member partial when the facts stop before it. No nested owner units or digest formats are added.
3. **Separate uncertainty and inputs.** Thread the two flags through `_included` and `complete_snapshot`. Keep `complete_owners` on its existing three-part answer with the combined incomplete bit. Dynamic, cyclic or unsupported source in readable files is partial. A readable package record naming a different project, or a local name whose owner is still unsettled, is partial and retains any existing metadata dependency. A refused test, an absent or refused required literal include, or absent, unreadable or malformed metadata needed to identify a project package stays unavailable. Keep the conservative unreadable-source check for inputs to the module index. The graph still hashes the same authorized source and metadata paths by their existing blob IDs. A computed include supplies no dependency path. Open no files or runtimes and keep the current scope limits for requested paths.

Update the Julia paragraph in [the module page](../modules/test-graph.md) and [its shipped twin](../../templates/modules/default-on/test-graph.md) by exact replacement. Explain that a partial pass may miss edits reached only by a computed name and that a `# Guards:` entry can name that target. Refresh the installed reader and module-page lock rows through the scoped finalizer. This is descriptive documentation. There is no doctrine change. Record the delivery in the roadmap and changelog at closeout.

<!-- cairn:slot documentation-tier-home -->
Follow the [documentation plan](../DOCUMENTATION_PLAN.md) for the descriptive module-page change.
<!-- cairn:end documentation-tier-home -->

## Scope check

This is the Julia portion of the amended standard-tier decision, after the [Java reader step](archive/2026-12-12-java-reader-reach.md). It delivers all three agreed outcomes through the existing shared interface. Keep Julia runtime and depot rules, the tracked metadata boundary, and the owner and saved-key shapes.

## Shown working

- Extend only the Julia row of `test_each_language_counts_a_private_name_it_can_read_or_says_it_cannot` in [the coupling tests](../../tests/test_test_graph_coupling.py). In its existing dynamic-include test, keep one known module route with a literal include and a qualified use through that module. Leave its explicit guard on a different file. Check null reach and `partial:`, an empty self-comparison of the saved key, and selection when the known included source changes. Add a second eligible literal module owner in that fixture and check a promise edit to each owner. Preserve an existing package-metadata edit selecting its consumer. Use the existing readable name mismatch and then refused metadata in that same fixture to show partial versus unavailable, including a failing self-comparison for unreadable metadata. Update the coverage assertion so the partial case no longer supplies an incomplete-input failure. Keep the existing public/private and absent-member controls.
- Record the named graph result for `tests/test_test_graph_coupling.py` on the Cairn interpreter. The existing Julia scanner cases in `tests/test_native_runners.py` and the environment-gated Julia run in `tests/test_reference_model_graph.py` exercise unchanged surfaces. The synthetic source and read-only replay require no Julia depot or native run.
- Repeat the [four-commit Julia selection comparison](archive/2026-12-09-test-coupling-five-readers.md#julia-implementation-evidence----codex----2026-12-09) at `bf8258ba5`, `3d48da114`, `a72757523`, and `496cc04ee`. Use identical parent-code and replayed-commit inputs before and after. Record every selected path per commit, including unchanged test files. Name every new selection and investigate a dropped path as a defect.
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
