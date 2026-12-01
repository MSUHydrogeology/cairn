# Plan: Promise blocks for guarded files, plan 2 (folder guards and promise blocks)

**Source proposal**: [accepted proposal](../proposals/archive/2026-11-30-claude-promise-blocks-for-guarded-files.md)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md, dev/rules/conventions.md

## Build summary

Cairn stops guarding template trees it does not need, and every file a test guards whole gets a promise block, all before the step 2 signing.

**Does this fit one plan?** Yes, as five rows. The 88 files are written in small series (one file, one twin pair or one folder per commit), each a safe stop. If the early review finds the worksheet needs more than that, split at the end of C3 into plan 2a (C1 to C3) and plan 2b (C4 and C5), sharing one certification run, both before the step 2 signing.

**What this plan does for the aim, plainly.** It removes the tree-wide guards that were not needed and gives the graph a promise to hold for each wholly guarded file. It does not reduce the per-file rerun counts the table measured: an edit to `install/_scaffold/install.py` still reruns 38 or 39 test files, `install/scaffold.py` 37 and `install/_scaffold/upgrade.py` 29. The Maintainer cancelled the narrowing to functions in plan 1 ("Do option 1 now, and keep plan 1's cheap parts"); this plan does not revive it.

**Folder guards (counts below are the planting at `e72e560d` with both upgrade tests changed, adjusted by set arithmetic for the final plan; `select`, no test run; C2 measures the final numbers).** Seven tests guard a folder. Today a promise-comment edit in `templates/core/OPERATOR.md` selects 7 test files and adding or deleting a file under `templates/core/` selects 6; a body edit to an existing template selects none. After this plan those are predicted to be 5 and 4. *Removed:* the `templates/` guard of `tests/test_upgrade_module_additions.py`, replaced by the 9 template entries it asserts on (a template a whole-tree install only carries along is not named). That gives up one thing: an edit to an unnamed template that breaks an upgrade no longer makes that test stale; the other tests that guard the template, the store fill and the re-anchor runbook's full `pytest` run still catch it (the release certification run does not: it keeps an earlier receipt for a test the graph does not select). *Narrowed:* `tests/test_module_roster.py` from `templates/` to `templates/modules/`. *Kept, waiting for named file sets:* `templates/` in `tests/test_upgrade.py` (its `TestLockfile` and six `verify_integrity` assertions check every installed template, so a named list breaks the rule below), `tests/contract/test_cairn_prefix_links.py` and `tests/test_security_lint.py`, `templates/core/` in `tests/test_review_stance_in_shipped_files.py`, `templates/skills/` in `tests/test_skills_security.py` (each marked as an input the test reads, not a promise it guards). A dead guard on an ignored file is removed from `tests/test_security_stack.py`.

**Size of the signed work (measured from the plan 1 appendix; the exact signing list is derived at the end).** 96 files are wholly guarded without a block; 88 take a block here and the other 8 (Markdown outside `templates/`) stay on the shrinking list until the stored-hash proposal's part 4: 54 Python (36 are frozen or cascade-mutable, 12 are engine files under `install/_scaffold/`, 14 are shipped templates, about five are byte-twin pairs, 10 have a module docstring that is `--help` text, 4 are pinned by other files) and 34 shipped Markdown templates. Eight Markdown files outside `templates/` wait (below). Five of the eight folder-guard test files are frozen.

Terms. A *guard* is a `Guards:` entry; *whole-file* means it names a file, not a function. A *promise block* is a `Promises:` section in a Python module docstring or a `promises:` HTML comment in Markdown. The *worksheet* is this plan's appendix. *Frozen* means a key of `frozen_files` in `tests/fixtures/gate_manifest.json`; editing one raises `FROZEN-MODIFIED` until the signing. *Twin*: a byte-identical copy of a shipped file under `dev/tools/`.

## Source proposal

Accepted 2026-11-30 (heavy): every file a test guards whole gets a promise block or loses its guard; the table first; narrower guards. Plan 1 delivered the table (`c50cafe1`), the pytest setting, the rule sentence and the shrinking-list test. The Maintainer's rule: "In some instances an entire file can be guarded, but in that case that file needs a promise block." Direction since, in chat on 2026-11-30:

> "I'd prefer the step 2 signing to reflect our \"complete\" promise-graph implementation."

So everything here lands before the Maintainer prepares the step 2 signing, signed module blocks included; this replaces the proposal's "Land them after the step 2 signing, in the end-of-release signing".

> "Honestly, I don't think that signing 150 files vs. 10 is any different. I approve a hash"

So the size of the signing list is not a reason to split or defer. On folder guards:

> "Wow, yeah we shouldn't guard a whole tree unless it needs to"

> "Why guard an entire tree"

> "Man, then have a manifest or something"

On function-level narrowing: "Do option 1 now, and keep plan 1's cheap parts".

## Scope

Surfaces: nine test files' `Guards:` lists (the eight folder rows and `tests/test_skill_contract.py`) and `Whole-file guard reasons:` lines (C2); module `Promises:` blocks in 54 Python files and `promises:` comments in 34 shipped Markdown templates (C3, C4); `dev/.cairn/cairn-lock.yml`; the shrinking list in `tests/test_test_graph_port.py` (the constant `_WHOLE_GUARDS_AWAITING_BLOCKS`); one `CHANGELOG.md` entry. **This plan does not**: narrow any whole-file guard to functions; write a function block; split a test file; edit a manifest or run the signing; set `text_guards`.

**Content rules that stand** (from the proposal's reviews). A block in a shipped file states what the file promises its adopter, in the third person, with none of the content scanner's imperative words (the word list in `dev/tools/content_scan.py`, `_IMPERATIVE_IN_COMMENT_RE`) and no vendor name; `python dev/tools/content_scan.py <file>` exits 0 on each edited Markdown file; `promises:` never joins the scanner's exempt markers. The installer keeps every comment (the plan's security review measured it in a scratch install: a substituted `OPERATOR.md` keeps its `promises:` line in the installed file and in the base cache, and verbatim Python copies are byte for byte), and stripping them would be an engine change this plan does not make. Scanner silence does not establish safety (`install/SAFETY.md` Rule 7), so the early review checks each of the 34 shipped sentences and each of the ten `--help` blocks: its subject is the file; it uses no second person, no modal addressed to a reader and no conditional directive; it names no command, URL or address; it is no weaker than the body on any rule it touches; it contains no `-->`, `{{`, `cairn:` or task syntax (otherwise it is installer structure, protected under Rule 7); and the comment is one line outside any `cairn:slot`, `cairn:if` or merge region. Each promise maps to an assertion in a named guarding test and is written from what that test checks; a promise no test checks is left out. A guard in an exempt test (`dev/rules/protected-surfaces.md` > "Tests exempt from the promise-only cut") is never dropped outright (S4); each row says how an edit to the file still makes the test stale, or `none`.

**Per block.** Each sentence would fail its named assertion if it were false, and refusals that the exempt guarding tests assert come first within the six. A narrow block shows promises green that no test checks and skips callers' tests when behavior changes under an unchanged block; the early and final reviews look for both. **Grain.** At most one promise per distinct behavior and at most six per block, drawn first from the guarding tests' `Whole-file guard reasons:` lines. Examples of the style (examples only, not adopted text): `templates/onboarding/solo-greenfield.md`, "Supplies the preset's day-one seed tasks, each becoming one plain checkbox task on the adopter's board" (checked by `test_slot_seed_count_matches_source`); `install/_scaffold/layout_catalog.py`, "Lists the reviewed installer ownership rows that the install manifest is compared with" (`tests/test_manifest.py`); `tests/gauge.py`, "Assigns a path to one of four buckets, or reports it unclassified" (`tests/test_replacement_tools.py:385`).

**Queued outcomes** (not chunks).
- *Named file sets.* Planned as a tool change in the second stored-hash plan: a file set is declared once in the graph's settings (a name and its patterns), a test names the set, and the graph treats the set's member list and contents as one input. Revives when that tool exists; then the four kept folder entries name sets and no folder entry remains. This plan does not design it.
- *Path text.* `text_guards = false` and the listing of real data reads (158 text-only data files measured on 2026-11-30) wait for the stored-hash proposal's part 5, which does not exist in the tool yet (`git grep -n -F text_guards -- dev/tools pyproject.toml` finds nothing).
- *Eight Markdown files outside `templates/`* (`dev/PLANNING.md`, `dev/modules/model-selection.md`, `dev/modules/testing-discipline.md`, `dev/plans/_template.md`, `dev/proposals/_template.md`, `dev/proposals/archive/2026-11-03-claude-agent-continuation.md`, `dev/release/gitleaks-version-support.md`, `release/REANCHOR_RUNBOOK.md`): they count as promise owners only after the stored-hash proposal's part 4. Revives when that part is implemented.

**Reuse.** The worksheet starts from the plan 1 appendix (`dev/plans/2026-11-30-promise-blocks-for-guarded-files-plan-1--appendix.md`: Files table, Pairs table with refusals and routes, and its "Promises written" section), not a new scan. Search for existing block text to reuse: `git grep -l -F -e "Promises:" -e "promises:" -- templates` finds 47 template files that already carry a block (measured), the style examples.

### Documentation / doctrine surface

`CHANGELOG.md` (one `Changed` entry under Unreleased, Minor, in plain words, because shipped templates gain comments; the file's own rule is "Each change adds one entry"). No change to `dev/rules/testing.md` (plan 1 added the sentence).

## Sequence

**Start condition.** Plan 1's C2 is committed (the setting, the sentence and the shrinking-list test exist). The plans that move or edit the same files have committed their code chunks (`git log` and claims checked): `2026-11-30-fold-the-tier-roster-into-the-graph.md` (moves `tests/tier_inventory.py` to `dev/tools/test_graph_roster.py`; it lands first and that row uses the new name), `2026-11-30-the-graph-is-how-cairn-tests.md`, `2026-11-30-results-store-promise-block-hashes.md`. One commit per series step, by explicit paths; check `git status` and claims on each path first. Interpreter: the `cairn` environment's Python 3.13. Everything lands before the Maintainer prepares the step 2 signing.

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Worksheet, then the early Security Review. Sonnet writes; a fresh agent on a larger model reviews. | start condition | appendix; review pass |
| C2 | Folder guards, the dead guard and the one drop: 9 test files' `Guards:` lists. Sonnet. | early review ACCEPT | edited tests; `select` measurement |
| C3 | Promise comments in 34 shipped Markdown templates, series by folder, lock finalized. Sonnet. | C2 | blocks; lock; changelog entry |
| C4 | Module blocks in 54 Python files, series: engine, other frozen, tests helpers, shipped templates and twins, the pinned group last. Sonnet. | C3 | blocks; lock; empty or explained list |
| C5 | Closing runs and store fill on the Mac (`run -n`), then Security Review of the whole diff (a fresh agent on a larger model; edits nothing). | C4 | graph results; appended review |

**C1.** Create `dev/plans/2026-11-30-promise-blocks-for-guarded-files-plan-2--appendix.md` (a separate file because about 90 rows with test and assertion references cannot sit in the plan; the sibling name lets `dev/tools/archive.py` archive it with the plan). C1 is two sessions (the 88 rows; one session for the Markdown and Python-template rows, one for the rest). A scratch script reads the plan 1 appendix and the committed tree; the appendix holds results only. One row per file of the 88: its kind, signed class, twin, pin and help-text flags (from plan 1's Files table); each guarding test; for each pair the plan 1 outcome (`DROP`, `FN`, `FN-NEW`, `WHOLE-a/b/c`, `open`) read as: **no function narrowing is done here, so `FN` and `FN-NEW` rows keep the whole-file guard and the file gets a block; an `open` row stays whole unless the early review orders otherwise; the one `DROP` row (below) is applied**; the drafted promise sentences, each with `path::node` and the assertion line; and the Markdown or Python style rule. A file whose guarding tests assert only that it is installed unchanged gets the one promise that assertion shows (shipped unchanged into the adopter's tree), never an invented behavior. The pin search is rerun for every file: `shasum -a 256 <file>`, then `git grep -n -F -e <64 hex> -- . ':!dev/.cairn/cairn-lock.yml' ':!tests/fixtures/gate_manifest.json'`; a holder that loads or checks the file marks it `pinned`. **Early review point.** Before C2, a fresh agent on a larger model (not C1's author) does a Security Review of: the eight folder rows below, the `DROP` row, every `open` row, the pinned route, the ten help-text decisions, and the promise sentences of every frozen, cascade, engine and pinned file, and all 34 shipped Markdown sentences (shipped text agents read), the other Python sentences sampled and the sample named. Its pass is appended here; C2 to C4 wait for ACCEPT.

**C2.** The eight folder rows. Each says what the test reads (from the code read for this plan, not from the old guard), the exact new `Guards:` lines, and how an edit to a file it reads still makes it stale. Every kept or named entry gets a `Whole-file guard reasons:` line that says it is an input the test reads, not a promise it guards.

| Test (signed; exempt) | What it reads | New `Guards:` lines (replacing the `templates/` or folder line) |
|---|---|---|
| `tests/test_upgrade.py` (frozen; exempt: guards `install/_scaffold/`, refusal tests) | Checks every installed template. `TestLockfile` compares each lock record's hash with the file on disk (line 122) and each mergeable record's base cache with the raw template (129 to 139); six `verify_integrity.verify(...) == 0` assertions follow a whole install (277 to 387). It also asserts on the content of `core/AGENTS.md`, `core/VENDOR.md`, `core/NOTICE.md`, `core/RULES.md`, `core/CHANGELOG.md`, `core/dev/PLANNING.md`, `core/dev/modules/README.md`, `modules/team-gated/code_map.py`, `optional/CONTRIBUTING.md` (383 to 384) and the `architecture-review` and `python-security` module files. | keep `templates/`; waits for named file sets (the installed template set: `TestLockfile` and the `verify_integrity` assertions check every installed file). The second stored-hash plan's file sets are to cover every installed template. |
| `tests/test_upgrade_module_additions.py` (frozen; exempt: guards `install/_scaffold/`, refusal tests) | Each upgrade reads the whole real tree; only the files named here have content, presence or hash asserted. It asserts on the module that ships `_intent/` (seven files, `_PKG_DSTS`, and the facade `intent.py`), the lock source key and manifest line of `core/dev/upstream/foldback.md`, the staged collision bytes of `core/CHANGELOG.md` and `core/RULES.md` (lines 1030 to 1110), `core/AGENTS.md` (574), and `core/dev/PLANNING.md` and `core/dev/modules/README.md` (395 to 440, many tests: appended task text, inventory, hardlink cases). `--adopt-module dual-review` tests assert `dev/modules/dual-review.md` is absent after a refusal (731, 750), so `dual-review.md` is named. The 22-module test (`test_each_first_adoption_appends_its_task_after_original_board`, `_ADOPTION_MODULES`) asserts four lines of task text that `install/_scaffold/install.py` generates (lines 1267 and 1292), not the module documents; `--adopt-module coordination-tiers` asserts only exit codes and that `PLANNING.md`, the inventory and the lock are unchanged. Those module documents are only copied. | remove `templates/`; add `templates/core/AGENTS.md`, `templates/core/CHANGELOG.md`, `templates/core/RULES.md`, `templates/core/dev/PLANNING.md`, `templates/core/dev/modules/README.md`, `templates/core/dev/upstream/foldback.md`, `templates/modules/team-gated/dual-review.md`, `templates/modules/team-gated/intent.py`, `templates/modules/team-gated/_intent/` (the seven-file package it asserts as a set) |
| `tests/test_module_roster.py` (ordinary; not exempt) | Only the names of `*.md` files in each module folder, `templates/modules/*/` (line 41). | `templates/modules/` replaces `templates/` |
| `tests/contract/test_cairn_prefix_links.py` (ordinary; not exempt) | Reads every `*.md` under `templates/` (`rglob`) and checks backticked tokens. | keep `templates/`; waits for named file sets (walks Markdown only; the syntax cannot say so) |
| `tests/test_security_lint.py` (frozen; exempt: security family, release-required) | The set of every `*.py` under `templates/` (`_templates_py_on_disk`) against the release scan's targets. | keep `templates/`; waits for named file sets (walks Python only) |
| `tests/test_review_stance_in_shipped_files.py` (ordinary; not exempt) | Every `.md`, `.yml`, `.txt` file under `templates/core/` (`_mergeable_template_files`, parametrized per file). | keep `templates/core/`; waits for named file sets |
| `tests/test_skills_security.py` (frozen; exempt: security family) | `templates/skills/*/SKILL.md` by glob (two files today) plus `session.py` and `vendor_targets.yml`. | keep `templates/skills/`; waits for named file sets (a new skill's `SKILL.md` is picked up by the glob) |
| `tests/test_security_stack.py` (frozen; exempt: security family) | Names `dev/measurement/pip-audit-closure-ratio.md` in `Guards:` (line 37) and defines `_CLOSURE_RATIO_RECORD` and `_THRESHOLD_RE` (lines 2244 and 2245), which nothing reads. The file exists in this checkout but is untracked and ignored (`.gitignore:21`, removed from Git by `390ea1d8`), so plan 1's script called it unresolved and the graph cannot see it. | remove that one line. Stale-after: none, because the graph never saw the file and no assertion reads it; the dead constants are left (no code edit). The early review confirms the removal. |

**The rule for the upgrade rows.** A template is named when the test asserts on its content, its presence or absence, or its hash. A template that a whole-tree install only carries along is not named. A test that asserts on every lock record or calls `verify_integrity` on a whole install keeps the folder guard until named file sets exist. The worksheet row of `tests/test_upgrade_module_additions.py`, the one test of the two that loses its tree guard, lists every named template with the line that asserts on it, and the early Security Review checks the list against the test source (these are security-exempt tests, so both rows stay in that review). **Stale-after (S4):** its guards on `install/scaffold.py`, `install/_scaffold/upgrade.py`, `install.py`, `lockfile.py`, `config.py` and `merge.py` stay, and so do the named templates. **What is given up:** an edit to an unnamed template (or adding or deleting one) that breaks an upgrade no longer makes `tests/test_upgrade_module_additions.py` stale. What would still catch it: a test that guards that template by name (most shipped templates have one or more), the folder-guard tests that stay (`test_cairn_prefix_links`, `test_security_lint`, `test_review_stance_in_shipped_files`, `test_skills_security`, for what they check), the store fill in C5 (once), and the re-anchor runbook's full plain-`pytest` run. The release certification run is not on this list: it keeps an earlier receipt for a test the graph does not select (`dev/rules/certifying-runs.md`, "Keep an earlier receipt"). The early review accepts or rejects that trade for `tests/test_upgrade_module_additions.py`.

The one drop: remove `templates/skills/_lib/session.py` from `tests/test_skill_contract.py`'s `Guards:` (ordinary, not exempt; the test only globs `templates/skills/*/SKILL.md`; stale-after: none; plan 1 appendix pair, rule 3). *Measurement:* in a scratch worktree at C2's commit, plant a promise-comment edit in `templates/core/OPERATOR.md` and add a file under `templates/core/`; `python -B dev/tools/test_graph.py select HEAD~1 HEAD` should print 5 and 4 files (predicted from the planting at `e72e560d`, where changing both upgrade tests gave 4 and 3); record the actual.

**C3.** The 34 shipped Markdown templates, by folder: `templates/core` (10: four top files and six under `dev/`), `templates/modules/default-on` (6), `templates/modules/team-gated` (12), `templates/onboarding` (5), `templates/skills/session-end` (1); the exact paths are the worksheet's. Add one `<!-- promises: ... -->` comment per file, by exact replacement, third person, per the content rules. The 34 fall into three cases by their record in `dev/.cairn/cairn-lock.yml` (measured by the plan review: 1, 22 and 11). *No record* (11: the five onboarding documents and six modules Cairn does not install): edit the template only; there is no installed copy and no lock entry. *Verbatim* (1): edit the installed copy identically in the same commit, then finalize its lock hash with `python install/scaffold.py upgrade --target . --finalize <installed path>`. *Non-verbatim* (22): the installed copy (Cairn's own `AGENTS.md`, `RULES.md`, `dev/PLANNING.md` and the other 19) is Cairn's own text and is **not** touched by hand, so a template's new comment is not copied into it; run `--finalize` only when `python install/scaffold.py upgrade --plan --target .` shows the template's new hash as stale for that record, and the worksheet names which. `--finalize` records the installed content's hash and the upstream base for later fork detection; it never rewrites the installed file. A later `upgrade` carries the new comment into an adopter's or Cairn's copy by the 3-way merge, and a mergeable file with local edits can show a conflict. (The `OPERATOR.md` precedent `57db1075` edited both copies because that file's installed text is meant to match; it is not the rule for the other files.) Run `python dev/tools/content_scan.py <file>` (exit 0), `claim_check.py` and `link_check.py` on each edited file. Each worksheet row names every guarding test that reads the file's content or compares it with another copy, and those tests (not only the parity ones) run with plain `pytest` once per series step. A promise must not contain a string a test counts or parses (for example `test_slot_seed_count_matches_source` counts `* [seed;`). Add the one changelog entry. The entry says plainly: added comments describing what each file promises; files with local edits may need a merge on upgrade; and an adopter whose edited copy of a tool still holds the old `git_read.py` pin will refuse to load the new `git_read.py` until that copy is updated.

**C4.** The 54 Python files, module docstring blocks only (a `Promises:` section at the end of the docstring; no function or class docstring changes, so the AST baseline gains no CHANGED or REKEYED symbol from them). Series, each file or twin pair one commit with the shrinking-list entry removed in the same commit: (1) the 12 engine files (`install/_scaffold/__init__.py` already has a `# Promises:` comment at line 37, which is not a docstring block: C4 moves its sentences into a `Promises:` section of the module docstring and deletes the comment); (2) other frozen files (`dev/tools`, `release/`, `install/verify_integrity.py`, `tests/` helpers) and the three unsigned `dev/tools/test_graph_*.py`; (3) the shipped Python templates with their twins, byte-identical, lock finalized; (4) the pinned group last. A frozen `dev/tools` file that has a shipped twin goes in series (3) with that twin. *Help-text files* (10: `install/_scaffold/cli.py`, `release/check_release_test_members.py`, `release/repin.py`, `tests/_ast_attest.py`, `_gate_manifest.py`, `_gate_preflight.py`, `_gate_reanchor.py`, `_oracle.py`, `replay_ordinary_c2_mutants.py`, `tier_inventory.py`, which the roster plan moves to `dev/tools/test_graph_roster.py` with `git mv`; that plan lands first and the row follows the new name): rule: put the block last in the docstring; where the file defines a command-line parser (the worksheet lists which), record `python <file> --help` before and after, the only difference being the added section; only `cli.py`'s help is adopter-visible, and its guard-anchor line `# Inline token values (mechanical substitution)` must stay, with `tests/test_profile_grammar.py` run once. If that test fails or the added text would show a marker, the file stays on the list with the reason. *Pinned group* (`git_read.py` and `prose_diff.py`, both copies): land in one commit the block edits, every pin holder's changed hash literal (the classes: the twins under `dev/tools/` and `templates/`, the template-only holder `templates/modules/default-on/measurements.py`, the test helpers `tests/gauge.py`, `tests/measurements.py` and `tests/gen_legacy_code_review_passes.py`, `install/_scaffold/lockfile.py`, and the lock; the review's search reproduced 19 holders for `git_read.py` and 2 for `prose_diff.py`) (19 holders measured for `git_read.py`; 2 holders, both `exact_replace.py` copies, for `prose_diff.py`; `prose_diff.py` is itself a holder, so `git_read.py` goes first), both twins, and the lock (`scaffold.py upgrade --finalize`). The changed pin in `install/_scaffold/lockfile.py` is a CHANGED or REKEYED symbol by `tests/_ast_attest.py` and is the Maintainer's under `release/AST_BASELINE_RUNBOOK.md`. If the early review declines this route, the four files stay on the shrinking list with that reason and the plan says so at C5. At the end the list is empty, or the plan names each remaining entry and why.

**C5.** *Closing runs.* From a clean detached worktree outside the repo at C4's commit: `python -B dev/tools/test_graph.py coverage BASE HEAD`, then `python -B dev/tools/test_graph_run.py run --cross-platform -n 4 --files <list>` on the Mac (worker processes, per `dev/rules/testing.md`) for the edited test files and the files the coverage report names, then the store fill: every test file not green on the Mac. A block edit selects its file's guards and callers (47 files for one `install.py` block in my scratch sample), so the lists are large; each run needs the Maintainer's approval in chat of "host: Mac; files: <list>" with the graph's preview counts, every time. The runner's own test files run with plain `pytest` (record command and result). Linux and Windows are board waits. After the Maintainer's signing, the six tests that guard the signed fixtures go stale again and are rerun then. `-n` cannot be combined with `--certification` or `--release-spot-check`, and this plan does not certify. *Security Review.* Reads all 14 shipped Python templates in full (Rule 7: template Python stays protected), and the diff: every edit is a worksheet row; each promise maps to an assertion; no exempt or receipt guard was dropped; each stale-after cell holds; frozen, cascade, engine and pinned files read fully. Plants: remove one block from a scratch copy and add an unlisted whole guard; the shrinking-list test must fail each time.

## Acceptance criteria

- **C1.** The appendix has a row for each of the 88 files with drafted promises and their assertions; the pin search is rerun; the early review ends ACCEPT or lists findings, and states the split decision.
- **C2.** The eight rows are applied exactly; every kept or named entry has a reason line saying it is an input the test reads; `select` on the two plants prints the recorded counts; no exempt test lost a guard outright.
- **C3.** Each edited Markdown template has one third-person block, `content_scan.py` exits 0 on it, links and claims pass, the lock matches (`upgrade --plan` shows no stale hash for it), and the changelog entry exists.
- **C4.** Each Python file has a module block whose every promise names a test and an assertion; help output differs only by the added section; twins are byte-identical (`cmp`-style hash check); the pinned group lands whole or stays listed with its reason; `tests/test_test_graph_port.py`'s list is empty or explained.
- **C5.** The recorded runs and a Security Review pass: ACCEPT or findings with exact words.

Tests: no new test (plan 1's shrinking-list test is the check). Security preflight: S1 the help text of ten docstrings is user-visible (rule above); S2 the list test fails without a block; S3 plain `pytest` on `tests/test_test_graph_port.py`; S4 as above; S5 `text_guards` waits for the tool.

## Scope delta

**Scope delta**: preserved. The proposal's narrowing of the most-shared guards (part 5) and the function blocks were cancelled by the Maintainer in plan 1; the eight Markdown files outside `templates/` and path text stay queued as the proposal assigns.

## Verification

**Changed promises.** The promise of each of the 88 files (owner: the file); the `Guards:` lists of nine test files (owner: each). No behavior changes; docstrings and comments only.

**Signing list and AST rule (derived at the end of C4, never guessed).** This plan adds: (1) frozen and cascade files edited, `git diff --name-only BASE HEAD` intersected with the keys of `frozen_files` and `cascade_mutable` (estimated 36 product files plus up to 5 test files and the pin holders; the exact count is the result); (2) ordinary test files edited (report-only notes); (3) the AST list, `install/_scaffold/*.py` only: module docstrings change no symbol, so only the pin literal in `lockfile.py` (if the pinned group lands) is a CHANGED or REKEYED item, derived by `_ast_attest._merge_current` and `_classify`; the baseline JSON and `tests/fixtures/scaffold_ast_known_new.json` are the Maintainer's to regenerate (`release/AST_BASELINE_RUNBOOK.md`); after the pinned group lands they stay red until the signing (`FROZEN-MODIFIED` and the REKEYED `Assign:_GIT_READ_SHA256`); (4) the install lock, finalized per commit. Until the Maintainer re-anchors and signs, the gate-manifest and AST-baseline checks stay red (`tests/test_ast_attest.py` already fails). Only the Maintainer re-anchors and signs.

**Board waits** (owner: the Maintainer-side Cairn Developer session; none blocks finishing): Linux and Windows graph results; the Maintainer's re-anchor and signing.

**Not checked.** I ran no test and no graph `run`, `status` or `certify`. I ran `select` on planted edits in a scratch worktree (6 selections) and read the seven tests only where cited, not in full; for `tests/test_upgrade_module_additions.py` I found its template reads by searching for template paths and reading the cited lines, so a content assertion on another template may be missed; I did not read all 3,577 lines of `tests/test_upgrade.py` (the security review read them for the lock-integrity checks). I did not read `release/AST_BASELINE_RUNBOOK.md`, the 88 files' guarding tests or the plan 1 appendix beyond its column rules and counts. The 85-files-with-blocks figure and the pin holder counts come from plan 1's search and my earlier scratch run.

## Plan review -- Claude Sonnet 5.5 (Reviewer, Internal) -- 2026-11-30

**Verdict: REVISE. 2 blocking, 7 non-blocking.** Over the 350-word target (about 640) because the two blocking findings carry replacement words.

**Foundations.** *Steelman:* the Maintainer wants no tree guard unless needed and the signing to hold the finished graph, so folder guards go, each wholly guarded file states a promise and the list test (plan 1) keeps it honest. *Safest simpler alternative:* keep the plan, but let the early review decline any file whose only truthful promise is "shipped unchanged". *Dissent:* none on direction. Checked: 34 Markdown and 54 Python files, 14 template Python files, 10 help-text files, 4 pinned files and the 96-row list reproduce from plan 1's appendix. The other 8 are the Markdown files outside `templates/`, which stay on the list (this plan says "wait" but never says so beside "88"). The `templates/skills/_lib/session.py` drop and the dead `pip-audit-closure-ratio.md` guard are right (`git ls-files` empty, `.gitignore:21` matches, `_THRESHOLD_RE` appears once).

1. **Blocking. C2 misses templates the two upgrade tests assert on, and its "rest of the tree is not asserted on" is false** (both install the whole real tree, `--cairn-root CAIRN_ROOT`, and compare lock hashes). Missed: in `tests/test_upgrade.py`, `core/NOTICE.md` (927-945), `core/RULES.md` (2567-2630), `core/dev/PLANNING.md` (2656-2705), `core/CHANGELOG.md` (2745); in `tests/test_upgrade_module_additions.py`, `core/AGENTS.md` (574), `core/dev/PLANNING.md` and `core/dev/modules/README.md` (395-440, many tests). Module docs adopted by `--adopt-module` (22 modules) were not traced. Add these paths to the two "New Guards" cells; replace "The rest of the tree is installer material, not asserted on" with "Each install reads the whole tree; only the files named here have content asserted."
2. **Blocking. C3's lock rule has two cases; there are three.** Of the 34: 1 verbatim, 22 non-verbatim, 11 with no lock record (5 onboarding, 6 uninstalled modules and `core/dev/modules/README.md`). The OPERATOR precedent (`57db1075`) edited both copies of a non-verbatim file. Replace the rule with: "No record: edit the template only. Verbatim: edit the installed copy identically. Non-verbatim: do not touch the installed copy (AGENTS.md, RULES.md, PLANNING.md and the other 21 are Cairn's own text); run `--finalize` only if `upgrade --plan` shows the template's new hash as stale for that record, and the worksheet names which."

Non-blocking:
3. Early review samples all Markdown sentences. These 34 are shipped, agent-read text; read all 34 (one line each).
4. A promise must not contain strings a test counts or parses (`test_slot_seed_count_matches_source` counts `* [seed;`). Name each guarding test that reads the file's content in the worksheet row and run those, not only parity tests.
5. No grain rule for files with many tests (`install.py` 39, `session.py` 18). Add: "at most one promise per distinct behavior; at most six per block; draw from the tests' `Whole-file guard reasons:` lines first."
6. Example sentences: `solo-greenfield.md` "Supplies the preset's day-one seed tasks, each becoming one plain checkbox task on the adopter's board" (`test_slot_seed_count_matches_source`). `layout_catalog.py` "Lists the reviewed installer ownership rows that the install manifest is compared with" (`tests/test_manifest.py`). `tests/gauge.py` "Assigns a path to one of four buckets, or reports it unclassified" (`tests/test_replacement_tools.py:385`).
7. `install/_scaffold/__init__.py` already has a `# Promises:` comment, which is not a docstring block; C4 must move it.
8. Adopter view: the changelog entry should say "comment only, no behavior change"; mergeable files may merge against local edits.
9. Fold plan moves `tier_inventory.py` (`git mv`); the row follows the new name. Pinned group is workable in one commit (git_read first, 19 holders plus twins), and the Maintainer's AST item `Assign:_GIT_READ_SHA256` is correct (known-new, REKEYED). Gate-manifest and AST claims check out (`FROZEN-MODIFIED` holds; module docstrings are exempt). After the signing, the six tests guarding the signed fixtures go stale again; say so in C5. Scope says "eight test files", Verification says nine.

**Size.** C1 (88 rows) is two sessions; the rest fit. **Plan wrong if** the early review finds a promise no assertion shows. **Not covered:** the other five folder tests' bodies, all 54 guarding-test sets, `content_scan` on Python, C5's cost. Elapsed and tokens: unknown.

## Response -- Claude Sonnet 5.5 (author) -- 2026-11-30

Both blocking findings are fixed in the operative cells and each non-blocking one is answered. The Internal Security Review is still owed, so the status stays `awaiting-plan-review`.

1. **Blocking 1, fixed.** The false sentence is replaced: each install reads the whole tree, and only named files have content, presence or hash asserted. The two upgrade rows now name the templates the review listed plus the module files I traced: `tests/test_upgrade.py` adopts `architecture-review` (3 files) and `python-security` (2) and asserts their presence, hash or absence, so those are named (12 templates in all). `tests/test_upgrade_module_additions.py` asserts the absence of `dev/modules/dual-review.md` after a refusal, so `dual-review.md` is named (9 entries in all); its 22-module test asserts task text that `install.py` generates, and its `coordination-tiers` tests assert exit codes and unchanged files, so those module documents are only copied. The rule (content, presence or absence, or hash) is stated, with what is given up and what still catches it. Both rows stay in the early Security Review.
2. **Blocking 2, fixed.** C3's lock rule has the three cases (11 no record, 1 verbatim, 22 non-verbatim) with what `--finalize` does and does not do; Cairn's own `AGENTS.md`, `RULES.md` and `PLANNING.md` are not touched, and a later upgrade carries the comment by the 3-way merge.
3. **Non-blocking 3, applied.** The early review reads all 34 shipped Markdown sentences.
4. **Non-blocking 4, applied.** A promise may not contain strings tests count or parse; each worksheet row names every content-reading guarding test, and those run.
5. **Non-blocking 5 and 6, applied.** The grain rule (one promise per behavior, at most six, from the reason lines first) and the three example sentences, marked as examples.
6. **Non-blocking 7, applied.** C4 moves `install/_scaffold/__init__.py`'s `# Promises:` comment into the docstring and deletes the comment.
7. **Non-blocking 8, applied.** The changelog entry says comments only, no change in behavior, and that local edits may need a merge.
8. **Non-blocking 9, applied.** The tier-inventory row uses `dev/tools/test_graph_roster.py` and says the roster plan lands first; C5 notes the six signed-fixture tests go stale after the signing; "eight" versus "nine" is reconciled; the Build summary says 8 of the 96 stay listed. C1 is stated as two sessions.

**Not checked.** I ran no test or graph command. I read the `--adopt-module` tests only at the lines cited, not every case of the 22-module test; I did not re-check the review's line numbers for `NOTICE.md`, `RULES.md`, `PLANNING.md` or `CHANGELOG.md`; the 11, 1 and 22 lock-record counts are the review's.

**Elapsed**: unknown. **Tokens**: unknown.

### Withdrawn / superseded commitments

- "The rest of the tree is installer material, not asserted on" is withdrawn (finding 1).
- The two-case lock rule ("verbatim, or any other gets `--finalize`") is withdrawn (finding 2).
- "Eight test files" for C2 is replaced by nine.


## Internal Security Review -- Claude Opus 5.5 (Reviewer) -- 2026-11-30

```
Reviewed commit: 5cc7dace
```

**Obligation**: Internal Security Review
**Tier**: Internal
**Verdict**: REVISE
**Findings**: raised (2 blocking)
**Elapsed**: about 15 minutes by wall clock
**Tokens**: unknown

Over the 350-word target (about 700) because both blocking findings carry replacement words. Measured by reading, a `Guards:` scan of `tests/`, a pin search and one scratch install; I ran no test or graph command.

**Steelman.** The plan carries the proposal's three Security Review limits (pins, S4, scanner), keeps every exempt row in an early review, and adds no code path.

1. **Blocking. `tests/test_upgrade.py` asserts on every installed template, so its list breaks the plan's own rule.** `TestLockfile` checks each lock record's hash against disk (line 122) and each mergeable record's base cache against the raw template (129-139); six assertions of `verify_integrity.verify(...) == 0` follow a whole install (277-387). That is the lock-integrity property. Also missed: `templates/optional/CONTRIBUTING.md` (content, 383-384). After C2, 49 of 135 tracked templates have no by-name guard in any other test, and none of the eight other tests that call `verify_integrity` guards them. The plan's catchers are weaker than stated: release certification keeps an earlier receipt when the selector leaves the test unselected (`dev/rules/certifying-runs.md`, "Keep an earlier receipt"), and the store fill happens once. An edit such as CRLF bytes, a stray `{{token}}` or an unbalanced `cairn:if` in an unnamed template would make a fresh install fail its own tamper check, and no test would rerun. The failure is fail-closed, not an escape, but it trains adopters to ignore the integrity check. `tests/test_upgrade_module_additions.py` may lose the tree guard: I found no whole-lock loop or `verify` call, and its refusal tests (840-975) use engine mappings and the named `_intent/__init__.py`. In the `tests/test_upgrade.py` row, replace the New `Guards:` cell with: "keep `templates/`; waits for named file sets (the installed template set: `TestLockfile` and the `verify_integrity` assertions check every installed file)". In the rule paragraph, after "only carries along is not named." add: "A test that asserts on every lock record or calls `verify_integrity` on a whole install keeps the folder guard until named file sets exist." Delete "the release certification run," from "What would still catch it".
2. **Blocking. Per-sentence checks for agent-read promise text.** The installer keeps every comment (scratch install: `OPERATOR.md`, substituted, keeps its `promises:` line in the installed file and the base cache; verbatim Python copies byte for byte). Keep them; stripping is an engine change and breaks base-cache equality. `install/SAFETY.md` Rule 7 says scanner silence does not establish safety. After "`promises:` never joins the scanner's exempt markers." add: "The early review checks each shipped sentence, and each of the ten `--help` blocks: its subject is the file; it uses no second person, no modal addressed to a reader and no conditional directive; it names no command, URL or address; it is no weaker than the body on any rule it touches; it contains no `-->`, `{{`, `cairn:` or task syntax (otherwise it is installer structure, protected under Rule 7); the comment is one line outside any `cairn:slot`, `cairn:if` or merge region."

Non-blocking:
3. *Pins.* My search reproduces 19 holders for `git_read.py` and 2 for `prose_diff.py`; no holder is itself pinned except `prose_diff.py`. Name the classes in C4: twins under `dev/tools/` and `templates/`, the template-only holder `templates/modules/default-on/measurements.py`, the test helpers (`tests/gauge.py`, `tests/measurements.py`, `tests/gen_legacy_code_review_passes.py`), `lockfile.py` and the lock. After that commit, these stay red until the signing: `FROZEN-MODIFIED` and the REKEYED `Assign:_GIT_READ_SHA256`. Verification (3) should say the baseline and known-new JSON are the Maintainer's to regenerate (runbook lines 29-30). The changelog's "no change in behavior" is untrue for an adopter whose edited holder keeps the old pin: it refuses to load the new `git_read.py`. Say so.
4. C5's Security Review should read the 14 shipped Python templates in full (Rule 7: template Python stays protected).
5. A frozen `dev/tools` file with a template twin goes in series 3 with that twin; say so.
6. Per module block, both reviews check that each sentence would fail its named assertion if false, and that refusals the exempt guarding tests assert come first within the six. A narrow block hides no body edit from its own guards, but it shows promises green that no test checks, and it skips callers' tests when behavior changes under an unchanged block.
7. Workers: the runner refuses `-n` with `--certification` and `--release-spot-check` (`test_graph_run.py` 3680-3684, 3727-3731), so C5 cannot certify with workers.
8. The dead guard and the `session.py` drop remove no evidence: nothing reads the ignored file, `test_skill_contract.py` only globs `SKILL.md`, and `tests/test_skills_security.py` keeps `session.py`.

**Not covered.** Every one of the 3,577 lines of `tests/test_upgrade.py`; the per-sentence wording (none is drafted yet); receipts for skill copies; Linux or Windows; the 54 guarding-test sets.

## Response to the Internal Security Review -- Claude Sonnet 5.5 (author) -- 2026-11-30

Both blocking findings are fixed in the operative cells. The status is `ready-to-implement`: both required plan reviews are answered.

1. **Blocking 1, fixed.** `tests/test_upgrade.py` keeps `templates/` and waits for named file sets, because `TestLockfile` and the six `verify_integrity` assertions check every installed template. C2's rule now says a test that asserts on every lock record or calls `verify_integrity` on a whole install keeps its folder guard. `tests/test_upgrade_module_additions.py` loses the tree guard as planned, with its 9 named entries; `templates/optional/CONTRIBUTING.md` is in the `test_upgrade.py` row's reads (it is moot there because the tree stays). "The release certification run" is deleted from what still catches an unnamed-template edit, with the reason. The Build summary now states: removed (`test_upgrade_module_additions.py`), narrowed (`test_module_roster.py`), kept waiting for sets (five tests), and the predicted selection counts 5 and 4 (from 7 and 6), to be measured at C2.
2. **Blocking 2, fixed.** The reviewer's per-sentence checks apply to all 34 shipped Markdown comments and the ten `--help` blocks, with the finding that the installer keeps promise comments in installed files and the base cache (measured by the reviewer in a scratch install) and that stripping them would be an engine change this plan does not make.
3. **Non-blocking 3, applied.** C4 names the pin-holder classes and the changelog says an adopter whose edited copy keeps the old pin will refuse the new `git_read.py`; Verification says the baseline and known-new JSON are the Maintainer's to regenerate and stay red until the signing.
4. **Non-blocking 4, applied.** C5's review reads the 14 shipped Python templates in full.
5. **Non-blocking 5, applied.** A frozen `dev/tools` file with a twin goes with the twin in series (3).
6. **Non-blocking 6, applied.** The per-block checks (each sentence fails its assertion if false; refusals first) and the two risks of narrow blocks.
7. **Non-blocking 7, applied.** C5 notes `-n` cannot combine with `--certification` or `--release-spot-check` and that the plan does not certify.
8. **Non-blocking 8, noted.** No change; it confirms the dead guard and the `session.py` drop remove no evidence.

**Not checked.** I ran no test or graph command. I did not re-verify the review's measurements (the 49 of 135 unguarded templates, the lines of `test_upgrade.py`, the scratch install) and the 5 and 4 selection counts are set arithmetic, not a new planting.

**Elapsed**: unknown. **Tokens**: unknown.

### Withdrawn / superseded commitments

- Replacing `tests/test_upgrade.py`'s `templates/` guard with a named list of 12 templates is withdrawn (finding 1); the 4 and 3 selection prediction is replaced by 5 and 4.
- "The release certification run still catches an unnamed-template edit" is withdrawn (finding 1).
- "Comments only, no change in behavior" in the changelog entry is replaced by the pin wording (finding 3).

## Plan change -- Claude Fable 5.2 (Implementation) -- 2026-11-30

Order only; no file's edit, guard or promise sentence changes. Status stays `ready-to-implement`.

1. **C1 starts before the stored-hash plan's code chunks are committed.** The start condition holds C1 until `2026-11-30-results-store-promise-block-hashes.md` has committed its code, because that plan rewrites `dev/tools/test_graph.py`, `dev/tools/test_graph_run.py` and `tests/test_test_graph_port.py`. C1 writes one new file (the appendix) and edits nothing else, so it cannot collide. C1's first session (the 34 Markdown rows and the shipped Python-template rows) starts now. Its second session writes the rows for the three `dev/tools/test_graph_*.py` files last, after the stored-hash plan's C3 commit, from the code as it then stands. C2 to C5 keep the start condition as written.
2. **One C2 row is already applied.** The dead guard line in `tests/test_security_stack.py` was removed at `0f0883b7`, because plan 1's guard test failed on a clean checkout while the line stayed. Plan 1's code Security Review read that commit and accepted it (`1b73d3ba`). C2 skips that row; the early review need not confirm it again.
3. **Two items carried from plan 1's code Security Review** (`1b73d3ba`, both non-blocking) are fixed under plan 1 before it is archived, not here: the guard test reads tracked files only, and an empty `Promises:` heading does not count as a block.

**Why now.** The Maintainer wants every promise-graph plan landed before the step 2 signing ("I'd prefer the step 2 signing to reflect our \"complete\" promise-graph implementation.", chat, 2026-11-30); the worksheet is the longest read-only step and waits on nothing it reads.

## Implementation record: C1, session 1 -- Claude Sonnet 5.5 (Implementation) -- 2026-11-30

Role: Implementation. Session 1 of C1 is written: 53 of the 88 rows are in the worksheet (`dev/plans/2026-11-30-promise-blocks-for-guarded-files-plan-2--appendix.md`) and the other 35 are listed by name for session 2; 53 + 35 = 88, and my count from the plan 1 appendix matches the plan's 54 Python and 34 Markdown.

- **Rows:** Markdown templates 34 (core 10, default-on 6, team-gated 12, onboarding 5, session-end 1); Python templates 14; byte twins 5 inside the 88, and a sixth twin outside it (the portable-sweeps runner, which a test requires to stay byte-identical).
- **Sentences:** 152 drafted (72 Markdown, 80 Python). Six Markdown files got "no assertion found" and no sentence: `api-access-security.md`, `architecture-review.md`, `content-security.md`, `documentation_plan_template.md`, `model-selection.md`, `web-hosting-security.md`.
- **Scanner:** `content_scan.py` exits 0 on all 42 scratch comments; my own checks found no imperative word, token or second person.
- **Pin search:** rerun for all 54 paths; four rows are pinned (`git_read.py` 19 holders, `prose_diff.py` 2, template and twin each), as in plan 1.
- **Read differently:** the plan says a non-verbatim installed copy is not edited by hand, but five tests require Cairn's own copy to equal the template (security-verification, model-selection, testing-discipline and two onboarding documents), so those edits need the copy changed too. The four pinned files are rows here, not session 2's. Details: the worksheet's "Where the plan and the code disagree".

**Not checked.** I ran no test, no graph command and no `upgrade --plan`, so which non-verbatim lock hashes go stale is not recorded. I read the cited assertions, not each guarding test in full; where a test only names a file inside a helper, the row says so and no sentence comes from it. The plan 1 outcomes and exempt flags are copied from its table.

**Elapsed**: unknown. **Tokens**: unknown.

## Implementation record: C1, session 2 -- Claude Sonnet 5.5 (Implementation) -- 2026-11-30

Role: Implementation. Session 2 wrote 32 of the 35 remaining rows in the worksheet (`dev/plans/2026-11-30-promise-blocks-for-guarded-files-plan-2--appendix.md`): the 12 engine files, `install/verify_integrity.py`, 4 files under `release/`, 14 test helpers and `dev/tools/test_graph_roster.py`. Three rows are `waits: stored-hash plan 1 C3` (`dev/tools/test_graph_certify.py`, `dev/tools/test_graph_coverage.py`, `dev/tools/test_graph_environment.py`): none of that plan's commits is in `git log -8 -- dev/tools/`. 53 + 32 + 3 = 88.

- **Sentences:** 141 drafted, refusals first, each from an assertion read. No file lacks one. The scanner exits 0 on all 32 scratch comments; my own checks found no imperative word or token.
- **Help text:** ten files use the docstring as parser help (the plan's ten, with the roster module in place of the old tier inventory). `--help` exits 0 on each; line counts are in the rows. Eight would show the added block; `release/repin.py` and the roster module show only the first paragraph. `install/_scaffold/cli.py` is recorded through `install/scaffold.py`.
- **Engine:** every block goes in a module docstring and changes no symbol; none needs another place. The `# Promises:` comment of `install/_scaffold/__init__.py` is quoted in its row.
- **Pin search:** no code or data holder for any of the 32; four helpers are held only by `dev/ceremony-record.md`.
- **Open points** for the early review are in a new worksheet section: the six no-assertion templates, the five copies a test requires to equal their template, the sixth twin, and six doubtful sentences.

**Not checked.** I ran no test and no graph command, only `--help` on eleven files. I read the cited assertions, not each guarding test in full. For `tests/test_verify_counts.py` the sentences describe what its helpers prove, which may not count as promises. The three waiting rows are unwritten.

**Elapsed**: unknown. **Tokens**: unknown.

## Implementation closeout -- Claude Fable 5.2 (Implementation) -- 2026-11-30

The Maintainer, chat, 2026-11-30: "Finish the promise-blocks. That's just a good thing."

**Works.** 74 of the 85 worksheet files carry a promise block (`7b6205e4`, `e76b522a`, `d49a9f6c`); three test guard lists no longer guard a whole tree (`1f21c459`); the list of files still awaiting a block went from 96 to 25 (`e529802b`).

**Not done.** Eleven files were skipped: six Markdown templates with no assertion to write from, the pinned pair with their twins, three graph tool files and two test helpers. Six doubtful sentences were left out. The early and final Security Reviews this plan named were not held: the Maintainer lightened the review rules the same day.

**Leftovers.** The list `_WHOLE_GUARDS_AWAITING_BLOCKS` in `tests/test_test_graph_port.py` names every file still without a block; its test fails when a new whole-file guard lacks one.

<!-- claim-check-allow: tests/tier_inventory.py -->

## Plan costs

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown |

Commits: 11 before the archive commit (changed the plan or name it).
