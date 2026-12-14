# R groundwater reference model

<!-- promises: Describes the R project, its three packages, demo outputs, scientific checks and timing workloads. -->

This project uses R 4.4 or later (checked on 4.4.3) and three packages, `jsonlite` for reading the case files, `testthat` for the tests and `Matrix` (which ships with R) for the sparse system. `build` installs the packages that do not ship with R from their pinned CRAN source tarballs into `<modeling folder>/packages/r`. For `test`, the CLI copies those packages to a private temporary library outside home and names it in the generated project's graph table. R's own packages load from R's own library. The solver, the CSV tables and the SVG plot are written here: no package gives the solver, and a plotting package would add a large dependency tree for about 50 lines of polyline. `packages.csv` lists every package the tests load (these three and what they pull in, with R's own base packages), each with its version, the place it loads from (`library` or `host`) and a SHA-256: the installed `Meta/package.rds` for R's own packages, the CRAN source tarball for a host package. Run each action from the Cairn checkout with the [shared CLI](../README.md#prepare-a-run-repository): `reference-model/commands.json` holds the steps, and the CLI works in this copy's run repository below the modeling folder, writing output to `<run repository>/out`.

```sh
python -B reference-model/reference_cli.py r run
python -B reference-model/reference_cli.py r plot
```

The first command writes `heads.csv` and `budget.csv`; the second writes an SVG with the numerical profiles and the exact finite-interval curves. Use another case file to exercise different aquifer and boundary properties. The exact curves need uniform conductivity, no recharge or pumping, fixed heads and an initial head equal to the right boundary value, and they appear from dimensionless time 0.025 on.

Run the native tests and the two benchmark workloads.

```sh
python -B reference-model/reference_cli.py r test
python -B reference-model/reference_cli.py r benchmark
```

The benchmark checks head, storage and water balance and prints the five solve times, their median, minimum and maximum in seconds and the median time of each solver phase (setup, the time steps and the balance checks), with the R version, the Cairn revision (the short `HEAD`) and the Mac's CPU name; `--revision` and `--hardware` replace the last two. `benchmark --profile` runs it under `Rprof` and saves `profile-r.out` and its summary, `profile-r.out.txt`, in the output folder.

The `test` action runs every test file of this copy through the installed graph in the run repository, which records the results; the public test is the configured canary for the first run. When the graph asks for `--maintainer-approved N` (the number of files it names), pass it to the CLI; the CLI never adds it. Read the recorded states there with `python -B dev/tools/test_graph.py status`. Set `CAIRN_R` to the installed `Rscript` if it is not `/usr/local/bin/Rscript`.

The graph starts `Rscript --vanilla` with the library the project names and a temporary folder of its own, sources `setup_groundwater.R` for each test file and runs the file with `testthat`; each `test_that` block is one case. It gives no pass after the run unless the packages that loaded are exactly the ones `packages.csv` lists, each from the place `packages.csv` names, with the recorded checksum for R's own packages and the recorded version for a host package. That is a version and location check of folders that an administrator (R's own library) or you and any program you run (the host folder) can change, not a signed pin. Like pytest and MATLAB, the plugin runs the branch's code with your rights, and R has no read sandbox and no network block. The origin check covers only functions the setup file defines; a function a test file defines in its own environment is not walked. After you change an installed package, the graph refuses to run until `packages.csv` matches again; `shasum -a 256 "$(Rscript --vanilla -e 'cat(normalizePath(.Library))')"/*/Meta/package.rds` prints the checksums to copy. The tests find the shared cases in either layout.
