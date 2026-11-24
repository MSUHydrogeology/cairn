# Plan: Port Cairn's complete test graph

<!-- claim-check-allow: dev/tools/test_graph.py, dev/tools/test_graph_run.py, dev/tools/test_graph_plugin.py -->

**Source proposal**: dev/proposals/archive/2026-11-23-claude-faster-testing.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-24
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/conventions.md, dev/rules/working-agreements.md, dev/rules/planning-board.md
**In brief**: Bring Cairn the reviewed selector, runner and plug-in, with a focused way to start and fill its graph.

## Build summary

Port the three tools together. Cairn can ask the same runner to run named tests and record their results even when the graph starts empty. The graph keeps its origin and environment safeguards. Certification wiring, full promise coverage and adopter packaging have their own board homes.

## Source proposal

The [accepted Step 2 proposal](../proposals/archive/2026-11-23-claude-faster-testing.md) uses the whole graph and fills evidence gaps through focused runs. Start with modflow_tools commit `87cf497d6cd2346c571b582c0903043a3654e6e2`, reviewed in its archived 2026-11-24 test graph rename plan. Bring its three tools to `dev/tools/test_graph.py`, `dev/tools/test_graph_run.py` and `dev/tools/test_graph_plugin.py`.

The Maintainer confirmed in chat on 2026-11-24:

> This is a fork of the author's own IP, being released under Cairn's license.

## Scope

Add the three tools and a package-free `[tool.test_graph]` table in `pyproject.toml`. Use the existing project roots and the graph's top-level origin checks. Use a small existing unit canary. Keep imports, stored formats and the five command names. Use the three tools as one workflow.

Add `run --files PATH ...` to the existing runner for named stale or unrecorded test files, and `--retry` for failed or skipped named files. A valid explicit selection can start an empty graph. Reject duplicate, untracked, out-of-root, linked and non-test paths together before pytest or store creation. Keep the existing environment checks and canary. A named run starts only its needed files and any required canary; do not spread failures outside its selection. Reject combinations with `--full` or `--spot`. Preserve ordinary run and origin behavior and the existing broad-run check.

**Reuse.** The upstream loader supports package-free roots. Check the named files against the tracked listing as well as `_test_paths`'s live path checks. Extend `run_command`, which already folds the plug-in's results and records them after checking input stability. Retain the store format.

### Documentation / doctrine surface

Document the explicit selection in the tool help and the changelog. Keep the current release workflow until the accepted graph-certification change is ready. Adopter delivery stays in v0.10.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Port the reviewed modules and add the Cairn configuration | None | The three tools and `pyproject.toml` |
| C2 | Add bounded starts, verify the public commands, and report the port | C1 | Runner, focused CLI fixture and changelog |

## Acceptance criteria

The installed-in-repo tools run all five upstream command paths under the Cairn table. In a package-free fixture, a named run on an empty graph records its required canary and specified test through the real plug-in, leaves an unrelated test unrecorded, and reuses the valid pass on a later named run. A failed named check stays failed. Invalid requested files leave the store unchanged. `status` and `certify` read the same records and identify remaining gaps.

## Scope delta

**Scope delta**: preserved across Step 2. This phase covers the port and focused starts. Full source coverage, parallel qualification and release integration remain on the board.

## Verification

Use one small package-free CLI fixture for named execution, pass reuse, status and certification state, and a focused invalid-selection control. Confirm the port's declared roots against the current tree and run prose checks. A real test suite, release certification and signing are outside the port fixture.

## Plan review -- GPT-6.1 Terra -- 2026-11-24

**Reviewed commit**: 0bf33aa06eed7b9bcc6edb75aa05fef2d6aca063
**Obligation**: Internal
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

The plan brings the reviewed selector, runner and plug-in together, allowing focused runs to begin filling the graph while keeping release certification and the full inventory in their Step 2 board homes.

1. **Should this happen as framed?** Yes, after C1 specifies its canary. Proposal A requires the whole graph, origin checks and bounded selections; the plan retains the three tools, five commands, existing release workflow and package-free configuration. The Maintainer's recorded license direction permits the stated fork. The plan's cap leaves the remaining work on the Step 2 board.
2. **Best alternative.** Extend the upstream runner rather than build a second recorder: `run_command` folds plug-in results and checks that the input snapshot did not change before recording. The proposed fixture exercises the public commands and real plug-in.
3. **What would show it wrong?** A named run that spreads a failure outside its selection, records an invalid request, or cannot reuse its pass would break the stated bounded workflow. The source runner spreads failures in both canary and ordinary paths, so C2 must cover both while retaining ordinary behavior.

**Blocking — C1 canary is not specified.** The plan says “Use a small existing unit canary,” but the source `test_graph_run.py` `_general_files` selects all listed test files under configured `canary_folders`, not an individual file. The implementer cannot choose the required configuration from the plan. Replace that sentence with “Configure `canary_folders = ["unit"]` to use `tests/unit/test_merge_module.py` as the existing unit canary.” At the reviewed commit it is the only tracked file under `tests/unit`.

**Coverage and gaps.** Static review of the committed plan, proposal A and E, board, source runner selection, canary and configuration validation, and the tracked unit folder. Searched the Cairn tools and tests for a graph implementation and used the upstream `test_graph` names as a positive control; no existing Cairn implementation appeared in that search. No tests, full source audit, implementation, certification, or Security Review were performed. Future additions under `tests/unit` would also enter this folder-based canary.
