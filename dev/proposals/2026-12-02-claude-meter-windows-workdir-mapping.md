# Let the Meter map a Windows Codex workdir to a WSL project

**Author**: Claude (Developer)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: `dev/rules/protected-surfaces.md` (the Meter is not a listed high-risk surface; the privacy points below still apply); `dev/agent_collaboration.md` > "Development lifecycle"

## Decision summary

Let the operator name, in `~/.cairn/meter.json`, one exact Windows folder label (such as `D:\work\sample-project`) from one approved Codex source and bind it to one configured WSL project, so Codex Desktop usage on Windows is counted for that project; the label is only text for attribution and is never opened, guessed or used to read more logs.

## Context

Issue #109 (read as data): with v0.9.0, Meter run in WSL read the approved Windows Codex session folder, and the project usage rows came out empty although the source held token-count records. Every recorded turn working folder (`cwd`) was a Windows drive path. I read no real log or config; the code reading below is from `dev/tools/meter.py`. `templates/skills/_lib/meter.py` is a byte-identical copy (checked with `cmp`), so both change together.

Where a Windows path is lost or missed (file:line, `dev/tools/meter.py`):

1. `_codex_context`, lines 4944-4962. Off Windows (`os.name != "nt"`), lines 4956-4958 raise `ValueError` for any `cwd` that does not start with `/`. `D:\...` fails that test, so the turn record is rejected. (On Windows, lines 4953-4954 accept it through `_windows_absolute_parts`, line 1791, which is pure text work.)
2. Project matching is exact text equality with the configured `path`, in four more places: line 5482 (`_codex_delegation`), lines 5994-5996 (usage records, reason `project_path_unapproved`), lines 6192-6194 (waits) and line 6380 (spawn proofs). A WSL project path such as `/home/dev/code/sample-project` can never equal `D:\work\sample-project`.
3. `validate_config_bytes`, lines 239-290, accepts only the closed key set `version, enabled, sources, projects` (plus two optional keys) and projects with exactly `alias, path, remote` (line 271). The config has no place to say that a Windows label belongs to a WSL project.
4. `_project_for_folder` (4966-5003) serves Claude records and is not part of this issue; Claude logs name Linux paths.

## Proposal

**Config.** One new optional top-level key, `workdir_maps`, a list (default empty; an older file stays valid):

```json
"workdir_maps": [{
  "source": "codex-main",
  "workdir": "D:\\work\\sample-project",
  "project": "cairn"
}]
```

**Validation** (in `validate_config_bytes`, same fail-closed `ValueError` style as today):

* exactly the keys `source, workdir, project`; `source` names an existing source whose tool is `codex`; `project` names an existing project alias;
* `workdir` passes `_windows_absolute_parts` (drive letter, backslashes, no `..`, no empty part, no UNC `\\host`, no control characters) and carries no trailing backslash;
* each `(source, workdir)` pair appears once and binds one project, so no label is ambiguous; a cap of 64 entries bounds the file;
* the label is compared as exact text, case included. `d:\work\sample-project` is a different label and stays unattributed unless also listed.

**Matching.** One helper, `_codex_project_for(cwd, source_alias, projects, workdir_maps)`, replaces the four equality tests at lines 5482, 5994-5996, 6192-6194 and 6380. It returns the project whose `path` equals `cwd`, else the one project mapped from exactly `(source_alias, cwd)`. `_codex_context` accepts a Windows-shaped `cwd` off Windows as text only when it passes `_windows_absolute_parts`; without a map entry it is kept as before and matches nothing. An unmapped, ambiguous or other-source label leaves the usage unattributed, with the existing `project_path_unapproved` reason. Only exact label equality counts, so a subfolder of a mapped label is not attributed; the operator lists each folder Codex was started in.

**Never.**

* Open, stat, list or resolve the Windows checkout: the label is never joined to a `/mnt/<drive>` path or passed to any file call.
* Infer ownership from a directory name, a shared final folder name or a drive conversion. The regression case pairs one mapped label with an unrelated label that has the same last folder name; only the mapped one is counted.
* Widen reading. The set of folders read stays the `sources` roots, links skipped, with the same size and line limits. A map entry reads nothing by itself.
* Change project verification. The project's Git remote still comes from the WSL project in the config, and a log's own remote is still compared with it (`verify_project`, lines 5533-5535, and the `creation_remote` checks just before line 5890). The label is attribution metadata and proves nothing about the repository.
* Appear in output. The label stays in `~/.cairn/meter.json` (the operator's private home folder). It is not written to the ledger, the `meter.json` summary or the pulse report; the ledger keeps the project alias, as now. The existing context digest (line 6042) may hash it.

**Privacy and protected surfaces.** The Meter reads private logs under consent. This change adds no source, widens no read and puts no new text in a committed file; the new config value is a private path label. It touches no high-risk surface listed in `dev/rules/protected-surfaces.md` (not the scaffold, install manifests, binding, sweep or doctrine). It is the consent file's schema, so I flag it for the reviewer: if they judge the schema a trust surface, take the heavy lane with Security Review. My reasoning for standard: no new outside-input path, a closed validated schema, no widened read.

**Tier.** Standard. It adds a documented config field and changes matching logic in one tool, with one plan.

**Cost to keep.** One helper and one validation block; a README paragraph in `dev/measurement/README.md` (the "Opt-in Meter collection" bullet and an example) gets the new key. A map change after a ledger exists is picked up by `refresh --recover-recent`; I will say so in the README rather than add code.

## Rationale

The operator already tells the Meter which sources and projects to trust. A single explicit binding extends that consent with the smallest new fact: this exact label is that project. It follows the issue's ask and the rule that the Meter never guesses.

## Alternatives considered

* **Do nothing.** Windows Codex usage stays uncounted for WSL projects.
* **Convert `D:\x` to `/mnt/d/x` and match.** Wrong when the Windows folder is a separate checkout (the issue's case), and it opens or implies a second checkout.
* **Match by final folder name.** Two projects can share a name; this is the exact inference the issue forbids.
* **A `windows_path` field on each project.** Simpler, but it cannot say which source the label came from, so one label could bind across sources. The separate list keeps the source in the entry.

## Documentation / doctrine surface

`dev/measurement/README.md` (config description and example). No doctrine, `AGENTS.md` or rule text changes. Layer: descriptive (measurement README). Both meter copies change together.

## Evidence / verification plan

Measured so far: only the code locations above, read by me; no real log or config content was read and no test was run. Plan checks, to run once at implementation: a small synthetic Codex log (made-up ids and labels) in the existing Meter test style, with a mapped label and an unrelated label sharing its last folder name, where only the mapped record appears in the project export; a config case for each validation refusal (unknown source, a `claude` source, duplicate pair, bad label, case difference); and `cmp` of the two copies. No scientific result is touched. A reversed mapping (label bound to the wrong project) is the plausible error, caught by checking the mapped project's token count against the synthetic record's own figure, which the code did not compute.

## Signals the change is wrong

A mapped label's usage appears in a project export it was not mapped to; an unmapped label is counted; the label shows up in the ledger, summary or report; any file call receives the Windows label.

## Scope delta

None; nothing opened is removed.
