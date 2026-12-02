# The install report counts only slots to fill, and `upgrade` says how far back it goes

**Author**: Claude (Developer)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: `dev/rules/protected-surfaces.md`; `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Review rules" (new refusals in the upgrade path) and > "Working tree and commits" (cheap defect fix)

## Decision summary

Two small changes to what the installer tells adopters, in one plan that starts after board step 1 is archived. (8) The install report stops counting the two slots the install fills itself, so a basic install reports 18 slots to fill, not 20. (9) Cairn states one rule where adopters read it: an upgrade goes directly from either of the two previous minor releases, and an older project upgrades one release at a time. `upgrade --plan` and `--stage` print a plain note to an older project, and do not refuse. Row 8 is not a cheap defect fix. Proposed tier: standard (reasons in the Proposal).

## Context

**Row 8.** I installed `solo-greenfield` into a scratch folder on the current branch. The report prints `Block slots requiring agent attention (20)` and, separately, `Slots for modules this profile did not install (1)`. Two of the 20 are filled by the install itself: `onboarding-tasks` in `dev/PLANNING.md` (seeded with day-one tasks) and `security-verification` in `AGENTS.md` (filled by the module merge). `install/verify_integrity.py` on the same folder reports `slots checked 21, listed 19`: the 21 are the report's 20 plus the 1; the 2 filled slots are the ones it does not list. So the number to fill is 18, plus the 1 that is optional. `docs/quickstart.md:324` says "20 unfilled block slots", and `tests/test_quickstart_sequence.py:308-318` fails if that number differs from the report's.

The board row says "20, not 20 plus 2". I read that as "the report should not count the 2 the install fills". If the Maintainer meant something else, the Decision should say so.

History: the archived engine-batch proposal (`proposals/archive/2026-10-26-claude-engine-batch-f8-slots.md`) offered this fix as Q2, and the Maintainer answered "Accept, leave 2 slots counted (Recommended)". Its plan records the second form as deferred, because it moved output a test pins (`plans/archive/engine-batch-f8-slots.md`, Scope delta). The Maintainer moved it back onto the board on 2026-12-02.

**Row 9.** Step 1's plan (`plans/2026-12-02-v091-upgrade-path-fixes.md`, now in code review) makes a 0.7 install upgrade to 0.9.1 and an 0.8 install work, and its C6 wrote the migration notes into `install/UPGRADE.md`. Nothing states how far back Cairn promises to go. `upgrade` reads the lock's `cairn_version` (`install/_scaffold/upgrade.py:1399`, `:1916`) and compares it with the running version only in the final lock update (`:4416`); it says nothing to a 0.6 project. I did not run an upgrade from an old project.

## Proposal

**8. Fix the count.** In `print_report` (`install/_scaffold/install.py`, about :1912-1990), do not list a slot the install fills in the same run. Two rows in a small table, from what the install already holds in memory, with no read of the installed files: `onboarding-tasks` is filled when the onboarding step seeded `dev/PLANNING.md` (`seed_tasks` in `cli.py:638-645`); `security-verification` is filled when that module is in the installed list. A `--dry-run` is counted as if the real run happened, since the report tells the adopter what to expect. Update the quickstart prose (20 to 18) and the one test that pins it, and extend `tests/test_install_report_slots.py` with one case per row (filled, and not filled when the module is absent). No new option or public name; output only. Remaining risk: a slot dropped by mistake is work the adopter never sees listed; the test case and `verify_integrity`'s own list (19, which includes the optional one) are the cross-check.

**Is row 8 a cheap defect fix?** No, on three grounds from the rule in `dev/agent_collaboration.md` ("Working tree and commits"). It edits `install/_scaffold/`, a high-risk surface, and the rule excludes those. It adds a table, which the rule's "no other function" limit does not permit. And the Maintainer already weighed this exact fix and chose to leave the 2 counted, so it is a changed Decision, not a restored promise. The existing promise it touches is the heading "requiring agent attention", which the 2 slots break; that is why the fix is small. It still needs a proposal and review.

**9. State the span and warn.**

1. The rule, in one sentence: Cairn upgrades directly from the previous two minor releases (for 0.9.x, from 0.7 or 0.8, and from any 0.9.x). An older project upgrades one release at a time: first to a release within two minors of it, then onward. Written in `install/UPGRADE.md` ("Start here"), `docs/tool-usage.md` > "Upgrading an existing install", and `docs/getting-started.md:96`'s pointer. No `docs/methodology/` change.
2. `upgrade --plan` and `--stage` print, when the lock's recorded version is more than two minors older than the running Cairn: the recorded and running versions, "this is beyond the direct span; upgrade one release at a time", and a pointer to the `UPGRADE.md` section. The note adds no stop. The parse reads only digits from the lock's version (`major.minor`); a version that does not parse prints nothing, so no lock text reaches the terminal (the encoding rule in `lockfile.py`'s printer applies). The span is computed from the running version, so it needs no edit at each release.

**Warn or refuse?** Warn. Applying the rule for new refusals (`dev/agent_collaboration.md` > "Review rules"): the attacker would be someone who edits the lock's `cairn_version`. That field is the adopter's own file, and a hand-edited value can only change what a note says. The harmful action a refusal would prevent is a merge against old text, and `upgrade` already stages every change for review and applies nothing alone. Such a merge also hits the existing refusals (the ancestry check, the retired-module mapping) where it truly cannot proceed. A refusal would also block a project whose recorded version is wrong or missing, which has no threat behind it. So no new refusal is proposed, and the attacker analysis the rule asks for is the one just given: no attacker, no new harm. If the Maintainer wants a refusal, I would need their threat and a distinguishing test first.

**Ordering.** Step 1's plan is in code review and edits `upgrade.py` and `UPGRADE.md`. Riding it would reopen that review and widen its Security Review. So the implementing plan for row 9 starts after step 1 is archived, and row 8's chunk (a different file) can go first or in parallel. One plan, two chunks, about 40 changed lines plus tests and prose.

**Tier: standard.** Row 8 changes output only. Row 9 adds a read of one lock string that `upgrade` already parses, prints only integers, and adds no refusal. Neither alters what a high-risk surface accepts nor adds a new place where outside input meets the system. I am not certain the lock-version parse is "no new input", and if the reviewer finds otherwise the tier becomes heavy, with the Security Review at the plan stage.

## Rationale

An adopter reads "20 slots" as 20 jobs and finds 2 already done; a count that matches the work is what the report is for. An adopter on 0.6 deserves to learn before the staged merge, not after, that Cairn has not promised that jump.

## Alternatives considered

* Leave row 8 as decided in October: costs two lines of confusion per install; the Maintainer reopened it.
* Print the report after the module merge and read the files back (the October option c, second form): moves pinned output and adds a read; the table is smaller.
* Refuse an out-of-span upgrade: no threat, blocks projects with a wrong recorded version.
* Put row 9 in step 1's plan: reopens a plan already in code review.
* Doc only, no `upgrade` note: the adopter who runs the tool never opens the page.

## Documentation / doctrine surface

`install/UPGRADE.md`, `docs/tool-usage.md`, `docs/getting-started.md` (descriptive layer), `docs/quickstart.md` (the count), `CHANGELOG.md`. Doctrine and `AGENTS.md` unchanged. Routing per `dev/DOCUMENTATION_PLAN.md`.

## Evidence / verification plan

Measured: the scratch install above (report 20 and 1; `verify_integrity` 21 checked, 19 listed), run once, on Python 3.12. Not run: any upgrade, the graph, the suite. The plan's checks: the report test file and the quickstart test (two files); a new `tests/test_upgrade.py` case with a lock at 0.6.0 and one at 0.7.0 (note printed, then not printed) and an unparsable version (nothing printed). Each check fails on the current code. No scientific result is touched. The edit to `install/_scaffold/` changes the AST attestation, which the plan re-anchors.

## Signals the change is wrong

* An adopter fills 18 slots and `verify_integrity` still lists one the report omitted.
* The span note fires on a project that upgraded without trouble, or stays silent on one that broke.
* Step 1's work shows 0.7 does not upgrade directly, which would make "0.7 or 0.8" untrue.

## Scope delta

**Scope delta**: preserved. Row 8 is delivered as the board states it (count only slots to fill). Row 9 is delivered as stated (rule written, `upgrade` tells an older project); the one choice made is warn, not refuse.
