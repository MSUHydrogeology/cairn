# R groundwater reference model

<!-- promises: Describes the R project, its two packages, demo outputs, scientific checks and timing workloads. -->

This project uses R 4.4 or later (checked on 4.4.3) and two packages, `jsonlite` for reading the case files and
`testthat` for the tests, both from R's own library. The solver, the CSV tables and the SVG plot are written here: no
package gives the solver, and a plotting package would add a large dependency tree for about 50 lines of polyline.
`packages.csv` lists every package the tests load (these two and what they pull in, with R's own base packages), each
with its version and the SHA-256 of its installed `Meta/package.rds`. Run the demo from the standalone project root.
Use a writable scratch directory for output.

```sh
out="$(mktemp -d)"
Rscript --vanilla R/groundwater_run.R run cases/demo.json "$out"
Rscript --vanilla R/groundwater_run.R plot cases/demo.json "$out/heads.svg"
```

The first command writes `heads.csv` and `budget.csv`; the second writes an SVG with the numerical profiles and the
exact finite-interval curves. Use another case file to exercise different aquifer and boundary properties. The exact
curves need uniform conductivity, no recharge or pumping, fixed heads and an initial head equal to the right
boundary value, and they appear from dimensionless time 0.025 on.

Run the native tests (the setup file loads the solver and the cases; the tests take them from there) and the two
benchmark workloads.

```sh
Rscript --vanilla -e 'library(testthat); source("setup_groundwater.R"); test_dir("tests", env = globalenv(), stop_on_failure = TRUE)'
Rscript --vanilla benchmarks/groundwater_benchmark.R cases/benchmark.json MODEL_REVISION "$(sysctl -n machdep.cpu.brand_string)"
```

The benchmark checks head, storage and water balance and prints the five solve times, their median, minimum and
maximum in seconds, with the R version and the supplied revision and hardware.

In the [standalone run repository](../README.md#prepare-a-run-repository), the installed graph can record the native
tests. The public test is the configured canary for the first run. Set `CAIRN_R` to the installed `Rscript` if it is not
`/usr/local/bin/Rscript`.

```sh
python -B dev/tools/test_graph.py run --files tests/test-public.R tests/test-steady.R
python -B dev/tools/test_graph.py status
```

The graph starts `Rscript --vanilla` with no profile, no user library and a temporary folder of its own, sources
`setup_groundwater.R` for each test file and runs the file with `testthat`; each `test_that` block is one case. It
refuses a test folder that holds a `helper*`, `setup*` or `teardown*` file, because `testthat` would run those for
every file and no header guards them. After the run it gives no pass unless the packages that loaded are exactly the
ones `packages.csv` lists, each from R's own library with the recorded checksum. That is a version and location check
of a system library that an administrator can change, not a signed pin. Like pytest and MATLAB, the plugin runs the
branch's code with your rights, and R has no read sandbox and no network block. The origin check covers only functions the setup file defines; a function a test file defines in its own environment is not walked. After you change an installed package,
the graph refuses to run until `packages.csv` matches again; `shasum -a 256 "$(Rscript --vanilla -e
'cat(normalizePath(.Library))')"/*/Meta/package.rds` prints the checksums to copy. When working in the Cairn source tree, run from
`reference-model/r`; the tests find the shared cases in either layout.
