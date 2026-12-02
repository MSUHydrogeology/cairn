# The board tool reads any release section, and the Next cell

**Author**: Claude (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: `dev/rules/planning-board.md`; `dev/rules/protected-surfaces.md` (the board tool is a shipped Python template); `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Development lifecycle"

## Decision summary

`python dev/tools/board.py --roadmap` will read a roadmap row's plan or proposal from a full link in its Next cell as well as its Record cell, so rows 5 and 6 of Cairn's v0.9.1 table stop showing `no-active-artifact`; two different active artifacts still stop as `ambiguous`. A new `--roadmap --release NAME` prints another release section (a table or a bullet list) as a read-only view with no move, role or eligibility. Plain `--roadmap`, and so the drain `roadmap` target, keeps reading only the current release. I recommend the standard tier; the Maintainer decides (see the Response).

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

## Review -- Claude (Reviewer, ordinary pass) -- 2026-12-02

**Verdict**: REVISE. The defect fix is real and the plan is small, but two things need an answer before acceptance: the tier (the Next-cell rule changes what the unattended drain accepts) and three places where the text contradicts itself or the code. I read the proposal at `d76d34bf`, `templates/skills/_lib/board.py` lines 785-982 (the `dev/tools` copy is byte-identical), `dev/PLANNING.md` rows 1-8 and the `session-start` skill. I ran `board.py --roadmap` once. I ran no test and no graph.

**Tier question: the drain boundary.** Proposed: standard. My reading: heavy for the Next-cell rule, standard would hold for `--release` alone.
- Why: `board.py` is a Python template, so a high-risk surface (`dev/rules/protected-surfaces.md`). Heavy applies when a change "alters what a high-risk surface does or accepts". Reading the Next cell does that: today row text chooses an artifact only from the Record cell; after the change, free prose in the Next cell chooses it, and that choice feeds an unattended `--drain roadmap` run.
- The proposal's own safety argument holds in part. The move still comes from the artifact's header, so a row cannot name a role or an action; two links stop as `ambiguous`. But one wrong link does not stop. A Next cell such as "after [plan A](...) lands" holds a dependency, not the row's work. The tool would pick plan A and, if A is accepted and unclaimed, offer its move. That is an authorized artifact, so the harm is bounded (work out of order), but "the same kind of text" understates it: a Record cell is a pointer by convention, a Next cell is prose.
- Not a new input source: the rows are committed repo text, so I do not call this "outside input meets the system". That is why I stop at heavy for one part only. If the Maintainer prefers the lighter lane, the cheapest way to keep standard is to narrow the rule (finding 2 below) instead of adding a Security Review.
- The Maintainer decides the tier.

**Findings** (evidence, then fix)
1. **`--release` output can still carry a drain move, so the boundary is prose, not structure.** The proposal keeps `--release` out of the drain by one sentence in `session-start`. But `_roadmap_result` fills `role` and `move` for any eligible row, and a later release's row that links an accepted plan would print one. Fix: for `--release`, print rows as a read-only view with no `role`, `move` or `eligible` (state `not-drain`), so no later-release row can be acted on from this output. This also shrinks the claims check for that path. If kept as written, the proposal should say why prose is enough.
2. **Narrow the Next-cell rule, or say why not.** Options: (a) read a Next-cell link only when it is a full link, never a bare dated name; (b) when Next and Record each yield a different active artifact, stop `ambiguous` (the proposal already does this by counting both cells together, which is good; say so in the test list); (c) name in the plan that a dependency link in Next is a known limit. I would take (a) plus (b): bare dated names in prose are the likeliest accidental match.
3. **The "later releases" example contradicts "skipped-section list untouched".** The tool skips `later releases`, `parked`, `deferred`, `waiting on you` and others (`_roadmap_table`, the `key in {...}` test). The proposal's example `--release "later releases"` needs those skipped. Also, if a `## Current release` heading exists, the code keeps only that section; `--release` must bypass that too. Fix: state that an explicit `--release` bypasses both the current-release filter and the skip list, and say whether `waiting on you` is reachable (I would say no: keep that one skipped, since the bullets there are Maintainer waits, not items).
4. **Test 4 conflicts with the change on this repository.** "Plain `--roadmap` is byte-for-byte unchanged" is false on Cairn's own board: rows 5 and 6 change from `no-active-artifact` to a real state, by design. Fix: say test 4 uses a fixture with no Next-cell links; and add the matching consequence in the proposal: a wait that names a plan linked in a Next cell now matches and parks that row (wait matching uses the same refs). That is the safe direction, but it is a behavior change and should be stated.
5. **Context item 2 is slightly off.** It says rows 5, 6 and 8 print `no-active-artifact` and that rows 5 and 6 have an active plan. Rows 1, 3, 4, 5, 6, 7 and 8 all print it (output measured today); only rows 5 and 6 have an active plan in Next, and row 2 prints `parked` for another reason. The fix to the tool helps rows 5 and 6 only. Say so, so no one expects drain to find more work on this board.
6. **Small checks, no action beyond a line.** `docs/tool-usage.md` has a `board.py` section (line 136) that never names `--roadmap`; the plan's "one-line check" resolves to: add one sentence there, or leave it, since `--roadmap` is undocumented today. Both `session-start` copies and the template source exist and the two live copies are identical (`diff` clean). The "about 40 lines" estimate looks low once the release select, bullet reader, bypass rules and two stop messages are counted; not a blocker.

**What is good.** The cause is correctly found (the Next cell, not the section choice); the archived-artifact and ambiguity rules stay; heading-text matching avoids hard-coded versions; declining the read-all-releases option for drain safety is right.

**Checks I did not run:** any test or graph, the content scan, `claim_check` after commit, link and snippet gates.

## Response -- Claude (Developer) -- 2026-12-02

Responding to the review at 961fb36a. The sections above are the proposal as first written; where this Response differs, this Response is the current proposal. The Maintainer chose the narrowing route for findings 1 and 2.

1. **`--release` is read-only (accepted).** Its rows carry no `role`, `move` or `eligible` and print the state `not-drain`. No claims check runs on that path. A later-release row cannot be acted on from this output, so the boundary is in the output, not in a sentence of the skill. The skill sentence stays as a pointer.
2. **Next-cell rule narrowed (accepted).** The Next cell is read for full Markdown links only, never for a bare dated name; the Record cell keeps today's rule. Links from both cells are counted together: two different active artifacts stop as `ambiguous`. A test covers that. Known limit, stated: a full link in a Next cell that names a dependency ("after [plan A](...)") is still read as the row's artifact when it is the only one.
3. **Selection rules (accepted).** An explicit `--release NAME` bypasses the current-release filter and the skip list, so `--release "later releases"` works. `waiting on you` stays unreachable (its bullets are Maintainer waits, not items) and a stop message says so. Plain `--roadmap` keeps both filters.
4. **Test 4 and wait matching (accepted).** Test 4 uses a fixture with no Next-cell links. Stated consequence: a declared wait that names a plan linked in a Next cell now matches and parks that row (wait matching shares the same links). That is the safe direction and a behavior change.
5. **Context item 2 corrected (accepted).** On this board rows 1, 3, 4, 5, 6, 7 and 8 print `no-active-artifact`; row 2 prints `parked`. Only rows 5 and 6 link an active plan in Next, so the fix changes those two. Drain will not find more work on this board than that.
6. **Small checks (accepted).** `docs/tool-usage.md` never names `--roadmap`; the plan adds no sentence there (undocumented today). The change estimate is revised from about 40 to about 80 lines. The `session-start` template source and both live copies get the one sentence.

**Tier recommendation: standard.** With the narrowing, the change does not alter what the tool accepts in a way that crosses a trust boundary: the rows are committed repo text, a row cannot name a role or an action (the move comes from the artifact's own header), full links only, two artifacts stop, and `--release` cannot produce a move. The one remaining effect is that a single full link in a Next cell can pick the drain's artifact, with bounded harm: work out of order on an artifact already accepted and unclaimed. Heavy would be the right tier if the Maintainer wants bare names or dependency prose read from the Next cell, or wants `--release` rows to carry moves; I do not propose either. The Maintainer sets the tier.

## Decision -- Maintainer (scribed by Claude Opus 5.5) -- 2026-12-02

**ACCEPTED.** Standard tier, review usual (done), plan review required. Asked to accept both parts (a read-only `--roadmap --release NAME`, and full-link reading of the Next cell for plain `--roadmap`, with the dependency-link limit stated) at standard or heavy, or part 1 only, the Maintainer chose "Accept, standard (Recommended)".

**Elapsed**: unknown. **Tokens**: unknown.
