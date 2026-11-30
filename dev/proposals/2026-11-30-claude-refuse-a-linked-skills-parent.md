# Refuse the install when the Claude Code folder is a link or not a folder

**Author**: Claude Fable 5.2 (`claude-fable-5-2`), Implementation
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy. It changes what the scaffold engine does (a named high-risk surface): a case it now reports and passes becomes a refusal.
**Plan review**: not required(no plan: trivial heavy change under plan triage: one commit, one area, no follow-ups; the same two tests reproduce it)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

When a project's `.claude` entry is a link or anything other than an ordinary folder, the installer should stop with an error and a non-zero exit, where today it prints one "preserved" line and reports success.

**Terms.** The *installer* is `install/scaffold.py`. *Fan-out* is its step that copies Cairn's skills into `.claude/skills`, the folder the Claude Code tool reads. The *vendor parent* is `.claude`.

**The Maintainer's direction** (chat, 2026-11-30). Asked to choose between "preserve and report (today's behaviour)" and "refuse", after seeing that nothing is written through the link either way:

> "Refuse with a non-zero exit"

**What people notice today.** Two tests have failed since commit `4602d9f0` (2026-11-25): `tests/test_skills_fanout.py::test_redirected_copy_parent_is_not_written_through` expects a security error, and `tests/test_skills_install.py::test_failed_fanout_keeps_binding_in_git_admin_and_exits_nonzero` expects a non-zero exit. The installer does neither. A partial install, with no skill copies, reports success, and the Claude Code tool then reads whatever the linked folder holds.

**The change.** One branch in `fan_out_skills`. No test changes. A project whose `.claude` is a link on purpose can no longer be installed until that entry is an ordinary folder. An upgrade of such a project still applies, then warns and exits 0 (see Context).

**Costs.** A user who links `.claude` on purpose gets a failed install until they make it an ordinary folder. The engine's AST baseline and signed hashes change, so the edit joins the Maintainer's step 2 signing.

## Context

Read at `a7180dce`.

- `fan_out_skills` (`install/_scaffold/install.py:781`) checks the vendor parent with `os.lstat`. If it exists and is not a directory (a link counts), it appends "preserved: vendor parent is not an ordinary directory" and goes on (lines 831 to 833). The caller prints that line and exits 0.
- The caller already handles the refusal: `ScaffoldSecurityError` prints "error: skills fan-out refused (containment)" and returns 2 (`install/_scaffold/cli.py:582`).
- Before `4602d9f0` the engine failed closed here, by the Security read of 2026-11-30 (not re-run by me). That commit's own rewritten test expects the error while its code preserves. Its plan (`dev/plans/archive/2026-11-25-skill-copy-refresh.md`) says a redirect "is reported without writes through it" and never decides the exit code.
- The upgrade path differs. `install/_scaffold/upgrade.py` (near line 4230) calls `fan_out_skills` after the upgrade is applied, inside `except Exception`: it prints "[warn] skills copy refresh incomplete (ScaffoldSecurityError)" and still returns 0. There is no traceback and no half-applied state, because the apply and the lock file finish first.
- A missing `.claude` stays as today: "skipped-vendor-absent", exit 0. That is the normal first install.

## Proposal

1. In `fan_out_skills`, replace the "preserved" result for a vendor parent that exists and is not an ordinary directory with `raise ScaffoldSecurityError("refusing a non-ordinary vendor parent for alternate skills")`. The function's docstring says so.
2. **Not changed:** a link at the leaf, `.claude/skills` itself, stays "preserved and reported", as `install/UPGRADE.md` and `tests/test_skills_self_heal.py` state: it may be the user's own older link. Session-start's refresh is not changed; it already reports an unresolved parent and never exits non-zero for it.
3. `install/UPGRADE.md` gains one sentence beside its fan-out text: "The installer refuses with exit 2 when `.claude` is a link or not a folder; an upgrade finishes applying, then warns that the skills copy refresh is incomplete and exits 0." Its session-start sentence ("A link or other unowned redirect there is preserved and reported") gains "at `.claude/skills`", so the leaf rule is not read as covering the parent.

## Rationale

The record before 2026-11-25 and both tests say refuse; the Maintainer has confirmed it. Success with a silent partial result is the worse failure for scripts and automated runs.

## Alternatives considered

1. **Keep today's behaviour and change the tests.** The Maintainer declined it.
2. **Refuse the leaf link too.** It would break projects that still carry Cairn's own older link; out of scope.

## Documentation / doctrine surface

`install/UPGRADE.md` (one sentence); the function's docstring. No change under `docs/methodology/`.

## Evidence / verification plan

### Tests required

None new. The two failing tests are the guard. After the fix, plain `pytest` on `tests/test_skills_fanout.py` and `tests/test_skills_install.py`, once each.

### Examples / smoke checks

`python install/scaffold.py --dry-run` on a scratch project with `.claude` linked outside: exit 2, the outside folder unchanged.

#### Security preflight — five questions, answered in writing

- **S1.** The decision reads the type of `.claude` in the target project, which the project's owner (or whoever wrote the checkout) supplies. The same check exists today; only its outcome changes.
- **S2.** Both tests fail today and pass after; restoring the old branch makes them fail again.
- **S3.** Install and upgrade both call `fan_out_skills`; input: the one known vendor row. Install exits 2 on the refusal. Upgrade catches it after applying, warns and exits 0.
- **S4.** It breaks toward refusal: a non-ordinary parent stops the install with exit 2. On upgrade it breaks toward a warning with no skill copies written, where today it is one quiet "preserved" row.
- **S5.** Still wins: someone who can write the project can make any install fail by planting a link (a denial, not a write). A check-then-write race on `.claude` is as today.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

Adopters whose working setups link `.claude` report failed upgrades; a path where the refusal leaves the project half-installed in a way the old behaviour did not.

## Scope delta

**Scope delta**: preserved. N/A: opening text.

## Assurance path

**Assurance path**: high-assurance (the scaffold engine).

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
