# Fortran groundwater reference model

<!-- promises: Describes the Fortran project, its build lines, demo outputs, scientific checks and timing workloads. -->

This project uses Fortran 2008 with gfortran (checked on 16.2), LAPACK and the C case reader `case-reader/case_json.c`, shared
with the C and C++ copies, which refuses anything outside the closed case schema in `SPEC.md`; `case_json.f90` binds to it
with `bind(C)`. The CSV tables and the SVG plot are written here. The solver factors its tridiagonal matrix once with LAPACK `dpttrf` and solves each step with `dpttrs`, from
Apple's Accelerate framework; `build.json` names it under `link`, and the CLI passes that list to the graph, which links
the tests with it. Run each action from the Cairn checkout with the [shared CLI](../README.md#prepare-a-run-repository): `reference-model/commands.json` and `build.json` hold the steps, and the CLI works in this copy's run repository below the modeling folder, writing output to `<run repository>/out`. `run`, `plot` and `benchmark` build the program first, once per output folder; `build` runs the build alone.

```sh
python -B reference-model/reference_cli.py fortran build
python -B reference-model/reference_cli.py fortran run
python -B reference-model/reference_cli.py fortran plot
python -B reference-model/reference_cli.py fortran benchmark
```

The first command writes `heads.csv` and `budget.csv`; the second writes an SVG with the numerical profiles and the
exact finite-interval curves. The benchmark checks head, storage and water balance on every run and prints the [JSON report](../SPEC.md#benchmarks): the five solve times, their
median, minimum and maximum in seconds and the median time of each solver phase (setup, the time steps and the balance checks), with the compiler, the operating system, the Cairn revision (the short `HEAD`) and the Mac's CPU name; `--revision` and `--hardware` replace the last two.
`benchmark --profile` runs the same benchmark: these copies have no built-in profiler, so the phase times are the report.

The `test` action runs every test file of this copy through the installed graph in the run repository, which records the results; the public test is the configured canary for the first run. When the graph asks for `--maintainer-approved N` (the number of files it names), pass it to the CLI; the CLI never adds it. Read the recorded states there with `python -B dev/tools/test_graph.py status`.

The graph compiles each test file itself, on a Mac, with the toolchain it measured, and links the gfortran runtime
statically. It refuses any compile input that is not a tracked source or header under the configured roots, the graph's
own harness, or the toolchain. Compiled tests run with your rights and can read any file and use the network.
