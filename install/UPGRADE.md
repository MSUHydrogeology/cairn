# Upgrade a Cairn installation

<!-- promises: Explains how adopters stage, review and apply an upgrade while preserving project-owned customizations, including their boards, model assignments, and portable sweep policies. Explains how to check and refresh existing opt-in intent hooks after the layout move. It also names the order of the hooks check, the full file list, the old skills link and the moved rules table. Says what a project using the test graph changes after the upgrade. -->

Cairn stages an upgrade for you to review before it changes your project. It merges upstream changes with your local edits and keeps the sections you filled in. Review both conflicts and cleanly merged text. A clean merge tells you how the text fit together. You still decide whether the new instructions agree with your project's rules.

| Version already installed | Upgrade route |
| --- | --- |
| v0.8.0 or v0.8.1 | Move the documentation plan first under [the v0.10.1 guide](https://github.com/MSUHydrogeology/cairn/blob/v0.10.1/install/UPGRADE.md#moving-the-documentation-plan-into-dev), which still has the move. Then read [the v0.8 checks](#checks-for-projects-installed-with-v08) and follow [the workflow](#the-workflow). The v0.8 layout is already in place. |
| v0.9.0 or v0.9.1 | Follow [the workflow](#the-workflow) directly. If your documentation plan is still at `docs/DOCUMENTATION_PLAN.md`, move it first under [the v0.10.1 guide](https://github.com/MSUHydrogeology/cairn/blob/v0.10.1/install/UPGRADE.md#moving-the-documentation-plan-into-dev). |
| v0.10.0 or v0.10.1 | Follow [the workflow](#the-workflow). If staging prints a layout receipt, apply the layout migration before staging the ordinary upgrade. |
| v0.7.x | Use the [v0.9.1 upgrade guide](https://github.com/MSUHydrogeology/cairn/blob/v0.9.1/install/UPGRADE.md) first. It covers the move from the v0.7 layout. |
| Earlier than v0.7 | Use the upgrade guide at the tag for the next release that supports your installed version. Repeat until you reach a supported starting version above. |

For recovery and exceptions, see [the reference](#upgrade-reference).

## The workflow

Before running an upgrade from a release checkout, have the Maintainer select the stable tag and either the ordinary or optional stronger verification route in [`PROVENANCE.md`](PROVENANCE.md). The ordinary route needs no signer or waiver; it trusts the official distribution channel and records that assurance limit. The Maintainer may authorize an agent to run the upgrade under the project's rules. A failed check on the signature-verified route is a stop; it never falls back to the ordinary route.

For this route's short-commit record, run the commands from the selected verified checkout (or pass it as `--cairn-root`) and omit `--to`. `--to` selects a ref from within a different source checkout and records that requested ref in `cairn_commit`; a tag name will not satisfy the required full-commit-prefix comparison.

For `issue-capture`, keep the project's forms and label manifest. If they are missing, copy the matching starters from the release as the issue-capture guide describes. To manage labels, follow that guide and run `install/labels.py` from a Cairn release with the project as the target. The preview reads remote labels. It makes no changes.

**Grouped project tools.** Change automation to call `python dev/tools/prose.py` with `claims`, `links`, `snippets`, `diff` or `replace`. Check model choices with `python dev/tools/session.py check-models`. Upgrade keeps custom claim commands. Run a custom check separately when the combined prose check reports it. Read old invocation warnings and check project scripts and hooks before using `--remove-retired`. That step keeps local edits and waits for replacements before removing unchanged released tools.

If the project uses Cairn's optional Git hooks, check them before the first commit. [Refresh intent hooks](#refresh-intent-hooks) explains how to inspect and correct an old hook call. Commit the project state you intend to keep before applying an upgrade.

```
python install/scaffold.py upgrade --target <repo> --plan     # 1. inspect
python install/scaffold.py upgrade --target <repo> --stage    # 2. stage
#    ... review dev/.cairn-upgrade/, resolve any conflict markers ...
python install/scaffold.py upgrade --target <repo> --apply    # 3. apply
python install/verify_integrity.py --target <repo>            # 4. verify
```

If `--stage` prints `Apply to the same project with --apply --migration-receipt`, review the listed layout moves. Run the apply command above with `--migration-receipt <digest>`, using the exact digest it printed and the same source and target. When the tool says `Layout migration complete`, run `--stage` again. Review the ordinary upgrade, then apply and verify it.

If `--stage` reports unproved ancestry and prints `--stage --reconcile-layout`, run the stage command above with the printed `--reconcile-layout <commit>`. Reconciliation keeps each old copy as it is. It records the named revision as the ancestor for each copy whose ancestry Cairn could not prove. Apply the reconciliation with the receipt it prints, commit `dev/.cairn/cairn-lock.yml`, then run `--stage` again to stage the moves.

If your project already has the portable sweep policy at `portable_security_policy.json` in `dev/tools/` or `scripts/`, the upgrade moves it, and the four other settings files the content-security and sweeps modules keep (`content_scan_allowlist.txt`, `content_scan_residuals.txt`, `content_scan_roots.txt`, `prose_roots.txt`), to `dev/.cairn/`. Ordinary stage and apply keep your edits to each, and keep the policy's bytes. New installations start with an empty exception list. Review the entries in an older policy and remove any your project does not need.

* If `--plan` or `--stage` reports a folder where a tracked file belongs, move the folder aside, restore the regular file and stage again.
* If `--stage` stops on an occupied new destination, follow [the new-file collision instructions](#new-core-like-files-and-skills-added-upstream).
* If `--plan` lists review-only files, merge each by hand from `dev/.cairn-upgrade/review-only/`, then run `--apply --ack-review-only`.
* If the project still has `docs/DOCUMENTATION_PLAN.md`, the report says so. This release no longer makes that move: move the file first under [the v0.10.1 guide](https://github.com/MSUHydrogeology/cairn/blob/v0.10.1/install/UPGRADE.md#moving-the-documentation-plan-into-dev). This can apply after an earlier v0.9 upgrade too.
* When upgrading to v0.9 or later, [update your development board](#updating-your-development-board) as part of reviewing the upgrade.
* If you edited a tracked file in place, record it with `upgrade --finalize <path>`; see "Recording an edit you made".

After integrity verification succeeds, record the selected release in the message of the same target Git commit that contains the applied changes and lockfile update. Use the exact one-line format and pre-commit comparison, post-commit `git show` read-back, lockfile version and short-commit-prefix checks in [`PROVENANCE.md`](PROVENANCE.md#record-the-selection-in-the-target-repository). Do not hand-edit the lockfile. Missing target Git history or a missing lockfile change leaves this release-record criterion incomplete; existing archive and prerelease upgrade support remains available without this route's assurance.

For the full report, [staging directory and recovery commands](#what-each-command-does), see the reference below. If verification fails, resolve the named problem before committing the upgrade.

Present each new Onboarding item `--apply` names to the Maintainer. When an item lists optional modules, present them using the [optional module guidance below](#what-each-command-does). Then show the Maintainer the files `--apply` listed as still naming a moved or retired Cairn path, and fix the ones they choose. Use the new path or the replacement shown, or remove the reference.

## Updating your development board

When you upgrade to v0.9 or later, bring the current-release table and completion guidance in your existing `dev/PLANNING.md` up to date. The upgrade merges the template with your project board. Review the result against your original and keep all work rows, record links, Maintainer waits and onboarding tasks. Resolve any board conflict during the normal upgrade review.

If the current-release table has three columns, rename `Work` to `Item` and `Next step` to `Next`. Keep `Record` and add `Step` as the first column. Fill it in where release work needs an order. Keep later-release tables as they are.

Update the board's completion guidance to say that the archive commit also marks the row `done` and points to the archived record. Keep the completed row visible until the next release cut, then use the existing removal checks. See the [board template](../templates/core/dev/PLANNING.md#current-release) for the new layout.

## Upgrade reference

Use the workflow above when the upgrade table directs you to it. The sections below apply when a report or your existing installation calls for them.

### What each command does

* **`--plan`** is **strictly read-only**: it classifies every tracked file (clean / conflict / slot-removed / review-only / verbatim-* / up-to-date), lists available unselected modules (opt-in only) and modules removed upstream, and prints any flags. It writes **nothing**. When a file's new template adds a slot that neither your file nor the saved old template has, `--plan` and `--stage` (not `--apply`) print a `[new slot] <file>: <names>` line for it: fill the slot or write `N/A: <reason>`. They print none for a file that is new in the upgrade, for a tree with no saved old template (`review-only`), for a file that needs a token value, or for a slot you renamed after filling it (that file is flagged `slot-removed` instead). Every note the report prints shows non-ASCII and control characters as escapes, and a `[new slot]` line names at most ten slots, then counts the rest. Before adopting optional modules, use the plan's complete unselected list, the installed module inventory and descriptions in the exact Cairn source supplied for this upgrade (start with `install/BOOTSTRAP.md` and the relevant `templates/modules/` guidance). Explain each module's purpose and concrete known costs, marking unknown costs unknown, and ask the Maintainer which, if any, to adopt. On a yes for a named module use `upgrade --adopt-module <name>`; a no leaves it unselected. Existing safety, collision and provenance checks still apply. The plan writes nothing, activates no functionality and grants no credential access. Applying an upgrade separately adds new unconditional core and skills files; additions to selected modules follow their existing selection.
* **`--stage`** writes the merged/updated results into the **ephemeral** `dev/.cairn-upgrade/` staging directory (auto-seeded into your `.gitignore`) along with stage metadata. Originals are untouched. Open the staged files, resolve any `<<<<<<< ours … >>>>>>> theirs` conflict markers by hand.

  **Keep your board and model assignments.** If the upgrade stages your customized `dev/PLANNING.md` or filled model-selection mapping, you can copy the corresponding original into the staged `files/` tree to keep it byte for byte. The upgraded collaboration and model-selection guides carry the new rules and tier descriptions. Add frontier to your mapping only if your team uses it.

  A merge without conflict markers only means the text was placed cleanly; it does not show that the local and upstream rules agree. Compare each staged result with its upstream change and the relevant local policy. Resolve any disagreement before `--apply`. This is a manual review: upgrade does not detect or enforce agreement in meaning.

  **What's in the staging directory** — review and edit only the first:
  * `files/` — **the merged result** (your customizations + the upstream changes). This is what you review, resolve conflicts in, and apply.
  * `review-only/` — for each **review-only** file (a customized file with no recoverable base — e.g. an `--init-lock` migrated tree — or a tracked file missing on disk), the upstream version (`<dst>.theirs`) alongside your current copy (`<dst>.ours`, omitted when the file is missing) so you can merge the change **by hand** into the original. These never merge automatically and `--apply` never swaps them; they record the work you still owe.
  * `new-base/` — the upstream templates that will become the **next base-cache** after `--apply`. Reference only; do **not** edit these.
  * `recovery-base/` — raw upstream templates for review-only files whose saved ancestor is missing or invalid. These are installed at a separate cache path only after manual reconciliation and `--apply --ack-review-only`; the original cache stays in place as evidence.
  * `stage-metadata.json` — the stage record `--apply` checks against the safety contract. Machine-owned; do not edit.
* **`--apply`** swaps the resolved staged files into place and cleans the staging directory — but only under a **safety contract**: the stage must have been produced from the current lockfile (same tokens + roster), the originals must be unchanged since `--stage`, **no conflict markers may remain**, and **no review-only file may be left unreconciled**. A tree with markers, or with outstanding review-only files, is never applied — only a resolved tree advances the lockfile.

  **A folder where a tracked file belongs.** If `--plan` or `--stage` reports a directory at a tracked file path, Cairn preserves it and blocks the whole apply. This includes folders with nested adopter files; the folder is not a missing file, an addition to adopt, or a review-only file. Move the directory to a safe location, restore the tracked regular file, then run `--stage` again. Permanently leaving a mergeable tracked file absent is not a recovery choice. Apply also checks for a folder that appeared after staging; `--force` and `--ack-review-only` do not bypass either block. A stage that recorded a directory stays blocked even if the live path is later repaired: resolve it and make a fresh stage. Symlink and containment refusals remain in force before directory handling. These checks cover changes observed at each command boundary, not arbitrary concurrent filesystem changes after a check.

  **The edit check.** Before it swaps anything, `--apply` asks whether any file it would overwrite has changes you have not committed, staged or not, and if one does it stops and names the files (exit 1). Commit or set those edits aside, or pass `--force` to overwrite them; `--force` skips the check and runs no git. `--stage` runs the same check and only prints an `[advisory]` line. A bare `--finalize` runs it over the files it is about to hash plus the lockfile it rewrites, so an edit to a file finalize does not hash (a living-state note such as `dev/NEXT_SESSION.md`) does not stop it, and the scoped form (`--finalize <path>`) skips it. The check asks git for the index and the last commit and reads each file itself, so it runs no program your repository's git settings name (a file-system monitor, a clean filter, a text converter, a hook). With no `.git` folder at or above the project, or no git that can be started before the worktree is confirmed, there is no edit guard and the command goes on. A failed or unreadable check after worktree confirmation is different: apply and bare finalize stop before writing when configuration, HEAD, or any later index/comparison group cannot be checked. Use `--stage` to produce the review surface while resolving the problem; it prints an advisory and does not apply files. The existing explicit `--force` option still bypasses the edit check.

  Git reads use Cairn's fixed helper, not a helper or command supplied by the project. The helper uses an explicit child environment, closed standard input, a neutral working directory, bounded output and time, and revalidates the selected Git executable before launch. Object-reading commands require Git 2.45.0 or later, where lazy fetching can be disabled reliably. Older Git may answer the fixed version, metadata, configuration and index-discovery forms; Cairn does not ask it to read an object or fetch a missing one. If the check needs object data below that floor, it cannot establish its answer.

  *What it can get wrong.* It can call a file edited that git calls clean: one a clean filter rewrites, a tracked link, a checkout set to CRLF line endings only by `.gitattributes`, or a file marked skip-worktree or assume-unchanged (the check compares the file's bytes with the index; reasoned, not measured). It can call a file unchanged that git calls modified: a name written in another letter case on a case-insensitive disk reads as untracked, and where `core.autocrlf=true` or `core.eol=crlf` is set, **an edit that changes only line endings counts as unchanged**.

  *When it cannot tell.* If git is a partial clone and older than 2.45.0, a treeless clone, a repository git refuses (another owner, a bare repository), a damaged or empty `.git` folder with no valid repository above it, or slower than 10 seconds, the check says it could not tell. `--apply` and a bare `--finalize` then stop, print the reason and name `--force`; `--stage` completes and prints the advisory.

  **The review-only gate.** `--apply` **fail-closes** (mirroring the conflict-marker gate) when review-only files remain, so a `--stage` → `--apply` cannot silently advance the lockfile while those files still owe manual reconciliation. Clean customized merges can apply automatically. After you have reconciled each `review-only/` pair into its original by hand, re-run `--apply --ack-review-only` to acknowledge the work and apply. That flag also lets you proceed while review-only work remains; those files are not merged or applied by Cairn, so reconcile them by hand before treating the upgrade as complete.

  Before a three-way merge, Cairn hashes the raw saved ancestor and checks it against the lockfile's `base_hash`; it then decodes and merges those same bytes. Missing, malformed, changed, unreadable or invalid-UTF-8 ancestors become review-only. Stage records the ancestor identity, expected digest and digest of the exact checked bytes. Apply checks them before writing and again immediately before each automatic destination write. If evidence changes during apply, that write and lockfile advancement stop; earlier unaffected writes may already have landed, and the stage plus original cache remain for inspection and a safe restage. Stop other writers to the project while applying; arbitrary concurrent writes between a check and a write are outside this boundary.

  If `--plan` lists files that differ only in line endings, Git converted saved ancestors or scripts when it checked your project out (`core.autocrlf`). Re-clone with `git clone -c core.autocrlf=false` and run `--plan` again; do not edit `dev/.cairn/base/`.

  The same applies to the Cairn checkout you run the upgrade from. On Windows, Git for Windows may set `core.autocrlf=true`, which gives Cairn's own helper folder `templates/skills/_lib/_git_read/` CRLF line endings. The upgrade then stops and prints: "Cairn's copy of templates/skills/_lib/_git_read/ has Windows line endings, so the installer cannot trust it. Git did this when it cloned Cairn with core.autocrlf=true. In the Cairn checkout run `git config core.autocrlf false`, delete that folder, and run `git checkout -- templates/skills/_lib/_git_read`. Then run this command again. A new clone made with `git clone -c core.autocrlf=false` also works." The cure is the one that message gives: change the setting, delete the folder, restore it from Git, and run the command again. Cairn's own repository now carries a `.gitattributes` file that keeps these files LF when you clone it fresh, so a new clone does not need the cure.

  For an invalid ancestor, keep the original cache untouched. Compare the `.ours` and `.theirs` pair, reconcile the original file by hand, then use `--apply --ack-review-only`. Cairn records the current file and sets the next ancestor to the upstream template in `recovery-base/`, at a distinct cache path. The bad cache remains at its old path as evidence. A matching digest is consistency evidence only: someone who can change both the lockfile and cache can change them together.
* **`verify_integrity` (step 4)** checks the tree you now have against the lockfile: it recomputes each recorded file's SHA-256 and exits non-zero on a mismatch. **Only a person following these steps runs it.** `--apply` does not call it and Cairn has no CI that does, so if you skip the step nothing notices. Run it from the Cairn folder you upgraded with, and point `--target` at your project.
* **The slot note.** After it has fixed its result and printed its report, `verify_integrity` prints a short advisory to stderr, every line starting `slot note:` (it does not run when the lockfile is missing, unparseable or records no files). It lists the slots in your project that still hold the placeholder text Cairn shipped (a *slot* is a section of a file that your project fills in), and it always includes a coverage line saying how many files it could check and why it could not check the rest. A note with no slots listed, plus its coverage line, means *none found among what it could check*, never *none exist*. The note never changes the result `verify_integrity` returns, and it reports state, not obligation: it does not say a slot is required. The note always writes to stderr. If whatever reads stderr has already gone away (`grep -q` and `head` do this), the note stops writing and the exit code is unchanged.
* **Known gap.** A placeholder that an upgrade rewords reads as filled: the note compares your slot with the base copy recorded for it, and after an upgrade the base copy holds the new wording while your slot still holds the old.

`--to <ref>` upgrades to a specific Cairn git ref **only when your Cairn source is a git checkout** carrying that ref; a packaged release (tarball / zip) can upgrade only to the currently-running Cairn tree.

The requested ref is resolved locally as a commit with Git's option terminator; Cairn does not fetch it or run a remote helper to make it available. If the ref or a needed object is absent from the local checkout, the upgrade refuses that target and leaves the project unchanged. Object reads still require Git 2.45.0 or later.

An explicit `--to <ref>` upgrade also blocks pending module-file additions; it will not add them to the target. To install a newly mapped file for a module you already selected, run the upgrade from the current target Cairn tree without `--to`, then review and apply the staged result there.

After upgrading, run `python dev/tools/session.py environment init` from each worktree root with the Python you want Cairn to use. Review the path it shows. To create a missing environment record, run the confirmation command it prints.

### Back out of an upgrade

Before apply, the original project files and lockfile are still in place. Keep the stage if you need to inspect or recover work you did there. Run `--stage` again after correcting the cause of a refusal.

Before starting the upgrade, commit the project state you intend to preserve. After apply, inspect the resulting Git changes before committing. To undo an already committed upgrade, revert that upgrade commit in your project and verify the restored tree with the Cairn release it was using. If apply stopped partway through, keep the stage and inspect the changed paths against that pre-upgrade commit before restoring anything. Preserve work created after the upgrade began.

## Checks for projects installed with v0.8

- If `.claude/skills` is a link to `.agents/skills`, remove the link, then run `python dev/tools/session.py session-start`. Leave a folder at `.claude/skills` in place.
- Before the first upgrade step that needs a commit, run `python dev/tools/intent.py hooks-status` in the project if you use Cairn's hooks. If an existing hook calls an old tool path, see the [hook recovery below](#refresh-intent-hooks). Do not leave a broken hook in place for the upgrade commit.
- If the documentation plan is still at `docs/DOCUMENTATION_PLAN.md`, move it first under [the v0.10.1 guide](https://github.com/MSUHydrogeology/cairn/blob/v0.10.1/install/UPGRADE.md#moving-the-documentation-plan-into-dev), where the move still exists. This release does not make it.
- Check the [moved rules table](#rules-that-moved-out-of-agentsmd-in-090) when reviewing local references to `AGENTS.md`. The installed `dev/agent_collaboration.md` owns review roles and the optional Maintainer-called External read. Keep your project-specific additions.

### Refresh intent hooks

Run `python dev/tools/intent.py hooks-status` again after the upgrade. Refresh a stale post-commit hook with `python dev/tools/intent.py install-hook --refresh` and a stale pre-commit hook with `python dev/tools/intent.py install-precommit --refresh`. Confirm the refreshed hooks report `installed`. If the tool reports `manual-review`, inspect the custom hook. Correct an old invocation to `python dev/tools/intent.py`, with the same arguments, through the hook framework's configuration if it manages the hook. Keep the project's interpreter and any other hook steps.

If `--plan` names refused old lock keys or `--apply` reports a setting with a pre-v0.8 path, run `python install/scaffold.py upgrade --target <repo> --heal-layout`, then commit the updated lockfile. If the command names an old path in `dev/.cairn/profile.yml`, change that line to the path it prints. `Nothing to heal.` means there is nothing to do.

### Rules that moved out of AGENTS.md in 0.9.0

Each section below kept its heading in `AGENTS.md`; its rules now live in the home named here. Each row was checked against the 0.8.1 and 0.9.0 `AGENTS.md`. Sections not listed did not move.

| Old `AGENTS.md` section (0.8) | Home in 0.9.0 |
| --- | --- |
| Lifecycle and records | `dev/agent_collaboration.md` > "Development lifecycle" |
| Review | `dev/agent_collaboration.md` > "Review rules", "Review and revise" and "The review sweep" |
| Roles | `OPERATOR.md` for operators; for developers, `dev/agent_collaboration.md` > "Developer entry" (session start), "Team roles" (the role frames and the model-tier rule), "Agent execution retries", "Session reflections and handoff" (the session-end routine), and `dev/reflections/README.md` > "Local development notes" (machine-specific setup) |
| Working tree and commits | `dev/agent_collaboration.md` > "Working tree and commits" and "Ordered remote actions" |
| Verification | `dev/agent_collaboration.md` > "Verification" |

## Moving Code Map to Architecture

If you selected `architecture-review`, change calls to `code_map.py` to `python -I dev/tools/architecture.py map` and keep the same options. The module now includes the Consumer guide and its commands. Your assessment and pass records stay in your project. Installing the module starts no pass.

Preview the upgrade. Review local edits to the previous launcher before retiring it. The normal `--remove-retired` step removes recognized unedited releases and reports edited copies for you to reconcile. Check scripts and automation for old command names before removing a copy.

Architecture and the test graph use the same source readers. If you already use `architecture-review` or `test-graph`, stage and apply the upgrade to add `dev/tools/_source_analysis/` and its lockfile records. If you adopt the second module later, it reuses those records. Review any locally modified tool files named by the preview. Carry forward needed parser changes to the shared readers before relying on them, then record your edits with `upgrade --finalize <path>`.

## Moving to the security toolset

Basic content scanning comes with every upgrade. The preview shows when it adds the scanner or supersedes an earlier removal request. Other duties come from the previous installation record. Projects with an additional security capability receive the bundle. The verification command still runs only selected checks with an admitted local check. A verifier-only project with none still reports `NOT_APPLICABLE`. The upgrade retains your settings and carries forward existing permissions and independent Security Review duties.

1. Run `upgrade --plan`. If it reports a disagreement about security duties, have the project's Maintainer reconcile the choices in `dev/.cairn/profile.yml`. The record supplies the previous duties. A content-only project can choose the bundle separately with `upgrade --adopt-module security` after the baseline upgrade.
2. Run `upgrade --stage`. Open the reported old guides if the staged `dev/modules/security.md` asks for reconciliation. Carry local instructions and independent review triggers into the appropriate sections of the staged guide. Resolve the conflict markers and review the entire result. Check local scripts, automation and governing instructions for old command names before retiring the files. In particular, the upgrade preserves your `security-verification` section in `AGENTS.md`. If it still calls `security_verification.py local`, update the command to `python -I dev/tools/security.py verify local` before removing the old tool. Keep the same checks and triggers.
3. Run `upgrade --apply`. When local instructions needed reconciliation, compute the SHA-256 of `dev/.cairn-upgrade/files/dev/modules/security.md` after reviewing it. Pass the 64 hexadecimal digits as `--security-guide-sha256 SHA256` with `--apply`. On macOS or Linux, `shasum -a 256` prints the digest. In PowerShell, use `Get-FileHash -Algorithm SHA256`. If a reviewed input changes, stage again and review the new copy.
4. Inspect and commit the successful upgrade. Run `upgrade --remove-retired` for untouched superseded files. Review any edited old tools and keep them until their callers and local instructions have moved. Verify the install and commit the retirement. If apply stopped before the replacement lock was written, follow the recovery under [Back out of an upgrade](#back-out-of-an-upgrade) before removing any old security files.

The calls now go through `python -I dev/tools/security.py`.

| Former entry | Subcommand |
| --- | --- |
| `content_scan.py` | `content` |
| `portable_security_sweeps.py` | `sweep` |
| `security_audit.py` | `audit` |
| `api_access_security.py` | `api` |
| `web_hosting_security.py` | `web` |
| `security_verification.py local` | `verify local` |

## Updating the test graph

If your project uses the test graph, check these after applying the upgrade.

- **Folder guards.** Upgrade leaves your tests alone. Replace every trailing-slash guard and its reason in the named test. For example, Cairn's `tests/contract/test_cairn_prefix_links.py` reads every Markdown template. Its `templates/` guard becomes `templates/**/*.md` and `templates/ — folder` becomes `templates/**/*.md — document`. Use `templates/**` for the entire collection. Use `inventory` when checking only which paths exist. Check the matches with `python dev/tools/test_graph.py coverage --current`. Fix old or malformed declarations before the graph can reuse or save a pass for that test.

- **Settings table.** The graph refuses a `[tool.test_graph]` table that still has Python's keys, such as `pytest_config`, `python_interpreter` or `canary`, at its top level. Run `python dev/tools/test_graph.py init --convert` once and commit `pyproject.toml`. It moves each key into its language's `[tool.test_graph.plugins.<name>]` entry, then converts the saved graph and keeps the original beside it. If it cannot move the keys itself, it writes nothing and prints the section to add.
- **First run.** The first run after the upgrade may report a changed environment and ask for `--new-environment`, and saved results go stale once.
- **Renamed commands.** `certify --release` is now `run --release`, `roster cert-files` is `roster release-files`, and pytest's `--graph-certification` is `--graph-release-launch`. `status` now exits 1 when a file is not green or accepted. `replay` no longer takes `--junit`. Change scripts that use the old forms.
- **Java and C.** Gson has no default jar any more: if your Java tests use it, set `CAIRN_GSON` or `gson` in the plugin table. C or C++ test code that calls `cairn_skip(why)` directly must pass the line as a second argument, or use `CAIRN_SKIP(why)`.
- **Moved code.** A script that imported from the graph's `languages/native.py` imports from `core/process.py` or `languages/launch.py`. A script that loaded `git_read.py` by path uses `tool_startup.load_git_reader`. `upgrade --remove-retired` removes unchanged old copies.

## Moving the architecture review into measurements

Starting in v0.10, the optional architecture review lives at `dev/measurement/architecture_review.md`. Preview the upgrade first. If it reports a recorded review at the old path, move your file with Git, update your own links, and record the move:

```text
git mv dev/architecture_review.md dev/measurement/architecture_review.md
python install/scaffold.py upgrade --target <repo> --record-move architecture-review
python install/verify_integrity.py --target <repo>
```

The recorder updates the install record and preserves its saved merge base when present. Your review stays byte-for-byte as you moved it. If the verifier reports edits you recognize, use `--finalize` with the new path to record them. Check your links and commit the move and lockfile before continuing. If both files exist, compare them and keep the review you want at the new path before retrying.

If you wrote an unregistered review at the old path, move your own file first and then use the [module adoption procedure](#adopting-a-hand-placed-module) if you want Cairn to manage it. A project without the module or an existing review has no move to make.

## Files Cairn stopped shipping

`--plan` lists retired files such as the old collaboration agreement, onboarding helper and next-session handoff. It reports three states:

```
retired, untouched        2: scripts/onboarding_activate.py, scripts/_onboarding/cli.py
retired, already deleted  1: dev/NEXT_SESSION.md
retired, kept             1: dev/collaboration_agreement.md
```

Read the reason on each kept file. Cairn keeps files it cannot prove to be unchanged, including local edits, links, folders and files whose original or cached template is missing or differs from your last commit.

When the report offers removal, run:

```
python install/scaffold.py upgrade --target <repo> --remove-retired
```

This removes only known, unchanged shipped copies that your last commit can restore with `git restore <path>`. It clears their lockfile records and Markdown caches, and clears records for files you already deleted. Commit the change and run `python install/verify_integrity.py --target <repo>`. If a retired record remains after an interrupted removal, run the removal again.

If you choose to remove a kept file, delete that file yourself and run `--remove-retired` or `--finalize <path>` to clear its record. If you keep your edit, record it with `--finalize <path>`. A bare finalize skips modified retired files even with `--force`. If the old fold-back record triggers `illegal living_state opt-out`, run `--remove-retired` or pass the fold-back file's path to `--finalize` explicitly.

Before removing an old collaboration agreement, find references to it. Carry your local rules and roster into `dev/agent_collaboration.md`, then [record the edit](#recording-an-edit-you-made). A local next-session note under `dev/reflections/` is no longer written or read by any routine; delete it if you have one. If you have loose files from the original onboarding helper, use the [tagged v0.9.1 guide](https://github.com/MSUHydrogeology/cairn/blob/v0.9.1/install/UPGRADE.md#files-cairn-stopped-shipping) to identify them before removing anything.

### Project-owned incident records

During plan review, check for old incident records even if the project never selected the tracker module. The work-intent hook could create its own record. Use the known names below and specific tracker paths named in the project's documentation or intent configuration as leads. The canonical configuration is `dev/.cairn/intent-config.json`, with `dev/intent-config.json` as its legacy location. The old setting is `incident_log_path`.

    dev/measurement/collision_log.md
    dev/measurement/incident_log.md
    dev/measurement/coordination_incidents.md
    dev/measurement/coordination_log.md
    dev/incident_log.md
    dev/coordination_log.md

Before opening a configuration file or a named document, use existing safe file operations to establish that it is a regular file inside the upgrade target with no links in any path component. Skip an external, linked, ambiguous or unverifiable source without opening it. Treat names from an eligible source as data. Discard outside and ambiguous names before probing them. For each remaining name check containment, link-free parents and a regular file without following links or reading record contents. Limit the check to those specific names.

List the actual eligible paths and recommend removing records the project no longer needs. For each path, ask the adopter whether this file is an obsolete tracker and whether to remove it. Skip the question when there are no eligible files. Leave declined files in place.

For each approved path use an existing project file operation only if it can recheck containment, link-free parents and the approved file's identity immediately at removal. Leave a replaced or unverifiable file for the adopter to handle. Approval applies only to that exact file. Keep project-owned records out of `--remove-retired`, which handles shipped copies.

`dev/tools/prune_intents.py` and `dev/tools/prune_reflections.py` are no longer shipped. For intents run `python dev/tools/intent.py prune --dry-run`, then without `--dry-run`; it keeps released pairs for 30 days (the old tool kept 24 hours) and never removes an unreleased claim; when it refuses because of a recent unreleased claim it prints that and exits 0, so a script should read the output, not the exit code. Reflections are pruned by `session-end --handoff` (14 days, no minimum number kept; add `--dry-run` to preview). `--remove-retired` removes an unmodified copy; a copy you edited stays and keeps its old rule.

## The two on-disk artifacts the install leaves

Installing (or upgrading) writes two **tracked** artifacts into your target's `dev/`:

* **`dev/.cairn/cairn-lock.yml`** — a machine lockfile (the *upgrade ancestor* + the install-side provenance record). It pins the Cairn version + commit, the resolved profile, the module roster, and **per file**: source, destination, the `verbatim` flag, the content hash as written, and the substituted token values. It is **tool-owned: regenerate-only — do not hand-edit.** (It is JSON-encoded, which is valid YAML, so it round-trips without any YAML library.)
* **`dev/.cairn/base/`** — a cache of the **raw** upstream templates for the mergeable `.md` files, exactly as they stood when installed. This is the merge's *base*, so the upgrade works under any distribution mode (git clone, release tarball, copied tree) — it never needs Cairn's git history. It is tracked and hidden; the lockfile lists every cached path
  + hash so it stays auditable. Verbatim scripts are **not** cached (they use a hash policy, below), which keeps the cache to just the mergeable set.

Lockfile paths keep the existing containment and relative-name rules. Cairn also refuses control and format characters, U+034F, and variation selectors in source, destination and cache paths; the same rule applies to recorded module names. This keeps invisible and terminal-active characters out of file operations. It also refuses some names used in legitimate writing systems, including contextual joiners and variation selectors, while allowing decomposed accents and visible non-Latin names. A refusal prints the value as an escape. If an older lockfile contains a newly refused name, do not edit the tool-owned lockfile by hand. Back up the project, move the affected installed file to its ordinary supported path when one exists, move `dev/.cairn/cairn-lock.yml` to a backup name, then run:

```
python install/scaffold.py upgrade --target <repo> --init-lock
```

This makes a migrated lockfile from Cairn's current install map; it cannot reconstruct token-substituted merge ancestors, so those files become review-only on later upgrades. Keep the old lockfile as evidence and check custom destinations separately, since `--init-lock` only recognizes paths in the install map.

## Recording an edit you made

On the official-release route, run the check before your first edit ([`PROVENANCE.md`](PROVENANCE.md#record-the-selection-in-the-target-repository)); this section is for what comes after.

After you fill a slot, or otherwise edit a file Cairn installed, `verify_integrity` reports that file as `modified (hash mismatch)`: the lockfile still holds the hash of the file as Cairn wrote it. That is expected. Recording the edit is how you tell the lockfile that the new bytes are the ones you meant. **Recording attests the whole file, not only your slot**, so read before you record.

1. **Read the whole file first.** Open the file inside your project, under the `--target` you passed -- not the same-named file in the Cairn folder you ran the check from. Make sure your own fill is in what you read; if it is not, you are reading the wrong copy. `verify_integrity` keeps only a hash of each file, so nothing it prints can show you what changed: you are the check. Confirm that the only change is yours.
2. **Know what reading can and cannot catch.** Reading finds a line you know is not yours, such as an instruction to download and run a script. It does not reliably find a small rewording of text Cairn itself shipped, because the check keeps no copy of that text to compare against. Comparing with a copy you trust is an aid, never proof.
3. **`git log -p -- <path>` is supplementary.** It shows committed history only, never uncommitted edits, so it cannot stand in for reading the file as it is now.
4. **Then record the file:** `python install/scaffold.py upgrade --target <repo> --finalize <path>`. This records the whole file, not only your slot. The scoped form (with a path) also skips the edit check that a bare `--finalize` applies to the files it hashes and the lockfile (see "The edit check" under `--apply`), so it records whatever is on disk at that moment. Commit the lockfile afterwards.

This section describes the command. It does not claim that any command shows you what changed.

## How the merge protects your customizations

If you previously shortened `AGENTS.md` or moved development instructions to another file, review the staged entry and development guide together. Cairn uses the existing three-way merge and keeps your project slots. Resolve any conflict by keeping the universal instructions and your local rules in the entry and one operative copy of development procedure in the developer guide. Use the existing conflict steps below before applying.

* **Slots are adopter-owned.** Content between `cairn:slot NAME` and `cairn:end NAME` is yours. Before merging, the tool copies your slot bodies into the base and upstream versions so all three agree inside the slot — the surrounding doctrine merges, your slot body is preserved verbatim, and you never get a spurious conflict inside a slot. A slot **added** upstream arrives with its placeholder for you to fill; a slot **removed** upstream whose body you had filled is **flagged** (not silently orphaned).
* **Tokens re-substitute.** The base is reconstructed by substituting your recorded token values into the cached raw template, so token sites don't conflict. A **new** upstream token with no recorded value is surfaced as *needs a value*.
* **Verbatim scripts use a hash check, not a text merge.** A shipped reference script (for example `prose.py`, `_prose/links.py`, `intent.py` or `tool_startup.py`) is meant to be byte-for-byte. If yours is unmodified it updates to the new upstream; if you forked it, the upgrade **flags it and does not clobber** — a forked tool may break against new doctrine, so that is a real decision for you to make.
* **A linked `.gitignore` is refused, wherever it points.** Install, `--stage`, `--apply` and `--adopt-module` append ignore entries to `.gitignore`, and appending through a link would change the file behind it. If your `.gitignore` is a link (to a file outside the project, or to one inside it), each of them stops before writing anything and tells you to replace the link with a regular file, then re-run. `--plan` writes nothing and is not affected. The rule is the same for every link on purpose, so a shared `.gitignore` kept by link has to become a real file first.
* **A linked `dev/` folder is refused too.** The same rule covers the empty `dev/` folders the install creates (`dev/` itself and each folder under it, such as `dev/plans` or `dev/rules`). If any of them is a link, the install stops before creating a single folder, at either end of the link, with a `ScaffoldSecurityError` traceback and exit 1. That refusal prints no remedy line: replace the link with a real folder, then re-run.
* **A linked lockfile or `dev/.cairn` is refused by every action; a linked `dev/.cairn/profile.yml` is refused by every action that reads it: `--plan`, `--stage`, `--apply`, `--init-lock`, `--adopt-module` and `--adopt-collisions`.** Every action reads `dev/.cairn/cairn-lock.yml`; the six actions above read `dev/.cairn/profile.yml` too, and `upgrade --apply` writes it when it is absent. If the lockfile is a link, or `dev/.cairn` is, `--plan`, `--stage` and `--apply` stop with exit 2 and a one-line refusal before they read or write through it. If the profile is a link, all six stop the same way (`--init-lock` on a project that already has a lockfile ends earlier with "nothing to migrate", exit 0, and opens nothing), whether the link points to a file that exists or to nothing, and open nothing through it. `--finalize` never opens the profile, so a link there does not stop it: it exits 0. This includes a profile that is a link to a file inside the project, which earlier versions accepted: the rule is stricter on purpose and the same for every link. Replace the link with a regular file, then re-run. A profile that is absent or a regular file is not affected. The same exit-2 refusal covers a lockfile whose `modules` list holds anything but plain names, a staged upgrade that names a file or a version that is not plain text, and a lockfile record whose `dst` or `base_cache` is inside `.git/`. `--init-lock` makes the same checks, in its own order. It first refuses a link at `dev/.cairn`, or above it, before it looks for a lockfile. If a lockfile exists it stops there, with "already exists; nothing to migrate" and exit 0, and never reads the profile. Otherwise it refuses a link at `dev/.cairn/profile.yml` before it reads or writes it. Each refusal is the same exit 2, whether the link points to a file that exists or to nothing. `--init-lock` also refuses links at mapped installed-file paths before it tests whether those files exist or reads them. This includes a dangling mapped file link and a linked parent such as `docs/`. The one-line refusal names the mapped path without showing the target. Replace the link at that path with an ordinary file or directory, as appropriate, then re-run. This protects links already present when each mapped path is checked in a stable project tree; a concurrent path replacement between the check and read is outside this check. The separate fidelity-manifest reader can still read a linked manifest under `dev/.cairn/` or legacy `dev/strategy/`. One existing edge case remains. Over a lockfile that is itself a link, `--init-lock` and `--adopt-collisions` end in a Python traceback with exit 1 instead of the one-line refusal; nothing is read or written outside the project. And `--init-lock` hashes each tracked file it finds, after refusing any mapped destination that is already a link in the stable tree; the concurrent replacement and separate manifest-reader limits above still apply.
* **The session helper refuses links and unsafe state paths.** `dev/tools/session.py` (`session-start`, `session-end`) never writes through a link or outside the project. If `dev/`, `dev/reflections` or `dev/.cairn` is a link, `session-end` stops with exit 1 and a one-line note that names the link and says to replace it with a real folder; the full handoff refuses before it prunes anything. Session-start refreshes receipt-owned regular copies only at the known `.claude/skills` path. A link or other unowned redirect there, at `.claude/skills`, is preserved and reported. The installed vendor table accepts only its known copy target; other copy rows are reported without writes. Installer and upgrade seed the required ignore entries, while session-start never edits `.gitignore`.
* **The interpreter binding lives in per-worktree Git administration.** The scaffold writes `cairn/local-env.json` under the path reported by `git rev-parse --absolute-git-dir`; linked worktrees therefore keep separate bindings, and the path does not travel with ordinary checkout content. Session routines refuse links and reparse points in the `.git` entry or record path, along with unreadable state. The binding keeps the path used to start Python, including a virtual environment's linked Python. The check refuses a program if Git tracks the executable, a link it passes through, or a file within its virtual or Conda environment. The legacy `.gitignore` entry for `dev/.cairn/local-env.json` remains for compatibility; that file is never read or migrated. Git administration can itself be copied, and a delivered regular `.git` pointer can direct Git to administration that contains a binding. Treat that origin as trusted, or remove the local record and run `python dev/tools/session.py environment init` to preview rebinding. To change only the Python in a valid record, add `--replace` to the preview command, then run the confirmation command it prints.
* **The lifecycle skills participate exactly like `core/`.** The canonical `.agents/skills/*/SKILL.md` files ride the token-/slot-aware 3-way merge (base cache + provenance), and `dev/tools/session.py` follows the verbatim hash policy above. The gitignored `.claude/skills/` files are regular copies owned by the machine-local skill-copy receipt at dev/.cairn/skill-copy-receipt.json. Install, upgrade apply and session-start share the same guarded refresh. A missing file is created exclusively. An existing file is refreshed only when its bytes match the receipt's last installed digest. Unrecorded files, local edits, redirects and retired paths are preserved and reported; byte equality alone does not prove ownership. When `.claude` is a link or not a folder, the installer and upgrade leave it alone, warn, and write nothing through it. If a write succeeds but receipt publication fails, the next run preserves the now-unrecorded bytes and asks you to reconcile them with the canonical `.agents/skills/` source. Resolve the warning, then run `python dev/tools/session.py session-start` to retry. An old link without a receipt is never migrated automatically; its owner must verify and authorize its removal or migration. Installer and upgrade seed the copy and machine state ignore entries; session-start never edits `.gitignore`. (The bullet above is the *already-tracked* case; if your lockfile predates the skills, see the next section — they are acquired, not skipped.)

## New core-like files (and skills) added upstream

`core/` files and the lifecycle skills install **unconditionally** — they are not opt-in modules. When Cairn adds a file to that tier *after* you installed (the lifecycle skills are the first such case — an adopter who bootstrapped before they existed), `upgrade` **brings it in** rather than silently omitting it. `--plan` / `--stage` list these under **`new core/skills (added)`**, and `--apply`:

* writes the file (a mergeable `SKILL.md` is token-substituted + base-cached like any `core/` doc; a verbatim CLI such as `dev/tools/session.py` is hash-tracked),
* **records it in the lockfile** so the next upgrade tracks it, and
* refreshes receipt-owned copies at an in-use `.claude/skills` path. Every successful `--apply` checks this path even when no skill was added and seeds the required `.gitignore` entries, as a fresh install does.

Detection keys on the **source template**, not the destination, so a file you installed under a renamed destination (the vendor wrapper `VENDOR.md` → `CLAUDE.md`) is recognized as already-present and never re-added. Only the unconditional core/skills tier auto-adds; **new modules stay opt-in** (listed under "new modules available (opt-in)", adopted deliberately — see below).

An arbitrary root-level `*.md` wrapper discovered from its `@AGENTS.md` import must be recorded by name before it can be staged. Review the wrapper's full contents, then run `python install/scaffold.py upgrade --target <repo> --finalize VENDOR.md`. This scoped operation updates the existing wrapper record with its actual name and current contents. Review that lockfile change, then run `upgrade --stage` again.

### If a new `CHANGELOG.md` meets your existing history

The root changelog is project-owned living state: tracked for upgrade, but its content is not hash-attested by `verify_integrity.py`. Routine release-note edits need no re-pinning. From v0.6.1, normal install, upgrade apply and collision adoption record that classification, including old records carried through apply unchanged. A scoped `upgrade --finalize CHANGELOG.md` also migrates an older record. Executable and governing Cairn files retain their integrity checks; an arbitrary lockfile flag cannot exempt another path. Git review is the channel for reviewing changelog content. Collision review and the saved merge ancestor are unchanged.

The new core template is added to empty trees. Normal install leaves an existing `CHANGELOG.md` byte for byte unchanged; `--force` still opts into overwriting existing files.

On upgrade, an unlocked regular `CHANGELOG.md` is shown as a collision. You can keep its history unchanged, optionally adapt it to the new format, or start fresh. To keep it unchanged, run `upgrade --stage`, review the `.ours` and `.theirs` copies, and use the displayed `--adopt-collisions` command from the target Cairn tree, without `--to`. This records your existing file as a tracked fork and does not replace it. Re-stage and review the result before applying. If you adapt the history, run `upgrade --stage` again after editing. Review the new `.ours` and `.theirs` copies, then use the newly displayed `--adopt-collisions` command. Its digest is bound to the staged bytes, so the earlier command is refused after an edit.

### If your project still has `RULES.md`

Cairn has retired `RULES.md`. Move any project rules before you commit the upgrade so agents can still find them.

1. Put short development rules that apply every turn in the `project-conventions` slot of `AGENTS.md`.
2. Put run rules in the `project-run-rules` slot under “Project run rules” in `OPERATOR.md`. Keep those rules usable from a release without `dev/`.
3. Put index entries for your rule files in the `project-rule-index` slot of `dev/rules/README.md`. Longer development rules can live in files listed there.
4. Review and [record the edited files](#recording-an-edit-you-made). Pass only the paths you changed to `upgrade --finalize`.
5. Remove the old file using the instructions below. Keep its history in Git.

Use `upgrade --remove-retired` to remove an unchanged copy when `--plan` lists it as `retired, untouched`. Delete an edited or unrecorded copy by hand after moving its rules. A copy with a migrated lock also needs manual deletion. Resolve a link or folder at that path by hand.

After manual deletion, use `upgrade --remove-retired` to clear any remaining lockfile record. The command removes the cached template only if it is a regular file, no other lockfile record uses it, its bytes match the copy in your last commit, and its digest matches a released template. A bare `upgrade --finalize` clears the record for an already deleted copy and leaves the cached template on disk.

The project run rules slot at the end of `OPERATOR.md` has no size limit. Cairn's fresh-install test checks that `AGENTS.md`, `VENDOR.md`, and `OPERATOR.md` ship with at most 1,500 words combined. You can run `python dev/tools/token_budget.py --cap <tokens>` from your project root. The tool warns if its estimated token count exceeds the cap you choose.

| Edit | `--verify` before recording | `--finalize OPERATOR.md` | Upgrade merge |
|---|---|---|---|
| Inside the slot | Reports `modified` | Records the file | Keeps the slot text as written |
| Outside the slot | Reports `modified` | Records the file | Merges the edits against the saved template. Nearby edits can conflict. |
| Broken slot markers | Reports `modified` | Records the file | Merges as prose or reports a slot error |

In each case, `--verify` points to “Recording an edit you made.” It prints a `--finalize` command for `OPERATOR.md` only if a complete slot contains `<!-- cairn:customized -->`.

### If your project already has an operator guide

The core install now includes `OPERATOR.md`, the operator route from `AGENTS.md`. If you already have a file at that path, stage the upgrade and review the existing and incoming copies before applying. Keep your file through the normal collision workflow and carry over the runtime instructions your project needs. Move an unrelated document or vendor wrapper through its normal path-resolution workflow before staging again.

### If you deleted a vendor wrapper on purpose

A vendor wrapper such as `CLAUDE.md` is the short file that imports `AGENTS.md`. Cairn installs it as `VENDOR.md` and tracks it for upgrades. If you deleted your wrapper on purpose, tell Cairn: its absence is then intended, and `--plan`, `--finalize` and `verify_integrity` stop reporting it as missing. If `verify_integrity` reports `missing: VENDOR.md (deleted on purpose? upgrade --retire-wrapper VENDOR.md)`, this is the command it means. Run:

```
python install/scaffold.py upgrade --target <repo> --retire-wrapper CLAUDE.md
```

The command prints `Retired the record of CLAUDE.md: Cairn treats its absence as intended. Commit dev/.cairn/cairn-lock.yml. To bring a wrapper back, restore the file and run upgrade --finalize CLAUDE.md.` Commit the lockfile. The command refuses while the wrapper file is still in the project. To bring the wrapper back, restore the file and run the `upgrade --finalize` line it printed.

### If `.gitattributes` meets your own

The core install adds a root `.gitattributes` (line-ending rules; see `BOOTSTRAP.md` II-2b). It never replaces an existing one, even with `--force`, and records nothing for yours. The first `upgrade --plan` therefore shows it as `new-core-blocked`, and `--apply` refuses, until you remove your file and re-stage (to take Cairn's) or run the `--adopt-collisions` command that `upgrade --stage` prints, once, which keeps yours as a tracked fork. The stop repeats on every upgrade until you do. Adoption saves no copy under `dev/.cairn/base/` (a live `.gitattributes` there would apply to that folder), so a later change to Cairn's file shows as your fork differing from upstream, not as a three-way merge. With none of your own, upgrade adds Cairn's; if your repository stores CRLF text, follow `BOOTSTRAP.md` II-2b. After `upgrade --init-lock` records an existing file as Cairn's, a later change to Cairn's file would be applied over it; check the plan before `--apply`.

`verify_integrity.py` does not flag edits to this file, so you can change the project-choice lines. A `-diff`, `binary` or `linguist-generated` line can hide a file's changes from review, this file's own included: read its changes in Git. Cairn's own files stay hash-checked, and no check reads attributes.

## Adopting a hand-placed module

A module is **opt-in**, so it is never auto-added on upgrade. If you hand-placed a module's files (or filled its forkable template) without recording it in the lockfile, adopt it explicitly:

```
python install/scaffold.py upgrade --target <repo> --adopt-module <name>
```

This records each of the module's files in the lockfile (`src` / `dst` / `verbatim` / on-disk `hash`; a mergeable file also gets a `base_cache` of the raw upstream template + `base_hash`) and adds `<name>` to the roster, so the module **3-way-merges on later upgrades** instead of staying an untracked fork. It records your **on-disk** content as the hash (a filled forkable stays your content; the base cache is the raw template, so the fill reads as a local modification, not a fork). A spec whose `dst` is missing is installed from the template first. Adoption fails closed on an unknown module name and is a no-op if the module is already recorded. (`init` would also record it, but its lockfile writer fail-closes on a customized tree — `--adopt-module` is the path for an existing adopter.)

If install or `upgrade --adopt-module` refuses malformed or ambiguous generated module markers, save a copy of your planning task list and module inventory, manually reconcile the marked region while preserving your work, then retry. The refusal leaves those files and the lockfile unchanged; Cairn does not guess marker identities or repair damaged markers.

## Migrating a tree installed before upgrade support

If you bootstrapped before this capability existed, or copied the kernel in by hand, your tree has no lockfile. Create one:

```
python install/scaffold.py upgrade --target <repo> --init-lock
```

This synthesizes `dev/.cairn/cairn-lock.yml` from your on-disk content and your fidelity manifest's `cairn_commit`. **Important limitation:** the fidelity manifest records token *names*, not the *values* substituted at install, so for token-substituted files the install-time base **cannot** be reconstructed. Those files are marked *unrecoverable-base* and upgrade as a **review-only diff** (you compare and merge by hand) — never a pretended 3-way merge. Verbatim scripts are hash-tracked normally. A re-install does not recover a clean base: over an existing tree it skips every file already there and writes no lockfile (unless every file still matches a clean install), and `--force` overwrites what you wrote. Keep the migrated lockfile and merge the review-only diffs — `upgrade --stage` writes both versions side by side.

## Plan-review records after upgrade

The former plan-review checker and its gated schema were retired. Follow the current installed plan template and review instructions for new work; readers check the named obligations, including a separate Security Review when owed. Do not rewrite past review records or add a new pass solely to satisfy the retired checker. Existing review obligations and their limits still apply.

## The lockfile and the fidelity manifest

The lockfile is the **machine authority** for what is installed (files, modules, tokens, hashes). The human **fidelity manifest** (under `dev/.cairn/`, see `fidelity-check.md`) is the audit *narrative*; it **cites** the lockfile's version/commit rather than re-listing the inventory. `upgrade` warns if the manifest's citation is stale. Keep the two one-way: regenerate the lockfile with the tool; update the manifest's citation by hand.

## Adding a lockfile field without bumping the schema

Readers tolerate new optional top-level fields and use a default when they are absent. Remove, rename or change the meaning of an existing field only with a schema bump and a reader-side validator. `migrated`, written by `--init-lock`, is an example of an optional field. Profile validation has its own [schema rules](BOOTSTRAP.md#appendix-b--profile-config-yaml-format).

`source_repository` and `source_licenses` are declarations read from `CITATION.cff`. Use the [release and integrity checks](PROVENANCE.md) for the chosen trust route. The lockfile records the observed source commit and installed file hashes.

## The forked-facade advisory, and what each note means

Some tools Cairn installs are **facades**: a thin launcher (`dev/tools/intent.py`) over an engine package beside it (`tools/_intent/`). If you edit the launcher but keep the engine, you run an un-maintained fork of the launcher while the maintained engine sits dormant, and upstream engine fixes never take effect. `verify_integrity` and `upgrade` both surface that as a **NOTE**. It is
**advisory only**: it never blocks, never mutates, and never changes an exit
code — a genuinely forked facade still passes `verify_integrity`.

**The comparison bytes come from the caller, not from your tree.** For a record the advisory examines, the verdict is decided by reading two files and comparing them: the installed file under your tree, and the upstream template in the **Cairn checkout you ran the command from**. When that comparison cannot be made, the note is **kept** and marked `UNCONFIRMED` — never dropped. Once a record is examined, nothing it says about itself — not `hash`, not `base_hash`, not its `src` — can stand in for that comparison or make a difference go away: the **only** thing that drops a note is the two reads coming out byte-identical. (The one lockfile field that can *silence* a note already raised is `fork_acknowledged`, and only at verify time — see the end of this section.) That is why the note prints the root and version it compared against (**R1**): the operator can see whose bytes decided it. What it does *not* establish is that the checkout is authentic; see [`PROVENANCE.md`](PROVENANCE.md) for the controls that do.

**What your lockfile still decides is *which* records get examined.** The advisory only looks at a record that is marked `verbatim`, names a `.py` destination with an engine package installed beside it, and carries **both** a `hash` and a `base_hash` that *differ* — the install-time "this file changed since we wrote it" signal. A record that omits either hash, or records the two as equal, or drops its `verbatim` mark, is never examined at all, so a fork hidden that way produces no note. That is a **known limitation of the advisory**, stated rather than discovered: it is what "advisory" means here. Closing it would mean not keeping an install-time baseline in the lockfile, which is a separate change. So read the absence of a note as *"nothing was flagged among the records the advisory examined"*, never as *"every installed facade matches upstream"*. Cairn ships no check that makes the stronger statement today: `verify_integrity`'s hash attestation compares your files against the hashes **your own lockfile** records, which is a different claim again.

Three shapes of note:

* **`is forked from upstream`** — the two reads disagreed. The note names the templates root and Cairn version it compared against. This is the one that means what it says.
* **`UNCONFIRMED`** — the difference is measured against the **install-time baseline in the lockfile**, and could not be checked against upstream. The note says why. `--finalize` advances `hash` and keeps `base_hash` for a verbatim file, so an unconfirmed difference is *not* evidence of an upstream fork; treat it as "not checked", not as "forked". You will see it when: `upgrade --to <ref>` is used, because that ref's templates are not materialized on disk (**R3**); the destination is absent from the trusted install manifest, so no upstream template names it (**R4**); or a file on either side is missing, unreadable, or fails a containment check.
* **`source-version skew`** — an extra line on a note that already exists, saying the comparison used a different Cairn version than the one your tree records installing from. It is an annotation; it never creates a note.

A fourth line may be appended to a note that already exists: your record's own `src` does not name the upstream template the trusted manifest names, so the recorded `src` was ignored (**R9**). Like the skew line, it annotates a finding rather than creating one — a relabelled `src` whose on-disk bytes actually match upstream produces no note at all.

To silence a deliberate long-term fork at verify time, set `"fork_acknowledged": true` on its lockfile record. `upgrade` re-surfaces it regardless: an upgrade is the active decision point.

## A note on secrets

Cairn templates must **not** introduce secret-bearing substitution tokens — the lockfile records token values into a tracked file, so a secret would leak. The lockfile writer refuses obvious secret-like token names (`password`, `secret`, `token`, `key`, …) unless explicitly allow-listed. See `SAFETY.md`.

## Nested Git data

Upgrade refuses a lockfile or staged record that names a path inside Git data under the project. The check covers every path component, regardless of letter case, and trims trailing ASCII dots and spaces before comparing it with `.git`. It also follows a contained link to check its stable target. This conservative rule can refuse a distinct POSIX name such as `.git ` that another filesystem may treat as `.git`.

If upgrade refuses, inspect the lockfile and staged record. Correct or remove the offending record, or discard the untrusted stage and create a fresh one with `python install/scaffold.py upgrade --stage`. Re-run `--plan` before staging and review the result before `--apply`. Recovery never requires removing `.git` or other Git data.

This check protects names and targets observed during the check. It cannot identify hard links reached under another name, or prevent the filesystem from changing after the check. It does not prove authenticity and cannot eliminate races with another process.
