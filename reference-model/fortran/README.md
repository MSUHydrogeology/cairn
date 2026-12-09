# Fortran groundwater reference model

<!-- promises: Describes the Fortran project, its build lines, demo outputs, scientific checks and timing workloads. -->

This project uses Fortran 2008 with gfortran (checked on 16.2) and the C case reader `case-reader/case_json.c`, shared
with the C and C++ copies, which refuses anything outside the closed case schema in `SPEC.md`; `case_json.f90` binds to it
with `bind(C)`. The solver, the CSV tables and the SVG plot are written here. Build and run the demo from
`reference-model/fortran`, using a writable scratch directory for output (in a run repository, replace `../case-reader`
with `case-reader` and `../cases` with `cases`).

```sh
out="$(mktemp -d)"
cc -std=c11 -O2 -ffp-contract=off -I../case-reader -c -o "$out/case_json_c.o" ../case-reader/case_json.c
(cd "$out" && gfortran -cpp -ffree-line-length-none -O2 -ffp-contract=off -J . -c \
  "$OLDPWD/../case-reader/case_json.f90" "$OLDPWD/src/groundwater.f90" "$OLDPWD/src/groundwater_output.f90" \
  "$OLDPWD/benchmarks/benchmark.f90" "$OLDPWD/app/main.f90" \
  && gfortran -o groundwater case_json_c.o case_json.o groundwater.o groundwater_output.o benchmark.o main.o -lm)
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
python -B dev/tools/test_graph.py run --files tests/test_public.f90 tests/test_steady.f90
python -B dev/tools/test_graph.py status
```

The graph compiles each test file itself, on a Mac, with the toolchain it measured, and links the gfortran runtime
statically. It refuses any compile input that is not a tracked source or header under the configured roots, the graph's
own harness, or the toolchain. Compiled tests run with your rights and can read any file and use the network.
