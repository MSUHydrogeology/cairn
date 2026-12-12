# Plan: Keep Fortran test links when a source reference is unsettled

**Source proposal**: [Reader reach (#133)](../proposals/archive/2026-12-11-claude-matlab-reader-reach.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Proposal costs**: omit
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md), [Verification](../agent_collaboration.md#verification)

## Build summary

Keep every known Fortran test link when a module reference is unsettled, and require readable inputs before a saved pass can count.

## What exists

I read the Fortran reader and its graph fixture at `09f84233e`. The interface from `3bf98a01e` lets a reader return both known links and `partial`. `coupling` reports unknown private reach for that test and its saved pass can still count. An unavailable input prevents reuse. Certification already counts partial tests. I ran no Fortran compiler, replay or recorded graph run.

`_base_parse` uses the shared table scanner. `_statements` joins free-form continuation lines, and `_module_facts` supplies case-insensitive member and visibility facts. `complete_snapshot` links `USE`, `ONLY`, renames and a submodule's ancestor. It also follows one supported hop through a public re-export. It records configured root-file dependencies when it finds their module identity. Duplicate owners, possible local shadowing and unsupported syntax currently share the unavailable flag with actual read failures. The existing fixture covers descendants, a local shadow, an ordinary import, a re-export, an unknown module and malformed source. [Fortran reader](../../dev/tools/_test_graph/languages/fortran/reader.py), [shared facts](../../dev/tools/_test_graph/core/facts.py), [coupling fixture](../../tests/test_test_graph_coupling.py).

**Planned symbols.**

| Symbol | Job |
|---|---|
| `fortran.reader.complete_snapshot` | Extend the existing entry. Promises: link every eligible known module or ancestor member. Keep known links in a partial answer. Mark unreadable required inputs unavailable and preserve root-file dependencies. Open no files and run no code. |
| `fortran.reader._use_entries` | New private helper. Read the existing `USE`, `ONLY` and rename grammar once for test links and one-hop re-exports. Report the unparsed part alongside known names. |
| `fortran.reader.snapshot_inputs` | Use the existing optional snapshot entry if needed to classify a refused root setup. Promises: request only the configured setup when it is a configured root file, and open no files. |

Reuse `_module_facts` as the owner inventory. Keep the existing separation between ordinary `USE` access and the wider access of a descendant submodule. The default compiler and project-build path have no part in this reader change.

## The work

1. **Keep callable owners.** In `dev/tools/_test_graph/languages/fortran/reader.py` and its shipped twin, match names case-insensitively by a Fortran module declaration. Keep public members for ordinary `USE` and source-proven private members for descendants. Keep intrinsic modules and the supplied `cairn_test` harness outside project reach. When a supported statement proves that a local binding shadows a member, omit that member for the statement. When the existing scope checks can only detect a possible collision, keep unrelated links and report partial.
2. **Keep every known candidate.** Iterate the current owner lists for `USE` and ancestor references. Retain eligible member links from every readable matching declaration, and the known upstream candidates through one supported re-export hop. Keep each module's visibility facts distinct even when a file holds multiple modules. If the source cannot settle which binding, visibility or private reach applies, report partial with those known links. Mark unsupported generics, operators, preprocessor fragments and an external module with no established project owner partial. A plain unknown name is insufficient evidence of a missing project file.
3. **Keep actual input failures unavailable.** An unreadable test or tracked required source stays unavailable. Check the declared guard or module identity already supplied by the snapshot before classifying an unknown owner. Use bounded bytes to recover a readable module header when the full source is refused. Keep configured root-file dependencies even when the source is refused. The core already binds setup through `_plugin_test_guards` and `_add_plugin_keys`. If `snapshot_sources` leaves a refused configured root setup out of completion's source map, request bytes for that same path through the existing `snapshot_inputs` hook to classify its reach. A module's identity comes from its declaration.
4. **Ship both copies.** Update the Fortran reader paragraph in `dev/modules/test-graph.md` and its shipped twin with the new result meanings and `! Guards:` for a target the reader cannot name. Refresh only the changed install lock rows with `install/scaffold.py upgrade --finalize`. No doctrine surface changes.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
plan's *Scope* must name the doctrine-surface touched (or an explicit
"no doctrine surface").
<!-- cairn:end documentation-tier-home -->

## Scope check

This is plan 5 of 5 in the accepted standard-tier series. The Maintainer widened the proposal with “All languages = equal.” The shared interface is already in `3bf98a01e`. This plan preserves the existing Fortran runner, Mac host rule, configured build inputs, and release rules for unavailable inputs. It uses the accepted source-only model for references the snapshot cannot settle. [Accepted scope](../proposals/archive/2026-12-11-claude-matlab-reader-reach.md), [plan 1](archive/2026-12-11-matlab-reader-reach.md).

## Shown working

- Expand the Fortran branch of `tests/test_test_graph_coupling.py::test_each_language_counts_a_private_name_it_can_read_or_says_it_cannot` once. Add `USE choice, ONLY: alias => available` and `CALL alias()` to the existing local-shadow case. Supply two readable files declaring `module choice` with a public `available`. Check both owner links through `build_index`, retain null private reach and `partial:`, and show that its key compares to itself. This fixture supplies two source candidates for one module name and starts no compiler.
- Keep the existing access, `ONLY`, re-export and selection assertions. For its unknown-module and readable but unresolved re-export cases, require `partial:`. In its existing malformed guarded owner case, require `unavailable:` and a non-empty self-mismatch. Keep the verified private count of the descendant and the zero count of the ordinary external `USE`.
- Use the recorded six-commit Fortran reference window before and after the change: `dbd6e5d74`, `d1464f1e8`, `ce00477c2`, `dee10eaa4`, `3d48da114`, `ecdf4dca5`. Compare each full selected and unverified set using parent package code and the replayed commit's other inputs. Name each difference. Any dropped known link is a defect. Distinguish loss of a known link from retirement of the old unconditional retry on a now-partial test. [Earlier Fortran replay](archive/2026-12-09-test-coupling-five-readers.md#fortran-implementation-evidence----codex----2026-12-09).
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

## Plan review -- <reviewer> -- <YYYY-MM-DD>

One review of the plan. Say what you did, what did not work, and what would fix
it. The review is its findings and gives no verdict; the author answers each
finding and moves the plan on. A review is about 300 words of the reviewer's own
text.

**Foundations** (one line each):

1. **What already exists?** <check the planned symbols list against code that already does this, or part of it>
2. **Is the arc complete?** <what else has to change for this to work end to end: callers, twins, shipped copies, documents>
3. **Is there a simpler set of changes, including fewer tests?** <one that delivers the same thing>

A plan review does not reopen whether the idea should happen.

## Code review -- <reviewer> -- <YYYY-MM-DD>

One review of the code, in the same form. Does every new or changed public function carry a `Promises:` block, and is any function or method called from outside its module, file or class (not counting tests) still named private?

Compare the symbols actually added with the planned symbols list. For each
unplanned symbol, make the same comparison using shared words and, where the
architecture-review module is installed, code-shape leads from `--recommend`.
Record "planned symbols checked:" followed by the entries found, or "none".

## Implementation closeout -- <agent> -- <YYYY-MM-DD>

Whether it works, what was not done, and where each leftover went. Write each
leftover as `Remaining: <what>`, ending `Home: <issue, board row, proposal or
the Maintainer's quoted word>`. What changed and the checks run go in the commit
messages.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
