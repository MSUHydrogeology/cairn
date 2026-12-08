# Split session.py into components, trust root last

**Author**: Claude Sonnet 5.5 (Strategy)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy
**Decided tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-07
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Decision summary

Cairn splits `session.py` (2,496 lines) into a launcher plus a package of ten component files, one concern per file, with no change in what any command does; the components are Cairn's shared helpers, each given public names in the step that moves it, and the skill-copy refresh code and `skill_copy_receipts.py` become one component, `skill_copies.py` (the Maintainer: "They should absolutely not be two different files"); the installed `dev/tools/skill_copy_receipts.py` is retired on upgrade. The installer loads the shared helpers from the templates folder, as it already loads `git_read.py`, and the extra copy in `install/_scaffold/` is removed (the installer then runs only from a source tree with `templates/` beside it, as `lockfile.py` already assumes). The interpreter-binding, contained-write and encoder parts move last, by cut and paste, each in its own Security-Reviewed step with a byte-identical diff. The order is the one-prune-path plan, then this split, then the Meter rebuild. The installer's three look-alike functions (`_read_regular_bytes`, `_assert_fanout_contained`, `_read_git_pointer`) are replaced by the shared pieces in this same plan, each in its own reviewed step after its pair is compared line by line. This makes the plan larger: one removal step and three replacement steps, in the installer, a protected surface.

Proposed paths: `templates/skills/_lib/_session/` (new package, one file per component).

## Context

The Maintainer asked (2026-12-07, in the [one-prune-path Decision](archive/2026-12-07-claude-one-prune-path.md)) that `session.py` go on the list of candidates to split, and then, "Go ahead with the proposal on session.py". On the first draft they said "I like this logical breakdown." and "We're working on this consolidation gradually. But session.py is shipped to everyone, so we can use its tools as shared helpers, right?"

Measured with `grep` on `def` lines, nothing run: `session.py` has about 90 top-level definitions in ten groups, listed with their line ranges in the table under Proposal.

Dependents (same method, `cmp` for copies): `board.py` loads it by path (line 584); the Meter proposal's step 4 wants `_write_replacing` and `HandoffLock`; 29 test files name it (name search, not `ast`); the template and `dev/tools/` copies are byte-identical. Its docstring calls it a trust root "and that is why it is separate", so the split must not weaken that.

Shipping, checked in the tree: `_SKILLS_MAPPINGS` installs `session.py`, `board.py`, `git_read.py`, `repo_root.py` and `skill_copy_receipts.py` in every profile; `installed_skills()` filters out only `meter.py` and `pulse.py`. `install/_scaffold/lockfile.py` (line 62) loads `git_read.py` from the templates folder with no copy. `skill_copy_receipts.py` (689 lines) is loaded only by `session.py`.

Duplicates in the installer: `install/_scaffold/skill_copy_receipts.py` is byte-identical to the template copy (`cmp`) and `install.py` line 54 imports it. Look-alikes: `_read_regular_bytes` (`security.py` line 35), `_assert_fanout_contained` (`security.py` line 204), `_read_git_pointer` (`install.py` line 591). The Maintainer: "skill_copy_receipts.py looks like a session submodule to me", "If they are installed everywhere then installation can use them, right?" and "For the installer, it should just use whatever behavior it already does, but make it so we don't have divergent copies, or extras."

Why the extra copy exists (git, `grep`): all three copies arrived in one commit, `4602d9f03` (2026-11-25), with no message body; the only description (`dev/plans/archive/2026-12-03-codex-shorter-install-guides.md`, line 69) says what the file does, not why it is a copy; no test asserts the copies match. The Maintainer: "I am almost certain it's an oversight. But we can check that in proposal." Assumed, not shown: no import-path or bootstrap-order need forced it.

On the look-alikes: "I would like for these to be fixed all at once." and "The cost of changes to adopters now is low (mostly me). The cost in the future is potentially much higher". The Strategy session's reading, not the Maintainer's words: "these" means the extra copy and the three look-alikes, and "all at once" means in this one plan. Say if that is wrong.

On order, the Maintainer decided, 2026-12-07: "Also, the session.py split should happen before the meter work--because we can then identify shared helpers to re-use from this split"

## Proposal

The package, with proposed file names. The names are proposed; the Maintainer can change any at the Decision. The Maintainer on the breakdown: "I like this logical breakdown." and on the names: "You proposed a names table before, add that now". Line ranges are from the `def` positions in `templates/skills/_lib/session.py` (2,496 lines) and sizes are approximate; the skill-copy row follows "They should absolutely not be two different files".

| File | From `session.py` lines | What it holds |
|---|---|---|
| `session.py` (launcher) | `build_parser` and `main`, 2403-2496, plus re-exports; about 150 lines | loads the package, re-exports every name other files read, refuses a `_session/` that is a link or outside the tool folder |
| `_session/encoder.py` | 128-350 | `encode_display`: the one place outside text is made safe for the terminal (trust part) |
| `_session/shared.py` | 350-583 | warnings, `LifecycleError`, the git wrappers, agent and session identity, `_state_dir` |
| `_session/contained.py` | 583-850 | link refusal and the read and write helpers that keep file work inside the project (trust part) |
| `_session/interpreter.py` | 849-1200 | picks which Python Cairn runs, and reads git's pointer files (trust part) |
| `_session/git_state.py` | 1205-1340 | working-tree status and the advisory text about work in flight |
| `_session/skill_copies.py` | 1340-1526, plus all of `skill_copy_receipts.py` | refreshes the skill copies each vendor tool reads, and the receipts that own them |
| `_session/start.py` | 1526-1614 | the `session-start` command |
| `_session/lock.py` | 1614-1806 | the handoff lock, its process-alive checks and the designation-marker check |
| `_session/handoff.py` | 1806-2229 | the handoff steps: reflections prune, Meter refresh, intents prune, evolution infer, thread survey |
| `_session/end.py` | 2229-2402 | the `session-end` command and the full handoff |

Correction to the earlier description: the argument parser and `main` (2403-2496) stay in the launcher, not in the session-end file.

1. **Measure first, no seam step.** The tests mostly run the file as a script or load it by path. The plan produces, with `ast`, the tests that import private names and a call graph of the ten groups, and adds a seam only where a test would stop reaching moved code.
2. **Package and launcher.** `session.py` becomes a launcher (argument parsing and `main`, about 150 lines). `board.py` loads it as a loose module (`spec_from_file_location`, no `sys.modules` entry), so the launcher re-exports every name `board.py` and the tests read (`encode_display`, the status vocabulary) and loads `_session/` relative to its own path under any module name; a test loads it the way `board.py` does. The package registers once in `sys.modules` under a private name derived from the launcher's resolved path, so components can import each other, two loads of the same launcher (`board.py` plus a test or another tool) share one package and one `HandoffLock` state, and loads from different paths do not clash; a test loads the launcher twice and checks both. Like `intent.py`, it never executes a `_session/` that is a link or outside the tool folder, and if the folder is missing or refused it prints a plain message and exits non-zero. Installed and template copies stay byte-identical. Not yet read: how the installer and the upgrader copy a package folder into every profile; the plan checks this against how `_intent/` is installed, and adds the folder to the always-installed list.
3. **Move the safe components first**, one per commit: handoff steps, handoff lock, git state, session start and end. The prune code moves as the one-prune-path plan leaves it. Each component gets public names in the step that moves it; the shared helpers (350-583) are a component too.
4. **Move the trust parts last**, each its own Security-Reviewed step: interpreter binding, contained file work, terminal encoder. Cut and paste only, with no edit to schema, validation order, fallback, warnings or subprocess use; the evidence is a diff showing each function body byte-identical. The trust-root promise ("Changes to its schema, validation order, fallback disposition, warning visibility, or subprocess use take a Security Review") and the "no second escape table" sentence move into the docstrings of the components that hold them, the launcher points to them, and the byte-copy sentence in `protected-surfaces.md` widens to the `_session/` folder. Others reuse each piece by public name, never a second copy.
5. **One skill-copy component.** `session.py`'s skill-copy refresh code (about 185 lines, 1340-1526) and the receipts logic from `skill_copy_receipts.py` (689 lines) move into one file, `skill_copies.py`, under a shorter name (the Maintainer, 2026-12-07: "I like a shorter name better"), and on the two files: "They should absolutely not be two different files". Function bodies still move unchanged, by cut and paste, so the byte-identical diff still compares each body with its old text; only the source files change, two becoming one, and the plan lists which old file each body came from. Every live reference to the old name changes with the move in any case; every live reference to the old name changes with the move in any case. The `dev/tools/` copies go with it, and a `_RETIRED_INSTALLS` row (`install/_scaffold/config.py`, line 597) removes the old installed `dev/tools/skill_copy_receipts.py` from adopters on upgrade, with a test that upgrade handles it. The one deliberate edit inside the cut-and-paste promise: `_load_skill_copy_receipts` (`session.py` line 1429), which opens the sibling file by path, and its "unavailable" refusal become an import of the package component, with a refusal test; the `git_read.py` loader at line 400 changes the same way. The installer loads this component from the templates folder as it loads `git_read.py`, once, cached as `_GIT_READ_MODULE` is, so the `SkillCopyError` that `install.py` catches by class is the class the loaded module raises; it keeps its behaviour, including passing its own safety functions to `reconcile_skill_copies`. Then remove `install/_scaffold/skill_copy_receipts.py` after running the installer's load without it (`tests/test_scaffold_substrate.py` asserts load, refusals and import purity); if a real reason for the copy appears, keep it and say why. The merged component probably imports shared pieces from the package (writes, git wrappers), so the installer may need the package loaded with it, not the one file; the plan confirms how, and a bare-file load that cannot reach those pieces is not used.
6. **Replace the installer's look-alikes**, one reviewed step each, after comparing each pair line by line. Where the installer's version differs on purpose (it reads an untrusted target, the tool its own tree), the shared piece must cover that case, with a test, first. A pair that cannot merge without weakening either side is dropped from the plan, with the reason.

**Size and risk.** About ten component moves, plus one removal and three replacements in the installer (four more reviewed steps; line counts not estimated). A moved function can silently lose its test, a load-order change can import a stale installed copy, copies can drift, and a replacement can quietly loosen an installer refusal. The plan breaks one function per component on purpose and requires a test to fail, and compares command output byte for byte before and after on one synthetic repository. **Cost to keep:** about ten more files with layout and lockfile rows, against a file nobody can review whole.

## Rationale

The Maintainer found `meter.py` near unmaintainable and wants its code "organized properly"; `session.py` is the next largest file of the same shape, and its parts guard security. Smaller files make each guard reviewable alone, a handoff change stops touching the trust root, and the installer's duplicates end while adopters are few.

## Alternatives considered

- **Do nothing.** One file, 29 dependent test files, drifting duplicates.
- **Split only the handoff steps** (about 420 lines). Cheapest, no Security Review, but the file stays near 2,000 lines.
- **Rewrite as it moves.** Rejected: the Maintainer's rule for the Meter ("moves as they are, without redesign") applies equally.
- **Look-alikes as follow-on work.** Withdrawn after the Maintainer's answer above.

## Documentation / doctrine surface

`dev/modules/` pages naming `session.py`; `dev/rules/protected-surfaces.md`; `dev/measurement/architecture_review.md` (two rows); `tests/security_manifest.py` (about 113 session entries pinned by test id, High classification note; ids kept, or the manifest changes in the same commit with the reason recorded); `dev/tools/code_map.py`; the layout catalog (row near line 120), install mappings, the retired-installs row, lockfile, CHANGELOG, upgrade note. Removing the extra copy repoints seven guard files by `grep`: `tests/test_engine_copy_fallback_contained.py`, `test_python_floor.py`, `test_scaffold_substrate.py`, `test_security_leaf.py`, `test_skills_fanout.py`, and `test_skills_install.py` (lines 29, 40) and `test_skills_upgrade.py` (lines 27, 37), which call the path a protected refusal path, so that repointing is reviewed; further guard lists found by `ast` are added. Routing per [`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md).

## Evidence / verification plan

Measured: line counts, `def` positions, 29 test files (name search), `cmp` results, commit history. Nothing run. The plan checks: (a) `session-start`, `session-end` and `--dry-run` output identical before and after on one synthetic repository; (b) a deliberately broken function in each component fails a test; (c) the hostile-state tests (linked folder, tracked interpreter, untrusted binding) pass unchanged, each with a hand-written expected refusal that would catch a check lost in the move; (d) the installer's refusal tests pass with the copies removed. Tests go through the graph runner; any run over ten files needs the Maintainer's yes.

## Signals the change is wrong

- A command's output differs on the same synthetic repository.
- A hostile-state test passes only because it no longer reaches the moved code.
- Installed and template copies differ after an upgrade.
- An installer refusal that held before no longer fires.

## Decisions the Maintainer must make

1. **Scope:** the whole split, recommended, because the trust parts move by cut and paste with a byte-identical diff a reviewer can check; stopping after the safe components leaves the file near 2,000 lines. Say if you want the smaller scope.

The order is decided (above).

## Scope delta

**Scope delta**: preserved. The separate seams step became a measurement step (**disposition**: accept), because the tests are mostly script-level.

## Record

The first draft, review, response and revisions are in git: `1b9d5a414`, `f63b2ee11`, `714d4079b`, `b7c25979e`, `3ded95b56`, `0747b23e2`. This body was consolidated on the Maintainer's instruction of 2026-12-07 ("Go ahead with a second review--but consolidate the proposal first, please"), not by the usual append rule.

## Review -- Claude Sonnet 5.5 (Internal Proposal Reviewer, Medium, second review) -- 2026-12-07

Reviewed commit: `fbfdf06ce`. Read the whole body and checked its installer claims against the tree; nothing was run.

1. **Old installed copy is not retired.** Once `skill_copy_receipts.py` moves into `_session/`, adopters still hold `dev/tools/skill_copy_receipts.py` (installed today by `_SKILLS_MAPPINGS`, `install/_scaffold/config.py` line 977). Upgrade only removes a file named in `_RETIRED_INSTALLS` (config.py line 597). The proposal's documentation list names "install mappings, lockfile, upgrade note" but no retired row, so a stale copy would stay in every adopter. Satisfier: add a `_RETIRED_INSTALLS` row and a test that upgrade handles it, to step 5 and the documentation list.
2. **The launcher's load design is undecided where it matters.** `intent.py` registers its package in `sys.modules` under one name (`tools._intent`, lines 45-62). Step 2 says `board.py` loads `session.py` loose with no `sys.modules` entry, and that the launcher loads `_session/` "under any module name". Components that import each other need a package name. Two loads in one process (board plus a test, board plus another tool) then either collide on the name or build two copies of the module state. `HandoffLock` and the Meter's reuse make that matter. Satisfier: say in step 2 which name the package gets, and that two loads of the launcher must not share or clash; a test loads it twice the way `board.py` does.
3. **Internal call sites that open the sibling file also move.** `_load_skill_copy_receipts` (`session.py` line 1429) loads `dev/tools/skill_copy_receipts.py` by path, and line 400 does the same for `git_read.py`. The proposal says the file joins the package but not that this loader and its "unavailable" refusal change; that is a behaviour edit inside the "cut and paste only" promise. Satisfier: name it as the one deliberate edit in step 5, with its refusal test.
4. **Component count is stated two ways.** The summary says a package of ten components and then adds `skill_copy_receipts.py` as a component; the ten groups in Context already include the shared helpers. That is eleven files. The "about ten more files" cost line should match. Satisfier: one count, stated once.
5. **Identity of `SkillCopyError`.** `install.py` catches `SkillCopyError` by class (line 852-ish `except`). Loading the module by path, as `lockfile.py` does for `git_read.py` (lines 62-83), gives one class per load. Step 5 should say the installer loads it once and caches it (as `_GIT_READ_MODULE` does), or the catch can miss. Satisfier: reuse that cache pattern, named in step 5.
6. **Order is fine; one limit to state.** The installer then runs only from a source tree with `templates/` beside it (as `lockfile.py` already assumes). Say that so a packaged installer is not later assumed.

No objection to scope, order or the Maintainer decision. Items 1-3 should be closed before the plan is written; 4-6 are wording.

## Response -- Claude Sonnet 5.5 (Strategy) -- 2026-12-07

All six accepted. 1: step 5 and the documentation list carry a `_RETIRED_INSTALLS` row and an upgrade test. 2: step 2 names the package's registration (one private name from the launcher's resolved path, shared by repeat loads) and a twice-loaded test. 3: step 5 names the loader change at line 1429 (and line 400) as the one deliberate edit, with a refusal test. 4: one count, eleven files, in the summary, step 5 and the cost line. 5: step 5 has the installer load the module once and cache it. 6: the summary states the source-tree limit. Nothing declined.

## Maintainer addition -- 2026-12-07

Skill-copy code is one component, not two: "They should absolutely not be two different files". The Response's count of eleven files is superseded; the body above counts ten component files plus the launcher.

## Decision -- Maintainer (scribed by Claude Haiku 5.5) -- 2026-12-07

**Tier**: heavy

**ACCEPTED.** The Maintainer's words, verbatim:

> "I accept the session.py split proposal at the heavy tier"

The Maintainer accepted the proposal as written and did not choose the smaller scope. This is how the acceptance is read, not a further quotation: the scope is the whole split, as recommended in "Decisions the Maintainer must make" item 1.

This settles:

- Scope: the whole split (launcher, ten component files, the skill-copy merge into `skill_copies.py`, and the installer look-alike replacements in their own reviewed steps).
- Tier: heavy, so one Security Review runs at the plan stage, per the heavy-tier rule in `dev/agent_collaboration.md` > "Review rules".
- Order: the one-prune-path plan, then this split, then the Meter rebuild, as decided above.
- The plan review is required (Internal + Internal Security Review), as stated in the header.
