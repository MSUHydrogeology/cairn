# Plan: Meter maps a Windows Codex workdir to a WSL project

**Source proposal**: dev/proposals/archive/2026-12-02-claude-meter-windows-workdir-mapping.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: `dev/rules/protected-surfaces.md` (the Meter is not a listed high-risk surface); `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Development lifecycle"

## Build summary

Let the operator bind one exact Windows Codex folder label to one configured WSL project in `~/.cairn/meter.json`, so Windows Codex Desktop usage is counted for that project (issue #109) without opening the Windows folder or reading any extra log.

## What exists

`dev/tools/meter.py` already has a closed config validator (`validate_config_bytes`, lines 239-303), a text-only Windows path check (`_windows_absolute_parts`, line 1791, and `_windows_component`, line 1773), and exact-text project matching in four Codex places. Reuse all of it; the one new piece is a small matching helper. `templates/skills/_lib/meter.py` is a byte-identical shipped copy. Tests live in `tests/test_meter.py`.

## The work

1. `dev/tools/meter.py` `validate_config_bytes`: allow optional key `workdir_maps` (line 248) and copy it into the result dict (lines 289-291). Each entry has exactly `source, workdir, project`. Refuse: unknown source, a source whose tool is not `codex`, unknown project alias, a `workdir` that fails `_windows_absolute_parts`, a `workdir` equal to a configured project `path`, a repeated `(source, workdir)` pair, more than 64 entries. Compare labels as exact text.
2. Same file, one helper `_codex_project_for(cwd, source_alias, projects, workdir_maps)`: the project whose `path` equals `cwd`, else the one project mapped from exactly `(source_alias, cwd)`, else none. Replace the equality tests in `_codex_delegation` (line 5482; add the source alias and maps as parameters and update its call at line 5927), the usage match (5996), the wait match (6194) and the spawn-proof check (6380).
3. `_codex_context` (line 4944): take the maps and source alias from its caller (line 5893, which already holds `config` and `aliases`). Off Windows, accept a Windows-shaped `cwd` only when its `(source, cwd)` pair is mapped; reject any other as today. The Windows branch is unchanged.
4. Leave `_conversation_project` (Antigravity, line 4185) and `_project_for_folder` (Claude) alone.
5. The label is never joined to a path, opened, written to the ledger, summary or report. Reads still come only from `sources` roots; `source_root_approved` still gates attribution.
6. Copy `dev/tools/meter.py` to `templates/skills/_lib/meter.py` so they stay byte-identical.
7. `dev/measurement/README.md`: document `workdir_maps` in the "Opt-in Meter collection" bullet with a made-up example, and say a map change does not re-attribute events already in the ledger.

Doctrine surface: none. Layer: descriptive (measurement README). Windows labels are made up in every example and test.

## Scope check

The same as the proposal. Maintainer's word: "Accept, standard (Recommended)" (Decision, 2026-12-02).

## Shown working

Added to `tests/test_meter.py`, with synthetic logs and config only:

* a mapped Windows label and an unrelated label with the same last folder name: only the mapped record reaches the project export;
* a mapped label in a record from an unapproved source root stays unattributed;
* an unmapped Windows `cwd` is still rejected off Windows as before;
* one config refusal per rule in step 1, including a `workdir` equal to a project path and a `workdir_maps` key that must survive into the result dict;
* the label does not appear in the summary or report output.

`cmp dev/tools/meter.py templates/skills/_lib/meter.py`. For the README, `python tests/check_cairn.py` and `python dev/tools/claim_check.py` on the changed files. The implementer runs only these tests and gates; the graph and full suite wait for the Maintainer's call. No scientific result is touched, so no independent scientific check applies.
