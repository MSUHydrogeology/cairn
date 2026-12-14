# A graph run works on the first try

**Author**: Claude (coordinator)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

An agent asking the test graph to run its own few test files should get a run, not a series of refusals that each reveal one more requirement. After a committed change to Cairn's own runner files, the graph runs the environment-check files itself without being asked, adds them without the caller listing them, and leaves them out of the ten-file count; any stop that remains names every condition and the one command that would work.

## Context

The Maintainer, 2026-12-14: "An agent shouldn't have to try multiple attempts and fail like that."

What happened. The implementer of the project environment settings plan changed the Python runner files, committed (`e5eb2bbb6`), and then tried to run its six test files through the graph:

1. `test_graph.py run` stopped: "this environment differs from the one the graph last accepted: the python runner (its installed program or Cairn's runner files) … run again with --new-environment; the canary files run first."
2. With `--new-environment` and its six files, the graph refused: "general canary requires" six files under `tests/unit/`, then "environment not accepted; include all required canary files".
3. Six files plus six environment-check ("canary") files is twelve, over the routine limit of ten, which needs the Maintainer's approval. The implementer could not give that.

It then copied its new test functions into temporary files and ran plain `pytest` on them outside the repository, with `-c /dev/null`, under plain `python` (3.12.9, not the recorded 3.13.13). That run loaded neither `tests/conftest.py` nor the project's pytest settings, and it recorded nothing. `dev/rules/testing.md` already says "When the graph run is deferred, commit and wait for it; do not check the change with plain `pytest` meanwhile." The rule was clear; the agent was blocked and worked around the block.

What exists today:
- A change to Cairn's runner files counts as an environment change (`_environment_change_notice`, `dev/tools/_test_graph/core/run.py:720`). Measured with `git log --since=2026-11-14`: 38 commits touched `dev/tools/_test_graph/languages/python/` or `core/process.py`. Each makes the next run an environment change.
- The caller must name every canary file itself; `run_ordinary` returns 4 when one is missing (`run.py:1331`).
- Canaries count toward the routine limit (`routine_run_file_threshold`, 10). This repository has six (`canary_folders = ["unit"]`), so any runner change tested with more than four of the caller's own files needs approval.
- `--preview` reports one stop at a time: without `--new-environment` it stops at the environment change; with it and six files, it listed the canaries but said nothing about approval, because the canaries were not yet in the count.

## Proposal

1. **A committed runner change needs no flag.** When the only difference from the accepted environment is Cairn's own runner files at HEAD, the graph runs the canaries first and goes on, as `--new-environment` does now. A different interpreter, package set or program on the host still stops and asks for `--new-environment`: that is the host changing under the caller, which deserves a deliberate yes.
2. **The graph adds the canaries itself.** Whenever an environment change is being accepted, the graph adds every required canary file to the run. The caller lists only its own files.
3. **Canaries do not count toward the routine limit.** The limit, and an approval, cover the files the caller asked for. Canaries are the graph's fixed cost of accepting an environment and are reported separately in the preview and the result. The broad-run guard in `tests/conftest.py` counts the same way.
4. **One stop, all conditions.** When a run cannot start, the message (and `--preview`) lists every condition at once and ends with the single command that would run, for example the `--new-environment` flag and `--maintainer-approved <count>` together. An agent that cannot give the approval hands back that command once.

What it touches: `core/run.py` (environment check, canary batches, scope count, preview and refusal messages), `core/cli.py` if the flag handling moves, the broad-run guard in `tests/conftest.py`, the shipped twins under `templates/modules/default-on/_test_graph/`, the module page and its twin, and the graph's own tests of these refusals. It changes what runs and when a run stops, not which tests a change selects. Cost to keep: less than today, since three refusal paths become one.

What could go wrong: a runner change that breaks every test now runs the canaries without a flag. They run first and the environment is not accepted if they fail, as with `--new-environment` today, so no result is recorded against a broken runner.

## Rationale

The testing rule asks for the fewest checks that show a change is right, run once, through the graph. Today the graph makes the ordinary case (change the runner, test the change) need two or three tries and, often, an approval the implementer cannot give. Removing the block serves the rule better than restating it: an agent with a working route has no reason to go around it.

## Alternatives considered

- **Do nothing; rely on the rule.** The rule already forbids what happened. It was broken under a block that will recur with every runner change.
- **Add wording that a copy of a permanent test is not temporary test code.** It closes one route and leaves the block; the next workaround finds another.
- **Raise the routine limit.** It hides the canary cost inside the caller's count and weakens the limit for everything else.
- **Keep the flag and only improve the messages (item 4 alone).** Fewer surprises, but still a failed first try after every runner change.

## Documentation / doctrine surface

Descriptive: `dev/modules/test-graph.md` step 4 ("must include the canary files the runner names") and its twin `templates/modules/default-on/test-graph.md`; `tests/README.md` > "Approve a larger run", which says what the count covers. No change to `dev/rules/testing.md`: it already says how to run tests.

## Evidence / verification plan

Measured: the sequence above is from the implementer's saved outputs in this session's scratchpad (`run1.txt`, `run2.txt`) and its report; the 38-commit count and the six canaries are from `git log` and `pyproject.toml` at `0c7d2d3d6`.

Shown working through the graph's own tests, extended in their existing files:
- After a committed runner-file change, `run --files <one test>` runs the canaries and the test with no flag, and accepts the environment when they pass.
- A failing canary still leaves the environment unaccepted and records nothing for the caller's files.
- An interpreter change still stops and asks for `--new-environment`.
- Ten caller files plus the canaries run without approval; eleven caller files stop once, naming `--maintainer-approved 11` and the full command.
- The broad-run guard accepts the same run.

## Review: proposal, light, 2026-12-14 (Reviewer, Claude)

No verdict; these are findings with what closes each. Checked against the tree at `0b9f31b4c`: the 38 runner commits and the six canaries (`canary_folders = ["unit"]`) are correct; `run.py:720` is the notice. `run.py:1331` is the Promises text, not the refusal (the `return 4` is near line 1364), a small drift.

1. **Item 1 has no way to tell "only runner files changed" apart.** The graph compares one fingerprint. The python runner's identity (`languages/python/runner.py` `_identity`) mixes the runner-file hashes with the project interpreter's observation (`stamp`), the settings hash, pytest's version and watched packages, and `is_admitted` (`core/status.py:562`) matches the whole identity exactly. The notice's "its installed program or Cairn's runner files" shows the graph cannot say which one changed. Close it: state how the runner-file hashes are compared separately (for example, the changed keys of the identity are all runner-file keys), and say what happens when runner files and settings both changed.
2. **"Committed" is not shown.** The runner files are hashed from the running tool folder, which can hold uncommitted edits; the run itself uses a private checkout of HEAD. Close it: name the check that the hashed runner bytes equal HEAD's, or the no-flag path would accept an uncommitted runner. Add that case to the verification list.
3. **Item 3 removes the limit's bound on canary cost.** The limit exists to ask the Maintainer before large runs. `canary_folders` is project-set, so an adopter with a wide canary folder gets an unbounded, unapproved run. Close it: either keep a separate canary ceiling, or record that the Maintainer accepts unbounded canary cost, with the measured six here.
4. **Item 4 can teach agents to self-approve.** A printed command ending in `--maintainer-approved <count>` is paste-ready. Close it: print the approval as a named Maintainer step (today's "Ask the Maintainer to approve…" text), with only the non-approval part as a command.
5. **Item 2 meets the marked-canary and Mac-only cases unsaid.** `_canary_batch` drops canary files outside `--files` (`run.py:683-695`); marked canaries, the conditional general fallback and Mac-only canaries (`run.py:439-470`, `952-961`) follow other paths. Close it: say item 2 covers all three or only the general canary.
6. **Evidence limit.** The claim that the implementer could not give the approval is unmeasured: `run2.txt` shows the canary refusal only, and the Context says the preview never reached the count. The sequence is from scratchpad files, not committed. Treat the twelve-file count as the author's arithmetic; say so.

Not run: no graph run or test file, per the review rules.
