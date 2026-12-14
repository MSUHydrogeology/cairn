# Let a project record its own environment settings

**Author**: Claude (coordinator)
**Status**: accepted
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: proposal usual cf02adf6a (Claude (Reviewer), 2026-12-14)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Development environments](../../rules/development-environment.md)

## Decision summary

Let a project declare its own environment setting names in a committed list, so each worktree's environment record can hold their values and the test graph passes them to the project's tests in every language and in every run, ordinary and release, each as `CAIRN_SETTING_<NAME>`.

## Context

- The environment record's `settings` section accepts four names only: `CAIRN_JUNIT`, `CAIRN_GSON`, `CAIRN_JULIA_DEPOT` and `CAIRN_CARGO_HOME` (`_NAMES` in `dev/tools/_session/environment.py:31`). `session.py environment set settings <other name> ...` is refused with "the value has an invalid shape", which does not say the name is the problem.
- In a release run (`run --release`), the test graph passes every settled `settings` entry into a Python test's environment (`execution_environment`, `dev/tools/_test_graph/languages/python/runner.py:711`), and since `585d1ea6d` each settled recorded folder as `CAIRN_FOLDER_<NAME>`. An ordinary run passes only the caller's own environment (the `else` branch at `runner.py:344`), so a recorded value does not reach it. Other languages' children get a fixed environment (`process.child_env`, `core/process.py`), with only the specific names each runner adds.
- On 2026-12-14 Cairn's own reference-model folder had no place in the record. It moved under the recorded run folder (`585d1ea6d`). The Maintainer asked: "Won't adopters also have their own custom environment parameters? We don't have to ship ours."
- An adopter's tests may need a data folder, a licence server or a solver path. Today such a value lives only in someone's shell: it is not recorded with the worktree, and a fresh session does not know it.
- The record's writer is a high-risk surface (`dev/rules/protected-surfaces.md`: "the per-worktree interpreter binding and its shipped/self-hosted readers and writer"). A value passed under its own name would reach every test the graph runs, so a name like `LD_PRELOAD`, `PATH` or `NODE_OPTIONS` would change how test programs start; no list of such names is complete.

## Proposal

1. **A committed list of the project's setting names.** The project names each of its settings in one committed file, with a one-line description and its kind: `path` or `text`. The plan chooses the file and its form. Cairn ships an empty list. The list holds names only, never values.
2. **A name rule.** A declared name is upper case, `[A-Z][A-Z0-9_]{0,63}`, and does not start with `CAIRN_`; Cairn's own names stay built in.
3. **Recording a value.** `session.py environment set settings <NAME> <value>` accepts a declared name. A `path` value is checked as folder settings are today and is settled while the path exists. A `text` value is at most 1,024 characters without control characters and is settled once recorded. The existing credential check (`_PREFIXES`) applies to both; credentials stay in the `credentials` section.
4. **Clear refusals and leftovers.** An undeclared name is refused with a message that names the file where the project declares it. A recorded name the project has since removed from its list is reported by `environment check` as no longer declared and is ignored by every reader; it never stops the record from loading. A declared name with no value shows as unsettled in a fresh worktree, which tells the person what the project needs.
5. **Every language's tests receive them in every run, under their own prefix.** Each settled project setting reaches the test's environment as `CAIRN_SETTING_<NAME>`, in ordinary and release runs alike: for Python in both branches of the environment set-up in `languages/python/runner.py`, and through `process.child_env` for every other runner's test child. The caller's own environment and the drop list still win. Because no tool reads the `CAIRN_SETTING_` prefix, a declared name can never change how a program starts, so the writer keeps no list of refused names. A project's test code reads `CAIRN_SETTING_DATA_DIR`, not `DATA_DIR`.

## Rationale

Adopters' tests depend on values Cairn cannot know. Recording them with the worktree, under names the project reviewed in a commit, keeps those values visible to every session and to the graph, without shipping any project's names to others. The prefix replaces a refused-name list, which could never name every variable a tool reads.

## Alternatives considered

- **Shell variables only.** That is today's state: nothing records the value, and a new session or agent does not know it.
- **Accept any name in the record.** One step, but a recorded `LD_PRELOAD` or `PATH` would reach every test.
- **Pass each setting under its own name, with a list of refused names.** The first draft did this. Names such as `NODE_OPTIONS`, `JAVA_TOOL_OPTIONS`, `RUSTFLAGS` and `BASH_ENV` were missing from it, and any such list stays incomplete.
- **Folders only.** `folders` covers locations but not a licence server, a version string or a switch.

## Documentation / doctrine surface

The test-graph module page and its twin (the settings paragraph), the session tool's environment help and descriptions, `dev/rules/development-environment.md` where it lists recorded entries, and a CHANGELOG line.

## Evidence / verification plan

- The writer's tests through the graph: a declared `path` and a declared `text` name are recorded and read back with their states; an undeclared name and a `CAIRN_` name are refused with their messages; a credential-shaped value is refused; a recorded name later removed from the list is reported and ignored, and the record still loads.
- The runners' tests through the graph: a settled project setting reaches a Python test in an ordinary and a release run, and a native test child, as `CAIRN_SETTING_<NAME>`; an invocation override still wins.
- The Security Review's planted case: a project declares `NODE_OPTIONS` and records `--require=/tmp/planted.js`; the JavaScript test child's `NODE_OPTIONS` is unchanged and only `CAIRN_SETTING_NODE_OPTIONS` carries the value, with the command and result recorded.

## Signals the change is wrong

Adopters declare names but still set them by hand; a recorded value changes a test result without the graph noticing; adopters ask for settings under their own names, so the prefix gets in the way.

## Scope delta

None yet.

## Review outcomes

1. Taken: item 5 passes project settings to every language's test child through `process.child_env`, and Context says what reaches each today.
2. Taken: item 1 gives each name a kind, and item 3 defines when a `path` and a `text` value are settled.
3. Taken: item 5 passes each setting as `CAIRN_SETTING_<NAME>`, so no name can change how a program starts and the refused-name list is gone; the planted case uses `NODE_OPTIONS`.
4. Taken: item 4 reports and ignores a recorded name no longer declared, and the Evidence plan tests it.
5. Taken: item 4 says a declared name without a value shows as unsettled, on purpose.
6. No change needed: the reviewer found nothing further.

## Maintainer addition -- 2026-12-14

> "I need more information on the CAIRN_REFERENCE_RUNS parameter, why isn't it an obvious place? Won't adopters also have their own custom environment parameters? We don't have to ship ours. But, this is a subfolder of our general runs location"

> "Yes, do A, and write up B as a proposal."

## Decision -- Maintainer -- 2026-12-14

**Tier**: heavy

**ACCEPTED.** The Maintainer's words, verbatim:

> "Accepted, go ahead and plan it and move through implementation. You may run the necessary tests to get the graph back to green following this."
