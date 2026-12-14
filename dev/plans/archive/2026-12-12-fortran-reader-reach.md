# Plan: Keep Fortran test links when a source reference is unsettled

**Source proposal**: [Reader reach (#133)](../../proposals/archive/2026-12-11-claude-matlab-reader-reach.md)
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Proposal costs**: omit
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md), [Verification](../../agent_collaboration.md#verification)

## Build summary

Keep every known Fortran test link when a module reference is unsettled, and require readable inputs before a saved pass can count.

## What exists

I read the Fortran reader and its graph fixture at `09f84233e`. The interface from `3bf98a01e` lets a reader return both known links and `partial`. `coupling` reports unknown private reach for that test and its saved pass can still count. An unavailable input prevents reuse. Certification already counts partial tests. I ran no Fortran compiler, replay or recorded graph run.

`_base_parse` uses the shared table scanner. `_statements` joins free-form continuation lines, and `_module_facts` supplies case-insensitive member and visibility facts. `complete_snapshot` links `USE`, `ONLY`, renames and a submodule's ancestor. It also follows one supported hop through a public re-export. It records configured root-file dependencies when it finds their module identity. Duplicate owners, possible local shadowing and unsupported syntax currently share the unavailable flag with actual read failures. The existing fixture covers descendants, a local shadow, an ordinary import, a re-export, an unknown module and malformed source. [Fortran reader](../../tools/_test_graph/languages/fortran/reader.py), [shared facts](../../tools/_test_graph/core/facts.py), [coupling fixture](../../../tests/test_test_graph_coupling.py).

**Planned symbols.**

| Symbol | Job |
|---|---|
| `fortran.reader.complete_snapshot` | Extend the existing entry. Promises: link every eligible known module or ancestor member. Keep known links in a partial answer. Mark unreadable required inputs unavailable and preserve root-file dependencies. Open no files and run no code. |
| `fortran.reader._use_entries` | New private helper. Read the existing `USE`, `ONLY` and rename grammar once for test links and one-hop re-exports. Report the unparsed part alongside known names. |

Reuse `_module_facts` as the owner inventory. Keep the existing separation between ordinary `USE` access and the wider access of a descendant submodule. The default compiler and project-build path have no part in this reader change.

## The work

1. **Keep callable owners.** In `dev/tools/_test_graph/languages/fortran/reader.py` and its shipped twin, match names case-insensitively by a Fortran module declaration. Keep public members for ordinary `USE` and source-proven private members for descendants. Keep intrinsic modules and the supplied `cairn_test` harness outside project reach. When a supported statement proves that a local binding shadows a member, omit that member for the statement. When the existing scope checks can only detect a possible collision, keep unrelated links and report partial.
2. **Keep every known candidate.** Filter the owner list to eligible files before resolving `USE` or ancestry. A module in a separately compiled peer test cannot supply ownership by name alone. Retain member links from eligible matching declarations and the known upstream candidates through one supported re-export hop. Keep each module's source visibility distinct. If the summary cannot distinguish same-named members in one file, retain the proven link and report partial. Treat unresolved bindings, unsupported generics, operators and preprocessor fragments as partial. An unknown module name alone does not establish a missing required file.
3. **Keep actual input failures unavailable.** Use the configured setup and default build's tracked `.f90` code-root inputs to identify required shared source. Keep the existing configured setup key. An unreadable default-build shared input prevents reuse for the tests that compile it. A refused standalone test makes that test unavailable and leaves an independent test comparable. A custom build or an unresolved import needs an established required path, such as an explicit guard, to make an affected test unavailable. Use only the existing supplied snapshot bytes and paths. Reuse the setup's current root-file request and key, with no additional source read or header recovery.
4. **Ship both copies.** Update the Fortran reader paragraph in `dev/modules/test-graph.md` and its shipped twin with the new result meanings and `! Guards:` for a target the reader cannot name. Refresh only the changed install lock rows with `install/scaffold.py upgrade --finalize`. No doctrine surface changes.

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

This is plan 5 of 5 in the accepted standard-tier series. The Maintainer widened the proposal with “All languages = equal.” The shared interface is already in `3bf98a01e`. This plan preserves the existing Fortran runner, Mac host rule, configured build inputs, and release rules for unavailable inputs. It uses the accepted source-only model for references the snapshot cannot settle. [Accepted scope](../../proposals/archive/2026-12-11-claude-matlab-reader-reach.md), [plan 1](2026-12-11-matlab-reader-reach.md).

## Shown working

- Expand the Fortran branch of `tests/test_test_graph_coupling.py::test_each_language_counts_a_private_name_it_can_read_or_says_it_cannot`. Give a separate `USE choice, ONLY: alias => available` case two eligible owners and a same-named decoy in a peer test. Check both eligible links, comparable partial keys and exclusion of the decoy. Keep the original shadow control independent and check that its local binding adds no ancestor-member link. Check ordinary `USE` of a public member beside another module in the same file with a private name collision. Keep the known link and require sound visibility, with partial if the summary cannot distinguish the members.
- Keep the access, `ONLY`, re-export and selection assertions. Check unknown or unsettled forms as partial. Refuse a configured setup or an unreadable shared default-build source and require nonmatching keys for the tests that need them. Refuse one standalone test and require a nonmatching key for it and a comparable key for its independent peer. This fixture starts no Fortran compiler.
- Use the recorded six-commit Fortran reference window before and after the change: `dbd6e5d74`, `d1464f1e8`, `ce00477c2`, `dee10eaa4`, `3d48da114`, `ecdf4dca5`. Compare each full selected and unverified set using parent package code and the replayed commit's other inputs. Name each difference. Any dropped known link is a defect. Distinguish loss of a known link from retirement of the old unconditional retry on a now-partial test. [Earlier Fortran replay](2026-12-09-test-coupling-five-readers.md#fortran-implementation-evidence----codex----2026-12-09).
- On Cairn's Python 3.13.13 environment run `python -B dev/tools/test_graph.py run --files tests/test_test_graph_coupling.py` and the committed handoff `coverage BASE HEAD`. Use `select` for the affected-file batch. Compare the reader and guide twins, validate the changed lock, and run the prose gates. The fixture exercises the reader without invoking the native Fortran runner.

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

Use the configured build paths to decide which unreadable inputs prevent reuse, and filter module owners by which files the test can reach. I reviewed `a44ab2bdf3` and probed a disposable Git project with macOS Python 3.13.13. I ran no Fortran compiler, named graph test or historical replay.

**Foundations**

1. `_module_facts` supplies declaration identity. `complete_snapshot` parses `USE` twice, so `_use_entries` can share that grammar. The snapshot already supplies bounded source bytes and the core separates partial from unavailable.
2. Both reader and guide twins match at the reviewed commit. The configured setup key and the runner's default source list supply required paths independently of module lookup.
3. The existing Fortran fixture can carry the controls. The six archived snapshots cover five tests, with all five selected twice, only the public test selected once, and empty selections at the other three. Record the full selected and unverified sets for both sides of the planned replay.

**Findings**

1. `dev/tools/_test_graph/languages/build.py` lines 328–339 and 564–583 compile the tracked code-root sources and setup into each default test. My probe's independent key still matched with a refused shared `.f90` file. The configured root setup already blocked reuse for every test when malformed or absent, and a readable edit selected all tests, through `dev/tools/_test_graph/core/select.py` lines 1949–1979 and 2446–2457. Use these path facts without recovering a header or requesting the setup again. Check that a setup or shared-source refusal blocks every default test, while a refused standalone test blocks its own key and leaves an independent key comparable. For a custom build, require an established input before treating an unresolved import as unavailable.
2. `dev/tools/_test_graph/languages/fortran/reader.py` lines 198–207 and 305–315 admit any matching parsed module. My consumer linked a module from a separate test file that the default build would not compile with it. Filter before counting candidates. Use a same-named module in a separate test as a decoy beside the two eligible owners.
3. Keep the original shadow case independent and check that a proved local binding has no ancestor-member link. The planned duplicate import would make the case partial even if shadow detection vanished. Also check ordinary `USE` of a public member in a file whose other module declares the same name private. The reader flattens both names into one summary at lines 163–173. Preserve the proved links and require sound visibility, or report partial where the existing facts cannot distinguish the members.

## Response -- Codex (plan author) -- 2026-12-12

I accept the three findings. The plan uses the existing setup key and the default build's shared source paths. It filters separately compiled tests out of owner lookup. The existing fixture now specifies separate controls for owner ambiguity, shadowing, mixed module visibility and the unreadable inputs. I checked the six-snapshot baseline with Python 3.13.13 on macOS. The full lists match the earlier Fortran replay. This revision preserves the accepted scope.

## Implementation evidence -- Codex -- 2026-12-12

`68e375e39` keeps eligible module and re-export links in partial results and limits unreadable-input failures to the tests that need the input. The existing coupling fixture checks eligible owners, a separately compiled decoy, local shadows, visibility, and the different effects of unreadable setup, source and test files. Disposable checks also covered separate procedure scopes, a readable setup edit and a custom build with an explicit guard. `9185671be` updates both guides. `d0eaa02e3` finalizes the two changed install records. Both reader and guide pairs match, and installer integrity verified 157 records.

I ran `test_graph.py run -n 4 --files tests/test_test_graph_coupling.py` on macOS with Python 3.13.13. The file is green with 17 tests passed in 26.60 seconds. `coverage 19f1e8f981 d0eaa02e3` and `select 19f1e8f981 d0eaa02e3` both exited 0. The six reference cases matched their complete selected and unverified sets. Two cases selected all five tests, one selected the public test, and three selected none. No case had an unverified input. I ran no Fortran compiler, second host or full graph refresh.

## Code review -- GPT-6.2 Sol (Reviewer) -- 2026-12-12

An ordinary `USE` inside a descendant can produce a false private-reach count, and a custom-build guard can establish an owner that the re-export pass drops. I reviewed `585b01cccf` with the recorded graph result and six replays. I checked both cases in disposable Git projects on macOS Python 3.13.13. I ran no compiler, named graph test or historical replay.

**Foundations**

1. `complete_snapshot` has `Promises:` and the new helpers remain private to the reader. I checked the Code Map leads and neighboring readers for `_ancestor_names` and `_reexports`. They use the existing module and declaration facts, and `_use_entries` shares the import grammar.
2. The fixture checks both eligible owners, excludes the peer decoy, and preserves the mixed-visibility link as partial. The recorded checks distinguish required setup and shared sources from a refused standalone test.
3. Both shipped twins match their local copies and lock digests. The recorded comparison accounts for all six selected and unverified sets.

planned symbols checked: `fortran.reader.complete_snapshot`, `fortran.reader._use_entries`.

**Findings**

1. `fortran/reader.py:251–255` treats only explicit `USE` names as local bindings. In a descendant's procedure, `use binding` makes the public `chosen` from `binding` hide the private ancestor's `chosen`. The graph linked both and `coupling` reported private reach 1. Use the known public imports when resolving the scope. Check the imported link and the absence of a hidden ancestor link alongside the existing shadow control. [Intel Fortran reference on use association](https://www.intel.com/content/www/us/en/docs/fortran-compiler/developer-guide-reference/2026-1/use-association.html).
2. `fortran/reader.py:289` excludes an explicitly guarded upstream outside the default code roots, even when line 356 admits it for a direct `USE` in the same custom build. At `19f1e8f981` both routes linked the upstream member. At `585b01cccf` only the direct control retained it and the re-export reported partial. Apply the same established eligibility to both routes and check the imported member in the custom-build probe.

## Response to code review -- Codex -- 2026-12-12

I accept both findings. The reader will use known public imports for local shadowing and the test's established build inputs for direct imports and re-exports. Check the bare `USE` in the existing fixture and the custom-build re-export in the disposable project. This preserves the original scope.

## Implementation closeout -- Codex -- 2026-12-12

`3e078aafe` fixes both findings. The existing fixture shows that a bare `USE` links the public import and hides the ancestor name. A disposable custom build links the same guarded upstream through direct use and one-hop re-export. Editing that upstream selects both consumers. The independent unguarded test stays partial and its key stays comparable.

I reran `test_graph.py run -n 4 --files tests/test_test_graph_coupling.py` on macOS with Python 3.13.13. The file is green with 17 tests passed in 26.77 seconds. `coverage 949af0cac 5571a006e` exited 0, and all six reference selections and unverified lists matched the baseline again. The reader copies match, and `5571a006e` updated only the reader digest. Installer integrity verified 157 records. I ran no Fortran compiler or second host. Both Fortran findings are closed.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| closeout | gpt-6.2-sol | high | 5 | 80036.4 | none | unknown | none |
| revise-code | gpt-6.2-sol | high | 24 | 570342.4 | 52.7 s | unknown | none |
| Resolve Fortran module and required input reach | gpt-6.2-sol | high | 48 | 2183328.6 | none | unknown | none |
| code-review | gpt-6.2-sol | high | 136 | 5553600.8 | none | unknown | none |
| implement | gpt-6.2-sol | high | 45 | 1501418.6 | 54.1 s | unknown | none |
| revise-plan | gpt-6.2-sol | high | 1 | 104689 | none | unknown | none |
| plan-review | gpt-6.2-sol | high | 42 | 2395340.6 | none | unknown | none |
| archive | gpt-6.2-sol | high | 5 | 94672 | none | unknown | none |

Commits: 15 before the archive commit (changed the plan or name it).
