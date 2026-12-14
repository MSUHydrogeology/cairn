# Groundwater reference projects

This folder is an internal Cairn test bed for one-dimensional confined
groundwater flow. It has ten native versions backed by one [specification](SPEC.md)
and one `cases/` directory. The [Python](python/README.md), [MATLAB](matlab/README.md),
[JavaScript](javascript/README.md), [Julia](julia/README.md), [R](r/README.md), [Rust](rust/README.md),
[C](c/README.md), [C++](cpp/README.md), [Fortran](fortran/README.md) and [Java](java/README.md) guides give their own solve,
plot, test and benchmark commands, run through one [CLI](#prepare-a-run-repository). C, C++ and Fortran share one case reader in `case-reader/` (a run repository carries
it too). The graph runs the JavaScript, Julia, R, Rust, C, C++, Fortran and Java tests on the Mac only; `CAIRN_NODE`,
`CAIRN_JULIA`, `CAIRN_JULIA_DEPOT`, `CAIRN_R`, `CAIRN_CARGO`, `CAIRN_RUSTC` and `CAIRN_CARGO_HOME` name the host's Node,
Julia, Julia package folder, Rscript, cargo, rustc and cargo crate folder (the CLI sets the Julia and cargo folders). `CAIRN_CC`, `CAIRN_CXX`, `CAIRN_FC`,
`CAIRN_JAVA`, `CAIRN_JAVAC`, `CAIRN_JUNIT` and `CAIRN_GSON` name the compilers, the JDK and the two Java jars; JUnit is a
host file, and the CLI sets `CAIRN_GSON` to the jar `build` fetched.

## Prepare a run repository

`reference_cli.py` builds, runs, plots, tests and benchmarks the copies; [`commands.json`](commands.json) holds each
copy's steps once, and the guides above show one line per action. Run it from the Cairn checkout on the Mac:

```bash
python -B reference-model/reference_cli.py c build
python -B reference-model/reference_cli.py julia run
python -B reference-model/reference_cli.py --all benchmark
```

The language is `python`, `matlab`, `javascript`, `julia`, `r`, `rust`, `c`, `cpp`, `fortran` or `java`; the action is
`build`, `run`, `plot`, `test` or `benchmark`. `--all` runs every language, goes on after a failure, reports each and
exits non-zero if any failed. `benchmark --profile` runs the benchmark under the language's built-in profiler (the
`profile` entry in `commands.json`) and saves the report in the output folder; C, C++, Fortran and Rust have none, and
their benchmark's phase times are the report.

- **Where it works.** Every action works only in `<modeling folder>/<language>`, one run repository per language. The
  modeling folder is `~/Modeling/Cairn/reference-runs`, or the existing folder `CAIRN_REFERENCE_RUNS` names. The graph
  keeps its history in each run repository's `.git`, so the CLI keeps that history: it exports a missing run
  repository from the committed inputs at the Cairn `HEAD` (the copy, `SPEC.md`, `cases/`, the shared `case-reader/` for
  C, C++ and Fortran, and the installed graph), and for an existing one it writes the committed inputs and commits them
  there, together with the graph files (`dev/tools/test_graph.py`, `_test_graph`, `_session`) of the same Cairn revision, so a
  `test` result comes from the graph it is attributed to. It refuses only a run repository with uncommitted changes,
  and it deletes nothing. Output goes to `out/`
  (`--out` names another folder inside the run repository); both are excluded from the repository. Make source and case
  edits in Cairn and commit them there; the CLI never runs uncommitted inputs.
- **Build.** `build` is the one engine in [`build_engine.py`](build_engine.py) reading each copy's `build.json` (`inputs`,
  `fetch`, `setup`, `compile`, `link`, `provides`, `verify`): it fetches pinned files into `<modeling folder>/packages/<language>`, runs
  the setup (Python's venv, Julia's depot, Rust's crates, R's packages) when its stamp differs from the hash of the spec
  and its lock files, and compiles C, C++, Fortran and Java. A language with an empty spec has nothing to build. `verify` names one check run after the setup (R's `host-package-versions`: each host package is installed at its listed version, or no stamp is written); the engine reads `packages.csv` through `languages/launch.py`, so it no longer imports a language runner (the CLI still imports the graph). Every other
  action builds first (its compile once per output folder) and stops with the build's error. The stamp shows that setup
  finished, not that the store is untouched: tested code runs with your rights and can write the store.
- **Test.** `test` runs every test file of the copy through the installed graph (`dev/tools/test_graph.py run
  --files`), so each language's tests use the graph's own compile and host settings. For R, the CLI copies the
  pinned host packages to a private temporary library outside home and records its path in the run repository's
  `[tool.test_graph.plugins.r]` table. A copy's `build.json` `link` list (C, C++ and Fortran name Apple's Accelerate
  framework for LAPACK) is used at the program's link as `{link}` and written into the run repository's plugin table,
  so the graph links the tests with it. The CLI passes
  `--maintainer-approved N` and `--new-environment` only when you type them, and refuses both with `--all`.
- **Benchmark label.** The report carries the short Cairn `HEAD` and this Mac's CPU name. There is no `-dirty` label:
  while the copy, `cases/`, `case-reader/` or `SPEC.md` has uncommitted changes in the Cairn tree, every action refuses
  and names the files, so a run is always of committed inputs. `--revision` and `--hardware` replace them; `--revision` is required outside the Cairn tree.
- **Downloads.** `build` is the only action that touches the network: `fetch` entries are held by SHA-256 over HTTPS
  only, and setup steps (pip, `Pkg.instantiate`, `cargo fetch`, R's offline install) by their lock files or hashes. Every
  build store is `<modeling folder>/packages/<language>`, beside the run repositories.
- **Safety.** A step's first word is the host's program, found through the graph's own host settings; its arguments and
  the branch's code run with your rights, as with pytest, so review `commands.json` as code. The CLI reads only the
  `commands.json` beside it.

Run repositories made by hand before the CLI are updated in place the first time the CLI works in them. The graph's
standalone workflow supports `select`, `run --files` and `status`; roster, coupling and the release check use
Cairn's main project setup.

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
Julia and `CAIRN_CARGO_HOME` for Rust to the folders `build` filled). If R's own library lacks the pinned packages,
pass `--r-library <modeling folder>/packages/r` using the folder `r build` filled. It builds independent temporary repositories from the direct translations and checks
that a tracked case edit invalidates only its guarding test file; for every language it also breaks
the solver two ways (halved cell width, reversed recharge sign) and requires the affected tests to fail.
