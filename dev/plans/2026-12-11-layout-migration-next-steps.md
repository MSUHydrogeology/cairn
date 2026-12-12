# Plan: Name the next step at each layout-migration refusal

**Source proposal**: [dev/proposals/archive/2026-12-11-claude-layout-migration-next-steps.md](../proposals/archive/2026-12-11-claude-layout-migration-next-steps.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (the scaffold engine is high-risk); `dev/agent_collaboration.md` > "Review rules", "Working tree and commits" (functional prose by exact replacement), "Verification" and "Cairn Plain Language" rule 12; `dev/rules/testing.md`

## Build summary

Each layout-migration refusal prints a next step that works when run, a pending transaction prints its digest and command, and Cairn's two install entry scripts write no bytecode into the checkout.

The four fixes are the proposal's, as amended by its Response. No check is removed or loosened, and the upgrade accepts the same inputs.

## What exists

I read the code at `765f934f4` and ran nothing.

- **`install/_scaffold/upgrade.py`.** `_layout_plan` (line 5020) returns `(tx, blocks)`, with blocks as strings (unproved ancestry at line 5122, the comparison refusal at line 5087). `_layout_recorded_source` (line 4911) applies the hex gate, resolves with Git and keeps only an ancestor of the authority. `_layout_command` (line 5606) prints the pending message, runs the receipt apply (lines 5616-5651) and prints stage actions and blocks. `_layout_guard` (line 5198) raises the unsaved-edits refusal.
- **`install/_scaffold/layout_migration.py`.** `pending()` (line 200) returns a bool and has one caller. `Transaction.apply` (line 429) first refuses a receipt that differs from `self.receipt()`, which includes the target folder's path and `(st_dev, st_ino)`. So a receipt written in another folder or clone never matches.
- **`install/_scaffold/install.py`.** `_display_name` (line 114) escapes text with `ascii()`; `cli.py` already imports it.
- **Hash pins.** I searched `install/`, `tests/` and `dev/release/` for a digest of either entry script and found none. Release signing covers the whole tag, so no re-pin step is needed.
- **Tests.** In `tests/test_upgrade_layout_migration.py`, the parametrized `test_layout_migration_refuses_or_reconciles` already reconciles its `unknown` case with an explicit revision. No test pins the wording of the messages that change.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `layout_migration.pending` | Extended. Returns the live receipt's SHA-256 instead of `True`, or `None`. The one caller tests it for truth, so that use is unchanged. |
| `layout_migration.Transaction.check_receipt` | New public method, taken out of `apply`. It refuses a receipt that differs from this plan's receipt. `apply` calls it first, so apply behaves as before. |
| `upgrade._layout_replan` | New. Holds the moved block: choose the source (`--to` or comparison commit), refuse a moved checkout, replan from the saved inputs, raise on blocks, then `check_receipt`. Resume and `--apply` both call it. |
| `upgrade._layout_resume_lines` | New. Builds the pending-transaction message and never raises. |
| `upgrade._layout_reconcile_hint` | New. Plans a trial reconcile and returns a suggestion only when that trial is clean. Never raises. |
| `upgrade._layout_action_lines` | New. Turns `tx.actions` into escaped lines for the stage and resume messages. |
| `upgrade._UNPROVED_ANCESTRY` | New constant: the unproved-ancestry message, used by the row and by the hint's check. |
| `install._display_name` | Reused for escaping, not copied. |

## The work

Three commits, each with its tests.

**Commit A: fix 4, bytecode.** `install/scaffold.py` and `install/verify_integrity.py` each set `sys.dont_write_bytecode = True` straight after `import sys`, before any import from the checkout. The flag holds for the whole process, which is intended (Response 8). `tests/` and `dev/tools` runs are out of scope.

**Commit B: fixes 2 and 3, `layout_migration.py` and `upgrade.py`.**
- `pending()` returns the digest. `Transaction.check_receipt` is taken out of `apply`.
- `_layout_replan(target, cairn_root, raw, saved, to_ref)` holds lines 5618-5641 unchanged, plus `check_receipt`. The `--migration-receipt` path calls it with `args.to`, then runs `tx.apply` as before.
- The pending path calls `_layout_resume_lines`. It loads the receipt by the digest `pending()` returned and calls `_layout_replan`. It passes the receipt's `target_commit` as `to_ref` only when `comparison_commit` is null, `target_commit` is a full object ID (40 or 64 hex characters), and it differs from `HEAD`. On success it prints the digest, the escaped planned moves, and `--apply --migration-receipt <digest>`, adding ` --to <oid>` when `to_ref` is set. On `ScaffoldSecurityError`, `OSError`, `ValueError` or `TypeError` it prints no command, only the escaped reason `--apply` would give, to stderr. Exit codes stay as today: 2 for modes that change files, else 0, so a second `--stage` still exits 0.
- "Layout reconciliation complete." adds that the person should commit `dev/.cairn/cairn-lock.yml` and run `--stage` again. The `_layout_guard` refusal adds that they should commit the files as they are and rerun the same `--apply`, because the receipt stays valid while the bytes do not change.
- The stage path prints its actions and blocks through `_layout_action_lines` and `_display_name`.

**Commit C: fix 1 and `UPGRADE.md`.**
- The unproved-ancestry row uses `_UNPROVED_ANCESTRY`. The comparison refusal gains a reason: Cairn `<short ID>` did not install `<src>` at `<dst>`, so choose a revision that did.
- When a plan is blocked, `_layout_command` calls `_layout_reconcile_hint`. Its trigger depends on the plan:
  - an ordinary stage: a row is blocked by unproved ancestry;
  - a reconcile stage (with a comparison revision): any row is blocked.

  The hint reads the lock from `tx.read` and resolves its `cairn_commit` through `_layout_recorded_source`, using `HEAD` as the authority. It then runs `_layout_plan(target, HEAD, candidate)` read-only, which is exactly what the printed command will do. It skips the candidate if it equals the comparison already tried.
- What the hint prints depends on the trial:
  - **Clean trial with a lock change:** the flags `--stage --reconcile-layout <full oid>`. It says that this revision becomes each copy's recorded ancestor, that Cairn could not prove that ancestry, and that each copy is kept as it is. It then says to apply, commit the lockfile and stage again.
  - **Blocked trial:** the trial's escaped refusals under one heading line.
  - **Candidate that does not resolve:** nothing; the message stays as it is.
- The shallow-checkout message is unchanged. Hint lines go to stderr, and the exit code stays 2.
- `install/UPGRADE.md`, "The workflow": one paragraph after the migration-receipt paragraph, edited by exact replacement. It covers what unproved ancestry means, running the printed reconcile command, the recorded-ancestor caveat, applying the receipt, committing the lockfile and staging again.

**Choices made inside the proposal** (for the plan reviewer):
1. The suggestion prints once, after the blocked rows, and replaces the comparison refusal's "such as <revision>". It prints only after a clean trial, so it never names a revision that will be refused.
2. A shared constant marks unproved rows, so `_layout_plan`'s three callers keep their signature.
3. Escaping reuses `_display_name` instead of a new helper. It also escapes non-ASCII paths (`caf\xe9`).
4. The hostile-lock cases go in `tests/test_upgrade_layout_migration.py`, because the hostile-data file's `world` fixture has no layout migration.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
plan's *Scope* must name the doctrine-surface touched (or an explicit
"no doctrine surface").
<!-- cairn:end documentation-tier-home -->

**Doctrine surface.** None. `install/UPGRADE.md` is descriptive. The `CHANGELOG.md` line and the board update come at archive.

## Security Review inputs

- **Lock `cairn_commit` reaches a printed command.** A cloned repository controls this value. It passes the hex gate, then Git resolves it, then it must be an ancestor of `HEAD`, then a trial plan must be clean. Only Git's full ID is printed. The harm is a wrong recorded ancestor for a kept file (`layout_ancestry: "unknown"`), not an overwrite. A rendered row still blocks, and the person runs the command.
- **A pending receipt reaches a printed command.** The digest is the SHA-256 of the file, so it is not a secret. The planned moves come from the replan, not from the receipt's text. The receipt must match the replan byte for byte, including the folder identity, before any command is printed. The apply-time checks on payloads, live inputs and unsaved edits are unchanged.
- **No refusal is added, removed or loosened.**

**Questions.**
1. After the checkout moves, resume prints `--to <staged oid>` where today's `--apply` says "re-run --stage". Is applying the reviewed staged plan against that revision acceptable? The other option is to print `--to` only when the staged commit is an ancestor of `HEAD`.
2. The `--apply` error handler still prints exception text without escaping. That is today's behaviour and outside #118. Should it be left as it is?

## Scope check

The same as the proposal as answered in its Response, with the four choices above.

## Shown working

**Permanent tests.** All are in `tests/test_upgrade_layout_migration.py`. They assert on exit codes and on parsed commands, never on wording.
1. `test_layout_migration_refuses_or_reconciles` gains these cases:
   - **`unproved`:** a record whose `base_hash` is not the template at `cairn_commit`. The test follows only printed commands:
     1. Stage: exit 2. Parse `--reconcile-layout <oid>`.
     2. Reconcile, then apply.
     3. Stage again with the lock uncommitted. `--apply` exits 2.
     4. Commit the lock and run the same `--apply`: exit 0, with the move done.
   - **Hostile `cairn_commit` values:** escape characters, `--output=x`, `HEAD~3`, and hex that is not in history. In each case the stage exits 2 and no `--reconcile-layout` or raw control character appears in the output.
2. A new test, `test_pending_transaction_prints_the_command_that_applies_it`:
   - `--plan` after a stage prints the stage's digest, and running the printed command exits 0.
   - After the source checkout moves, the printed command carries `--to` and completes, while `--apply` without `--to` still exits 2.
   - A tampered receipt prints no command, and `--plan` still exits 0.

Run: `python -B dev/tools/test_graph.py run --files tests/test_upgrade_layout_migration.py`, then `test_graph.py select BASE HEAD` for any other affected file.

**Temporary checks** (results go in the closeout):
- **Bytecode.** In a fresh clone, with `PYTHONDONTWRITEBYTECODE` unset, `git status --porcelain --untracked-files=all --ignored=matching` prints nothing after `scaffold.py --manifest` and after `verify_integrity.py`.
- **Replay.** Replay modflow_tools at `71d66b79` against this branch. The target is that no step needs a command the tool did not print.

**Not planned:** Windows, so path quoting there stays unchecked, and a whole suite.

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

## Code review -- <reviewer> -- <YYYY-MM-DD>

One review of the code, in the same form. Does every new or changed public function carry a `Promises:` block, and is any function or method called from outside its module, file or class (not counting tests) still named private?

Compare the symbols actually added with the planned symbols list. For each
unplanned symbol, make the same comparison using shared words and, where the
architecture-review module is installed, code-shape leads from `--recommend`.
Record "planned symbols checked:" followed by the entries found, or "none".

## Implementation closeout -- <agent> -- <YYYY-MM-DD>

Whether it works, what was not done, and where each leftover went. Write each
leftover as `Remaining: <what>`, ending `Home: <issue, board row, proposal or
the Maintainer's quoted word>`. What changed and the checks run go in the commit
messages.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
