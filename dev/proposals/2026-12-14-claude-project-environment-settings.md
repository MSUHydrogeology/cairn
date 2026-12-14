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

## Review -- Reviewer (Claude) -- 2026-12-14 -- proposal, usual

Role: Reviewer. Read `AGENTS.md`, this proposal and the code it cites. I ran no tests.

1. **"Tests see them as today" holds for Python tests only.** `execution_environment` (`dev/tools/_test_graph/languages/python/runner.py`) is the only reader of `settings`. The Rust runner passes cargo only `CARGO_HOME`, `CARGO_NET_OFFLINE`, `CARGO_TARGET_DIR` and `RUSTC` (its header, line 18); the Java and build code read the named jars through `build.py` (lines 189, 265). Satisfier: change item 5 and the Decision summary to say "a Python test", or say how each other language receives a project setting.
2. **A text value has no defined state.** `_validate` sends every `settings` value through `_path`/`folder_refusal` and marks it `settled` only if the path exists (`environment.py`, lines 156-158). Item 3 adds plain text with no path, so `settled`/`stale` is undefined for it, as is how the writer knows which shape a name takes. Satisfier: the list records each name's kind (path or text), and text counts as `settled` when valid.
3. **The refused-name list is a denylist with no stated attacker.** Review rules require attacker, input and harm. The writer-side list covers `PATH`, `HOME`, `LD_`, `DYLD_`, `PYTHON`, `PYTEST_`, yet the runner already drops `PYTHON*` and `PYTEST_` (`allowed`, runner.py ~line 705), so those two prefixes protect nothing new. Uncovered, and passed to Java, Node, Rust or shell tests: `NODE_OPTIONS`, `JAVA_TOOL_OPTIONS`, `_JAVA_OPTIONS`, `RUSTFLAGS`, `BASH_ENV`, `PERL5OPT`, `CLASSPATH`, `GIT_*`. Whoever commits the list can already commit test code that runs anything, so the real case is a value recorded without review. Satisfier: name that case, then either take an allowlist of shapes or record the residual risk for the Maintainer's disposition. The planted case should also use an uncovered name such as `NODE_OPTIONS` to show the limit.
4. **Read side is unspecified.** `_validate` refuses any name outside `_NAMES` even on read (line 146). If a project removes a name from its list, a record that still holds it may fail to load for every reader. Satisfier: say whether that is a loud failure or an ignored entry, and add the removed-name case to the verification plan.
5. **`environment check` counts unsettled names from `_NAMES`** (lines 505, 527), so every declared name shows as unsettled in each fresh worktree. Satisfier: state that this is intended, or that declared names are listed only.
6. Item 4's clear refusal fixes the misleading message noted in Context; I found nothing else to change.

Not checked: the template twin and CHANGELOG surfaces.
