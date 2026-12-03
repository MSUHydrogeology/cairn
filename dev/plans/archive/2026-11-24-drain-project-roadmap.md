# Plan: Issue #34 — drain mode follows each project's own current-release roadmap

**Source proposal**: dev/proposals/archive/2026-11-23-argon-drain-project-roadmap.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-24
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/conventions.md, dev/rules/working-agreements.md, dev/rules/planning-board.md
**In brief**: Add a version-agnostic `board.py --roadmap` reader and `/session-start --drain roadmap` target so projects can drain eligible current-release roadmap rows safely.

## Build summary

Adds a fifth `--drain roadmap` target to the session-start skill and pairs it with a read-only `--roadmap` extractor in `dev/tools/board.py` (and its twin `templates/skills/_lib/board.py`). Any project can point `--drain roadmap` at its local `dev/PLANNING.md` current-release table, see a short encoded status summary with unmatched Maintainer waits surfaced as notices, and advance one eligible item at a time without touching later releases, blocked/deferred rows, or unproposed substantive work.

## Source proposal

Accepted heavy proposal ([2026-11-23-argon-drain-project-roadmap.md](../../proposals/archive/2026-11-23-argon-drain-project-roadmap.md)) adds `--drain roadmap` backed by `python dev/tools/board.py --roadmap` and a separate `cairn-board-roadmap/1` JSON schema while keeping `--drain board` and `cairn-board/1` intact. Binding Maintainer Decision adjustments (2026-11-24):

1. **Version-agnostic heading detection:** Never hard-code version headings (`v0.9`, `v0.10`, etc.) in `board.py --roadmap` or `SKILL.md`; locate the single current-release table structurally (`## Current release` or the first current-release step/work table) and ignore `## Later releases`, `## Parked`, `## Deferred`, `## Onboarding`, and any later release section.
2. **Maintainer waits:** Skip/park rows that wait on a Decision or match a `Waiting on Maintainer` bullet; display unmatched `Waiting on Maintainer` bullets prominently in the pre-run summary as notices rather than hard-stopping unrelated accepted work.

## Scope

- **In scope:**
  - `dev/tools/board.py` and `templates/skills/_lib/board.py`: add `--roadmap` and `--roadmap --json` (`cairn-board-roadmap/1` with `schema`, `roadmap_read`, `skipped_symlinks`, `section`, `items`, `unmatched_waits`, `stop`; `ensure_ascii=True`, `ascii()` errors; rejecting `--maintainer`/`--next`/`--archive`) plus lockfile finalization for `dev/tools/board.py` and `.agents/skills/session-start/SKILL.md` in `dev/.cairn/cairn-lock.yml`.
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
| C2 | Add `--drain roadmap` target and untrusted-data / notice rules to session-start skill + changelog, lockfile finalize | C1 | `.agents/skills/session-start/SKILL.md`, `templates/skills/session-start/SKILL.md`, `CHANGELOG.md`, `dev/.cairn/cairn-lock.yml` |
| C3 | Add `--roadmap` contract/security tests and run targeted verification | C1, C2 | `tests/test_board_json_contract.py` |

## Acceptance criteria

- **C1:** `python dev/tools/board.py --roadmap` (and `--roadmap --json` with schema `cairn-board-roadmap/1` keys `schema`, `roadmap_read`, `skipped_symlinks`, `section`, `items`, `unmatched_waits`, `stop`; `ensure_ascii=True`, `ascii()` errors; rejecting `--maintainer`/`--next`/`--archive` via `parser.error`) parses `dev/PLANNING.md` ignoring fences, blockquotes, and HTML comments outside fences (with fence markers ignored inside HTML comments and HTML comment start markers ignored inside fences), leaving `cairn-board/1` and `_roadmap_waits` unchanged. Structurally: if normalized `## Current release` exists, require exactly one such heading and at most one roadmap table inside it (`>1` refuses; `0` tables returns empty `items` without falling back); otherwise skip excluded headings (`Waiting on you`, `Where ... stands`, `Later releases`, `Parked*`, `Deferred*`, `Onboarding`, `Terms`, `Working rules*`, `Archive preconditions*`, `Removal preconditions`), select the first remaining `## ` section holding a `| Work | Next step | Record |` or `| Step | Item | Next | Record |` table (refuse if that section holds `>1` table), and ignore all subsequent sections. Parse Markdown link `(target)` separately from `[label]` without falling back to `[label]` on rejected targets; pair `Record` solely to validated single-depth live `proposals/` / `plans/` (or `dev/proposals/` / `dev/plans/`) artifacts (ignoring sibling issue URLs, `archive/`, measurement/code links; marking multiple distinct live matches or cross-kind bare-stem collisions ineligible `ambiguous`). Match `Waiting on Maintainer` bullets only by validated artifact path/stem or exact `#<digits>` token in both bullet and row, parking matched rows (`maintainer-wait`) and emitting unmatched bullets in `unmatched_waits` without blocking unrelated accepted rows. Mark `blocked`, `deferred`, `completed`, `done`, strikethrough, placeholder, Decision/Maintainer-cued, or `partial`-human-gated rows (and paired artifacts gated under `board.py --next` / `Status` / `Waiting on Maintainer` / operative fences) ineligible. Escape all untrusted terminal output via `encode_display` without truncating resolved `artifact` paths at `limit=48`; resolve `--root` via `Path.resolve()`, record symlinks via `_check_source` in `skipped_symlinks`, fail closed (`items: []`, `stop` set, exit nonzero in terminal mode) on `roadmap_read: false` or non-empty `skipped_symlinks`, and exit `1` with empty `--json` stdout on FIFOs, non-regular files, non-UTF-8 reads, or duplicate current-release tables; keep twins byte-identical (`cmp`).
- **C2:** Both `SKILL.md` twins match `roadmap` as an exact `--drain` target keyword before bare-name `dev/` artifact lookup, invoke only `python dev/tools/board.py --roadmap` in the current repo without reading raw `dev/PLANNING.md` directly (skipping Step 3's raw `dev/PLANNING.md` Onboarding read under `--drain roadmap`), extend untrusted-data rules to cells/links/comments/fences/waits, display candidate status plus encoded unmatched `Waiting on Maintainer` notices before acting (never treating notices as work authorization and never passing raw row/wait text to fresh reviewers), park unproposed substantive/heavy items, advance at most one eligible artifact (re-checking `board.py --next` after commit) or independently proven trivial defect repair, never run `gh` writes/fetches or open URLs, pass `cmp -s`, and pass `install/verify_integrity.py --target .` after `scaffold.py upgrade --target . --finalize dev/tools/board.py .agents/skills/session-start/SKILL.md`.
- **C3 (S2/S3 alignment with proposal + Decision):** New tests in `tests/test_board_json_contract.py` fail on planted fence/blockquote/HTML-comment heading injections, duplicate current-release tables, `Record` traversal/URL/`archive/` collisions, `[label](external-or-traversal)` non-fallback, relative `proposals/`/`plans/` multi-link pairing, ambiguous stems, excluded later/deferred/blocked/completed/done/strikethrough/partial-signing/placeholder/matched-waited rows, unmatched-wait notice reporting (leaving eligible accepted rows selectable), and symlink/FIFO/control-char/`U+E0000` tag escapes; `tests/test_session_start_drain_rules.py` remains limited to `$ARGUMENTS`.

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

## Plan review -- Gemini 4 Argon (Security Review) -- 2026-11-24

```
Reviewed commit: 0cb3d10d017597674c9e17b0bff50b995b2bea01
```

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE

**Elapsed**: 4m 30s
**Tokens**: unknown

**Foundations**:

1. **Should this happen as framed?** Not until C1–C3 close parser, wait-matching, `Record`, schema, and lockfile boundary gaps — the 3-chunk split is sound, but C1 leaves security-critical parsing and schema design to a `low`-tier implementer and C2 omits lockfile finalization for `.agents/skills/session-start/SKILL.md` (`dev/tools/board.py:98-123, 808-825, 993-1008`, `dev/.cairn/cairn-lock.yml:23-27`, `install/verify_integrity.py:453-487`).
2. **Best alternative.** Keep this 3-chunk plan and `cairn-board-roadmap/1`, pinning HTML-comment/fence isolation, current-release/duplicate scoping, exact wait-matching, `(target)`-only `Record` resolution, `cairn-board-roadmap/1` keys, `SKILL.md` precedence, and full lockfile finalization directly in Scope, Sequence, and Acceptance criteria (`dev/agent_collaboration.md:289`, `dev/PLANNING.md:14-36`).
3. **What would show it wrong.** Commented `<!-- ## Current release -->` headers inject or trigger false duplicate tables; empty `## Current release` falls through to later releases; `[real-stem](https://evil.example)` pairs via label fallback; `done`/`partial` rows (`dev/PLANNING.md:32,35`) advance wrongly; or `install/verify_integrity.py --target .` fails on unfinalized `.agents/skills/session-start/SKILL.md` (`templates/core/dev/PLANNING.md:27-66`, `install/verify_integrity.py:484-487`).

**Does any rule weaken or disappear?** Potentially under Finding 2: `templates/skills/session-start/SKILL.md:69-71` reads raw `dev/PLANNING.md` before Step 4 runs `board.py --roadmap`, and placing `roadmap` after bare-name `dev/` lookup lets a `roadmap.md` artifact shadow `--drain roadmap`; `dev/rules/planning-board.md`, `SKILL.md:163-234`, and `cairn-board/1` remain otherwise intact.

**Are permanent tests limited to external promises worth their runtime (Pareto 80/20), with developmental and private-helper tests removed?** Yes — C3 tests public `board.py --roadmap` CLI contracts and refusal classes in `tests/test_board_json_contract.py` and keeps `tests/test_session_start_drain_rules.py:28-32` restricted to `$ARGUMENTS`, with no wording pins or private-helper tests (`dev/rules/working-agreements.md:33-34`).

**Steelman.** Routing `--drain roadmap` through a dedicated `board.py --roadmap` (`cairn-board-roadmap/1`) reader with `encode_display` output keeps `cairn-board/1` and `--drain board` intact while enforcing fail-closed containment on untrusted boards.

**Findings (blocking):**

1. **Underspecified HTML-comment isolation, table/duplicate scoping, wait-matching, `Record` target validation, and `cairn-board-roadmap/1` boundary contract (`Scope`, `Acceptance criteria` C1 & C3).** Reusing `_next_sections` (`dev/tools/board.py:98-123`) and `_roadmap_waits` (`993-1008`) leaves `<!-- ... -->` comments unmasked (`templates/core/dev/PLANNING.md:27-46`), risking comment-injected headings/tables/waits; `C1` omits `done`/`~~strikethrough~~`/`partial` (`dev/PLANNING.md:32,35`, `dev/rules/planning-board.md:12-13`), omits empty-`Current release` non-fallback and exact duplicate-table scoping across multi-release boards, omits exact wait-to-row key matching (`#N` / artifact path/stem), leaves `[label](target)` spoofing and Cairn relative `proposals/`/`plans/` multi-link cells unspecified (`dev/PLANNING.md:24-36`), omits `cairn-board-roadmap/1` keys and `--roadmap` CLI flag conflicts, and risks truncating artifact paths under `_encode()` default `limit=48` (`dev/tools/board.py:808`).
   *Closing replacement:*
   - In `Scope` bullet 1 (line 24), replace ``(`cairn-board-roadmap/1`, `ensure_ascii=True`, `ascii()` errors)`` with ``(`cairn-board-roadmap/1` with `schema`, `roadmap_read`, `skipped_symlinks`, `section`, `items`, `unmatched_waits`, `stop`; `ensure_ascii=True`, `ascii()` errors; rejecting `--maintainer`/`--next`/`--archive`)``.
   - Replace `C1` (line 48) with:
```markdown
- **C1:** `python dev/tools/board.py --roadmap` (and `--roadmap --json` with schema `cairn-board-roadmap/1` keys `schema`, `roadmap_read`, `skipped_symlinks`, `section`, `items`, `unmatched_waits`, `stop`; rejecting `--maintainer`/`--next`/`--archive` via `parser.error`) parses `dev/PLANNING.md` ignoring fences, blockquotes, and HTML comments outside fences (with fence markers ignored inside HTML comments and `<!--` ignored inside fences), leaving `cairn-board/1` and `_roadmap_waits` unchanged. Structurally: if normalized `## Current release` exists, require exactly one such heading and at most one roadmap table inside it (`>1` refuses; `0` tables returns empty `items` without falling back); otherwise skip excluded headings (`Waiting on you`, `Where ... stands`, `Later releases`, `Parked*`, `Deferred*`, `Onboarding`, `Terms`, `Working rules*`, `Archive preconditions*`, `Removal preconditions`), select the first remaining `## ` section holding a `| Work | Next step | Record |` or `| Step | Item | Next | Record |` table (refuse if that section holds `>1` table), and ignore all subsequent sections. Parse Markdown link `(target)` separately from `[label]` without falling back to `[label]` on rejected targets; pair `Record` solely to validated single-depth live `proposals/` / `plans/` (or `dev/proposals/` / `dev/plans/`) artifacts (ignoring sibling issue URLs, `archive/`, measurement/code links; marking multiple distinct live matches or cross-kind bare-stem collisions ineligible `ambiguous`). Match `Waiting on Maintainer` bullets only by validated artifact path/stem or exact `#<digits>` token in both bullet and row, parking matched rows (`maintainer-wait`) and emitting unmatched bullets in `unmatched_waits` without blocking unrelated accepted rows. Mark `blocked`, `deferred`, `completed`, `done`, strikethrough, placeholder, Decision/Maintainer-cued, or `partial`-human-gated rows (and paired artifacts gated under `board.py --next` / `Status` / `Waiting on Maintainer` / operative fences) ineligible. Escape all untrusted terminal output via `encode_display` without truncating resolved `artifact` paths at `limit=48`; resolve `--root` via `Path.resolve()`, record symlinks via `_check_source` in `skipped_symlinks`, fail closed (`items: []`, `stop` set, exit nonzero in terminal mode) on `roadmap_read: false` or non-empty `skipped_symlinks`, and exit `1` with empty `--json` stdout on FIFOs, non-regular files, non-UTF-8 reads, or duplicate current-release tables; keep twins byte-identical (`cmp`).
```
   - In `C3` (line 50), replace `` `Record` traversal/URL/`archive/` collisions, `` with `` `Record` traversal/URL/`archive/` collisions, `[label](external-or-traversal)` non-fallback, relative `proposals/`/`plans/` multi-link pairing, `` and replace `completed/` with `completed/done/strikethrough/partial-signing/`.

2. **Unfinalized hash-pinned `SKILL.md` in `dev/.cairn/cairn-lock.yml` and `--drain roadmap` target/pre-read gaps (`Scope`, `Sequence`, `Acceptance criteria` C2).** `dev/.cairn/cairn-lock.yml:23-27` hash-pins `.agents/skills/session-start/SKILL.md` (`verbatim: false`), so `install/verify_integrity.py --target .` (`484-487`) exits `1` after `C2` unless `--finalize` covers both `dev/tools/board.py` and `.agents/skills/session-start/SKILL.md`. Also, placing `roadmap` after bare-name `dev/` lookup (`templates/skills/session-start/SKILL.md:156`) lets a file named `roadmap.md` shadow `--drain roadmap`, and Step 3 (`69-71`) reads raw `dev/PLANNING.md` before `board.py --roadmap` checks symlinks/FIFOs.
   *Closing replacement:*
   - In `Scope` bullet 1 (line 24), replace `for dev/tools/board.py` with `for dev/tools/board.py and .agents/skills/session-start/SKILL.md`.
   - In `Sequence` row `C2` (line 43), append `, lockfile finalize` to `Chunk` and `, dev/.cairn/cairn-lock.yml` to `Ships`.
   - Replace `C2` (line 49) with:
```markdown
- **C2:** Both `SKILL.md` twins match `roadmap` as an exact `--drain` target keyword before bare-name `dev/` artifact lookup, invoke only `python dev/tools/board.py --roadmap` in the current repo without reading raw `dev/PLANNING.md` directly (skipping Step 3's raw `dev/PLANNING.md` Onboarding read under `--drain roadmap`), extend untrusted-data rules to cells/links/comments/fences/waits, display candidate status plus encoded unmatched `Waiting on Maintainer` notices before acting (never treating notices as work authorization and never passing raw row/wait text to fresh reviewers), park unproposed substantive/heavy items, advance at most one eligible artifact (re-checking `board.py --next` after commit) or independently proven trivial defect repair, never run `gh` writes/fetches or open URLs, pass `cmp -s`, and pass `install/verify_integrity.py --target .` after `scaffold.py upgrade --target . --finalize dev/tools/board.py .agents/skills/session-start/SKILL.md`.
```

**Non-blocking:**
- Sibling plan `dev/plans/2026-11-24-step1-carried-defects.md` (`45,52`) also edits `dev/tools/board.py`, `templates/skills/_lib/board.py`, `tests/test_board_json_contract.py`, `dev/.cairn/cairn-lock.yml`, and `CHANGELOG.md`; serialize claims and re-verify `cmp -s` / `verify_integrity.py` across merges.
- `docs/tool-usage.md:131-137` documents `board.py` modes (not `--drain`); update there if desired, or keep `Scope` (`26`) limited to `--drain` docs.

**Not covered:** Runtime test execution (`pytest`), `install/verify_integrity.py` execution (no code diff yet), and live Windows junction/reparse behavior (`dev/tools/session.py:36-38`). Review prose exceeds the 300-word target to furnish exact closing replacements for two blocking findings.

## Response -- Gemini 4 Neon (Strategy) -- 2026-11-24

Folded Internal Plan Review (`0cb3d10d`, `ACCEPT`) and Internal Security Review (`cb4d0cca`, `REVISE`) in full; plan advances to `ready-to-implement`.

- **Security Blocking #1 & Internal Non-blocking (`Scope`, `C1`, `C3`):** Taken in Argon's exact words (incorporating Neon's duplicate-table scoping and `--root` symlink guidance): HTML-comment/fence/blockquote-aware parsing leaving `_roadmap_waits` and `cairn-board/1` intact; structural single current-release table selection with non-fallback on empty `## Current release` and refusal on `>1` table in the selected section; `(target)`-only Markdown link validation with no `[label]` fallback and relative `proposals/`/`plans/` multi-link pairing; exact `#<digits>` / validated artifact wait-to-row matching; `done`/strikethrough/`partial`-human-gated exclusion; full `cairn-board-roadmap/1` schema keys and flag-conflict rejection; `encode_display` without truncating resolved `artifact` paths at `limit=48`; and matching `C3` negative tests.
- **Security Blocking #2 (`Scope`, `Sequence` C2, `C2`):** Taken in Argon's exact words: match `roadmap` before bare-name `dev/` lookup, skip Step 3's raw `dev/PLANNING.md` Onboarding read under `--drain roadmap`, keep wait notices informational and excluded from reviewer packets, and include `.agents/skills/session-start/SKILL.md` in `--finalize` alongside `dev/tools/board.py`.
- **Security Non-blocking:** Noted sibling overlap on `board.py` / `test_board_json_contract.py` / `cairn-lock.yml` / `CHANGELOG.md` with `dev/plans/2026-11-24-step1-carried-defects.md` (serialize merges and re-verify `cmp -s` and `verify_integrity.py`); kept `Scope` limited to `--drain` docs (`docs/tool-usage.md` remains optional outside scope).

**Disposition**: ready-to-implement
**Elapsed**: ~2 minutes
**Tokens**: unknown


## Implementation verification -- Codex Sol -- 2026-11-24

Source `d2dc14cf`; installed hashes `758119d8`. Canonical Python 3.13.13 passed the plan's two-file selection once (231 passed in 17.42 seconds). Plain and JSON smoke passed on Cairn's roadmap, and the fixture exercised the adopter selection and refusals. Both twin comparisons, scoped claim, prose and snippet checks, neutrality and installed-file integrity passed. Full certification and signing were not run. Elapsed and tokens unknown.

## Code review -- GPT-6.1 Terra (Reviewer) -- 2026-11-24

**Obligation**: Internal
**Verdict**: REVISE
**Elapsed**: unknown; **tokens**: unknown.

The strongest case is a local, encoded roadmap view that keeps the existing board contract intact and routes only authorized work. This should happen as framed once C1's row guard works: `dev/tools/board.py` selects the current table and validates live record targets, while the session-start skill makes the view advisory. The best alternative is to retain this design and repair its row guard; a separate scraping path would duplicate the boundary. It would be wrong if a completed row became eligible; the public CLI probe below demonstrates that case.

**Blocking -- strikethrough within a work cell is eligible.** C1 requires strikethrough rows to be ineligible, but `dev/tools/board.py` checks only whether the work cell starts with `~~`. In a temporary adopter root, the public `--roadmap --json` command returned `eligible: true` for `item ~~finished~~`, next step `active`, linked to a reviewed accepted light proposal. Close by parking a row containing strikethrough and syncing the twin. In the existing `test_roadmap_selects_local_release_and_uses_only_record_targets` test, replace `("~~E~~", "active")` with `("item ~~E~~", "active")`; its existing expected `parked` assertion fails on the reviewed code and must pass after the fix.

Audience check: the skill assigns the action to the agent at session start, preserves the local lifecycle and keeps roadmap content as data. Read the plan, changed parser, skill and contract tests; compared the reuse search with existing `PLANNING.md` references and the new roadmap parser. Did not rerun the implementation suite, inspect every host, or conduct the separate Security Review. No full certification or signing was covered.

## Code review -- GPT-6.2 Sol (Security Review) -- 2026-11-24

```
Reviewed commit: 758119d860020ba1263c494c9a1f486ec2a05cd3
Range: 7eded908..758119d8
```

**Obligation**: Internal Security Review
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

A local encoded view gives the agent a fixed data source and leaves authority in the artifact and lifecycle.

**Foundations**

1. **Should this happen as framed?** Keep the separate schema and shared terminal encoder. Fix the source and first-action gaps below (`dev/tools/board.py:1121-1198`).
2. **Best alternative.** Keep one roadmap reader and enforce the existing claim and link checks before selection (`dev/tools/board.py:533-581`, `dev/tools/session.py:1070`).
3. **What would show it wrong?** A claimed artifact appearing eligible or a fenced row reaching selection. Both paths are visible in the reader (`dev/tools/board.py:1024-1027`, `dev/tools/board.py:1173-1182`).

**Blocking**

1. **Initial eligibility bypasses claims.** Roadmap calls the lifecycle selector and skips the claim check at `dev/tools/board.py:755-770`. The skill checks `--next` after committing. Apply the per-artifact claim check before eligibility and preserve the unavailable signal. The public roadmap contract should park a claimed row while leaving an unrelated row eligible.
2. **Linked evidence can disappear from the stop decision.** The accepted-proposal join uses a private skip list checked only after a yield. The plan-source join discards skips (`dev/tools/board.py:640-666`). Propagate both to the roadmap result, including skips after the last yield. Reject Windows junctions along roadmap source paths, using the existing session guard as a reference. Extend source-refusal coverage to linked join evidence and Windows directory links.
3. **Fence closing accepts invalid indentation.** `line.lstrip()` in the closing check lets an indented code line terminate a fence early. Respect Markdown’s closing indentation. Extend the public visibility check to require that such a fence’s contents remain absent.
4. **The skill allows a second roadmap reader.** The shared summary directs operators to `--maintainer`, which reads the same file without the roadmap visibility filter (`dev/tools/board.py:993-1008`). Replace the summary’s wait instruction with “For roadmap, use the encoded waits already shown. For other targets, read `python dev/tools/board.py --maintainer`.”

**Coverage**. The summary weakens the skill’s single-reader rule. The added tests target CLI promises. Static trace only. No test rerun, Windows execution, signing or certification. Over target to record the closure for each source and action gap.

## Response and disposition -- Codex (Implementation) -- 2026-11-24

`e5181e72` parks embedded strikethrough, checks the claims ledger before the first move, refuses linked joins and junctions, respects fence closing indentation, and gives roadmap mode one wait reader. Canonical Python 3.13.13 passed 13 focused roadmap cases in 0.34 seconds. That check modeled the junction signal. Both installed hashes advanced in `0d435560` and matched during the 75-file integrity check. The original 231 cases were run once. Full certification and signing remain release steps. No implementation follow-up remains. Elapsed and tokens unknown.

**Benefit versus cost**: worth it -- agents can read the current project queue without repeating a custom search. Thirteen roadmap checks took 0.34 seconds, with no new installed file. Revisit if adopters need a table format this reader does not handle.

The available meter export lacks per-plan counts.

| Step | Model | Tier | Replies | Weighted | Wait |
|---|---|---|---|---|---|
| C1 | unknown | unknown | unknown | unknown | unknown |
| C2 | unknown | unknown | unknown | unknown | unknown |
| C3 | unknown | unknown | unknown | unknown | unknown |

## Plan costs

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| disposition | gpt-6.2-sol | high | 21 | 474091.2 | unknown |
| code-review-fixes | gpt-6.2-sol | high | 9 | 189320 | unknown |
| C3 | gpt-6.2-sol | high | 17 | 1258225.4 | unknown |
| C2 | gpt-6.2-sol | high | 6 | 611032.4 | unknown |
| C1 | gpt-6.2-sol | high | 9 | 928225.8 | unknown |
| plan-review-security | gemini-4-hydrogen-tiered-xhigh | low | 22 | 950999.625 | unknown |
| plan-review-internal | gemini-4-hydrogen-high | low | 17 | 594546 | unknown |

Commits: 11 before the archive commit (changed the plan or name it).
