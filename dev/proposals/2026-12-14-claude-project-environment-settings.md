# Let a project record its own environment settings

**Author**: Claude (coordinator)
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Development environments](../rules/development-environment.md)

## Decision summary

Let a project declare its own environment setting names in a committed list, so each worktree's environment record can hold their values and the test graph passes them to the project's tests, as it passes Cairn's four built-in settings today.

## Context

- The environment record's `settings` section accepts four names only: `CAIRN_JUNIT`, `CAIRN_GSON`, `CAIRN_JULIA_DEPOT` and `CAIRN_CARGO_HOME` (`_NAMES` in `dev/tools/_session/environment.py:31`). `session.py environment set settings <other name> ...` is refused with "the value has an invalid shape", which does not say the name is the problem.
- The test graph already passes every settled `settings` entry into a Python test's environment (`execution_environment`, `dev/tools/_test_graph/languages/python/runner.py:711`), and since `585d1ea6d` each settled recorded folder as `CAIRN_FOLDER_<NAME>`.
- On 2026-12-14 Cairn's own reference-model folder had no place in the record. It moved under the recorded run folder (`585d1ea6d`). The Maintainer asked: "Won't adopters also have their own custom environment parameters? We don't have to ship ours."
- An adopter's tests may need a data folder, a licence server or a solver path. Today such a value lives only in someone's shell: it is not recorded with the worktree, and a fresh session does not know it.
- The record's writer is a high-risk surface (`dev/rules/protected-surfaces.md`: "the per-worktree interpreter binding and its shipped/self-hosted readers and writer"). A value in the record reaches every test the graph runs, so a name like `LD_PRELOAD` or `PATH` there would change how test programs start.

## Proposal

1. **A committed list of the project's setting names.** The project names each of its settings, with a one-line description, in one committed file; the plan chooses the file and its form. Cairn ships an empty list. The list holds names only, never values.
2. **A name rule.** A declared name is upper case, `[A-Z][A-Z0-9_]{0,63}`. The writer refuses a declared name that starts with `CAIRN_` (Cairn's own names stay built in), and any name that changes how a program starts or finds code: `PATH`, `HOME`, and names beginning `LD_`, `DYLD_`, `PYTHON` or `PYTEST_`. The list of refused names lives in the writer, beside `_NAMES`.
3. **Recording a value.** `session.py environment set settings <NAME> <value>` accepts a declared name. A value is a path, checked as folder settings are today, or plain text of at most 1,024 characters without control characters. The existing credential check (`_PREFIXES`) applies to both; credentials stay in the `credentials` section.
4. **A clear refusal.** An undeclared name is refused with a message that names the file where the project declares it.
5. **Tests see them as today.** A settled project setting reaches a test's environment through the existing path in `execution_environment`; the caller's own environment and the drop list still win.

## Rationale

Adopters' tests depend on values Cairn cannot know. Recording them with the worktree, under names the project reviewed in a commit, keeps those values visible to every session and to the graph, without shipping any project's names to others.

## Alternatives considered

- **Shell variables only.** That is today's state: nothing records the value, and a new session or agent does not know it.
- **Accept any name in the record.** One step, but a recorded `LD_PRELOAD` or `PATH` would reach every test; the declared list and the refused names close that.
- **Folders only.** `folders` covers locations but not a licence server, a version string or a switch.

## Documentation / doctrine surface

The test-graph module page and its twin (the settings paragraph), the session tool's environment help and descriptions, `dev/rules/development-environment.md` where it lists recorded entries, and a CHANGELOG line.

## Evidence / verification plan

- The writer's tests through the graph: a declared name is recorded and read back; an undeclared name, a `CAIRN_` name and each refused name or prefix are refused with their messages; a credential-shaped value is refused.
- The runner's test through the graph: a settled project setting reaches the test environment, and an invocation override still wins.
- The Security Review's planted case: recording `DYLD_INSERT_LIBRARIES`, declared in the committed list, is refused, with the command and result recorded.

## Signals the change is wrong

Adopters declare names but still set them by hand; a recorded value changes a test result without the graph noticing; a refused-name list that keeps growing after release.

## Scope delta

None yet.

## Maintainer addition -- 2026-12-14

> "I need more information on the CAIRN_REFERENCE_RUNS parameter, why isn't it an obvious place? Won't adopters also have their own custom environment parameters? We don't have to ship ours. But, this is a subfolder of our general runs location"

> "Yes, do A, and write up B as a proposal."
