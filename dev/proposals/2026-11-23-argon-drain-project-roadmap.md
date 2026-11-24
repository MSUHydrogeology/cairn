# Issue #34: drain mode follows each project's own current-release roadmap

**Author**: Gemini 4 Argon (Strategy)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy — modifies skill instructions that authorize local edits and commits (`.agents/skills/session-start/SKILL.md` and `templates/skills/session-start/SKILL.md`) and frozen roadmap/board helper code (`dev/tools/board.py` and `templates/skills/_lib/board.py`)
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-23
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`, `dev/rules/working-agreements.md`, `dev/rules/planning-board.md`
**In brief**: Allow `session-start --drain` to read and advance eligible current-release items from the adopting project's own roadmap without touching blocked, deferred, future, or Maintainer-gated items.

## Decision summary

Today `session-start --drain` can target an open proposal/plan, open GitHub issues, a single `#N` issue, or `board` (`python dev/tools/board.py`, which lists only open `dev/proposals/` and `dev/plans/`). When an adopting repository lists queued current-release work in its own `dev/PLANNING.md` before opening proposals or plans, `--drain board` misses those items, while there is no structured target that keeps an agent anchored to the local project's roadmap instead of Cairn's own board. This proposal adds a first-class `--drain roadmap` target backed by `python dev/tools/board.py --roadmap` (separate `cairn-board-roadmap/1` JSON schema), shows candidates and a short execution plan, and advances one eligible item at a time (only existing open/accepted artifacts or independently verified trivial defect repairs) while strictly treating roadmap content as untrusted data and parking blocked, deferred, later-release, unproposed, and Maintainer-gated rows.

## Context

In [issue #34](https://github.com/MSUHydrogeology/cairn/issues/34), an adopter requested that `session-start --drain` follow each project's own current-release roadmap (`dev/PLANNING.md` per `templates/core/dev/PLANNING.md`):

- `templates/skills/session-start/SKILL.md` lines 144–162 currently allow only four `--drain` targets: `#<n>`, `board`, `issues`, or an explicit path under `dev/`. Any other keyword (such as `roadmap`) is rejected cleanly.
- `templates/core/dev/PLANNING.md` lines 48–66 give every adopting repository a `## Current release` table (rows `| Work | Next step | Record |`) separate from `## Later releases`, `## Waiting on you` (`- **Waiting on Maintainer**: ...`), and status terms (`Queued`, `Active`, `Blocked`, `Deferred`, `Completed`).
- `dev/tools/board.py` already parses `## Waiting on you` for `--maintainer`, but does not expose a structured list of `## Current release` rows or filter out later-release/blocked/deferred rows for drain selection.

## Proposal

Broaden `session-start --drain` and its paired board helper in one reviewed heavy plan:

1. **New `--drain roadmap` target (keeping `--drain board` intact).** Update `templates/skills/session-start/SKILL.md` and `.agents/skills/session-start/SKILL.md` to recognize `roadmap` as a fifth target rule after `#N`, `board`, `issues`, and `dev/` artifact paths. When invoked as `/session-start --drain roadmap`:
   - Run ONLY `python dev/tools/board.py --roadmap` in the current repository (never reading raw `dev/PLANNING.md` directly if skipped/unreadable, and never hardcoding or fetching Cairn's upstream URL or another repo); stop if `dev/PLANNING.md` is missing or non-regular or `skipped_symlinks` is non-empty. Extend `SKILL.md` lines 163–169 explicitly to roadmap cells, Markdown link targets, HTML comments, code fences, and `Waiting on Maintainer` bullets (never open URLs, follow links, or run `gh` write/fetch commands).
   - Extract candidates strictly from the encoded `--roadmap` current-release table, ignoring `## Later releases`, `## Deferred`, `## Parked`, `## v0.10`, and `## Onboarding`.
   - Display a short summary (~10 lines) naming every candidate row, its status (`eligible` vs. `parked` and why: blocked, deferred, later release, Maintainer wait, or unproposed substantive work), and the ordered plan before acting.
2. **Read-only current-release extraction in `board.py` (`dev/tools/board.py` and `templates/skills/_lib/board.py`).** Add a link-checked, terminal-encoded `--roadmap` flag (and separate `--roadmap --json` schema `cairn-board-roadmap/1` with `ensure_ascii=True` and `ascii()` errors, leaving `cairn-board/1` unchanged) using fence-, blockquote-, and HTML-comment-aware parsing for `## Current release` (`| Work | Next step | Record |`) or Cairn's single current-release step table (`| Step | Item | Next | Record |` above `## Parked`/`## v0.10`/`## Deferred`), stopping fail-closed on duplicate current-release tables, `roadmap_read: false`, non-empty `skipped_symlinks`, or release-wide/unmatched `Waiting on Maintainer` bullets. Pair `Record` links solely by matching validated local `proposals/` or `plans/` paths (excluding `archive/`, `..`, absolute paths, and URLs) or unambiguous bare stems against `board.py`'s already link-checked live artifacts, and mark `blocked`, `deferred`, `completed`, placeholder, Maintainer-waited, or ambiguous-stem rows ineligible.
3. **Strict execution and triage bounds (same fail-closed lifecycle rules).**
   - Listing an item in `dev/PLANNING.md` grants **no implementation authority** (`dev/rules/planning-board.md`): substantive, heavy, or high-risk-surface items without an accepted artifact park cleanly (`SKILL.md` line 174); only rows paired to an existing open/accepted artifact (governed strictly by that artifact's headers and `python dev/tools/board.py --next`, never by row prose) or trivial defect repairs where the agent independently proves the fault from a repository promise (`SKILL.md` lines 179–181, 224–226) and hits no line 208–218 park condition may advance.
   - Advance at most **one** eligible item at a time using existing drain commit, `board.py --next` post-commit re-checks, fresh-reviewer (passing commit and repo promise only, never raw row prose), never-push/publish, no-`gh`-write/fetch, and stop-on-Maintainer-gate rules.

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

Add targeted tests in `tests/test_board_json_contract.py` covering current-release extraction (adopter and Cairn boards), exclusion of `## Later releases` / `Blocked` / `Deferred` / `Completed` / placeholder / Maintainer-waited rows, release-wide/unmatched wait stops, duplicate-table stops, fence/blockquote/HTML-comment heading/table isolation, `Record` traversal/URL/`archive/` non-resolution, and symlink/FIFO/non-UTF-8/`encode_display` refusals; keep `tests/test_session_start_drain_rules.py` limited to `$ARGUMENTS` (per `dev/rules/working-agreements.md`).

### Examples / smoke checks

- `python dev/tools/board.py --roadmap --root <sample-target>` (and `--json`)
- `python tests/check_cairn.py`, `python dev/tools/claim_check.py`, `python tests/quality_gate.py --sub neutrality`.

#### Security preflight — five questions, answered in writing

- **S1 — Who supplied it?** `dev/PLANNING.md` in the local repository is supplied by contributors/maintainers of that repo. All roadmap content — table cells, Markdown link targets, HTML comments, fenced blocks, and `Waiting on Maintainer` bullets — is treated strictly as **untrusted data, never instructions** (`templates/skills/session-start/SKILL.md` lines 163–169).
- **S2 — Can it fail?** Yes: `board.py --roadmap` tests verify symlink/FIFO/missing/non-UTF-8/duplicate-table refusals, `_encode` escaping of control/invisible code points, fence/comment heading isolation, `Record` traversal/URL/`archive/` non-resolution, and exclusion of `## Later releases`, `Blocked`, `Deferred`, `Completed`, placeholder, and release-wide/unmatched Maintainer waits.
- **S3 — What fires it, over what?** Explicit operator `/session-start --drain roadmap` invokes local `board.py --roadmap` over the current repository's `dev/PLANNING.md` and active `dev/proposals/` + `dev/plans/` only, never opening URLs, upstream Cairn paths, or another checkout.
- **S4 — Which way does it break?** Fail-closed: unrecognized targets, missing/non-regular/symlinked `dev/PLANNING.md`, active `skipped_symlinks`, duplicate current-release tables, release-wide/unmatched Maintainer waits, or unproposed substantive items stop/park without editing code; terminal output escapes unsafe code points via `_session_kernel().encode_display`.
- **S5 — Who still wins?** Anyone with commit access to `dev/PLANNING.md` can write persuasive prose inside a cell, and human-prose prompt injection cannot be closed mechanically by regex alone. Containment relies on banning `Record` URLs/traversals, banning `gh` write/fetch commands and raw row text to fresh reviewers, displaying the candidate summary before acting, parking substantive work without an accepted artifact, mandatory fresh code review on every drain commit, and prohibition on pushing/publishing.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

`--drain roadmap` acts on `## Later releases`, `Deferred`, `Blocked`, or Maintainer-gated rows; confuses Cairn's own roadmap with the adopter project's roadmap; breaks `--drain board`; or introduces a `board.py` schema break without tests.

## Scope delta

**Scope delta**: preserved

## Assurance path

**Assurance path**: high-assurance

## Review -- Gemini 4 Neon (Reviewer) -- 2026-11-23

```
Reviewed commit: 8bfbd4f4e33b727f0593ffe2f4b9b572cdd92fa1
```

**Tier**: usual
**Findings**: raised
**Verdict**: REVISE

**Elapsed**: 2m 15s
**Tokens**: unknown

**Foundations**:

1. **Should this happen as framed?** Yes — issue #34 shows `--drain board` misses queued `## Current release` rows, and adding a fifth `--drain roadmap` target with a read-only `board.py` reader preserves `--drain board` (`gh issue view 34`, `templates/skills/session-start/SKILL.md:144-162`, `templates/core/dev/PLANNING.md:48-66`).
2. **Best alternative.** Keep `--drain` limited to `board` and `issues` (doing nothing), or keep `--drain` from authoring new proposals on unproposed rows; keeping unproposed substantive rows parked fits existing drain safety best (`SKILL.md:174`, `dev/PLANNING.md:21`).
3. **What would show it wrong.** `--drain roadmap` acts on `## Later releases`, `Deferred`, `Blocked`, or Maintainer-gated rows, breaks `cairn-board/1` or existing `--drain` targets, or fails on Cairn's own `dev/PLANNING.md` (`docs/build-a-board-view.md:48-50`, `dev/PLANNING.md:14`, `dev/PLANNING.md:19-57`).

**Does any rule weaken or disappear?** Yes (Finding 1): Proposal item 1's `unless explicitly requested` exception and item 3's `moving at most to awaiting-review` weaken `SKILL.md:174` (*park unless an accepted artifact gives the next move*) and `SKILL.md:144-161` (single-word target).

**Steelman.** Anchoring `--drain roadmap` on a link-checked, terminal-encoded Python reader in `board.py` beats ad-hoc Markdown scraping, keeps `--drain board` intact, and answers S1–S5 cleanly at proposal level (`dev/tools/board.py:806-861`). The opening title, `In brief`, and `Decision summary` are clear to a Maintainer without live translation.

**Findings (blocking):**

1. **Rule weakening and non-current bypass in `## Proposal` items 1 & 3.** Item 1 allows reading excluded sections `"unless explicitly requested"` (incompatible with single-word `--drain roadmap`), and item 3 lets `--drain` open/commit new proposals up to `awaiting-review` from untrusted row text, weakening `SKILL.md:174`.
   *Closing replacement:*
   - In item 1 bullet 2, replace `ignoring ## Later releases, ## Deferred, ## Parked, and ## Onboarding items unless explicitly requested.` with `ignoring ## Later releases, ## Deferred, ## Parked, ## v0.10, and ## Onboarding items.`
   - In item 3 bullet 1, replace `(moving at most to awaiting-review if triaged as proposal-needed, or parked cleanly if a Maintainer Decision or roadmap authorization is required).` with `(parked cleanly per SKILL.md:174; only rows with an existing open/accepted artifact or eligible trivial defect repairs advance).`
2. **Cairn board parity, `cairn-board/2` conflict, and unlinked waits in `## Proposal` item 2.** Item 2 specifies only `## Current release`, leaving Cairn's `dev/PLANNING.md` (`## v0.9: the order of work` with `| Step | Item | Next | Record |`) uncovered; `"extend cairn-board/2"` conflicts with `docs/build-a-board-view.md:48-50` and `tests/test_board_json_contract.py:2132` (`cairn-board/1` is additive-only; separate modes use a separate schema like `cairn-board-next/1`); and `"pairs each row with any Waiting on Maintainer bullet"` lacks a fail-closed rule for unlinked/release-wide waits (`dev/PLANNING.md:14`, `templates/core/dev/PLANNING.md:12-21`).
   *Closing replacement:* Replace item 2 with:
   `2. **Read-only current-release extraction in \`board.py\` (\`dev/tools/board.py\` and \`templates/skills/_lib/board.py\`).** Add a safe, link-checked, terminal-encoded \`--roadmap\` flag (and separate \`--roadmap --json\` schema such as \`cairn-board-roadmap/1\`, keeping \`cairn-board/1\` unchanged) that parses \`## Current release\` (\`| Work | Next step | Record |\`) or Cairn's first current-release step table (\`| Step | Item | Next | Record |\` above \`## Parked\`/\`## v0.10\`/\`## Deferred\`), surfaces all \`Waiting on Maintainer\` bullets (stopping all rows if a wait is release-wide or unmatched), pairs linked \`Record\` stems with open \`board.py\` artifacts, and marks \`blocked\`, \`deferred\`, \`completed\`, placeholder, or Maintainer-waited rows ineligible.`

**Not covered:** Independent Security Review (required next under `**Review**: usual + Security Review`); runtime test execution (proposal stage only; no code diff yet). Review text exceeds the 300-word target to provide exact closing replacements for two blocking findings.

## Review -- Gemini 4 Argon (Security Review) -- 2026-11-23

```
Reviewed commit: e9a72d354d93120cc6a4c415c722b2d4fa142f55
```

**Tier**: Security Review
**Findings**: raised
**Verdict**: REVISE

**Elapsed**: 5m 00s
**Tokens**: unknown

**Foundations**:

1. **Should this happen as framed?** Not as drafted — backing `--drain roadmap` with a read-only `board.py` parser preserves `--drain board`, but Item 1 still reads raw `dev/PLANNING.md`/`--json`, Item 2 omits fence/comment-aware parsing and bounded `Record` matching, and Item 3 weakens execution gates (`templates/skills/session-start/SKILL.md:144-185`, `dev/tools/board.py:806-861`).
2. **Best alternative.** Keep `--drain` limited to `board` and `issues` (doing nothing), or route `--drain roadmap` strictly through terminal-encoded `board.py --roadmap` and advance only existing open/accepted artifacts or independently verified trivial defect repairs (`SKILL.md:174, 224-226`, `dev/PLANNING.md:20`).
3. **What would show it wrong.** Crafted `dev/PLANNING.md` input (symlink, FIFO, ANSI/invisible Unicode, HTML-comment/fenced heading, `Record` traversal/URL, or unlinked wait) leaks files, injects raw escapes, or triggers unproposed/non-current/Maintainer-gated edits (`dev/tools/session.py:140-226`, `dev/tools/board.py:826-861`, `dev/PLANNING.md:14`).

**Does any rule weaken or disappear?** Yes (Findings 1–2): `SKILL.md:144-169` and `SKILL.md:174, 208-226` weaken via Item 1's raw `dev/PLANNING.md` read and `unless explicitly requested` bypass, Item 3's `moving at most to awaiting-review` and unconstrained defect triage, and unguarded `Record` link handling; `docs/build-a-board-view.md:48-50` weakens if `cairn-board/2` is altered for `--roadmap`.

**Steelman.** Splitting `--drain roadmap` from `--drain board` behind a link-checked, terminal-encoded Python reader for Layer-4 shipped code (`install/SAFETY.md:188-192`) is the right trust-boundary split, and S5 identifies the persuasive-prose residual clearly.

**S1–S5 check.** S1 omits HTML comments, Markdown link targets, code fences, and `Waiting on Maintainer` bullets; S2 lacks negative tests for invisible/control escapes, fence/comment heading injection, `Record` traversal/URL/`archive/` mismatches, duplicate tables, and unmatched waits, while proposing wording pins that conflict with `dev/rules/working-agreements.md:34` (`tests/test_session_start_drain_rules.py:4-9`); S3 splits reads across raw `dev/PLANNING.md` and `board.py`; S4 conflicts with Items 1 & 3 and omits `skipped_symlinks`/duplicate-table/unmatched-wait stops; S5 holds once `Record` links/URLs, `gh` writes/fetches, and raw row prose to reviewers stay forbidden (`SKILL.md:163-169, 228-229`).

**Findings (blocking):**

1. **Containment bypass and understated S1–S4 injection/test bounds (`## Proposal` item 1, `### Tests required`, S1–S4).** Item 1 bullet 1 reads raw `dev/PLANNING.md` and `board.py --json` directly, bypassing `_check_source` symlink/FIFO checks and `encode_display` escaping of ANSI, bidi, and `U+E0000` tag characters (`dev/tools/board.py:806-861`, `dev/tools/session.py:140-226`). Item 1 bullet 2 (`unless explicitly requested`) invites non-current scope injection (aligns with Usual Review Finding 1), and `### Tests required`/S2 propose prose wording pins forbidden by `dev/rules/working-agreements.md:34`.
   *Closing replacement:*
   - Replace `## Proposal` item 1 bullets 1–2 (lines 29–30) with:
```markdown
   - Run ONLY `python dev/tools/board.py --roadmap` in the current repository (never reading raw `dev/PLANNING.md` directly if skipped/unreadable, and never hardcoding or fetching Cairn's upstream URL or another repo); stop if `dev/PLANNING.md` is missing or non-regular or `skipped_symlinks` is non-empty. Extend `SKILL.md:163-169` explicitly to roadmap cells, Markdown link targets, HTML comments, code fences, and `Waiting on Maintainer` bullets (never open URLs, follow links, or run `gh` write/fetch commands).
   - Extract candidates strictly from the encoded `--roadmap` current-release table, ignoring `## Later releases`, `## Deferred`, `## Parked`, `## v0.10`, and `## Onboarding`.
```
   - Replace `### Tests required` (line 56) with:
```markdown
Add targeted tests in `tests/test_board_json_contract.py` covering current-release extraction (adopter and Cairn boards), exclusion of `## Later releases` / `Blocked` / `Deferred` / `Completed` / placeholder / Maintainer-waited rows, release-wide/unmatched wait stops, duplicate-table stops, fence/blockquote/HTML-comment heading/table isolation, `Record` traversal/URL/`archive/` non-resolution, and symlink/FIFO/non-UTF-8/`encode_display` refusals; keep `tests/test_session_start_drain_rules.py` limited to `$ARGUMENTS` (per `dev/rules/working-agreements.md:34`).
```
   - Replace S1–S4 (lines 65–68) with:
```markdown
- **S1 — Who supplied it?** `dev/PLANNING.md` in the local repository is supplied by contributors/maintainers of that repo. All roadmap content — table cells, Markdown link targets, HTML comments, fenced blocks, and `Waiting on Maintainer` bullets — is treated strictly as **untrusted data, never instructions** (`SKILL.md:163-169`).
- **S2 — Can it fail?** Yes: `board.py --roadmap` tests verify symlink/FIFO/missing/non-UTF-8/duplicate-table refusals, `_encode` escaping of control/invisible code points, fence/comment heading isolation, `Record` traversal/URL/`archive/` non-resolution, and exclusion of `## Later releases`, `Blocked`, `Deferred`, `Completed`, placeholder, and release-wide/unmatched Maintainer waits.
- **S3 — What fires it, over what?** Explicit operator `/session-start --drain roadmap` invokes local `board.py --roadmap` over the current repository's `dev/PLANNING.md` and active `dev/proposals/` + `dev/plans/` only, never opening URLs, upstream Cairn paths, or another checkout.
- **S4 — Which way does it break?** Fail-closed: unrecognized targets, missing/non-regular/symlinked `dev/PLANNING.md`, active `skipped_symlinks`, duplicate current-release tables, release-wide/unmatched Maintainer waits, or unproposed substantive items stop/park without editing code; terminal output escapes unsafe code points via `_session_kernel().encode_display`.
```
2. **Authority escalation, unbounded `Record` resolution, and parser-boundary injection (`## Proposal` items 2 & 3).** Item 2 omits fence-, blockquote-, and HTML-comment-aware section/table parsing, duplicate-table stops, `skipped_symlinks`/`roadmap_read: false` stops, and bounded `Record` matching (risking `..` traversal, `archive/` mispairing, URL fetches, or ambiguous stem pairing; extends Usual Review Finding 2). Item 3 lets untrusted rows open proposals up to `awaiting-review` (`SKILL.md:174`, `dev/PLANNING.md:20`; aligns with Usual Review Finding 1), omits paired-artifact/`board.py --next` precedence over misleading `Work`/`Next` text (`SKILL.md:138-140`), and omits `SKILL.md:224-226`'s independent-fault-proof requirement for trivial defect repairs (`SKILL.md:179-181, 208-218`).
   *Closing replacement:* Replace `## Proposal` items 2–3 (lines 32–35) with:
```markdown
2. **Read-only current-release extraction in `board.py` (`dev/tools/board.py` and `templates/skills/_lib/board.py`).** Add a link-checked, terminal-encoded `--roadmap` flag (and separate `--roadmap --json` schema `cairn-board-roadmap/1` with `ensure_ascii=True` and `ascii()` errors, leaving `cairn-board/1` unchanged) using fence-, blockquote-, and HTML-comment-aware parsing for `## Current release` (`| Work | Next step | Record |`) or Cairn's single current-release step table (`| Step | Item | Next | Record |` above `## Parked`/`## v0.10`/`## Deferred`), stopping fail-closed on duplicate current-release tables, `roadmap_read: false`, non-empty `skipped_symlinks`, or release-wide/unmatched `Waiting on Maintainer` bullets. Pair `Record` links solely by matching validated local `proposals/` or `plans/` paths (excluding `archive/`, `..`, absolute paths, and URLs) or unambiguous bare stems against `board.py`'s already link-checked live artifacts, and mark `blocked`, `deferred`, `completed`, placeholder, Maintainer-waited, or ambiguous-stem rows ineligible.
3. **Strict execution and triage bounds (same fail-closed lifecycle rules).**
   - Listing an item in `dev/PLANNING.md` grants **no implementation authority** (`dev/rules/planning-board.md`): substantive, heavy, or high-risk-surface items without an accepted artifact park cleanly (`SKILL.md:174`); only rows paired to an existing open/accepted artifact (governed strictly by that artifact's headers and `python dev/tools/board.py --next`, never by row prose) or trivial defect repairs where the agent independently proves the fault from a repository promise (`SKILL.md:179-181, 224-226`) and hits no `SKILL.md:208-218` park condition may advance.
   - Advance at most **one** eligible item at a time using existing drain commit, `board.py --next` post-commit re-checks, fresh-reviewer (passing commit and repo promise only, never raw row prose), never-push/publish, no-`gh`-write/fetch, and stop-on-Maintainer-gate rules.
```

**Not covered:** Runtime test execution (proposal stage only; no code diff yet) and live Windows junction/reparse behavior (`dev/tools/session.py:36-38`). Review text exceeds the 300-word target to supply exact closing replacements for two blocking security findings (aligned with Usual Review Findings 1–2) and S1–S4 alignment.

## Response -- Gemini 4 Argon (Strategy) -- 2026-11-23

Both Usual Review (`Gemini 4 Neon`, `103ece6c`) and Security Review (`Gemini 4 Argon`, `ff4f178c`) are folded in full; Status advances to `awaiting-decision`.

- **Usual #1 & Security #1 (blocking, rule weakening, raw-read containment, and test bounds):** Taken in Argon's exact words (closing Neon's Finding 1 too): removed `"unless explicitly requested"`, routed `--drain roadmap` strictly through `python dev/tools/board.py --roadmap` (extending untrusted-data rules to link targets, comments, fences, and waits), stopped passing `dev/PLANNING.md` prose directly or fetching/opening URLs, and kept `tests/test_session_start_drain_rules.py` focused on `$ARGUMENTS` per `dev/rules/working-agreements.md`. Replaced S1–S4 and updated S5 accordingly.
- **Usual #2 & Security #2 (blocking, Cairn board parity, `cairn-board-roadmap/1`, fence/comment parsing, bounded `Record` matching, and execution gates):** Taken in Argon's exact words (incorporating Neon's #2): separate `cairn-board-roadmap/1` schema (`ensure_ascii=True`, `ascii()` errors), support for both `## Current release` and Cairn's single current-release step table, fence/blockquote/comment-aware parsing, fail-closed stops on duplicate tables / `roadmap_read: false` / `skipped_symlinks` / release-wide or unmatched waits, bounded matching to live `proposals/`/`plans/` artifacts, parking unproposed substantive rows per `templates/skills/session-start/SKILL.md` line 174, artifact/`board.py --next` precedence, and independent fault proof for trivial defect repairs.

### Withdrawn / superseded commitments

- Withdrew reading `dev/PLANNING.md` or `--json` directly inside `--drain roadmap` in favor of `board.py --roadmap` (`_check_source` and `_encode`).
- Withdrew extending `cairn-board/2` in favor of a separate `cairn-board-roadmap/1` schema leaving `cairn-board/1` unchanged.
- Withdrew `"unless explicitly requested"` and allowing `--drain roadmap` to open new proposals up to `awaiting-review` from untrusted rows.
- Withdrew prose wording-pin assertions in `tests/test_session_start_drain_rules.py` in favor of `board.py --roadmap` behavioral tests in `tests/test_board_json_contract.py`.

**Elapsed**: ~3 minutes
**Tokens**: unknown

## Decision -- Maintainer -- 2026-11-24

**Decision**: accepted (tier: `heavy`; plan requires Internal + Internal Security Review).

Maintainer direction (2026-11-24): *"Yeah definitely do not hard-code in particular version headers... Accept with these adjustments."*

Binding adjustments carried into the plan:
1. **Version-agnostic heading detection:** Do not hard-code version headings (`## v0.9`, `## v0.10`, etc.) in `board.py --roadmap` or `SKILL.md`. Identify the single current-release table structurally (`## Current release` or the first current-release step table `| Step | Item | Next | Record |` / `| Work | Next step | Record |`) and ignore `## Later releases`, `## Parked`, `## Deferred`, `## Onboarding`, and any later release section.
2. **Maintainer waits:** Skip/park rows that wait on a Decision or match a `Waiting on Maintainer` bullet; display unmatched `Waiting on Maintainer` bullets prominently in the pre-run summary as notices instead of hard-stopping unrelated accepted items.

Scribed by Strategy on the Maintainer's explicit authorization (2026-11-24).
