# Plan: Meter maps a Windows Codex workdir to a WSL project

**Source proposal**: dev/proposals/archive/2026-12-02-claude-meter-windows-workdir-mapping.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: `dev/rules/protected-surfaces.md` (`dev/tools/meter.py` is not listed; the template copy is, see "The work"); `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Development lifecycle"

## Build summary

Let the operator bind one exact Windows Codex folder label to one configured WSL project in `~/.cairn/meter.json`, so Windows Codex Desktop usage is counted for that project (issue #109) without opening the Windows folder or reading any extra log.

## What exists

`dev/tools/meter.py` already has a closed config validator (`validate_config_bytes`, lines 239-303), a text-only Windows path check (`_windows_absolute_parts`, line 1791, and `_windows_component`, line 1773), and exact-text project matching in four Codex places. Reuse all of it; the one new piece is a small matching helper. `templates/skills/_lib/meter.py` is a byte-identical shipped copy. Tests live in `tests/test_meter.py`.

## The work

1. `dev/tools/meter.py` `validate_config_bytes`: allow optional key `workdir_maps` (line 248) and copy it into the result dict (lines 289-291). Each entry has exactly `source, workdir, project`. Refuse: unknown source, a source whose tool is not `codex`, unknown project alias, a `workdir` that fails `_windows_absolute_parts`, a `workdir` equal to a configured project `path`, a repeated `(source, workdir)` pair, more than 64 entries. Compare labels as exact text.
2. Same file, one helper `_codex_project_for(cwd, source_alias, projects, workdir_maps)`: the project whose `path` equals `cwd`, else the one project mapped from exactly `(source_alias, cwd)`, else none. Replace the equality tests in `_codex_delegation` (line 5482; add the source alias and maps as parameters and update its call at line 5927), the usage match (5996) and the wait match (6194). The spawn-proof check (6380) compares a context `cwd` with the path of a project already chosen by the proof's alias, so it is not a swap: it passes only when the helper's project for that `cwd` is the proof's project.
3. `_codex_context` (line 4944): take the maps and source alias from its caller (line 5893, which already holds `config` and `aliases`). Off Windows, accept a Windows-shaped `cwd` only when its `(source, cwd)` pair is mapped; reject any other as today. The Windows branch is unchanged.
4. Leave `_conversation_project` (Antigravity, line 4185) and `_project_for_folder` (Claude) alone.
5. The label is never joined to a path, opened, written to the ledger, summary or report. Reads still come only from `sources` roots; `source_root_approved` still gates attribution.
6. Copy `dev/tools/meter.py` to `templates/skills/_lib/meter.py` so they stay byte-identical (`cmp`). Then lock it: `python install/scaffold.py upgrade --target . --finalize dev/tools/meter.py`, then `python install/verify_integrity.py --target .`, reading both exit codes. The lock entry for `dev/tools/meter.py` was already behind before this plan (hash mismatch at commit 749d523b8; about 18 other mismatches exist and are not this plan's), so report whether the entry is clean after the step.
7. `dev/measurement/README.md`: document `workdir_maps` in the "Opt-in Meter collection" bullet with a made-up example, and say a map change does not re-attribute events already in the ledger.

The template copy `templates/skills/_lib/meter.py` is a Python template (high-risk in `dev/rules/protected-surfaces.md`); it does not raise the tier because the change adds no new outside-input path and reads no wider than before.

Doctrine surface: none. Layer: descriptive (measurement README). Windows labels are made up in every example and test.

## Scope check

The same as the proposal. Maintainer's word: "Accept, standard (Recommended)" (Decision, 2026-12-02).

## Shown working

Added to `tests/test_meter.py`, with synthetic logs and config only:

* a mapped Windows label and an unrelated label with the same last folder name: only the mapped record reaches the project export;
* a label mapped under source A does not attribute a record from source B (the pair is the key);
* a mapped label in a record from an unapproved source root stays unattributed;
* an unmapped Windows `cwd` is still rejected off Windows as before;
* the config refusals of step 1 as one parameterized test (including a `workdir` equal to a project path), and one case that a valid `workdir_maps` key survives into the result dict;
* the label does not appear in the summary or report output.

`cmp dev/tools/meter.py templates/skills/_lib/meter.py`. For the README, `python tests/check_cairn.py` and `python dev/tools/claim_check.py` on the changed files. The implementer runs these tests and gates, then one recorded run of the finished code through the graph runner: `conda_envs/cairn/bin/python dev/tools/test_graph_run.py run --files tests/test_meter.py` (one file). The full suite is not run. No scientific result is touched, so no independent scientific check applies.

## Plan review -- Claude (Sonnet 5.5), Reviewer -- 2026-12-02

**Tier**: standard (ordinary pass, commit 98a2aace3)

**Verdict: REVISE (small).** The plan matches the accepted proposal and the four match sites are the real ones. Two additions are needed before implementation: the lockfile step, and the run of finished code through the graph runner.

I read `dev/tools/meter.py` and `dev/.cairn/cairn-lock.yml`, and compared the two meter copies with `cmp` (identical). I ran no test, no graph and no pytest, and read no log or consent config.

**Match sites (checked).** All four are real: `_codex_delegation` (5473, test at 5482, call at 5927), the usage match (5996), the wait match (6194) and the spawn-proof check (6380). `_codex_context` is at 4944 and its caller at 5893; `validate_config_bytes` has the closed key set at 248 and the result dict at 289-291. One difference: site 6380 is not a search over projects. It compares a context `cwd` with the path of an already-chosen project (found by alias from the proof). The helper returns a project, so there the step must read "the helper's project is the proof's project" and not "replace the equality". Say so, or a mapped label will pass for the wrong project there.

**Tests would fail on today's code.** Yes for each listed case. Today a Windows-shaped `cwd` is rejected off Windows, so the mapped-label case produces no project rows, and `validate_config_bytes` refuses the unknown `workdir_maps` key, so every config case fails before the change. Two cases would pass on today's code, and that is fine because they guard the new code: the unapproved-root case and the unmapped-label case. Name one more test the plan lacks: a mapped label under source A must not attribute a record from source B (the pair, not the label, is the key).

**Findings**

1. **Lockfile is missing (should fix).** `dev/.cairn/cairn-lock.yml` tracks `dev/tools/meter.py` (src `skills/_lib/meter.py`, `verbatim: true`, with `hash` and `base_hash`). A change to `meter.py` leaves the lock stale. The plan has `cmp` but no lock step. Add: after the copy, run `install/scaffold.py upgrade --finalize` scoped to `dev/tools/meter.py`, then `install/verify_integrity.py --target .`, as the archived plan 2026-11-22-antigravity-reader.md did, and read both exit codes. The lock is "tool-owned; regenerate-only", so no hand edit. Not checked by me: the lock's `meter.py` hash already differs from the file's current sha256 at this commit (I did not run `verify_integrity.py`), so the implementer should note whether the lock was already behind before the change.
2. **Graph runner (should fix).** The standing direction is that every run of finished code goes through the graph runner, recorded; plain pytest records nothing. The plan's "Shown working" names only the new tests and says the graph waits for the Maintainer. Change to: tests are written and checked with plain pytest and deleted or kept as the plan says, then the finished code gets one `python -B dev/tools/test_graph_run.py run --files tests/test_meter.py` (one file, under the ten-file limit), recorded, on the host and at the time the Maintainer approves. Per the standing memory, no graph run starts before the Maintainer says ready to ship.
3. **Surface label (small).** The plan says the Meter is not a listed high-risk surface. That holds for `dev/tools/meter.py`, but `templates/skills/_lib/meter.py` is a Python template, and `dev/rules/protected-surfaces.md` lists Python templates. The heavy test is not met (no new outside-input path, no wider read), so standard stands; say in one line that the template copy was weighed and why it does not raise the tier.
4. **Test count (small).** One config refusal per rule is about nine cases. Make it one parameterized test, as `dev/agent_collaboration.md` > "Verification" asks (one parameterized check per refusal class).

Not a finding, a note: the label reaches the ledger only through the existing context digest (line 6042), which the plan already allows. The plan's step 5 and its "label not in summary or report" test cover the rest.

**Foundations.** The plan finishes the accepted outcome with one helper and one validation block. Nothing in the proposal is dropped (Scope delta: none). No rule weakens.

**Does any rule weaken or disappear?** No.

## Response to the plan review -- Developer, 2026-12-02

All four findings are folded into the plan above: the scoped lock step and the note that meter.py's lock entry was already behind (finding 1); the recorded graph run of `tests/test_meter.py` (2); one line on why the template copy does not raise the tier (3); one parameterized refusal test (4). Also folded in: site 6380 checks that the mapped project is the proof's project, and a test that a label mapped under one source does not attribute a record from another.

## Code review -- Claude (Sonnet 5.5), Reviewer -- 2026-12-02

**Verdict: REVISE (small).** Commit 215975231 keeps the promise in code. One test gap remains.

**Finding 1 (should fix): three of the four match sites have no test that reaches them.** Every new test drives only the usage site (`token_usage_record`), because `codex_log` has no spawn or wait records (no `collab_agent_spawn_end` or wait lines in `tests/test_meter.py`). Nothing exercises `_codex_delegation`, the wait match, or the spawn-proof check at `_codex_project_for(...) is project`. The plan named the proof check as the one that must compare the mapped project with the proof's project. Reverting that line to the old `cwd == project["path"]`, or dropping the identity test, would pass all 34 tests. Add one test for the proof site: a mapped label whose map points at project B must not confirm a spawn proof naming project A (and does confirm one naming B). A wait-site case is optional.

Checked by reading: the helper, the four swaps, off-Windows `_codex_context` (mapped only for an exact `(source, cwd)` pair), the closed refusals (all eight listed are in `_validate_workdir_maps`), source key (`source_alias` is None when roots are ambiguous, so nothing maps), the label never joined to a path. By running: `pytest tests/test_meter.py` once, 34 passed; `cmp` of the two meter copies, identical. Not run: mutation of the code, the other sites.

## Response to the code review -- Developer, 2026-12-02

Finding 1 is closed with tests, no code change. Three tests reach the delegation, spawn-proof and wait sites through `read_records` with a spawn record and a test-command wait: a label mapped to one of two projects confirms a spawn proof only for that project (both directions), an unmapped label confirms none, and a wait ties to the mapped project only. Each site was reverted to the old equality in turn: the proof-check and delegation reverts each fail the spawn test, the wait revert fails the wait test; the code was restored and the two meter copies are identical.

## Code review follow-up -- Claude (Sonnet 5.5), Reviewer -- 2026-12-02

**Verdict: ACCEPT.** Commit b8d56fc9f closes finding 1. The new tests drive the delegation, spawn-proof and wait sites with two projects and a mapped label. By reading, each would fail if its site reverted to path equality, because a mapped label equals no project path. I ran `pytest tests/test_meter.py` once: 38 passed. I did not repeat the implementer's mutation runs.

## Plan costs

Saved Meter report age 456 min. Overall coverage is unknown. Recent attribution recovery was partial. 7870 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown |

Commits: 8 before the archive commit (changed the plan or name it).
