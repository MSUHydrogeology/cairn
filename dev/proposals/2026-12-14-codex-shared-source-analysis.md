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

## Review -- Claude (Reviewer, proposal, usual) -- 2026-12-14

I read the proposal at `c6021788c`, `dev/tools/_architecture/code_map/analysis.py`, `dev/tools/_test_graph/languages/__init__.py` and `core/keys.py`, and the template folders. I ran no code.

1. **The registry cannot move whole, and the proposal does not say what stays.** `languages/__init__.py` holds the reader lookup, but also `TestFiles`, `_RUNNER_FOLDERS`, `runner_for`, `RUNNER_FILE_KEYS`, `FORMAT_13_NAMES` and the persistent `FactCache` with `FACTS_FORMAT = 7`. "Put the registry ... in `_source_analysis`" is therefore ambiguous. Satisfier: add a short list in Proposal that names what moves (lookup, scan, `source_fact`, `reuse_source_analysis`) and what stays in the graph (test-file naming, runners, runner identity).

2. **Cache ownership contradicts itself.** "Keep each tool's existing disk cache" conflicts with a single shared `FactCache` and one `FACTS_FORMAT` that must be raised whenever a reader changes (line comment at `FACTS_FORMAT`; nothing checks it). Once Architecture can also call the readers, one reader fix touches two caches. Satisfier: say who owns the format number and whether the two caches key on the same value. A wrong choice leaves stale facts, which the proposal's "cold and warm reads" check may not expose.

3. **"A file move alone must not make existing passes stale" needs the mechanism.** Keys use the reader's file digest (`core/keys.py:24`) and runner identity hashes tool files by path (`launch.source_hashes`, `RUNNER_FILE_KEYS`). Name which of those digests change when a reader file changes path or content, and the check that shows saved passes stay green. As written, the check says "compare keys" but not what counts as equal.

4. **Placement tier conflicts with the install rule.** `_architecture` is team-gated and `_test_graph` is default-on. Putting `_source_analysis` under default-on installs it everywhere, while the text says "install neither copy when neither tool is selected." Satisfier: state the gate rule (installed when either tool is) and where that rule lives, and drop one of the two statements.

5. **Python moving to the plugin interface changes Code Map's own parse.** The proposal says Code Map keeps "the shared Python parse for its own shape and name analysis", but the Python reader today sits beside `marks.py` and `environment.py`, which are graph-only. Satisfier: list the Python files that move and the ones that stay.

6. **Security evidence is missing for the new reach.** Architecture-only projects would now parse all ten languages from the project tree. "Never import or run inspected source" is tested only once; name the planted input per language family (the proposal's test names only one), per the review rule for new refusals.

Not checked: LHM behavior, issue #133 reproduction, installer code.
