# Groundwater reference projects

This folder is an internal Cairn test bed for one-dimensional confined
groundwater flow. It has ten native versions backed by one [specification](SPEC.md)
and one `cases/` directory. The [Python](python/README.md), [MATLAB](matlab/README.md),
[JavaScript](javascript/README.md), [Julia](julia/README.md), [R](r/README.md), [Rust](rust/README.md),
[C](c/README.md), [C++](cpp/README.md), [Fortran](fortran/README.md) and [Java](java/README.md) guides give their own solve,
plot, test and benchmark commands, run through one [CLI](#prepare-a-run-repository). C, C++ and Fortran share one case reader in `case-reader/` (a run repository carries
it too). The graph runs the JavaScript, Julia, R, Rust, C, C++, Fortran and Java tests on the Mac only; `CAIRN_NODE`,
`CAIRN_JULIA`, `CAIRN_JULIA_DEPOT`, `CAIRN_R`, `CAIRN_CARGO`, `CAIRN_RUSTC` and `CAIRN_CARGO_HOME` name the host's Node,
Julia, Julia package folder, Rscript, cargo, rustc and cargo crate folder. `CAIRN_CC`, `CAIRN_CXX`, `CAIRN_FC`,
`CAIRN_JAVA`, `CAIRN_JAVAC`, `CAIRN_JUNIT` and `CAIRN_GSON` name the compilers, the JDK and the two Java jars; the jars
are host files, not repository files.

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
exits non-zero if any failed.

- **Where it works.** Every action works only in `<modeling folder>/<language>`, one run repository per language. The
  modeling folder is `~/Modeling/cairn-reference-runs`, or the existing folder `CAIRN_REFERENCE_RUNS` names. The graph
  keeps its history in each run repository's `.git`, so the CLI keeps that history: it exports a missing run
  repository from the committed inputs at the Cairn `HEAD` (the copy, `SPEC.md`, `cases/`, the shared `case-reader/` for
  C, C++ and Fortran, and the installed graph), and for an existing one it writes the committed inputs and commits them
  there, together with the graph files (`dev/tools/test_graph.py`, `_graph`, `_session`) of the same Cairn revision, so a
  `test` result comes from the graph it is attributed to. It refuses only a run repository with uncommitted changes,
  and it deletes nothing. Output goes to `out/`
  (`--out` names another folder inside the run repository); both are excluded from the repository. Make source and case
  edits in Cairn and commit them there; the CLI never runs uncommitted inputs.
- **Build.** Only C, C++, Fortran and Java have a build step; `build` runs it alone and says there is nothing to build
  for the others. Every action except `test` builds first, once per output folder, and stops with the build's error.
- **Test.** `test` runs every test file of the copy through the installed graph (`dev/tools/test_graph.py run
  --files`), so each language's tests use the graph's own compile and host settings. The CLI passes
  `--maintainer-approved N` only when you type it.
- **Benchmark label.** The report carries the short Cairn `HEAD` and this Mac's CPU name. There is no `-dirty` label:
  while the copy, `cases/`, `case-reader/` or `SPEC.md` has uncommitted changes in the Cairn tree, every action refuses
  and names the files, so a run is always of committed inputs. `--revision` and `--hardware` replace them; `--revision` is required outside the Cairn tree.
- **No downloads.** Setup that downloads (Julia's packages, Rust's crates, the two Java jars) stays in each guide as
  one-time setup. Julia's depot is `packages/julia` and Rust's crate folder is `packages/rust`, both in the modeling
  folder beside the run repositories, because the graph refuses a package folder inside the repository it runs in.
- **Safety.** A step's first word is the host's program, found through the graph's own host settings; its arguments and
  the branch's code run with your rights, as with pytest, so review `commands.json` as code. The CLI reads only the
  `commands.json` beside it.

Run repositories made by hand before the CLI are updated in place the first time the CLI works in them. The graph's
standalone workflow supports `select`, `run --files` and `status`; roster, coupling and release certification use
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
Julia and `CAIRN_CARGO_HOME` for Rust). It builds independent temporary repositories from the direct translations and checks
that a tracked case edit invalidates only its guarding test file; for every language it also breaks
the solver two ways (halved cell width, reversed recharge sign) and requires the affected tests to fail.
