# Plan: Keep Rust test links when a source reference is unsettled

**Source proposal**: [Reader reach (#133)](../../proposals/archive/2026-12-11-claude-matlab-reader-reach.md)
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Proposal costs**: omit
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md), [Verification](../../agent_collaboration.md#verification)

## Build summary

Keep every known Rust test link when a source reference is unsettled, and require readable source and manifest inputs before a saved pass can count.

## What exists

I read the Rust reader and its two graph fixtures at `09f84233e`. The interface from `3bf98a01e` separates `unavailable` from `partial`. An unavailable input prevents reuse of a saved pass. A partial test has unknown private reach in `coupling` and its saved pass can still count. The core already counts partial tests at certification.

The Rust reader uses `scan.table_parser`, `scan.join_relative`, `snapshot_inputs` and `snapshot_sources` to work from supplied bytes. `complete_snapshot` reads the package manifest, resolves named and grouped `use` imports and local `mod` files, and uses `_enum_variants` to prove paths like `Error::Balance`. It treats two matching module files, `#[cfg]` (conditional compilation), and `Thing::new()` as unavailable. It has enough information to keep some links in those cases. I checked a gap with a disposable snapshot on Python 3.13.13. A valid manifest selected an unparseable library, but `demo::shown()` yielded an empty self-mismatch from `result_keys`. The library path existed and its owner was unreadable. I ran no Cargo or recorded graph run. [Rust reader](../../tools/_test_graph/languages/rust/reader.py), [shared facts](../../tools/_test_graph/core/facts.py), [snapshot checks](../../../tests/test_test_graph_git_reads.py).

**Planned symbols.**

| Symbol | Job |
|---|---|
| `rust.reader.complete_snapshot` | Extend the existing entry. Promises: link every callable owner named by the supplied Rust sources. Keep known links in a partial answer. Mark unreadable required inputs unavailable and retain their dependency paths. Open no files and run no code. |
| `rust.reader._module_paths` | New private helper. Collect bounded candidate paths and aliases from the existing literal `#[path]` and `mod` forms for root-file requests and test links. Reuse `scan.join_relative`. |

Reuse the existing scanner, visibility rules and `_enum_variants`. The scanner already supplies the comment-free text and item spans that conditional candidates need. A Cargo resolver or a Rust parser would add more policy than the reader needs.

## The work

1. **Keep callable owners.** In `dev/tools/_test_graph/languages/rust/reader.py` and its shipped twin, retain unrestricted `pub` for external crate use and the current source-proven access rules for modules included inside a test. Keep public enum variants. Exclude external access to `pub(crate)` and other restricted entries, and omit a project link for an external dependency with no project owner. A same-spelled local does not by itself give the test private reach into another file.
2. **Keep every known candidate.** Resolve a named or grouped reference against each eligible local module candidate when test source names more than one path for an alias or both conventional module files exist. Keep the public or lawfully reachable member links for each readable candidate. Use an eligible type link for `Thing::new()` and keep unrelated links. Conditional attributes can leave the active definition unknown even when the candidate set is known. Keep those links and report partial when the reader cannot establish the binding or visibility. Apply the same rule to unsupported associated items, macros and nested paths. Continue using the current enum check for paths it settles.
3. **Keep required inputs available for comparison.** Keep the manifest dependency on every Rust test, including a test whose source was refused before the owner summaries were built. The core accepts that test's completion record. A missing, refused, malformed or unsupported manifest, missing or refused selected library source, or unavailable unconditional module path remains unavailable. Preserve dependency paths for required inputs and readable candidates that supplied links. A conditional candidate whose activation the reader cannot establish is partial when its file is missing or unreadable. Leave that candidate out of required dependencies so it cannot make the key nonmatching on its own. Keep the known links from other candidates. An unreadable required input takes precedence over a partial reference. Keep the existing snapshot path boundary.
4. **Ship both copies.** Update the Rust reader paragraph in `dev/modules/test-graph.md` and its shipped twin with the new result meanings and `// Guards:` for a target a reader cannot name. Refresh only the changed install lock rows with `install/scaffold.py upgrade --finalize`. No doctrine surface changes.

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

This is plan 2 of 5 in the accepted standard-tier series. The Maintainer widened the proposal with “All languages = equal.” The shared interface is already in `3bf98a01e`. Cargo lock and source-origin checks, host eligibility, release rules and dependency handling for unavailable inputs remain the existing contracts. Conditional compilation stays Cargo's job. [Accepted scope](../../proposals/archive/2026-12-11-claude-matlab-reader-reach.md), [plan 1](2026-12-11-matlab-reader-reach.md).

## Shown working

- In `tests/test_test_graph_git_reads.py::test_rust_report_counts_only_lawful_private_module_reach`, keep the lawful reach, opaque root-file refusal and strict-report assertions. The existing `Thing::new()` case keeps its type link and gains `partial:` with null private reach. Show its saved key compares to itself and that it no longer makes coverage incomplete. Run `test_rust_manifest_uses_each_snapshot_and_invalidates_saved_evidence` unchanged for manifest swaps, historical isolation and malformed-input refusal.
- Use one disposable project to check conditional and required inputs. Put two readable literal `#[path]` files under distinct `#[cfg]` branches of one alias. Both own a called member. Check both links and show each linked root-file edit selects the test. Remove one conditional path and check that the other stays linked and the partial key self-matches. Declare the same missing path unconditionally and check unavailable and a key mismatch. Restore the paths and refuse only the library named by the manifest. A test using `demo::shown()` must report unavailable and its key must fail to match itself. Refuse the test source too and check that its key still names the manifest and fails to match itself.
- Replay the Rust reference package before and after the reader change at `f79836c39`, `3d48da114` and `dfdf3bc47`. The archived replay and the new baseline select all five tests on the first and last commits and none on `3d48da114`, with zero unverified paths. Compare each full selected and unverified set with parent package code and the replayed commit's other inputs. Name each difference and investigate any lost known link. [Earlier Rust replay](2026-12-09-test-coupling-five-readers.md#rust-implementation-evidence--2026-12-09).
- On Cairn's Python 3.13.13 environment run `python -B dev/tools/test_graph.py run --files tests/test_test_graph_git_reads.py` and the committed handoff `coverage BASE HEAD`. Use `select` for the affected-file batch. Compare the reader and guide twins, validate the changed lock, and run the prose gates. The fixture exercises the reader without invoking Cargo.

<!-- cairn:slot acceptance-doc-tooling -->
  Cairn's doc surface is mostly hand-authored Markdown read on GitHub;
  the doc tooling is drift-prevention, not generation:
  - **Snippet-sync** — `python dev/tools/sync_doc_snippets.py` pulls
    fenced blocks from runnable example sources into docs; update the
    source, then run the sync (never hand-edit a synced block).
  - **Prose-integrity gate** — `python tests/check_cairn.py` resolves
    every internal Markdown link / anchor and every claim-path; it is
    the doc smoke for any Markdown change.
  - **Link check** — `python dev/tools/link_check.py` for the broader
    cross-reference sweep.
  There is no schema-render generator; a plan that introduces one names
  its source + render command here.
  <!-- cairn:end acceptance-doc-tooling -->

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates for prose. Keep canonical runtimes and standing project checks in their
existing homes.


<!-- cairn:end verification-commands -->

## Plan review -- GPT-6.2 Sol (Reviewer) -- 2026-12-12

The plan needs a rule for when a conditional module path becomes a required input. I reviewed `36ca100e9`. In a disposable project on macOS Python 3.13.13, I reproduced the gap for `demo::shown()`. When the reader refused the library named in the manifest, the key still compared equal to itself and `coupling` gave no `unavailable:` line. The readable control also had a comparable key. I ran no Cargo, graph test run or replay.

**Foundations**

1. `_module_paths` can replace the repeated literal `#[path]` scan in `_snapshot_source_paths` and `complete_snapshot`. I checked both planned symbols against the `code_map.py --planned` leads and nearby readers. Reuse `scan.join_relative` and `_enum_variants`.
2. The shared index already feeds selection, saved keys, `coupling` and `coverage`. Follow the planned twin and lock updates. The existing manifest-swap fixture checks each snapshot separately.
3. The two existing fixtures and one disposable project suffice. In the access fixture, a promise edit on `Thing` can show that `Thing::new()` still selects the partial test.

**Findings**

1. The conditional fixture has two readable paths. A missing path reported as a dependency adds an `unresolved` entry even when the reader returns partial (`dev/tools/_test_graph/core/select.py:2666`). Add a variant with one readable candidate and one missing path whose activation the reader cannot establish. Keep the readable link and show that the partial key compares equal to itself. Leave the missing candidate out of required dependencies. Declare that same missing path unconditionally and require `unavailable:` and a key mismatch.
2. A refused test disappears from the current completion loop (`dev/tools/_test_graph/languages/rust/reader.py:237`). In the same probe, a refused test had a comparable key and no manifest entry. Include that variant and require both the manifest dependency and a non-empty self-mismatch. The core already accepts dependency records before looking up the readable test summary.
3. The [archived Rust implementation evidence](2026-12-09-test-coupling-five-readers.md#rust-implementation-evidence--2026-12-09) gives the earlier replay lists. Both sides selected all five reference tests at `f79836c39` and `dfdf3bc47` and none at `3d48da114`, with no unverified tests. Cite that baseline and use the same three revisions.

## Response -- Codex (plan author) -- 2026-12-12

I accept all three findings. The work and disposable probe distinguish a missing conditional candidate from the same path named unconditionally. The probe covers an unreadable test and its manifest key as well as the unreadable library. The existing `Thing::new()` row will also show a linked promise edit selecting the partial test. I measured the three historical selections with current Cairn Python 3.13.13, using the parent code and the replayed commit's other inputs. They match the archived lists. This revision preserves the accepted scope.

## Implementation evidence -- Codex -- 2026-12-12

`22eecddd0` retains readable Rust candidates when a reference is partial, refuses reuse for unreadable required inputs and keeps the Cargo manifest in a refused test's key. `d6d973ae9` updates both guides. `2711b76bca` finalizes the two installed records. The reader and guide twins match, and installer integrity verified 157 records.

The disposable selector probe linked both readable conditional root files. Editing either selected the test. With a missing or unreadable optional root file, the other link stayed and the key remained comparable. The public coupling check used the same missing ordinary source path in conditional and unconditional declarations. It reported partial for the first and unavailable for the second. The configured-root file presence rule still applies. The probe also invalidated a qualified-use key when the selected library was unreadable and kept an invalidating Cargo manifest entry when the test was unreadable.

I ran `test_graph.py run -n 4 --files tests/test_test_graph_git_reads.py` on macOS with Python 3.13.13. All 27 tests passed in 19.44 seconds and the named file is green. `coverage 9abf18cba 2711b76bca` and `select 9abf18cba 2711b76bca` exited 0. The complete selections matched before and after at all three reference revisions. The first and last selected all five test files, and `3d48da114` selected zero. No fixture path was unverified. I ran no Cargo, whole-graph refresh, certification or second-host check.

## Code review -- GPT-6.2 Sol (Reviewer) -- 2026-12-12

Required Rust inputs can be absent from the saved-result key, and a nested import can report zero private reach even though the reader cannot settle it. I reviewed `7abf5809af` and the recorded graph run and three replays. Both shipped twins match. I used a disposable Git project on macOS Python 3.13.13 to check the cases below. I ran no Cargo, named graph run or replay.

**Foundations**

1. `snapshot_sources` and `complete_snapshot` carry `Promises:`. All new private helpers stay in the reader. The shared scanner, path join and existing enum check remain in use.
2. I compared `_bounded_parse`, `_member_facts`, `_module_links` and `_nested_partial` with the nearby readers and the Code Map leads. The Rust visibility and path rules are distinct. `_bounded_parse` repeats the type and size checks in `scan.decode`; `_parse` already uses those checks on supplied snapshot inputs.
3. The revised fixture preserves lawful visibility and strict-report checks. `Thing::new()` now counts as partial and keeps the selection and key link. The recorded optional-path probe and manifest-swap fixture cover their planned cases.

planned symbols checked: `rust.reader.complete_snapshot`, `rust.reader._module_paths`.

**Findings**

1. `dev/tools/_test_graph/languages/rust/reader.py:351` and `dev/tools/_test_graph/languages/rust/reader.py:368` omit `plugin:file:src/lib.rs` when the selected library is unreadable and `plugin:file:tests/absent.rs` for a missing unconditional literal path. Both cases report unavailable and fail key self-comparison. The early library exit also drops the link to `helper` in the fixture's readable `local.rs`. Retain the exact required paths and continue resolving local declarations when the test source is readable.
2. `dev/tools/_test_graph/languages/rust/reader.py:292` and `dev/tools/_test_graph/languages/rust/reader.py:309` skip the `{` in `use demo::widget::{shown};`. The probe kept the public `widget` owner and a comparable key. `coupling` printed `private_reach: 0`. Recognize the unsettled group, keep the owner and comparable key, and report partial with null private reach.

## Response -- Codex (Implementation) -- 2026-12-12

1. I accept the missing input paths and local link. Record the exact required path when it cannot be read, and continue resolving local declarations when the test is readable. Preserve the existing key for readable ordinary source.
2. I accept the incomplete nested group. Preserve the known owner and comparable key while reporting partial. A disposable probe will check the two findings alongside the existing graph fixture.

## Implementation closeout -- Codex -- 2026-12-12

`337fa8561` keeps exact missing or unreadable required paths in Rust result keys and retains readable local links when the selected library is unavailable. A nested brace import keeps its known owner and reports partial. One disposable project checked both review findings, comparable partial keys for a missing optional path, and the existing key shape for readable ordinary source. `28e6daf7b7` finalizes the installed reader. Both copies match, and installer integrity verified 157 records.

I reran `test_graph.py run -n 4 --files tests/test_test_graph_git_reads.py` with Python 3.13.13 on macOS. All 27 tests passed in 19.51 seconds and the file is green. The final three reference replays match the baseline, including the unverified lists. `coverage 2711b76bca 28e6daf7b7` exited 0. I ran no Cargo, certification or second-host check.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| closeout | gpt-6.2-sol | high | 3 | 224923 | none | unknown | none |
| revise-code | gpt-6.2-sol | high | 17 | 1222486.4 | 45.5 s | unknown | none |
| Repair Rust required path and nested group evidence | gpt-6.2-sol | high | 19 | 1424057.2 | none | unknown | none |
| Implement Rust links and required input classification | gpt-6.2-sol | high | 22 | 1571312 | none | unknown | none |
| code-review | gpt-6.2-sol | high | 53 | 1780137.8 | none | unknown | none |
| implement | gpt-6.2-sol | high | 37 | 2655218.6 | 47.8 s | unknown | none |
| revise-plan | gpt-6.2-sol | high | 3 | 218924 | none | unknown | none |
| plan-review | gpt-6.2-sol | high | 25 | 1369215.8 | none | unknown | none |
| archive | gpt-6.2-sol | high | 5 | 378339.4 | none | unknown | none |

Commits: 15 before the archive commit (changed the plan or name it).
