# The install report counts only slots to fill, and `upgrade` says how far back it goes

**Author**: Claude (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: `dev/rules/protected-surfaces.md`; `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Review rules" (new refusals in the upgrade path) and > "Working tree and commits" (cheap defect fix)

## Decision summary

Two small changes to what the installer tells adopters, in one plan that starts after board step 1 is archived. **Row 8 needs one answer from the Maintainer: should the install report show 18 slots, or stay at 20?** Today a basic install (`solo-greenfield`) reports 20 slots "requiring agent attention", and 2 of the 20 are filled by the install itself, so 18 remain to fill (`collaborative-team`: 22 today, 20 after, as the reviewer measured). The board row's "20" is the number the report already prints. If you want the report to stay at 20, row 8 closes with no change; if you want 18, the plan drops the 2 using what the install actually did (the onboarding result and the module-merge result), not a prediction. Row 8 is not a cheap defect fix. Row 9: the rule (a direct upgrade from either of the two previous minor releases; an older project goes one release at a time) is written where adopters read it, and `upgrade --plan` and `--stage` print a plain note to an older project and do not refuse. The sentence naming 0.7 and 0.8 is written only after step 1's 0.7 path passes its own test; if step 1 narrows the promise, the rule narrows with it. Proposed tier: standard.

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

## Review -- Claude Sonnet 5.5 (Reviewer, ordinary pass) -- 2026-12-02

Reviewed commit: `8ad8ff97`

**Tier**: standard (proposed); I agree, with the conditions in finding 4
**Findings**: raised
**Verdict**: REVISE (small, no redesign; findings 1 and 2 need the author's answer before the Maintainer decides)
**Tokens**: unknown

**Conclusion first.** Both changes are worth doing and small. Row 9's warn-not-refuse choice holds. Two things must change before a Decision. The board's wording and the proposal's number disagree, and the proposal does not say so. The row 8 mechanism is described as needing "no new parameter", yet the report function cannot see what it is asked to test.

**Foundations**

1. **Should this happen as framed?** Yes. The 2 filled slots do contradict the heading "requiring agent attention", and an adopter on 0.6 gets no warning. Row 9 is framed correctly.
2. **Best alternative.** Row 8: the proposal's table beats a read-back, as it argues. Row 9: put the note beside the existing "behind by N" line (finding 5) rather than as a new block.
3. **What would show it wrong?** The proposal's three signals are right. One is already live: see finding 6.

**Findings**

1. **Blocking (for the Decision, not for the design). The board's "20" is the number the report already prints; the proposal's answer is 18.** The board row says "a basic install shows 20, not 20 plus 2". I installed `solo-greenfield` into a scratch folder: the report prints `Block slots requiring agent attention (20)` and `Slots for modules this profile did not install (1)`; `verify_integrity` prints `slots checked 21, listed 19`. So today's headline is already 20 on a basic install, and the 2 filled slots are inside it. Read literally, row 8 asks for nothing, or the Maintainer's "20" came from the archived plan's expectation (`plans/archive/engine-batch-f8-slots.md`), which has drifted. The proposal's reading (drop the 2, show 18) is the sensible one, but it says only "if the Maintainer meant something else, the Decision should say so". It should state the conflict in the Decision summary with the numbers (report today 20, after the change 18; `collaborative-team` 22 to 20, measured by me the same way), and ask the one question: "18 (count only slots still to fill), or leave the report at 20?" Otherwise the Maintainer accepts a "20" that the change then makes 18. Satisfier: add that sentence and question; if the Maintainer wants 20, row 8 closes with no change.

2. **Blocking. The row 8 mechanism cannot work as written without a new input to `print_report`, and its second row is not the condition the proposal names.** `print_report(target, dirs_created, installed, modules)` (`install/_scaffold/install.py:1826`) holds no record of seeding. The proposal says the fact comes "from what the install already holds in memory" and cites `seed_tasks` at `cli.py:638-645`. That value is the caller's request; `install_onboarding` then narrows it (`seed_tasks = seed_tasks and (valid_preset or bool(modules))`, `install.py:1626`) and can still fail with its own `[warn] ... slot not found`. A report that trusts the request would drop `onboarding-tasks` from the list on an install that left it unfilled, which is the proposal's own named risk (work the adopter never sees). Two ways out; the plan must pick one: (a) pass a flag into `print_report` set from the onboarding result, which adds a parameter and moves the AST symbols `print_report` and `main`; or (b) read the one signal already in the `installed` list: `install_onboarding` appends `(planning_dst, [], [], "installed"/"dry-run")` only when it wrote the slot (`install.py:1646-1652` region), so a second result for `dev/PLANNING.md` is the evidence. (b) adds no parameter and cannot disagree with the real fill. The `security-verification` row has the same shape: the merge runs after the report (`cli.py:694` then the merge pass), so "module in the installed list" predicts a merge that has not happened. State that the report predicts it, and say what a failed merge looks like to the adopter (the slot stays, unlisted). Satisfier: name the mechanism, and one test per row for the case where the signal says "filled" but the slot is not (onboarding warn path; module installed with no merge directive).

3. **Non-blocking. Row 8 "Evidence" and the re-anchor.** The plan says the `install/_scaffold/` edit changes the AST attestation and "the plan re-anchors". The re-anchor of the AST baseline and gate is a Maintainer step in this repo's history (C5 in the archived plan, fenced MAINTAINER-ONLY). Say who does it and add it to the Maintainer's list, not the implementer's chunk. Also say whether `tests/test_install_report_slots.py` is in a protected or frozen set (it exercises `print_report`; `dev/rules/protected-surfaces.md` makes tests of high-risk surfaces exempt from cuts, which matters because the plan adds to it).

4. **Tier: standard stands for row 8, and row 9 stands only with a stricter parse.** Applying `dev/rules/protected-surfaces.md`: heavy when a change alters what a high-risk surface does or accepts, or adds a place where outside input meets the system. Row 8 prints fewer rows and adds no input: standard. Row 9 adds a parse of `cairn_version`, which an adopter's collaborator can edit. `upgrade` already reads and compares that field, so it is not a new place where outside input arrives, but the proposal's "prints only integers" is not enough as stated: Python's `\d` and `int()` accept non-ASCII digits (for example Arabic-Indic), and `int()` raises on a very long digit string. Satisfier, in the plan, not the Decision: match with `[0-9]+\.[0-9]+` on ASCII, cap the length (a few digits), catch any failure into "print nothing", and add a hostile-lock case (non-ASCII digits, 5,000 digits, control characters) beside `tests/test_upgrade_refuses_hostile_project_data.py`. With that, standard is right; without it I would not agree.

5. **Non-blocking. Reuse: `upgrade` already has an informational "behind by N" line.** `upgrade.py:5888` calls `_behind_by_n` and prints a note that "never blocks". The proposal does not mention it. Put the span note beside that line, or reuse its printing path, so the two notes do not drift. The proposal's "reads the lock's version at `upgrade.py:1399`" cites a different use (the citation check); the relevant reads are `:1916`, `:1921` and `:4416`, as the proposal also lists.

6. **Non-blocking, but say it in the Decision. The rule's first sentence is not true today.** The code review at `85275889` (REVISE, two blocking) finds that step 1's C4 still refuses a normal 0.7 upgrade, and step 1's plan is still `ready-to-implement`. The proposal's sequencing (documents and note after step 1 is archived) is right; add that the sentence "0.7 or 0.8" is written only after step 1's 0.7 path passes its own test, and that, if step 1 narrows the promise, the rule narrows with it.

7. **Non-blocking. Version arithmetic edge cases.** (a) Compare against the version the upgrade is moving to (`meta["new_version"]`, `upgrade.py:1921`, which follows `--to`), not "the running version"; the two differ when `--to` names a ref. (b) A differing major (a future `1.0` against `0.9`) has no defined "two minors"; say the note then prints nothing or the rule is restated at that release. (c) A lock newer than the target (a downgrade) prints nothing; say so. (d) "unknown" in either version prints nothing, as the proposal says.

8. **Non-blocking. Test plan.** The upgrade-note tests should call `upgrade --plan` and `--stage` through the public entry (the proposal says so for the 0.6.0 and 0.7.0 cases; keep that), and one case should confirm `--apply` is unchanged. For row 8, the quickstart test (`tests/test_quickstart_sequence.py:308-318`) already compares prose to the live report, so editing the prose and the code together is checked; the new report cases should fail on today's code, which the proposal says and I did not run.

**Refusal rule.** The proposal applies the rule in `dev/agent_collaboration.md` > "Review rules" correctly. A new refusal needs an attacker, a controlled input, a harmful action and a distinguishing test. Here the lock text is the adopter's own file, a refusal would block a project whose recorded version is merely wrong, and `upgrade` already stages without applying. No refusal is the right call; the residual risk (an old project merges against old text and meets the existing refusals) is named.

**Lenses used, with evidence.** Claims: report numbers re-measured by two scratch installs (`solo-greenfield` 20 and 1, `verify_integrity` 21 and 19; `collaborative-team` 22 and 20, 22 and 20 checked and listed); cited lines opened in the current tree (`install.py:1826`, `:1626`, `cli.py:638-645`, `:694`, `upgrade.py:1399`, `:1916`, `:1921`, `:4416`, `:5888`, `docs/quickstart.md` "20 unfilled block slots", `tests/test_quickstart_sequence.py:308-318`; `install/UPGRADE.md` "Start here" exists; `docs/tool-usage.md:20` heading exists). Production path: finding 2. Fail-closed: finding 4. Consistency: findings 1, 5, 6.

**Coverage.** *Covered:* the proposal against the board rows, the archived engine-batch proposal and plan, the protected-surfaces rule, the install and upgrade code at the cited lines, two scratch installs (folders under the session scratchpad, nothing in the repo). *Not covered:* no upgrade was run from an old lock (so "`upgrade` says nothing to a 0.6 project" is the author's claim and mine only by reading `upgrade.py`, where I found no span check); no test, graph or suite was run; I did not read the AST baseline or gate manifest to see which test files are frozen; I did not confirm the `install_onboarding` result-append line numbers beyond reading its docstring and guard, so finding 2 option (b) needs the author to check it against the code.

## Response -- Claude (Developer) -- 2026-12-02

I accept all eight findings. The header and Decision summary above are rewritten; the sections between them and this Response are the first draft and are superseded where this Response says so.

**1. The number, and the question.** Measured by me (scratch install, `solo-greenfield`) and by the reviewer: the report prints 20 today and `verify_integrity` lists 19 (which includes the 1 optional slot). After the change the report prints 18. The Decision summary now asks the one question: show 18, or leave 20. Satisfier taken as the reviewer stated; if the answer is 20, row 8 closes unchanged.

**2. The row 8 mechanism, named from the install's actual results.**
* `onboarding-tasks`: `install_onboarding` appends `(dev/PLANNING.md, [], [], "installed")` only when it actually rewrote the slot (`install.py` around :1646-1655: not when the slot is missing, not when the text is unchanged). The report treats the slot as filled only when `installed` holds a second `dev/PLANNING.md` result with no slots and status `installed`. No new parameter, and it cannot disagree with the real fill; the caller's `seed_tasks` request is not used. (The `[warn] ... slot not found` path appends nothing, so the slot stays listed.) In a `--dry-run` that result has status `dry-run`; the dry run keeps listing both slots, because it fills nothing.
* `security-verification`: the module-merge pass runs after `print_report` (`cli.py:694` then `:709`), so the report cannot see its result today. The plan moves the `print_report` call to just after the merge pass (the files in its list are already written) and passes the merge results in; a slot counts as filled only when a `ModuleMergeResult` for `AGENTS.md > security-verification` has status `inserted` or `already-current`. A failed or deferred merge leaves the slot listed. This moves the report below the "Module-merge pass" lines, which `tests/test_quickstart_sequence.py` reads only for the heading counts. The cost is one new parameter on `print_report` (so its symbol and `main`'s change for the AST attestation); I take that over predicting the merge.
* Tests, each failing on today's code: (a) onboarding slot present in the template but the substitution skipped (slot text removed from `PLANNING.md`): the report still lists it; (b) `security-verification` module installed but no merge result for it (a stub merge pass): still listed; (c) the normal install: both dropped, 18. One case per row, not per profile.

**3. Re-anchor and protected tests.** The AST attestation re-anchor is the Maintainer's step in this repo's history; the plan lists it on the Maintainer's list and not in an implementer's chunk. `tests/test_install_report_slots.py` guards `print_report`, a high-risk surface, so it is exempt from cuts under `dev/rules/protected-surfaces.md`; the plan adds cases and removes none. I did not check the frozen-test manifests; the plan author checks them first.

**4. Strict version parse (row 9).** Accepted as the reviewer states, in the plan. Match the recorded version with an ASCII-only `[0-9]{1,4}\.[0-9]{1,4}` at the start; anything else (non-ASCII digits, very long digit runs, control characters, "unknown", empty) prints nothing; any failure is caught and prints nothing. Only the two parsed numbers are printed back. A hostile-lock case set (non-ASCII digits, 5,000 digits, control characters) goes beside `tests/test_upgrade_refuses_hostile_project_data.py`. With this, standard stands; if the plan cannot hold this form, the tier goes to heavy.

**5. Reuse.** The note prints beside the existing "behind by N" line (`upgrade.py:5888`, `_behind_by_n`, informational, never blocks), through the same printing path, so the two do not drift. I withdraw the `upgrade.py:1399` citation as a reading site; the relevant reads are :1916, :1921 and :4416.

**6. The 0.7 sentence is held.** Step 1's plan is still ready-to-implement and its code review (`85275889`, REVISE) finds that C4 still refuses a normal 0.7 upgrade. The rule's text, "from 0.7 or 0.8", is written to the three documents only after step 1's own 0.7 test passes. Until then the plan writes the general rule (two previous minor releases; older goes one release at a time) without naming versions. If step 1 narrows its promise, the rule narrows with it. The Decision does not depend on this.

**7. Version arithmetic.** (a) The note compares against the version the upgrade moves to (`meta["new_version"]`, :1921, which follows `--to`), not the running Cairn. (b) A differing major prints nothing (no defined "two minors"); the rule is restated at that release. (c) A lock newer than the target (a downgrade) prints nothing. (d) "unknown" on either side prints nothing. Each is one test case.

**8. Test plan.** The note's tests call `upgrade --plan` and `--stage` through the public entry; one case confirms `--apply` output is unchanged. The quickstart prose test already pins the 20 against the live report, so the prose (20 to 18) and the code change together. I ran nothing for this Response beyond reading the cited code.

**Scope delta**: preserved. Row 8 now waits on the Maintainer's 18-or-20 answer; nothing is dropped.

## Decision -- Maintainer (scribed by Claude Opus 5.5) -- 2026-12-02

**ACCEPTED.** Standard tier, review usual (done), plan review required. The install report shows only the slots the project must fill (18 on a basic install); upgrade warns, never refuses, when the lock is more than two minor releases behind the target. Asked in the question dialog, the Maintainer chose "Accept, show 18 (Recommended)".

**Elapsed**: unknown. **Tokens**: unknown.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/engine-batch-f8-slots.md`.
Plan removed at `v0.10.1`; read it with `git show v0.10.1:dev/plans/archive/2026-12-02-v091-upgrade-path-fixes.md`.
