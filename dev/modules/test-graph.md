# Module: test-graph

<!-- promises: Lists the test graph's installed tools, what they need, the first steps, its read-only coverage report, and which commands are Cairn's own. -->

**Selected when:** default-on.
**Adds to:** one command, `dev/tools/test_graph.py`, with its code in the
`dev/tools/_test_graph/` package (each language's runner, and Python's pytest plug-in,
sit under `languages/<name>/`), including the advisory `coupling` report.
The rules for using them are in `dev/rules/testing.md`.

Each test names the functions and files it checks in a `Guards:` list in its
module docstring, and the selector reruns such a test only through that list. A
code edit selects the tests whose guards name the changed function or file. A
changed or removed function `Promises:` block also selects the tests that guard
its direct callers, one call deep; a caller that loads the file by a literal
path counts, and so does a MATLAB caller that names the file in its `% Calls:`
list. A top-of-file block change selects only the tests whose list names the
file, a folder holding it or its dotted module name. An edit to a helper no
guard names selects nothing; check it with temporary tests kept out of the
repository. A test with no `Guards:` list falls back on its language reader's
default links, in every language: a promise change in code it imports, calls or
includes selects it, one call deep as above, and so does a top-of-file change in
such a file. A body-only edit selects it only when its reader links the whole
file (a module loaded by name, a header include). Changes to test code, fixtures and support code under the tests
root, tracked data and explicitly guarded folders can also select tests.

`python dev/tools/test_graph.py coverage --current` prints a read-only inventory
of missing public symbol promises, missing file promises (in a code file only
when it has no functions or classes), private symbols with promises,
public declarations grouped under a module contract, and resolved guard
coverage. Its `unclassified-input` rows name input types the report cannot
confidently interpret. The report starts no tests and writes no graph state.
These findings do not change test selection or the release check.

`python dev/tools/test_graph.py coupling` reports each test's private reach and
whether it declares guards. It counts distinct names a test uses that an imported
file defines as private, not occurrences or names the file does not define.
Python dunder names such as `__init__` are public. A language whose reader cannot
check private reach says "private reach not checked"; Markdown is not applicable.
The report starts no tests and writes no graph state. Use `--strict` to exit 1
on private reach, a missing declaration, a partial answer or a read failure.
A `partial:` line means the reader linked the references it could resolve
and left others unresolved. The test can still be green. The `status`
summary counts partial tests.
An unreadable test or required input prevents the graph from keeping a pass
for that test. An independent test can keep its own saved pass.

## What it needs

- Python 3.11 or later and `pytest` in the environment that runs the tests;
  `pytest-xdist` for `-n` workers. The tools use only the standard library.
- Python tests in a top-level `tests/` folder, and the project's code in
  `src/<package>/` or a top-level `<package>/` folder.
- No top-level Python package named `dev` of the project's own: the runner
  loads its pytest plug-in as `dev.tools._test_graph.languages.python.plugin`, and such a
  package would hide it.
- Git 2.45 or later for the object reads (`select` and `run`). The graph reads
  Git only through the session kernel's `git_read`: offline, ignoring replace
  refs and the user's and system Git configuration (your global ignore file does
  not hide files from the walked-folder listing; list them in the project's
  `.gitignore`), with the first absolute `PATH` entry outside the repository as Git. Below
  2.45 the graph refuses those reads. Its one Git write, the private `worktree`
  checkout of a run, uses that same Git and your configuration.

A project can remove the module with `modules_remove: [test-graph]` in its profile.
The module ships the registered Python, MATLAB, JavaScript, Julia, R, Rust, C, C++, Fortran and Java runners together. Graph
settings activate the native runners a project uses.

## Start

1. `python dev/tools/test_graph.py init` appends a complete `[tool.test_graph]`
   table to `pyproject.toml` (creating the file if there is none) and keeps the
   rest of the file as it was. It refuses an existing table, a linked
   `pyproject.toml`, or a project without a tests folder or a package folder. The
   tests folder is `tests/`, or the one top-level folder that `testpaths` names in
   `pytest.ini` or `pyproject.toml` (only `pytest.ini` when that file exists, as pytest does); two
   names, a nested path, a glob or a folder with no Python test file are refused.
   A `src/` layout gets `pythonpath = ["src"]`. If no folder under `tests/` holds tests,
   it adds a `canary` folder under `tests/` with one test that imports the project; the graph
   runs the canary folder when the Python environment changes.
2. Commit the table and any new canary file.
3. Name the tests for a change: `python dev/tools/test_graph.py select`.
4. Run them: `python dev/tools/test_graph.py run --files <canary test> <tests>`.
   The first run, and any run after the environment changes, must include the
   canary files the runner names. More than the routine limit (`ROUTINE_RUN_FILE_THRESHOLD`, 10 by default) of files needs
   the Maintainer's approval of the count (`--maintainer-approved <count>`).
5. `python dev/tools/test_graph.py status` shows what is green, stale or failed, and exits 0 only when every test file is green or accepted (see "What green means").

Results live in the repository's Git folder, shared by its worktrees; nothing
is committed. The store folder also keeps a `facts.json` cache that only makes
commands faster and may be deleted at any time.

## How the package is laid out

The command's code is the `dev/tools/_test_graph/` package. `core/` holds every selection
rule and the store: `select.py` (guards, reach, result keys), `store.py` (the saved
results and the runner), `coverage.py`, `status.py`, `roster.py`, `plugins.py`,
`cli.py` (the one parser), `facts.py`, which names what a reader returns, and
`runner.py`, which describes what a runner gives the core.
`languages/<name>/reader.py` is one language's reader, and `languages/__init__.py`
has `reader_for(path)`, the lookup that names the reader of a path. Each code
reader supplies syntax and lookup rules through the same interface. The
Markdown reader reads the `promises:` comment of a document or notebook.
`reader_for` takes no configuration. The core reads a `.m` file as source only
when `[tool.test_graph.plugins.matlab]` is set. Otherwise it stays data.

The command also loads `dev/tools/_session/` (the session tool's folder, beside
`tool_startup.py`) for the display escape, the link-refusing file reads and the atomic
write it shares with `session.py`, the Meter and `prose_diff.py`. It stops with status 2
and one named line when that folder is missing or linked. A name printed with a
backslash, a bar, a tab or an invisible character shows escaped. The store refuses
a Windows reparse point and a file that changes during a read, and its temporary
files are named `.cairn-write-*`. A link check walks only the folders below the
checkout, so a linked checkout folder is read. A link to a regular file is followed
for files the project owns (its settings, `environment.yml`, tracked inputs, a native
program's source and the MATLAB install's version and start files); a file the graph
writes or reads back (the store, the board, a native program's report) refuses a link.
The pytest plug-in's workers load the same session folder, named by the runner on
its command line (`--graph-tool-folder`), to write their reports; a worker that
cannot write its report writes none, and the run is then incomplete.

`languages/<name>/runner.py` is one language's test runner, and `languages/__init__.py`
has `runner_for(backend)`, the one lookup that names it. Python's is
`languages/python/runner.py`, which starts pytest and loads the plug-in beside it
(`plugin.py`); MATLAB's is `languages/matlab/runner.py`, with its driver
`test_graph_matlab_runner.m` in the same folder. A runner gives the core four things:
`identity` (the runtime's evidence identity), `run`
(start the named files and return a status and the evidence), `fold` (the per-file
results to record, with each skipped case's outcome, phase, reason and source where
the runner reports them), and `live_progress` (whether files are reported as they
finish). The core starts, folds and checks a run through these names and tests no
framework name. The release check reads the saved results through `core/release.py`.
`core/runner.py` has the exact signatures.

A reader turns one file into facts: its code without comments and blank lines, one
unit per definition (qualified name, kind, public or private, a digest, the names it
uses and its promise digest), a file-level unit for the code outside every
definition, the links it makes (imports and re-exports, declared calls, test support,
data it names) and the guards a test declares. A file the reader cannot read is
refused, and the core applies its module-wide fallback to it. `core/facts.py` has the
exact fields. The selection rules in `select.py` and `result_keys` read these facts alone: they parse no
language and test no file suffix. The coverage report and the configuration
reader keep some Python and Markdown knowledge.

**The parity rule.** The test selector is language-neutral. Every language plugin
gives it the same inputs the Python reader does: a file's code without comments and
blank lines, with its declarations kept; one unit per definition, marked public or
private; and the names each unit uses. Parity is in these inputs, so selection
follows the same rules in every language. A language's own test-framework conventions
do not change what a plugin provides. A new language adds a reader and a runner; the
core changes only for a concept no language has yet, through its own proposal, and the
change then applies to every language.

## Upgrading saved results

Run `git rev-parse --git-common-dir` to find the shared Git directory.
Cairn v0.11.0 reads format 13 from `test-graph/graph-<platform>.json`.
The next `run` converts a format-11 or format-12 graph at that name.
It keeps the original as `graph-<platform>.format-<N>.json` beside it, writes
format 13, and prints one line naming the backup. The conversion drops saved
release receipts and each Python result that counts skipped cases without naming
them; those files show stale until the next `run`. `status` reports the format and
changes nothing.

If the runner reports an older graph anywhere else, or a format older than 11,
move the reported file to a backup location before recording new results.
Rebuild with `run --files` for the tests you need, including any named
canaries. Keep any old snapshot blobs with your backup if you need them. A
short format-99 pointer file can stay in place.

## Python graph settings

In `[tool.test_graph]`, set `pytest_config` to the tracked pytest settings
file when the project has Python tests. A project without Python tests can
omit this setting. Set `canary` to one tracked Python test file that should
run first after an environment change. Existing `canary_folders` settings
continue to work.

Set `python_interpreter` to use the project's Python for pytest and its
workers. Name an installed interpreter by absolute path or a program name,
or use a plain checkout-relative path for a tracked interpreter. For an
untracked virtual environment, use its own executable path, such as
`/path/to/project/.venv/bin/python`. The selected
interpreter must be Python 3.10 or newer and have pytest installed. Cairn's
tools keep their own interpreter. The runner measures the packages the graph
watches in the selected interpreter and checks that pytest reports the same
packages. Preview and the release check use existing evidence and passive
checks. If the installation cannot be verified that way, the release check
leaves the environment unadmitted and explains why.

The Python reader keeps the known targets when conditional imports bind the
same name, including names a project module re-exports. It can follow a literal
project name passed to `import_module`. Use a `Guards:` entry for a target
the reader cannot resolve from a computed name.

## MATLAB tests

A MATLAB-only project uses Cairn's Python interpreter and an installed
MATLAB runtime. Use `init --plugin matlab --setup setup_groundwater.m
--canary tests/testPublic.m` for a new project with `tests/` and `src/`,
or add the plugin table to existing graph settings.

```toml
[tool.test_graph.plugins.matlab]
tests = "tests"
setup = "setup_groundwater.m"
canaries = ["tests/testPublic.m"]
python = "python"
```

Commit the setup file and inputs. MATLAB starts in the graph's private checkout.
It reads a `% Promises:` block from the file that owns the behavior, a
`% Guards:` list from the test, and a `% Calls:` list of repository-relative
callees from the caller's opening comment header. A guard is an exact repository
path, a folder ending in `/`, or `path/File.m::name` for one function, local function or method
(`Class.method`, or the method name alone when it is unique in the file). For
example, a test that reads one case can guard `src/groundwater_solve.m::groundwater_solve`
and `cases/verification/series.json`.

Keep test files outside package folders (`+pkg/`) and class folders (`@Class/`).
The graph reads files in those folders as support code. A listed test file
with no test cases counts as failed. MATLAB errors count as failed, and
unmet assumptions count as skipped. A file is green when at least one case
passes and none fails.

Record the installed launcher with `session.py environment set interpreters matlab`.
Use the actual launcher at `<matlabroot>/bin/matlab` or
`<matlabroot>\bin\matlab.exe` on Windows. The graph refuses a link.
Set `CAIRN_MATLAB` to override the record for one run. With neither setting,
the graph searches for the installed launcher on the Mac.

Add the optional `python` key when MATLAB tests call Python. With a program name
such as `python`, the graph tries `CAIRN_PYTHON`, the record's `interpreters.python`
entry, then the program on the system search path. On Windows, record the
project environment's own `python.exe` with `session.py environment set interpreters python`.
`CAIRN_PYTHON` overrides a program name in both `python` and `python_interpreter`.
An interpreter named by checkout-relative path must be tracked.
MATLAB receives the selected absolute path in `getenv('CAIRN_PYTHON')`.
For an existing setup that reads another variable, pass the path on in that
setup, for example `setenv('LHM_CLI_PYTHON', getenv('CAIRN_PYTHON'))`.
The graph measures the executable, its `pyvenv.cfg` files and declared
dependencies. A package installed into the environment without updating the
declared dependencies does not trigger a canary by itself.

The MATLAB reader gives the selector the same facts the Python reader does. An edit
to comments, help text or blank lines changes no key and reruns nothing, and a guard
on one method reruns only when that method, its class's `properties`, `events`,
`enumeration` or header, or its own promise changes. A change to the
promise of a private method or local function selects the tests of the public
definitions that reach it.

The reader links calls and handles to the project files that can supply them.
It also follows literal calls such as `feval('helper')` and parent classes such as
`pkg.Base`. If several files could supply a name, the reader links all of them.
A promise edit can select a test through these links. Edits to linked support
code under the tests folder can also select it.

A computed call such as `feval(name)` can leave a partial result. An edit
to a helper reached only by that call can leave the saved pass green. Add
a `% Guards:` entry for that helper so an edit selects the test. If the reader
cannot read the test or a guarded input, the saved pass cannot be reused.
The setup file is outside the code roots and is hashed whole, so even a
comment edit to it reruns every MATLAB test.

The existing graph commands apply to MATLAB and to mixed selections. The
approved count covers their combined scope, including applicable canaries.
`-n` controls pytest workers. The MATLAB path has been exercised on the Mac.

## JavaScript, Julia, R and Rust tests

JavaScript (`node:test`, files named `*.test.js`), Julia (`Test`, files named `test_*.jl`), R (`testthat`, files
named `test-*.R`) and Rust (`cargo test`, files named `tests/test_*.rs`) run on the
Mac only. Add the plugin table the way MATLAB's is added, for example `init --plugin javascript --setup
setup_groundwater.js --canary tests/public.test.js`. The setup file is a small source file that the tests
include or import, and it guards every test. Both languages use the MATLAB reader's header form: a
`Promises:` comment block on the file that owns the behavior and a `Guards:` list on the test, with `//`
comments in JavaScript and `#` comments in Julia and R. Definitions count only at the top level, and a guard on one
reruns on any edit to the whole definition, so a method belongs to its class. That selects more tests,
never fewer.

Host settings for these runners include `CAIRN_NODE` (the `node` program, default
`/opt/homebrew/bin/node`, Node 26 only), `CAIRN_JULIA` (default `/opt/homebrew/bin/julia`) and
`CAIRN_JULIA_DEPOT` (a depot folder you installed the packages into, outside the checkout). A run never
downloads anything. Julia reads the setup folder's `Project.toml` and committed `Manifest.toml`: each
non-standard package needs a tree hash, a `path` entry must stay inside the checkout, and a
`JuliaProject.toml`, `JuliaManifest.toml`, versioned manifest or preferences file in that folder refuses the run.
Julia does not re-hash a package tree when it loads it, so the depot's packages are trusted the way the MATLAB
installation is; Pkg checks tree hashes at install. Skipped, todo and broken cases count as skipped.
A file is green when at least one case passes and none fails. A requested file with no result counts
as failed. JavaScript, Julia and R start one child process per
requested file, each with its own scratch folder, so one file's global state cannot reach another's; `-n N` runs up to
N of them at once, and each file is saved green as it finishes, only after its own report and checks pass. Rust and
MATLAB keep one run for every file (cargo builds each crate once; MATLAB starts slowly) and save at the end.

The JavaScript reader follows literal side-effect imports such as
`import './setup.js'` and uses the known loader order for relative `require`
paths. The R reader follows both `source('helpers.R')` and
`source(file = 'helpers.R')`. It keeps both the test-relative and
checkout-relative links if either could supply the file. A computed path can
leave either language's test partial. Use a `Guards:` entry to name the source
when the reader cannot link it.

The Julia reader keeps links from literal includes and known module imports.
A computed include can leave a test partial while its saved pass still applies.
Use a `# Guards:` entry for a target reached by a computed path. An unreadable
required include or package record prevents reuse for the tests that need it.

The interpreted runners (JavaScript, Julia, R, Rust, MATLAB and Python) are rows of one table
(`languages/interpreted.py`): each row names its program setting, default, version probe, fixed driver, refused files and
limits, and keeps only the checks its language needs. Parity is the rule: a feature that one language has, every row has,
unless the tool itself differs. Python's difference is that pytest is one process whose plug-in selects tests and writes
its own results, so its row has no program setting, driver or per-file child; it shares the identity and the
unchanged-during-the-run check, and its plug-in, `-n` and the release launch stay in `languages/python/`.

These plugins, like pytest and MATLAB, run the branch's code with your rights. The JavaScript flags
(`node --permission`: reads limited to the checkout and one temporary folder, writes to that folder only, no
network, child process or worker) stop honest mistakes and do not hold against malicious code. Julia has no such
limit; its run protects only the packages it loads.

R runs `Rscript --vanilla` and sources the setup file for each test file. Use `CAIRN_R` to name the installed
`Rscript`. R uses its own library by default. To make another library available, set `library` in
`[tool.test_graph.plugins.r]` to an existing absolute folder outside the checkout, your home and your configured
`R_LIBS_USER` folders. Use `host` in the `place` column of `packages.csv` for packages loaded from that folder.
The runner loads the packages listed in `packages.csv` and checks their installed versions and locations.
Tests may load additional packages from the allowed libraries. Each saved R result records a fingerprint of
the packages its test loaded and the installed library metadata. A change in that metadata makes the R
result stale. Python and other languages keep their own results. R package and test code runs with your
rights, including file and network access. The graph checks the source origins of functions defined by
the setup file.

The Rust reader keeps links to known module files, including readable
candidates from conditional declarations. An unsettled call such as
`Thing::new()` can leave the test partial while its saved pass still applies.
Use a `// Guards:` entry to name a source the reader cannot link. If the reader
cannot read a required input such as the selected library, the saved pass
cannot be reused.

Rust builds offline from `Cargo.lock`:
the run refuses `.cargo`, `build.rs`, `[patch]`, path and git dependencies, `harness = false` and a lock that differs
from the crates cargo resolves (`CAIRN_CARGO`, `CAIRN_RUSTC`, and `CAIRN_CARGO_HOME`, a folder you fetched the crates
into). The locked crates' build scripts and the compiled tests run unsandboxed with your rights, and cargo checks a
crate's checksum when it unpacks it, so that folder is trusted as Julia's depot is. Like every runner but Python's, its results name no skipped case.

## Running the whole graph on another host

`test_graph.py run --launcher NAME ...` hands the whole `run` command and the exact commit to a launcher, a program
you chose for a remote shell, a container or a test VM. The graph then runs there, with that host's own store, roster,
refusals and release check; this machine saves nothing from it, and `status` and `run --release` read only
results this host's own graph made. Local is the default. The names a run may pick are the list `launchers = [...]` in
`[tool.test_graph]`; the host setting `CAIRN_LAUNCHER_<NAME>` (capitals, `-` as `_`) names the file, an absolute plain
executable file outside the checkout the graph runs from (a copy kept elsewhere, so a branch cannot edit its own launcher). The launcher answers `identity` with its name, its host and the SHA-256 of its own
file, and `run COMMIT -- ARGUMENT ...` runs the command. It receives only the scrubbed environment the runners use.
Its hash is read before its first run and again after, and what it returns (an exit code and text) is outside input.
A launcher such as the `remote` module's tool is a copy of one self-contained file kept outside the checkout; it sends the commit to a test machine through its encoded command route,
fails unless the host's private worktree is that commit with no change before and after, and ends the command there when
this side ends.

A run's scratch folder and the graph's copy of the source are readable only by the account that started the run.
A test that runs part of itself as another account must give that account readable copies of its own inputs.
Otherwise that account may import an installed copy of the package instead, with no error.

For runners that support project program settings, the committed project table says what program to use. The
per-worktree environment record says where to find it. An explicit `CAIRN_*` variable overrides the record for that
run, and the result says when it does. The graph uses a path in the project table as written.
Run `python dev/tools/session.py environment check` to inspect the record.

## C, C++, Fortran and Java tests

C (`tests/test_*.c`), C++ (`tests/test_*.cpp`), Fortran (`tests/test_*.f90`) and Java (JUnit 5, `tests/*Test.java`) run
on the Mac only, through one build step (`languages/build.py`). Add the plugin table as for the others, for example
`init --plugin c --setup setup_groundwater.c --canary tests/test_public.c`. The graph compiles each requested test file
with the setup file and every tracked source of the plugin's code roots, in place by absolute path, into a new build
folder outside the checkout. It builds every requested file before any test runs. A small harness
(`languages/harness/cairn_test.c`, `.h`, `.f90`, or for Java `CairnJUnitDriver.java`) registers the cases, runs them and
writes the report. The graph can track a header through a resolved include or an explicit `Guards:` entry.
A content edit selects the tests whose list names that header and the tests with no list linked to it. Each test file has a `Guards:` list in the plugin's comment form (`//`, or `!` in
Fortran). Definitions count at the top level (a class for Java), so a guard reruns on any edit to the whole
definition.

The C and C++ readers use the default compiler's known include folders. A
quoted include checks the source file's folder first. A required include the
graph cannot read prevents reuse for its test. A macro include can make the
test partial. Use a `// Guards:` entry to name the file when the reader cannot
resolve the include.

Host settings for these runners include `CAIRN_CC`, `CAIRN_CXX` (default: Apple clang through
`xcrun`), `CAIRN_FC` (default `/opt/homebrew/bin/gfortran`), `CAIRN_JAVA` and `CAIRN_JAVAC` (JDK 11), `CAIRN_JUNIT`
(default `~/.local/share/junit/junit-platform-console-standalone-1.13.4.jar`) and `CAIRN_GSON` (default
`~/.local/share/gson/gson-2.15.0.jar`, used by the Java reference model). Each jar's SHA-256 joins the identity; a run
never downloads anything. You can also name compilers and Java programs or jars in the plugin table, such as `cc`,
`cxx`, `fc`, `java`, `javac`, `junit` or `gson`. A plain checkout-relative program or jar is a tracked input.
An absolute program path can name an installation outside the checkout or
an untracked one inside it. Use a plain checkout-relative path for a tracked
program.

The default compiler flags are fixed (C11, C++17, `-O2 -ffp-contract=off`, `javac --release 11 -proc:none`).
The default Fortran build links the gfortran runtime libraries statically.
To use a project build, set `build` to a list of a program and its arguments in the plugin table. Use `build_files`
for its tracked inputs, such as `CMakeLists.txt` or a makefile. A bare command or absolute build program requires
at least one `build_files` entry. The runner supplies recording wrappers through `CC`, `CXX` and `FC` where
applicable. `CAIRN_HARNESS` names the harness directory. `CAIRN_TESTS` lists each requested index and source path
separated by a tab, one pair per line. Produce an executable `test-<index>` in `CAIRN_BUILD_DIR` for each pair.

Each line of the graph's local `runs.jsonl` log also lists the sorted names of the test files that run reported (left out, with `names_omitted`, above 1,000 files); the archive step counts them as the plan's Test files run.
Extra compiler inputs the runner observes appear in that log. Set `strict_inputs = true`
to refuse an unexpected input or a project build with no usable compiler dependency record. Tracked `.mod`,
`.smod`, `.gch` and `.pch` files can be used as build inputs. Tracked links do not count as source or headers.

The Fortran reader keeps links to eligible modules and follows re-exports it
can resolve. A test with an unsettled binding can remain partial and keep its
saved pass. Use a `! Guards:` entry for a source the reader cannot link. An
unreadable shared input in the default build prevents reuse for the tests
that compile it.

The Java runner expects class-path projects and refuses `module-info.java` in its test inputs.

The Java reader follows import precedence and resolves qualified type uses.
If more than one eligible owner remains, it links each and reports partial.
A static import can keep its top-level owner linked while the member stays
unresolved. Use a `// Guards:` entry for a target the reader cannot name.
An unreadable test prevents reuse of its own result. An unreadable shared
source affects the tests that compile it.

Skipped and aborted cases count as skipped. A file is green when at least one case passes and none
fails. A crash fails every case it did not report.

Compiled tests and the JVM run with your rights and can read files and use the network. The compiler record shows
the inputs the runner observed. Their results name no skipped case, so a skip in a no-skip tier of the release
roster stays a gap.

## What green means

A file is green when its saved pass still matches the file's inputs and no later
failure applies. A graph is all green on a host when every applicable test file is green there
and `python -B dev/tools/test_graph.py status` exits 0. Results are keyed by the file's inputs,
not by the interpreter that ran them, and results from runs with workers count. `run` fills a file the graph does not yet show
green. A run of the whole roster needs the Maintainer's approval.

Each host keeps its own results. A separate clone keeps them in its own store, which is lost
when the clone is deleted, so `status` in the main checkout must show the result. Use a
`git worktree` of the host's main checkout at the commit, or the main checkout when it has no
uncommitted changes. The graph's writer lock waits up to 10 seconds, then records nothing. Two
operating systems sharing one `.git` folder cannot see each other's lock, so give each host its own
clean checkout.

A failure, or a skip the graph does not accept, leaves the file unpassed on that host. Fix the
cause and run that file again. `status` exits 0 when every listed test file is green, or skipped or
failed and named for this platform in `tests/graph_accepted.txt`, and the environment is accepted.
It exits 1 for a stale or no-record file, a skipped or failed file that is not accepted, or an
unaccepted environment; 2 for a malformed accepted file; 3 for an empty graph. The accepted file never
makes a file green, and `run` never reads it.

## Release check

Run the release check in a clean worktree of the candidate commit and use `-B`
to keep Python bytecode files out of it:
`python -B dev/tools/test_graph.py run --release`. It refuses a Python other than the release
policy's `release_python`, verifies the exact committed checkout, and runs only this host's
release-only files whose saved results are stale. It records them as ordinary results, then
gives the verdict from the graph's saved results; a saved result from an earlier run counts. It
runs no ordinary file and reruns no failed, skipped or stale ordinary file: a required file that is
failed, skipped or stale is named with its reason. To fill that gap, run
`python -B dev/tools/test_graph.py run --files <paths>` and run the release check again. A
skipped case in a no-skip tier must match the release policy, read from the case
details saved with the file's result. To rerun a seeded, shuffled tenth of the
green release files without writing anything, use
`python -B dev/tools/test_graph.py run --release-spot-check`.

If the project Python lives inside your working checkout, run the release check from a clean
linked worktree at the same commit. The linked worktree shares the graph's saved
results. Make it resolve the same project Python to reuse those results. For a
program name in `python_interpreter`, record the working checkout's absolute
Python path as `interpreters.python` in the linked worktree, or set
`CAIRN_PYTHON` to that path for the release commands.

The graph uses the project's configured tests when there is no roster table.
A `[tool.test_graph_roster]` table can define tiers, platform membership and
release skip rules. An optional `release_python = "3.13"` in that table names the
required Python major and minor version. When `python_interpreter` selects a
project Python, the graph checks that Python's version and uses it for pytest
in release runs and spot checks. Set `host_marker = "native"` in `[tool.test_graph]` to read
`@pytest.mark.native("nt")` or `@pytest.mark.native("posix")` from committed
Python tests. An optional `variants=(...)` names exact parameter IDs. A marked
case needs an applicable host whose roster runs its file.

Release pytest uses the configured `pythonpath` directories. Use
`release_env_drop = ["VARIABLE"]` in `[tool.test_graph]` to exclude additional
inherited variables. A settled project setting from the worktree's environment
record can supply a value when that name survives the drop list and the invocation
does not set it.

Cairn applies its own independent release checks in addition to the graph verdict.
