# Share source readers between Architecture and the test graph

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Conventions](../rules/conventions.md)

## Decision summary

Give Architecture and the test graph one set of language readers and one way to connect a use to its possible definitions.

An Architecture-only project gets outlines for all ten supported languages. A graph-only project keeps its current selections and saved passes. Install the shared Python package once when either tool needs it. Keep each tool's decisions, commands and storage separate.

Proposed paths:
- `dev/tools/_source_analysis/`
- `templates/modules/default-on/_source_analysis/`

## Context

[Code Map](../tools/_architecture/code_map/analysis.py) parses Python itself. For other languages it loads the test graph to borrow its readers. The [Consumer](../tools/_architecture/consumer/discovery.py) looks for Python names across files. A matching name alone cannot tell an agent which definition a caller uses.

The [reader interface](../plans/archive/2026-12-09-one-reader-interface.md) already gives each language a plugin. The [registry](../tools/_test_graph/languages/__init__.py) also knows about runners and test file names. The [C reader](../tools/_test_graph/languages/c/reader.py) asks launch and build code where to look for headers. The [index](../tools/_test_graph/core/index.py) resolves names and assigns tests to inputs. Moving those files together would bring test machinery into Architecture.

[Issue #133](https://github.com/MSUHydrogeology/cairn/issues/133) reported that 195 of 243 MATLAB tests in LHM could never turn green. One cause was treating an unrelated Python method named `size` as a possible MATLAB target. The issue is closed. The [reader changes](../proposals/archive/2026-12-11-claude-matlab-reader-reach.md) establish behavior to preserve.

## Proposal

### Ask one reader about a file

Put the registry, shared scanner, source facts and direct name resolution in `dev/tools/_source_analysis/`. Ship the same code from `templates/modules/default-on/_source_analysis/`. Keep it internal. A project selects no extra module and runs no extra command.

Give Python the same plugin entry as C, C++, Fortran, Java, JavaScript, Julia, MATLAB, R and Rust. Retain Markdown for prose declarations. A caller supplies a relative path, source bytes and the relevant settings. A plugin handles its syntax and visibility rules. Return the definitions, imports, uses, declarations and available locations that the caller requested. Preserve language-specific details through the plugin. Keep shared code free of language branches.

The caller chooses the files and supplies any extra inputs. For example, the graph supplies the C test harness location. Architecture can supply ordinary include roots without installing a compiler or harness. Keep limits on file access, worker time and output. Load readers only from the trusted tool installation. Never import or run inspected source.

### Resolve uses within the supplied files

Use one resolver for direct relationships. Each plugin supplies candidate names, visibility, search order and any work that needs several files. Preserve the distinction between finding the first valid import in search order and finding several possible owners. Keep all legitimate alternatives. Preserve a known link even when a different reference is unresolved. Report gaps separately from unreadable required inputs.

For example, if two visible MATLAB helpers share a name, return both candidates. Exclude a helper local to another file. A computed call with no known target remains unresolved. Either tool can explain this result without guessing or walking every caller's callers.

### Keep decisions in the tools

- **Architecture** chooses scope, compares code and ranks reuse leads. Code Map uses the shared Python parse for its own shape and name analysis and the shared readers for outlines. Make direct caller evidence available through Code Map. The Consumer continues to ask Code Map for Python discovery evidence, including possible indirect uses and omissions. Keep its existing safeguards, fresh reads and human judgment about removal. No dependency on Meter or the graph.
- **The test graph** owns test discovery, marks, harnesses, execution, interpretation of Promises and Guards, the one-call rule, result keys, environment checks and release behavior. Readers can extract declarations without deciding what test to run. Keep today's per-test-file results and runner identities. A file move alone must not make existing passes stale.

Reuse matching parse work within a run. Keep each tool's existing disk cache. Rebuild derived facts when inputs or their meaning change. Never use a cached outline as complete graph evidence. Keep saved passes separate from disposable facts.

### Install and upgrade once

Give the shared files one owner in the installer, using the same selection rule for the manifest, installation, adoption, upgrade and lock. Install neither copy when neither tool is selected. Keep the package while either needs it. Update both launchers, shipped copies, release inventory and protected tool paths together. Retire released reader copies only after the replacement works. Preserve local edits. Ship one implementation of each reader.

## Rationale

A fix to how a language resolves a name reaches both tools. The main cost is separating the readers from execution and testing the move. Architecture-only installations gain the other readers and their maintenance cost. They need no language runtimes to read source.

## Alternatives considered

Leaving the layout alone keeps Architecture dependent on the graph for nine languages. Copying readers into Architecture makes every language fix a second job. Sharing a persistent database would require both tools to agree on scope, omissions and invalidation before there is evidence of a benefit.

## Documentation / doctrine surface

Update the installed Architecture, Consumer and graph guides, installer and upgrade instructions, and human tool documentation. Describe what each tool can infer and what an unresolved use means. Keep the design record in `dev/`. No new governing rule, review duty or testing policy.

## Evidence / verification plan

I read the source at `73dde000f`, the [strategy note](../strategy/2026-12-14-codex-shared-source-analysis.md), the reader work and the issue, which had no comments. I did not run LHM or measure a prototype.

Compare the existing ten reference models and a prose example before and after the move. Check a known caller, ambiguous names, missing required source and an unresolved use. Compare graph selections, keys and saved status on identical inputs. Test cold and warm reads. Investigate any changed decision or unexplained loss of green before proceeding. Use the existing graph and reference checks. No scientific output changes.

Try each tool alone, both and neither in disposable projects. Add them in both orders. Check one installed copy, upgrade with a local edit, host-independent source reading, and an Architecture outline with the graph and Meter absent. Check that inspected source with an observable side effect never runs.

## Signals the change is wrong

A reader imports a runner, either tool needs the other, a partial result hides a known caller, a package move forces a test rerun, or installing a second tool replaces the first tool's working reader.

## Review -- Claude Opus 5.5 (Reviewer) -- 2026-12-14

**Tier**: usual

The proposal aims to let one reader or resolver fix reach both tools, with neither tool installing the other. I read it at `cbfa91bb4` with the registry, readers, `core/index.py`, `core/guards.py`, `core/release.py`, `core/environment.py`, Code Map, the Consumer and the installer tables. I ran nothing.

**Foundations**:

1. **Should this happen as framed?** Yes. Code Map loads the whole graph package to read nine languages (`code_map/analysis.py:214`).
2. **How does it fit the project?** It overlaps installer mechanisms it does not name: `module_specs` already installs `markdown_links.py` for either of two modules (`install/_scaffold/config.py:2647`), and `_LAYOUT_MOVES` and `_RETIRED_INSTALLS` handle moved and retired files.
3. **Best alternative.** Share the readers first and leave caller resolution in the graph until Code Map needs it.
4. **What would show it wrong.** A graph selection change that the move cannot avoid.

Findings:

1. **The resolver is not named, and it drops misses silently.** Direct callers come from `guards.users` (`core/guards.py:513`), with `index.resolve_member` and `_per_file_reach`. `users` skips test files (line 539) and reads graph settings (`dispatch_file`, `dispatch_prefix`, `reexport_module`). It also skips an import of an unindexed module without recording a gap (line 551). With Code Map's empty `pythonpath`, a `src/` layout could show no callers and no gap. Closes it: name these functions, mark each setting as caller input or graph policy, and report an unresolved import module as a gap.
2. **Readers hold graph-only parts.** The reader modules define `TEST_FILES`, `file_marks`, `declared_skip`, `guard_declaration` and `test_hash`. `scan.py:589` and `python/marks.py:25` import `core.release`. The signal "a reader imports a runner" misses all of these. Closes it: list what stays in `_test_graph`, and change the signal to "a `_source_analysis` module imports `_test_graph`".
3. **The release check would stop covering readers.** `lock_report` checks only modules under the `_test_graph` prefix, plus `_git_read` (`core/release.py:73`, `:81`). Moved readers would load without a lock check. Closes it: add `_source_analysis` the way `_git_read` is added, and refuse one planted foreign module at the plan's Security Review.
4. **"No rerun" conflicts with hashed runner files.** `matlab/runner.py` is MATLAB's hashed bridge and imports from its reader (line 33). Editing that import changes `@files:matlab`, and `canary_parts` then runs the canary (`core/environment.py:233`). Closes it: keep every `RUNNER_FILE_KEYS` file byte-identical, or accept one canary run per affected language.
5. **A changed selection needs a Decision.** "Investigate ... before proceeding" is weaker than `dev/rules/protected-surfaces.md`. Closes it: stop for a Maintainer Decision on any selection change, and name the three pinned selection tests there as must-pass.
6. **Splitting a reader can strand an adopter's edit.** A split file has no one-to-one layout move. An edited retired copy stays on disk but no longer runs. Closes it: say which files move and which split, and for a split file, report a local edit as no longer running.
7. **The Consumer's error direction.** Resolved callers must only add possible uses, never remove an exact-name match (`consumer/discovery.py:38`). One sentence closes it.

Not checked: issue #133, LHM, or the installer's lock and adoption paths.
