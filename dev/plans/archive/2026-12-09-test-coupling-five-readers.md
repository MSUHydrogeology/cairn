# Plan: Complete test coupling for five readers

**Source proposal**: dev/proposals/archive/2026-12-09-claude-test-coupling-in-the-test-graph.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/conventions.md`, `dev/rules/testing.md`

## Build summary

The test graph resolves test-to-code links and reports private reach from source for Fortran, Java, Julia, MATLAB and Rust.

## What exists

The original plan measured and shipped coupling for five other languages. Its review at `29bb5990e` found that the five remaining readers lack facts the source can supply. The review also found incorrect C and C++ reach and a missing refusal in coupling. Those fixes belong to the original plan. This follow-on delivers the outstanding reader work and uses the original plan's incomplete-scan behavior once it lands.

`languages/scan.py` already turns definitions, visibility and parsed links into the facts in `core/facts.py`. Its existing resolver receives only a reference and the importing file's path. `core/select.py` already reads bounded source bytes for the working tree and committed sides, then indexes resolved links by path before inferring test reach. The Rust reference project already tracks `Cargo.toml`, which names its library and entry path. That file enters the graph today as a blob ID. The Rust runner's manifest reader serves committed runs and is tied to HEAD. The graph's bounded snapshot reader is the reusable part for historical analysis. The code-map worker calls `summarize` with fixed settings and one file's bytes, which remains a usable entry point for definition and public facts.

## The work

1. **Establish the baseline and build order.** Read the committed result of the [original coupling plan](2026-12-09-test-coupling-in-the-test-graph.md), including the separate review fixes to the report and scanner. Once this plan is reviewed, reader work confined to unclaimed language files can proceed while [Graph trusts what the project trusts](../2026-12-09-graph-trusts-what-the-project-trusts.md) is underway. Sequence shared selector and fact edits after that plan's overlapping commits and claim releases. Record the new baseline and recheck the shared code before editing. This plan needs no change to `languages/native.py`, `languages/build.py`, or runners. Read the [One reader interface board row](../../PLANNING.md) alongside the [architecture outline plan](../2026-12-09-architecture-outline-and-comparison.md). The outline's step 1 records the committed reader results and can use the existing per-file interface. Its prerequisite is complete after this work and the original plan's remaining review fixes have landed. The later reader-interface proposal and architecture extraction follow their board order. Stage and claim each implementation step before editing, with one commit per reader family and one for the shared facts.

   **Baseline:** `dace4aad6` includes the reviewed plan and the original report fixes at `c35428410` for C/C++ direct includes and unreadable imports. The original review's five-reader finding remains open and this plan addresses it. At this baseline, the graph-trusts work has uncommitted shared selector edits; recheck the committed shared code and claims before step 2.
2. **Give readers the snapshot facts they need.** In `core/select.py`, use the existing listing and bounded read paths to carry explicitly requested regular non-code inputs alongside the source tree. Keep the file's blob ID for identity and change detection. Let the enabled reader request exact paths under existing snapshot scope, and give it the relevant snapshot bytes and source facts when completing links. Missing, unreadable, over-limit or refused inputs yield an unresolved fact. The Rust reader owns package folder and manifest interpretation. The graph owns the reads, index, test list, selection and results. Reuse the resolved import shape in `core/facts.py`, including the exact target file and member where known. Extend `languages/scan.py` and `languages/__init__.py` only as needed to publish and dispatch optional reader work. Keep resolved links available to `core/coverage.py` when it builds an index from precomputed summaries, as well as to coupling and selection. Feed the index each side's own inputs wherever callers previously supplied filtered code alone. Keep today's replay construction of the parent package plus the replayed commit's other files. A manifest outside the package therefore comes from the replayed commit on both sides. The selection path uses the actual sides supplied by its caller. Reader work is bounded and reads only bytes the graph passes. It runs no toolchain and executes no code being inspected.

   Treat each registered metadata path used for resolution as a file dependency of the affected tests. Rust identifies the tests that depend on the manifest and reports that dependency even when the manifest is missing or cannot be interpreted. For each snapshot, add these dependencies to the existing plugin file guards and result-key entries. A comparable input uses its blob ID, an absent input is `unresolved`, and a refused input is `unverified`. A manifest-only edit re-resolves from each side and changes the existing file key for affected tests, so the selector's key comparison picks them and their saved passes no longer apply. The existing unresolved and unverified handling marks affected selection incomplete and prevents reuse of saved evidence. Coupling reports the unavailable answer for a test whose reach depends on that input. The same generic path handles comparable metadata from any reader that registers it.
3. **Implement the five source-based rules.** The listed forms establish the minimum supported cases. Use the existing `public` set for visibility and exact member links for reach. Keep a numeric answer only where the reader can account for relevant uses. A specific unresolved form can produce an unchecked result with its source limitation recorded. An unavailable fact must never become a measured zero. Record unsupported cases with evidence from source during implementation and bring any narrower language outcome to the Maintainer.

   | Reader | Source facts and smallest useful links | Valid case showing private reach |
   | --- | --- | --- |
   | Fortran | Parse module members and case-insensitive visibility from default and named `PUBLIC` and `PRIVATE` statements and declaration attributes. Resolve `USE` of a known module, including `ONLY` and renames, and the ancestor of a declared submodule. | A test in a descendant submodule reaches a private ancestor procedure and a public one. An ordinary external `USE` cannot gain access to the private procedure. |
   | Java | Record package and top-level class identities and `public` visibility. Resolve explicit class imports and unambiguous class names used in a type position in the same package. Include the unnamed package within the project scope. | A same-package test uses a public class and a package-private class. An identical spelling in another package or a local variable contributes no reach. |
   | Julia | Record module members and declared exports and `public` where supported by the source. Follow literal local `include` and named local modules, then explicit imports or module-qualified member use. | A test accesses an exported member and an unexported, non-public member through the linked module. |
   | MATLAB | Keep the existing entry and method visibility facts. Resolve a statically named project class, explicit superclass or callable where source provides its identity. Interpret `private/` access relative to the caller when the production owner is in graph scope. | A subclass test invokes an inherited protected method and a public one. A local function or `Access=private` method is inaccessible from a separate test file. |
   | Rust | Derive the crate name and library entry from `[lib]`, with Cargo's package-name and default-path fallback for a simple local package. Resolve explicit named and grouped `use` and qualified references, plus literal `#[path]` or unambiguous `mod` links. Distinguish unrestricted `pub` from restricted and absent `pub`. | An integration test resolves a public library import through the manifest. A test in a lawfully linked module uses a restricted item and an unrestricted `pub` item. An ordinary separate integration crate cannot reach restricted library items. |

4. **Wire reach and document the limits.** In `core/coupling.py`, consume the existing public facts and resolved links, with a generic unavailable-answer path where needed. Keep declaration reporting, strict mode and the original plan's relevant-source refusal handling. Each language's policy stays in its `reader.py`. The shared reader may expose the context its language rows need to emit facts, including nested definitions, while existing digest and guard ownership behavior remains compatible. Update `dev/modules/test-graph.md` and `templates/modules/default-on/test-graph.md` with covered forms and how to read the unavailable answer.

**File set.** Within `dev/tools/_test_graph/`, the shared paths are `core/select.py`, `core/facts.py`, `core/coupling.py`, `core/coverage.py`, `languages/scan.py` and `languages/__init__.py`. The five language paths are `languages/fortran/reader.py`, `languages/java/reader.py`, `languages/julia/reader.py`, `languages/matlab/reader.py` and `languages/rust/reader.py`. Each changed package file has the identical relative path under `templates/modules/default-on/_test_graph/`. Tests use `tests/test_test_graph_coupling.py` and `tests/test_test_graph_git_reads.py`. Refresh the touched install lock entries in `dev/.cairn/cairn-lock.yml` through the existing finalizer. The doctrine surface is the descriptive module page and its installed twin.

**Promises and guards.** Update the public owners' `Promises:` blocks for snapshot input and replay behavior, pure reader facts, and resolved or unavailable report answers where those contracts change. Name any new cross-module callable publicly and give it a `Promises:` block. Guard those owners from the scoped tests using exact `Guards:` entries. Exercise the graph commands and public reader contracts. Use whole-file guards only where the combined file behavior is what the test verifies, with a stated reason.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
plan's *Scope* must name the doctrine-surface touched (or an explicit
"no doctrine surface").
<!-- cairn:end documentation-tier-home -->

## Scope check

This plan completes the five reader outcomes in the accepted coupling proposal, under the Maintainer's direction, “Expand the reader work in v0.11” and “It's clear to you that the goal of the test_graph work is a language neutral core that does all the real work, and language-specific plugins, right?” The code-map worker can continue consuming per-file public facts from `summarize`. The board tracks the later common reader-interface proposal and the deferred architecture extraction separately. The original plan owns its C and C++ corrections, refusal fix and Python comparison. No independent scientific check was proposed for this reader work.

## Shown working

- Extend the five existing unchecked rows in `tests/test_test_graph_coupling.py` with valid fixtures using the cases above. Check one public and one lawful private reach and a name that belongs to a different owner. Exercise the report's declaration line and verified versus unavailable answer. When a case uses syntax that is easy to get wrong, check it with the corresponding reference toolchain on a supported host or record the independent language evidence and what did not run.
- In `tests/test_test_graph_git_reads.py`, use one public-graph test with the two-snapshot fixture. Change only the Rust manifest's library mapping between the commits and leave an unrelated live manifest. Verify each snapshot's resolved library, selection of a test that depends on the manifest, and a mismatch between that test's saved input key from the first commit and the current key from the second. Preserve the replay rule for a manifest outside package roots, which puts the replayed commit's manifest on both sides. In the same fixture, check that non-regular or malformed input produces incomplete selection and cannot yield current saved evidence, without reading a path outside the snapshot.
- Run the scoped coupling, Git-read, MATLAB-reader and reference CLI checks on the canonical interpreter. Keep the existing graph selection and reference-model graph checks unchanged. For each changed language compare before and after selection across the last 30 commits touching its code, or record the shorter reference-project window and both lists. Name every newly selected test and investigate any dropped test as a defect. Run `coverage BASE HEAD` as the committed handoff comparison and resolve incomplete comparisons. Record which reference-toolchain checks ran, what they measured and which platforms were unavailable. Full graph refresh and certification are separate work.

<!-- cairn:slot acceptance-doc-tooling -->
Run `python tests/check_cairn.py` for the Markdown and claim paths, `python dev/tools/link_check.py` for cross-references, and `python dev/tools/claim_check.py` for this plan. Record failures against the baseline where relevant.
<!-- cairn:end acceptance-doc-tooling -->

<!-- cairn:slot verification-commands -->
Use the canonical Cairn interpreter and the standing scoped verification commands above.
<!-- cairn:end verification-commands -->

## Rust implementation evidence — 2026-12-09

The Rust reader and the requested-root-source interface landed in `3fa90e3da`; `31802569` corrects the report heading when every estimate in a supported language is unavailable. The five-reader plan remains in implementation. The other readers, final documentation, handoff coverage comparison and code review are not complete.

The reader uses the snapshot's Cargo manifest to link supported named and grouped imports and qualified references. It identifies unrestricted `pub` items as public. For a test that lawfully loads a file as a module, it can count a reached `pub(crate)` or `pub(super)` item as private. It follows a literal `#[path]` or an unambiguous `mod` file and resolves enum variants when their owner and variant are established from source. A test's local helper and an unrelated file do not add to its private reach. The generic index exposes only requested configured root-file sources; their existing tree values and Git IDs stay unchanged. The test's root-file dependencies use those IDs.

The reader returns an unavailable answer for forms it cannot establish, including associated functions such as `Thing::new`, ambiguous or shadowed owners, conditional definitions, complex enum forms, macros and unsupported nested paths. This is a source limitation, not a measured zero. The current generic unavailable handling also marks a test's Cargo manifest dependency unverified when the unsupported form is unrelated to the manifest; coverage can consequently name a valid manifest as incomplete. The Rust and shared-interface changes need independent code review, including that limitation. The Rust reader's missing install-lock row remains in the release lock inventory; `3fa90e3da` updated the existing selector and facts rows.

I ran the two public Rust report and snapshot cases in `tests/test_test_graph_git_reads.py` on Python 3.13.13: 2 passed in 13.65 seconds. They check lawful private and public access, root-file source facts and dependency selection, an unrequested root file, coverage and refused source, both committed manifest mappings with an unrelated live manifest, manifest-only selection and result keys, replay-side handling, and malformed-manifest refusal. Rust 1.100.1 compiled the restricted-enum, public-enum and unsupported-associated-function fixtures. The Rust unavailable-heading case and the mixed Python/MATLAB report case passed on Python 3.13.13: 2 passed in 1.78 seconds. I did not run the full graph, certification, Windows or Linux.

I compared the reader before and after the change on the three commits that touch the Rust reference project's source, rebuilding the reference snapshots with their shared cases. Both lists are written here; there were no dropped, newly selected or unverified tests. Let **all five** mean `reference-model/rust/tests/test_benchmark.rs`, `reference-model/rust/tests/test_public.rs`, `reference-model/rust/tests/test_steady.rs`, `reference-model/rust/tests/test_transient.rs` and `reference-model/rust/tests/test_validation.rs`.

| Source commit | Before | After |
|---|---|---|
| `f79836c39` | all five | all five |
| `3d48da114` | none | none |
| `dfdf3bc47` | all five | all five |

## Plan review

Pending independent review.

## Code review

Pending implementation.

## Implementation closeout

The five readers now supply the supported source facts and links recorded in their implementation evidence below. Fortran resolves module visibility, `USE` and descendant ancestry; Java resolves project package and class identities; Julia follows local module includes and public declarations; MATLAB resolves source-proven class and caller-relative access; Rust uses snapshot Cargo metadata and module links. Unsupported or ambiguous cases identified below give an unavailable answer rather than a measured zero. The shared snapshot inputs retain their file identities, select affected tests, and feed result keys and coverage. The per-language reference replay lists and toolchain limits are recorded below.

A further Fortran different-owner check exposed an ancestor false positive: a renamed `USE` member from a different module was counted as a private ancestor member because its remote spelling occurred in the `USE` statement. The correction in `4f653f2e` excludes `USE` declarations from ancestor-use detection. The existing public case now imports `other_entry => other_call`, where `other_call` is also a private ancestor member, and expects one private reach for the actually reached ancestor member. The integrated Python 3.13.13 case passed (1 passed in 3.30 seconds); gfortran accepted the aliased fixture with `-fsyntax-only` on this Mac. The correction needs independent code review with the rest of the work.

The committed family comparison `coverage dace4aad6 2e78a994` exited 1: it reported four new uncovered entries in intervening work, `dev/.cairn/base/dev/modules/README.md`, `dev/.cairn/base/dev/modules/remote.md`, `dev/modules/README.md`, and `dev/tools/_session/environment.py::set_host`, as well as existing repository-wide advisories. The first three belong to module documentation and the last to environment work, outside this reader implementation. The comparison reported callers and guards for the coupling, Git-read, MATLAB-reader and project-trust tests; the first two and project-trust were also changed tests. Output is in `/private/tmp/cairn-five-reader-coverage-2e78.txt` for this session. The later Fortran correction changes only that reader and its already listed coupling fixture; it does not change these comparison claims. No full graph refresh or certification ran.


## Plan costs

Overall coverage is unknown. Recent attribution recovery was partial. 13535 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| archive | gpt-6.2-sol | high | 2 | 37818.4 | none | unknown |
| closeout | gpt-6.2-sol | high | 4 | 90631.6 | none | unknown |
| 3 | gpt-6.2-sol | high | 12 | 176142 | none | unknown |
| 3-fortran-review-fix | gpt-6.1-terra | medium | 16 | 163764.6 | none | unknown |
| code-review | gpt-6.1-terra | medium | 21 | 123024.4 | none | unknown |
| 3-fortran | gpt-6.1-terra | medium | 49 | 437504.4 | none | unknown |
| 4-closeout | gpt-6.1-terra | medium | 23 | 118525.6 | none | unknown |
| 3-julia | gpt-6.1-terra | medium | 130 | 3345281.9 | none | unknown |
| matlab-evidence | gpt-6.1-terra | medium | 9 | 133300.8 | none | unknown |
| matlab | gpt-6.1-terra | medium | 21 | 289844.2 | none | unknown |
| matlab-prototype | gpt-6.1-terra | medium | 69 | 875009.6 | none | unknown |
| board-java | gpt-6.2-sol | high | 32 | 2501887.6 | none | unknown |
| java-evidence | gpt-6.1-terra | medium | 17 | 195295.6 | none | unknown |
| java | gpt-6.1-terra | medium | 42 | 436877.8 | none | unknown |
| 3-rust-record | gpt-6.1-terra | medium | 11 | 472379.1 | none | unknown |
| 3-report-heading | gpt-6.1-terra | medium | 12 | 502065.7 | none | unknown |
| 3-rust-integrate | gpt-6.1-terra | medium | 25 | 1037166.2 | none | unknown |
| 3-rust-enum | gpt-6.1-terra | medium | 26 | 1067308 | none | unknown |
| 3-rust-private | gpt-6.1-terra | medium | 133 | 4739511.4 | none | unknown |
| 3-rust-snapshot | gpt-6.1-terra | medium | 55 | 1005232.1 | none | unknown |
| 2 | gpt-6.1-terra | medium | 196 | 2366297.2 | none | unknown |
| 3-java | gpt-6.1-terra | medium | 14 | 121975.4 | none | unknown |
| 1 | gpt-6.1-terra | medium | 4 | 35185.4 | none | unknown |
| revise plan after review | gpt-6.2-sol | high | 13 | 173515.2 | none | unknown |
| draft plan | gpt-6.2-sol | high | 19 | 266737.6 | none | unknown |
| plan-review | gpt-6.1-terra | medium | 7 | 49744 | none | unknown |

Commits: 18 before the archive commit (changed the plan or name it).

## Plan review -- Codex GPT-6.1 Terra (Internal) -- 2026-12-09

Verdict: **REVISE, small.** The five-reader scope and language-neutral division follow the Maintainer's direction, and the examples distinguish lawful access from matching names. The plan must also account for a manifest-only change selecting affected tests and invalidating their saved evidence.

**Foundations.** (1) `core/select.py` already builds bounded snapshots and indexes reader facts; `languages/scan.py` already supplies the common reader interface, so the plan correctly extends those instead of opening a second reader. (2) The arc includes both snapshot sides, precomputed coverage summaries, twins, documentation and lock updates, but the changed non-code input must also participate in selection and result identity. (3) Keep the existing two-commit manifest case and extend it to change only the manifest; that single public-path case can check both old/new resolution and the selection consequence without a separate private-helper test.

1. **A changed manifest can alter reach without a changed source file.** Step 2 says to retain the blob ID for identity and change detection, but does not say how a `Cargo.toml` change triggers re-resolution, selects the affected tests, and changes their saved input identity. The selector's existing `build_trees` and `build_index` paths distinguish source and data, and its replay counts changes to source roots (`core/select.py`, `build_trees`, `build_index`, and `_replay`). A manifest can change `[lib]` name or path while all Rust files stay the same; a correct report on two explicitly constructed snapshots alone would not prove the selector notices that change or that a saved pass is no longer current. Satisfier: specify that the requested manifest is an input dependency of the affected resolution and its tests, and extend the existing public snapshot/selection check with a manifest-only commit that changes the library mapping and verifies affected selection and result identity. Preserve the stated replay rule for a manifest outside package roots; state what the selector reports when a manifest is unavailable rather than claiming a measured zero. This checks a downstream promise, not the internal representation of a blob ID.

**Scope and sequencing.** I checked the plan against the Maintainer's quoted expanded five-reader scope and language-neutral core direction in its scope check. The plan keeps package interpretation in Rust and graph reads, indexing and selection in the core. The baseline requires the original plan's report fixes, and shared selector edits wait for the overlapping graph-trusts commits and claim releases; the per-reader work can be prepared independently, but any reader that needs the shared interface must wait for it before its complete integration and replay. The outline plan can use the per-file interface only for the facts it supplies; its prerequisite is complete after both plans' stated work lands.

**Cases and testing.** The Fortran descendant, Java same-package, MATLAB subclass and Rust module cases explicitly avoid an inaccessible private member. Julia's module-qualified example checks the proposed export/public convention rather than assuming an unexported name is inaccessible. The public-report fixtures and one snapshot case are proportionate to the promises. The plan rightly requires toolchain or independent language evidence where syntax is uncertain. It also names per-language replay windows and no dropped selections. It does not require a full graph update or extra Security Review.

**Coverage.** I read the plan at `0fbe33a4`, the original review, `dev/rules/testing.md`, and the existing reader, facts, coverage and selector interfaces. I searched for snapshot, resolver and replay mechanisms and checked positive hits in `core/select.py`; I did not execute the fixtures, toolchains, tests or replay, or independently verify all language syntax. The graph-trusts selector has concurrent uncommitted edits, so my selector citations refer to the committed baseline, not that work in progress.

**Briefing for the Maintainer.** The plan delivers the five readers under the expanded direction. The remaining plan change is to make manifest-only dependency changes visible to selection and saved evidence; its cost can be checked in the existing snapshot fixture.

## Java implementation evidence -- Codex -- 2026-12-09

`f639d9f9` adds Java package and top-level type facts, public visibility and links for explicit imports, same-package type positions and unambiguous class-qualified expressions. A possibly shadowed qualified name, project wildcard import or project static import reports an unavailable answer. These limits preserve uncertainty instead of reporting a measured zero.

The public Java coupling case passed in an isolated copy with the committed shared core and Python 3.13.13 (1 passed). It checks public and package-private types, a same-spelled variable in another package, an explicit import, a wildcard import, qualified calls and a shadowed name. The Java toolchain was not run, so the fixture's language syntax was not independently compiled.

The reference-project replay used the five Cairn commits that touch Java source. Before and after selected the same lists: at `3d48da114`, `reference-model/java/tests/PublicTest.java`; at each of `a3c8f519a`, `3a3ad067e`, `d65be2069` and `42526b80d`, `reference-model/java/tests/BenchmarkTest.java`, `reference-model/java/tests/PublicTest.java`, `reference-model/java/tests/SteadyTest.java`, `reference-model/java/tests/TransientTest.java` and `reference-model/java/tests/ValidationTest.java`. No tests were newly selected, dropped or unverified. The paired lists are in `/private/tmp/cairn-java-replay-a2xycg7z/selection-lists.json` for this session. No full graph refresh ran.

## Fortran implementation evidence -- Codex -- 2026-12-09

`079ced4c` adds case-insensitive module member and accessibility facts, source-proven `USE` and ancestor links, and one-hop public re-exports. The configured setup file is indexed only when it is a tracked configured root file; tests that use it register a dependency. The plugin supplies `cairn_test` through its shipped harness. Unknown modules, ambiguous owners, unsupported generic or operator access, unproved re-exports and other unreadable forms give an unavailable answer. A source file containing multiple modules also remains unavailable for reach. These limits require independent code review; an unavailable answer is not a measured zero. There was no existing Fortran reader entry in `dev/.cairn/cairn-lock.yml` to refresh.

On Python 3.13.13, the Fortran public coupling and selection fixture and existing Python report fixture passed (2 passed); the Fortran fixture also passed after adding the malformed-declaration check (1 passed). The fixtures cover lawful descendant access to both a private and a public procedure; named access, data attributes and continuation; ordinary `USE` with `ONLY` and rename; a public use-associated re-export and its upstream selection; and unavailable answers for unknown modules and malformed declarations. The local `/opt/homebrew/bin/gfortran -fsyntax-only` accepted the descendant, continued declaration and import, and re-export examples. It checked syntax, not runtime behavior. Windows and Linux toolchains were not run.

The read-only selection comparison used the six Cairn commits touching the Fortran reference copy and the replay rule's parent code with the commit's other inputs. Before and after produced identical lists. **All five** means `reference-model/fortran/tests/test_benchmark.f90`, `reference-model/fortran/tests/test_public.f90`, `reference-model/fortran/tests/test_steady.f90`, `reference-model/fortran/tests/test_transient.f90`, and `reference-model/fortran/tests/test_validation.f90`.

| Source commit | Before | After |
|---|---|---|
| `dbd6e5d74` | none | none |
| `d1464f1e8` | all five | all five |
| `ce00477c2` | none | none |
| `dee10eaa4` | none | none |
| `3d48da114` | `reference-model/fortran/tests/test_public.f90` | `reference-model/fortran/tests/test_public.f90` |
| `ecdf4dca5` | all five | all five |

No tests were newly selected or dropped in that comparison. I did not run a full graph refresh, certification, or the committed handoff coverage comparison; those remain with the plan's remaining work.

## MATLAB implementation evidence -- Codex -- 2026-12-09

`4dc6ae9b7` links uniquely named source entries, direct superclass methods and caller-relative `private/` functions. Protected superclass methods count as private reach; inaccessible methods, unproved transitive access, changed receivers and dynamic calls report an unavailable answer. A private helper under the tests root is not counted as production reach. These limits do not assert a zero where access is unproved.

On Python 3.13.13, 22 existing MATLAB reader checks and two public coupling cases passed in a disposable copy (24 passed). The public fixture covers public and protected superclass calls, inaccessible private methods, a reassigned receiver, transitive inheritance, and private-folder calls from the parent and another folder. After integration with the Fortran fixture, the two MATLAB cases and the existing Fortran case passed (3 passed). On this Mac, an ARM64 MATLAB R2026a disposable fixture independently confirmed public and protected subclass calls, a parent-folder private function and refusal of a private superclass method. Linux and Windows MATLAB were not run.

The six-commit MATLAB reference replay used the same parent-code comparison as the plan and produced identical before and after selections. **All five** means `reference-model/matlab/tests/testBenchmark.m`, `reference-model/matlab/tests/testPublic.m`, `reference-model/matlab/tests/testSteady.m`, `reference-model/matlab/tests/testTransient.m` and `reference-model/matlab/tests/testValidation.m`.

| Source commit | Before | After |
|---|---|---|
| `2d1aa566f` | all five | all five |
| `e082adbeb` | all five | all five |
| `a19d3cce1` | `reference-model/matlab/tests/testPublic.m` | `reference-model/matlab/tests/testPublic.m` |
| `ee33e72fb` | all five | all five |
| `3d48da114` | none | none |
| `a2958456b` | all five | all five |

No tests were newly selected, dropped or unverified. The paired lists are in `/private/tmp/cairn-matlab-replay-kd6iv5qk/selection-lists.json` for this session. No full graph refresh or certification ran.

## Julia implementation evidence -- Codex -- 2026-12-09

`cdeefc182` links literal local includes, local modules and supported named imports. It records module-qualified members and recognizes `export` and `public` declarations, including declarations and members in included source. The graph completes owner facts on copies of the cached summaries before resolving links. Julia requests `Project.toml` to establish local package identity; changes to included source and metadata select affected tests. Dynamic or missing includes, unsupported definitions, ambiguous or unresolved local modules and unsupported nested qualified uses give an unavailable answer.

On Cairn Python 3.13.13, the integrated Julia public coupling case passed (1 passed in 7.75 seconds). It checks public and private members, an absent member, named import, included module members, unavailable dynamic include, changes to included source and package metadata, and coverage and selection callers. The fixture guards the Julia reader as a whole for its combined report behavior, and `build_index`, `select_tests` and `result_keys` for those graph calls. Julia 1.13.4 on this Mac separately confirmed `export`, `public`, module-body `include`, and local package loading through `Project.toml`. Linux and Windows Julia were not run.

The four-commit Julia reference replay used the plan's parent-code comparison. Before and after each selected the same five tests: `reference-model/julia/test/test_benchmark.jl`, `test_public.jl`, `test_steady.jl`, `test_transient.jl` and `test_validation.jl`, for each of `bf8258ba5`, `3d48da114`, `a72757523` and `496cc04ee`. No tests were newly selected, dropped or unverified. Paired lists are in `/private/tmp/cairn-julia-replay-631ar_8o/selection-lists.json` for this session. No full graph refresh or certification ran.

The committed `coverage cdeefc182^ cdeefc182` comparison exited 0. It listed `tests/test_test_graph_coupling.py` as caller, changed-test and guard; `tests/test_test_graph_git_reads.py`, `tests/test_test_graph_matlab_reader.py` and `tests/test_test_graph_port.py` as caller, guard and import; `tests/test_test_graph_project_trust.py` as caller; and other repository tests as callers and guards. It also printed existing repository-wide advisory invalid headers, uncovered files and unresolved guards. This compares this reader commit only; the plan's final committed handoff comparison remains outstanding.

## Code review -- Codex GPT-6.1 Terra (Internal) -- 2026-12-09

Verdict: **REVISE.** A Fortran local name can be reported as a private ancestor reach. Two repository conventions also need correction.

**Foundations.** The work reuses the graph's bounded snapshot and resolved-link shapes. The graph owns reads and identities; the readers interpret supplied bytes. The installed reader and module-page twins I compared match. The existing public coupling fixture can cover the Fortran correction without a new test file.

1. **A local name is counted as an ancestor member.** `languages/fortran/reader.py:264` collects every word outside `USE` statements, then links a matching ancestor member at line 272. I used the public coupling command with the plan's Fortran module and a descendant whose inner subroutine declares and assigns `integer :: other_call`; `other_call` is also a private ancestor procedure. The report returned `private_reach: 1`, although the local variable shadows that procedure. The `4f653f2e` correction removes the renamed `USE` spelling but does not handle local shadowing. Resolve the local scope or mark the answer unavailable when ownership cannot be established; extend the existing public fixture to distinguish the two owners.
2. **The MATLAB reader adds a rejected parent-counting shape.** `languages/matlab/reader.py:537` nests `posixpath.dirname` calls. `dev/rules/conventions.md` prohibits nested `dirname` calls in tools and templates, and `tests/check_cairn.py:817` detects this shape. Express the caller-relative private-folder comparison without that shape, including its installed twin, and rerun the required prose gate.
3. **Julia calls a private function across modules.** `languages/julia/reader.py:77` and three other sites call `scan._strip`. `dev/rules/conventions.md` requires a cross-module callable to have a public name; the plan also requires a `Promises:` block. Publish the shared operation with its contract and update its callers and twin.

**Scope and evidence.** I read the accepted scope, the five readers, shared snapshot and coupling changes, public fixtures, family evidence and the Fortran correction. I checked the changed reader and shared-file twins and the module pages for byte equality. I ran the temporary Fortran public-command probe described above on Python 3.13.13; I did not retain it. The earlier Python comparison is in commit `9fdae7b2a`: it compared 144 common tests after accounting for distinct-name counting and undefined targets, and recorded ten old-only tests outside the graph root. I read the focused family results and the exported-repository check in `969e531b2`; I did not rerun those checks, the replay windows, toolchains, full graph, certification, Windows or Linux. The handoff coverage comparison reports four new uncovered entries from other work; its recorded exit 1 is not a passing comparison. I did not independently reproduce that comparison. I did not independently prove every unsupported syntax is refused.

**Briefing for the Maintainer.** The implementation supplies the planned snapshot interface and five reader paths, with the recorded language limits. The Fortran count needs an ownership correction or an unavailable answer, and the two convention findings need the named code changes. The remaining uncertainty is the unexercised forms and platforms above.

## Implementation response to code review — 2026-12-09

1. `7c99e5d6a` reports an unavailable answer when a local declaration, dummy argument, procedure or assignment leaves Fortran ancestor ownership ambiguous. The existing public coupling case now checks a local variable named like an ancestor procedure and still checks a separate lawful ancestor call. The focused case passed on Python 3.13.13, and gfortran accepted the shadowing fixture.
2. `79a0b971c` names the MATLAB `private` directory and its owning folder explicitly. It keeps the caller-relative comparison and its installed twin. The scoped MATLAB subclass and private-folder case passed.
3. `79a0b971c` gives Julia's shared scanner call the public name `source_lines`, adds its `Promises:` declaration and names it in the coupling guard. The Julia and MATLAB checks together passed in 8.34 seconds on Python 3.13.13.

I ran `test_graph.py coverage 902ab9182 79a0b971c` on the committed review corrections. It exited 0 and named the changed coupling fixture. The earlier family-wide comparison at `2e78a994` still records its four unrelated uncovereds and exit 1. The final corrections leave the reader plan's compared selection scope unchanged. The prose check no longer reports the MATLAB paths. It still reports two parent-count findings in the separate remote tool and its twin. I did not run the full graph, release certification or other hosts.
