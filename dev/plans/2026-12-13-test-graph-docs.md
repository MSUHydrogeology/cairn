# Plan: Bring the test-graph documentation up to date

**Source proposal**: dev/proposals/archive/2026-12-13-claude-test-graph-plugin-boundary.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Proposal costs**: omit
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Build summary

The test graph's user page, glossary, module page and interface docstring say what the graph is now: ten languages, three layers with a drawing, and a core that names no language or framework.

Proposed paths:
- `docs/assets/test-graph-layers.svg`

Plan 5 of five, the last. It starts after plan 4 is archived, because the skip and platform-only text depends on plan 4's final code. Line numbers are at `fa22b1be9`; the implementer rereads each cited statement against the code at the implementation commit. Paths are under `dev/tools/_test_graph/` unless written out.

## What exists

- **`docs/testing.md`** (74 lines) says the module installs "for a Python project with a `tests/` folder" (line 52), shows `Promises:` only "in Python" and in Markdown (lines 10 to 12), says "when the Python version ... change" (line 62) and "Plain `pytest` records nothing" (line 65). The graph reads ten languages and Python is one plugin. Its run-limit sentence (line 61) already names `routine_run_file_threshold`, so plan 2's rule change reached this page.
- **`docs/glossary.md`** (105 lines) has no entry for promise, guard, test graph, plugin, reader or runner. Its "The tree and the tooling" section is the natural home. `docs/README.md` line 35 and `docs/tool-usage.md` line 52 already link the testing page.
- **`dev/modules/test-graph.md`** (145 lines; byte-identical twin `templates/modules/default-on/test-graph.md`, checked with `diff`). The layout section (line 34) lists thirteen core files and omits `formats.py`, `process.py`, `roster.py`, `coverage.py`, `coupling.py` and `launcher.py` (all in `core/` now); it never mentions the toolkit layer (`scan.py`, `launch.py`, `interpreted.py`, `build.py`). Line 38 says a runner gives "four things" and omits the optional hooks. Line 44 names six interpreted runners. The "What it needs" and "Python graph settings" sections are already Python-specific and correct after plan 2.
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
   - Add a section "How the graph is built": the core (selection, the saved graph, tiers, the release check, the plugin interface) names no language or framework; a plugin folder per language supplies how to read its source, how its test files are named, how to start its tests and how to turn their output into the core's report; the toolkit is shared code plugins may use. State that Python's plugin does more than the others (selection facts, skip marks, a package check) and that other languages can gain the same through optional hooks. Add that the graph reads skips with reasons and platform-only tests in every language (plan 4's result, checked after it lands). Embed the figure.
   - Keep the page near its length; the new section is about 250 words.
2. **`docs/assets/test-graph-layers.svg`** (new). Three stacked layers: core, toolkit, ten language folders, each folder holding a reader, a runner and a driver; arrows show the core calling `reader_for` and `runner_for` only. Light and dark through the same `prefers-color-scheme` method as `promise-to-rerun.svg`; alt text states the same three facts as the prose.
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
- The boundary the new text describes, rechecked: the three searches in the proposal's Finding 2 over `core/` still find nothing, and `grep -n "plugins/\|languages/" ` imports in `core/` find only the registry. Known positive: the same searches find lines in `languages/__init__.py`.
- The SVG opens, and its text matches the page prose (read, not rendered by a tool).
- `run --preview` on the changed docstring files. Twins match: `diff` of each pair is empty and `verify_integrity` passes on the refreshed lock rows. Test files run: only what the preview selects, expected under ten, and none run with plain `pytest`.

<!-- cairn:slot acceptance-doc-tooling -->
Cairn's doc surface is mostly hand-authored Markdown read on GitHub; the doc tooling is drift-prevention, not generation: `sync_doc_snippets.py` for synced blocks (none here), `tests/check_cairn.py` for links, anchors and claim paths, and `link_check.py` for the wider sweep. No generator is introduced.
<!-- cairn:end acceptance-doc-tooling -->

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates for prose. Keep canonical runtimes and standing project checks in their existing homes.
<!-- cairn:end verification-commands -->

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Claude (Reviewer) -- 2026-12-14

I read the plan against `docs/testing.md`, the module page, the `languages/__init__.py` docstring, `core/`, the architecture review and plan 4's file at `fa22b1be9`. I did not run any gate.

**Foundations** (one line each):

1. **What already exists?** The two drawings named as precedent and the claims about `formats.py` line 56 and the stale "Python only" and "Plan 4 fills them" sentences check out against the files. Nothing in the repo already draws the layers.
2. **Is the arc complete?** Gaps: finding 1 (the drawing and prose claim more than the code shows), finding 2 (the start condition) and finding 3 (the module page's own caveat).
3. **Is there a simpler set of changes, including fewer tests?** No test is added. Item 6 could shrink to one clause, but the cost is small.

Findings:

1. **The "core calls `reader_for` and `runner_for` only" arrow is false.** `grep -ohE "languages\.[a-z_A-Z]+" core/*.py` finds `BACKENDS`, `test_files`, `definition_digests`, `block_digests`, `guard_declaration`, `summarize`, `FactCache`, `interpreter_version` and others, and `coupling.py`, `coverage.py`, `guards.py`, `index.py`, `keys.py` and `release.py` all import the `languages` package. Item 1's section text and item 2's figure should say the core reaches languages through the package's one front door (`languages/__init__.py`, including its shared helpers), never into a language folder. Plan item "boundary rechecked" should test that wording, not the two-name one.
2. **The start condition is not met.** The plan says it begins after plan 4 is archived. Plan 4 (`2026-12-13-skips-and-hosts-in-every-language.md`) is `ready-to-implement`. Items 1 and 5 depend on its final code. The plan needs its status held until plan 4 archives; say so in Status.
3. **"Names no language or framework" overstates.** The module page (parity-rule paragraph) says the coverage report and configuration reader keep some Python and Markdown knowledge, and `core/` still has Python or pytest words in `cli.py` (17 lines), `initialize.py`, `environment.py`, `config.py` and `run.py`. State the claim the way the proposal's Finding 2 searches support it, or the new page contradicts the module page.
4. **Item 4's counts are off.** The module page lists fifteen core files at line 34, not thirteen; the six omitted ones are right (22 files plus `__init__.py`). Also the `--preview` check names only docstring files, but item 4's twin pair of the module page is covered by `diff` alone; say it.
