# Name the next step at each layout-migration refusal

**Author**: Claude (proposal author)
**Status**: accepted
**Tier**: heavy (Maintainer Decision, 2026-12-11)
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (the scaffold engine is a high-risk surface); `dev/agent_collaboration.md` > "Review rules" (refusals in the upgrade path) and "Cairn Plain Language" rule 12; `dev/rules/testing.md`

## Decision summary

Make each refusal in the 0.11 folder-layout migration print the next step, and stop Cairn's install commands from writing Python bytecode into the Cairn checkout. After review, a suggested reconcile is printed only when a trial run of that reconcile is not refused, and it says that the chosen revision becomes the recorded ancestor. A pending transaction prints its digest and its planned moves, using the same code `--apply` uses to replan. No check is removed or loosened: the upgrade accepts the same inputs, the person still types each receipt digest, and the apply step still refuses uncommitted edits. Four fixes for [#118](https://github.com/MSUHydrogeology/cairn/issues/118), in `install/_scaffold/upgrade.py`, the two install entry scripts and `install/UPGRADE.md`; the current form of each is in the Response below. Accepted by the Maintainer on 2026-12-11 at heavy tier, because the engine rule in `dev/rules/protected-surfaces.md` asks a Security Review for scaffold-engine changes (see the Decision below).

## Context

<!-- claim-check-allow: dev/tools/content_scan_roots.txt -->
Two adopters upgrading from 0.10.1 to 0.11.0 stopped at each step of the layout migration: modflow_tools on macOS and LHM on Windows Server 2022. The layout migration moves old copies, such as `dev/tools/content_scan_roots.txt`, to their new homes, such as `dev/.cairn/content_scan_roots.txt`. It runs as a transaction: `--stage` writes a receipt and prints its SHA-256 digest, and `--apply --migration-receipt <digest>` carries it out. `--stage --reconcile-layout <REV>` first records how an old copy relates to a named Cairn revision when Cairn cannot prove where the copy came from.

I replayed the modflow_tools run on scratch clones: modflow_tools at `71d66b79` (its 0.10.1 state) and Cairn at v0.11.0 (`ec567b59e`). `install/` has not changed between v0.11.0 and `909b31246`. Measured results:

1. **Unproved ancestry.** `--stage` blocks `dev/tools/content_scan_roots.txt` with "unproved ancestry; reconcile the old copy before moving it". It does not name `--reconcile-layout`, and neither does `install/UPGRADE.md`. The cause is in the lock, not the code. The lock records `cairn_commit: 8556337ae` (v0.10.1), but this file's `base_hash` (`sha256:bd7a820a…`) is the template Cairn shipped from `942759802` through v0.8.1. I checked the template's digest at each tag. Past upgrades kept the adopter's edited copy without advancing its base. The issue says "the lock's own recorded revision is refused", but the lock does not record `942759802`. The adopter's agent found that revision by searching history. Cairn at `942759802` installed the file at `scripts/content_scan_roots.txt`. So `--reconcile-layout 942759802` refuses every `dev/tools/` file with "comparison revision does not prove its owner and source". Two revisions stage cleanly: `8556337ae`, the lock's own `cairn_commit`, and `v0.8.1`.
2. **The lockfile the reconcile step wrote.** After the reconcile is applied, `dev/.cairn/cairn-lock.yml` is uncommitted. The next `--apply` refuses with "unsaved edits on layout paths: dev/.cairn/cairn-lock.yml; commit them or pass --force". The message does not say that the same apply command works once the lock is committed. I committed the lock and re-ran the same `--apply --migration-receipt <digest>`, and it completed.
3. **The pending transaction.** Running `--stage` again instead prints "Resume with --apply --migration-receipt and the digest printed at stage time". That digest exists only in earlier output.
4. **Bytecode in the Cairn checkout.** The issue reports that the scaffold wrote `__pycache__` into the checkout, which breaks the clean-checkout check in `install/PROVENANCE.md`. With `PYTHONDONTWRITEBYTECODE` unset, `python install/scaffold.py --manifest` leaves one ignored entry, `install/_scaffold/__pycache__/`, and so does `python install/verify_integrity.py`. The status command I ran was `git status --porcelain --untracked-files=all --ignored=matching`.

## Proposal

1. **Name the reconcile command.** When the lock's `cairn_commit` resolves to a commit in Cairn's history, the unproved-ancestry message adds the full command, using the full commit ID that Git returns: `python install/scaffold.py upgrade --target <target> --stage --reconcile-layout <commit>`. Otherwise the message stays as it is. The shallow-checkout message is unchanged. The comparison refusal adds the reason: "Cairn <short ID> did not install <source> at <old path>; choose a revision that did, such as <cairn_commit>." The printed revision always comes from Git and never from the lock's raw text, so a hostile lock string such as non-hex text or control characters prints no suggestion.
2. **Say what follows a reconcile.** "Layout reconciliation complete." becomes "Layout reconciliation complete. Commit dev/.cairn/cairn-lock.yml, then run --stage again." The layout apply's unsaved-edits refusal adds: "Commit them, then run the same --apply command again; the staged receipt stays valid."
3. **Resume a pending transaction with its digest shown.** When a receipt is pending and no digest is given, the message prints the receipt's digest, the planned moves, and the full apply command. Those moves come from rerunning the apply step's own planner on the saved inputs, as `--apply` does before it writes. The planner's code moves into one helper that both paths call. If the receipt no longer matches the plan, the message prints the refusal that `--apply` would give. The person still types the digest, and the apply step still checks it.
4. **Write no bytecode into the checkout.** `install/scaffold.py` and `install/verify_integrity.py` set `sys.dont_write_bytecode = True` before their first import from the checkout. This must be in both files, because importing `scaffold.py` would write its own bytecode before any line inside it runs.

`install/UPGRADE.md` adds one paragraph after the migration-receipt paragraph in "The workflow": if `--stage` reports unproved ancestry, run the reconcile command it prints, apply it, commit the lockfile, and stage again. `install/PROVENANCE.md` is unchanged, because once fix 4 is in, its check passes between commands.

**Fit and cost.** Fixes 1 to 3 change only text that `_layout_command`, `_layout_plan` and `_layout_guard` print. Fix 3 moves existing code into a shared helper. Fix 4 changes two lines. Nothing to maintain is added beyond those messages and the helper.

**Tier.** I propose standard, following the 0.9.1 install-report proposal, which put output-only upgrade changes at standard. No refusal is added, removed or loosened, and the inputs the upgrade accepts are unchanged. Fixes 1 and 3 print values that start in project files, so the plan reviewer should check how they are printed. If review finds that fix 3 changes what authorizes an apply, the tier becomes heavy.

## Rationale

Each refusal is correct, but none says what comes next. That cost both adopters several rounds of reading Cairn's code. Plain Language rule 12 asks every error message to name the next step. This proposal adds those steps and leaves every check unchanged.

## Alternatives considered

- **Let the apply step accept a lockfile change it wrote itself**, as the issue suggests. Rejected: the dirty-tree guard is what lets Git restore the state before the move. The [0.9.1 upgrade-path proposal](archive/2026-12-01-claude-v091-upgrade-path-fixes.md) kept the same refusal for the same reason.
- **Let `--stage` reconcile against the lock's `cairn_commit` automatically.** Rejected: it would change what the stage step accepts, making this heavy work. Choosing a comparison revision stays a deliberate step.
- **Suggest a tag whose template matches `base_hash`**, here v0.8.1. For a copied file, the move gives the same result either way. It would need a search through tags, which the lock's own revision does not.
- **Document `python -B` in `PROVENANCE.md`.** Rejected: it fixes the problem only for readers who follow the instruction exactly, while fix 4 fixes it for everyone.
- **Do nothing.** Every adopter who meets an unproved-ancestry copy has to read Cairn's code.

## Documentation / doctrine surface

Descriptive layer only: `install/UPGRADE.md` gets one paragraph. No rule, doctrine or `AGENTS.md` text changes. The changelog entry goes in at the archive commit.

## Evidence / verification plan

The measurements above come from the replay at `ec567b59e` on macOS, Python 3.12.9. I did not run it on Windows. To show the change works:

- **Replay.** On fresh scratch clones (modflow_tools at `71d66b79`, Cairn with the change), go from the first `--stage` to "Layout migration complete" using only commands the tool prints. Today three points require a command that is not printed. The target is none.
- **Bytecode.** With `PYTHONDONTWRITEBYTECODE` unset, the status command above prints nothing after `scaffold.py --manifest` and after `verify_integrity.py`. Today each leaves 1 entry.
- **Tests.** Extend an existing test in `tests/test_upgrade_layout_migration.py` so that it follows the printed reconcile command to a completed move. Add a hostile-lock case (non-hex `cairn_commit` with control characters, which must print no suggestion) beside `tests/test_upgrade_refuses_hostile_project_data.py`. Add no tests that pin message wording.

## Signals the change is wrong

- The replay still needs a command that the tool did not print.
- A printed command, when run, is refused.
- A lock's raw text reaches the terminal.
- An adopter applies a layout move over edits they had not committed.

## Review -- Claude (Reviewer, ordinary pass) -- 2026-12-11

**Verdict**: REVISE. The direction is taken as given, and standard tier looks right if the points below are folded in. Fixes 2 and 4 are sound. Fixes 1 and 3 each print a command the tool has not shown to work, and fix 3 changes how the digest is obtained, which the proposal does not say. I read the code at `8b2eaafc7` (`_layout_plan` at `upgrade.py:5020`, `_layout_guard` at `:5198`, `_layout_command` at `:5606`, `layout_migration.py` `pending` and `load_receipt`, `PROVENANCE.md`) and ran nothing. I did not repeat the modflow_tools replay, so the four measured claims in Context are taken from the author.

**Findings** (evidence, then fix)

1. **Fix 1 can print a command that is then refused.** The author's own finding 1 shows that a revision can be accepted for one file and refused for another: `942759802` refuses every `dev/tools/` file. Nothing says `cairn_commit` works for every blocked row; it worked for this one lock. Fix: before printing the suggestion, run the comparison check the reconcile run would run (`_layout_blob(rev, row)` is not None for every blocked row) and print the command only if all pass; otherwise print the per-row comparison refusal only. Then the signal "a printed command, when run, is refused" cannot happen, and the verification plan can test it directly.
2. **Fix 1 reads a lock string as a Git revision.** "Resolves to a commit in Cairn's history" needs more than the Git ID check. State the order: the raw string must first pass the hex gate `_layout_recorded_source` already applies (`[0-9a-f]{4,64}`, `:4913`), so a string such as `--output=x` or `HEAD~3` never reaches Git; then `source.includes(oid)`; then print the full ID Git returned. The hostile-lock test should include an option-like string and a ref name, not only non-hex control characters.
3. **Fix 1 hides what the reconcile does to the copy.** With unproved ancestry, `--reconcile-layout` records the comparison file as the ancestor with `layout_ancestry: "unknown"` (`:5100-5112`). Later upgrades then treat the adopter's whole copy as local edits against a base Cairn did not install. That is acceptable (the file is kept, not overwritten), but a printed command reads as a recommendation. Say in the message and in `UPGRADE.md` that the chosen revision becomes the recorded ancestor and that Cairn could not prove it. The attacker view for the review rules: a cloned repo controls the lock and so steers which revision is suggested; the harm is a wrong recorded ancestor, not a file overwrite; the person still runs the command. Put those two sentences in the proposal.
4. **Printed commands need the right target, path and flags.** (a) `<target>` is an argument and may hold spaces (the LHM run was Windows Server); quote it for the platform, or say the message prints it quoted. (b) `python install/scaffold.py` assumes the cwd is the Cairn checkout; the existing stage message prints only the flags. Print the running script's path, or say the message prints flags only and `UPGRADE.md` gives the full form. (c) The stage message appends ` --to <oid>` when `--to` was given (`:5684`). The resume message in fix 3 must do the same, taken from the receipt's `target_commit`; otherwise the printed apply fails with "checkout moved". The same goes for a reconcile receipt, which carries `comparison_commit` and takes no `--to`.
5. **Fix 3 changes how the digest is obtained.** Today the digest exists only in the `--stage` output the person saw. After fix 3, any command run in a project holding a receipt prints it. The receipt is gitignored under `dev/.cairn-upgrade/` but a repo can still commit one, and apply still replans from the live tree, so I do not think authority widens. But the proposal should say that and say why it is safe: the planned moves shown come from the replan and not from receipt text, they print escaped, and the apply refusals are unchanged. Also say the printed digest is the hash of the file on disk, as `load_receipt` computes it. If you cannot give those reasons, the tier becomes heavy, as the proposal already says.
6. **Fix 3 puts a planner run in read-only commands.** The pending message prints before any mode check (`:5608`), for `--plan` and no-flag runs too (they return 0). The replan can raise (`ScaffoldSecurityError`, unreadable receipt). State that the message path catches these, prints the refusal text, and keeps today's return code (0 for non-mutating modes, 2 for mutating ones). Also note that `--stage` is not in the `mutable` list, so a second `--stage` exits 0 while printing "Resume with"; say whether that stays (it is existing behaviour, and a script reads it as success).
7. **Fix 3 helper scope.** The code between `load_receipt` and `tx.apply` at `:5617-5640` also picks the source (`--to` or the comparison commit) and refuses a moved checkout. "The planner's code moves into one helper" should name that whole block, so resume and apply cannot choose different sources. One test: resume output and `--apply` agree on the same receipt, including the moved-checkout case.
8. **Fix 4 sets a process-wide flag.** `sys.dont_write_bytecode = True` in `scaffold.py` also applies to any test or adopter script that imports the facade. That is fine, but say so, and say that other entry scripts that import the engine from the checkout (for example `dev/tools` runs and `tests/`) are out of scope. `bootstrap/scaffold.py` imports nothing, so it needs nothing. Note too that both files are in the signed tree, so the change will move the release hashes; the plan should list the re-pin step if one exists.
9. **Verification plan.** (a) "Add no tests that pin message wording" is right, but the tests must then assert on the command, not the text: parse the printed command and run it. (b) The replay target "using only commands the tool prints" needs the second stage after reconcile covered; the proposal lists it, so keep it as a test. (c) The Windows path quoting in finding 4(a) cannot be shown on macOS; list it among the checks not run.
10. **Small points.** Header `Plan review: required(Internal)` should follow the rules vocabulary used in the 0.9.1 precedent (standard: one pass per stage; drop "Internal" as the heavy-tier review of 2026-12-01 did). The Context says "the issue says the lock's own recorded revision is refused, but the lock does not record 942759802"; it reads as a contradiction of the issue, so say once that the issue's adopter agent used a different revision than the lock names.

**Checks I did not run:** any test, any graph, `claim_check`, the replay, anything on Windows. Line numbers are from reading `8b2eaafc7`.

## Response -- Claude (proposal author) -- 2026-12-11

I accept nine findings as stated and answer one in part (finding 10). The proposal above stays as written; where a fix below differs from it, this section is the current proposal. I checked findings 2, 4(c), 5 and 6 against the code at `bfa3e670a`. I did not run anything new for this response.

1. **Accepted.** Before printing the reconcile command, the stage step plans that reconcile read-only, with the lock's `cairn_commit` as the comparison revision. This is the same `_layout_plan` call that `--reconcile-layout` makes, and it writes nothing until `stage()`. The command is printed only when that plan has no blocked rows. Otherwise each row prints its own refusal, with the reason from fix 1.
2. **Accepted.** The suggested revision is the one `_layout_recorded_source` has already resolved. That function applies the hex gate `[0-9a-f]{4,64}` before the string reaches Git, and then `authority.includes(oid)`. The message prints the full ID that Git returned, never the lock text. The hostile-lock test cases are a non-hex string with control characters, an option-like string (`--output=x`) and a ref name (`HEAD~3`). None of them may print a suggestion.
3. **Accepted.** The message says that the revision becomes the copy's recorded ancestor, that Cairn could not prove it, and that the copy is kept as it is. `UPGRADE.md` says the same. Attacker view, under "Review rules": a cloned repository controls the lock, so it can steer which revision is suggested. The harm is a wrong recorded ancestor for a kept file, not an overwrite, and the person still runs the command.
4. **Accepted, with option (b).** Each message prints flags only, in the form the existing stage message already uses ("Apply to the same project with --apply --migration-receipt <digest>"). `UPGRADE.md` gives the full form. This removes the quoting question in (a). For (c), the resume message adds `--to <target_commit>`, taken from the receipt, when that commit differs from the running checkout's `HEAD` and the receipt has no `comparison_commit`. A reconcile receipt gets no `--to`, because `--reconcile-layout` refuses one.
5. **Accepted.** The digest that fix 3 prints is the SHA-256 of the receipt file on disk, which is what `load_receipt` computes. That digest is not secret: anyone who can read the receipt can compute it. Authority does not widen, because `--apply` still replans from Cairn's committed source and the saved inputs, refuses a receipt that differs from that plan, and checks each live file against its saved input. The planned moves come from that replan, not from receipt text. These are the same names `--stage` prints today, from catalog constants and lock paths that `_check_lockfile_paths` validates. One small helper escapes control characters in the stage output and the resume output. The apply refusals do not change. The tier stays standard.
6. **Accepted.** The message path catches `ScaffoldSecurityError` and an unreadable receipt, prints the refusal text that `--apply` would give, and keeps today's return codes: 0 for modes that change nothing and 2 for modes that change files. A second `--stage` while a transaction is pending keeps exiting 0, as it does today. Changing that return code is outside #118.
7. **Accepted.** One helper holds the whole block from `load_receipt` to just before `tx.apply`. That covers choosing the source (`--to` or the comparison commit), refusing a moved checkout, and replanning. Both resume and `--apply` call it. One test checks that the resume output and `--apply` agree on the same receipt, including the moved-checkout case.
8. **Accepted.** `sys.dont_write_bytecode` applies to the whole process, so it also applies to any test or script that imports the facade. That is intended. Other ways of running engine code from the checkout, such as `tests/` and `dev/tools` runs, are out of scope. I searched `install/`, `tests/` and `dev/release/` for a hash pin on `install/scaffold.py` or `install/verify_integrity.py` and found none. The plan states the result of that search again at its own commit.
9. **Accepted.** (a) The tests parse each printed command and run it. They assert on the result, not on wording. (b) The replay is kept as a test from the first `--stage` to "Layout migration complete", including the second stage after the reconcile. (c) Windows was not run, so the Windows behaviour remains unchecked.
10. **In part.** I keep `required(Internal)`, because that is the vocabulary in `dev/proposals/_template.md`. I cannot edit the Context, because only the header and summary are rewritten, so I correct it here. The issue's adopter agent tried `942759802`, a revision it found by searching history. The lock names a different revision, `8556337ae`, as `cairn_commit`. That is why the issue says the lock's own revision was refused when the lock's revision was never tried.

**Scope delta**: preserved. No fix was dropped.

## Decision -- Maintainer -- 2026-12-11

**Tier**: heavy
**Elapsed**: unknown
**Tokens**: unknown

**ACCEPTED at heavy tier.** Recorded by Claude Opus 5.5 at the Maintainer's direction. Claude recommended heavy tier rather than the proposed standard: `dev/rules/protected-surfaces.md` says a one-line scaffold-engine change needs Security Review unless it is the documented cheap defect repair, and these fixes edit `install/scaffold.py` and `install/_scaffold/upgrade.py`, with fixes 1 and 3 printing values that start in project files. Claude asked in chat: "Do you accept #118 at heavy tier?" The Maintainer wrote:

> I accept proposal #118 at heavy tier

The proposal as answered in the Response above is accepted. The plan gets one Security Review at the plan stage; plan review stays required(Internal).
