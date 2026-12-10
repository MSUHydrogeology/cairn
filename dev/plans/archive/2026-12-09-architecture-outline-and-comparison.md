# Plan: The code map's outline and two comparison modes

**Source proposal**: dev/proposals/archive/2026-12-09-claude-strengthen-the-architecture-module.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`, `dev/rules/testing.md`

Heavy tier, as the Decision fixed it (the Maintainer, 2026-12-09: "Yes, I accept this proposal. Be sure that we use the new Plan format in implementing this one."). This is plan 1 of 2: the tool parts of the proposal's parts A, B and D. Plan 2 (`dev/plans/2026-12-09-architecture-plan-step-and-sweep.md`) carries the plan template, the module text and sweep G, and starts after this plan's step 6. The Maintainer's order on who implements, in chat on 2026-12-09: "Also, have this implemented by agents at the correct tier". The Decision's "new Plan format" is read here as the plan template as it stands, with each plan also carrying the proposal's "Planned symbols" list; that reading is the coordinator's, not the Maintainer's words.

This plan starts after step 4 of the test-coupling plan (`dev/plans/archive/2026-12-09-test-coupling-in-the-test-graph.md`) lands, because that step changes the readers' `public` sets this plan reads. It edits no reader file.

## Build summary

`code_map.py` gains `--outline`, `--planned <plan>` and `--recommend`, which list a project's public functions and classes and compare planned or existing private code against them, without importing or running any scanned file.

## What exists

Read at `9c935d474`; nothing was run.

- `dev/tools/code_map.py` (1,200 lines; twin `templates/modules/team-gated/code_map.py`, installed verbatim to `dev/tools/code_map.py` by `install/_scaffold/config.py` line 1962). It refuses to start unless Python is in `-I` mode. A supervisor (`_supervise_scan`) starts a scan worker under a 60-second command limit; the worker walks the tree by descriptor with no-follow (`_walk`) and hands each Python file's bytes to a second `-I` subprocess (`_parse_source_worker`) under `MAX_SOURCE` (1 MiB), `MAX_AST_NODES`, `MAX_SYMBOLS` and per-file and parser time limits. It has two modes, `--changed` and `--release`, which rank look-alike functions by a syntax-shape and name-word score (`_neighbors`). Each symbol has `name`, `qualified_name`, `kind`, `public` (no leading underscore, and not nested in a function), `line`, `summary` (a docstring, cut to 240 characters), `shape` and `names`. Output is ASCII JSON (`_json_bytes`).
- The test graph's readers (`dev/tools/_test_graph/languages/<lang>/reader.py` and the shared `scan.py`; twins under `templates/modules/default-on/_test_graph/`). `reader.summarize` returns `kinds`, `public` and, when asked, `declarations` (the `<qualified name>#promises` text) from one file (`core/facts.py`). A refused file returns None. `languages.reader_for(path)` names a file's reader.
- The package loader `dev/tools/repo_root.py::load_package(tool_dir, package, module_name, attrs=None)`: loads a folder that is a real folder with a real `__init__.py` directly inside the given tool folder, by path, never through `sys.path`, and refuses links.
- `dev/tools/_session/encoder.py::encode_display` is the one terminal-text escape (the record in `dev/measurement/architecture_review.md` says so). `dev/tools/code_map.py` does not call it today; its output is ASCII JSON.
- Tests: `tests/security/test_code_map.py` (security cases) and the lock rows in `dev/.cairn/cairn-lock.yml`.
- The proposal's measurements (at `35abd704e`): the existing neighbor score found one of six jobs; a word comparison of docstring line and name against the public entries put the right home in the top five for 4 of 9 copies; every copy measured was private; all three private homes are used from other files.

**Planned symbols.** All new code is in `code_map.py` and none is a public function for other tools to call, so each is a private helper with a job line (no `Promises:` line, by `dev/rules/testing.md`). Any helper that a later step finds called from another file becomes public and gets a `Promises:` block.

| Symbol | Job |
|---|---|
| `_outline_entries` | Turn the scan's symbols into one entry per public function or class, test files left out and byte-identical twins listed once. |
| `_reader_lines` | Ask the graph's reader for each non-Python file's definitions and promise text, from the tool's own install folder only, in one worker for the command; a failure gives `(no summary)` and a report. |
| `_help_line` | Return the first help comment line of a MATLAB file from the bytes the walk already read (the readers return no help line). |
| `_escape_field` | Cut one text field taken from a scanned file or plan to 200 characters, then pass it through `encode_display`. |
| `_shared_but_private` | List the private names another file imports or reads as a module attribute. |
| `_word_lead` | Rank outline entries against a line of text by shared words, common words dropped. |
| `_planned_lines` | Read the "Planned symbols" list out of a plan file through the map's bounded reader. |
| `_recommendations` | Compare every private function with the outline by the word lead and the shape lead, and group the leads by folder. |

Reuse weighed: `_neighbors` and `_similarity` (the shape lead) are reused as they are for `--recommend`; the new word lead is separate because it compares text to text, not tree to tree. `_walk`, `_parse_file` and `_supervise_scan` are reused for every new mode, so the new modes add no second walker or time limit. For display, step 3 decides between `encode_display` (loaded from the tool's own folder as the readers are) and the ASCII JSON escape that already covers every output byte, and records which in the plan; the proposal says printed text passes through `encode_display`, so that is the default unless the plan review finds the tool must stay without it.

## The work

One commit per step; exact replacement; each commit refreshes the template twin and the lock rows it touches. Before editing for a step, declare it (`intent.py stage`) and claim its files. Doctrine surface: the shipped module's tool and `docs/code-map.md` only; none in `AGENTS.md`, `docs/methodology/` or the install table (no file is added).

1. **Before.** Record the commit and the interpreter. On a copy of the commit (never the shared tree), time `code_map.py`, `--changed` on one file and `--release` under `/usr/bin/time`, and save the outputs to the scratchpad. List which languages' readers are present and which return `public` by the language's own rule (the test-coupling plan's step 1 table, as step 4 of that plan left it). Time one load of the `_test_graph` package in `-I` mode and one reader call on a small file, to size the reader worker's cost. Confirm the test-coupling plan's step 4 is committed (name its commit), since the working tree may hold it uncommitted. **Before any code,** on a `git archive` copy of `35abd704e`, run the proposal's rule for "shared but private" (a private name another file imports, or reads as a module attribute, never a bare same-name function) on the seven jobs' helpers and record how many reach that section; the proposal's own review asked for it. This step changes no shipped file.
   **Step 1 measured on 2026-12-09.** On a `git archive` copy of `cf9b329b4`, macOS and Cairn Python 3.13.13 (`-I -B`), `/usr/bin/time -p` measured 18.99 seconds for the plain listing, 19.77 seconds for `--changed dev/tools/session.py`, and 32.25 seconds for `--release`. All exited zero and listed 1,512 files with no diagnostics. The map timed 18.24 seconds in its parser for the plain listing. It starts a Python subprocess per parsed source file, and the listing shows 425 parsed Python files. The isolated graph package load took 0.42 milliseconds, importing and resolving the registered readers took 57 milliseconds, and reading one MATLAB function took 0.063 milliseconds. The existing parser accounts for most of the listing time. I did not measure its subprocess startup separately or repeat the earlier three-second graph coverage measurement. Outputs are in `/private/tmp/cairn-code-map-baseline.HObK7W/`.

   The registered readers are Python, MATLAB, JavaScript, Julia, Rust, R, C, C++, Fortran and Java. Each supplies public definitions by its language rule, with source limits recorded by the [coupling implementation](2026-12-09-test-coupling-five-readers.md). The committed five-reader handoff is `cf9b329b4`. The review corrections are `7c99e5d6a` and `79a0b971c`. The architecture outline will use its own Python visibility rule, as step 3 specifies.

   On the `35abd704e` archive I checked imports and module attributes in `dev/tools` and `install`. Three of the seven historical jobs have a shared private home with cross-file evidence. The read and write jobs both qualify through imports in `_session/skill_copies.py`. The interpreter job qualifies through imports in `_session/handoff.py`, `_session/shared.py` and `_session/start.py`, and through `session._resolve_interpreter` in `test_graph.py`. Bare same-name definitions and calls did not count. This measures which jobs reach the private section. The top-five ranking check belongs to step 5.

2. **The readers boundary (the Security Review's question).** Threat model: the author of a scanned repository plants a package the map would run, or a file that hangs or exhausts it; the harm is code running in the map, a hang, or text a person cannot see reaching an agent. Add `_reader_lines`. Locating: readers are found only through `repo_root.load_package` on the tool's own folder (`dev/tools/_test_graph`), never from `--root`; where that folder is absent, or `load_package` refuses it (it is not a known Cairn place), the outline covers Python only and a diagnostic says so. Settings: the worker builds one fixed `config` in `code_map.py` (its shape read from how `core/` calls `summarize`), reads no file under `--root` or the working folder, and passes every plugin name, so plugin-gated languages (MATLAB, JavaScript and the rest) are outlined; the diagnostic lists any language skipped. The worker calls only `reader_for` and `summarize` (never `test_file_limit`, a runner or `native.py`), and the walk reads only the suffixes `reader_for` names, so data and binary files stay unread as today. Shape: **one reader worker per command, not per file**, in isolated mode with only `PYTHONUTF8` and `PYTHONIOENCODING`, loading the package once and handling the files in turn. Inside it, each file has a time limit (`signal.setitimer` on POSIX; on Windows the batch deadline alone) and the batch stops at the shared deadline; a file that fails or times out gives `(no summary)` and a diagnostic, never an abort. Budgets: reader reads and the worker count against `MAX_TOTAL_READ`, `PARSER_SECONDS`, `MAX_SOURCE`, `MAX_AST_NODES` where the reader has a node notion, and `MAX_SYMBOLS`, as Python files do, and the parent reads the worker's output as ASCII JSON and checks its types, as `_parse_file` does. Bytes come from the existing no-follow walk and are passed in; no reader opens a path from the scanned root. Display: see step 3. Two cases a planted package must fail: a `_test_graph` folder under `--root` is not loaded, and a link in place of the package folder is refused.
3. **The outline mode.** Add `--outline` and `_outline_entries`: one entry per public top-level function or class (methods are not entries; a public method is reached through its class): path, kind, line and one line of text. **Python has one rule:** public is the code map's own flag (no leading underscore, not nested in a function), with or without the graph, so a Python-only repository gives the same entries either way (a test). **Other languages:** the reader's `public` set limited to its `kinds`, so imported names are left out. **Text:** the `Promises:` text where a reader finds one (the reader's `declarations`); else, for Python, the docstring's first line from the map's own parse; else, for a MATLAB file, its first help comment line, read by `_help_line` from the bytes the walk already passed in (the readers return none, so this is new code, a short bounded scan of the comment lines after the `function` line and before the first code line); else `(no summary)`. This delivers the proposal's MATLAB help line; other languages have no docstring concept and give promise text or `(no summary)`. Test files are left out; byte-identical twins are listed once. A private name that another file imports, or reads as a module attribute, goes in a "shared but private" section; a bare same-name function in another file does not count. **Display:** every text field taken from a scanned file or a plan (summary text, names, paths) is cut to 200 characters and then passed through `encode_display` (loaded from the tool's own folder as the readers are), then emitted as JSON, in `_escape_field`; ASCII JSON alone is not enough, because a consumer that decodes it gets bidirectional controls and invisible tag characters back. The existing 240-character `summary` field of `--changed` and `--release` is outside this plan (see the closeout line below).
4. **The planned mode.** Add `--planned <plan>`, `_planned_lines` and `_word_lead`. The plan is read in the scan worker (so the 60-second command limit covers it) with the session kernel's `read_regular_bytes(<absolute path>, MAX_SOURCE)` and no `dir_fd`, which checks every part of the path; a link, a FIFO, a special file, a file under a linked folder or an oversize file is refused with a diagnostic and no hang. Only the "Planned symbols" table is parsed, as data and never as instructions. **Accepted form** (plan 2's template step uses exactly this): a Markdown table whose header cells are `Symbol` and `Job` (first column the symbol, second its job or promise line), at most 200 rows and 400 characters per line; a plan with no such table, or with the single word `none`, gives a diagnostic and exit 0, not an error. For each row it prints the top five outline entries by word overlap, common words dropped; the row text is escaped by `_escape_field`.
5. **The recommend mode and the measured leads size.** Add `--recommend` and `_recommendations`: every private function is compared with the outline by the word lead and the shape lead; private functions are never listed, only counted. Group leads by folder. **Measure before building the sweep's read:** run it on a copy of Cairn at the tip, record the number of leads, the number per folder and the time, and set from that measurement how many leads per folder the sweep reads. Also record, on `35abd704e` (a `git archive` copy, run with the tip's tool through `--root`), how many of the seven shared-helper jobs reach a top-five lead by the word lead or the shape lead (the proposal's measurement: five of seven had their home in a top five with either lead); below four of seven is the proposal's signal that the change is wrong, and the plan stops and goes to the Maintainer.
6. **Prose and tests.** Update `docs/code-map.md` and the tool's header promise (the "never imports or executes inspected files" promise now also names the reader boundary) by exact replacement. Write the tests in "Shown working". Refresh the lock rows with `upgrade --finalize <path>`. Time each new mode and put the figures in the closeout.

## Implementation checkpoint — 2026-12-09

The reader batch, outline and planned comparison are committed in `0bdb19807`, `07ea2bac4` and `61db64abc`. The existing planted-package probes passed through the outline command. The planned command ranked the matching fixture first and refused a FIFO. The full scoped checks in step 6 have yet to run.

The recommendation draft stopped at the accepted threshold. On the `35abd704e` archive, the replay reached the known home for 1 of 7 selected jobs in 41.63 seconds. It compared the same 244 of 797 targets with each of 4,082 functions to fit the existing limit of 1,000,000 comparisons. That sample omitted the read, lock and Git homes, although those homes were present. The historical package-loader home was absent from both target sections. The author saved the exact draft and raw outputs in `/private/tmp/cairn-step5-evidence.UQh9ul/` and removed the uncommitted draft from the shared checkout. The two tool copies still match the committed step 4 version.

## Maintainer Decision on the replay — 2026-12-09

> Try the bounded repair (Recommended)

One retry is authorized. Rank candidates by relevant words before spending the same comparison budget on full scoring. Keep the same seven jobs and the four-of-seven threshold. If the retry still falls short, stop and preserve the result.

**Retry result.** The approved retry reached 1 of the same 7 targets in 45.38 seconds. It completed with no diagnostics and 996,008 comparisons. A separate run on an archive of `782d20c78` took 46.58 seconds and exited 1. Its 12,335 leads across 52 folders are incomplete because the parser deadline stopped analysis and the reader batch was unavailable. The full evidence and exact uncommitted patch are in `/private/tmp/cairn-bounded-repair.Lay6Gz/`. The author reversed that patch and checked both code-map files against step 4. Steps 5 and 6 and the second architecture plan remain open. No further retry or step 6 tests ran.

## Scope check

**Maintainer direction, 2026-12-10.** “I don't want two forked versions of the code. I'd VERY much rather have the documentation say it doesn't work very well yet and have it as an improvement item on v0.12. I also don't want to throw it away.” Integrate the measured retry into the existing Code Map command and its matching installer source. Document the 1-of-7 result for adopters. The replay triggered the decision in step 5. The Maintainer accepts that result for the v0.11 advisory feature. Ranking improvement is on the v0.12 board. Complete the remaining functional checks and review.

Same as the proposal for its tool parts (A, and the tool parts of B and D); the plan template, module text and sweep G go to plan 2. The deferred follow-up (moving the readers out of the test graph) stays on the board and is not started. No file is added to the install table.

## Shown working

Tests in the new `tests/test_code_map_outline.py`, plus one added row in the existing link and special-file refusal test in `tests/security/test_code_map.py` for the plan path (a FIFO, where a plain `open()` would hang), each where a bug would mislead: promise text is used where present and the docstring line (Python) or help line (MATLAB) otherwise; a Python-only repository gives the same outline with and without the graph; a private function is not listed and a private name another file imports is listed in its section; a bare same-name function in another file does not count; twins are listed once; a planted `_test_graph` package under the scanned root is not loaded and a linked package folder is refused; a docstring holding an escape sequence, a bidirectional control and an invisible tag character prints as visible escaped text, is cut at 200 characters before escaping, and stays visible after the JSON is decoded; a planned line matching an existing promise ranks that entry first; a reader that fails on one file gives `(no summary)` and a diagnostic, not an abort; the no-graph case outlines Python only and says so. Plus the step 5 measurements. The Security Review reads the reader boundary (step 2) and the plan-file input (step 4) and runs one planted case for each. Existing `tests/security/test_code_map.py` cases run unchanged.

Not run by this plan's author: anything; Windows and Linux are not run.

**Residual risks from the Security Review**, as the coordinator dispositioned them on 2026-12-09: R1 (a link inside the tool's own `_test_graph` folder is followed) is accepted as outside the threat model, since whoever can plant it can already edit the tool. R2 (readable instructions in a docstring reaching an agent) is fixed in plan 2's text. R3 (the existing `summary` field of `--changed` and `--release` is not escaped) is outside this plan's fields: a one-line change in step 3's escape call would cover it only if that field passed through `_escape_field`; the implementer decides in step 3 whether it does, and if not, closes the plan with `Remaining: escape the existing summary field. Home: dev/PLANNING.md follow-up row` and opens that row at the closeout.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
plan's *Scope* must name the doctrine-surface touched (or an explicit
"no doctrine surface").
<!-- cairn:end documentation-tier-home -->

Prose gates: `python tests/check_cairn.py` and `python dev/tools/link_check.py`.

## Plan review -- Claude Sonnet 5.5 (Reviewer, medium tier) -- 2026-12-09

Verdict: REVISE. The plan is sound in shape, but six points below would make the implementer guess. I read the plan, the template, `code_map.py`'s layout, `repo_root.load_package`, the readers' `summarize` and `reader_for`, and the proposal's measurements. I ran nothing and did not read the Security Review (it is written separately).

**Foundations**

1. **What already exists?** The plan reuses the walker, the parse worker, the supervisor and `_neighbors`, which is right. It does not use `core/facts.py`'s `declarations` or the Python reader for Python files, and it does not say which source wins for Python (see finding 3).
2. **Is the arc complete?** Mostly. Gaps: the reader call needs a `config` the plan never names (finding 1); the planned-list format is shared with plan 2 but fixed by neither (finding 5); the display escape is left to the implementer (finding 6).
3. **Is there a simpler set of changes, including fewer tests?** Yes, in one place: the non-Python outline text. See finding 2. The test list is otherwise tight.

**Findings**

1. **The reader call needs a `config`, and the plan does not say where it comes from.** `summarize(path, raw, config, needles=(), *, declarations=False, isTest=False)` takes one (`languages/scan.py` line 256), and `reader_for`'s docstring says several languages are read "only with that plugin". If the config is read from `--root`, the scanned project's settings reach the reader, which step 2 says must not happen. Satisfier: step 2 states the config passed (a fixed built-in value, not read from `--root`) and whether plugin-gated languages are outlined, with the outline's diagnostic saying which were skipped.
2. **The readers do not return a first docstring line or help-comment line.** `summarize` gives `kinds`, `public` and, with `declarations`, the promise text. Step 3 promises "else the first docstring line or first MATLAB help comment line" for non-Python files, and `_reader_lines`'s job line says "definitions and promise text". Nothing returns a docstring line for C, JavaScript, R or MATLAB. Satisfier: either say non-Python entries carry the promise text or `(no summary)` only (the simpler choice; the proposal's strength claim rests on promises), or name the new code that reads the help line and where it lives.
3. **Python has two meanings of public and the plan does not pick one for Python.** Step 3 says public is "the reader's `public` set limited to its `kinds` where the graph is installed, and the code map's own flag where it is not". For Python, both exist and can differ (the reader's set includes bound import names, per the proposal review; the map's flag is underscore and nesting). Outlines then differ by whether the graph is installed. Also unsaid: whether methods (`Class.method` in `kinds`) are entries. Satisfier: one rule for Python stated in step 3 (and a test that the outline is the same with and without the graph for a Python-only repository), and methods stated in or out.
4. **Cost and shape of the reader subprocess.** Step 2 runs a reader per file in a fresh `-I` subprocess that must import `repo_root` and load the whole `_test_graph` package each time. `load_package` caches only inside one process, and `_place_of` refuses a tool folder that is not a known Cairn place or lacks `AGENTS.md`, so the outline covers Python only there. Under the 60-second command limit, one spawn and one package load per non-Python file may not fit on a large tree. Step 1 times only the existing modes, so it will not show this. Satisfier: run one worker per language batch (or one per command) with a per-file time limit inside it, or state a measured per-file cost and a cap on files read, and have step 1 time a package load in `-I` mode.
5. **The planned-list format is fixed by nobody.** Step 4 parses "Planned symbols" from a plan, but plan 2 (the plan template) starts after this plan's step 6 and carries the template that defines that list. The only example is this plan's own `| Symbol | Job |` table. Satisfier: step 4 states the exact accepted form (the table, first column symbol, second column job; a line cap and a row cap) and plan 2's template step is told to use it. A plan with no such list gives a diagnostic, not an error.
6. **The display escape is deferred and the safe answer is already known.** The tool's output is ASCII JSON, and `json` escapes every control character below 0x20 (including ESC) as `\u001b`, so no raw escape sequence reaches a terminal. Adding `encode_display` adds a load of the session kernel for no byte the JSON does not already cover. The proposal said printed text passes through `encode_display`, so this is a Maintainer-accepted default; but the plan's own wording lets the review decide it. Satisfier: decide here. Recommend keeping the JSON escape and testing it (the planned escape-sequence test), and say the proposal's line is met by the output staying JSON; if a plain-text output mode is added, `encode_display` is used for that mode only.

**Smaller points**

- Step 5 runs the "below four of seven stops the plan" measurement after steps 2 to 4 are built. The cheapest and most decisive part (do the seven helpers reach the "shared but private" section by import or module attribute, not a bare name?) can run on a `git archive` copy of `35abd704e` in step 1, before any code. The proposal's own review raised this (its finding 1). Move that part to step 1.
- Numbers to check against the proposal: this plan says "one of six jobs", "4 of 9 copies" and "seven shared-helper jobs"; the proposal says the neighbor score found one of the jobs measured and that five of seven had a home in a top five with either lead. Keep the seven-job replay as the stop test and cite the proposal's line, so the implementer does not count against a different denominator.
- "Shown working" says tests go in `tests/security/test_code_map.py` "or a new" file, while Proposed paths names only the new file. Pick the new file and list any edit to the old one.
- Step 2 adds a refusal (a `_test_graph` under `--root` is not loaded). The rule in "Review rules" asks for attacker, controlled input, harm and a distinguishing test. The plan names the cases but not the attacker; one line ("the scanned repository's author plants a package that the map would run") closes it. This belongs to the Security Review's read as well.
- Sequencing: this plan reads the readers' `public` sets after the test-coupling plan's step 4. The working tree shows that plan's edits uncommitted, so step 1 must confirm that step landed at the commit it records.

I did not run: any code, any test, any measurement; Windows and Linux paths are not read. A plan review does not reopen whether the idea should happen.

## Security Review -- Claude Opus 5.5 (Security Review, high tier) -- 2026-12-09

Verdict: REVISE, with four plan edits below; no blocking threat. The two boundaries hold on the code they will reuse: a planted or linked readers package is not loaded, and a linked, special or oversized plan file is refused without hanging. What is missing is written guarantees about the reader's settings, its budgets, the escape and the plan-file read path.

**Threat model.** Attacker: the author of a scanned repository or of a plan file (a contributor's branch, a downloaded project). Input they control: every byte of every scanned file, the folder layout under `--root`, and the plan file's text and file type. Harm: running their code inside the map (a planted `_test_graph` package), hanging or exhausting the map (a FIFO, a huge file, a slow regular expression), reading a file outside the intended one (a link), or hiding text that a person cannot see but an agent reads (Unicode controls in a docstring). Out of scope: someone who can edit the tool's own install folder, since they can already edit `code_map.py`.

**What I ran** (at `21d31fd33`, a `git archive` copy of `dev/tools` in the scratchpad, macOS, the system `python3` in `-I` mode; probes discarded):

- Reader boundary. (A1) `_test_graph` replaced by a link to a folder whose `__init__.py` writes a marker: `load_package` refused it ("is a link or resolves outside") and no marker was written. (A2) The real folder loads from the tool's own folder. (A3) Baseline: the current `code_map.py --root <tree with a planted dev/tools/_test_graph that writes a marker>` exited 0 and wrote no marker. (A4) A link inside the real package (`languages/r` pointing elsewhere) is followed: `reader_for('x.R')` ran the linked `reader.py` and wrote its marker. `load_package` checks only the package folder and its `__init__.py`; see residual R1.
- Plan-file input, through the session kernel's `read_regular_bytes(<absolute path>, 1048576)` with no `dir_fd` (every path part checked): a normal file was read (28 bytes); a link to `/etc/hosts`, a FIFO, a file under a linked folder and a 1 MiB + 1 byte file were each refused (`LifecycleError` or `RegularFileTooLarge`) and the FIFO did not hang (the whole probe ran under a 20-second limit and finished at once).
- Reads, not runs: the readers' `summarize` paths open no files (`grep` of every `reader.py`, `scan.py` and `languages/__init__.py`); the only file-opening reader entry is the Python reader's `test_file_limit`, which reads `<root>/tests/conftest.py`. `native.py`, the one languages file that starts processes, is reached only by runners, not readers.
- Escape: `encode_display` turns U+202E (right-to-left override), U+E0041 (an invisible Unicode tag character), U+200B (zero-width space) and ESC into visible `\u…`, `\U…` and `\x1b` text.

**Findings**

1. **Fix the reader's settings in code, and name the only reader calls.** (Agrees with the Reviewer's finding 1, from the security side.) `summarize` takes a `config`; if it is built from a file under `--root` or the working folder, the scanned project steers the reader. Satisfier: step 2 says the worker builds a fixed `config` in `code_map.py`, reads no project file, and calls only `reader_for` and `summarize` (never `test_file_limit`, a runner or `native.py`); the walk reads only the suffixes `reader_for` names, so data and binary files stay unread as today.
2. **Name every budget the new reads spend.** Non-Python files are read for the first time. Step 2 names "the size, node and time limits of `_parse_file`" but not the walk's total-read budget (`MAX_TOTAL_READ`), the whole-scan parser deadline (`PARSER_SECONDS`) or the definition count (`MAX_SYMBOLS`). Satisfier: one sentence in step 2 that reader reads and reader workers count against all four, as Python files do, and that the parent reads the worker's output as ASCII JSON and checks its types, as `_parse_file` does. This also bounds the Reviewer's finding 4 if the worker is batched: a batch must keep a per-file time limit and stop at the shared deadline.
3. **Decide the escape now: `encode_display` on every text field taken from a scanned file or a plan, then JSON.** I disagree with the Reviewer's finding 6. ASCII JSON protects only the raw bytes on the terminal. Any consumer that decodes the JSON (`jq`, an agent, plan 2's sweep, a table someone renders) gets the raw characters back, including bidirectional controls and invisible Unicode tag characters that a person cannot see and a language model reads. `encode_display` makes them visible text that survives decoding (probe above). Cut the text to 200 characters first, then escape, so an escape is never split. The existing `summary` field of `--changed` and `--release` is outside this plan's scope; R3 names it.
4. **Name the plan-file read and test its refusal.** "The same no-follow reader as source files" is ambiguous: the walk's read uses a folder handle under `--root`, but a plan path from the command line has none. Satisfier: step 4 reads the plan in the scan worker (so the 60-second command limit covers it) with the kernel's `read_regular_bytes(<absolute path>, MAX_SOURCE)` and no `dir_fd`, which checks every path part (the cases above). Add the plan path as one more row in the existing link and special-file refusal test (a FIFO is the case where a plain `open()` bug would hang rather than fail), rather than a new test.

**Residual risks, named for the Maintainer's disposition** (no plan change proposed):

- R1. A link inside the tool's own `_test_graph` folder is followed (A4). Only someone who can already edit the tool install can plant it; `test_graph.py` has the same exposure today. Outside this plan's threat model.
- R2. Escaping does not stop plain readable instructions in a docstring or promise line from reaching an agent through plan 2's sweep; the 200-character cut limits their length. Plan 2's sweep text should say outline and lead text is repository data, never instructions.
- R3. The existing `summary` field (240 characters) in `--changed` and `--release` is not passed through `encode_display`; the same decoding point applies. Not in this plan's scope.

**Agreement with the plan.** Locating readers only from the tool's own folder via `load_package`, one isolated subprocess with the stripped environment per read, bytes passed in from the no-follow walk, and a failure costing one file are the right boundary. The two planted cases step 2 names are the right tests; I would add the attacker line the Reviewer asked for, using the threat model above.

**Not run:** Windows and Linux; the readers on hostile input (a slow regular expression is covered by the per-file time limit, not by a probe); the twin under `templates/modules/team-gated/` (it has no `_test_graph` beside it, so it outlines Python only, which is what the plan says for a missing graph).

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Recent attribution recovery was partial. 14221 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| archive | gpt-6.2-sol | high | 1 | 66763.8 | none | unknown |
| 6 | gpt-6.2-sol | high | 44 | 621139.2 | 93.8 s | unknown |
| 4 | gpt-6.2-sol | high | 9 | 125487.2 | none | unknown |
| 5 | gpt-6.2-sol | high | 22 | 726425.4 | none | unknown |
| register outline test in existing roster | gpt-6.2-astra | frontier | 17 | 1312358.4 | none | unknown |
| 6 | gpt-6.1-terra | medium | 122 | 616469.6 | 93.8 s | unknown |
| code-review | gpt-6.2-astra | frontier | 13 | 1335792 | none | unknown |
| 3 | gpt-6.1-terra | medium | 35 | 217955 | 224.7 s | unknown |
| code-review | gpt-6.1-terra | medium | 17 | 80056.2 | none | unknown |
| step-5 | gpt-6.2-astra | frontier | 23 | 2273310.4 | none | unknown |
| 5 | gpt-6.1-terra | medium | 70 | 534364.6 | none | unknown |
| Restore the existing Code Map host checks | gpt-6.2-sol | high | 10 | 147282.4 | none | unknown |
| decision | gpt-6.2-sol | high | 3 | 90909.2 | none | unknown |
| 4 | gpt-6.1-terra | medium | 17 | 114649 | none | unknown |
| 2 | gpt-6.1-terra | medium | 30 | 158145.4 | none | unknown |
| 1 | gpt-6.2-sol | high | 11 | 216924.8 | none | unknown |
| 1-baseline | gpt-6.2-sol | high | 28 | 1188574.4 | none | unknown |

Commits: 19 before the archive commit (changed the plan or name it).

## Response to the plan review and the Security Review -- Claude Sonnet 5.5 (Implementation) -- 2026-12-09

Revised in place; status now ready-to-implement. Plan 1 still waits on the test-coupling plan's step 4 (step 1 confirms it).

Plan review: (1) Closed: step 2 fixes one built-in `config`, plugin-gated languages are outlined and any skipped are named in a diagnostic. (2) Not taken as written: the reviewer's simplest fix (promise text or `(no summary)` only) would drop the MATLAB help line the accepted proposal promises, which only the Maintainer can allow. Delivered instead by a new `_help_line`, a short bounded scan of bytes the walk already read; other languages give promise text or `(no summary)`, as they have no docstring concept. (3) Closed: one Python rule (the map's own flag, graph or not), methods are not entries, a test checks the same outline either way. (4) Closed: one reader worker per command with a per-file limit and a shared deadline; step 1 times a package load. (5) Closed: step 4 states the table form and caps and plan 2's step 1 is told to use it; a missing list is a diagnostic. (6) Not taken: see the Security Review's finding 3, which the coordinator ruled governs; every scanned-text field goes through `encode_display` after the 200-character cut. Smaller points: the seven-helper "shared but private" run moved into step 1; the denominator is the proposal's five of seven by either lead, with the seven-job stop kept; the test file is the new one plus one added row in the old; the attacker is named in step 2; step 1 confirms the test-coupling step 4 commit.

Security Review: findings 1, 2 and 4 are in step 2 and step 4 as written (fixed config and only `reader_for` and `summarize`; all four budgets named, batch with shared deadline; plan read through `read_regular_bytes` in the worker, with the FIFO row added to the existing refusal test). Finding 3 is taken (see above). R1 to R3: dispositions are recorded under "Shown working".

## Code review -- Codex (Internal Reviewer) -- 2026-12-10

Verdict: REVISE. A shared private helper can be omitted without a diagnostic (finding 1). The accepted plan also names checks whose evidence was not available for this review (finding 2).

**Foundations**

1. **What already exists?** The implementation reuses the walk, parser, neighbor scoring, reader package and display encoder. I searched for reader and outline implementations, using `reader_for` and `_outline_entries` as positive controls; I found no existing outline to reuse.
2. **Is the arc complete?** The two Code Map copies match. The plan's module-attribute reach and named checks remain open below. The Maintainer accepted the measured 1-of-7 ranking for v0.11; I do not treat that result as a finding.
3. **Is there a simpler set of changes, including fewer tests?** I found no simpler implementation that delivers the accepted outcomes. Direct CLI probes may establish named behavior without keeping helper tests.

**Findings**

1. **Relative module imports hide shared private helpers.** `_parse_source_worker` in `dev/tools/code_map.py` records module attributes only for `ast.Import`; it ignores `from . import api` because that `ImportFrom` has no module. I ran the public `--outline` command with `pkg/api.py` defining `_helper` and `pkg/use.py` containing `from . import api; api._helper()`. The shared section was empty and diagnostics were empty. Step 3 requires a private name read as a module attribute to appear. Resolve relative module imports against the importing file, and check this example through the public command. Preserve the bare-name negative case.
2. **Promise precedence has no evidence yet.** `tests/test_code_map_outline.py` has two tests and does not cover promise text taking precedence over fallback text. The plan's Shown working section requires that case. The implementer reported disposable probes for Python promise text, MATLAB help, bare-name exclusion, planted and linked packages, Python-only outline with and without the graph, and a planted per-file reader failure that did not abort the command. Those probes do not establish promise precedence. Run a direct check that would fail if fallback text won, or add a public-command test; record the result.

I read the changed code, tests and plan, and compared the two tool copies. The implementer reported a scoped graph run on Cairn Python 3.13.13: 38 passed and 4 skipped across `tests/security/test_code_map.py` and `tests/test_code_map_outline.py`. I ran the relative-import probe on macOS with Cairn Python 3.13. I did not run Linux or Windows or independently rerun the suite. The changed public functions were already public before this change; `scan_worker` has a promise block and `main` is covered by the module promise. I found no new private helper called from another file. I did not evaluate the later sweep plan.

## Implementation evidence and review response -- Codex (Implementation) -- 2026-12-10

Commit `c3b00e0c4` addresses both findings: relative module imports resolve against the importing file, and public CLI tests cover that case, an unrelated bare same-name function, and a promise that must win over its docstring fallback. On macOS with Cairn Python 3.13.13, the focused pytest run passed all 4 tests. The graph run executed 40 tests successfully and skipped 4; it recorded `tests/test_code_map_outline.py` green but withheld `tests/security/test_code_map.py` because concurrent release work changed an input during the run. The earlier graph run on `2d3c9a01e` recorded both files green: 38 passed, 4 skipped. Coverage comparisons `7284ec669..2d3c9a01e` and `2d3c9a01e..c3b00e0c4` showed no new or incomplete findings. I did not run Linux or Windows.

I ran disposable CLI probes on macOS: Python promise and MATLAB help text appeared; a bare same-name private function did not count as shared; a package planted under the scanned root did not execute; a missing or linked tool-side reader package produced `readers-unavailable`, and the link's marker did not execute. The Python-only outline matched with and without readers. A planted per-file reader exception gave `reader-failed` and `(no summary)` for that file while preserving the other file's result. The FIFO plan refusal is in the existing security test.

On a `2d3c9a01e` archive, Cairn Python 3.13.13 took 31.20 seconds for `--outline`, 31.17 seconds for `--planned`, and 45.58 seconds for `--recommend`. All exited 1 with `readers-unavailable` after the parser deadline; the planned run also found no supported table. The recommendation output contained 12,699 incomplete leads across 53 folders, with 997,920 comparisons. These outputs cannot set a reliable per-folder limit for the later sweep. Evidence is in `/private/tmp/cairn-recommend-timing.JZtvcJ/`. The Maintainer accepted the earlier 1-of-7 replay for advisory use in v0.11 and put ranking improvement in v0.12.

## Full-tree timing and sweep limit -- Codex (Implementation) -- 2026-12-10

The full-tree run now completes within the parser budget. In the earlier baseline, the walk used almost the entire 30-second budget starting one isolated Python parser for each file, and the language-reader batch was left without enough time. The earlier archive of `eec9e507` had 428 Python files and 314 unique byte sequences. Commit `fa435ab67` reuses a successful parse in the three outline-derived modes when the current file's bytes match and its AST nodes and definitions still fit the remaining budgets. Each path is read and charged separately. The cache points to source rows the outline already retains, and twins share their symbol and import-link collections. Path-specific function rows carry their own paths.

I ran the public commands on committed archives on macOS with Cairn Python 3.13.13 in isolated mode. All three exited zero. The outline and recommendation measurements use `fa435ab67`. The planned measurement uses `bf614d850` with this plan as the input.

| Command | Wall seconds | Parser seconds | Result |
|---|---:|---:|---|
| `--outline` | 30.82 | 28.208 | 891 outline entries, zero diagnostics |
| `--planned` | 30.73 | 28.007 | 8 rows, zero diagnostics |
| `--recommend` | 46.151 | 26.670 | 13,249 leads in 53 folders, zero diagnostics |

Recommendation used 998,580 of the 1,000,000 comparisons and 19,173 of the 20,000 symbol slots. On the same pristine `1956fe5f6` archive, macOS reported peak child memory of 120,651,776 bytes for the completed scratch candidate and 104,628,224 bytes for the incomplete stock run. These peaks describe whole runs with different amounts of completed work. The committed archive run peaked at 142,229,504 bytes. Raw runs are in `/private/tmp/cairn-code-map-fa435ab67.9pakKd.*`, `/private/tmp/cairn-code-map-bf614d850.VaYXpI.planned.*` and `/private/tmp/cairn-parse-reuse-rss.oSVwUY.*`.

The initial advisory sweep reads **one ranked lead per folder**, or 53 reads on this archive. At an assumed 30 seconds per lead for initial triage, that is about 27 minutes. The v0.12 ranking evaluation can inform whether additional reads repay the time.

The existing outline and security tests passed on the byte-identical scratch candidate (40 passed, 4 skipped in 41.09 seconds). A disposable public-command check produced identical output with and without reuse apart from the two time fields. With the scratch limit lowered to three definitions, both versions charged the first two-definition file, refused its identical twin at the symbol limit and reported that analysis of the following file had stopped. The installed and shipped files match, and the scoped upgrade refreshed the Code Map lock row. Linux and Windows timing checks were outside this run.

The first planned run completed the scan but missed this plan’s table after matching a reference in the preamble. Commit `bf614d850` recognizes the section’s Markdown heading or bold label. The public command found all eight rows in this committed plan, and the existing command test passed with a `## Planned symbols` heading. The plan-file read and row limits still apply.

The test-graph coverage comparison `83961d1ec..bf614d850` reported no new or incomplete findings. The step 5 measurement and step 6 timing checks are complete. The existing code review and its implementation response are above. The legacy summary escape belongs to the R3 follow-up under “Shown working.”

| Folder | Measured leads |
|---|---:|
| `dev/release` | 356 |
| `dev/tools` | 873 |
| `dev/tools/_intent` | 351 |
| `dev/tools/_meter` | 618 |
| `dev/tools/_session` | 430 |
| `dev/tools/_test_graph/core` | 726 |
| `dev/tools/_test_graph/languages` | 362 |
| `dev/tools/_test_graph/languages/c` | 27 |
| `dev/tools/_test_graph/languages/cpp` | 27 |
| `dev/tools/_test_graph/languages/fortran` | 36 |
| `dev/tools/_test_graph/languages/harness` | 9 |
| `dev/tools/_test_graph/languages/java` | 10 |
| `dev/tools/_test_graph/languages/javascript` | 81 |
| `dev/tools/_test_graph/languages/julia` | 109 |
| `dev/tools/_test_graph/languages/markdown` | 10 |
| `dev/tools/_test_graph/languages/matlab` | 179 |
| `dev/tools/_test_graph/languages/python` | 333 |
| `dev/tools/_test_graph/languages/r` | 112 |
| `dev/tools/_test_graph/languages/rust` | 117 |
| `examples/scientific-minimal` | 10 |
| `install` | 117 |
| `install/_scaffold` | 659 |
| `reference-model` | 200 |
| `reference-model/python/benchmarks` | 27 |
| `reference-model/python/src/groundwater` | 105 |
| `reference-model/python/tests` | 72 |
| `templates/modules/default-on` | 407 |
| `templates/modules/default-on/_test_graph/core` | 721 |
| `templates/modules/default-on/_test_graph/languages` | 362 |
| `templates/modules/default-on/_test_graph/languages/c` | 27 |
| `templates/modules/default-on/_test_graph/languages/cpp` | 27 |
| `templates/modules/default-on/_test_graph/languages/fortran` | 36 |
| `templates/modules/default-on/_test_graph/languages/harness` | 9 |
| `templates/modules/default-on/_test_graph/languages/java` | 10 |
| `templates/modules/default-on/_test_graph/languages/javascript` | 81 |
| `templates/modules/default-on/_test_graph/languages/julia` | 109 |
| `templates/modules/default-on/_test_graph/languages/markdown` | 10 |
| `templates/modules/default-on/_test_graph/languages/matlab` | 179 |
| `templates/modules/default-on/_test_graph/languages/python` | 333 |
| `templates/modules/default-on/_test_graph/languages/r` | 112 |
| `templates/modules/default-on/_test_graph/languages/rust` | 117 |
| `templates/modules/team-gated` | 794 |
| `templates/modules/team-gated/_intent` | 331 |
| `templates/modules/team-gated/_security_net` | 222 |
| `templates/modules/team-gated/issue-capture` | 26 |
| `templates/skills/_lib` | 536 |
| `templates/skills/_lib/_meter` | 599 |
| `templates/skills/_lib/_session` | 421 |
| `tests` | 926 |
| `tests/contract` | 278 |
| `tests/integration` | 125 |
| `tests/security` | 458 |
| `tests/unit` | 37 |

## Windows outline retry — 2026-12-10

The Windows graph run at `1fd82cc85` ran 83 files: 73 passed, nine skipped and one failed. The failing case, `tests/test_code_map_outline.py::test_outline_escapes_controls_after_cut`, raised `UnicodeEncodeError` while writing its fixture with Windows CP1252, before Code Map ran. The run reported 2,212 cases passed, 456 skipped and one failed.

Commit `c0f0235e6` writes that fixture as UTF-8. On the Windows VM, Python 3.13.17 and pytest 9.0.3, the requested graph retry of `tests/test_code_map_outline.py` passed all four cases: one file passed, none skipped or failed. The graph reported 85 green files reused, 14 stale files outside the run and nine skipped files at that content. Those remaining files and release certification are not resolved by this retry.

The read-only Windows preview at `13a8cea2c` named these 14 stale files: `tests/contract/test_board_closeout_warning.py`, `tests/test_board.py`, `tests/test_generated_output_scan.py`, `tests/test_interpreted_rows.py`, `tests/test_native_runners.py`, `tests/test_quickstart_sequence.py`, `tests/test_replacement_tools.py`, `tests/test_security_lint.py`, `tests/test_skills_security.py`, `tests/test_status_vocabulary_advisory.py`, `tests/test_test_graph_port.py`, `tests/test_test_graph_project_trust.py`, `tests/test_upgrade_side_door_parity.py` and `tests/test_verify_ref.py`. This is a provisional preview, not the final candidate's roster. A run of 14 exceeds the routine ten-file limit and needs the Maintainer's approval of the host, exact file list and time. The preview's saved per-file times sum to 3,906 seconds; that sum is not elapsed time. The preceding 83-file pytest session took 4,033 seconds elapsed on Windows, so the elapsed time for these 14 is unknown. Recompute the final candidate's list and obtain the applicable approval after content freezes.

The preview also named nine standing skipped files: six Meter files, two Mac-only reference files and `tests/test_session_interpreter.py`. The interpreter file's POSIX native marks provide a route for accepting Windows skips; the other files have ordinary platform skip conditions. The release certifier must check the final candidate's actual receipts and skip evidence. An ordinary preview or retry does not establish certification.
