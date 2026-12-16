# Upgrade a Cairn installation

<!-- promises: Guides an adopter through preview, layout moves, staged review, apply, integrity checks and retirement. Covers project boards, model assignments, sweep policies, retained tools, old callers, graph conversion and guard coverage. Gives the order for checking opt-in intent hooks, the full file list, the old skills link and the moved rules table. -->

## Start here

Keep your project's edits and check that the upgraded tools work together before removing old copies. Find your starting version, then follow [the workflow](#the-workflow).

| Version already installed | Where to start |
| --- | --- |
| v0.11.0 | Go straight to the workflow. |
| v0.10.0 or v0.10.1 | Follow the workflow, including any layout moves the installer reports. |
| v0.9.0 or v0.9.1 | Upgrade through [v0.10.1](https://github.com/MSUHydrogeology/cairn/blob/v0.10.1/install/UPGRADE.md) and [v0.11.0](https://github.com/MSUHydrogeology/cairn/blob/v0.11.0/install/UPGRADE.md), then return here. |
| v0.8.0 or v0.8.1 | Read the [v0.8 checks](#checks-for-projects-installed-with-v08). Upgrade to [v0.9.1](https://github.com/MSUHydrogeology/cairn/blob/v0.9.1/install/UPGRADE.md), then follow the v0.9 row. |
| v0.7.x | Use the [v0.9.1 upgrade guide](https://github.com/MSUHydrogeology/cairn/blob/v0.9.1/install/UPGRADE.md) first for the layout change. |
| Earlier than v0.7 | Use the upgrade guide at the tag for the next release that supports your version. Repeat until you reach a version above. |

If the preview says you are beyond the direct span, upgrade one minor release at a time. Use each release's guide. Move `docs/DOCUMENTATION_PLAN.md` during the v0.10 upgrade or, if still present, follow the [v0.10.1 move instructions](https://github.com/MSUHydrogeology/cairn/blob/v0.10.1/install/UPGRADE.md#moving-the-documentation-plan-into-dev) before continuing. This release only reports the old path. [Check intent hooks](#refresh-intent-hooks) before any move that needs a commit.

## The workflow

### 1. Prepare the source and project

Have the Maintainer choose the stable tag and verification route in [PROVENANCE.md](PROVENANCE.md). The ordinary route trusts the official distribution channel and records that limit. It needs no signer or waiver. On the optional signature route, stop if verification fails. Never fall back to the ordinary route. The Maintainer may authorize an agent to upgrade under project rules.

Run `install/` commands from that verified checkout (or select it with `--cairn-root`). Use your project root for `<repo>` and run `dev/tools/` commands there. Omit `--to` for the release record. It records the requested ref, and a tag name fails the commit-prefix check. See [other sources and recovery](#upgrade-reference).

If you use Cairn's opt-in Git hooks, run `python dev/tools/intent.py hooks-status` and [fix stale calls](#refresh-intent-hooks) before committing. Commit the project state you want to keep.

### 2. Preview the changes

```text
python install/scaffold.py upgrade --target <repo> --plan
```

The preview writes nothing. Read the file classifications, flags, module changes and [project-owned incident records guidance](#project-owned-incident-records). A matching revision compares commit identifiers only. The distance counts commits in the selected source absent from the recorded revision. Zero can also mean the recorded revision is ahead.

- If the report names an [old architecture review](#moving-the-architecture-review-into-measurements) or [pre-v0.8 settings](#refresh-intent-hooks), resolve those first.
- If security duties disagree, have the Maintainer reconcile `dev/.cairn/profile.yml` with the previous installation record. [Check what carries forward](#moving-to-the-security-toolset).
- For `verbatim-locally-modified` tools, compare each file with the selected release, including package files such as `dev/tools/_test_graph/core/store.py`. Identify local fixes the release includes and edits you still need. Apply keeps your copy.
- Check the existing installation with `python install/verify_integrity.py --target <repo>` from the trusted source for the **installed** version. A recorded local edit can pass this check. Leave its record alone. If a retained file differs from its record, stop and account for the entire difference. For an intentional edit, [record just that path](#recording-an-edit-you-made) with that same source, verify and commit before staging. Never finalize an unexplained change. Return to the selected upgrade source and repeat the preview after repairs.

### 3. Stage the upgrade

```text
python install/scaffold.py upgrade --target <repo> --stage
```

Handle each layout receipt separately before the ordinary upgrade. Use the same source and project throughout.

1. If Cairn cannot prove ancestry, review the proposed ancestor. Repeat the stage command with the printed `--reconcile-layout <commit>`. This records the ancestor for the affected copies without replacing them when you apply the receipt.
2. For each receipt, review the proposed changes and run `python install/scaffold.py upgrade --target <repo> --apply --migration-receipt <digest>` with the exact digest and any `--to` argument printed.
3. After reconciliation, commit `dev/.cairn/cairn-lock.yml` and stage again for the moves. After `Layout migration complete`, review and commit the moves and updated records before staging again. These intermediate commits keep the next [edit check](#what-each-command-does) from stopping on the previous step's changes.

If the preview or stage reports a folder at a tracked file path, move it aside safely, restore the regular file and stage again. For an occupied new destination, follow the [collision instructions](#new-core-like-files-and-skills-added-upstream).

### 4. Review the staged files

Open `dev/.cairn-upgrade/` in the project. Edit only `files/` inside it. Leave the caches and metadata alone.

- In `files/`, compare each merge with the upstream change and local policy. Resolve conflict markers and disagreements in meaning, even in clean merges. Check the [board](#updating-your-development-board), filled slots and model assignments. To keep a customized board or model mapping byte for byte, copy the original into the corresponding staged path. The upgraded guides carry the new rules and tier descriptions. Add frontier only if your team uses it.
- If the upgrade requests reconciliation of `dev/modules/security.md`, have the Maintainer review the reported old guides. Even an unedited guide can need review if Cairn cannot match its template to a release at that path. Carry local instructions and independent review triggers into the staged guide. Review the complete result before computing its checksum in Step 5.
- For each review-only file, compare `review-only/<path>.theirs` with `<path>.ours` (absent if the original is missing). Merge by hand into the **project original**. Cairn never installs these pairs. See [ancestor recovery](#what-each-command-does) if the saved copy is invalid.

### 5. Apply and verify before editing installed files

Stop other writers. For a reconciled security guide, compute the SHA-256 of `dev/.cairn-upgrade/files/dev/modules/security.md` with `shasum -a 256` or PowerShell's `Get-FileHash -Algorithm SHA256`. Add `--security-guide-sha256 SHA256` with those 64 hexadecimal digits to the apply command. If an input changes, stage and review again. Add `--ack-review-only` only after completing every manual merge.

```text
python install/scaffold.py upgrade --target <repo> --apply
```

If apply stops, [inspect the stage and project](#back-out-of-an-upgrade) before retrying. After successful apply, run this check immediately from the same Cairn checkout.

```text
python install/verify_integrity.py --target <repo>
```

Stop on failure or a mismatch. Resolve it before committing. A pass shows the files match their recorded hashes. A retained tool can match its hash and still fail to start.

Review the project diff and [check the hooks again](#refresh-intent-hooks). Commit the applied changes and lockfile together. For a release, follow [the release record procedure](PROVENANCE.md#record-the-selection-in-the-target-repository) for the exact message line, pre-commit comparison, `git show` read-back, lockfile version and commit-prefix checks. Missing project Git history or a missing lockfile change leaves that record incomplete. Never hand-edit the lockfile.

### 6. Check the project before retiring files

1. Carry the local changes you identified into the new tools. Take the release copy where it already includes your fix. [Record only reviewed paths](#recording-an-edit-you-made). Check the [shared source readers](#moving-code-map-to-architecture) if installed.
2. From each worktree root, run `python dev/tools/session.py environment init` with the intended Python. Review the path and use the printed confirmation command for a missing record.
3. Review [Onboarding and the board](#updating-your-development-board) with the Maintainer. Update [security calls and settings](#moving-to-the-security-toolset) and [the test graph](#updating-the-test-graph) as applicable.
4. Follow the [full preview and caller checks](#files-cairn-stopped-shipping) before removing anything.

## Updating your development board

When you upgrade to v0.9 or later, bring the current-release table and completion guidance in your existing `dev/PLANNING.md` up to date. The upgrade merges the template with your project board. Review the result against your original and keep all work rows, record links, Maintainer waits and onboarding tasks. Resolve any board conflict during the normal upgrade review.

If the current-release table has three columns, rename `Work` to `Item` and `Next step` to `Next`. Keep `Record` and add `Step` as the first column. Fill it in where release work needs an order. Keep later-release tables as they are.

Update the board's completion guidance to say that the archive commit also marks the row `done` and points to the archived record. Keep the completed row visible until the next release cut, then use the existing removal checks. See the [board template](../templates/core/dev/PLANNING.md#current-release) for the new layout.

Present the new Onboarding items from `--apply` to the Maintainer. Compare earlier offers with the installed module inventory. Flag obsolete offers for security modules now combined in `security`. Keep the project's decisions and ask the Maintainer which board entries to update.

For optional modules, use the preview's complete unselected list, the installed inventory and descriptions from the exact Cairn source used (`install/BOOTSTRAP.md` and `templates/modules/`). Explain each purpose and known costs. Mark unknown costs as unknown. Ask which modules, if any, to adopt. Record the answer on the board. Only a yes for a named module permits `upgrade --adopt-module <name>`. All safety, collision and provenance checks still apply. Approval grants no credential access. Explain separately that apply adds unconditional core and skills files and new files of already selected modules.

## Upgrade reference

### What each command does

* **New slots.** Preview and stage show `[new slot] <file>: <names>` when a template adds a slot (a section for your project) absent from both your file and its saved template. Fill it or write `N/A: <reason>`. The report names up to ten slots per file and counts the rest. It escapes control and non-ASCII characters. Check new files, review-only files and files needing token values separately. A renamed filled slot appears as `slot-removed`. Apply omits slot notices.
* **Staging.** `--stage` leaves the originals in place and adds the temporary `dev/.cairn-upgrade/` directory to `.gitignore`. Alongside the review files, `new-base/` holds the next upstream templates, `recovery-base/` holds replacements for invalid ancestors and `stage-metadata.json` records what apply must check.
* **Apply.** `--apply` checks the lockfile, tokens, module list and originals it will replace. It refuses remaining conflict markers and unacknowledged review-only files. `--ack-review-only` confirms your manual work. Cairn cannot check that you did it. A successful apply installs the resolved files and removes the stage.
* **Blocked directories.** A folder at a tracked file path blocks the whole apply, even with `--force` or `--ack-review-only`. Cairn checks links and containment first and preserves the folder and its contents. It catches folders present at stage or apply. A blocked stage remains blocked even after repair. Always stage again.

* **The edit check.** Before replacing files, `--apply` stops with exit 1 and names any with uncommitted changes, staged or unstaged. Commit or set those edits aside. `--stage` gives only an `[advisory]`. Bare `--finalize` checks the lockfile and the files it hashes, excluding living state such as `dev/NEXT_SESSION.md`. Scoped finalize skips the check. `--force` bypasses the edit check and can overwrite local work.

  Cairn reads the index and last commit and compares file bytes itself. It runs no project-configured monitor, filter, text converter or hook. With no `.git` above or in the project, or no Git that can start before the worktree is confirmed, there is no edit check. After worktree confirmation, failure to check configuration, HEAD, the index or a comparison group stops apply and bare finalize before writing.

  Git reads use Cairn's fixed helper, not a helper or command supplied by the project. The helper uses an explicit child environment, closed standard input, a neutral working directory, bounded output and time, and revalidates the selected Git executable before launch. Object-reading commands require Git 2.45.0 or later, where lazy fetching can be disabled reliably. Older Git may answer the fixed version, metadata, configuration and index-discovery forms; Cairn does not ask it to read an object or fetch a missing one. If the check needs object data below that floor, it cannot establish its answer.

  *What it can get wrong.* It can call a file edited that git calls clean: one a clean filter rewrites, a tracked link, a checkout set to CRLF line endings only by `.gitattributes`, or a file marked skip-worktree or assume-unchanged (the check compares the file's bytes with the index; reasoned, not measured). It can call a file unchanged that git calls modified: a name written in another letter case on a case-insensitive disk reads as untracked, and where `core.autocrlf=true` or `core.eol=crlf` is set, **an edit that changes only line endings counts as unchanged**.

  *When it cannot tell.* If git is a partial clone and older than 2.45.0, a treeless clone, a repository git refuses (another owner, a bare repository), a damaged or empty `.git` folder with no valid repository above it, or slower than 10 seconds, the check says it could not tell. `--apply` and a bare `--finalize` then stop, print the reason and name `--force`; `--stage` completes and prints the advisory.

* **Ancestor recovery.** Cairn checks the saved template against the lockfile's `base_hash` and merges those same bytes. A missing, malformed, changed, unreadable or invalid UTF-8 ancestor makes the file review-only. Leave the original cache untouched. After a manual merge and acknowledgement, Cairn records the current file and installs the next ancestor from `recovery-base/` at a separate path. A matching digest shows consistency only. Someone who can change both records can change them together.

  Stage records the ancestor identity, expected digest and digest of the bytes checked. Apply rechecks them before writing and before each automatic replacement. If they change, that write and the lockfile update stop. Earlier writes may have landed. The stage and original cache remain for inspection. Concurrent writes between checks and writes remain outside this protection.

* **Line endings.** If the preview reports only line-ending changes, clone the project with `git clone -c core.autocrlf=false` and repeat the preview. Never edit `dev/.cairn/base/`. If Git for Windows converted Cairn's `templates/skills/_lib/_git_read/` to CRLF, follow the refusal message in the Cairn checkout. Run `git config core.autocrlf false`, remove that helper folder and restore it with `git checkout -- templates/skills/_lib/_git_read`, or clone the source again with `-c core.autocrlf=false`. Then retry. Current Cairn checkouts use `.gitattributes` to keep these files LF.
* **Integrity.** `verify_integrity` recomputes SHA-256 for each hash-checked file and exits nonzero on a mismatch. Run it yourself. Neither apply nor Cairn's continuous integration runs it.
* **The slot note.** After it has fixed its result and printed its report, `verify_integrity` prints a short advisory to stderr, every line starting `slot note:` (it does not run when the lockfile is missing, unparseable or records no files). It lists the slots in your project that still hold the placeholder text Cairn shipped (a *slot* is a section of a file that your project fills in), and it always includes a coverage line saying how many files it could check and why it could not check the rest. A note with no slots listed, plus its coverage line, means *none found among what it could check*, never *none exist*. The note never changes the result `verify_integrity` returns, and it reports state, not obligation: it does not say a slot is required. The note always writes to stderr. If whatever reads stderr has already gone away (`grep -q` and `head` do this), the note stops writing and the exit code is unchanged.
* **Known gap.** A placeholder that an upgrade rewords reads as filled: the note compares your slot with the base copy recorded for it, and after an upgrade the base copy holds the new wording while your slot still holds the old.

`--to <ref>` upgrades to a specific Cairn git ref **only when your Cairn source is a git checkout** carrying that ref; a packaged release (tarball / zip) can upgrade only to the currently-running Cairn tree.

The requested ref is resolved locally as a commit with Git's option terminator; Cairn does not fetch it or run a remote helper to make it available. If the ref or a needed object is absent from the local checkout, the upgrade refuses that target and leaves the project unchanged. Object reads still require Git 2.45.0 or later.

An explicit `--to <ref>` upgrade also blocks pending module-file additions; it will not add them to the target. To install a newly mapped file for a module you already selected, run the upgrade from the current target Cairn tree without `--to`, then review and apply the staged result there.

### Back out of an upgrade

Before applying, save any work in the stage that you need to keep. Correct the refusal before staging again.

If apply stopped partway through, keep the stage and compare changed paths with the pre-upgrade commit before restoring anything. Preserve later work. To undo a committed upgrade, revert its commits in reverse order and verify the restored project with its previous Cairn release.

## Checks for projects installed with v0.8

- If `.claude/skills` is a link to `.agents/skills`, remove the link, then run `python dev/tools/session.py session-start`. Leave a folder at `.claude/skills` in place.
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

Architecture and the test graph now share `dev/tools/_source_analysis/`. Upgrading either module installs the readers and records them in the lockfile. Adding the second reuses them. Carry needed local parser changes into the shared readers before relying on them.

## Moving to the security toolset

Every upgrade includes basic content scanning, even after a previous removal request. Projects with additional security capabilities receive the `security` bundle. Existing permissions and independent Security Review duties carry forward. Verification runs only selected checks with an admitted local check. A verifier-only project with none still reports `NOT_APPLICABLE`. A content-only project can opt into the bundle separately after the baseline upgrade.

Check callers under both `scripts/` and `dev/tools/`. In particular, update the preserved `security-verification` slot in `AGENTS.md`. Keep each check and its trigger. Choose the replacement by what the old call does. Use `python -I dev/tools/security.py` followed by the arguments in the right column.

| Former call | New arguments |
| --- | --- |
| `content_scan_runner.py` with no arguments or `content_scan.py --audit` | `content --audit` (self-audit) |
| `content_scan_runner.py --dispatcher` or `content_scan.py --dispatcher` | `content --dispatcher` (machine-readable audit) |
| `content_scan.py <files>` (scan named files) | `content <files>` |
| `security_verification.py local` or `run_security_verification.py local` | `verify local` |
| `portable_security_sweeps.py` | `sweep` |
| `security_audit.py` | `audit` |
| `api_access_security.py` | `api` |
| `web_hosting_security.py` | `web` |

Use `--audit` or `--dispatcher` alone after `content`. Never attach a file list to either mode.

Update code and tests that read or copy settings from `dev/tools/` or `scripts/`. The files now live in `dev/.cairn/`. Check `content_scan_allowlist.txt`, `content_scan_residuals.txt`, `content_scan_roots.txt`, `prose_roots.txt` and `portable_security_policy.json` where installed. The upgrade preserves local edits and the policy's bytes. New policies start with no exceptions. Review older exceptions and remove any the project no longer needs under its policy rules.

## Updating the test graph

If you use the graph, work from the upgraded project root.

1. **Check startup.** Run `python dev/tools/test_graph.py --help`. Help alone cannot confirm compatibility. If startup, conversion or coverage fails to import a name, compare the retained package files with the selected release again. Reconcile them and inspect any changes already made before retrying.
2. **Locate saved results.** Run `git rev-parse --git-common-dir`. Linked worktrees share `test-graph/graph-<platform>.json` under that directory. Coordinate conversion with other users. For a trial, use an independent repository and a copy of the graph.
3. **Move old settings.** If `[tool.test_graph]` still contains keys such as `pytest_config`, `python_interpreter` or `canary`, run `python dev/tools/test_graph.py init --convert` once. Review `[tool.test_graph.plugins.<name>]` for each language. If automatic editing fails, follow the printed instructions for moving the keys by hand. Commit `pyproject.toml`.
4. **Check the backup.** After moving the table, conversion also updates saved graphs in formats 11–13 to format 14. With a current table the next `run` handles the graph. Confirm the reported `graph-<platform>.format-<N>.json` backup beside it. Conversion drops results with unnamed skips and format-12 release receipts. Inspect `status` for stale results. Refresh the tests you need under project rules after checking guards. The first run may request `--new-environment`.
5. **Check the roots.** Before replacing folder guards in tests, check that the intended tracked files are in scope under `[tool.test_graph]`. Inspect `roots`, `unread_folders` and `unread_files`. A pattern cannot add a missing root or override an exclusion.
6. **Replace each trailing slash** in `Guards:` and its matching `Whole-file guard reasons:` line. For all Markdown under `templates/`, use `templates/**/*.md` and `templates/**/*.md — document`. For direct children only, use `templates/*.md`. Reserve `templates/**` for the entire collection and `inventory` for checks of which paths exist.
7. **Count matches.** Run `python dev/tools/test_graph.py coverage --current`. Check each `glob-guard` count against the files the test should cover. A successful command can report zero. Check the root, exclusions and pattern for unexpected counts. Fix invalid declarations before relying on saved passes.
8. **Review old waivers.** Check `graph_accepted.txt` and `board_accepted.txt` under the configured test root. Neither list excuses a failure or skip. For a Python file that genuinely requires one platform, put `# Test host: posix` or `# Test host: nt` in its opening comments, followed by a blank line. Keep individual case marks. Check the roster and report remaining gaps. Leave both files for the project to remove.

Update scripts and test helpers too.

- Keep the verb once. For example, `test_graph_run.py run --preview` becomes `test_graph.py run --preview`. Use `test_graph.py roster` for `test_graph_roster.py` and `test_graph.py coupling` for `test_coupling.py`. Keep using `test_graph.py coverage`.
- For a read-only verdict replace `certify` or `test_graph_run.py status` with `test_graph.py status`. Exit 1 means a required result or the environment needs attention. For a release, `certify --release` becomes `run --release`, which can start stale release-only tests. Use `run --release-spot-check` for the separate sample.
- Replace `roster cert-files` with `roster release-files` and pytest's `--graph-certification` with `--graph-release-launch`. Remove `--junit` from `replay`.
- Check launchers and imports too. Replace `repo_root.py` with `tool_startup.py` and load the Git reader with `tool_startup.load_git_reader`. Move imports from `languages/native.py` to `core/process.py` or `languages/launch.py`. The graph now loads the pytest plugin from `dev.tools._test_graph.languages.python.plugin`.
- If you use Gson, set the `CAIRN_GSON` environment variable or `gson` in the Java plugin table. There is no default jar. In C or C++, pass the line as a second argument to `cairn_skip(why)` or use `CAIRN_SKIP(why)`.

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

After applying the upgrade and merging local changes, run the full preview again. The short report can hide active callers after the first 20 matches in a section.

```text
python install/scaffold.py upgrade --target <repo> --plan --full-list
```

### Find callers before removal

1. Read all matches and skipped paths. Check tests, helper imports, scripts, hooks, automation and custom instructions, including filled slots. Look for tests that silently skip checks when an old helper disappears and fixtures that copy settings from the old location.
2. Search separately for old paths, filenames and imports throughout preserved code **outside** filled slots. The report usually reads only slots in files recorded by Cairn. Check untracked automation and local hooks separately too. The full list still has scan limits. Investigate skipped files and unscanned paths safely. Leave old tools in place if you cannot rule out active callers.
3. Show the Maintainer the paths reported by apply and the preview, plus your own findings. Distinguish active calls from historical references. Fix the references they choose, keeping each check and trigger. Treat command suggestions as hints. Check the actual call and the installed replacement before changing it.

### Other commands and records to migrate

- For prose automation use `python dev/tools/prose.py` with `claims`, `links`, `snippets`, `diff`, or `replace`. Run preserved custom claim checks separately when the combined check reports them. Use `python dev/tools/session.py check-models` for model choices.
- Before `--remove-retired`, replace `verify_counts.py` calls with `python dev/tools/prose.py counts FILE ...` from `claim-check`. Review direct imports of `verify_counts.py` and `measurements.py`. Move project counters to `dev/.cairn/measurements.json` and preserve existing entries. Remove calls to `token_budget.py`. The Meter and word limits are unchanged.
- For `issue-capture`, keep project forms and the label manifest. Copy missing starters from the release as the module guide describes. Follow that guide to manage labels with `install/labels.py` from the release, targeting the project. Its preview reads remote labels without changing them.
- For an old collaboration agreement, find its references and carry local rules and the roster into `dev/agent_collaboration.md`. Delete any obsolete local next-session note under `dev/reflections/`. Identify loose files from the original onboarding helper with the [v0.9.1 guide](https://github.com/MSUHydrogeology/cairn/blob/v0.9.1/install/UPGRADE.md#files-cairn-stopped-shipping) before removing anything.
- Replace `prune_intents.py` with `python dev/tools/intent.py prune --dry-run`, then omit `--dry-run`. Released pairs now stay 30 days instead of 24 hours. Unreleased claims stay. Read the output because refusal for a recent unreleased claim exits 0. Replace `prune_reflections.py` with `session-end --handoff` (14 days, no minimum kept, `--dry-run` to preview). An edited copy retains its old rule.

### Retire unchanged copies

[Record edits to installed files](#recording-an-edit-you-made). Run the affected commands under project rules from the trusted project checkout. Confirm the expected checks actually run. Verify integrity and commit the changes before removing old copies.

The preview covers retired files from the releases that can upgrade directly. For 0.12.0 those are v0.10.0, v0.10.1, and v0.11.0. `--remove-retired` leaves files from earlier releases alone unless a supported release also installed that version at the same path.

```
retired, untouched        2: dev/tools/claim_check.py, dev/tools/link_check.py
retired, already deleted  1: dev/tools/prose_diff.py
retired, kept             1: dev/modules/content-security.md
```

Read the reason on each kept file. A move alone does not establish that a supported release installed the file at its new path. Cairn also keeps local edits, links, folders, and files whose original or cached template is missing or differs from your last commit.

Only after checking the full list and the callers outside it, use the removal command the report offers. Wait if any replacement is missing, an active caller still needs an old file or apply stopped before writing the new lockfile.

```text
python install/scaffold.py upgrade --target <repo> --remove-retired
```

Cairn removes known unchanged copies recoverable with `git restore <path>`, clears their lockfile records and Markdown caches, and clears records for files you already deleted. Repeat an interrupted removal if retired records remain. Run `python install/verify_integrity.py --target <repo>` and commit the verified retirement separately.

For a file listed as `retired, kept`, review the file and its callers. Bare `--finalize` skips an unrecognized retired copy even with `--force`.

- To keep the file, run `--finalize <path>` to record the reviewed contents.
- To remove it, deliberately delete the file and run `--finalize <path>` to clear its record. You can also clear records for deleted files with `--remove-retired`.

After either route, verify integrity and commit the changes.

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

Use this procedure for a known project edit to an already verified installation. For a new install or upgrade, complete the [initial integrity check](PROVENANCE.md#record-the-selection-in-the-target-repository) first. Never use finalize to silence an unexplained mismatch.

1. Read the entire installed file under `<repo>`. Confirm your change is present and account for all differences. The verifier keeps only a hash. Reading can miss subtle rewording. Compare with a trusted copy where available. `git log -p -- <path>` shows only committed history.
2. Name just the reviewed paths. Scoped finalize skips the [edit check](#what-each-command-does) and records each **whole file** as it stands, including edits outside slots. Avoid bare `--finalize`, which can accept unrelated changes.

   ```text
   python install/scaffold.py upgrade --target <repo> --finalize <path>
   ```
3. Check the lockfile diff and commit it with the reviewed edits.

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

Cairn no longer reads `RULES.md`. Move the rules before committing the upgrade. Retire the old file separately.

1. Put short development rules that apply every turn in the `project-conventions` slot of `AGENTS.md`.
2. Put run rules in the `project-run-rules` slot under “Project run rules” in `OPERATOR.md`. Keep those rules usable from a release without `dev/`.
3. Put index entries for your rule files in the `project-rule-index` slot of `dev/rules/README.md`. Longer development rules can live in files listed there.
4. Review and [record the edited files](#recording-an-edit-you-made). Pass only the paths you changed to `upgrade --finalize`.
5. Commit the verified upgrade with the rules in their new homes. Keep the old file until you [check all callers](#find-callers-before-removal).

Follow [the retirement procedure](#retire-unchanged-copies) for an unchanged starter. The command acts on **all eligible files**. For an edited or unrecorded copy, or a copy with a migrated lock, review and delete the old file by hand after moving the rules and checking callers. Resolve a link or folder by hand.

After manual deletion, the same retirement procedure clears any remaining record. Cairn removes the cached template only if it is a regular file, no other record uses it, it matches your last commit and its digest matches a released template. A bare `upgrade --finalize` clears the deleted file's record but leaves the cache.

The project run rules slot at the end of `OPERATOR.md` has no size limit. Cairn's fresh-install test checks that `AGENTS.md`, `VENDOR.md`, and `OPERATOR.md` ship with at most 1,500 words combined.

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
