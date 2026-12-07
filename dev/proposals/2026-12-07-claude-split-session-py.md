# Split session.py into components, trust root last

**Author**: Claude Sonnet 5.5 (Strategy)
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-07
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Decision summary

Cairn splits `session.py` (2,496 lines, one file) into a launcher plus a package of components, one concern per file, with no change in what any command does. The parts that decide which interpreter Cairn runs, and the parts that contain writes, move last and each in its own reviewed step. It starts after the one-prune-path plan lands, because that plan edits the reflections code in this file.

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

1. **Seams, no behaviour change.** Before moving anything, give tests one patch point per outside effect (clock, process, git, filesystem) that reaches moved code, and list which of the 29 test files import private names. This is the Meter plan's step 1 applied here, because a test that no longer reaches moved code is the main hidden risk.
2. **Package and launcher.** `session.py` shrinks to a launcher (argument parsing and `main`, about 150 lines) that loads `_session/` the way `intent.py` loads `_intent/`. The installed copy and the template copy stay byte-identical. A launcher that cannot find `_session/` prints a plain message and exits non-zero, so a half-applied upgrade fails closed. The plan decides whether the launcher is a file and not a package at the module path other tools load by path.
3. **Move the safe components first**, one per commit: handoff steps, handoff lock, skill-copy refresh, git state, session start and session end. The prune code moves as the one-prune-path plan leaves it, stricter reflections checks included.
4. **Move the trust parts last, each its own reviewed step with a Security Review:** the interpreter binding, the contained file work and the terminal encoder. They move unchanged, with no edit to schema, validation order, fallback, warnings or subprocess use. Each stays the single copy; `meter.py` and others reuse it through a public name rather than a second copy.
5. **Public names.** Components that others call (`_write_replacing`, `HandoffLock`) get public names once, in the step that moves them, which serves the Meter plan without a separate change.

**What could go wrong.** A moved function silently loses its test; a path or load-order change makes the launcher import a stale installed copy; the template and installed copies drift. The plan breaks one function per component on purpose and requires a test to fail, and compares command output byte for byte before and after on one synthetic repository.

**Cost to keep.** More files (about nine, plus the layout and lockfile rows for each), against a file nobody can review whole. Each component is easier to read and test alone.

## Rationale

The Maintainer found `meter.py` near unmaintainable and wants its code "organized properly"; `session.py` is the next largest file with the same shape, and it is the one whose parts guard security. Smaller files make each guard reviewable alone, and a later change to one handoff step stops touching the trust root.

## Alternatives considered

- **Do nothing.** One file with 29 dependent test files; every handoff change reads 2,496 lines.
- **Split only the handoff steps** (about 420 lines) and leave the trust parts. Cheapest and no Security Review, but the file stays about 2,000 lines; the plan could stop here if a review of step 4 shows the risk is not worth it.
- **Rewrite as it moves.** Rejected: the Maintainer's rule for the Meter ("moves as they are, without redesign") applies equally.

## Documentation / doctrine surface

`dev/modules/` pages that name `session.py`, `dev/rules/protected-surfaces.md` (the byte-copy sentence and the trust-root note), `dev/measurement/architecture_review.md` (two rows name functions by path), the layout catalog, the install mappings, the lockfile, the CHANGELOG and an upgrade note. Routing per [`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md).

## Evidence / verification plan

Measured so far: line counts and `def` positions from the file, and 29 test files naming it (name search, not `ast`; the plan repeats it with `ast`). Nothing was run. The plan checks: (a) output of `session-start`, `session-end` and `--dry-run` identical before and after on one synthetic repository; (b) a function deliberately broken in each component fails a test; (c) for the trust steps, the hostile-state tests (linked folder, tracked interpreter, untrusted binding) pass unchanged, with a hand-written expected refusal for each, which would catch a check lost in the move. Tests go through the graph runner; any run over ten files needs the Maintainer's yes.

## Signals the change is wrong

- A command's output differs on the same synthetic repository.
- A hostile-state test passes only because it no longer reaches the moved code.
- The installed and template copies differ after an upgrade.

## Decisions the Maintainer must make

1. **Scope:** the whole split (recommended), or stop after step 3 and leave the trust parts in one file?
2. **Order:** after the one-prune-path plan, and before or after the Meter rebuild (the Meter's step 4 needs the public names in step 5 here)? Recommendation: this first.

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
