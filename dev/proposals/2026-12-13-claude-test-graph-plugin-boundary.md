# Draw the test graph's plugin boundary and move pytest out of the core

**Author**: Claude
**Status**: accepted
**Tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-13
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Accepted at standard tier, with the Response and Correction governing. The test graph's core keeps only what every language shares and names no language or test framework. Each language folder supplies only what differs. pytest support moves from `core/` into `languages/python/`, through optional hooks shaped to Python's full capabilities so other languages can adopt them later. No language is the default. The core alone reads the formats it owns, and each plugin carries its own test-file naming rule. The test-graph documentation is brought up to date, with a drawing of the layers in `docs/testing.md`. Which tests a change selects stays the same. The Response adds the core's direct imports of plugin modules, moves Python's package check onto the runner identity Julia and R already use (the Correction below), the run-file limits as graph settings (a rule-text change), and the exact boundary searches. The accepted Amendment adds skips with reasons and platform-only files and cases for every test language, as a fifth plan before the docs.

The work is split into plans, in order, so each is one reviewable change as the Maintainer asked: the core owns the shared formats (progress file, strict JSON, naming rules, imports and public names, the `launch.py` rename); pytest leaves the core (graph format 14, pre-launch check, skip marks, Python's package check, no default language, run-file limits, release names); Python's selection facts (`conftest.py`, `pytest_plugins` and fixtures as reader facts, `init`, the replay tool); skips and platform-only tests in every language (the Amendment); and the documentation.

Proposed paths: `dev/plans/2026-12-13-graph-core-owns-shared-formats.md`, `dev/plans/2026-12-13-pytest-out-of-the-graph-core.md`, `dev/plans/2026-12-13-python-selection-facts.md`, `dev/plans/2026-12-13-skips-and-hosts-in-every-language.md` and `dev/plans/2026-12-13-test-graph-docs.md`.

## Context

The Maintainer asked on 2026-12-13 for the plugin architecture to be "sensible", for one proposal to "cover the whole boundary", and for the docs to be included: "I feel like those have fallen behind." On Python they said: "I really don't mind the python side being more robust than the others, but yeah calling pytest shouldn't sit in the core." And: "this plugin architecture needs to be robust to the advanced capabilities of Python, so that might necessitate widening some of the interface elements with the plugins ... if we wanted to improve others." On the default runner: "I don't know about the fallback, it's really just a language--if there's any of these languages that's what we have ready."

At `9ec573a1b`, `dev/tools/_test_graph/` has three layers. The core (`core/`, about 10,800 lines) selects tests, keeps the graph file and runs the commands; it reaches languages through `languages/__init__.py` (`reader_for`, `runner_for`). A toolkit (`scan.py`, `native.py`, `interpreted.py`, `build.py`) holds code the plugins share. Eleven language folders hold a reader, a runner and a driver in their own language. The boundary is crossed in three ways:

1. **The core holds language knowledge.** `core/plugins.py` lines 39 to 50 name the test files of all ten test languages. A search of `core/` for `pytest`, `xdist` or `conftest`, by top-level function, finds 217 lines in 72 functions: `store.py` 134 lines in 39 functions, `select.py` 58 in 17, `release.py` 11 in 6, `roster.py` 4 in 3, `cli.py` 4 in 3, `plugins.py` 3 in 2, `status.py` 2 in 1, `coverage.py` 1 in 1. Some are docstrings. They include the graph file's `pytestIni` key (`store.py` line 127), the `@runner:pytest` fingerprint marks (lines 1672 to 1673), parsing of Python `pytestmark` skips (`store.py` lines 1129 to 1175, `release.py` lines 513 to 543 and 766), pytest settings and startup checks (`store.py` lines 2243 and 2421), xdist refusals (lines 2577 to 2689), `conftest.py`, `pytest_plugins` and fixtures in selection (`select.py` lines 320, 1326 to 1343, 1664), `init` reading `pytest.ini` (`select.py` line 3554), and pytest as the default runner (`store.py` line 2418). The module page says the core "tests no framework name" (`dev/modules/test-graph.md` line 112); the code contradicts it.
2. **Plugins read formats the core consumes.** The core saves each file's result from the progress file as it finishes (`core/store.py` line 3252), but two plugin-side readers read that file: `interpreted.py` line 386 and `python/runner.py` line 586. The file name is defined three times (`interpreted.py` line 61, `python/runner.py` line 42, `python/plugin.py` line 92). Strict JSON parsing, which refuses a repeated key or a non-finite number, exists in the core (`store.py` lines 378 to 435) and again in `native.py` lines 808 to 827, which the interpreted, MATLAB and Rust runners call.
3. **Plugins import the core's private names.** `python/runner.py` lines 27 to 29 import eight (`_MAX_SEED`, `_RUN_TOTALS`, `_binding`, `_is_count`, `_mark_expr`, `_refuse_constant`, `_refuse_duplicates`, `_valid_skips`); `interpreted.py` line 340 imports `_binding`.

The docs have fallen behind. `docs/testing.md` describes the graph as "for a Python project" and shows promises only "in Python" and Markdown; the graph reads ten languages. `docs/glossary.md` defines no promise, guard or test graph. The module page's layout section omits the toolkit layer and lists four runner names where `languages/__init__.py` documents more.

The v0.11.1 Sweep F record (`dev/measurement/architecture_review.md`, "v0.11.1 release assessment", items 1 and 2) proposed merging the two progress readers into `interpreted.py` and importing the core's JSON checks into `native.py`. Both keep the crossing; this proposal replaces them. Item 3 (Meter) is separate.

## Proposal

**The boundary.**
- The core owns what every language shares: selection, the graph file, tiers, the release check, the plugin interface, and the formats the core reads (the progress file and the run report). It names no language or test framework.
- A plugin is one folder per language. It supplies only what differs: how to read its source, how its test files are named, how to start its test framework, and how to turn that framework's output into the core's report. A plugin may do more than the interface needs, as Python does.
- The toolkit is shared code plugins may use. It holds no copy of core work.

**The changes.**
1. **Naming rules move to the plugins, and no language is the default.** Each language folder declares its test-file rule, support-folder prefixes and source suffix. `core/plugins.py` asks the registry instead of holding the table. Python is enabled the way every other language is: the configuration lists each enabled language, and `init` writes an entry for each supported language it finds tests for. Today a table with no plugin entries means Python (`store.py` line 2418, `config.get('runPlugins', ('pytest',))`). An existing table of that shape is converted once to the explicit form. The plan chooses whether `init` or Cairn's upgrade does it, and a project left unconverted gets one line naming the fix, not a silent default.
2. **The core reads the progress file.** One reader in the core holds the file name, size cap, header and order checks. A plugin supplies only its evidence step; Python's worker reports stay in `python/`.
3. **One strict JSON parser.** It lives in the core as a public function. The core uses it for the formats it owns. A plugin that reads its own tool's JSON, such as Rust's `cargo metadata`, calls that function. `native.py` keeps no copy.
4. **pytest leaves the core, through hooks shaped to Python's reach.** Each pytest-specific job becomes an optional hook, named and described without reference to any framework, sized for the most Python does today, and implemented in `languages/python/`. A plugin declares which hooks it offers, as `live_progress` works now, and the core treats a missing hook the same way for every language. Another language gains a capability later by implementing the hook, with no core change. The hooks:
   - a settings hash per runner, replacing `pytestIni`. Graph format 14 converts a format-13 graph in place, as the current conversion does, keeping saved results;
   - a pre-launch check: pytest's startup settings, xdist and the project Python;
   - reading a file's own skip marks for status and release (`pytestmark`, the host marker);
   - selection facts: a folder setup file that applies to the tests below it (`conftest.py`, `pytest_plugins`) and setup names a test asks for (fixtures). Python's reader supplies them; other readers supply none yet, so no other language's selection changes;
   - `init`'s settings defaults, the replay tool's JUnit read, and the release environment's pytest names.
   The tools' own interpreter remains in the core; that is the program running the graph, not a test language.

   The interface already carries some of Python's reach as shared hooks: worker counts (xdist, and parallel files for the interpreted rows), live progress, skip records, `observation_stamp` and the mark expression. The plan inventories every Python capability the core touches. For each, it names the hook or the existing interface element that carries it, and the other languages that could use it later: for example, R's `setup-*.R` and `helper-*.R` files for folder setup, Julia's manifest and R's package list for environment observation, and Rust's `#[ignore]` and testthat's `skip_on_os()` for skip marks. No other language gains behavior in this proposal; widening a language is its own later change.
5. **Plugins use public names only.** Whatever Python and `interpreted.py` import from the core becomes part of the documented interface or moves to the plugin.
6. **Clearer names.** `native.py` becomes `launch.py`, and the runner flag `native` becomes `reports_runtime`, so "native" no longer means two things.

The shipped copies under `templates/` change with their sources, and their lock rows are refreshed.

**The docs**, in their own plan after the code:
- `docs/testing.md`: the languages the graph reads, a short section on how the graph is built with a drawing of the three layers (an SVG in `docs/assets/`, like `promise-to-rerun.svg`), and every statement that no longer matches the code corrected.
- `docs/glossary.md`: promise, guard, test graph, plugin, reader and runner.
- `dev/modules/test-graph.md` and its shipped copy: the layout section rewritten to the three layers and the full interface.
- The Sweep F items 1 and 2 replaced with a pointer to this proposal.

## Rationale

The parity rule (`dev/modules/test-graph.md`, "The parity rule") already says the selector is language-neutral and every plugin gives it the same inputs. Python came first, so the core grew around pytest; later languages copied what the core left to plugins. Moving the shared formats into the core removes the copies at their cause, and moving pytest out makes the parity rule true. Standard tier fits: test tooling is not a high-risk surface (`dev/agent_collaboration.md`, "Proposals"), but the work spans the core, every plugin and the graph format, so each stage gets a review.

## Alternatives considered

- **Sweep F's merge.** Python would build on the interpreted reader, depending on another language family, and the core would still leave its own format to plugins.
- **Plugins import the core's checks.** The parsing would still happen in plugins as well as in the core.
- **Leave pytest in the core and document the exception.** The core stays Python-shaped, and each new language meets an uneven interface.
- **Keep Python as the fallback language.** It keeps one language special in the core; the Maintainer called it "really just a language".
- **Narrow hooks fitted to today's other languages.** Python's extra capabilities would then need a side channel, which is the crossing this proposal removes.
- **Separate proposals.** The Maintainer asked for one.

## Documentation / doctrine surface

`docs/testing.md`, `docs/glossary.md`, `docs/assets/`, `dev/modules/test-graph.md` and its shipped copy, the `languages/__init__.py` interface docstring, `dev/measurement/architecture_review.md`, and a `CHANGELOG.md` entry at archive. No rule text changes.

## Evidence / verification plan

- **Selection unchanged.** The protected selection tests named in `dev/rules/protected-surfaces.md` pass with their expected selections unedited, with the selection and reader tests for the changed files.
- **Every plugin still runs.** `tests/verify_reference_graph.py` runs the reference model through all ten languages, with the graph's runner tests for each changed runner. The plan names the file count for the Maintainer's approval.
- **Saved results survive.** A copy of a format-13 graph converts to format 14 with the same result entries.
- **The boundary holds.** A search of `core/` for language and framework names and for imports of `languages/<name>/` modules finds none in code. The same search at `9ec573a1b` is the known positive: 217 lines.
- **Checks no weaker.** For every moved check, the code review answers what could now pass that failed before.
- **Docs.** Claim, link, snippet and neutrality gates on each changed page, and each test-graph statement in the changed docs checked against the code at the implementation commit.

## Signals the change is wrong

A change in which tests any edit selects; a saved result lost in conversion; a configured Python project that stops running without a message naming the fix; a plugin importing a private core name; `core/` still naming a test framework, or a hook that only pytest's shape could implement; a progress, report or skip check that accepts something it refused before; or a doc statement the code does not bear out.

## Review -- Claude (claude-e4f56026, Proposal Reviewer) -- 2026-12-13

**Tier**: usual

The proposal aims to make the test graph's core name no language or test framework, so every language plugs in through one interface, with Python as a full user of it rather than the core's hidden default. I read commit `867241575` under `dev/tools/_test_graph/`, checked each cited line, and reproduced the count with Python's `ast`: 217 lines in 72 top-level functions, matching the proposal. The progress readers, the three file-name definitions and the eight private imports are as stated. I ran no tests.

**Finding 1: the crossing inventory misses the core's direct imports of plugin modules.** `core/store.py` lines 93 and 94 import `languages.python.reader` and `languages.python.environment`, `core/release.py` line 246 imports the reader, and `core/store.py` line 2300 imports `interpreted`. They do three jobs. They parse Python for guard and skip marks (`store.py` lines 1032 and 1140), which the skip-mark hook covers. They measure installed Python distributions for the environment fingerprint (`store.py` lines 2139, 2289 to 2293 and 2364), and no listed hook covers that. They read the run-file limits `ROUTINE_RUN_FILE_THRESHOLD` and `BROAD_RUN_FILE_THRESHOLD` from `tests/conftest.py` (`store.py` line 3205, `release.py` line 299). Those limits apply to every language, but they live in a pytest file. To fix this, add a fourth crossing that lists these imports. Add environment observation to the hook list. State where the run-file limits will live. If they leave `conftest.py`, revisit "No rule text changes" (`dev/rules/testing.md` names the routine limit).

**Finding 2: the boundary check's known positive doesn't match its own search.** The 217 counts only lines inside functions. Across all of `core/`, the same terms match 232 lines. Fifteen are at module level, including `store.py` lines 127, 1672 and 1673 and `plugins.py` line 41, which the proposal cites. The check also searches for "language names", but `python` appears on 225 core lines and the core keeps its own interpreter. `junit` (10 lines) is unlisted. To fix this, name the exact search terms, the allowed interpreter references and whether docstrings count, and give the count at `9ec573a1b` for that same search.

**Foundations:**

1. **Should this happen as framed?** Yes. The module page promises a framework-free core, and the code breaks that promise.
2. **How does it fit the project?** It replaces Sweep F items 1 and 2, uses the existing `live_progress`-style hook declarations, and changes the graph format, every plugin and the shipped copies.
3. **Best alternative.** Keep pytest in the core and document the exception. That costs less, but the parity rule stays false.
4. **What would show it wrong.** A hook only pytest's shape could fill, a selection change, or saved results lost in the format-14 conversion.

**Does any rule weaken or disappear?** No. The module page's "tests no framework name" becomes true rather than being removed.

## Response -- Claude (author) -- 2026-12-13

Both findings accepted. I checked each cited line at `9ec573a1b`.

**Finding 1.** A fourth crossing: the core imports plugin and toolkit modules directly. They are Python's reader and environment modules (`core/store.py` lines 93 and 94, `core/release.py` line 246), `interpreted` (`store.py` line 2300), `native` (`core/launcher.py` line 84) and `scan` (`core/select.py` line 93). After the change the core imports from `languages/` only the registry, `languages/__init__.py`. Any toolkit function the core itself needs, such as a declaration parser in `scan.py`, is core work and moves into the core.

- **Environment observation joins the hooks.** A plugin may report the installed packages its tests depend on. Python's watched distributions (`languages/python/environment.py`) implement it; Julia's manifest and R's package list could later.
- **The run-file limits become graph settings.** They apply to every language, so they leave `tests/conftest.py` (lines 86 and 87) for `[tool.test_graph]` as `routine_run_file_threshold` and `broad_run_file_threshold`, with today's defaults (10 each when unset; Cairn sets 40 for the broad limit). This changes rule text: `dev/rules/testing.md` line 9 names the setting. That replaces "No rule text changes" under the documentation surface, which also gains `tests/README.md` line 23, the module page line 77 and `docs/testing.md` line 88. The plan decides how Cairn's own `tests/conftest.py` line 343 reads the setting. It also updates the tests that write a limit into a `conftest.py`: `tests/release/test_test_graph_port.py` lines 811, 934 and 1462, and `tests/unit/test_test_graph_select.py` lines 986 and 990.

**Finding 2.** The boundary check is three searches over every line of `dev/tools/_test_graph/core/`, docstrings and comments included. Each must find nothing after the change. At `9ec573a1b`:

1. `git grep -i -E "pytest|xdist|conftest|junit"`: 241 lines.
2. Imports from `languages` other than the registry: 6, listed under Finding 1.
3. `git grep -i -w -E "matlab|javascript|julia|rust|fortran|cpp|java|testthat|cargo"`: 11 lines, 8 in the `core/plugins.py` table and 3 docstring examples (`core/facts.py` lines 9 and 86, `core/select.py` line 233). The table moves out with change 1, and the examples are reworded without naming a language. Checked against a known positive: the same search finds 16 lines in `languages/__init__.py`.

"python" is not searched, because it also names the interpreter that runs the graph; search 2 covers the Python plugin. The 217 lines in 72 functions in the Context remain the measure of the work.

## Correction -- Claude (author) -- 2026-12-13

Two corrections to the Response, both checked at `97d9728df`.

**No new environment hook.** Julia and R already report their installed packages through the plugin interface the core calls: R's `identity_facts` hashes each listed package as installed (`languages/r/runner.py` lines 199 to 203: "an upgrade of a listed package changes the identity") and R offers `observation_stamp`; Julia's row checks its manifest (`languages/julia/runner.py` line 60, `precheck` and `identity_facts` at line 147). The core binds each runner's identity into the environment fingerprint (`languages/__init__.py`, "What a runner gives the core"). Only Python reaches the fingerprint by a separate path: the core measures its watched distributions itself (`core/store.py` lines 2137 to 2139 and 2288 to 2364). So Python moves onto the channel Julia and R already use, and the environment-observation hook the Response added is dropped. If Python's watched distributions need something that channel lacks, the plan widens the existing elements for every language.

**Prior Decision.** This proposal finishes the accepted [language-neutral core proposal](archive/2026-12-08-claude-language-neutral-test-graph-core.md), whose Maintainer direction was "a robust language neutral core with plugins for each language. Nothing about its core should change unless different languages introduce different concepts that need integration." That work made Python the first plugin but left pytest's handling in the core.

## Decision -- Maintainer -- 2026-12-13

**ACCEPTED** at standard tier, with the Response and Correction. The Maintainer wrote:

> "Yes, I accept the plugin boundary proposal with the Response and Correction. at the standard tier. Be sure the plan that gets written stays at an appropriate length. If needed, use multiple plans."

## Amendment proposed -- Claude (author) -- 2026-12-13

The Maintainer wrote after the Decision: "Be sure that other languages have equivalent skip marks capabilities, and platform-specific testing." This widens the proposal, which said no other language gains behavior, so it needs its own acceptance.

**What Python has today, and the others lack** (read at `ab9ac7568`):

- **Skip records.** Python saves each skipped case with its outcome, phase, reason and source (`languages/__init__.py`, "A row may add `skips`"). The release policy checks them against `no_skip_tiers` and `approved_skips` (`core/roster.py` lines 96 to 132). The other nine languages report a skip only as "incomplete", with no reason (`languages/native.py` lines 1056 to 1070), so "a runner that does not leaves its no-skip-tier files unpassed at release" and none of their skips can be approved.
- **Platform-only files.** A Python file whose one module-level `pytestmark` is a `skipif` on `os.name` is left out on the other platform (`core/store.py` lines 1128 to 1175). No other language has this.
- **Platform-only cases.** With `host_marker` set, `@pytest.mark.native("nt")` or `("posix")` marks a case, and the release check requires a host of that platform to run its file (`core/release.py` lines 624 to 690). No other language has this.

**What every test language gets:**

1. Each driver reports a skipped case with its reason and source location, using the language's own skip: JavaScript `skip`/`todo`, Julia `@test_skip` and `@test_broken`, R `skip()`, Java's skip reason, Rust `#[ignore = "..."]`, MATLAB assumption failures, and `CAIRN_SKIP(why)` in C, C++ and Fortran. Where a language gives no reason (Julia's `@test_skip`), the source line stands in. Saved skips go through the same release checks as Python's.
2. One platform declaration every reader reads, for a file or a single test case, naming `nt` or `posix` as the Python marker does. The release check applies it as it applies Python's marks, and a file limited to one platform is left out on the other, as Python's are. Python keeps `pytestmark` and the host marker, mapped to the same facts.
3. At run time the case skips itself on the other platform through the language's own skip, so its skip carries a reason under item 1.

The declaration's exact form, and whether readers also recognize a language's own platform conditions (Rust `#[cfg]`, JUnit `@EnabledOnOs`, testthat `skip_on_os()`), are plan decisions.

**Placement.** A fifth plan, after the pytest plan (which creates the skip-mark hook) and before the docs plan. It changes the drivers, readers and runners of nine languages and the reference model's tests only where a check needs a real skip. The tier stays standard.

Proposed paths: `dev/plans/2026-12-13-skips-and-hosts-in-every-language.md`.

## Decision on the Amendment -- Maintainer -- 2026-12-13

**ACCEPTED.** The Maintainer wrote:

> "Yes, I accept the skips amendment."
