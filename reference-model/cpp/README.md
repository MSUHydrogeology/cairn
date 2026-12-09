# C++ groundwater reference model

<!-- promises: Describes the C++ project, its build lines, demo outputs, scientific checks and timing workloads. -->

This project uses C++17 (checked with Apple clang 21) and the C++ standard library. The one case reader, `case-reader/case_json.c`,
is shared with the C and Fortran copies (C++ reads it as `extern "C"`); it refuses anything outside the closed case schema in `SPEC.md`. The solver,
the CSV tables and the SVG plot are written here. Build and run the demo from `reference-model/c`, using a writable
scratch directory for output (in a run repository, replace `../case-reader` with `case-reader` and `../cases` with `cases`).

```sh
out="$(mktemp -d)"
cc -std=c11 -O2 -ffp-contract=off -I../case-reader -c -o "$out/case_json.o" ../case-reader/case_json.c
c++ -std=c++17 -O2 -ffp-contract=off -Isrc -I../case-reader -Ibenchmarks -o "$out/groundwater" \
  app/main.cpp src/groundwater.cpp benchmarks/benchmark.cpp "$out/case_json.o" -lm
"$out/groundwater" run ../cases/demo.json "$out"
"$out/groundwater" plot ../cases/demo.json "$out/heads.svg"
"$out/groundwater" benchmark ../cases/benchmark.json MODEL_REVISION "$(sysctl -n machdep.cpu.brand_string)"
```

The first command writes `heads.csv` and `budget.csv`; the second writes an SVG with the numerical profiles and the
exact finite-interval curves. The benchmark checks head, storage and water balance and prints the five solve times, their
median, minimum and maximum in seconds, with the supplied revision and hardware.

In the [standalone run repository](../README.md#prepare-a-run-repository), the installed graph can record the native
tests. The public test is the configured canary for the first run.

```sh
python -B dev/tools/test_graph.py run --files tests/test_public.cpp tests/test_steady.cpp
python -B dev/tools/test_graph.py status
```

The graph compiles each test file itself, on a Mac, with the toolchain it measured. It refuses any compile input that is
not a tracked source or header under the configured roots, the graph's own harness, or the toolchain. Compiled tests run
with your rights and can read any file and use the network.
