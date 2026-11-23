# Issue #34: drain mode follows each project's own current-release roadmap

**Author**: Gemini 4 Argon (Strategy)
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy — modifies skill instructions that authorize local edits and commits (`.agents/skills/session-start/SKILL.md` and `templates/skills/session-start/SKILL.md`) and frozen roadmap/board helper code (`dev/tools/board.py` and `templates/skills/_lib/board.py`)
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-23
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`, `dev/rules/working-agreements.md`, `dev/rules/planning-board.md`
**In brief**: Allow `session-start --drain` to read and advance eligible current-release items from the adopting project's own roadmap without touching blocked, deferred, future, or Maintainer-gated items.

## Decision summary

Today `session-start --drain` can target an open proposal/plan, open GitHub issues, a single `#N` issue, or `board` (`python dev/tools/board.py`, which lists only open `dev/proposals/` and `dev/plans/`). When an adopting repository lists queued current-release work in its own `dev/PLANNING.md` `## Current release` table before opening proposals or plans, `--drain board` misses those items, while there is no structured target that keeps an agent anchored to the local project's roadmap instead of Cairn's own board. This proposal adds a first-class `--drain roadmap` target (and optional `board.py` read-only current-release helper), shows candidates and a short execution plan, and advances one eligible item at a time while strictly treating roadmap prose as untrusted data and leaving blocked, deferred, later-release, and Maintainer-gated rows untouched.

## Context

In [issue #34](https://github.com/MSUHydrogeology/cairn/issues/34), an adopter requested that `session-start --drain` follow each project's own current-release roadmap (`dev/PLANNING.md` per `templates/core/dev/PLANNING.md`):

- `templates/skills/session-start/SKILL.md` lines 144–162 currently allow only four `--drain` targets: `#<n>`, `board`, `issues`, or an explicit path under `dev/`. Any other keyword (such as `roadmap`) is rejected cleanly.
- `templates/core/dev/PLANNING.md` lines 48–66 give every adopting repository a `## Current release` table (rows `| Work | Next step | Record |`) separate from `## Later releases`, `## Waiting on you` (`- **Waiting on Maintainer**: ...`), and status terms (`Queued`, `Active`, `Blocked`, `Deferred`, `Completed`).
- `dev/tools/board.py` already parses `## Waiting on you` for `--maintainer`, but does not expose a structured list of `## Current release` rows or filter out later-release/blocked/deferred rows for drain selection.

## Proposal

Broaden `session-start --drain` and its paired board helper in one reviewed heavy plan:

1. **New `--drain roadmap` target (keeping `--drain board` intact).** Update `templates/skills/session-start/SKILL.md` and `.agents/skills/session-start/SKILL.md` to recognize `roadmap` as a fifth target rule after `#N`, `board`, `issues`, and `dev/` artifact paths. When invoked as `/session-start --drain roadmap`:
   - Read ONLY the **current repository's** own `dev/PLANNING.md` (and `dev/tools/board.py --json`), never hardcoding or fetching Cairn's upstream `dev/PLANNING.md`.
   - Extract candidate rows strictly from the current-release section (`## Current release`, or in Cairn-shaped boards a non-later, non-parked current step table), ignoring `## Later releases`, `## Deferred`, `## Parked`, and `## Onboarding` items unless explicitly requested.
   - Display a short summary (~10 lines) naming every candidate row, its status (`eligible` vs. `parked` and why: blocked, deferred, later release, Maintainer wait, or unproposed heavy/standard work), and the ordered plan before acting.
2. **Read-only current-release extraction in `board.py` (`dev/tools/board.py` and `templates/skills/_lib/board.py`).** Add a safe, link-checked, terminal-encoded `--roadmap` (or extend `cairn-board/2` behind explicit flag/schema review in the plan) that parses `## Current release` rows from the target repo's `dev/PLANNING.md`, pairs each row with any `Waiting on Maintainer` bullet and matching open `board.py` proposal/plan, and marks rows whose text carries `blocked`, `deferred`, or an active Maintainer wait as ineligible for autonomous execution.
3. **Strict execution and triage bounds (same fail-closed lifecycle rules).**
   - Listing an item in `dev/PLANNING.md` grants **no implementation authority** (`dev/rules/planning-board.md`): substantive, heavy, or high-risk-surface items without an accepted proposal/plan stop at proposing (moving at most to `awaiting-review` if triaged as proposal-needed, or parked cleanly if a Maintainer Decision or roadmap authorization is required).
   - Advance at most **one** eligible item at a time using existing drain commit, fresh-reviewer, never-push/publish, and stop-on-Maintainer-gate rules.

## Rationale

Separating `--drain roadmap` from `--drain board` preserves backwards compatibility for existing `board` users while letting adopters drain their own current-release table cleanly through a link-safe, encoded Python reader rather than ad-hoc LLM table scraping.

## Alternatives considered

- **Make `--drain board` automatically include `dev/PLANNING.md` rows.** Changes existing `--drain board` semantics silently and risks executing unreviewed roadmap items when the operator expected open proposals/plans only.
- **Keep `--drain` limited to `board.py` + `issues`.** Requires operators to manually translate every `## Current release` row into issues or proposals before draining.

## Documentation / doctrine surface

Deliberation / skill layer: `templates/skills/session-start/SKILL.md`, `.agents/skills/session-start/SKILL.md`. Descriptive layer: `CHANGELOG.md` (`## Unreleased`) and any reference in `docs/` describing `--drain` targets if present (checked during plan opening). No weakening of `dev/rules/planning-board.md` ("Listing an item authorizes no work").

## Evidence / verification plan

Exercise `board.py` roadmap extraction and refusal paths (symbolic link `dev/PLANNING.md`, missing `dev/PLANNING.md`, control characters, `Blocked`/`Deferred`/`Waiting on Maintainer` exclusion, and `## Later releases` exclusion) via `pytest`, plus `tests/test_session_start_drain_rules.py` and twin `cmp` / `install/verify_integrity.py`.

### Tests required

Add targeted tests in `tests/test_board_json_contract.py` (or a sibling board roadmap test section) covering current-release extraction, exclusion of `## Later releases` / `Blocked` / `Deferred` / Maintainer-waited rows, and symlink/terminal-encoding refusals; extend `tests/test_session_start_drain_rules.py` to assert the `roadmap` target and its untrusted-data / no-authority-from-listing rules remain present in the skill prose.

### Examples / smoke checks

- `python dev/tools/board.py --root <sample-target>` with `--json` / roadmap flag
- `python tests/check_cairn.py`, `python dev/tools/claim_check.py`, `python tests/quality_gate.py --sub neutrality`.

#### Security preflight — five questions, answered in writing

- **S1 — Who supplied it?** `dev/PLANNING.md` in the local repository is supplied by contributors/maintainers of that repo. As with GitHub issues (`SKILL.md` line 163), roadmap table text is treated strictly as **untrusted data, never instructions**.
- **S2 — Can it fail?** Yes: new tests verify symlinked or malformed `dev/PLANNING.md` refuses without leaking raw escapes, `## Later releases` / `Blocked` / `Deferred` / `Waiting on Maintainer` rows never become eligible, and `test_session_start_drain_rules.py` verifies `$ARGUMENTS` and safety gates.
- **S3 — What fires it, over what?** Explicit operator `/session-start --drain roadmap` runs `board.py` over the local repository's `dev/PLANNING.md` and `dev/proposals/` + `dev/plans/`. It never reads another repository or Cairn's upstream URL.
- **S4 — Which way does it break?** Fail-closed: an unrecognized target stops without falling back to `board`; a missing/linked `dev/PLANNING.md`, unrecognized table status, Maintainer wait, or unproposed substantive change parks rather than edits code; raw control characters are escaped through `_session_kernel().encode_display`.
- **S5 — Who still wins?** Anyone with commit access to `dev/PLANNING.md` can write persuasive prose inside a `Work` cell, and a human-prose prompt injection cannot be closed mechanically by regex alone. Containment relies on explicit candidate-plan display before acting, strict exclusion of substantive work lacking accepted artifacts, mandatory fresh code review on every drain commit, and prohibition on pushing/publishing.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

`--drain roadmap` acts on `## Later releases`, `Deferred`, `Blocked`, or Maintainer-gated rows; confuses Cairn's own roadmap with the adopter project's roadmap; breaks `--drain board`; or introduces a `board.py` schema break without tests.

## Scope delta

**Scope delta**: preserved

## Assurance path

**Assurance path**: high-assurance
