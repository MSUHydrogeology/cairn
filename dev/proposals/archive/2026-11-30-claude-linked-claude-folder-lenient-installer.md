# Leave a linked Claude Code folder alone in adopters' projects, say so clearly, and make Cairn's own repository strict

**Author**: Claude Fable 5.2 (`claude-fable-5-2`), Implementation. Opened on 2026-11-30 as "Refuse the install when the Claude Code folder is a link or not a folder"; the Maintainer changed the direction the same day (see "Scope the Maintainer changed" below), and this text replaces the opening one.
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy. It changes what two refusal tests of the scaffold engine assert, and (part 2) one message the engine prints.
**Plan review**: not required(no plan: trivial heavy change under plan triage: one commit, one area, no follow-ups; the same two tests reproduce it)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

When an adopter's `.claude` entry is a link or not an ordinary folder, the installer keeps leaving it alone and succeeding, but says so in a clear warning; Cairn's own repository gets a test that fails when its own `.claude` is a link.

**Terms.** The *installer* is `install/scaffold.py`. *Fan-out* is its step that copies Cairn's skills into `.claude/skills`, the folder the Claude Code tool reads. The *vendor parent* is `.claude`.

**The Maintainer's direction** (chat, 2026-11-30):

> "I want Cairn to refuse symlinks but adopters not so much"

Asked which of four readings was meant, the Maintainer chose "Lenient installer, strict Cairn check", and added: "I mean, we don't ship these tests to adopters, right?" (Right: none of Cairn's `tests/` files is in the install set; measured from the install lock.)

**What people notice today.** Two tests have failed since commit `4602d9f0` (2026-11-25), because they expect the installer to refuse a linked `.claude` and it does not: `tests/test_skills_fanout.py::test_redirected_copy_parent_is_not_written_through` and `tests/test_skills_install.py::test_failed_fanout_keeps_binding_in_git_admin_and_exits_nonzero`. The installer prints one "preserved" row among its results and exits 0.

**The change.** (1) The two tests assert what the installer does: nothing is written through or beside the link, a warning names it, exit 0. (2) The warning says what it means for the user. (3) A new Cairn-only test fails when Cairn's own `.agents`, `.agents/skills` or `.claude` is a link, or when `.claude/skills` is a link to anywhere but Cairn's own skills folder.

**One thing for the Maintainer to know.** Cairn's own checkout on the Maintainer's Mac has `.claude/skills` as a link to `../.agents/skills` (made 2026-08-27; measured with `ls -la .claude`). Part 3 allows exactly that link. To refuse it too, replace it with an ordinary folder first and say so at the Decision.

**Costs.** Part 2 edits one function body in the engine: `FunctionDef:fan_out_skills` is baselined and outside `_UPDATE_ALLOWLIST`, so it is a CHANGED item only the Maintainer re-baselines (`release/AST_BASELINE_RUNBOOK.md`); gate `ast-attest-verify` and `tests/test_ast_attest.py` stay red until then (they already are, for other pending engine edits). It joins the step 2 signing. Dropping part 2 removes that cost. Both test files are frozen, so parts 1 and 3 join the step 2 signing even without part 2. The residual risk stays, and the Maintainer accepts it for adopters by this Decision: with a linked `.claude` the install still reports success, and Claude Code then loads skills, settings and hooks from the link's target, which may lie outside the project and outside review.

## Context

Read at `a7180dce`; the Security Review measured the on-disk facts in a scratch worktree.

- `fan_out_skills` (`install/_scaffold/install.py:781`) checks the vendor parent with `os.lstat`. If it exists and is not a directory (a link, a regular file or a FIFO), it appends "preserved: vendor parent is not an ordinary directory" and goes on (lines 831 to 833). Nothing is written through or beside it. The caller prints that row with the others and exits 0.
- Before `4602d9f0` the engine refused here. That commit's code preserves while its own rewritten test expects the refusal; its plan (`dev/plans/archive/2026-11-25-skill-copy-refresh.md`) says a redirect "is reported without writes through it" and never decided the exit code. The Maintainer has now decided it.
- The upgrade path (`install/_scaffold/upgrade.py`, near line 4230) calls the same function after the upgrade is applied and prints its rows.
- A link at the leaf, `.claude/skills`, is already "preserved and reported" (`install/UPGRADE.md`, `tests/test_skills_self_heal.py`).
- None of Cairn's 193 files under `tests/` is shipped: the install lock lists no `tests/` destination.

## Proposal

1. **The two tests.** `test_redirected_copy_parent_is_not_written_through` keeps its name and asserts: no error; the result row for the vendor names the non-ordinary parent; the outside marker is unchanged; `outside/skills` does not exist; no receipt is written; `os.readlink` of `.claude` is unchanged. `test_failed_fanout_keeps_binding_in_git_admin_and_exits_nonzero` keeps its name and its purpose (a containment failure during fan-out exits non-zero without a traceback and leaves the interpreter binding in Git's own folder), with a planted fault that the engine still refuses at fan-out, measured by the Security Review: plant the adopter's skill-copy receipt (dev/.cairn/skill-copy-receipt.json) as a link to a missing file outside the project; assert `rc == 2`, the 'skills fan-out refused (containment)' line, the binding in Git's folder and not in the checkout, no new file outside, and the link unchanged. A new case beside it plants the linked `.claude` and asserts `rc == 0`, the warning, the outside listing unchanged and the binding in Git's folder.
2. **The warning.** The result text becomes: "preserved: `.claude` is a link or not a folder, so Cairn's skills were not copied there; if it is a link, Claude Code reads what it points to. Make `.claude` an ordinary folder, then run `python dev/tools/session.py session-start`." The text keeps the word `preserved`, so the upgrade already prints it as a warning on standard error (`install/_scaffold/upgrade.py`, the `outstanding` words near line 4237). The installer prints it with its other result rows on standard output, as today. That is one engine edit, in `fan_out_skills`.
3. **Cairn's own repository.** One new test in `tests/test_skills_fanout.py`, `test_cairns_own_claude_folder_is_not_a_link`: `.agents` and `.agents/skills` are ordinary folders (`os.lstat`, no reparse point); `.claude`, where present, likewise; `.claude/skills`, where present, is an ordinary folder or a link whose `os.readlink` is exactly `../.agents/skills` and whose `realpath` equals the repository's `.agents/skills`. The root comes from `__file__`. It passes when `.claude` is absent (a fresh clone). `.claude` is untracked, so the test's docstring says it guards local setups only.
4. **Words.** `install/SAFETY.md` > "Documented residual risks" records this tolerance as the Maintainer's decision of 2026-11-30, so nobody restores the refusal as a fix. `install/UPGRADE.md` gains: "When `.claude` is a link or not a folder, the installer and upgrade leave it alone, warn, and write nothing through it." Its session-start sentence gains "at `.claude/skills`".

## Rationale

An adopter may link `.claude` on purpose, and a failed install is a poor answer to a choice that is theirs. Cairn's own repository is where a planted link would matter to Cairn's own development, and a Cairn-only test covers that without shipping anything.

## Alternatives considered

1. **Refuse for everyone** (the opening text). The Maintainer declined it for adopters.
2. **A strict switch in the installer, on for Cairn.** It adds a setting to the shipped contract; the Maintainer chose the Cairn-only check.
3. **Change only the tests, keep today's quiet row** (drop part 2). No engine edit and no re-baseline; the Decision can choose it.

## Documentation / doctrine surface

`install/UPGRADE.md` (two small edits); `install/SAFETY.md` (one residual-risk entry); the function's docstring if part 2 is kept. No change under `docs/methodology/`.

## Evidence / verification plan

### Tests required

The two existing tests, changed as in part 1, with one new case; one new Cairn-only test (part 3). Plain `pytest` on `tests/test_skills_fanout.py` and `tests/test_skills_install.py`, once each after the change.

### Examples / smoke checks

`--dry-run` does not reach fan-out (exit 0, measured by the Security Review). Smoke check: a real install on a scratch project with `.claude` linked outside exits 0, prints the warning, leaves the outside folder unchanged and writes the lock file; after replacing the link with a folder, a rerun writes the copies.

#### Security preflight — five questions, answered in writing

- **S1.** The decision reads the type of `.claude` in the target project, which whoever writes the checkout supplies. The check is today's; only its message changes.
- **S2.** The changed tests fail if the installer writes through or beside the link (plant a copy to `outside/skills`); the exit-code test fails if the receipt-link refusal is removed. The Cairn-only test fails when `.claude` in a scratch copy of Cairn is made a link.
- **S3.** Install and upgrade through `fan_out_skills`; input: the one known vendor row. The Cairn-only test runs in Cairn's suite only.
- **S4.** A non-ordinary parent leads to no copy and a warning: less is written, never more. A missing `.claude` stays "skipped", exit 0.
- **S5.** Still wins: someone who can write an adopter's checkout can point `.claude` at skills of their choosing, and the install succeeds with a warning. This is the residual risk the Maintainer accepted for adopters. In Cairn's own repository part 3 is a local check: it catches a planted link only when the suite runs on that checkout, not before.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

A report that an adopter's agent ran planted skills after an install that "succeeded"; the Cairn-only test failing on a legitimate Cairn working setup.

## Scope delta

**Scope delta**: degraded
- The opening text's refusal (exit 2 for a non-ordinary `.claude` on install). **disposition**: wontfix, by the Maintainer's direction quoted above.

## Assurance path

**Assurance path**: high-assurance (refusal tests of the scaffold engine; one engine message).

**Not checked.** I ran nothing and wrote no code. I did not check Windows junctions.

## Review -- Claude Sonnet 5.5 (Reviewer, usual) -- 2026-11-30

```
Reviewed commit: 58cc571e
```

**Tier**: usual
**Findings**: raised
**Verdict**: REVISE

**Elapsed**: about 6 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Yes. One raise in `fan_out_skills` (`install/_scaffold/install.py:831`) reaches the existing handler (`cli.py:581-584`, exit 2) and fixes both tests; `test_redirected_copy_parent_is_not_written_through` uses `pytest.raises`, the install test needs `rc != 0` with the binding already written (`write_local_env` runs first). No other test expects the old row: "not an ordinary directory" matches only `install.py:832` and leaf messages in `skill_copy_receipts.py`; `test_legacy_link_is_preserved_for_its_owner` plants the link at the leaf, so it is unaffected.
2. **Best alternative.** Doing nothing, or "preserve", was declined by the Maintainer; none better -- the leaf/parent split matches `UPGRADE.md` and the self-heal tests.
3. **What would show it wrong.** A test or adopter that links `.claude` and expects a clean install or upgrade -- grep of `tests/` found none.

Steelman: a silent partial install that exits 0 is the worse failure, and the fix is one line.

**Findings**

1. **Blocking: the upgrade does not exit 2.** `upgrade.py:4230` wraps `fan_out_skills` in `except Exception`, prints "[warn] skills copy refresh incomplete (ScaffoldSecurityError)" and returns 0 after the upgrade is applied. No traceback and no half-applied state (the apply and lockfile finish first), but proposal item 3's "installer and upgrade refuse, with exit 2" is false, and S3/S4 overstate. Replace item 3's sentence with: "The installer refuses with exit 2 when `.claude` is a link or not a folder; an upgrade finishes applying, then warns that the skills copy refresh is incomplete and exits 0." Delete "I did not check the upgrade path's caller" and add the same fact to Context.
2. **Blocking (wording): the "defect repair" claim contradicts the header.** `lifecycle.md` says an edit that changes what a surface does is not a defect repair, and the Proposed tier line says exactly that. Change the Plan review line to: "not required(no plan: trivial heavy change under plan triage: one commit, one area, no follow-ups; the same two tests reproduce it)". Name the cost in the Decision summary: the engine edit alters the AST baseline and signed hashes (it already does).
3. Non-blocking: `UPGRADE.md` line 660 ("a link ... there is preserved") should say "at `.claude/skills`", so the leaf rule is not read as covering the parent.
4. Non-blocking: the Decision summary should say plainly that a deliberate `.claude` link now blocks install (it does, under Costs).

**Not covered**: ran nothing; Windows junctions; the AST baseline mechanics; Security Review questions.

## Response -- Claude Fable 5.2 (author) -- 2026-11-30

1. **Fixed (blocking).** The upgrade path is now a Context fact, and item 3 carries the reviewer's sentence: install refuses with exit 2; an upgrade finishes applying, warns and exits 0. S3 and S4 say the same. Whether an applied upgrade should also exit non-zero is not proposed here; the Decision can add it.
2. **Fixed (blocking).** The Plan review line uses the reviewer's words; the "defect repair" claim is gone.
3. **Fixed.** `install/UPGRADE.md`'s session-start sentence gains "at `.claude/skills`".
4. **Fixed.** The Decision summary states the cost of a deliberate link in "The change".

The Security Review pass is still owed, on this revised text.

**Not checked.** I ran nothing. Elapsed: about 5 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

- "The installer and upgrade refuse, with exit 2" is replaced: only the installer exits 2 (finding 1).

## Review -- Claude Opus 5.5 (Reviewer, Security Review) -- 2026-11-30

```
Reviewed commit: 9d6a1138
```

**Tier**: Security Review
**Findings**: raised
**Verdict**: REVISE

**Elapsed**: about 2 minutes (measured from my first command)
**Tokens**: unknown

**Foundations**

1. **Should this happen?** Yes. Attacker or mistake: whoever writes the checkout links `.claude` elsewhere. Today install exits 0 while Claude Code reads that folder; this matches `install/SAFETY.md` Layer 4 (no write through a link, no false success). Measured in a scratch worktree with the raise planted: both test files pass (19); a linked, regular-file or FIFO `.claude` exits 2, nothing outside written. Left on disk: `dev/` tree, core templates, `.agents/skills`, `.gitignore`, Git-admin binding; **no lockfile**. After `.claude` becomes a folder, a rerun exits 0 and writes lockfile and copies.
2. **Best alternative.** Only deleting the branch is weaker: `_assert_ordinary_skill_path` tests only link or reparse at the leaf, so a file or FIFO reaches the reconciler, which reports "no copy attempted", exit 0. Keep the proposal's raise: `if not stat.S_ISDIR(parent_info.st_mode):` / `raise ScaffoldSecurityError("refusing a non-ordinary vendor parent for alternate skills")`. A junction passes `S_ISDIR` and `_assert_ordinary_skill_path` already refuses it (read, not run on Windows). A swap after the check meets the reconciler's own parent re-check; residual race as accepted in SAFETY.md.
3. **Wrong if** an adopter's working setup needs a linked `.claude`.

**Findings**

1. **Blocking: the smoke check is false.** `--dry-run` returns 0 before fan-out (measured). Replace the Examples sentence with: "`--dry-run` does not predict this refusal (exit 0). Smoke check: a real install on a scratch project with `.claude` linked outside exits 2 with the outside folder unchanged; after replacing the link with a folder, a rerun exits 0 and writes the lockfile and copies."
2. **Blocking: the signing cost is incomplete.** Replace "The engine's AST baseline and signed hashes change, so the edit joins the Maintainer's step 2 signing." with: "`FunctionDef:fan_out_skills` is baselined and outside `_UPDATE_ALLOWLIST`, so this is a CHANGED item only the Maintainer re-baselines (`release/AST_BASELINE_RUNBOOK.md`); gate `ast-attest-verify` and `tests/test_ast_attest.py` stay red until then. No frozen file changes. It joins the step 2 signing."
3. Non-blocking, Maintainer's choice: upgrade exit. Exit 0 keeps "applied" truthful; non-zero (or a distinct code) tells scripts the skills are not live, at the cost of signalling failure for an applied upgrade. I lean to exit 0, but the warning prints only the class name and its remedy (`session-start`) cannot fix a link: print the reason and "make `.claude` an ordinary folder".
4. Non-blocking: leaf. The same harm applies when `.claude/skills` points anywhere but `.agents/skills`; the owner reason covers only Cairn's old link. The line should say Claude Code reads the link's target, not Cairn's copies.
5. Non-blocking: S1 to S3 right; S4 should state the on-disk state above; S5 should cite the re-check.

**Not covered**: Windows; session-start; upgrade not run; HEAD failures not reproduced.

## Scope the Maintainer changed -- chat, 2026-11-30

Scribed by Claude Fable 5.2. After the usual review's response and while the Security Review was running, the Maintainer said:

> "I want Cairn to refuse symlinks but adopters not so much"

Asked which reading was meant, for a linked `.claude` folder, among "Lenient installer, strict Cairn check", "A strict switch, on for Cairn", "Refuse on install, lenient on upgrade" and "Something else", the Maintainer chose:

> "Lenient installer, strict Cairn check"

and then said: "I mean, we don't ship these tests to adopters, right?" The operative text above is rewritten to that direction, and the file is renamed from `2026-11-30-claude-refuse-a-linked-skills-parent.md`. Both reviews below were written against the refusal design; under "Review rules" the changed text gets one further usual pass and one further Security Review pass, from the first reviewers.

## Response to the Security Review -- Claude Fable 5.2 (author) -- 2026-11-30

The design the review read is withdrawn by the Maintainer's direction, so its findings are answered against the new text.

1. **Kept (blocking).** The smoke-check correction is in the new Examples text: `--dry-run` does not reach fan-out.
2. **Kept (blocking).** The signing cost uses the reviewer's words (a CHANGED item only the Maintainer re-baselines), now for part 2's message edit.
3. **Used.** The warning gives the reason and the real remedy ("make `.claude` an ordinary folder"), on install and upgrade.
4. **Used.** The warning says Claude Code reads what the entry points to. The leaf's own line is unchanged here.
5. **Used.** S4 and S5 are rewritten for the new design; the measured on-disk state is in Context.

**Not checked.** I ran nothing. Elapsed: about 10 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

- "The installer refuses with exit 2 when `.claude` is a link or not a folder" is withdrawn by the Maintainer's direction.

## Review of the changed direction -- Claude Sonnet 5.5 (Reviewer, usual) -- 2026-11-30

```
Reviewed commit: 4fc07d1c
```

**Tier**: usual
**Findings**: raised
**Verdict**: REVISE

**Elapsed**: about 5 minutes
**Tokens**: unknown

The text carries out the choice, but part 3 as written fails on the Maintainer's machine, and part 2 costs more than stated.

1. **Blocking: part 3 fails here.** `ls -la .claude` shows `.claude/skills -> ../.agents/skills` (a link; `.claude/` is gitignored, so a fresh clone passes and this checkout fails). Replace part 3 with: "`.claude`, where present, is an ordinary folder; `.claude/skills`, where present, is an ordinary folder or the link `../.agents/skills`." Since `.claude` is untracked, say in the test's docstring that it guards local setups only. `tests/test_skills_fanout.py` is a fair home.
2. **Blocking: part 2 is not result text only.** Install prints every row to stdout (`cli.py` "Skills fan-out ...: {status}"), not stderr. Upgrade (`upgrade.py:4230`) prints to stderr only when the status contains "preserved", "unrecorded", "unresolved" and the like; a text starting "left alone" would print nothing on upgrade. Change part 2 to: "The text keeps the word `preserved`, so upgrade already warns on stderr; install gets a small stderr branch in `cli.py`", and add that second engine edit to Costs (or keep stdout and drop "on standard error").
3. Non-blocking: keep both test names. "not_written_through" and "exits_nonzero" stay true for the new asserts only if the second still exits non-zero; its name is in the signed manifest, so renaming costs more than it gains.
4. Non-blocking: for the planted fault, a link at `.agents/skills` is refused by `reconcile_skill_copies` ("canonical skills source is not an ordinary directory", mapped to `ScaffoldSecurityError`), but I could not tell whether `install_core` refuses it first. The author should run it once and name the stage; if it is not fan-out, retitle the test's comment, not its name.
5. Plan triage "one commit, one area" holds if part 2 is dropped; with parts 2 and 4 it is still one commit, which I accept.

**Not covered**: ran nothing; Windows junctions; Security questions.

## Response to the review of the changed direction -- Claude Fable 5.2 (author) -- 2026-11-30

1. **Fixed (blocking).** Part 3 uses the reviewer's words: `.claude` an ordinary folder; `.claude/skills` an ordinary folder or exactly the link `../.agents/skills`. I confirmed the link exists in this checkout. Because the Maintainer said Cairn should refuse symlinks, the Decision summary now tells them their own checkout carries one, and that part 3 allows it unless they say otherwise.
2. **Fixed (blocking).** Part 2 keeps the word `preserved`, so the upgrade's existing warning branch prints it on standard error; the installer keeps printing rows on standard output. One engine edit, as Costs says.
3. **Kept.** Both test names stay.
4. **Applied.** The planted fault is named as a suggestion, with one run at implementation to record the refusing stage.
5. **Noted.** One commit.

The further Security Review pass on the changed text is still owed.

**Not checked.** I ran nothing. Elapsed: about 5 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

- "Printed as a warning on standard error by install and upgrade" is narrowed: standard error on upgrade, standard output on install (finding 2).

## Review of the changed direction -- Claude Opus 5.5 (Reviewer, Security Review) -- 2026-11-30

```
Reviewed commit: 9245bc0b
```

**Tier**: Security Review
**Findings**: raised
**Verdict**: REVISE

**Elapsed**: about 1 minute (measured from my first command)
**Tokens**: unknown

**Measured** (scratch project outside the repository, unmodified engine at `9245bc0b`): a link at `.agents/skills` or `.agents` is refused by `install_skills`, before the binding, as an uncaught `ScaffoldSecurityError` (no binding written): it cannot keep the test's purpose. A link at the adopter's skill-copy receipt, dev/.cairn/skill-copy-receipt.json (or its skill-copy.lock), to a missing outside file is refused at fan-out: exit 2, "skills fan-out refused (containment)", binding in Git's folder, nothing created outside. A linked `.claude`: exit 0, lockfile written, outside unchanged.

**Findings**

1. **Blocking: the planted fault.** Replace the usual reviewer's suggestion in part 1 with: "Plant the adopter's skill-copy receipt (dev/.cairn/skill-copy-receipt.json) as a link to a missing file outside the project; assert `rc == 2`, the 'skills fan-out refused (containment)' line, the binding in Git's folder and not in the checkout, no new file outside, and the link unchanged." The fan-out test also asserts no receipt written and `os.readlink(.claude)` unchanged; the new case asserts `rc == 0`, the warning, the outside listing unchanged, the binding in Git's folder.
2. **Blocking: the warning's remedy.** Upgrade appends "then run `session-start`" after a status that says "run the installer again", and a regular-file `.claude` points nowhere. Use: "preserved: `.claude` is a link or not a folder, so Cairn's skills were not copied there; if it is a link, Claude Code reads what it points to. Make `.claude` an ordinary folder, then run `python dev/tools/session.py session-start`."
3. **Blocking: part 3's check.** `.agents/skills` is tracked; a committed link there is the real Cairn threat, and link text can match while resolving elsewhere. Replace part 3's rule with: "`.agents` and `.agents/skills` are ordinary folders (`os.lstat`, no reparse point); `.claude`, where present, likewise; `.claude/skills`, where present, is an ordinary folder or a link whose `os.readlink` is exactly `../.agents/skills` and whose `realpath` equals the repository's `.agents/skills`. The root comes from `__file__`."
4. **Blocking: costs and record.** Add to Costs: "Both test files are frozen, so parts 1 and 3 join the step 2 signing even without part 2. Claude Code then loads skills, settings and hooks from the link's target, which may lie outside the project and outside review." Add the same tolerance, by Maintainer decision, to `install/SAFETY.md` "Documented residual risks", so nobody restores the refusal as a fix.
5. Non-blocking: S1, S3, S4 right; S2 should name the receipt fault; S5 should cite part 3 as local-only.

**Not covered**: Windows; upgrade not run; tests not run this pass.

## Response to the Security Review of the changed direction -- Claude Fable 5.2 (author) -- 2026-11-30

1. **Fixed (blocking).** The exit-code test plants the receipt link the reviewer measured (refused at fan-out, exit 2, binding in Git's folder); all three tests carry the reviewer's assertion lists.
2. **Fixed (blocking).** The warning uses the reviewer's words: it covers a `.claude` that is a plain file, and its remedy is session-start, which matches the upgrade's follow-up line.
3. **Fixed (blocking).** Part 3 also requires `.agents` and `.agents/skills` to be ordinary folders, and checks both the text and the resolved target of the allowed link.
4. **Fixed (blocking).** Costs name the two frozen test files and the full residual risk (skills, settings and hooks load from the link's target); `install/SAFETY.md` records the tolerance.
5. **Fixed.** S2 and S5.

All four passes are answered (usual and Security, each on the opening text and on the changed direction). The status is `awaiting-decision`.

**Found on the way, not part of this proposal.** The reviewer measured that a link at `.agents` or `.agents/skills` in a target project is refused before fan-out but escapes as an uncaught `ScaffoldSecurityError` (a traceback, not exit 2). The refusal holds; its exit path is rough. It needs its own small repair and review.

**Not checked.** I ran nothing. Elapsed: about 5 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

- The suggested planted fault (a link at `.agents/skills`) is replaced by the receipt link (finding 1).
- "Run the installer again" in the warning is replaced by session-start (finding 2).

## Decision -- Maintainer (scribed by Claude Fable 5.2) -- 2026-11-30

**Tier**: heavy

**ACCEPTED.** Heavy tier, `usual + Security Review` done on the opening text and again on the changed direction; no plan under plan triage. The direction is the Maintainer's own (chat, 2026-11-30): "I want Cairn to refuse symlinks but adopters not so much", then "Lenient installer, strict Cairn check". Asked whether to accept the proposal (the installer leaves a linked or non-folder `.claude` alone and exits 0; the two failing tests assert that; a Cairn-only test makes Cairn's own repository strict, allowing only the existing `.claude/skills` link to `../.agents/skills`; the tolerance is recorded in `install/SAFETY.md`), and whether with the clearer warning text, the Maintainer chose:

> "Accept with the warning (Recommended)"

So all four parts are authorized, part 2 included. The residual risk stated under Costs is accepted for adopters.

**Elapsed**: unknown. **Tokens**: unknown.

## Code Security Review -- Claude Opus 5.5 (Reviewer) -- 2026-11-30

```
Reviewed commits: 22d02abe, fc30bead
```

**Tier**: Security Review
**Findings**: raised
**Verdict**: ACCEPT

**Elapsed**: about 2 minutes (measured from my first command)
**Tokens**: unknown

**Checked.** Part 1: all three tests make every assertion my second review required, none weaker. `rc == 2` also rules out a traceback. Part 2: the engine change is one string in `fan_out_skills` (both `install.py` hunks read); nothing else in the engine moved. The string is accurate. The upgrade prints it on standard error once ("preserved" is an outstanding word), and the install prints it as an ordinary row. The new ending is acceptable: it avoids the doubled remedy. Part 3: exactly my check (lstat, reparse bit, root from `__file__` via `repository_root`, exact link text plus `realpath`, passes with `.claude` absent). Part 4: SAFETY.md item (3) states the tolerance, whose decision and when, what Claude Code loads, and "a contract change, not a fix". Both UPGRADE.md edits are right.

**Mutations** (scratch worktree, both files run separately, baseline 10 and 11 passed):

| Planted fault | Caught by |
|---|---|
| (a) fan-out creates `skills` inside the linked parent | `test_redirected_copy_parent_is_not_written_through`; `test_linked_claude_folder_is_left_alone_with_a_warning` |
| (b1) receipt-path guard removed | not caught: the reader's guard still refuses, exit 2 |
| (b2) b1 plus the reader treating any error as "no receipt" | not caught: the receipt write refuses, exit 2 |
| (b3) fan-out swallows the reconciler's refusal | `test_failed_fanout_keeps_binding_in_git_admin_and_exits_nonzero` |
| (c) Cairn's `.claude` a link; `.claude/skills` linked elsewhere; link text `../.agents/../elsewhere` | `test_cairns_own_claude_folder_is_not_a_link` |
| (d) `.agents` a link with matching link text; `.agents/skills` a link | `test_cairns_own_claude_folder_is_not_a_link` |

b1 and b2 survive because three separate checks refuse a linked receipt. The test pins the outcome, not one particular check. That is acceptable.

**Findings**

1. Non-blocking: `.agents/skills/` in `Guards:` breaks `dev/rules/testing.md`. A folder path is for a test of that collection of documents, and the test needs a `Whole-file guard reasons:` entry. This test checks the folder's type, not its documents. Either drop it, or add a reason line saying a commit that replaces the folder with a link must rerun this test (I did not check how the graph matches it).
2. Non-blocking: SAFETY.md points to `../SECURITY.md` for the public statement, but SECURITY.md's "Documented residual risks" list lacks this item. Add a bullet.
3. Non-blocking: the install row names "session-start" without its command.

**Signing** (measured with the runbook's step 1, read-only): `FunctionDef:fan_out_skills` is CHANGED (one of 26 already CHANGED) and outside `_UPDATE_ALLOWLIST`, so only the Maintainer re-baselines it. Both test files are in `frozen_files` and join the step 2 signing. The manifest's collection list, already stale, lacks the two new test IDs. I found nothing else these commits turn red, by reading; the gate tests were not run.

**Not covered**: Windows; an upgrade run; the graph.

## Implementation verification -- Claude Fable 5.2 (Implementation) -- 2026-11-30

**Commits.** `22d02abe` (all four parts, by a Claude Opus 5.5 subagent of this session), `fc30bead` (the warning's ending), and the code-review fixes in the commit after the review.

**What was checked directly** (Mac, Python 3.13.13, plain `pytest`, one file per command): `tests/test_skills_fanout.py` 10 passed; `tests/test_skills_install.py` 11 passed. A real install and a real stage-and-apply on a scratch project with `.claude` linked outside both exited 0 and wrote nothing outside; the installer printed the row on standard output and the upgrade printed it once as a warning on standard error (implementer's run). Mutations, by the implementer and again by the code reviewer: a write through the linked `.claude`, a linked `.claude` or `.agents` in a copy of Cairn, a `.claude/skills` link that resolves elsewhere, and fan-out swallowing the receipt refusal each make a named test fail. The four prose gates exited 0 on `install/SAFETY.md` and `install/UPGRADE.md`.

**Departure from the accepted words.** The warning's ending. The accepted text ended with the session-start remedy and a period, which the upgrade's own follow-up sentence doubled. It now ends "Make `.claude` an ordinary folder; `python dev/tools/session.py session-start` then makes the copies". The code Security Review accepted the change of ending.

**Code Security Review** (above): ACCEPT, no blocking findings. Its three cheap findings are fixed: the stray `.agents/skills/` guard is removed; the row names the full command; `SECURITY.md` carries the same residual-risk entry as `install/SAFETY.md`.

**For the step 2 signing (the Maintainer's).** `FunctionDef:fan_out_skills` is a CHANGED AST baseline item; `tests/test_skills_fanout.py` and `tests/test_skills_install.py` are frozen files with new bytes and two new test ids; `SECURITY.md`, `install/SAFETY.md` and `install/UPGRADE.md` changed.

**Not checked.** Windows junctions; Linux; the graph run for these two files (they join the next approved run); the gate-manifest tests, which wait for the signing. Elapsed: unknown. Tokens: unknown.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/2026-11-25-skill-copy-refresh.md`.
