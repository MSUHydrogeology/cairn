# Record skill-compatibility as dated, attended trials

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Proposed tier**: light
**Plan review**: none (light has no plan)
**Opened**: 2026-12-09
**Rules that apply**: bright lines only; touches the install lock (`dev/.cairn/cairn-lock.yml`) and a generated doc

## Decision summary

Replace the fixture-only compatibility levels with recorded trials: each target in `templates/skills/_data/vendor_targets.yml` (and its `.agents/skills/_data/` copy) gets a `tried` field: a trial record (date, the Cairn commit if it can be established, and a role) or `not yet`. `level` keeps only the route (`native`, `manual-fallback`, `unsupported`). The `native-claimed-unverified` and `native-tested` levels, `native-tested` under `auto_suppress`, and the "only a fixture proves it" wording go. The generator renders the date, and the matrix test checks the new words.

## Context

Today a target reaches `native-tested` only when an automated fixture proves it. The Maintainer does not expect automated tests for the other tools ("I don't think we'll ever have automated tests for the other types. I think that's not a good design"), so every target stays "claimed, unverified" even though session start was run by hand: "Oh yeah, session start works great on all three." The rule sits in the generator header of `docs/skills-compatibility.md` and in `tests/fixtures/skills/README.md`.

## Proposal

* **Levels.** `level` says the route only: `native`, `manual-fallback` or `unsupported`. A new `tried` field holds the trial record or `not yet`. The two old levels, `native-tested` under `auto_suppress` and the fixture-only wording are removed from the data, the generator header and the fixture README. `auto_suppress` keeps describing the mechanism (`declared-flag`, `cli-backstop-only`, `mitigated`).
* **What a trial is.** An attended session-start run in that tool, reported by the Maintainer or someone they name. Nothing else counts.
* **Generator and test.** `install/_scaffold/install.py` renders the date; `tests/test_skills_matrix.py` checks the new vocabulary (it lists the old levels today). No test is added for the prose.
* **First records.** Claude Code, Antigravity and Codex: tried 2026-12-09, role "Maintainer" (a role, never a personal name, since the file ships to adopters). The commit is recorded only if the Maintainer can establish it; otherwise the date alone, with no placeholder. Other targets: `not yet`.

Cost to keep: a row edit when someone runs a trial. A trial says the tool worked on that date, not that it still does.

## Rationale

The levels should say what was seen. A hand run the Maintainer attended is real evidence; a level that can never be reached is not.

## Alternatives considered

Keep the fixture rule (levels stay unreachable). Build fixtures per tool (rejected by the Maintainer).

## Documentation / doctrine surface

`templates/skills/_data/vendor_targets.yml` and its `.agents/skills/_data/` copy; the generator header of `docs/skills-compatibility.md` and its generator in `install/_scaffold/install.py`; `tests/fixtures/skills/README.md`; `tests/test_skills_matrix.py`; the regenerated `docs/skills-compatibility.md`; and the lock entry for the data copy in `dev/.cairn/cairn-lock.yml`, refreshed by its maintained command, not hand-edited. Descriptive layer per `dev/DOCUMENTATION_PLAN.md`; no methodology change.

## Evidence / verification plan

Run `tests/test_skills_matrix.py` and regenerate `docs/skills-compatibility.md`; refresh the lock with its maintained command; confirm the three trial rows show the date and that no fixture-only level or meaning remains (`git grep` for the old names and the fixture-proof wording). Not run here: a new trial in any tool.

## Signals the change is wrong

A tool breaks after its recorded date and nobody notices, so a stale "tried" misleads readers.

## Scope delta

**Scope delta**: preserved

## Review -- Claude Sonnet 5.5 (Internal reviewer) -- 2026-12-09

Reviewed commit: `be6602752` (branch tip `e7cbf2694`; the proposal file is unchanged between them)

**Tier**: light is fair. The change edits a data table, one doc generator and two test/README lists, adds no refusal and no place where outside input enters.

I read the proposal, both copies of `vendor_targets.yml` (identical by `cmp`), `docs/skills-compatibility.md`, the generator at `install/_scaffold/install.py` lines 796-818, `tests/test_skills_matrix.py` lines 44-47, and `tests/fixtures/skills/README.md`, and I searched the repo for the old level names. I ran no tests and did not regenerate the doc.

1. **A second `native-tested` remains.** The `auto_suppress` column also allows `native-tested` ("a fixture PROVES the harness suppresses model-invocation"), and `declared-flag` is defined as "not yet fixture-proven" (`test_skills_matrix.py` line 47; the `_doc` string in the data file). The proposal changes only `level`. After the change, `git grep native-tested` still finds hits, and the plan's "no old level name remains" check would fail or be waved through. Satisfier: say whether `auto_suppress` keeps its fixture-only meaning (a session-start trial does not show suppression, so keeping it is defensible) and then word the check as "no old `level` value remains".
2. **The new vocabulary is only half stated.** The test's `level` list also holds `manual-fallback` and `unsupported`. The proposal says each target is "tried" or "not yet tried" but not what happens to a manual-tier or unsupported target (none exists today). Satisfier: one line saying those two stay as they are, or fold into the new words.
3. **A shipped hash changes.** `dev/.cairn/cairn-lock.yml` pins `.agents/skills/_data/vendor_targets.yml` by sha256, and `docs/skills-compatibility.md` is generated. The plan's verification names neither. Satisfier: add "refresh the lock entry for the data copy with the maintained command" to the verification plan (not a one-off script).
4. **"Who ran it" ships to adopters.** The data file goes to every adopter. Satisfier: record a role ("Maintainer") rather than a personal name.
5. **The commit field must be real.** "Filled in at implementation" risks a placeholder. Satisfier: if the commit the run used cannot be established from the Maintainer, record the date only and say so, rather than guess a commit.
6. **Header omits the manifest.** "Bright lines only" skips the lock/manifest surface named in finding 3. Satisfier: list it in the header; the tier stays light because the edit is data, not behavior.

**Not checked:** the exact generator output after the edit, whether other tests read `level` (the search found only `test_skills_matrix.py`), and the Maintainer's three-tool claim beyond the proposal's quote.

## Decision -- Anthony Kendall (Maintainer) -- 2026-12-09

**Tier**: light

**ACCEPTED.** Asked "do you accept the dated-trials proposal as written?", the Maintainer answered, verbatim:

> "Yes"


## Implementation verification -- Claude Sonnet 5.5 (Developer) -- 2026-12-09

Built as written. The two data copies (`templates/skills/_data/vendor_targets.yml`, `.agents/skills/_data/vendor_targets.yml`) are byte-identical (`cmp`). Every `level` is now `native`; each target has a `tried` field. The old `native-tested` meaning under `auto_suppress` is gone too (the Decision summary named it); `declared-flag` now reads "no run has shown it suppresses".

**Trial records.** Claude Code, Antigravity and Codex: `{"date": "2026-12-09", "by": "Maintainer"}`. No commit is recorded: the Maintainer's report gave the date and the three tools, not the Cairn commit, and I could not establish one. `agents-native`, `github-copilot`, `cursor` and `windsurf`: `not yet`. `agents-native` is the shared read-path, not a tool, so no trial applies. The generated doc renders the date (and a commit if one is ever recorded).

**Measured.**

* `python -m pytest -q tests/test_skills_matrix.py`: 2 passed. One test is new: every row's `level`, `auto_suppress` and `tried` uses the new words. The existing test confirms `docs/skills-compatibility.md` matches the generator; I regenerated it with `render_compatibility_matrix`.
* `git grep` for `native-tested`, `native-claimed-unverified`, "fixture PROVES", "only a fixture" and "CLAIMED-pending", outside proposals, archives and the CHANGELOG: no hits.
* Lock: `python install/scaffold.py upgrade --target . --finalize .agents/skills/_data/vendor_targets.yml` advanced that one hash to `sha256:f6f151f2...9343`, which matches `shasum -a 256` of the file. The command also added a `base_hash` line holding the old hash; I left it as the tool wrote it.

**Not run.** Any new trial in a tool; the rest of the test suite; `verify_integrity` passes for this file but reports 17 violations in other files (AGENTS.md, dev/measurement and others) that this change did not touch.
