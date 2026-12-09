# Groundwater reference projects

This folder is an internal Cairn test bed for one-dimensional confined
groundwater flow. It has ten native versions backed by one [specification](SPEC.md)
and one `cases/` directory. The [Python](python/README.md), [MATLAB](matlab/README.md),
[JavaScript](javascript/README.md), [Julia](julia/README.md), [R](r/README.md), [Rust](rust/README.md),
[C](c/README.md), [C++](cpp/README.md), [Fortran](fortran/README.md) and [Java](java/README.md) guides give their own solve,
plot, test and benchmark commands. C, C++ and Fortran share one case reader in `case-reader/` (a run repository carries
it too). The graph runs the JavaScript, Julia, R, Rust, C, C++, Fortran and Java tests on the Mac only; `CAIRN_NODE`,
`CAIRN_JULIA`, `CAIRN_JULIA_DEPOT`, `CAIRN_R`, `CAIRN_CARGO`, `CAIRN_RUSTC` and `CAIRN_CARGO_HOME` name the host's Node,
Julia, Julia package folder, Rscript, cargo, rustc and cargo crate folder. `CAIRN_CC`, `CAIRN_CXX`, `CAIRN_FC`,
`CAIRN_JAVA`, `CAIRN_JAVAC`, `CAIRN_JUNIT` and `CAIRN_GSON` name the compilers, the JDK and the two Java jars; the jars
are host files, not repository files.

## Prepare a run repository

Make source and case edits in Cairn. Use one run repository per language
under `~/Modeling/cairn-reference-runs/`. The graph uses the repository that
holds its local scripts and stores results in that repository's Git
directory. Bash or Zsh can create an initial copy from committed inputs.
Use the Cairn checkout that holds the model and fill in the two Git
revisions. Use one language name per invocation: `python`, `matlab`, `javascript`, `julia`, `r`, `rust`, `c`, `cpp`, `fortran` or `java`.

```bash
(
  set -euo pipefail
  cairn=/path/to/Cairn
  model_revision=MODEL_REVISION
  graph_revision=GRAPH_REVISION
  language=python
  runs="$HOME/Modeling/cairn-reference-runs"
  project="$runs/$language"

  mkdir -p "$runs"
  mkdir "$project"
  git init "$project"
  git -C "$cairn" archive "$model_revision" "reference-model/$language" |
    tar -xf - --strip-components 2 -C "$project"
  git -C "$cairn" archive "$model_revision" reference-model/SPEC.md reference-model/cases |
    tar -xf - --strip-components 1 -C "$project"
  case "$language" in c|cpp|fortran)
    git -C "$cairn" archive "$model_revision" reference-model/case-reader |
      tar -xf - --strip-components 1 -C "$project" ;;
  esac
  git -C "$cairn" archive "$graph_revision" \
    dev/tools/test_graph.py dev/tools/_graph dev/tools/_session \
    dev/tools/test_coupling.py dev/tools/repo_root.py |
    tar -xf - -C "$project"
  printf '# Reference run repository for %s\n' "$language" > "$project/AGENTS.md"
  for path in AGENTS.md README.md SPEC.md cases case-reader src tests test benchmarks dev/tools pyproject.toml \
    setup_groundwater.m setup_groundwater.js setup_groundwater.jl setup_groundwater.c setup_groundwater.cpp \
    setup_groundwater.f90 SetupGroundwater.java package.json Project.toml Manifest.toml; do
    if test -e "$project/$path"; then
      git -C "$project" add -- "$path"
    fi
  done
  git -C "$project" commit -m "Reference model $model_revision with graph tools $graph_revision"
)
```

The tool list follows the graph module's installed scripts and its
repository-root helper. Check the installer file map when changing the graph
pin. The standalone workflow supports `select`, `run --files` and `status`.
Roster, coupling and release certification use Cairn's main project setup.
The initial-copy command stops at an existing project directory. To
refresh a run repository, first check its Git status. Extract the new
committed snapshot to a fresh temporary directory and review updates to the
imported paths before committing them. Preserve the run repository's Git
directory and keep generated tables, plots and timing reports outside the
tracked source and case paths.

## Compare the two runs

Run the native tests first. Run the same case in both versions, then compare
the two head tables at matching cell centers and times. Compare every water
budget component at matching steps using the agreement limits in the
specification. The independent scientific cases check the model's answers.
The cross-language comparison helps locate translation differences.

Record the source and tool revisions, runtime versions, commands and native
case counts with a verification run. Record each benchmark against its own
runtime's measurements. Both exports use the installed graph from their own
repository. On a licensed Mac, run the reusable check from the Cairn checkout
with `python -B tests/verify_reference_graph.py python matlab javascript julia r rust c cpp fortran java` (set `CAIRN_JULIA_DEPOT` for
Julia and `CAIRN_CARGO_HOME` for Rust). It builds independent temporary repositories from the direct translations and checks
that a tracked case edit invalidates only its guarding test file; for every language but Python and MATLAB it also breaks
the solver two ways (halved cell width, reversed recharge sign) and requires the affected tests to fail.
