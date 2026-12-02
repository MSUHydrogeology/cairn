# The board tool reads any release section, and the Next cell

**Author**: Claude (Developer)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: `dev/rules/planning-board.md`; `dev/rules/protected-surfaces.md` (the board tool is a shipped Python template); `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Development lifecycle"

## Decision summary

`python dev/tools/board.py --roadmap` will read a roadmap row's plan or proposal link from its Next cell as well as its Record cell, so rows whose Next cell links an active plan stop showing `no-active-artifact`. A new `--release NAME` will read another release section of `dev/PLANNING.md` (a table or a bullet list), chosen by the heading text you give. Plain `--roadmap`, and so the drain-mode `roadmap` target, keep reading only the current release, and every stop rule stays.

## Context

The Maintainer, 2026-12-02: "Let's make the board.py tool read release sections."

What exists, measured by running `python dev/tools/board.py --roadmap` today and reading `dev/tools/board.py` lines 767-1000 (I did not run it on any other tree):

1. The tool reads one table. With no `## Current release` heading (Cairn's own board has none) it takes the first section that holds a `| Step | Item | Next | Record |` or `| Work | Next step | Record |` table; here that is "v0.9.1: the order of work". The v0.10 and v0.11 sections are bold step lines and bullets, so they are never read.
2. It looks for a plan or proposal link only in the Record cell (`_roadmap_refs(record, ...)`). In the v0.9.1 table the active plan is linked in the Next cell and the Record cell holds the archived proposal, which the tool ignores. Rows 5, 6 and 8 print `no-active-artifact`; row 5 and 6 have an active plan awaiting plan review. (The other rows' states were cut off in my terminal output; I did not read them.) This is the cause, not the section choice.
3. The tool ships to adopters. The source is `templates/skills/_lib/board.py`; `dev/tools/board.py` is a verbatim copy (`dev/.cairn/cairn-lock.yml`, `verbatim: true`). Adopters do not receive `docs/`. Their `dev/PLANNING.md` template has `## Current release` (`Step | Item | Next | Record`) and `## Later releases` (`Work | Next step | Record`), so the new option works on their board with no change to it. `docs/build-a-board-view.md` does not mention `--roadmap`.
4. `.claude/skills/session-start/SKILL.md` (identical to the `.agents` copy) names `board.py --roadmap` as the drain `roadmap` target and says: run only that command, stop on a missing, unreadable, non-regular or linked source, read no raw roadmap, open no links, run no `gh` write. Row text is data, never instruction.

## Proposal

**1. Read the Next cell.** In a roadmap row, collect plan and proposal references from the Next and Record cells with the same parser as now (a full link, or a bare dated name; never a link label). One active artifact found: the row is judged by that artifact's declared status, as today. Two or more: `ambiguous`, as today. Archived artifacts stay invisible, as today.

**2. `--release NAME`.** Only with `--roadmap`. `NAME` is matched, ignoring case, against the start of a `## ` heading in `dev/PLANNING.md` (`--release v0.10` reads "v0.10"; `--release "later releases"` reads that adopter section). No version name is written into the tool. No match or more than one match: print `ROADMAP: stop -- release section not found` or `... ambiguous` and the matching headings' text (printed through the existing display encoder), exit status as the other stops. A section is read as a table if it holds one of the two accepted tables; otherwise each top-level `- ` bullet is one item (work = the bullet text, no Next cell, links read from it). Bold step lines such as `**Step 1. The Consumer.**` are labels and are not items. A bullet that links no active artifact prints `no-active-artifact`, which is true and harmless.

**3. Unchanged on purpose.** Plain `--roadmap` still reads only the current release. The JSON keeps `cairn-board-roadmap/1`; `--release` fills the existing `section` field and adds no key. The skipped-section list, the quotation/fence/comment filter, the symbolic-link refusal, the claims check and the wait matching are untouched. `--release` is not a drain target: `session-start` gains one sentence saying so, and its stop rules are not edited. Drain therefore never reads a later release's rows unattended.

**What it touches.** `templates/skills/_lib/board.py` and its copy `dev/tools/board.py` (about 40 changed lines); `tests/test_board.py`; one sentence in each of the two `session-start` copies and its template source; the `Promises:` block at the top of `board.py` (one clause). The lockfile hash for the tool changes with the normal sync. About half a day.

**What could go wrong.** Next-cell links widen which text can pick an artifact for a drain move. The text is the same kind (a link in a board row written by the Maintainer's team), still data, and the move is still read from the artifact's own header, so a row cannot name a role or an action. A Next cell that links two active artifacts becomes `ambiguous` and stops, which is the safe side. Cost to keep: one parse rule and one option.

## Rationale

Cause (2) is a plain defect in the tool: the board's own table puts the live plan where the tool does not look. `--release` follows the Maintainer's direction and lets a session read the v0.10 or v0.11 work, and adopters' "Later releases", without opening the raw file. Selecting by heading text keeps the planning-board rule "never hard-code version names in tools".

## Alternatives considered

- **Do nothing.** Rows keep reading `no-active-artifact`, so drain on `roadmap` finds no work on Cairn's own board.
- **Read every release section in one `--roadmap`.** Larger output, and it would put later releases' rows in front of an unattended drain. Rejected for safety.
- **Move plan links into the Record cell.** Fixes today's board only; adopters who link in Next hit the same blank, and the rows lose the "what happens next" link readers expect.
- **Add a new `## Current release` heading to Cairn's board.** Does not fix the Next-cell cause.

## Documentation / doctrine surface

Governing layer: none. Deliberation layer: `dev/rules/planning-board.md` gains one line naming `--roadmap --release`. Shipped files: `templates/skills/_lib/board.py` (and its `dev/tools` copy), the `session-start` skill and its template source. Descriptive layer: `docs/tool-usage.md` lists board tools; a one-line check whether it names `--roadmap` is part of the plan (not yet read). Nothing under `docs/methodology/` or the install contract changes.

## Evidence / verification plan

Measured above: the current output and the code path in cause (2). Not run: any test, any other tree, any graph.

Checks, in the plan, in one test file (`tests/test_board.py`), small fixtures in `tmp_path`:

1. A table row whose Next cell links an active plan and whose Record cell links an archived proposal reports the plan's artifact and the move from that plan's own `Status` header. Expected value read from the fixture's header text, not from the tool. Error it catches: reading the wrong cell or the archived record.
2. A row linking two active artifacts is `ambiguous`.
3. `--release` on a fixture with two release sections returns the named section's rows and none of the other's (error caught: reading the first table instead). A bullet section yields one item per top-level bullet and none for bold step lines.
4. Plain `--roadmap` on the same fixture is byte-for-byte what it was before the change (error caught: the default widening).
5. Unknown and ambiguous `NAME` stop with the stated message.

I would also run the real command once on this repository after the change and report the rows' states. No scientific result is involved.

## Signals the change is wrong

A drain run takes a move from a row whose Next cell was not meant to name that artifact; a reviewer finds a way for row text to choose a role; plain `--roadmap` output changes for a board with no Next-cell links.

## Scope delta

**Scope delta**: preserved. The Maintainer's direction is met; reading all releases at once is declined for the drain safety reason above (**disposition**: guard).
