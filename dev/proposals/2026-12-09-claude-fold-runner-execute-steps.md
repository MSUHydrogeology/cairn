# Fold the interpreted runners' own execute steps into the shared row

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/conventions.md`, `dev/rules/testing.md`

## Decision summary

Give every interpreted language (Python, Rust, MATLAB included) the same launch and check path in `dev/tools/_test_graph/languages/interpreted.py`, so that no language has a private way to start its tests, and remove the second code path that only Python uses. A language keeps its own code only for a difference the plan names and shows cannot be a setting of the shared row. The proposal also asks the author of the 2026-12-09 helper survey where the "R-only check in the build engine" is, because the code read for this proposal does not show one.

## Context

**Maintainer direction, 2026-12-09**, verbatim:

> "Parity. Python doesn't get special treatment."

> "Every piece of unique code is another thing to maintain."

The board's step 4 row says: "Fold the interpreted runners' own execute steps (Python, Rust, MATLAB) into the shared row, and the build engine's R-only check into a spec step", found by the 2026-12-09 helper survey. I could not find the survey as a file in the repository (a search for "helper survey" finds only the board row), so what follows rests on reading the code, read at `9e8d67cd8`. The package is named `_graph/` on disk today; this proposal uses its new name `_test_graph/`, which the accepted rename proposal gives it. The work starts after that rename.

What the code shows, in `dev/tools/_test_graph/languages/`:

* `interpreted.py` (373 lines) is the one table of six languages. JavaScript, Julia and R use only its shared path: they supply settings (`plan`, `child`, `filter`, `after`) and nothing else. Their runners are 72, 152 and 233 lines.
* Three rows add an `execute` hook, and they do not agree on its form:
  * Python's `_execute(root, paths, config, options)` (`python/runner.py`, line 563) starts pytest once. It makes `run` take a second branch, `_whole`, that no other language uses. That branch skips `shared.begin`, the committed-file acquisition, the per-file loop and the report check.
  * Rust's `_execute(unit)` (`rust/runner.py`, line 277) runs `cargo metadata`, then `--list` and a run for each file, and builds its own report dictionary.
  * MATLAB's `_execute(unit)` (`matlab/runner.py`, line 199) writes `request.json`, `startup.m` and a copy of `.matlab7rc.sh` into the scratch folder, then runs one child.
* R's `refuse_test_folder_files` (`r/runner.py`, line 167) is an R-only refusal, run from R's `plan` hook. `build.py` has its own language branches (`if language == 'java'` at lines 153 and 320, `'fortran'` at 328), written as `if` statements, not as row settings.

## Proposal

1. **One `execute` form.** Every `execute` takes the `Unit` the shared code already builds (`launch`, `files`, `folder`, `extra`, `watch`). Python's call is changed to match, and `_whole` is deleted. Python then runs through `shared.begin`, the per-file checks and `check_after` like the others. If `begin` cannot run without a fixed driver, the plan changes `begin` to allow a row with none; it does not leave Python on its own branch.
2. **Move shared steps into the row.** Rust and MATLAB each build a scratch environment (`TMPDIR`, a bound `child_env`), start a child with limits and the stop check, and read a bounded report. Those steps become helpers in `interpreted.py` that the other four rows already get through `_child`. The plan lists which lines of `_execute` in each runner disappear, and the lines that stay must be ones that no other language shares: cargo's three-command sequence and MATLAB's request file.
3. **The "spec step".** I read this as a declared, per-row step that runs before the child (R's test-folder refusal, MATLAB's files written to the scratch folder), so the table names it and `interpreted.py` calls it, instead of each runner hiding it in `plan` or `execute`. The plan defines it as one optional `Row` field, the same for all languages. If the Maintainer meant something else by "spec step", the reviewer or the Maintainer should say so now.
4. **The build engine.** `build.py` and `interpreted.py` are two engines for 10 languages. The plan checks which of the build engine's `if language == ...` branches can be row settings, as Java's already partly is (`Row.tools`, `Row.extras`). I could not find an "R-only check" in `build.py` to move; the first plan step is to ask the survey's author, and to drop that clause if there is none.

**What it affects.** Every interpreted runner's identity hash, because `interpreted.py`'s bytes are in each evidence identity; the saved evidence for all six interpreted languages is reread once after the change. It touches `python/runner.py`, `rust/runner.py`, `matlab/runner.py`, `interpreted.py`, possibly `native.py` (`begin`), and the `tests/` files that exercise them. Python's pytest plug-in, results checks, progress, `-n` and release collection stay in `python/`; they are not launch code.

**What could go wrong.** Pytest selects and reports for itself (its plug-in applies `-m`, keyword, deselect, `--lf`, the shuffle seed and xdist). If the shared path cannot hand over those options without special cases, the fold adds code instead of removing it. The plan measures that in its first step and reports the line counts before and after for each runner. If the fold of one language grows the code, that language is left as it is, with the reason recorded in `interpreted.py`'s header.

## Rationale

The Maintainer wants every language treated alike and the least unique code. Today the shared row promises (in its header) that every language gets the same launch checks, but Python opts out of most of them by taking another branch. A future language, or a change to a check, has to be made in two or three places. Folding it once now costs one change while nothing is released.

## Alternatives considered

* **Do nothing.** The three `execute` hooks stay as they are. It costs the two-branch `run` and three different launch shapes to maintain, and a check added to the shared path would silently skip Python, Rust and MATLAB.
* **Fold Rust and MATLAB only.** This leaves `_whole` for Python, which is the special treatment the Maintainer ruled out.
* **Make every language a driver plus `child` hook.** Rust's three cargo commands and MATLAB's request file do not fit a single child with a fixed driver, so this forces a rewrite of both runners' protocol with no gain.

## Documentation / doctrine surface

`dev/modules/test-graph.md` and its template twin under `templates/modules/default-on/` change only if they describe the Python-only branch (the plan checks). The header promises of `interpreted.py` and the three runners change to match. No doctrine under `docs/methodology/` changes.

**Doc tier home rule.** Deliberation goes in `dev/`, the software as it is in `dev/modules/`; no cross-cutting prescription changes.

## Evidence / verification plan

Measured now: the line counts above, read from the files at `9e8d67cd8`. Not measured: how many lines the fold removes; the plan produces that figure per runner. The test graph is not a high-risk surface (`dev/agent_collaboration.md`, "Review rules"), so this proposal is standard tier with a plan review and no Security Review. I do not claim it is exempt from thought about trust: `interpreted.py` is where reports are checked against the request, and the fold must keep every check in the header's promises.

Checks at implementation: the existing tests for the six interpreted runners, run for the touched languages only, with a scoped run first. A full `tests/test_test_graph_port.py` run took over 17 minutes on 2026-12-09, so the plan names the files and does not start a whole-tree run unasked. Python's progress, `-n` and `--lf` paths each need one existing test shown to still work after the move. No test is added for this prose. No scientific result is touched, so there is no expected-value check.

Which checks I did not run: none of the tests above; this proposal changes no code.

## Signals the change is wrong

* The fold of a language makes its runner longer, not shorter.
* A check in the shared header no longer fires for one language after the move (a test that used to fail stops failing).
* The plan cannot give Python the shared path without adding Python-named code to `interpreted.py`.

## Scope delta

**Scope delta**: degraded. The board row also names "the build engine's R-only check into a spec step". I could not find that check (see Proposal, item 4), so that clause is carried as a question, not as work. **disposition**: defer, until the survey's author names the check.

## Review -- Claude Sonnet 5.5 (Internal reviewer, Developer) -- 2026-12-09

Reviewed commit: `c7795ad26`

**Conclusion**: accept after finding 1 is closed in the proposal. The fold itself is sound and in scope; the board row's R-only clause is real and is currently dropped by mistake.

I read the proposal, the six interpreted runners' `execute` and `plan` hooks, `interpreted.py`'s `run`/`_whole`, `languages/build.py`, `reference-model/build_engine.py` and the board row. I ran no test and no code.

1. **The R-only check exists; the proposal looked in the wrong engine.** The survey said "the build engine's R-only check". The proposal searched `dev/tools/_test_graph/languages/build.py` (the test graph's compile engine), where the only language branches are Java (lines 153, 320) and Fortran (328), and found no R. The "build engine" is `reference-model/build_engine.py`, whose own header calls it "the reference model's one build engine". There, `build()` carries `if language == "r": _verify_r(spec, store)` (lines 294 to 295), and `_verify_r` (lines 265 to 272) imports the test graph's R runner, reads `packages.csv` from the copy and withholds the stamp unless each host package is installed at its listed version. That is the R-only branch: 2 lines in `build`, 8 in `_verify_r`, about 10 with the import, not "about 5". It is the only `language ==` branch in that file. The survey's wording was right and its size was rough.
   Consequences for the proposal: (a) Proposal item 4 and the Scope delta must be rewritten: the clause is accepted-row scope with a located target, not a question; the delta is **none**, not "degraded / defer". (b) The "spec step" reading in item 3 now has a second, concrete case: a per-language step the spec names (here a verify step after `setup`, run by the engine for any language that declares one), replacing the `if language == "r"` and the engine's import of `dev.tools._test_graph.languages.r.runner`. That import is also a coupling from the reference model into the graph, which its header says it is not part of; the plan should say where `read_places`/`read_locked` live after the change. Note the two uses of "spec step" are different mechanisms (a `Row` field in `interpreted.py` versus a `build.json` field in the reference engine); the plan should say whether one concept serves both or they stay separate, and the proposal should not call them one. (c) Add `reference-model/build_engine.py`, its `build.json` files, `reference-model/README.md` and `tests/test_reference_build.py` to "What it affects". (d) Carrying the R verify into a spec is a change to a setup-time refusal (a stamp withheld on a wrong package version); the plan must keep that refusal, per the review rules ("keep existing refusals"), and show a test that still fails when a host package is at the wrong version.
   The working tree also has an uncommitted one-line edit to this file (the `_graph` to `_test_graph` module path), which belongs to the rename work and is not part of this proposal.

2. **Item 4's first plan step is now moot.** It tells the plan to ask the survey's author where the check is. Replace it with the location above. Also the "two engines for 10 languages" sentence omits the reference engine, which is a third place with its own language branch; say which engines the fold covers (the reference engine for R; the test graph's `build.py` Java/Fortran branches stay a plan check as written).

3. **Smaller points.** (a) The proposal's own account of the rows is accurate where I checked it (`_execute` at `python/runner.py:563`, `rust/runner.py:277`, `matlab/runner.py:199`; `_whole` at `interpreted.py:189`; runner sizes 72, 152, 233). (b) Rust and MATLAB `execute` already take a `Unit` (they run inside the shared per-file path at `interpreted.py:167`); only Python differs in form. Item 1 reads as if all three change; say that only Python's call changes and that Rust and MATLAB's work is item 2. (c) "R's `refuse_test_folder_files` is called from `plan`" is right (`r/runner.py:206`); moving it to a declared field is a refusal that must stay, so the plan should name the existing test that proves it.

**What holds**: the verbatim Maintainer quotation; honest "could not find" rather than inventing the check (the search was only too narrow); the line counts per runner and the "left as it is if the fold grows the code" escape with its reason recorded; the signals section; the standard tier (the graph is not a high-risk surface; the R refusal moves, it is not weakened, if finding 1(d) holds); the scoped-test plan instead of a whole-tree run.

**Not checked**: any test; the `build.json` files and `tests/test_reference_build.py` beyond finding that they exist; whether pytest options can pass through the shared path (the proposal's own first plan step measures that); the MATLAB scratch-file protocol beyond reading `_execute`'s header.
