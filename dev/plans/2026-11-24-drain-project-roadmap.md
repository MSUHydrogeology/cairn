# Plan: Issue #34 — drain mode follows each project's own current-release roadmap

**Source proposal**: dev/proposals/archive/2026-11-23-argon-drain-project-roadmap.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-24
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/conventions.md, dev/rules/working-agreements.md, dev/rules/planning-board.md
**In brief**: Add a version-agnostic `board.py --roadmap` reader and `/session-start --drain roadmap` target so projects can drain eligible current-release roadmap rows safely.

## Build summary

Adds a fifth `--drain roadmap` target to the session-start skill and pairs it with a read-only `--roadmap` extractor in `dev/tools/board.py` (and its twin `templates/skills/_lib/board.py`). Any project can point `--drain roadmap` at its local `dev/PLANNING.md` current-release table, see a short encoded status summary with unmatched Maintainer waits surfaced as notices, and advance one eligible item at a time without touching later releases, blocked/deferred rows, or unproposed substantive work.

## Source proposal

Accepted heavy proposal ([2026-11-23-argon-drain-project-roadmap.md](../proposals/archive/2026-11-23-argon-drain-project-roadmap.md)) adds `--drain roadmap` backed by `python dev/tools/board.py --roadmap` and a separate `cairn-board-roadmap/1` JSON schema while keeping `--drain board` and `cairn-board/1` intact. Binding Maintainer Decision adjustments (2026-11-24):

1. **Version-agnostic heading detection:** Never hard-code version headings (`v0.9`, `v0.10`, etc.) in `board.py --roadmap` or `SKILL.md`; locate the single current-release table structurally (`## Current release` or the first current-release step/work table) and ignore `## Later releases`, `## Parked`, `## Deferred`, `## Onboarding`, and any later release section.
2. **Maintainer waits:** Skip/park rows that wait on a Decision or match a `Waiting on Maintainer` bullet; display unmatched `Waiting on Maintainer` bullets prominently in the pre-run summary as notices rather than hard-stopping unrelated accepted work.

## Scope

- **In scope:**
  - `dev/tools/board.py` and `templates/skills/_lib/board.py`: add `--roadmap` and `--roadmap --json` (`cairn-board-roadmap/1`, `ensure_ascii=True`, `ascii()` errors) plus lockfile finalization for `dev/tools/board.py` in `dev/.cairn/cairn-lock.yml`.
  - `.agents/skills/session-start/SKILL.md` and `templates/skills/session-start/SKILL.md`: add `roadmap` as the fifth `--drain` target rule with fail-closed symlink/unreadable stops, pre-run candidate + unmatched-wait notice summary, untrusted-data bounds on roadmap cells/links/comments/fences/waits, and one-at-a-time execution rules.
  - `CHANGELOG.md` (`## Unreleased`) and any `docs/` reference listing `--drain` targets (none present in `docs/` as of 2026-11-24; re-check once before closing).
  - `tests/test_board_json_contract.py` (`--roadmap` positive/negative tests) and `tests/test_session_start_drain_rules.py` (keep `$ARGUMENTS`-only invariant intact).
- **Out of scope:** Altering `cairn-board/1` or `--drain board` semantics; opening new proposals from unproposed roadmap rows; running `gh` write/fetch commands or following external URLs; re-signing `tests/fixtures/gate_manifest.json` (deferred to Step 2 signing).

**Reuse.** Inspected `dev/tools/board.py` lines 540–890 and `templates/skills/session-start/SKILL.md` lines 135–234; no near-duplicate roadmap parser exists. Reuses `board.py`'s `_check_source`, `_encode`, `_header_fields`, `_artifacts`, `_next_header`, and `_session_kernel().encode_display`, plus `SKILL.md`'s existing untrusted-data, park, trivial-defect-proof, fresh-reviewer, and no-push drain rules.

### Documentation / doctrine surface

Deliberation / skill layer: `.agents/skills/session-start/SKILL.md`, `templates/skills/session-start/SKILL.md`. Descriptive layer: `CHANGELOG.md` (`## Unreleased`). No weakening of `dev/rules/planning-board.md` ("Listing an item authorizes no work").

## Sequence

Declare active steps with `python dev/tools/intent.py stage --plan dev/plans/2026-11-24-drain-project-roadmap.md --step <chunk>` (and `--run <id>` for sub-agents).

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Read-only `board.py --roadmap` parser, `cairn-board-roadmap/1` schema, twin sync, lockfile finalize | None | `dev/tools/board.py`, `templates/skills/_lib/board.py`, `dev/.cairn/cairn-lock.yml` |
| C2 | Add `--drain roadmap` target and untrusted-data / notice rules to session-start skill + changelog | C1 | `.agents/skills/session-start/SKILL.md`, `templates/skills/session-start/SKILL.md`, `CHANGELOG.md` |
| C3 | Add `--roadmap` contract/security tests and run targeted verification | C1, C2 | `tests/test_board_json_contract.py` |

## Acceptance criteria

- **C1:** `python dev/tools/board.py --roadmap` (and `--roadmap --json`) extracts only the single current-release table structurally without hard-coding version headings across both `## Current release` (`| Work | Next step | Record |`) and Cairn's step table (`| Step | Item | Next | Record |`), ignores later/parked/deferred/onboarding sections, pairs `Record` only to validated local live `proposals/` or `plans/` artifacts (excluding `archive/`, `..`, URLs, and ambiguous stems), skips/parks `blocked`/`deferred`/`completed`/placeholder/matched-waited rows, surfaces unmatched `Waiting on Maintainer` bullets as notices without failing unrelated accepted rows, escapes display output via `_encode`/`encode_display`, refuses symlinks/FIFOs/duplicate current-release tables/non-empty `skipped_symlinks`, keeps twins byte-identical (`cmp`), and passes `install/verify_integrity.py --target .` after `scaffold.py upgrade --target . --finalize dev/tools/board.py`.
- **C2:** Both `SKILL.md` twins define `--drain roadmap` invoking only `python dev/tools/board.py --roadmap` in the current repo, extend untrusted-data rules to cells/links/comments/fences/waits, display candidate status plus unmatched `Waiting on Maintainer` notices before acting, park unproposed substantive/heavy items, advance at most one eligible artifact or independently proven trivial defect repair, never run `gh` writes/fetches or open URLs, and pass `cmp -s`.
- **C3 (S2/S3 alignment with proposal + Decision):** New tests in `tests/test_board_json_contract.py` fail on planted fence/blockquote/HTML-comment heading injections, duplicate current-release tables, `Record` traversal/URL/`archive/` collisions, ambiguous stems, excluded later/deferred/blocked/completed/placeholder/matched-waited rows, unmatched-wait notice reporting (leaving eligible accepted rows selectable), and symlink/FIFO/control-char/`U+E0000` tag escapes; `tests/test_session_start_drain_rules.py` remains limited to `$ARGUMENTS`.

## Scope delta

**Scope delta**: preserved — carries accepted `#34` scope plus both binding Maintainer Decision adjustments (2026-11-24: version-agnostic heading detection; unmatched `Waiting on Maintainer` bullets surfaced as notices instead of hard-stopping unrelated accepted items).

## Verification

- Targeted pytest suite run once after all edits:
  `python -m pytest tests/test_board_json_contract.py tests/test_session_start_drain_rules.py`
- Smoke checks:
  `python dev/tools/board.py --roadmap` and `python dev/tools/board.py --roadmap --json` against Cairn's tree and a sample adopter `--root` fixture; `cmp -s` on both twin pairs (`board.py`, `session-start/SKILL.md`); `python install/verify_integrity.py --target .`; `python tests/quality_gate.py --sub neutrality`; `python dev/tools/claim_check.py` and `python tests/check_cairn.py` on changed Markdown files.
- Step 2 signing note: re-signing `tests/fixtures/gate_manifest.json` stays deferred to Step 2 per `dev/PLANNING.md`.

## Plan review -- Gemini 4 Neon (Reviewer) -- 2026-11-24

```
Reviewed commit: 14529facd0098bcc85718120f83f83fcc3b51daf
```

**Obligation**: Internal
**Tier**: Internal
**Findings**: none
**Verdict**: ACCEPT

**Elapsed**: 2m 15s
**Tokens**: unknown

**Foundations**:

1. **Should this happen as framed?** Yes — the 3-chunk plan pairs a read-only `board.py --roadmap` parser (`cairn-board-roadmap/1`) with `--drain roadmap`, preserves `cairn-board/1` and `--drain board`, and carries both 2026-11-24 Maintainer Decision adjustments (version-agnostic structural table detection; unmatched `Waiting on Maintainer` bullets surfaced as pre-run notices) into Scope, Sequence, and Acceptance criteria without weakening untrusted-data bounds -- checked `dev/proposals/archive/2026-11-23-argon-drain-project-roadmap.md:195-205`, `dev/rules/planning-board.md:8-11`, `dev/tools/board.py:540-890`, `templates/skills/session-start/SKILL.md:135-234`.
2. **Best alternative.** Keep the 3-chunk sequence; ad-hoc LLM table scraping or altering `--drain board` breaks compatibility, and no near-duplicate roadmap parser exists -- verified via `grep -rn "PLANNING.md" dev/tools/ templates/` and `grep -rn -- "--drain" docs/` (0 matches).
3. **What would show it wrong.** Hard-coding version headings, treating a later release table as a duplicate current-release table, letting unmatched waits block unrelated accepted rows, or acting on unproposed/blocked rows -- checked `dev/PLANNING.md:14-81`, `templates/core/dev/PLANNING.md:48-65`.

**Does any rule weaken or disappear?** No — `SKILL.md:135-234` drain bounds, `dev/rules/planning-board.md` ("Listing an item authorizes no work"), and Step-2 signing deferral stay intact, with untrusted-data bounds extended to roadmap cells, links, comments, fences, and waits.

**Pareto 80/20 test check:** Pass — permanent tests guard public `board.py --roadmap` contracts and refusal classes in `tests/test_board_json_contract.py`; `tests/test_session_start_drain_rules.py` keeps its `$ARGUMENTS`-only invariant without wording pins or private-helper tests (`dev/rules/working-agreements.md:33-34`).

**Non-blocking**:
- In C1, reuse `_roadmap_waits` (`dev/tools/board.py:993-1008`) and `_next_sections` (`98-123`) fence/blockquote guards; scope "duplicate current-release tables" to >1 `## Current release` heading or >1 table inside that section so later release tables are ignored per Decision #1; preserve `--root` symlink checks (`dev/tools/board.py:1158`).

**Not covered**: Internal Security Review (`Status` stays `awaiting-plan-review` per `dev/tools/board.py:691-698`), pytest execution, and `verify_integrity.py`.
