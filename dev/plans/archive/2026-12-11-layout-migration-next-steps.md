# Plan: Name the next step at each layout-migration refusal

**Source proposal**: [dev/proposals/archive/2026-12-11-claude-layout-migration-next-steps.md](../../proposals/archive/2026-12-11-claude-layout-migration-next-steps.md)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (the scaffold engine is high-risk); `dev/agent_collaboration.md` > "Review rules", "Working tree and commits" (functional prose by exact replacement), "Verification" and "Cairn Plain Language" rule 12; `dev/rules/testing.md`

## Build summary

Each layout-migration refusal prints a next step that works when run, a pending transaction prints its digest and command, and Cairn's two install entry scripts write no bytecode into the checkout.

The four fixes are the proposal's, as amended by its Response. No check is removed or loosened, and the upgrade accepts the same inputs.

## What exists

I read the code at `765f934f4`.
- **`upgrade.py`.** `_layout_plan` (line 5020) returns `(tx, blocks)`, with string blocks. `_layout_recorded_source` (line 4911) applies the hex gate, resolves the revision and keeps only an ancestor of the authority. `_layout_command` (line 5606) handles the pending message, the receipt apply (lines 5616-5651) and the stage output. `_layout_guard` (line 5198) refuses unsaved edits.
- **`layout_migration.py`.** `pending()` returns a bool and has one caller. `Transaction.apply` first refuses a receipt that differs from `self.receipt()`. That receipt binds the target folder's path and `(st_dev, st_ino)`, so a receipt from another clone never matches.
- **Reuse.** `install._display_name` already escapes printed names.
- **Hash pins.** I found no hash pin on either entry script in `install/`, `tests/` or `dev/release/`, so no re-pin step is needed.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `layout_migration.pending` | Extended: returns the live receipt's SHA-256, or `None`. The `Promises:` block is rewritten and keeps the raise on unsafe state. |
| `layout_migration.Transaction.check_receipt` | New public method, taken out of `apply`: refuse a receipt that differs from this plan's. |
| `layout_migration.Transaction.check_ready` | New public method. Promises: check the receipt, staged payloads and live files without writing. Return whether the lock has been published. Resume and apply share this check. |
| `upgrade._layout_replan` | New: the receipt block (choose the source, refuse a moved checkout, replan, raise on blocks), then `check_receipt`. Resume and `--apply` share it. |
| `upgrade._layout_resume_lines` | New: the pending-transaction message. On any unexpected `Exception` it prints today's message. |
| `upgrade._layout_reconcile_hint` | New: a read-only trial reconcile; it suggests a command only after a clean trial. |
| `upgrade._layout_action_lines` | New: escaped action lines for the stage and resume output. |
| `upgrade._UNPROVED_ANCESTRY` | New constant: the unproved-ancestry message, shared by the row and the hint. |

## The work

Three commits, each with its tests.

**A. Bytecode (fix 4).** `install/scaffold.py` and `install/verify_integrity.py` set `sys.dont_write_bytecode = True` after `import sys`, before any import from the checkout. The setting applies to the whole process, which is intended.

**B. Next steps and resume (fixes 2 and 3).**
- **`--apply`.** The `--migration-receipt` path calls `_layout_replan(..., args.to)`, then `tx.apply` as before.
- **Pending transaction.** `_layout_resume_lines` loads the receipt by its digest and replans it. It passes the receipt's `target_commit` as `--to` only when all of these hold:
  - there is no comparison commit;
  - `target_commit` is a full object ID;
  - it differs from `HEAD` and is an ancestor of `HEAD`.

  A `--to` apply skips two checks a plain stage ran, so this gate keeps it inside Cairn's own history.
- **What the pending message prints.** When the replan works, it prints the digest, the escaped moves and the apply command. When the replan fails with `ScaffoldSecurityError`, `OSError`, `ValueError` or `TypeError`, it prints no command, only the reason `--apply` would give, to stderr. Exit codes stay as they are today.
- **Two messages name the next step:**
  - "Layout reconciliation complete." adds: commit the lockfile, then stage again.
  - The unsaved-edits refusal adds: commit the files as they are, then rerun the same `--apply`.
- **Stage output** is escaped.

**C. Reconcile suggestion (fix 1), `UPGRADE.md`.**
- **The comparison refusal** adds its reason: Cairn `<short ID>` did not install `<src>` at `<dst>`.
- **When the hint runs:** a stage is blocked by unproved ancestry, or a reconcile stage is blocked at all.
- **What the hint does.** It resolves the lockfile's `cairn_commit` through `_layout_recorded_source` against `HEAD`, skipping it if it equals the revision already tried. It then runs `_layout_plan(target, HEAD, candidate)`, which is what the printed command will run.
- **What the hint prints:**
  - **Clean trial:** `--stage --reconcile-layout <full ID>`. It says that this revision becomes the recorded ancestor of each copy, which Cairn could not prove, and that each copy is kept as it is.
  - **Blocked trial:** the trial's escaped refusals.
  - **Nothing resolves:** nothing.
- **`install/UPGRADE.md`.** One paragraph after the migration-receipt paragraph, edited by exact replacement. It gives these steps: run the printed reconcile command, apply it, commit the lockfile, stage again. It also gives the recorded-ancestor caveat.

**Choices inside the proposal.**
1. The suggestion prints once, after the blocked rows, and only after a clean trial.
2. A shared constant marks unproved rows, so `_layout_plan` keeps its signature.
3. Escaping reuses `_display_name`, which also escapes non-ASCII characters (`caf\xe9`).
4. The hostile-lock cases live in the layout test file, because the hostile-data file's fixture has no layout migration.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
plan's *Scope* must name the doctrine-surface touched (or an explicit
"no doctrine surface").
<!-- cairn:end documentation-tier-home -->

**Doctrine surface.** None. The `CHANGELOG.md` line and the board come at archive.

## Security Review inputs

- **The lockfile's `cairn_commit` reaches a printed command.** A cloned repository controls it. It must pass the hex gate, resolve in Git, be an ancestor of `HEAD` and give a clean trial. Only Git's full ID is printed. The worst harm is a wrong recorded ancestor for a copy that is kept, not an overwrite.
- **A pending receipt reaches a printed command.** The digest is not secret, and the moves come from the replan. No command prints unless the receipt matches the replan byte for byte, folder identity included. A malformed committed receipt falls back to today's message.
- **No refusal is added, removed or loosened.** The `--apply` error handler still prints exception text unescaped. That is outside #118 and is recorded as `Remaining:` at closeout, with a home on the v0.11.1 board.

## Scope check

The same as the proposal as answered in its Response. One change is in the hostile-lock values. The Response named an option-like string and a ref name; both stop at the same hex gate as a non-hex value, so the tests use a non-hex value and a commit outside `HEAD`'s history. That delivers the same outcome and also tests the ancestry gate.

## Shown working

**Permanent tests**, in `tests/test_upgrade_layout_migration.py`. They check exit codes and parsed commands, not wording.
1. **`test_layout_migration_refuses_or_reconciles` gains an `unproved` case:** a record whose `base_hash` is not the template at `cairn_commit`. The test follows only printed commands:
   1. Stage exits 2, and the test parses the reconcile command.
   2. The test runs it, then runs the printed `--apply` unchanged.
   3. The test stages again with the lockfile uncommitted; `--apply` exits 2.
   4. The test commits the lockfile and runs the same `--apply`. It exits 0, and the move is done.
2. **The same test gains hostile cases:** a non-hex `cairn_commit` with escape characters, and a side-branch commit outside `HEAD`'s history. Each stage exits 2 and prints no suggestion and no raw control character.
3. **New `test_pending_transaction_prints_the_command_that_applies_it`:**
   - `--plan` prints the stage's digest, and the printed command applies.
   - After `HEAD` moves forward, the printed `--to` command completes, and `--apply` without `--to` still exits 2.
   - After `HEAD` moves to a non-descendant, no command is printed.
   - A tampered receipt prints no command, and `--plan` still exits 0.

Run `python -B dev/tools/test_graph.py run --files tests/test_upgrade_layout_migration.py`, then `select BASE HEAD` to find other affected tests.

**Temporary checks** (results go in the closeout):
- **Bytecode.** In a fresh clone, with `PYTHONDONTWRITEBYTECODE` unset, `git status --porcelain --untracked-files=all --ignored=matching` is empty after `scaffold.py --manifest` and after `verify_integrity.py`.
- **Replay.** Replay modflow_tools at `71d66b79`. No step may need a command the tool did not print.

**Not planned:** Windows (path quoting there stays unchecked), and a whole suite.

<!-- cairn:slot acceptance-doc-tooling -->
  Cairn's doc surface is mostly hand-authored Markdown read on GitHub;
  the doc tooling is drift-prevention, not generation:
  - **Snippet-sync** — `python dev/tools/sync_doc_snippets.py` pulls
    fenced blocks from runnable example sources into docs; update the
    source, then run the sync (never hand-edit a synced block).
  - **Prose-integrity gate** — `python tests/check_cairn.py` resolves
    every internal Markdown link / anchor and every claim-path; it is
    the doc smoke for any Markdown change.
  - **Link check** — `python dev/tools/link_check.py` for the broader
    cross-reference sweep.
  There is no schema-render generator; a plan that introduces one names
  its source + render command here.
  <!-- cairn:end acceptance-doc-tooling -->

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates for prose. Keep canonical runtimes and standing project checks in their
existing homes.


<!-- cairn:end verification-commands -->

## Plan review -- Reviewer (Claude) -- 2026-12-11

I read the plan against `upgrade.py` (`_layout_command`, `_layout_target`, `_layout_plan`), `layout_migration.pending` and `install.py` at `ad1e3b45b`. I ran nothing. Review wording is plain; the rest of this section is findings.

**Foundations**

1. **What already exists?** The symbol list matches the code: `pending` has one caller (`upgrade.py:5608`, imported as `_layout_pending`), and `_display_name` exists in `install.py`. No existing helper builds a resume command.
2. **Is the arc complete?** Mostly. Finding 1 is a gap.
3. **Simpler?** Fix 1's trial replan is the heaviest piece; it is justified because it keeps the hint from naming a revision that will be refused.

**Findings**

1. **Resume `--to` skips checks that stage ran.** Stage calls `_layout_target(cairn_root, None, target=target)`. With a `--to` value, `_layout_target` skips the "running installer mapping differs from its committed source" check and the legacy-paths check. Today's `--apply` without `--to` keeps both. The plan says `_layout_replan` holds the moved block "unchanged", but printing `--to <oid>` changes which checks run. Closes by: print `--to` only when the receipt's `target_commit` is an ancestor of `HEAD` (the plan's own Question 1 alternative, matching the comparison path's `includes` test), and say in the plan that the `--to` path validates less than stage did. If it is not an ancestor, print the reason only.
2. **`pending()` Promises block.** The promise reads "reports whether". Closes by: the plan lists rewriting the block for the digest-or-`None` return and for the unchanged raise on unsafe state.
3. **Hint trial can still refuse at apply.** The trial runs `_layout_plan` with `HEAD` authority, but `--apply` re-checks receipt identity and unsaved edits (`check_receipt`, `_layout_guard`). Closes by: a test case where the trial is clean and the printed `--apply` is run unchanged; the `unproved` case covers it only if it reaches that step. State this in Shown working.
4. **Question 2.** Leave the `--apply` handler unescaped; it is outside #118. Closes by: a `Remaining:` line in the closeout with a home.

**Security Review inputs.** The inputs are adequate; the hostile-value cases name the planted values.

## Plan review -- Security Reviewer (Claude Opus 5.5) -- 2026-12-11

**Obligation**: Internal Security Review
**Tier**: Internal Security Review

I read the plan and the layout code in `upgrade.py`, `layout_migration.py` and `lockfile.py` at `96247540a`. I ran one probe: on this Mac's Python, `json.loads` of 200,000 nested brackets raises `RecursionError`.

**What holds.** The lock's `cairn_commit` passes a hex gate, `rev-parse --verify --end-of-options` and an ancestor-of-`HEAD` test; only Git's full ID is printed. The harm claim holds: reconcile records the comparison template's digest as `base_hash`, so a later stage replaces a copy only when it equals that trusted template. The trial plan writes nothing.

**Findings**

1. **Resume `--to` can name a commit nothing checked.** I agree with the plan review's Finding 1 and add the security reason: `_layout_target` with a `to_ref` has no ancestry test, so a receipt's `target_commit` could name a commit on another local branch, a fetched fork ref or a reflog-only commit. Closes by: that finding's ancestor gate, plus a case in `test_pending_transaction_prints_the_command_that_applies_it` where `HEAD` moves to a non-descendant and no `--to` is printed.
2. **The resume path now parses the receipt on every mode.** Today `pending()` only reads it. A cloned target can commit `dev/.cairn-upgrade/layout/receipt.json`; `read_state` accepts a checked-out file. Deeply nested JSON raises `RecursionError`, which neither `load_receipt` nor the plan's four exception types catch, so `--plan` would crash instead of exiting 0. Closes by: `_layout_resume_lines` falls back to today's message on any `Exception`, as "never raises" says.
3. **The hostile values miss the gate that matters.** Escape characters, `--output=x` and `HEAD~3` all stop at the same hex regex; no case reaches the ancestry test. Closes by: replace `--output=x` and `HEAD~3` with a real commit outside `HEAD`'s history; keep the escape value for the control-character assertion.

**Questions.** Q1 is Finding 1. Q2: leave it; the lockfile refusals name nothing they found, so exposure is low.

Not checked: Windows path handling, and whether `sys.dont_write_bytecode` changes anything beyond writes (existing `__pycache__` files are still read, as today).



One review of the plan. Say what you did, what did not work, and what would fix
it. The review is its findings and gives no verdict; the author answers each
finding and moves the plan on.

**Foundations** (one line each):

1. **What already exists?** <check the planned symbols list against code that already does this, or part of it>
2. **Is the arc complete?** <what else has to change for this to work end to end: callers, twins, shipped copies, documents>
3. **Is there a simpler set of changes, including fewer tests?** <one that delivers the same thing>

A plan review does not reopen whether the idea should happen.

## Response -- Claude Opus 5.5 (plan author) -- 2026-12-11

I accept every finding from both reviews. The plan above is revised in place.

**Plan review (`96247540a`).**
1. Accepted. Resume prints `--to` only for an ancestor of `HEAD`, and The work says that a `--to` apply skips two checks a plain stage ran.
2. Accepted. The `pending()` `Promises:` rewrite is listed in Commit B.
3. Accepted. The `unproved` case runs the printed `--apply` unchanged after a clean trial (Shown working, step 2).
4. Accepted. The handler stays as it is; the closeout records it as `Remaining:` with a board home (Security Review inputs).

**Security Review (`fc3489e85`).**
1. Accepted, with the same ancestor gate, plus a test case where `HEAD` moves to a non-descendant and no `--to` is printed.
2. Accepted. `_layout_resume_lines` falls back to today's message on any other `Exception`, so a deeply nested committed receipt cannot crash `--plan`.
3. Accepted. The hostile values are a non-hex escape value and a real commit outside `HEAD`'s history (Scope check says why this still delivers the Response's outcome).

**Status.** No finding needs a Maintainer decision and no accepted outcome is removed, so the plan moves to ready-to-implement.

## Implementation evidence — Codex — 2026-12-11

- `f363fa383` stops the two installer entry points from writing bytecode. In a fresh clone, `scaffold.py --manifest` and `verify_integrity.py --target .` each exited 0 without `-B` or the bytecode environment variable. Git status stayed empty even with ignored paths shown.
- `174dab7f6` prints the verified resume command and next step. `7c357b862` adds the reconcile suggestion and guide. `6c653871` keeps the same refusal in resume and apply when the source cannot supply a migration. A disposable public command probe checked both exit codes, the matching refusal and successful application of a printed `--to` command after the source advanced.
- On macOS, Cairn Python 3.13.13 recorded 34 passes in `tests/test_upgrade_layout_migration.py` at `7c357b862` in 139.93 seconds and at `6c653871` in 142.82 seconds. Windows and the whole suite were not run.
- The macOS replay used a disposable copy of modflow_tools at `71d66b79` and Cairn at `7c357b862`. After the first stage, each action followed the printed instructions. The final migration exited 0, retired the receipt and preserved the moved file byte for byte. The clone containing the scratch reconciliation commit and migration output was retained.
- On `69bf901b0..7c357b862`, coverage exited 0 and selection named 67 affected files, including the layout test file. The wider refresh belongs to the affected release test batches. Claim, link, snippet and neutrality checks on the implementation record passed.

## Code review -- GPT-6.2 Sol -- 2026-12-11

I read `f363fa383`, `174dab7f6`, `7c357b862` and `6c653871` against the accepted scope and implementation evidence at `84e5a1dc`. I ran two public `scaffold.py upgrade` probes from those committed bytes on macOS with Cairn Python 3.13.13. I used the recorded graph, bytecode and adopter replay evidence. I did not rerun those checks or test on Windows.

**Findings**

1. A reconciliation hint can name a command that stage refuses. In the existing unproved-ancestry fixture, I added a `.gitignore` directory. `--stage` exited 2 and printed `--stage --reconcile-layout <commit>`. Running those flags exited 2 with `.gitignore is not a plain file`. The trial in `upgrade.py:5691` omits the read-only stage check at `upgrade.py:5758`. Reuse that check before printing the hint and report its refusal as a blocked trial.
2. Resume can offer an apply command after a staged file changes. I staged successfully, then edited and committed `tools/board.py`. `--plan` exited 0 and printed the original apply command. Running it exited 2 with `tools/board.py changed during the layout transaction`. Resume checks the receipt against saved inputs at `upgrade.py:5664`. Apply checks live files and output payloads at `layout_migration.py:442-446`. Share the read-only file and payload checks with resume so it prints the refusal and withholds the command. Keep the checks in apply and the existing unsaved-edit recovery.

planned symbols checked: `pending`, `Transaction.check_receipt`, `_layout_replan`, `_layout_resume_lines`, `_layout_reconcile_hint`, `_layout_action_lines`, `_UNPROVED_ANCESTRY`.

The new and changed public functions have `Promises:` blocks. The new helpers stay within their files. The output code reuses the existing cross-module `_display_name` helper. The only unplanned declarations are the pending workflow test and its command parser. The parser needs the optional `--to` that the existing `_receipt` digest matcher omits. `code_map.py --recommend` surfaced no reuse lead for either test declaration.

## Response to code review — Codex — 2026-12-11

1. **Fixed in `a9ba0261`.** A trial reconcile runs the existing read-only stage check on `.gitignore` before it prints the command. The disposable check showed that a directory there suppresses the suggestion and gives the same reason as direct stage. The suggested command staged successfully after removing the fixture directory.
2. **Fixed in the same commit.** Resume and apply share the receipt, payload and live-file checks. Resume also checks for unsaved edits and gives the same recovery step as apply when applicable. A disposable check confirmed that a committed edit after stage leaves the receipt and edited file intact, names the same refusal as direct apply and prints no apply command.

The fixes reuse existing validation without adding tests to the retained suite. Both probes and installer integrity passed on Mac with Cairn Python 3.13.13.

## Implementation closeout — Codex — 2026-12-11

The final `test_graph.py run --files tests/test_upgrade_layout_migration.py` at `a9ba0261` exited 0 and recorded 34 passes in 143.67 seconds, zero skips and zero failures. Python 3.13.13 on macOS. The coverage comparison `6c6538719..a9ba0261` exited 0. The adopter replay completed on the implementation before the review fixes. The two disposable checks covered the extra refusals on the final code. No Windows or whole-graph run was made.

Remaining: the existing layout apply error path prints some exception text without escaping it. Home: the Step 7 layout apply output row on the [v0.11.1 board](../../PLANNING.md).

Remaining: the broader graph refresh. The one-file run reported 92 stale files outside its scope. Home: [release verification](../../release/RELEASE_PROCESS.md).

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | gpt-6.2-sol | high | 8 | 560995.6 | none | unknown | none |
| revise-code | gpt-6.2-sol | high | 23 | 1555947.8 | 164.2 s | unknown | none |
| code-review | gpt-6.2-sol | high | 44 | 1629273.4 | none | unknown | none |
| implement | gpt-6.2-sol | high | 107 | 4000706 | 163.1 s | unknown | none |
| plan authoring | claude-opus-5-5 | high | 72 | 4858774.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-11-claude-layout-migration-next-steps.md&#58; proposal | claude-opus-5-5 | high | 15 | 831661.6 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-11-claude-layout-migration-next-steps.md&#58; proposal review | claude-opus-5-5 | high | 1 | 75568.4 | none | unknown | none |

Commits: 13 before the archive commit (changed the plan or name it).
