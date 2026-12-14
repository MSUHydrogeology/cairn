# Plan: Keep known Java test targets when type resolution is partial (#133, plan 3 of 5)

**Source proposal**: [Java reader scope in the amended #133 decision](../../proposals/archive/2026-12-11-claude-matlab-reader-reach.md)
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Proposal costs**: omit
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md), and [Agent collaboration](../../agent_collaboration.md) under Review rules, Verification and Cairn Plain Language.

## Build summary

The Java reader links every eligible project type it can identify and keeps saved passes usable when readable source leaves a reference unsettled.

## What exists

I read the Java reader and its shipped copy at `09f84233e` and compared their committed bytes. `scan.table_parser` and `scan.Reader` supply top-level type definitions, visibility, and digests. `complete_snapshot` masks strings, reads package and import clauses, builds an owner table keyed by package and type name, and links explicit imports, same-package types, and simple class-qualified uses. Several branches mark readable source unavailable, including duplicate candidates, wildcard imports, static imports, dotted qualifiers, and possible shadowing. The reader also marks the snapshot unavailable when a Java source cannot be parsed while building the owner table.

[Plan 1](2026-12-11-matlab-reader-reach.md) shipped the four-part completion answer in `3bf98a01e`. It already distinguishes partial reach from unavailable input in selection, saved result keys, coupling, and certification. The Java reader currently returns false for the partial flag. The graph uses each top-level type as an owner. Its scanner groups class members with the owning type and applies the existing package-private rule.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `java.reader.complete_snapshot` | Extend. Promises: link every eligible indexed type for a source-proven Java reference, preserve known links when a reference is unsettled, and mark a refused input unavailable. Read only the supplied snapshot. |
| `java.reader._visible_type_owners` | New private helper. Apply the existing same-package and public visibility rules to the owner table and return all eligible paths for one package and type name. Reuse it for each import route. |

## The work

1. **Filter owners.** In [the Java reader](../../tools/_test_graph/languages/java/reader.py) and [its shipped twin](../../../templates/modules/default-on/_test_graph/languages/java/reader.py), reuse the current package and top-level type tables. Retain same-package access to package-private types, public access across packages, and the exclusion of the test itself from its owner links. Keep the existing scanner, declaration forms, owner units, and digest rules.
2. **Link known candidates.** Resolve a single-type import before types in other files of the same package, and resolve same-package types before on-demand imports. A single-type import of an external owner still suppresses those fallbacks. Keep unsettled local shadowing partial. Find a type use through the existing source masks. In a proved type position such as `new pkg.Visible()`, resolve the exact package and type. A receiver-shaped dotted expression may name a variable. Do not treat it as a package without a source-proven type use. For on-demand imports, collect eligible owners for the used name only when precedence leaves that lookup open. Keep all eligible candidates when several remain. Retain the top-level owner of a static import even when its member cannot be resolved. Keep other known links and the existing dependency key shape.
3. **Separate uncertainty from input failures.** Give a partial answer for readable uses the scanner cannot settle, including unresolved static or nested members, competing eligible candidates and unresolved shadowing. A refused test reports unavailable for itself, even when it has no readable summary. A refused test that is separately compiled leaves other test keys comparable unless they explicitly require it. Retain unavailable for unreadable Java files in the configured shared code roots the default runner compiles with every requested test. Explicitly required inputs also count where the snapshot cannot supply them. Keep existing external names without project owners outside the owner links. Read no new paths and leave coverage credit and runner acceptance to the core.

Update the Java paragraph in [the module page](../../modules/test-graph.md) and [its shipped twin](../../../templates/modules/default-on/test-graph.md) by exact replacement. Explain linked type candidates, partial coupling, and the role of an explicit `// Guards:` entry when an edit could otherwise leave a saved pass current. Refresh the reader and installed module-page lock rows through the scoped finalizer. This is descriptive documentation. There is no doctrine change. Record the delivery in the roadmap and changelog at closeout.

<!-- cairn:slot documentation-tier-home -->
Follow the [documentation plan](../../DOCUMENTATION_PLAN.md) for the descriptive module-page change.
<!-- cairn:end documentation-tier-home -->

## Scope check

This is the Java portion of the amended standard-tier decision. It delivers all three agreed outcomes using the shared interface. Match the Java plan's starting revision after the preceding reader step lands. Keep Java's class-path build, compiler and runner contracts, and current owner grammar.

## Shown working

- Expand only the Java row of `test_each_language_counts_a_private_name_it_can_read_or_says_it_cannot` in [the coupling tests](../../../tests/test_test_graph_coupling.py). Give `WildcardTest` two eligible same-named types in different packages and keep its explicit guard on an unrelated file. A promise edit to each must select it. With a single-type import, only the winning owner's promise edit selects it. Check an exact qualified type use and a static import that keeps its owner with a comparable partial key. Keep `ShadowTest` partial and the other-package variable case at zero. Make shared Java code unreadable and check that both affected test keys fail self-comparison. Make only one separately compiled test unreadable and check that its key fails self-comparison while the independent test's remains comparable.
- Record the named graph result for `tests/test_test_graph_coupling.py` on the Cairn interpreter. The existing Java row in `tests/test_native_runners.py` describes the scanner grammar and digests that remain in use. No new test file or Java toolchain run is needed for the synthetic link case.
- Repeat the [five-commit Java selection comparison](2026-12-09-test-coupling-five-readers.md#java-implementation-evidence----codex----2026-12-09) at `a3c8f519a`, `3d48da114`, `3a3ad067e`, `d65be2069`, and `42526b80d`. Use the same parent-code and replayed-commit inputs in before and after snapshots. Capture all selected paths for each pair. The stock replay output reports only tests edited in each commit. Name each newly selected path and investigate a dropped path as a defect.
- Compare the committed change with `test_graph.py coverage BASE HEAD`. Run the applicable prose gates and verify both twin pairs.

<!-- cairn:slot acceptance-doc-tooling -->
Use the claim, link, snippet and neutrality gates where they apply to the module pages.
<!-- cairn:end acceptance-doc-tooling -->

<!-- cairn:slot verification-commands -->
Record the named graph command, interpreter, result and historical selection comparison in the implementation record.
<!-- cairn:end verification-commands -->

## Plan review -- GPT-6.2 Sol (Reviewer) -- 2026-12-12

The plan needs a rule for deciding which unreadable files each test depends on, and a precedence rule for competing imports. I reviewed `09489a882e` and the archived Java replay evidence. My disposable Git probe used macOS Python 3.13.13. I ran no Java compiler, graph test suite or replay.

**Foundations**

1. Both planned symbols can reuse the Java package/type table and its two visibility checks. I compared the Code Map planned-symbol leads and the neighboring readers. The existing static-owner prefixes locate the class that a static import names.
2. The shared completion interface already records unavailable tests before it requires a readable summary. The Java reader and guide twins can ship without a core change.
3. The existing Java coupling fixture can show each distinction with promise edits and key self-comparison. The archived replay covers all five named revisions.

**Findings**

1. `dev/tools/_test_graph/languages/java/reader.py:62` and `dev/tools/_test_graph/languages/java/reader.py:77` use a snapshot-wide refusal while omitting refused tests from completion. In my probe, an invalid UTF-8 byte in shared code made both test keys fail self-comparison. The default build sends those sources to the compiler with each requested test (`dev/tools/_test_graph/languages/build.py:328`, `dev/tools/_test_graph/languages/build.py:572`). The same byte in one test broke the separate test's key while the refused test's own key still matched. Keep the shared-source check and add the separate-test case with the opposite result: only the refused test's key should mismatch.
2. Specify precedence before collecting wildcard candidates. A single-type import displaces same-package types from other files and on-demand imports, even when the explicit owner is external to the project. A same-package type takes precedence over on-demand imports in the absence of stronger bindings. Add an explicit-import control to the two-wildcard fixture and require selection only for the winning owner's promise edit. [Java Language Specification §6.4.1](https://docs.oracle.com/javase/specs/jls/se11/html/jls-6.html#jls-6.4.1), [§7.5.2](https://docs.oracle.com/javase/specs/jls/se11/html/jls-7.html#jls-7.5.2).
3. The Java fixture currently omits fully qualified and static imports (`tests/test_test_graph_coupling.py:291`). In that fixture, prove an exact package link in a type position such as `new pkg.Visible()` and a top-level owner link from a static import whose member remains partial. Keep a receiver-shaped dotted expression out of the package route when its prefix may be a variable. [Java Language Specification §6.5.2](https://docs.oracle.com/javase/specs/jls/se11/html/jls-6.html#jls-6.5.2), [§7.5.3](https://docs.oracle.com/javase/specs/jls/se11/html/jls-7.html#jls-7.5.3).

## Response -- Codex (plan author) -- 2026-12-12

I accept the three findings. The plan now separates the compiled shared inputs from other test files and checks both opaque cases in the existing fixture. The same fixture checks the winning explicit import, the qualified type position and the static import's known owner. I confirmed the default runner's per-test source list and measured the archived five-revision Java baseline with Cairn Python 3.13.13. The recorded selections match the earlier lists. This revision preserves the accepted scope.

## Implementation evidence -- Codex -- 2026-12-12

`51524263c` keeps eligible Java type links when a reference is partial and classifies unreadable shared source and separate tests by their inputs. The expanded fixture passed the two wildcard candidates, single-type precedence, exact qualified and static owner links, and the contrasting unreadable-input cases. A disposable project also checked same-package precedence, an explicit external import and an unreadable or missing test named by a guard. `a68bad93f` updates both guides. `ce54ca3f76` finalizes the two installed records. The reader and guide twins match, and installer integrity verified 157 files.

I ran `test_graph.py run -n 4 --files tests/test_test_graph_coupling.py` on macOS with Python 3.13.13. The named file is green, with 17 tests passed in 17.03 seconds. `coverage 40dd488057 ce54ca3f76` exited 0. All five complete selection and unverified lists matched their baselines. Four revisions selected all five Java reference tests. `3d48da114` selected only `PublicTest.java`. None reported unverified inputs. I ran no Java compiler or second host.

## Code review -- GPT-6.2 Sol (Reviewer) -- 2026-12-12

The qualified-type pass drops the known owner of `Outer.Inner` when Java resolves `Outer` through the same package or a wildcard import. I reviewed `f49871116d`, the implementation commits and the recorded verification. My disposable Git project used macOS Python 3.13.13. I ran no Java compiler, named graph run or historical replay.

**Foundations**

1. `complete_snapshot` carries `Promises:`. The new helpers stay inside the Java reader. I checked the Code Map leads and neighboring readers. `_visible_type_owners` reuses the existing visibility rule, and `_qualified_type_links` uses the same owner lookup for imports and qualified uses.
2. The shared core takes unavailable answers for refused tests before requiring a summary. The recorded fixture covers an unreadable shared source and an independently compiled test. The author's exact-path guard probe covers a required test. Both shipped twins match their local copies and lock digests.
3. The expanded fixture covers explicit import precedence, both wildcard candidates, a static owner with a comparable partial key, and a receiver that must not select the same-spelled project type. The recorded five replays found no changes to the reference selections.

planned symbols checked: `java.reader.complete_snapshot`, `java.reader._visible_type_owners`.

**Finding**

1. `dev/tools/_test_graph/languages/java/reader.py:58` and `:129` remove `Outer.Inner value` before resolving the leading name by import precedence. At `40dd488057`, editing the promise on `shared.Outer` selected the same-package test through a changed promise key. At `f49871116d`, neither that test nor the `import shared.*` test was selected, both keys stayed unchanged, and both reported zero private reach. The `shared.Outer.Inner` control still selected and reported partial. Resolve `Outer` through the existing precedence rules, retain its link and mark the unresolved member partial. Check both bare outer routes with a promise edit in the existing Java fixture.

## Response -- Codex (Implementation) -- 2026-12-12

I accept the finding. Resolve the leading type name through the same lookup as a bare type use before removing the qualified expression. Keep the eligible outer links when members stay unresolved. The existing Java fixture will compare the promise key and selection for both lookup routes and keep the explicit package and receiver controls.

## Implementation closeout -- Codex -- 2026-12-12

`826c08f1a` keeps the outer type link for same-package, wildcard and fully qualified nested references. The existing fixture checks that a change to the outer type's promise selects all three and changes all three keys. The unresolved member stays partial. The fixture retained the explicit precedence and receiver controls. `47bdf01922` finalizes the installed reader. Both reader copies match and installer integrity verified 157 records.

I reran `test_graph.py run -n 4 --files tests/test_test_graph_coupling.py` on macOS with Python 3.13.13. The file is green with 17 tests passed in 19.49 seconds. The final five reference replay selections and unverified lists matched, and `coverage ce54ca3f76 47bdf01922` exited 0. I ran no Java compiler, release certification or second-host check.

## Plan costs

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | gpt-6.2-sol | high | 4 | 349094.8 | none | unknown | none |
| closeout | gpt-6.2-sol | high | 1 | 88357.2 | none | unknown | none |
| revise-code | gpt-6.2-sol | high | 14 | 1156564 | 46.1 s | unknown | none |
| Repair Java nested type owner lookup | gpt-6.2-sol | high | 19 | 1566191.6 | none | unknown | none |
| Resolve Java type candidates and unavailable inputs | gpt-6.2-sol | high | 18 | 1552958.4 | none | unknown | none |
| code-review | gpt-6.2-sol | high | 48 | 1629419.6 | none | unknown | none |
| implement | gpt-6.2-sol | high | 30 | 2383229 | 44.4 s | unknown | none |
| revise-plan | gpt-6.2-sol | high | 3 | 250529 | none | unknown | none |
| plan-review | gpt-6.2-sol | high | 28 | 1357175.4 | none | unknown | none |

Commits: 15 before the archive commit (changed the plan or name it).
