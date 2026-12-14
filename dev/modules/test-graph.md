# Module: test-graph

<!-- promises: Lists the test graph's installed tools, what they need, the first steps, its read-only coverage report, and which commands are Cairn's own. -->

**Selected when:** default-on.
**Adds to:** one command, `dev/tools/test_graph.py`, with its code in the
`dev/tools/_test_graph/` package. The rules for using it are in
`dev/rules/testing.md`.

Each test names the functions and files it checks in a `Guards:` list in its
module docstring, and the selector reruns such a test only through that list.
`dev/rules/testing.md` gives which tests an edit selects, including the
fallback for a test with no `Guards:` list; those rules apply in every
language. Changes to test code, fixtures and support code
under the tests root, tracked data and explicitly guarded folders can also
select tests.

**Partial links.** A reader links every reference it can resolve: the literal
links its language makes, such as imports, includes, `source()` calls and
module files, linking each file when several could supply a name. A `partial:`
line names a test with references left unresolved, such as a computed call or
path. The test can still be green, and the `status` summary counts partial
tests. An edit to a file reached only that way can leave a saved pass green, so
add a `Guards:` entry for any target the reader cannot link. An unreadable test
or required input prevents the graph from keeping a pass for that test; an
independent test keeps its own saved pass.

Two read-only reports start no tests and write no graph state.
`python dev/tools/test_graph.py coverage --current` lists missing public symbol
and file promises (a code file needs one only when it has no functions or
classes), private symbols with promises, public declarations grouped under a
module contract, resolved guard coverage, and `unclassified-input` rows for
inputs it cannot confidently interpret. Its findings change neither test
selection nor the release check. `python dev/tools/test_graph.py coupling`
reports whether each test declares guards and its private reach: the distinct
names it uses that an imported file defines as private (Python dunder names
such as `__init__` are public). A reader that cannot check private reach says
"private reach not checked"; Markdown is not applicable. `--strict` exits 1 on
private reach, a missing declaration, a partial answer or a read failure.

## What it needs

- Python 3.11 or later and `pytest` in the environment that runs the tests;
  `pytest-xdist` for `-n` workers. The tools use only the standard library.
- Python tests in a top-level `tests/` folder, and the project's code in
  `src/<package>/` or a top-level `<package>/` folder.
- No top-level Python package named `dev` of the project's own: the runner
  loads its pytest plug-in as `dev.tools._test_graph.languages.python.plugin`, and such a
  package would hide it.
- Git 2.45 or later for `select` and `run`; below that the graph refuses. The
  graph reads Git offline, uses the first absolute `PATH` entry outside the
  repository as Git, and ignores replace refs and your user and system Git
  configuration, so your global ignore file does not hide files: list them in
  the project's `.gitignore`. A run's one Git write, its private `worktree`
  checkout, uses that Git with your configuration.

A project can remove the module with `modules_remove: [test-graph]` in its
profile. The module ships the Python, MATLAB, JavaScript, Julia, R, Rust, C,
C++, Fortran and Java runners; graph settings activate the ones a project uses.

## Start

1. `python dev/tools/test_graph.py init` appends a complete `[tool.test_graph]`
   table to `pyproject.toml`, creating the file if needed and leaving the rest
   unchanged. It refuses an existing table, a linked `pyproject.toml`, or a
   project without a tests folder or a package folder. The tests folder is
   `tests/`, or the one top-level folder `testpaths` names (in `pytest.ini` when
   that file exists, as pytest does, else `pyproject.toml`); two names, a nested
   path, a glob or a folder with no Python test file are refused. A `src/`
   layout gets `pythonpath = ["src"]`. If no folder under `tests/` holds tests,
   init adds a `canary` folder under `tests/` with one test that imports the
   project; the graph runs it when the Python environment changes.
2. Commit the table and any new canary file.
3. Name the tests for a change: `python dev/tools/test_graph.py select`.
4. Run them: `python dev/tools/test_graph.py run --files <canary test> <tests>`.
   The first run, and any run after the environment changes, must include the
   canary files the runner names. More than the routine limit (`routine_run_file_threshold`, 10 by default) of files needs
   the Maintainer's approval of the count (`--maintainer-approved <count>`).
5. `python dev/tools/test_graph.py status` shows what is green, stale or failed, and exits 0 only when every test file is green or accepted (see "What green means").

Results live in the repository's Git folder, shared by its worktrees; nothing
is committed. The store folder also keeps a `facts.json` cache that only makes
commands faster and may be deleted at any time. Each line of the graph's local
`runs.jsonl` log lists the sorted names of the test files that run reported
(left out, with `names_omitted`, above 1,000 files); the archive step counts
them as the plan's Test files run.

## How the package is laid out

`dev/tools/_test_graph/core/` holds one file per job, each importing only the
files below it: shared path checks (`paths.py`), the `[tool.test_graph]` table
(`config.py`), Git listings and trees (`trees.py`), the code index (`index.py`),
guard rules (`guards.py`), result keys (`keys.py`), selection (`select.py`), the
saved graph (`store.py`), the environment and canaries (`environment.py`), the
`status` report (`status.py`), the `run` command (`run.py`), the release check
(`release.py`), `init` (`initialize.py`), the reports and the one parser
(`cli.py`), with `facts.py` naming what a reader returns. Each language has a reader and a runner,
`languages/<name>/reader.py` and `runner.py`, which `languages/__init__.py`
names through `reader_for(path)` (it takes no configuration) and
`runner_for(backend)`. The core reads a `.m` file as source only when
`[tool.test_graph.plugins.matlab]` is set; otherwise it is data. The Markdown
reader reads the `promises:` comment of a document or notebook.

The command and its pytest workers also load `dev/tools/_session/` (beside
`tool_startup.py`), shared with the other session tools, for display escaping,
link-refusing reads and atomic writes. The command stops with status 2 and one
named line when that folder is missing or linked; a worker that cannot write
its report leaves the run incomplete. The store's temporary files are named `.cairn-write-*`. A link is
followed only to a file the project owns, such as its settings or tracked
inputs; a file the graph writes or reads back, such as the store, refuses one.

A runner gives the core four things:
`identity` (the runtime's evidence identity), `run`
(start the named files and return a status and the evidence), `fold` (the per-file
results to record, with each skipped case's outcome, phase, reason and source where
the runner reports them), and `live_progress` (whether files are reported as they
finish). The core starts, folds and checks a run through these names and tests no
framework name.
The `languages/__init__.py` docstring has the exact signatures.

A reader turns one file into facts: the units the parity rule below lists, each
with its promise digest, a file-level unit for the code outside every
definition, the links the file makes and the guards a test declares.
`core/facts.py` has the exact fields. Selection reads these facts alone,
parsing no language and testing no file suffix; the coverage report and the
configuration reader keep some Python and Markdown knowledge. The core applies
its module-wide fallback to a file the reader refuses.

**The parity rule.** The test selector is language-neutral. Every language plugin
gives it the same inputs the Python reader does: a file's code without comments and
blank lines, with its declarations kept; one unit per definition, marked public or
private; and the names each unit uses. Parity is in these inputs, so selection
follows the same rules in every language. A language's own test-framework conventions
do not change what a plugin provides. A new language adds a reader and a runner; the
core changes only for a concept no language has yet, through its own proposal, and the
change then applies to every language.

The interpreted runners (JavaScript, Julia, R, Rust, MATLAB and Python) are rows
of one table, `languages/interpreted.py`, and a feature one row has, every row
has, unless the tool itself differs. Python's row has no program setting,
driver or per-file child, because pytest is one process whose plug-in selects
tests and writes its own results.

## Upgrading saved results

Run `git rev-parse --git-common-dir` to find the shared Git directory. Cairn
v0.11.0 reads format 13 from `test-graph/graph-<platform>.json`. The next `run`
converts a format-11 or format-12 graph at that name: it keeps the original as
`graph-<platform>.format-<N>.json` beside it, writes format 13, and prints one
line naming the backup. The conversion drops saved release receipts and each
Python result that counts skipped cases without naming them; those files show
stale until the next `run`. `status` reports the format and changes nothing.

If the runner reports an older graph anywhere else, or a format older than 11,
move the reported file to a backup location before recording new results, then
rebuild with `run --files` for the tests you need, including any named canaries.
Keep old snapshot blobs with your backup if you need them. A short format-99
pointer file can stay in place.

## Python graph settings

Python is enabled like any other language, by a `[tool.test_graph.plugins.python]`
entry: `tests` names the test folder, `pytest_config` the tracked pytest settings
file, and `canaries` (tracked Python test files) or `canary_folders` (folders
below `tests`) the tests to run first after an environment change. The same
entry takes `python_interpreter`, `watched_distributions`, `skip_plugin`,
`guard_marker` and `host_marker`. An older table that kept these keys directly in
`[tool.test_graph]` is moved by `python dev/tools/test_graph.py init --convert`.

Set `python_interpreter` in that entry to run pytest and its workers in the project's Python
(3.10 or newer, with pytest installed): an absolute path or program name for an
installed interpreter, a plain checkout-relative path for a tracked one, or an
untracked virtual environment's own executable, such as
`/path/to/project/.venv/bin/python`. Cairn's tools keep their own interpreter.
The runner measures the packages the graph watches in that interpreter and
checks that pytest reports the same packages. Preview and the release check
use only existing evidence and passive checks; if those cannot verify the
installation, the release check leaves the environment unadmitted and says why.

## MATLAB tests

A MATLAB-only project uses Cairn's Python interpreter and an installed
MATLAB runtime. For a new project with `tests/` and `src/`, run
`init --plugin matlab --setup setup_groundwater.m --canary tests/testPublic.m`;
otherwise add the plugin table to existing graph settings.

```toml
[tool.test_graph.plugins.matlab]
tests = "tests"
setup = "setup_groundwater.m"
canaries = ["tests/testPublic.m"]
python = "python"
```

Commit the setup file and inputs; MATLAB starts in the graph's private
checkout. The setup file is outside the code roots and is hashed whole, so even
a comment edit to it reruns every MATLAB test.

A function's promises go in a `% Promises:` list in its help block, the
comments directly after its `function` line; this holds for a file's main
function too, and a `classdef`'s help block holds its class's promises. A blank
line after the list's entries ends the help block. Only a
`% Promises:` list in comments above the first declaration stays the file's.
A test carries a `% Guards:` list, and a caller's opening comment header a
`% Calls:` list of repository-relative callees. A guard is an exact repository path, a folder
ending in `/`, or `path/File.m::name` for one function, local function or
method (`Class.method`, or the method name alone when it is unique in the
file). For example, a test that reads one case can guard
`src/groundwater_solve.m::groundwater_solve` and
`cases/verification/series.json`. Keep test files outside package (`+pkg/`)
and class (`@Class/`) folders; the graph reads files there as support code.

The MATLAB reader gives the selector the same facts the Python reader does. An
edit to comments, help text or blank lines reruns nothing. A guard on one
method reruns only when that method, its class's `properties`, `events`,
`enumeration` or header, or its own promise changes; a promise change on a
private method or local function selects the tests of the public definitions
that reach it. The reader links calls and handles to every project file that
could supply them, including literal calls such as `feval('helper')` and parent
classes such as `pkg.Base`. A computed call such as `feval(name)` can leave the
test partial (see "Partial links" above).

Record the installed launcher with `session.py environment set interpreters matlab`,
using the actual launcher at `<matlabroot>/bin/matlab` (`<matlabroot>\bin\matlab.exe`
on Windows); the graph refuses a link. `CAIRN_MATLAB` overrides the record for
one run. With neither, the graph searches for the installed launcher on the Mac.

Add the optional `python` key when MATLAB tests call Python. For a program name
such as `python`, the graph tries `CAIRN_PYTHON`, the record's
`interpreters.python` entry, then the system search path. On Windows, record the
project environment's own `python.exe` with
`session.py environment set interpreters python`. `CAIRN_PYTHON` overrides a
program name in both `python` and `python_interpreter`, and an interpreter
named by checkout-relative path must be tracked. MATLAB receives the selected
absolute path in `getenv('CAIRN_PYTHON')`; a setup that reads another variable
passes it on, for example `setenv('LHM_CLI_PYTHON', getenv('CAIRN_PYTHON'))`.
The graph measures the executable, its `pyvenv.cfg` files and declared
dependencies, so a package installed without updating the declared
dependencies does not trigger a canary by itself.

The graph commands apply to MATLAB and mixed selections; the approved count
covers their combined scope, including applicable canaries. `-n` controls
pytest workers. The MATLAB path has been exercised on the Mac.

## Other languages

JavaScript, Julia, R, Rust, C, C++, Fortran and Java run on the Mac only. Add
the plugin table the way MATLAB's is added, for example
`init --plugin javascript --setup setup_groundwater.js --canary tests/public.test.js`
or `init --plugin c --setup setup_groundwater.c --canary tests/test_public.c`.
The setup file is a small source file that the tests include or import, and it
guards every test.

| Language | Framework and test files | Comment | Host settings (default) |
|---|---|---|---|
| JavaScript | `node:test`, `*.test.js` | `//` | `CAIRN_NODE` (`/opt/homebrew/bin/node`, Node 26 only) |
| Julia | `Test`, `test_*.jl` | `#` | `CAIRN_JULIA` (`/opt/homebrew/bin/julia`), `CAIRN_JULIA_DEPOT` |
| R | `testthat`, `test-*.R` | `#` | `CAIRN_R` (the installed `Rscript`) |
| Rust | `cargo test`, `tests/test_*.rs` | `//` | `CAIRN_CARGO`, `CAIRN_RUSTC`, `CAIRN_CARGO_HOME` |
| C | `tests/test_*.c` | `//` | `CAIRN_CC` (Apple clang through `xcrun`) |
| C++ | `tests/test_*.cpp` | `//` | `CAIRN_CXX` (Apple clang through `xcrun`) |
| Fortran | `tests/test_*.f90` | `!` | `CAIRN_FC` (`/opt/homebrew/bin/gfortran`) |
| Java | JUnit 5, `tests/*Test.java` | `//` | `CAIRN_JAVA`, `CAIRN_JAVAC` (JDK 11), `CAIRN_JUNIT`, `CAIRN_GSON` |

Each language writes `Promises:` and `Guards:` lists in its own comment. A
test's `Guards:` list is in its opening comment. A function's `Promises:` list
is in the comment directly above it, with no blank line between: `//`, `///`
or one `/* */` block in C, C++, Java, JavaScript and Rust, `#` or `#'` in R,
`!`, `!>` or `!!` in Fortran, and `#` or a docstring in Julia. A Julia
docstring is code, so editing it also reruns the function's tests. When that
comment is also the file's opening comment, its `Promises:` belong to the
function; an opening comment with a blank line or other code below it keeps
its `Promises:` for the file. A list ends at the next heading, a line no more indented than
`Promises:` shaped like `Word words:`, or at a line underlined with `---` or
`===`, so a wrapped promise line may hold a colon. Documentation tags after
`Promises:`, such as roxygen `@param`, Javadoc `@return` or a Rust `# Examples`
heading, are read as promise lines, so editing a tag reruns the tests a
promise edit reruns.

Containers hold members, each with its own guard: a C++ `namespace`, `class`
or `struct`; a Java `class`, `interface`, `enum` or `record`; a JavaScript
`class`; a Julia `module`; a Fortran `module`; and a Rust `impl` block. A
member's name joins its containers' names with dots, for example
`src/groundwater.cpp::gw.solve` or `src/CaseData.java::CaseData.read`; a C++
anonymous namespace adds no name, and a Fortran module procedure keeps its bare
name, as `use` binds it. A guard on a member reruns when the member or its
containers' own lines (fields, declarations and other code between members)
change; a guard on a container covers all of it. A member is public as its
language exposes it, for example a `public` Java method of a public class, a
`pub` Rust method or a trait implementation's, a JavaScript method of an
exported class whose name does not start with `#`, or a C++ class member under
`public:`. A changed promise on a public function or member also reruns the
tests that guard its same-file callers; callers in other files are found only
for Python.

**Results.** In every runner except Python's, a file is green when at least one
case passes and none fails, a requested file with no result counts as failed,
and so does a MATLAB test file with no test cases. MATLAB errors count as
failed and its unmet assumptions as skipped. Skipped, todo and broken cases
count as skipped in JavaScript, Julia and R; skipped and aborted cases in C,
C++, Fortran and Java, where a crash fails every case it did not report. These
runners' results name no skipped case, so a skip in a no-skip tier of the
release roster stays a gap.

**Running.** A run never downloads anything. JavaScript, Julia and R start one
child process per requested file, each with its own scratch folder, so one
file's global state cannot reach another's; `-n N` runs up to N of them at once,
and each file is saved green as it finishes, only after its own report and
checks pass. Rust and MATLAB keep one run for every file (cargo builds each
crate once; MATLAB starts slowly) and save at the end.

**Trust.** These runners, like pytest and MATLAB, run the branch's code with
your rights, including file and network access. The JavaScript flags
(`node --permission`: reads limited to the checkout and one temporary folder,
writes to that folder only, no network, child process or worker) stop honest
mistakes and do not hold against malicious code. Julia has no such limit; its
run protects only the packages it loads. Julia's depot and Rust's crate folder
are trusted as the MATLAB installation is: Julia does not re-hash a package
tree when it loads it (Pkg checks tree hashes at install), and cargo checks a
crate's checksum when it unpacks it. The locked crates' build scripts, every
compiled test and the JVM run unsandboxed.

**Readers.** Each reader links as "Partial links" above describes; an
unreadable shared input affects the tests that compile or load it. The C and
C++ readers use the default compiler's known include folders, checking a quoted
include's own folder first. The graph tracks a header through a resolved
include or a `Guards:` entry: a content edit selects the tests whose list names
that header and the tests with no list linked to it.

**Julia** reads the setup folder's `Project.toml` and committed
`Manifest.toml`: each non-standard package needs a tree hash, a `path` entry
must stay inside the checkout, and a `JuliaProject.toml`, `JuliaManifest.toml`,
versioned manifest or preferences file in that folder refuses the run.
`CAIRN_JULIA_DEPOT` names a depot folder outside the checkout that you
installed the packages into.

**R** runs `Rscript --vanilla` and sources the setup file for each test file.
It uses R's own library by default. To make another library available, set
`library` in `[tool.test_graph.plugins.r]` to an existing absolute folder
outside the checkout, your home and your configured `R_LIBS_USER` folders, and
use `host` in the `place` column of `packages.csv` for packages loaded from it.
The runner loads the packages listed in `packages.csv` and checks their
installed versions and locations; tests may load more from the allowed
libraries. Each saved R result records a fingerprint of the packages its test
loaded and the installed library metadata, and a change in that metadata makes
the R result stale; other languages keep their results. The graph checks the
source origins of functions defined by the setup file.

**Rust** builds offline from `Cargo.lock`, with the crates fetched into
`CAIRN_CARGO_HOME`. The run refuses `.cargo`, `build.rs`, `[patch]`, path and
git dependencies, `harness = false` and a lock that differs from the crates
cargo resolves.

**C, C++, Fortran and Java** build through one step, `languages/build.py`. The
graph compiles each requested test file with the setup file and every tracked
source of the plugin's code roots, in place by absolute path, into a new build
folder outside the checkout, and builds every requested file before any test
runs. A small harness (`languages/harness/cairn_test.c`, `.h`, `.f90`, or for
Java `CairnJUnitDriver.java`) registers the cases, runs them and writes the
report. The default flags are fixed (C11, C++17, `-O2 -ffp-contract=off`,
`javac --release 11 -proc:none`), and the default Fortran build links the
gfortran runtime libraries statically. `CAIRN_JUNIT` defaults to
`~/.local/share/junit/junit-platform-console-standalone-1.13.4.jar` and
`CAIRN_GSON` to `~/.local/share/gson/gson-2.15.0.jar` (used by the Java
reference model); each jar's SHA-256 joins the identity. The plugin table can
also name compilers, Java programs or jars (`cc`, `cxx`, `fc`, `java`, `javac`,
`junit`, `gson`): use a plain checkout-relative path for a tracked program,
which is then a tracked input, and an absolute path for an installation outside
the checkout or an untracked one inside it. The Java runner expects class-path
projects and refuses `module-info.java` in its test inputs. When the graph
links C, C++ or Fortran tests itself (no project build), `link` in the plugin
table adds system libraries after the objects, as `-l<name>` words and
`-framework <name>` pairs, for example `link = ["-framework", "Accelerate"]`.

To use a project build, set `build` in the plugin table to a list of a program
and its arguments, and list its tracked inputs, such as `CMakeLists.txt` or a
makefile, in `build_files`; a bare command or absolute build program needs at
least one entry. The runner supplies recording wrappers through `CC`, `CXX` and
`FC` where applicable. `CAIRN_HARNESS` names the harness directory, and
`CAIRN_TESTS` lists each requested index and source path separated by a tab,
one pair per line. Produce an executable `test-<index>` in `CAIRN_BUILD_DIR` for
each pair. Extra compiler inputs the runner observes appear in the `runs.jsonl`
log; set `strict_inputs = true` to refuse an unexpected input or a project
build with no usable compiler dependency record. Tracked `.mod`, `.smod`,
`.gch` and `.pch` files can be build inputs; tracked links do not count as
source or headers.

**Program settings.** For runners that support project program settings, the
committed project table says what program to use (a path there is used as
written), and the per-worktree environment record says where to find it. An explicit `CAIRN_*`
variable overrides the record for that run, and the result says when it does.
Run `python dev/tools/session.py environment check` to inspect the record.

## Running the whole graph on another host

`test_graph.py run --launcher NAME ...` hands the whole `run` command and the
exact commit to a launcher: a program you chose for a remote shell, a container
or a test VM. The graph then runs there with that host's own store, roster,
refusals and release check; this machine saves nothing from it, and `status`
and `run --release` read only this host's own results. Local is the default.
List the names a run may pick in `launchers = [...]` in `[tool.test_graph]`.
The host setting `CAIRN_LAUNCHER_<NAME>` (capitals, `-` as `_`) names the
launcher: an absolute plain executable file outside the checkout the graph runs
from, so a branch cannot edit its own launcher. The launcher answers `identity`
with its name, its host and the SHA-256 of its own file, and
`run COMMIT -- ARGUMENT ...` runs the command. It receives only the runners'
scrubbed environment, its hash is read before its first run and again after,
and what it returns (an exit code and text) is outside input. The `remote`
module's tool is one such launcher, kept as one self-contained file outside the
checkout: it sends the commit to a test machine through its encoded command
route, fails unless that host's private worktree is that commit with no change
before and after, and ends the command there when this side ends.

A run's scratch folder and the graph's copy of the source are readable only by
the account that started the run. A test that runs part of itself as another
account must give that account readable copies of its own inputs; otherwise
that account may import an installed copy of the package instead, with no
error.

## What green means

A file is green when its saved pass still matches the file's inputs and no
later failure applies. Results are keyed by the file's inputs, not by the
interpreter that ran them, and results from runs with workers count. A graph is
all green on a host when every applicable test file is green there and
`python -B dev/tools/test_graph.py status` exits 0. `run` fills a file the graph
does not yet show green. A run of the whole roster needs the Maintainer's
approval.

Each host keeps its own results. A separate clone keeps them in its own store,
lost when the clone is deleted, so `status` in the main checkout must show the
result: use a `git worktree` of the host's main checkout at the commit, or the
main checkout when it has no uncommitted changes. The graph's writer lock waits
up to 10 seconds, then records nothing. Two operating systems sharing one
`.git` folder cannot see each other's lock, so give each host its own clean
checkout.

A failure, or a skip the graph does not accept, leaves the file unpassed on
that host; fix the cause and run that file again. `status` exits 0 when every
listed test file is green, or skipped or failed and named for this platform in
`tests/graph_accepted.txt`, and the environment is accepted. It exits 1 for a
stale or no-record file, a skipped or failed file that is not accepted, or an
unaccepted environment; 2 for a malformed accepted file; 3 for an empty graph.
The accepted file never makes a file green, and `run` never reads it.

## Release check

Run `python -B dev/tools/test_graph.py run --release` in a clean worktree of
the candidate commit (`-B` keeps Python bytecode files out of it). It refuses a
Python other than the release policy's `release_python`, verifies the exact
committed checkout, runs only this host's release-only files whose saved
results are stale and records them as ordinary results, then gives the verdict
from the graph's saved results; a saved result from an earlier run counts. It
runs no ordinary file: a required file that is failed, skipped or stale is
named with its reason. To fill that gap, run
`python -B dev/tools/test_graph.py run --files <paths>` and run the release
check again. A skipped case in a no-skip tier must match the release policy,
read from the case details saved with the file's result.
`python -B dev/tools/test_graph.py run --release-spot-check` reruns a seeded,
shuffled tenth of the green release files without writing anything.

If the project Python lives inside your working checkout, run the release check
from a clean linked worktree at the same commit. It shares the graph's saved
results and reuses them only if it resolves the same project Python: for a
program name in `python_interpreter`, record the working checkout's absolute
Python path as `interpreters.python` in the linked worktree, or set
`CAIRN_PYTHON` to that path for the release commands.

Without a `[tool.test_graph_roster]` table the graph uses the project's
configured tests. That table can define tiers, platform membership and release
skip rules, and an optional `release_python = "3.13"` names the required Python
major and minor version. When `python_interpreter` selects a project Python,
the graph checks that Python's version and uses it for pytest in release runs
and spot checks. Set `host_marker = "native"` in the Python entry to read
`@pytest.mark.native("nt")` or `@pytest.mark.native("posix")` from committed
Python tests; an optional `variants=(...)` names exact parameter IDs. A marked
case needs an applicable host whose roster runs its file.

Release pytest uses the configured `pythonpath` directories. Use
`release_env_drop = ["VARIABLE"]` in `[tool.test_graph]` to exclude more
inherited variables. A settled project setting from the worktree's environment
record can supply a value when that name survives the drop list and the
invocation does not set it.

Cairn applies its own independent release checks in addition to the graph verdict.
