# Name the next step at each layout-migration refusal

**Author**: Claude (proposal author)
**Status**: awaiting-review
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (the scaffold engine is a high-risk surface); `dev/agent_collaboration.md` > "Review rules" (refusals in the upgrade path) and "Cairn Plain Language" rule 12; `dev/rules/testing.md`

## Decision summary

Make each refusal in the 0.11 folder-layout migration print the exact command that comes next, and stop Cairn's install commands from writing Python bytecode into the Cairn checkout. No check is removed or loosened: the upgrade accepts the same inputs, the person still types each receipt digest, and the apply step still refuses uncommitted edits. Four fixes for [#118](https://github.com/MSUHydrogeology/cairn/issues/118), in `install/_scaffold/upgrade.py`, the two install entry scripts and `install/UPGRADE.md`.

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
