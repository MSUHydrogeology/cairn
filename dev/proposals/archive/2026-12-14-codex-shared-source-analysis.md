# Share source readers between Architecture and the test graph

**Author**: Codex (Strategy)
**Status**: accepted
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: proposal usual 3d029e818 (Claude Opus 5.5, 2026-12-14)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Conventions](../../rules/conventions.md)

## Decision summary

Give Architecture and the test graph one set of language readers and one way to connect a use to its possible definitions.

An Architecture-only project gets outlines for all ten supported languages. A graph-only project keeps its current selections and saved passes. Install the package once when either tool needs it. Keep their commands, decisions and storage separate. Keep runner files unchanged so the move alone triggers no environment check.

Proposed paths:
- `dev/tools/_source_analysis/`
- `templates/modules/default-on/_source_analysis/`

## Context

[Code Map](../../tools/_architecture/code_map/analysis.py) parses Python itself. For other languages it loads the test graph to borrow its readers. The [Consumer](../../tools/_architecture/consumer/discovery.py) looks for Python names across files. A matching name alone cannot tell an agent which definition a caller uses.

The [reader interface](../../plans/archive/2026-12-09-one-reader-interface.md) already gives each language a plugin. The [registry](../../tools/_test_graph/languages/__init__.py) also knows about runners and test file names. The [C reader](../../tools/_test_graph/languages/c/reader.py) asks launch and build code where to look for headers. The [index](../../tools/_test_graph/core/index.py) resolves names and assigns tests to inputs. Moving those files together would bring test machinery into Architecture.

[Issue #133](https://github.com/MSUHydrogeology/cairn/issues/133) reported that 195 of 243 MATLAB tests in LHM could never turn green. One cause was treating an unrelated Python method named `size` as a possible MATLAB target. The issue is closed. The [reader changes](2026-12-11-claude-matlab-reader-reach.md) establish behavior to preserve.

## Proposal

### Ask one reader about a file

Put the registry, shared scanner, source facts and direct name resolution in `dev/tools/_source_analysis/`. Ship the same code from `templates/modules/default-on/_source_analysis/`. Keep it internal. A project selects no extra module and runs no extra command.

Give Python the same plugin entry as C, C++, Fortran, Java, JavaScript, Julia, MATLAB, R and Rust. Retain Markdown for prose declarations. A caller supplies a relative path, source bytes and the relevant settings. A plugin handles its syntax and visibility rules. Return the definitions, imports, uses, declarations and available locations that the caller requested. Preserve language-specific details through the plugin. Keep shared code free of language branches.

The caller chooses the files and supplies any extra inputs. For example, the graph supplies the C test harness location. Architecture can supply ordinary include roots without installing a compiler or harness. Keep limits on file access, worker time and output. Load readers only from the trusted tool installation. Never import or run inspected source.

### Resolve uses within the supplied files

Extract direct lookup from `guards.users`, `index.resolve_member` and `index._per_file_reach`. Callers supply search roots, package aliases and the files to consider. For example, Assai puts `src` on Python’s search path, so its CLI module is `assai.cli`. Only the graph excludes tests and setup files by default. It keeps its special selection rules for dispatch and exports (`dispatch_file`, `dispatch_prefix`, `reexport_module`). Architecture must accept the same project facts without importing the graph. Mark a possible call through a dispatcher as inferred. If the mapping is unknown, report the gap. Each plugin supplies visibility and search order.

Report an import outside the index as a gap, separate from an unreadable required file. For example, missing a project's `src/` search root must not produce a confident “no callers”. Keep known links even when another use is unresolved.

For example, if two visible MATLAB helpers share a name, return both candidates. Exclude a helper local to another file. A computed call with no known target remains unresolved. Either tool can explain this result without guessing or walking every caller's callers.

### Keep decisions in the tools

- **Architecture** chooses scope, compares code and ranks reuse leads. Code Map uses the shared Python parse for its own shape and name analysis and the shared readers for outlines. Make direct caller evidence available through Code Map. The Consumer continues to ask Code Map for Python discovery evidence, including possible indirect uses and omissions. Resolved callers may add possible uses. Never discard an exact name match because resolution missed it. Keep its existing safeguards, fresh reads and human judgment about removal. No dependency on Meter or the graph.
- **The test graph** owns test discovery, marks, harnesses, execution, interpretation of Promises and Guards, the one-call rule, result keys, environment checks and release behavior. Readers can extract declarations without deciding what test to run. Keep today's per-test-file results and runner identities. Keep `TEST_FILES`, `file_marks`, `declared_skip`, `guard_declaration`, `test_hash` and release imports in graph plugins. Keep every file hashed under `RUNNER_FILE_KEYS` byte-identical. For example, keep MATLAB's reader entry for its runner and have it import the shared declaration reader.

Reuse matching parse work within a run. Keep each tool's existing disk cache. Rebuild derived facts when inputs or their meaning change. Never use a cached outline as complete graph evidence. Keep saved passes separate from disposable facts.

### Install and upgrade once

Use `module_specs` like the shared Markdown parser. Install one package while either tool needs it. Use that choice for the manifest, installation, adoption, upgrade and lock. Extend `lock_report` to check the origins and locked bytes of loaded shared modules as it does for the Git reader.

Move source-only files through `_LAYOUT_MOVES`. Split mixed readers by leaving test behavior in the graph and moving source analysis. Use `_RETIRED_INSTALLS` for obsolete copies only once replacements work. Preserve local edits and tell adopters which edits will no longer run. Update both launchers, shipped copies, release inventory and protected paths together.

## Rationale

A fix to how a language resolves a name reaches both tools. The main cost is separating the readers from execution and testing the move. Architecture-only installations gain the other readers and their maintenance cost. They need no language runtimes to read source.

## Alternatives considered

Leaving the layout alone keeps Architecture dependent on the graph for nine languages. Copying readers into Architecture makes every language fix a second job. Sharing a persistent database would require both tools to agree on scope, omissions and invalidation before there is evidence of a benefit.

## Documentation / doctrine surface

Update the installed Architecture, Consumer and graph guides, installer and upgrade instructions, and human tool documentation. Describe what each tool can infer and what an unresolved use means. Keep the design record in `dev/`. No new governing rule, review duty or testing policy.

## Evidence / verification plan

I read the source at `73dde000f`, the [strategy note](../../strategy/2026-12-14-codex-shared-source-analysis.md), the reader work and the issue, which had no comments. I tried Cairn’s current readers on three local checkouts using Python 3.13.13. I converted copies of their settings and the two available saved graphs in temporary directories. I ran no adopter tests or models.

- **LHM** at `6a25b1bc4`. Mapping `frontend` to `lhm_frontend` found four callers of `resolve_inside`. Using the folder name found none. Enabling MATLAB in memory found 242 tests, including 90 calling `size`. None linked to Python. Keep known links for the 148 tests with unresolved references.
- **modflow_tools** at `22750170`. Removing dispatch and export settings lost the link from `dispatch_load` to `load_model` and the public export of `Model`. Preserve both without treating every possible branch as a definite call.
- **Assai** at `19c96c98b` has the test graph without Architecture. The reader parsed all 116 Python files under the configured roots. Of 55 test files, 35 use default links. Removing `src` from `pythonpath` in memory lost all 339 import links from 28 of those files to 223 source definitions. For example, the daily cycle test lost its link to `assai.cli.main`. Preserve the links when moving the reader. I found no saved Mac graph to compare.

Compare against the same graph format. Existing conversion to format 14 retained 281 of 281 file entries in modflow_tools and 345 of 374 in LHM. The 29 lost entries held only records with unnamed skips. Count that separately from any change the reader move causes.

Compare the existing ten reference models and a prose example before and after the move. Check a known caller, ambiguous names, missing required source and an unresolved use. Compare graph selections, keys and saved status on identical inputs. Test cold and warm reads. Stop for a Maintainer Decision on any selection change. Require the three [protected selection checks](../../rules/protected-surfaces.md) to pass (`test_each_selection_route_selects_exactly_its_tests`, `test_a_top_of_file_promise_edit_selects_tests_whose_list_names_the_file_or_that_have_no_list`, `test_a_calls_edit_changes_its_promise_key`). At plan Security Review, require the release check to refuse a planted shared module from outside the installation.

Try each tool alone, both and neither in disposable projects. Add them in both orders. Check one installed copy, upgrade with a local edit, host-independent source reading, and an Architecture outline with the graph and Meter absent. Check that inspected source with an observable side effect never runs.

## Signals the change is wrong

A `_source_analysis` module imports `_test_graph`, either tool needs the other, a partial result hides a known caller, a package move forces a test rerun, or installing a second tool replaces the first tool's working reader.

## Review outcomes

1. Taken. Direct lookup names the existing functions, caller inputs, graph policy and missing imports.
2. Taken. Graph plugins keep test behavior. The shared package cannot import the graph.
3. Taken. The release check covers moved readers and refuses a foreign module.
4. Taken. Keep hashed runner files unchanged, including the MATLAB bridge.
5. Taken. Selection changes need a Decision. The three protected checks must pass.
6. Taken. Installation distinguishes moves from splits and reports inactive edits.
7. Taken. Consumer keeps every exact name match.

## Decision -- Maintainer -- 2026-12-14

**Tier**: heavy

**ACCEPTED.** The Maintainer wrote

> I accept it at the heavy tier
