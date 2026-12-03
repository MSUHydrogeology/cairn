# Plan: Port Cairn's complete test graph

**Source proposal**: dev/proposals/archive/2026-11-23-claude-faster-testing.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-24
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/conventions.md, dev/rules/working-agreements.md, dev/rules/planning-board.md
**In brief**: Bring Cairn the reviewed selector, runner and plug-in, with a focused way to start and fill its graph.

## Build summary

Port the three tools together. Cairn can ask the same runner to run named tests and record their results even when the graph starts empty. The graph keeps its origin and environment safeguards. Certification wiring, full promise coverage and adopter packaging have their own board homes.

## Source proposal

The [accepted Step 2 proposal](../../proposals/archive/2026-11-23-claude-faster-testing.md) uses the whole graph and fills evidence gaps through focused runs. Start with modflow_tools commit `87cf497d6cd2346c571b582c0903043a3654e6e2`, reviewed in its archived 2026-11-24 test graph rename plan. Bring its three tools to `dev/tools/test_graph.py`, `dev/tools/test_graph_run.py` and `dev/tools/test_graph_plugin.py`.

The Maintainer confirmed in chat on 2026-11-24:

> This is a fork of the author's own IP, being released under Cairn's license.

## Scope

Add the three tools and a package-free `[tool.test_graph]` table in `pyproject.toml`. Use the existing project roots and the graph's top-level origin checks. Configure `dev` and `install` as top-level code roots so reports cover imports from `dev.tools` and `install`. Configure `canary_folders = ["unit"]` to use `tests/unit/test_merge_module.py` as the existing unit canary. Keep imports, stored formats and the five command names. Use the three tools as one workflow.

Add `run --files PATH ...` to the existing runner for named stale or unrecorded test files, and `--retry` for failed or skipped named files. A valid explicit selection can start an empty graph. Reject duplicate, untracked, out-of-root, linked and non-test paths together before pytest or store creation. Keep the existing environment checks and canary. A named run starts only its needed files and any required canary; do not spread failures outside its selection. Reject combinations with `--full` or `--spot`. Preserve ordinary run and origin behavior and the existing broad-run check.

Apply the tracked and live file checks to required canaries on named runs. If a required canary has no eligible test or fails, stop before the named tests, leave the environment unaccepted, and start no failure spread. Refuse a newer-format store before pytest and recheck at the write boundary before writing blobs or replacing the board.

**Reuse.** The upstream loader supports package-free roots. Check the named files against the tracked listing as well as `_test_paths`'s live path checks. Extend `run_command`, which already folds the plug-in's results and records them after checking input stability. Retain the store format.

### Documentation / doctrine surface

Document the explicit selection in the tool help and the changelog. Keep the current release workflow until the accepted graph-certification change is ready. Adopter delivery stays in v0.10.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Port the reviewed modules and add the Cairn configuration | None | The three tools and `pyproject.toml` |
| C2 | Add bounded starts, verify the public commands, and report the port | C1 | Runner, focused CLI fixture and changelog |

## Acceptance criteria

The installed-in-repo tools run all five upstream command paths under the Cairn table. In a package-free fixture, a named run on an empty graph records its required canary and specified test through the real plug-in, leaves an unrelated test unrecorded, and reuses the valid pass on a later named run. A failed named check stays failed. A failed or ineligible required canary leaves the environment unaccepted and starts no named checks. Invalid requested files leave the store unchanged. A newer store retains identical board bytes and blob names. `status` and `certify` read the same records and identify remaining gaps.

## Scope delta

**Scope delta**: preserved across Step 2. This phase covers the port and focused starts. Full source coverage, parallel qualification and release integration remain on the board.

## Verification

Use one small package-free CLI fixture for named execution, pass reuse, status and certification state, and focused controls for invalid selections, canary refusal and newer-store refusal. Confirm the port's declared roots against the current tree and run prose checks. A real test suite, release certification and signing are outside the port fixture.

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

## Plan review -- GPT-6.2 Sol (Security Review) -- 2026-11-24

```
Reviewed commit: 0bf33aa06eed7b9bcc6edb75aa05fef2d6aca063
```

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

The port can fill gaps through the reviewed runner while Cairn retains its existing release checks.

**Foundations**

1. **Should this happen as framed?** Yes, after specifying the guards below. The archived modflow_tools review names `87cf497d` and records package-free origin and store refusal evidence.
2. **Best alternative.** Constrain `run_command` and reuse its live path, origin and input-stability checks. Upstream runner lines 1281–1306, 1487–1503 and 1600–1611.
3. **What would show it wrong?** An untracked test runs during a named start, a failed canary accepts the environment, or a newer store gains blobs. Upstream runner lines 1232–1245, 1617–1640 and 1642–1687.

**Blocking — canary.** The tests root is walked, so its canary listing can include untracked files. Upstream selector lines 658–700 and 1871. Add to Scope: “Apply the tracked and live file checks to required canaries on named runs. If a required canary has no eligible test or fails, stop before the named tests, leave the environment unaccepted, and start no failure spread.” Exercise the refusal in the CLI fixture.

**Blocking — newer store.** Upstream `read_board` presents newer formats as empty, and `record` writes blobs before `write_board` refuses replacement. Upstream runner lines 402–429, 633–639 and 1617–1640. Add to Scope: “Refuse a newer-format store before pytest and recheck at the write boundary before writing blobs or replacing the board.” Check unchanged board bytes and blob names.

**Blocking — origins.** The loader omits nested code roots from origin reports. Upstream selector lines 2128–2131. Add to Scope: “Configure `dev` and `install` as top-level code roots so reports cover imports from `dev.tools` and `install`.”

**Coverage.** Static review of the committed plan, source and upstream review. The broad-run guard and later certification boundary remain in place (`tests/conftest.py` lines 463–506, board rows 37–38). No tests, platform runs or release verification.

## Plan review response -- Codex -- 2026-11-24

Applied all four blocking findings from the two reviews in `44807713`. Scope names the tracked unit canary, its refusal on no eligible test or failure, the two newer-format checks, and the top-level code roots. Acceptance and verification cover those refusals. No change to the accepted outcomes. Elapsed and tokens unknown.

## Implementation verification -- Codex -- 2026-11-24

Implementation `bdb3e0dd`. Three focused fixture cases covered all five commands with the Cairn configuration and real plug-in on macOS Python 3.13.13. The two refusal cases passed on the first invocation. A status assertion assumed green files were named individually; corrected the fixture and retried only that case (1 passed in 1.86 seconds). Named runs reused passes and left unrelated files untouched, refused an ineligible or failed canary, and left newer board bytes and blob names unchanged before execution and at recording. The selector also ran against the committed Cairn tree. Claims, local links and diff checks passed. No full suite, native cross-platform test, certification or signing ran. Tokens unknown.

**Benefit versus cost**: able to start with a package-free graph and record focused evidence. The focused run and corrected case took 5.24 seconds in total. No new adopter tool or release requirement.

## Code review -- GPT-6.1 Terra -- 2026-11-24

**Reviewed commit**: bdb3e0ddaec1b95a856e0cd7959b1bb7980da038
**Obligation**: Internal
**Verdict**: PASS
**Elapsed**: unknown
**Tokens**: unknown

The port lets Cairn begin a package-free test graph with named runs while retaining the upstream workflow and environment checks.

1. **Should this happen as framed?** Yes. The Cairn table names `dev` and `install` as top-level code roots and the existing unit canary; the fixture uses that table with the real plug-in.
2. **Best alternative.** Extend the existing runner as done here: `run_command` uses its report and input-stability checks to select and record named files, instead of a separate recorder.
3. **What would show it wrong?** Starting an invalid path, spreading a named failure, losing a valid pass, or changing a newer board would break the contract. The named selection and canary checks, `spread`, and `write_board` guards address those paths; `tests/test_test_graph_port.py` exercises public commands, pass reuse, failed and ineligible canaries, failure and gap state, and newer-store refusal.

**Coverage and gaps.** Static review of the committed implementation, table, fixture and reported verification. The fixture invokes all five commands. No tests were rerun, and this pass did not cover the full upstream source, other platforms, certification, or Security Review. No findings.

## Code review -- GPT-6.2 Sol (Security Review) -- 2026-11-24

```
Reviewed commit: bdb3e0ddaec1b95a856e0cd7959b1bb7980da038
```

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: about two minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Yes, with both guards enforced at use. The Cairn table names `dev`, `install` and the tracked unit canary, and the selector and plug-in Git blobs match upstream `87cf497d`.
2. **Best alternative.** Reuse the existing launch and write paths for the guards. `dev/tools/test_graph_run.py:1646` and `dev/tools/test_graph_run.py:603`.
3. **What would show it wrong?** A named file runs after it leaves the index, or a run refuses a newer board after adding blobs. The current ordering allows both cases.

**Blocking — tracked eligibility.** Tracking is checked at line 1611. Removing a file from the index while keeping its bytes during the canary evades lines 1651–1652 and 1741. At line 1648, immediately before `start_pytest` in named mode, re-read `_tracked_tests`, intersect it with `paths`, and reapply `_test_paths`. Refuse the entire start if Git fails or any path is missing from the filtered result.

**Blocking — newer-store refusal.** `write_board` runs its blob-writing callback at line 648 before the newer-format check at line 662. A concurrent publisher can advance the format between those checks. Serialize lines 643–689 under one store-wide writer lock shared by graph versions using this store. Keep both format checks inside the lock. Both write paths already call `write_board`.

**Coverage and gaps.** Compared the committed runner, table, fixture and `871f1b08` evidence, including origin checks, failure spread and the unchanged broad-run guard and release files. No suite, worker, certification or signing runs, nor protection against direct Git-directory edits that bypass the graph writer protocol.

## Implementation closeout -- Codex -- 2026-11-24

The Cairn table and three tools deliver all five commands, named cold starts, pass reuse, and visible gaps from the same graph. `c9505cd7` closes both Security Review findings. Named launches recheck Git tracking and live eligibility. Cooperating writers hold one store-wide lock through format checks, blob writes, board replacement and cleanup. The three public CLI cases passed on macOS Python 3.13.13 in 4.72 seconds, including tracking changes between starts, canary failure, newer-store refusal and a busy writer. Cross-platform worker behavior, release certification and signing were outside the port.

Remaining: Qualify parallel runs and integrate the graph verdict with Cairn's release roster. Home: `dev/PLANNING.md`, Step 2 test graph and signing.

Remaining: Migrate the rest of Cairn's source promises and test guards. Home: `dev/PLANNING.md`, Step 2 source promises.

Elapsed and tokens unknown apart from the recorded check durations. The local Meter export has no per-plan measurements for these steps.

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Close named launch and store writer findings | gpt-6.2-sol | high | 122 | 3344864.8 | unknown |
| Record C2 verification and hand off code review | gpt-6.2-sol | high | 21 | 407964.8 | unknown |
| C1 Port the upstream modules and add Cairn roots | gpt-6.2-sol | high | 25 | 480696.4 | unknown |
| Close plan review findings | gpt-6.2-sol | high | 15 | 201152 | unknown |

Commits: 12 before the archive commit (changed the plan or name it).
