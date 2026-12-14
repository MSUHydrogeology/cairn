# Plan: Bring the test-graph documentation up to date

**Source proposal**: dev/proposals/archive/2026-12-13-claude-test-graph-plugin-boundary.md
**Status**: awaiting-code-review
**Plan review**: required(Internal)
**Proposal costs**: omit
**Opened**: 2026-12-14
**Reviews**: plan usual d9b5ca17d (Claude (Reviewer), 2026-12-14)
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Build summary

The test graph's user page, glossary, module page and interface docstring say what the graph is now: ten languages, three layers with a drawing, and a core that reaches languages only through the `languages` package.

New path: `docs/assets/test-graph-layers.svg`.

Plan 5 of five, the last. It was written to wait for plan 4's final code, and plan 4 is archived. Line numbers are at `fa22b1be9`; the implementer rereads each cited statement against the code at the implementation commit. Paths are under `dev/tools/_test_graph/` unless written out.

## What exists

- **`docs/testing.md`** (74 lines) says the module installs "for a Python project with a `tests/` folder" (line 52), shows `Promises:` only "in Python" and in Markdown (lines 10 to 12), says "when the Python version ... change" (line 62) and "Plain `pytest` records nothing" (line 65). The graph reads ten languages and Python is one plugin. Its run-limit sentence (line 61) already names `routine_run_file_threshold`, so plan 2's rule change reached this page.
- **`docs/glossary.md`** (105 lines) has no entry for promise, guard, test graph, plugin, reader or runner. Its "The tree and the tooling" section is the natural home. `docs/README.md` line 35 and `docs/tool-usage.md` line 52 already link the testing page.
- **`dev/modules/test-graph.md`** (145 lines; byte-identical twin `templates/modules/default-on/test-graph.md`, checked with `diff`). The layout section (line 34) lists fifteen core files and omits `formats.py`, `process.py`, `roster.py`, `coverage.py`, `coupling.py` and `launcher.py` (all in `core/` now); it never mentions the toolkit layer (`scan.py`, `launch.py`, `interpreted.py`, `build.py`). Line 38 says a runner gives "four things" and omits the optional hooks. Line 44 names six interpreted runners. The "What it needs" and "Python graph settings" sections are already Python-specific and correct after plan 2.
- **`languages/__init__.py`** (614 lines): a module docstring that is the interface's full text. It still says "Python only" for `plugin_module` and "Plan 4 fills them for other languages" (the paragraph before `Promises:`). Plan 4 edits the skip and mark sentences, so this plan edits the docstring after plan 4 and only where it is stale. Its twin is `templates/modules/default-on/_test_graph/languages/__init__.py`, and each commit that edits a twin refreshes the twin and its row in `dev/.cairn/cairn-lock.yml`.
- **`dev/measurement/architecture_review.md`** (lines 82 and 84): the v0.11.1 assessment's item 1 still says the Python progress reader copies `interpreted.ProgressReader`. `core/formats.py` line 56 now holds the one `ProgressReader` and `languages/python/runner.py` no longer defines one (searched with `grep -n "class ProgressReader"`). Item 2 is already marked "Done in `core/formats.py`".
- **Drawing precedent.** `docs/assets/promise-to-rerun.svg` and `meter-readers-and-core.svg` are hand-authored, theme-adaptive SVGs with a header comment (purpose, what is shown, provenance, licence) and `role="img"` with a title and description. The new figure follows that form.
- **Doc gates.** `python tests/check_cairn.py` (links, anchors, claim paths), `python dev/tools/link_check.py`, `python dev/tools/claim_check.py`, and `python dev/tools/sync_doc_snippets.py` for synced blocks. No page here uses a synced block.

**Planned symbols.** None. No code changes; the docstring edit is prose.

## The work

Doctrine surface: the descriptive layer (`docs/`) and the module page, which `dev/DOCUMENTATION_PLAN.md` places under the same rule for software description. No rule text changes: the run-limit rule text moved in plan 2. Edits are by exact replacement; no page is regenerated.

1. **`docs/testing.md`.**
   - Name the ten test languages (Python, MATLAB, JavaScript, Julia, R, Rust, C, C++, Fortran, Java) and the Markdown reader, with the one-line fact that each language writes `Promises:` and `Guards:` in its own comment form; give one short second example in a non-Python comment form, copied from the module page's rules, not invented.
   - Replace "for a Python project" (line 52), "Python version" (line 62) and "Plain `pytest`" (line 65) with statements true of every language. Say where Python-only facts live: the module page.
   - Add a section "How the graph is built": the core (selection, the saved graph, tiers, the release check, the plugin interface) reaches languages only through the `languages` package (`languages/__init__.py` and its shared helpers), never into a language folder, and keeps no test-file table or framework start-up of its own; a plugin folder per language supplies how to read its source, how its test files are named, how to start its tests and how to turn their output into the core's report; the toolkit is shared code plugins may use. State that Python's plugin does more than the others (selection facts, skip marks, a package check) and that other languages can gain the same through optional hooks. Add that the graph reads skips with reasons and platform-only tests in every language (plan 4's result, checked after it lands). Embed the figure.
   - Keep the page near its length; the new section is about 250 words.
2. **`docs/assets/test-graph-layers.svg`** (new). Three stacked layers: core, toolkit, ten language folders, each folder holding a reader, a runner and a driver; one arrow shows the core reaching languages through the package's front door (`languages/__init__.py`), never into a language folder. The drawing and prose do not say the core knows no language words: the module page's parity rule keeps some Python and Markdown knowledge in the coverage report and configuration reader. Light and dark through the same `prefers-color-scheme` method as `promise-to-rerun.svg`; alt text states the same three facts as the prose.
3. **`docs/glossary.md`.** Add promise, guard, test graph, plugin, reader and runner under "The tree and the tooling", each one or two sentences in Cairn Plain Language, with links to `testing.md`. A plugin is one language folder; a reader turns a file into facts for selection; a runner starts the tests and reports results.
4. **`dev/modules/test-graph.md` and its twin.** Rewrite the layout section (line 34 and the paragraphs after) to the three layers and list every file now in `core/`, checked against `ls`. Add the toolkit layer. Replace "four things" with the four required names and a pointer to the optional hooks in the `languages/__init__.py` docstring. Correct line 44 if plan 4 changes the row list. Refresh the twin and its lock row in the same commit.
5. **`languages/__init__.py` docstring and its twin.** Update only sentences made stale by plans 3 and 4: "Python only", "Plan 4 fills them", and the table of hooks that Python implements and others may add. Prose only; `Promises:` list unchanged. Run `run --preview` before committing; a docstring edit that selects tests is run through the graph by file.
6. **`dev/measurement/architecture_review.md`.** In the v0.11.1 assessment, change item 1 to "Done in `core/formats.py`", matching item 2, and add one pointer line to the accepted proposal. The assessment's date and counts stay.
7. **`CHANGELOG.md`.** One Unreleased line at archive: the test graph's documentation covers all ten languages and shows how the graph is built.

## Scope check

The same as the proposal's docs section, with three differences: the run-limit lines in `docs/testing.md`, `tests/README.md` and the module page were already corrected by plan 2 and are only rechecked; the Sweep F item 1 is marked done rather than replaced, because plan 1 did the work; and the interface docstring joins the docs because plans 3 and 4 left sentences in it that name a plan. No Maintainer word narrows the proposal.

## Shown working

No new test. The checks are:

- `python tests/check_cairn.py`, `python dev/tools/link_check.py` and `python dev/tools/claim_check.py` on every changed page, with the claim-check exit code read before commit.
- A statement list in the implementation commit message: each changed test-graph sentence in `docs/testing.md`, the glossary and the module page, with the file and line in the code that bears it out. The implementer reads the code; no sentence rests on this plan.
- The boundary the new text describes, rechecked: the three searches in the proposal's Finding 2 over `core/` still find nothing, and every `languages` import in `core/` (searched by `grep -n "languages" core/*.py`) names the package, not `languages/<name>/`. That is the wording the page uses. Known positive: the same searches find lines in `languages/__init__.py`.
- The SVG opens, and its text matches the page prose (read, not rendered by a tool).
- `run --preview` on the changed docstring files (the module page and its twin are covered by `diff` alone, with no preview). Twins match: `diff` of each pair is empty and `verify_integrity` passes on the refreshed lock rows. Test files run: only what the preview selects, expected under ten, and none run with plain `pytest`.

<!-- cairn:slot acceptance-doc-tooling -->
Cairn's doc surface is mostly hand-authored Markdown read on GitHub; the doc tooling is drift-prevention, not generation: `sync_doc_snippets.py` for synced blocks (none here), `tests/check_cairn.py` for links, anchors and claim paths, and `link_check.py` for the wider sweep. No generator is introduced.
<!-- cairn:end acceptance-doc-tooling -->

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates for prose. Keep canonical runtimes and standing project checks in their existing homes.
<!-- cairn:end verification-commands -->

## Implementation closeout -- Claude (Implementer) -- 2026-12-14

Items 1 to 6 landed in `73a2496fb`; the CHANGELOG line (item 7) is for the archive commit. The docs describe the code as it stands after plan 4. The statement list and checks (`check_cairn`, `link_check`, `claim_check`, twins, `verify_integrity`, the core boundary search) are in that commit message. Not run: any test, and plain `pytest` was not used. `run --preview` selects 117 files, and the same 117 remain with my docstring edit reverted.

Remaining: the 117 stale files need a graph refresh, which is batched into the coordinator's end-of-board run, and my docstring edit adds none to that selection. Home: `dev/rules/testing.md`, "Refresh graph evidence in batches".

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Review outcomes

1. Taken: the arrow, the "How the graph is built" text and the boundary recheck now say the core reaches languages through the `languages` package, never into a language folder (The work items 1 and 2; Shown working).
2. Taken: Status is `ready-to-implement` with a `Waiting on` line, and the Build summary says implementation starts only after plan 4 archives.
3. Taken: the claim is the package front door; the figure and page add no "names no language" statement, and item 2 records the module page's caveat.
4. Taken: "fifteen" replaces "thirteen" in What exists; Shown working says the module page pair is checked by `diff` alone.

## Code review -- Claude (Reviewer) -- 2026-12-14

Read commit `73a2496fb` and `ee7c038c7`; ran no test. I checked the core's `languages` imports, the file lists, the optional hooks and the driver files against the tree. Not checked: the rendered figure, and each runner's skip-reason code path beyond `launch.py`.

1. **The figure and its text say every non-Python language has a driver; Rust has none.** `docs/assets/test-graph-layers.svg` labels Rust "reader · runner · driver", its description says "except for Python, a driver", and its header comment says each other language has one. `languages/rust/runner.py` lines 5-7 say cargo's own harness is the driver and the module "has no driver file", and `ls languages/rust` shows only `reader.py` and `runner.py`. C, C++ and Fortran share `languages/harness/` rather than owning a driver, which the module page says correctly. Closes it: relabel Rust "reader · runner", and reword the description, header and note to "a driver for each language but Python and Rust".

2. **`docs/testing.md` leaves out that the non-Python languages run on the Mac only.** The new "Day to day" sentence says the graph "reads tests in" ten languages. The module page (line 90) says JavaScript, Julia, R, Rust, C, C++, Fortran and Java run on the Mac only. A Linux or Windows adopter reads that sentence as a promise. Closes it: add "the other languages run on the Mac only" there.

3. **"Python is the default" in the same sentence contradicts the module page.** Module line 60 says Python "is enabled like any other language, by a `[tool.test_graph.plugins.python]` entry". Closes it: drop "Python is the default" or say that `init` writes Python's entry when it finds a `tests/` folder (confirm against `core/initialize.py` first).

Not a finding: the core boundary holds (every `languages` use in `core/` names the package, the `languages/` files in `core/*.py` names are `languages.<function>` calls), the core file list matches `ls core/`, and the docstring change matches the hooks found in `languages/`.
