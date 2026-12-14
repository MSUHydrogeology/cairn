# A graph run works on the first try

**Author**: Claude (coordinator)
**Status**: accepted
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-14
**Reviews**: proposal usual c7f485f20 (Reviewer, 2026-12-14)
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Decision summary

An agent asking the test graph to run its own few test files should get a run, not a series of refusals that each reveal one more requirement. When the only change is Cairn's own runner files as committed at HEAD, the graph runs the environment-check files itself without being asked. Whenever it needs them, it adds them without the caller listing them and counts them apart from the caller's ten files, under a ceiling of their own. Any stop that remains names every condition at once.

## Context

The Maintainer, 2026-12-14: "An agent shouldn't have to try multiple attempts and fail like that."

What happened. The implementer of the project environment settings plan changed the Python runner files, committed (`e5eb2bbb6`), and then tried to run its six test files through the graph:

1. `test_graph.py run` stopped: "this environment differs from the one the graph last accepted: the python runner (its installed program or Cairn's runner files) … run again with --new-environment; the canary files run first."
2. With `--new-environment` and its six files, the graph refused: "general canary requires" six files under `tests/unit/`, then "environment not accepted; include all required canary files".
3. Six files plus six environment-check ("canary") files is twelve, over the routine limit of ten. The implementer did not reach that refusal; the preview of the same twelve files at `0c7d2d3d6` says "initial launches require --maintainer-approved 12: 12 test files on darwin". An implementer cannot give that approval.

It then copied its new test functions into temporary files and ran plain `pytest` on them outside the repository, with `-c /dev/null`, under plain `python` (3.12.9, not the recorded 3.13.13). That run loaded neither `tests/conftest.py` nor the project's pytest settings, and it recorded nothing. `dev/rules/testing.md` already says "When the graph run is deferred, commit and wait for it; do not check the change with plain `pytest` meanwhile." The rule was clear; the agent was blocked and worked around the block.

What exists today:
- A change to Cairn's runner files counts as an environment change (`_environment_change_notice`, `dev/tools/_test_graph/core/run.py:720`). Measured with `git log --since=2026-11-14`: 38 commits touched `dev/tools/_test_graph/languages/python/` or `core/process.py`. Each makes the next run an environment change.
- The caller must name every canary file itself; `run_ordinary` returns 4 when one is missing (`run.py:1364`).
- Canaries count toward the routine limit (`routine_run_file_threshold`, 10). This repository has six (`canary_folders = ["unit"]`), so any runner change tested with more than four of the caller's own files needs approval.
- `--preview` reports one stop at a time: without `--new-environment` it stops at the environment change; with it and six files, it listed the canaries but said nothing about approval, because the canaries were not yet in the count.

## Proposal

1. **A committed runner change needs no flag.** Today each runner's entry in the environment record (`@runner:<name>` under `programs`) is one identity that mixes the digest of Cairn's runner files with the interpreter's stamp, the settings, the pytest version and watched packages, and `is_admitted` (`core/status.py:562`) matches it whole. The runner-file digest becomes its own part of that entry. When every difference from the accepted environment is in runner-file digests, and the runner files the graph hashed are the same bytes as at HEAD, the graph runs the canaries first and goes on, as `--new-environment` does now. Anything else that differs, alone or together with runner files, stops as today and asks for `--new-environment`: a different interpreter, package set, settings or program is the host changing under the caller, and uncommitted runner edits are not what the run's private checkout will test.
2. **The graph adds the canaries itself.** Whenever an environment change is being accepted, the graph adds every canary file it would otherwise refuse the run for missing: the general canaries, marked canaries, the conditional general fallback, and host-only canaries on their host. The caller lists only its own files.
3. **Canaries are counted apart.** The routine limit, and an approval, cover the files the caller asked for. Canaries are the graph's fixed cost of accepting an environment, reported separately in the preview and the result, under a ceiling of their own equal to the routine limit: a project whose canaries alone exceed it still needs an approval that counts them, so a wide `canary_folders` cannot start an unbounded, unapproved run. The broad-run guard in `tests/conftest.py` counts the same way.
4. **One stop, all conditions.** When a run cannot start, the message (and `--preview`) lists every condition at once: the environment change, the canaries it will add, the count, and whether approval is needed. It gives the command without the approval flag, and names the approval as a separate step for whoever may give it, as today's refusal does ("Ask the Maintainer to approve this host and these 12 files, then use --maintainer-approved 12"), so a printed command cannot be pasted as a self-approval. An agent that cannot give the approval hands back once.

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

Measured: steps 1 and 2 above quote the implementer's saved run outputs, which are in an uncommitted session scratchpad and not kept; step 3 quotes the coordinator's preview at `0c7d2d3d6`. The 38-commit count and the six canaries are from `git log` and `pyproject.toml` at `0c7d2d3d6`.

Shown working through the graph's own tests, extended in their existing files:
- After a committed runner-file change, `run --files <one test>` runs the canaries and the test with no flag, and accepts the environment when they pass.
- A failing canary still leaves the environment unaccepted and records nothing for the caller's files.
- An interpreter or settings change, alone or with a runner-file change, still stops and asks for `--new-environment`; so does an uncommitted runner-file edit.
- Marked and host-only canaries are added the same way as the general ones.
- Canaries over their own ceiling need an approval that counts them.
- Ten caller files plus the canaries run without approval; eleven caller files stop once, listing every condition and naming the approval of 11 as a separate step.
- The broad-run guard accepts the same run.

## Review outcomes

1. Taken: item 1 makes the runner-file digest its own part of each runner's entry and applies only when every difference is there; any other difference, alone or together, stops as today.
2. Taken: item 1 also requires the hashed runner files to equal HEAD, and the Evidence plan tests an uncommitted runner edit.
3. Taken: item 3 gives canaries a ceiling of their own equal to the routine limit.
4. Taken: item 4 keeps the approval as a named step outside the printed command.
5. Taken: item 2 covers general, marked, fallback and host-only canaries, and the Evidence plan tests marked and host-only ones.
6. Taken: step 3 now quotes the coordinator's measured preview at `0c7d2d3d6`, and Evidence says the implementer's outputs are not kept; the line citation is corrected to `run.py:1364`.

## Decision -- Maintainer -- 2026-12-14

**Tier**: light

**ACCEPTED.** The Maintainer's words, verbatim:

> "Yes, I accept the graph-runs-in-one-try proposal at light tier"

## Implementation verification -- Claude (coordinator) -- 2026-12-14

Implemented in `7a7b36948` (the change in `core/run.py`, `status.py`, `environment.py`, `cli.py`, `languages/__init__.py` and `interpreted.py`, their shipped twins, `dev/modules/test-graph.md` and its twin, `tests/README.md`, lock hashes) and `e8f10cc92` (tests), with fixes `f5f1da0b0` and `882df2440` (the implementer's own new tests) and `98c50c8f2` (two tests in `tests/test_interpreted_rows.py` still passed the full runner binding where the run now approves `core_binding`). `tests/conftest.py` is unchanged: its broad-run guard counts per launch and already accepts a launch the graph approved.

Checked, on the Mac, Python 3.13.13, through the graph:
- `tests/test_test_graph_store.py` (the new preview cases: a runner-file-only change, any other or uncommitted difference stopping once with every condition, canaries counted apart, their ceiling, marked canaries), by the implementer, with the six canaries; environment accepted. The first run after the change needed `--new-environment` once, because the runner record changed shape.
- `tests/release/test_test_graph_port.py` (a committed runner edit and a failing canary), `tests/test_native_runners.py` and four other files, by the coordinator at `6db65dab5`: five passed; `tests/test_interpreted_rows.py` failed as above and passed at `98c50c8f2`.
- The behaviour itself: at `6db65dab5`, after the runner files had changed, `run --preview --files` with six files and no flag answered with one plan of six files and no refusal.

Not checked: Linux and Windows have not run these files since the change; that waits for the next grouped refresh. Host-only canaries have no new test; the existing cross-platform port test exercises that path and has not run off the Mac.

