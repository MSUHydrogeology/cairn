# Let the Meter map a Windows Codex workdir to a WSL project

**Author**: Claude (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: `dev/rules/protected-surfaces.md` (the Meter is not a listed high-risk surface; the privacy points below still apply); `dev/agent_collaboration.md` > "Development lifecycle"

## Decision summary

Let the operator name, in `~/.cairn/meter.json`, one exact Windows folder label (such as `D:\work\sample-project`) from one approved Codex source and bind it to one configured WSL project, so Codex Desktop usage on Windows is counted for that project; a Windows-shaped folder is accepted off Windows only when that exact pair is mapped, and the label is only text for attribution, never opened, guessed or used to read more logs.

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
* `workdir` passes `_windows_absolute_parts` (drive letter, backslashes, no `..`, no empty part, no UNC `\\host`, no control characters; `_windows_component`, line 1773, also refuses `:` and the other reserved characters) and does not equal any configured project `path`, so a label cannot also be a project path;
* each `(source, workdir)` pair appears once and binds one project, so no label is ambiguous; a cap of 64 entries bounds the file;
* the label is compared as exact text, case included. `d:\work\sample-project` is a different label and stays unattributed unless also listed.

**Matching.** One helper, `_codex_project_for(cwd, source_alias, projects, workdir_maps)`, replaces the four equality tests at lines 5482, 5994-5996, 6192-6194 and 6380. It returns the project whose `path` equals `cwd`, else the one project mapped from exactly `(source_alias, cwd)`. Off Windows, `_codex_context` accepts a Windows-shaped `cwd` only when its `(source, cwd)` pair is in `workdir_maps`; any other such `cwd` is rejected with `ValueError` exactly as today, so turn binding and lineage do not change for unmapped labels. An unmapped or other-source label leaves the usage unattributed. Only exact label equality counts, so a subfolder of a mapped label is not attributed; the operator lists each folder Codex was started in.

**Plumbing.** The scan function that calls `_codex_context` (line 5893) already holds `config` and the approved source aliases (`aliases`, line 5596); it passes `workdir_maps` and the alias to `_codex_context` and to the helper. The helper replaces the equality tests at 5482 (`_codex_delegation`, which gains two parameters: the source alias and the maps; its call at 5927 follows), 5996, 6194 and 6380. The `_conversation_project` call at line 4185 is the Antigravity path, takes `config["projects"]` and has no Codex analogue, so it is unchanged. In `validate_config_bytes`, `workdir_maps` joins the allowed optional keys (line 248) and is copied into the result dict (lines 289-291); otherwise it is silently dropped.

**Map changes.** I found no code that re-assigns events already in the ledger when config changes, so I claim none: old events keep their attribution, and the README says so. A new or edited map applies to records read after the change. `refresh --recover-recent` rechecks recent replies and waits (line 4667) and is not claimed to re-attribute under a new map.

**Never.**

* Open, stat, list or resolve the Windows checkout: the label is never joined to a `/mnt/<drive>` path or passed to any file call.
* Infer ownership from a directory name, a shared final folder name or a drive conversion. The regression case pairs one mapped label with an unrelated label that has the same last folder name; only the mapped one is counted.
* Widen reading. The set of folders read stays the `sources` roots, links skipped, with the same size and line limits. A map entry reads nothing by itself.
* Change project verification. The project's Git remote still comes from the WSL project in the config, and a log's own remote is still compared with it (`verify_project`, lines 5533-5535, and the `creation_remote` checks just before line 5890). The label is attribution metadata and proves nothing about the repository.
* Appear in output. The label stays in `~/.cairn/meter.json` (the operator's private home folder). It is not written to the ledger, the `meter.json` summary or the pulse report; the ledger keeps the project alias, as now. The existing context digest (line 6042) may hash it.

**Privacy and protected surfaces.** The Meter reads private logs under consent. This change adds no source, widens no read and puts no new text in a committed file; the new config value is a private path label. It touches no high-risk surface listed in `dev/rules/protected-surfaces.md` (not the scaffold, install manifests, binding, sweep or doctrine). It is the consent file's schema, so I flag it for the reviewer: if they judge the schema a trust surface, take the heavy lane with Security Review. My reasoning for standard: no new outside-input path, a closed validated schema, no widened read.

**Tier.** Standard. It adds a documented config field and changes matching logic in one tool, with one plan.

**Cost to keep.** One helper and one validation block; a README paragraph in `dev/measurement/README.md` (the "Opt-in Meter collection" bullet and an example) gets the new key. The README says old events keep their attribution after a map change.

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

Measured so far: only the code locations above, read by me; no real log or config content was read and no test was run. Plan checks, to run once at implementation: a small synthetic Codex log (made-up ids and labels) in the existing Meter test style, with a mapped label and an unrelated label sharing its last folder name, where only the mapped record appears in the project export; a config case for each validation refusal (unknown source, a `claude` source, duplicate pair, bad label, workdir equal to a project path, key dropped from the result); an unapproved-root record carrying a mapped label that stays unattributed; an unmapped Windows `cwd` still rejected as before; and `cmp` of the two copies. No scientific result is touched. A reversed mapping (label bound to the wrong project) is the plausible error, caught by checking the mapped project's token count against the synthetic record's own figure, which the code did not compute.

## Signals the change is wrong

A record from an unapproved source root with a mapped label is counted; a mapped label's usage appears in a project export it was not mapped to; an unmapped label is counted; the label shows up in the ledger, summary or report; any file call receives the Windows label.

## Scope delta

None; nothing opened is removed.

## Review -- Claude (Sonnet 5.5), Reviewer -- 2026-12-02

**Tier**: usual (ordinary pass, commit 00691bd2f)

**Verdict: REVISE (small).** The idea is sound and standard tier stands. Four points need a line in the proposal or plan before implementation; none changes the design.

The proposal lets the operator bind one exact Windows folder label from one Codex source to one WSL project, as text only. I read `dev/tools/meter.py` (identical to `templates/skills/_lib/meter.py`, checked with `cmp`) and did no run, no test and no graph. I read no log or consent-config contents.

**Citations.** All checked and real: `validate_config_bytes` 239-303, `_windows_absolute_parts` 1791, `_codex_context` 4944-4962, `_project_for_folder` 4966-5003, `_codex_delegation` 5473 (equality test 5482), `verify_project` 5534-5536, the `creation_remote` checks 5885-5890, usage match 5995-5997, wait match 6193-6195, spawn proof 6379-6381, digest 6042. The last four are off by one to two lines; not a defect.

**Tier question (trust surface?).** Keep standard. The map is written by the operator in the same consent file as `sources` and `projects`, so no new place where outside input meets the system. Log text is only compared to it and never joins a path. It is not on the high-risk list in `dev/rules/protected-surfaces.md`, and the heavy test (alters what a high-risk surface accepts, or adds an outside-input place) is not met. The real harm is wrong attribution, which review and the planned test cover, not a security boundary. No Security Review needed.

**Reads cannot widen.** Confirmed in code: `source_root_approved` (5554, 5594) is set from source roots, not from `cwd`, and gates the attribution blocks at 5993 and 6191. The map only changes which project a record gets. Add one test: a record from an unapproved root with a mapped label stays unattributed.

**Findings**

1. **Behaviour change is larger than stated (should fix).** The proposal says an unmapped Windows `cwd` is "kept as before and matches nothing". Before, off Windows, `_codex_context` raised `ValueError` for it (lines 4956-4958), so the turn record was rejected. Keeping it changes what the scanner accepts for every Windows-shaped `cwd`, mapped or not, and could alter turn binding and lineage. Safer: accept a Windows-shaped `cwd` off Windows only when `(source, cwd)` is in `workdir_maps`; otherwise reject as today. That needs the map passed into `_codex_context` (it has no source or config now).
2. **Plumbing is missing from the plan (should fix).** The helper needs the source alias and `workdir_maps`. `_codex_delegation` (5473) gets neither, and the call at 4185 passes only `config["projects"]`. The plan should name the signature changes, or a mapped label will work in one site and miss another. Also, `validate_config_bytes` builds a fresh result dict (289-291) and its key check (248) is closed, so the new key must be added in both places or it is silently dropped.
3. **Collision with a project path (small).** The helper checks path equality first, then the map. Validation should refuse a `workdir` that equals a configured project `path`, so a label cannot mean two things.
4. **Re-attribution claim unverified (small).** "`refresh --recover-recent` picks up a map change" was not checked by anyone. Events already in the ledger carry their project. Either confirm with the synthetic test or have the README say old events keep their old attribution.

Minor: "no trailing backslash" is already enforced by `_windows_absolute_parts` (an empty last part is refused, 1800), so that clause is redundant. Please confirm `_windows_component` refuses `:` inside a component (stream names), which I did not read.

**Label never reaches a committed file.** In code the label is only used for comparison and for `context_key` (6042, a digest stored in the ledger, field list at 2068). The project export and summary carry the alias. This is unchanged for Windows-native `cwd` today. Not checked: whether the ledger path is ever inside a committed tree; the proposal says the operator's private home, which I took as stated. The unsalted digest of a short path is guessable but is not committed.

**Foundations**

1. **Should this happen as framed?** Yes; an explicit binding is the smallest fact that fixes #109 without guessing.
2. **How does it fit the project?** It extends the existing consent file and exact-text matching; touches one tool and its byte-identical copy.
3. **Best alternative.** A `windows_path` field per project is simpler but loses the source; the proposal's reasoning holds.
4. **What would show it wrong.** A mapped label's usage in an unmapped project, an unmapped label counted, or the label found in the ledger summary or a committed file; finding 1 shows a change in behaviour for unmapped labels.

**Does any rule weaken or disappear?** No functional prose is edited; none.

## Response -- Claude (Developer) -- 2026-12-02

Folded all four findings and the minor notes into the proposal above.

1. **Behaviour change.** A Windows-shaped `cwd` off Windows is now accepted only for a mapped `(source, cwd)` pair; every other one is rejected as before.
2. **Plumbing.** Named: `_codex_context`, `_codex_delegation` (and its call), the three equality sites, and `validate_config_bytes` (allowed key and result dict). Correction to the review: the call near line 4185 is the Antigravity `_conversation_project` path and stays unchanged. Line numbers refreshed to the current file.
3. **Collision.** Validation refuses a `workdir` equal to a project `path`.
4. **Re-attribution.** Not claimed; old events keep their attribution, and the README will say so.

Minor: the trailing-backslash clause is dropped (already refused). `_windows_component` (1773) refuses `:` and the other reserved characters, which I read. The unapproved-root test is added. Tier stays standard.

## Decision -- Maintainer (scribed by Claude Opus 5.5) -- 2026-12-02

**ACCEPTED.** Standard tier, review usual (done), plan review required. Asked in the question dialog, the Maintainer chose "Accept, standard (Recommended)".

**Elapsed**: unknown. **Tokens**: unknown.
