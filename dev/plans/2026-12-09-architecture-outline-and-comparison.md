# Plan: The code map's outline and two comparison modes

**Source proposal**: dev/proposals/archive/2026-12-09-claude-strengthen-the-architecture-module.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`, `dev/rules/testing.md`

Heavy tier, as the Decision fixed it (the Maintainer, 2026-12-09: "Yes, I accept this proposal. Be sure that we use the new Plan format in implementing this one."). This is plan 1 of 2: the tool parts of the proposal's parts A, B and D. Plan 2 (`dev/plans/2026-12-09-architecture-plan-step-and-sweep.md`) carries the plan template, the module text and sweep G, and starts after this plan's step 6. The Maintainer's order on who implements, in chat on 2026-12-09: "Also, have this implemented by agents at the correct tier". The Decision's "new Plan format" is read here as the plan template as it stands, with each plan also carrying the proposal's "Planned symbols" list; that reading is the coordinator's, not the Maintainer's words.

This plan starts after step 4 of the test-coupling plan (`dev/plans/2026-12-09-test-coupling-in-the-test-graph.md`) lands, because that step changes the readers' `public` sets this plan reads. It edits no reader file.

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
| `_reader_lines` | Ask the graph's reader for each non-Python file's definitions and promise text, from the tool's own install folder only; a failure gives `(no summary)` and a report. |
| `_shared_but_private` | List the private names another file imports or reads as a module attribute. |
| `_word_lead` | Rank outline entries against a line of text by shared words, common words dropped. |
| `_planned_lines` | Read the "Planned symbols" list out of a plan file through the map's bounded reader. |
| `_recommendations` | Compare every private function with the outline by the word lead and the shape lead, and group the leads by folder. |

Reuse weighed: `_neighbors` and `_similarity` (the shape lead) are reused as they are for `--recommend`; the new word lead is separate because it compares text to text, not tree to tree. `_walk`, `_parse_file` and `_supervise_scan` are reused for every new mode, so the new modes add no second walker or time limit. For display, step 3 decides between `encode_display` (loaded from the tool's own folder as the readers are) and the ASCII JSON escape that already covers every output byte, and records which in the plan; the proposal says printed text passes through `encode_display`, so that is the default unless the plan review finds the tool must stay without it.

## The work

One commit per step; exact replacement; each commit refreshes the template twin and the lock rows it touches. Before editing for a step, declare it (`intent.py stage`) and claim its files. Doctrine surface: the shipped module's tool and `docs/code-map.md` only; none in `AGENTS.md`, `docs/methodology/` or the install table (no file is added).

1. **Before.** Record the commit and the interpreter. On a copy of the commit (never the shared tree), time `code_map.py`, `--changed` on one file and `--release` under `/usr/bin/time`, and save the outputs to the scratchpad. List which languages' readers are present and which return `public` by the language's own rule (the test-coupling plan's step 1 table, as step 4 of that plan left it). This step changes no shipped file.
2. **The readers boundary (the Security Review's question).** Add `_reader_lines`. It locates the readers only through `repo_root.load_package` on the tool's own folder (`dev/tools/_test_graph`), never from `--root`; where that folder is absent the outline covers Python only and says so in a diagnostic. It runs a reader inside a subprocess of the same kind as `_parse_source_worker` (isolated mode, the size, node and time limits of `_parse_file`, an environment with only `PYTHONUTF8` and `PYTHONIOENCODING`), so a reader that hangs or fails costs one file and reports a diagnostic, never an abort. A scanned file is read as bytes by the existing no-follow walk and passed in; no reader opens a path from the scanned root. A reader's text is cut to 200 characters and passed through the display escape step 3 names. Two cases a planted package must fail: a `_test_graph` folder under `--root` is not loaded, and a link in place of the package folder is refused.
3. **The outline mode.** Add `--outline` and `_outline_entries`: one entry per public function or class: path, kind, line and one line of text (the `Promises:` text where a reader finds one, else the first docstring line or first MATLAB help comment line, else `(no summary)`). Public means the reader's `public` set limited to its `kinds` where the graph is installed, and the code map's own flag where it is not, with imported names left out. Test files are left out; byte-identical twins are listed once. A private name that another file imports, or reads as a module attribute, goes in a "shared but private" section; a bare same-name function in another file does not count. Decide the escape here (see "What exists") and record the choice in the commit.
4. **The planned mode.** Add `--planned <plan>` and `_planned_lines` and `_word_lead`. The plan is read as a regular file by the same no-follow reader and size limit as source files, and only its "Planned symbols" list is parsed, as data and never as instructions. For each line it prints the top five outline entries by word overlap, common words dropped.
5. **The recommend mode and the measured leads size.** Add `--recommend` and `_recommendations`: every private function is compared with the outline by the word lead and the shape lead; private functions are never listed, only counted. Group leads by folder. **Measure before building the sweep's read:** run it on a copy of Cairn at the tip, record the number of leads, the number per folder and the time, and set from that measurement how many leads per folder the sweep reads. Also record, on `35abd704e` (a `git archive` copy), how many of the seven shared-helper jobs reach a top-five lead; below four of seven is the proposal's signal that the change is wrong, and the plan stops and goes to the Maintainer.
6. **Prose and tests.** Update `docs/code-map.md` and the tool's header promise (the "never imports or executes inspected files" promise now also names the reader boundary) by exact replacement. Write the tests in "Shown working". Refresh the lock rows with `upgrade --finalize <path>`. Time each new mode and put the figures in the closeout.

## Scope check

Same as the proposal for its tool parts (A, and the tool parts of B and D); the plan template, module text and sweep G go to plan 2. The deferred follow-up (moving the readers out of the test graph) stays on the board and is not started. No file is added to the install table.

## Shown working

Proposed paths:
- `tests/test_code_map_outline.py`

Tests in `tests/security/test_code_map.py` or a new `tests/test_code_map_outline.py`, each where a bug would mislead: promise text is used where present and the docstring line otherwise; a private function is not listed and a private name another file imports is listed in its section; a bare same-name function in another file does not count; twins are listed once; a planted `_test_graph` package under the scanned root is not loaded and a linked package folder is refused; a docstring holding an escape sequence prints escaped and is cut at 200 characters; a planned line matching an existing promise ranks that entry first; a reader that fails on one file gives `(no summary)` and a diagnostic, not an abort; the no-graph case outlines Python only and says so. Plus the step 5 measurements. The Security Review reads the reader boundary (step 2) and the plan-file input (step 4) and runs one planted case for each. Existing `tests/security/test_code_map.py` cases run unchanged.

Not run by this plan's author: anything; Windows and Linux are not run.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md):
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

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
