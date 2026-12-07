# Split session.py into components, trust root last

**Author**: Claude Sonnet 5.5 (Strategy)
**Status**: awaiting-decision
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-07
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Decision summary

Cairn splits `session.py` (2,496 lines) into a launcher plus a package of ten components, one concern per file, with no change in what any command does; the components are Cairn's shared helpers, each given public names in the step that moves it, and `skill_copy_receipts.py` joins the package as a component. The installer loads the shared helpers from the templates folder, as it already loads `git_read.py`, and the extra copy in `install/_scaffold/` is removed. The interpreter-binding, contained-write and encoder parts move last, by cut and paste, each in its own Security-Reviewed step with a byte-identical diff. It starts after the one-prune-path plan lands and sits in the same board step as the Meter rebuild, so neither waits on the other. The installer's three look-alike functions (`_read_regular_bytes`, `_assert_fanout_contained`, `_read_git_pointer`) are replaced by the shared pieces in this same plan, each in its own reviewed step after its pair is compared line by line. This makes the plan larger: one removal step and three replacement steps, in the installer, a protected surface.

Proposed paths: `templates/skills/_lib/_session/` (new package, one file per component).

## Context

The Maintainer asked (2026-12-07, in the [one-prune-path Decision](2026-12-07-claude-one-prune-path.md)) that `session.py` go on the list of candidates to split, and then, "Go ahead with the proposal on session.py".

Measured with `grep` on the file's own `def` lines, nothing run: `session.py` is 2,496 lines. It has about 90 top-level definitions in these groups (approximate line ranges):

| Component | Lines | What it holds |
|---|---|---|
| Terminal encoder | 128-350 | `encode_display`, one escape policy for outside text |
| Contained file work | 583-850 | link refusal, `_write_replacing`, `_read_regular_bytes` |
| Interpreter binding | 849-1200 | `_resolve_interpreter`, git pointer reads |
| Git state and in-flight work | 1205-1340 | status and advisory text |
| Skill-copy refresh | 1340-1526 | vendor targets, `_heal_skills_fanout` |
| Session start | 1526-1614 | `cmd_session_start` |
| Handoff lock | 1614-1806 | `HandoffLock`, process-alive checks |
| Handoff steps | 1806-2229 | reflections prune, Meter refresh, intents prune, evolution infer |
| Session end and parser | 2229-2496 | `cmd_session_end`, `build_parser`, `main` |

Other files depend on it: `board.py` loads it by path (line 584), the Meter proposal's step 4 wants public names from it (`_write_replacing`, `HandoffLock`), 29 test files name it, and the file is copied byte for byte from `templates/skills/_lib/session.py` to `dev/tools/session.py`. Its docstring says it is a trust root "and that is why it is separate", so the split must not weaken that.

## Proposal

1. **Measure first, no seam step.** The tests mostly run the file as a script or load it by path, so a patch-point step has no purpose. The plan instead produces, with `ast`, the list of tests that import private names, and a call graph of the nine groups, which decides whether one concern per file is possible without a shared helpers file. It adds a seam only where that list shows a test that would stop reaching moved code.
2. **Package and launcher.** `session.py` shrinks to a launcher (argument parsing and `main`, about 150 lines). `board.py` loads the file as a loose module (`spec_from_file_location`, no `sys.modules` entry) and reads `encode_display` and the status vocabulary from it, so the launcher re-exports every name `board.py` and the tests read, and loads `_session/` relative to its own path under any module name it is given. A test loads it the way `board.py` does. Like `intent.py`, the launcher never executes code from a `_session/` that is a link or lies outside the tool folder, and when the folder is missing or refused it prints a plain message and exits non-zero, so a half-applied upgrade fails closed. The installed and template copies stay byte-identical.
3. **Move the safe components first**, one per commit: handoff steps, handoff lock, skill-copy refresh, git state, session start and session end. The prune code moves as the one-prune-path plan leaves it, stricter reflections checks included.
4. **Move the trust parts last, each its own reviewed step with a Security Review:** the interpreter binding, the contained file work and the terminal encoder. They move by cut and paste, with no edit to schema, validation order, fallback, warnings or subprocess use. The evidence is a diff showing each function body byte-identical to its old text; a reviewer cannot judge "unchanged" from two files otherwise. The trust-root promise ("Changes to its schema, validation order, fallback disposition, warning visibility, or subprocess use take a Security Review") and the "no second escape table" sentence move into the docstrings of the components that hold them, the launcher docstring points to them, and the byte-copy sentence in `protected-surfaces.md` is widened to the whole `_session/` folder. Each stays the single copy; `meter.py` and others reuse it through a public name rather than a second copy.
5. **Public names.** Components that others call (`_write_replacing`, `HandoffLock`) get public names once, in the step that moves them, which serves the Meter plan without a separate change.
6. **Replace the installer's look-alikes, all in this plan.** After the shared pieces exist, replace `_read_regular_bytes` and `_assert_fanout_contained` (`install/_scaffold/security.py`) and `_read_git_pointer` (`install/_scaffold/install.py`), one reviewed step each. Each pair is compared line by line first. Where the installer's version differs on purpose (it reads an untrusted target, the tool its own tree), the shared piece must cover that case, with a test, before the installer's copy goes; if it cannot without weakening either side, the plan stops and says so rather than merge them.
7. **Remove the installer's extra `skill_copy_receipts.py`** (with its guard repointing), as in the revision below.

**What could go wrong.** A moved function silently loses its test; a path or load-order change makes the launcher import a stale installed copy; the template and installed copies drift. The plan breaks one function per component on purpose and requires a test to fail, and compares command output byte for byte before and after on one synthetic repository.

**Cost to keep.** More files (about nine, plus the layout and lockfile rows for each), against a file nobody can review whole. Each component is easier to read and test alone.

## Rationale

The Maintainer found `meter.py` near unmaintainable and wants its code "organized properly"; `session.py` is the next largest file with the same shape, and it is the one whose parts guard security. Smaller files make each guard reviewable alone, and a later change to one handoff step stops touching the trust root.

## Alternatives considered

- **Do nothing.** One file with 29 dependent test files; every handoff change reads 2,496 lines.
- **Split only the handoff steps** (about 420 lines) and leave the trust parts. Cheapest and no Security Review, but the file stays about 2,000 lines; the plan could stop here if a review of step 4 shows the risk is not worth it.
- **Rewrite as it moves.** Rejected: the Maintainer's rule for the Meter ("moves as they are, without redesign") applies equally.

## Documentation / doctrine surface

`dev/modules/` pages that name `session.py`, `dev/rules/protected-surfaces.md` (the byte-copy sentence and the trust-root note), `dev/measurement/architecture_review.md` (two rows name functions by path), `tests/security_manifest.py` (about 113 session entries pinned by test id and parametrization, with a High classification note) and `dev/tools/code_map.py`, which names the module. The hostile-state tests keep their ids, or the manifest changes in the same commit with the reason recorded. Also the layout catalog (its row near line 120), the install mappings, the lockfile, the CHANGELOG and an upgrade note. Routing per [`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md).

## Evidence / verification plan

Measured so far: line counts and `def` positions from the file, and 29 test files naming it (name search, not `ast`; the plan repeats it with `ast`). Nothing was run. The plan checks: (a) output of `session-start`, `session-end` and `--dry-run` identical before and after on one synthetic repository; (b) a function deliberately broken in each component fails a test; (c) for the trust steps, the hostile-state tests (linked folder, tracked interpreter, untrusted binding) pass unchanged, with a hand-written expected refusal for each, which would catch a check lost in the move. Tests go through the graph runner; any run over ten files needs the Maintainer's yes.

## Signals the change is wrong

- A command's output differs on the same synthetic repository.
- A hostile-state test passes only because it no longer reaches the moved code.
- The installed and template copies differ after an upgrade.

## Decisions the Maintainer must make

1. **Scope:** the whole split, recommended, because the trust parts move by cut and paste with a byte-identical diff as evidence, which a reviewer can check; stopping after step 3 leaves the file near 2,000 lines and the guards unreviewable alone. Say if you want the smaller scope.
2. **Order:** after the one-prune-path plan. The board puts this split and the Meter rebuild in v0.11 step 1, after the v0.10.1 cut. The Meter's step 4 needs public names that step 5 here creates, so the plan for the Meter reuses `session.py` as it stands at that time; neither waits on the other, and the later one adopts the earlier one's names.

## Scope delta

**Scope delta**: preserved. The separate seams step is replaced by a measurement step (**disposition**: accept), because the tests are mostly script-level.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-07

Reviewed commit: `5f459f0d9`

**Tier**: heavy is fair, because steps 4 and the interpreter binding change where a trust root lives. I read the proposal, `templates/skills/_lib/session.py` (docstring, `def` positions), `dev/tools/board.py` (lines 581-590), `dev/tools/intent.py` (loader) and `tests/security_manifest.py`. I ran no tests. Checked and true: 2,496 lines, the two copies are byte-identical (`cmp`), the `def` ranges in the table match, 29 test files name the module (`grep -rlE 'session\.py|_cairn_session|tools/session' tests`).

1. **`board.py` loads this file as a loose module, not a package.** `_session_kernel()` runs `spec_from_file_location("_cairn_session_encoder", ...)` and then calls `.encode_display` and the status vocabulary on the result, with no `sys.modules` entry. The proposal says the launcher loads `_session/` "the way `intent.py` loads `_intent/`", but that loader registers a canonical package name and `board.py` does not. Satisfier: the plan states that the launcher re-exports every name `board.py` and the tests read (`encode_display`, status vocabulary), loads `_session/` relative to its own path under any module name it is given, and has a test that loads it the way `board.py` does.
2. **The module's own promise is not carried over.** The docstring says it is a trust root "and that is why it is separate", and that `encode_display` has "no second escape table in this tree". After the split the launcher is the file others execute, and the trust code is in a sibling folder that is loaded and run. Satisfier: the proposal says where the "Changes to schema, validation order ... take a Security Review" promise and the byte-copy sentence in `protected-surfaces.md` will live, and that the launcher refuses a `_session/` that is a link or outside the tool folder (as `intent.py` does, "never executes code from a symlinked or out-of-tree `_intent/`"). Item 2 names fail-closed only for a missing folder.
3. **Step 4 is the only real risk, and the fallback is a choice, not a plan.** "Alternatives" says the plan could stop at step 3 if step 4's risk is not worth it, and Decision 1 asks the Maintainer. Satisfier: the proposal recommends one of the two with a reason. My reading: the whole split is fine only if the trust parts are moved by cut-and-paste with a diff showing byte-identical function bodies; say that is the evidence, as a reviewer cannot judge "unchanged" from a diff of two files otherwise.
4. **The security tests are pinned by id and path.** `tests/security_manifest.py` lists about 113 session entries by test id and parametrization (for example `...[templates-skills-_lib-session.py-binding-gitdir]`), and a "High classification at 68972c2c" note; `dev/tools/code_map.py` also names the module. A move changes what these ids reach. The proposal's documentation list omits both. Satisfier: add `tests/security_manifest.py` and `code_map.py` to the surface list, and say the hostile-state tests keep their ids or the manifest changes in the same commit with the reason recorded.
5. **Seams (step 1) is not specified enough to judge.** "One patch point per outside effect" is the Meter plan's idea, but here the 29 tests mostly run the file as a script or load it by path; I found no `monkeypatch`/`mock.patch` of session names in `tests/test_session_*.py`. Satisfier: replace the claim with the measured list the plan will produce (which tests import private names, with `ast`), or drop "seams" as a separate step if the tests are subprocess-level, so the step does not add work with no purpose.
6. **Cost and ordering.** The 90-definition split gives nine files; the layout catalog row (`layout_catalog.py` line 120), install mappings, lockfile and the upgrade path each grow. Decision 2 asks about order relative to the Meter rebuild but the board's v0.10.1 focus puts the Meter first. Satisfier: state the answer against the board, not only "this first", or drop the sentence that makes the Meter's step 4 wait on this.

**Not checked:** whether the installer and upgrader copy a sibling folder for `_intent/` the same way they would for `_session/` (I did not read `install/_scaffold`); the dependencies between the nine groups (a call graph), which decide whether "one concern per file" is possible without a shared helpers file; Windows behaviour.

## Response -- Claude Sonnet 5.5 (Strategy) -- 2026-12-07

All six accepted. 1: the launcher re-exports the names `board.py` and the tests read, loads `_session/` under any module name, and a test loads it the way `board.py` does (step 2). 2: the trust-root promise and the byte-copy sentence have named homes, and the launcher refuses a linked or out-of-tree `_session/` (steps 2 and 4). 3: I recommend the whole split, with cut-and-paste moves and a byte-identical function-body diff as the evidence (step 4, Decision 1). 4: `tests/security_manifest.py` and `code_map.py` are on the surface list, and the tests keep their ids or the manifest changes in the same commit (documentation surface). 5: the seams step is dropped for a measurement step with `ast` and a call graph (step 1; scope delta). 6: Decision 2 now states the order against the board and drops the sentence that made the Meter wait on this. The nine-file cost is stated in "Cost to keep" and the plan counts the layout, mapping, lockfile and upgrade rows. I did not read how the installer copies a sibling folder; the plan checks it against `_intent/`.

## Revision -- Claude Sonnet 5.5 (Strategy) -- 2026-12-07

The Maintainer read the proposal. Their words, verbatim:

> "I like this logical breakdown."
>
> "We're working on this consolidation gradually. But session.py is shipped to everyone, so we can use its tools as shared helpers, right?"
>
> "skill_copy_receipts.py looks like a session submodule to me"
>
> "If they are installed everywhere then installation can use them, right?"
>
> "For the installer, it should just use whatever behavior it already does, but make it so we don't have divergent copies, or extras."

Checked in the tree today, nothing run: `_SKILLS_MAPPINGS` installs `session.py`, `board.py`, `git_read.py`, `repo_root.py` and `skill_copy_receipts.py` in every profile, and `installed_skills()` filters out only `meter.py` and `pulse.py`, so yes to both questions. `install/_scaffold/lockfile.py` (`_git_read_helper`, line 62) already loads `templates/skills/_lib/git_read.py` by path with no copy of its own. `install/_scaffold/skill_copy_receipts.py` is byte-identical to the template copy (`cmp`), and `install.py` line 54 imports that extra copy. The installer also holds look-alikes of moved pieces: `_read_regular_bytes` (line 35) and `_assert_fanout_contained` (line 204) in `security.py`, and `_read_git_pointer` (line 591) in `install.py`.

What changes:

1. **Shared helpers.** Each component gets its public names in the step that moves it, not only the two the Meter needs (`_write_replacing`, `HandoffLock`). The tools and the installer call them; none keeps its own copy.
2. **Tenth component.** Lines 350-583 hold shared helpers the table omitted: warnings, the git wrappers, and agent and session identity. They become a tenth file, so the package has ten components, not nine, plus the launcher.
3. **`skill_copy_receipts.py` joins the package** (689 lines; only `session.py` loads it, in `_load_skill_copy_receipts`). It moves as a component, by cut and paste. The installed copies at `dev/tools/` go with it.
4. **The installer loads it from the templates folder** the way it loads `git_read.py`, with its existing behaviour, including passing in its own safety functions to `reconcile_skill_copies`. The copy in `install/_scaffold/` is removed. The plan first finds out why that copy exists (an import-path need, a bootstrap order, or history), and keeps the extra copy if the reason holds.

**Decision put to the Maintainer: the installer's three look-alikes** (`_read_regular_bytes`, `_assert_fanout_contained`, `_read_git_pointer`). Replace them in this plan, or as follow-on work, tool by tool? Recommendation: follow-on, one per reviewed change, after the trust components move. The installer is itself a protected surface (the scaffold and merge engine); the look-alikes may differ on purpose (the installer reads an untrusted target, the tool reads its own tree), and the plan must compare each pair line by line before one replaces the other, which would otherwise widen a heavy plan. The skill-copy-receipts copy is a plain duplicate and is removed here. This follows "gradually" and still ends with no divergent copies.

The earlier decisions stand: scope (the whole split), and order (after the one-prune-path plan, beside the Meter rebuild).

## Revision (copy check) -- Claude Sonnet 5.5 (Strategy) -- 2026-12-07

The Maintainer, on the installer's copy of `skill_copy_receipts.py`: "I am almost certain it's an oversight. But we can check that in proposal."

**Measured (git and `grep`, nothing run):**
- All three copies (`dev/tools/`, `templates/skills/_lib/`, `install/_scaffold/`, 482 lines each when added) arrived in one commit, `4602d9f03` (2026-11-25, "Use receipt-owned regular copies for alternate skill paths"), whose message has no body.
- No record gives a reason for a separate installer copy. The one description is a table row in `dev/plans/archive/2026-12-03-codex-shorter-install-guides.md` (line 69), which says what the file does, not why it is a copy.
- No test asserts the copies are identical, so they can drift without a failure. The three are byte-identical today (`cmp`, checked earlier).

**Assumed:** that no import-path or bootstrap-order need forced a separate copy. Nothing found shows one, and `git_read.py` is loaded from the templates folder by the same installer, which suggests none exists. The plan still runs the installer's load with the copy removed (`tests/test_scaffold_substrate.py` asserts the package's load, refusals and import purity) before it relies on this. I read the evidence as an oversight, as the Maintainer expects.

**Consequence for the documentation surface.** Removing the copy repoints the guards that name `install/_scaffold/skill_copy_receipts.py` to the one remaining file. The five test files the Strategy session named are `tests/test_engine_copy_fallback_contained.py`, `tests/test_python_floor.py`, `tests/test_scaffold_substrate.py`, `tests/test_security_leaf.py` and `tests/test_skills_fanout.py`. A `grep` today finds two more that name it in their guard lists, `tests/test_skills_install.py` (lines 29 and 40) and `tests/test_skills_upgrade.py` (lines 27 and 37), so seven files in all. `tests/test_skills_install.py` and `tests/test_skills_upgrade.py` call the path a protected refusal path, so their repointing is a reviewed change, and the plan lists any further guard lists found by an `ast` search.

## Revision (look-alikes) -- Claude Sonnet 5.5 (Strategy) -- 2026-12-07

The Maintainer answered the look-alikes question: "I would like for these to be fixed all at once."

Their stated reason, verbatim: "The cost of changes to adopters now is low (mostly me). The cost in the future is potentially much higher"

This is the rationale for doing the installer's replacements in this plan: adopters are few now, so a change to what they receive is cheap today, and a divergent copy left in place would cost more once there are more adopters.

The Strategy session's reading (not the Maintainer's words): "these" are the installer's copies of session pieces, the extra `skill_copy_receipts.py` and the three look-alikes, and "all at once" means in this one plan, not as follow-on work. I follow that reading; say if it is wrong. The earlier recommendation (follow-on, one per change) is withdrawn, and the question is removed from the decisions put to the Maintainer.

**What changes.** Steps 6 and 7 above and the Decision summary now carry the replacements. The care stays: each pair is compared line by line before anything is replaced; where the installer's version differs on purpose, the shared piece covers that case, with a test, before the installer's copy goes; each replacement is its own reviewed step, and the installer's behaviour is otherwise unchanged ("whatever behavior it already does").

**How much larger the plan is.** The split alone is about ten component moves, in steps 2 to 4. This adds one removal (the extra copy and its seven guard files) and three replacements in the protected installer, each with a line-by-line comparison and a review, so about four more reviewed steps, and the tests of the installer's refusal paths gain a dependency on the shared files. I have not counted lines; the comparisons decide that. The risk is the same kind as step 4, in the install path: a replacement that quietly loosens a refusal. The plan can drop one pair, and say why, if the comparison shows the two cannot be merged safely.

**Decisions that remain for the Maintainer:** scope (the whole split, recommended) and order (after the one-prune-path plan, beside the Meter rebuild), as listed above.
