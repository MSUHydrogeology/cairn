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
