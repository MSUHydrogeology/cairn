# MATLAB groundwater reference model

<!-- promises: Describes the base MATLAB project, demo outputs, scientific checks and timing workloads. -->

This project uses base MATLAB and was checked on MATLAB R2026a Update 2. Run each action from the Cairn checkout with the [shared CLI](../README.md#prepare-a-run-repository): `reference-model/commands.json` holds the steps, and the CLI works in this copy's run repository below the modeling folder, writing output to `<run repository>/out`.

```sh
python -B reference-model/reference_cli.py matlab run
python -B reference-model/reference_cli.py matlab plot
```

The solve writes `heads.csv` and `budget.csv`. `groundwater_solve` returns the heads and the budget as numeric arrays, whose column names `groundwater_columns` gives; `groundwater_run` writes them with `fprintf` and `%.17g`, because `writetable` keeps only 15 significant digits. The plot command writes a PNG with numerical profiles and the exact finite-interval curves. With a returned figure handle, MATLAB callers can also inspect the lines and their data. Use another case JSON file with `groundwater_run` to exercise different aquifer and boundary properties. The exact plot requires uniform conductivity, no recharge or pumping, fixed heads and an initial head equal to the right boundary value. At dimensionless times below 0.025 the figure shows only the numerical profile because the 16-term reference is checked for the demo times and later.

Run the native tests and the two benchmark workloads.

```sh
python -B reference-model/reference_cli.py matlab test
python -B reference-model/reference_cli.py matlab benchmark
```

The benchmark checks head, storage and water balance on every run and prints the [JSON report](../SPEC.md#benchmarks): the five individual solve times, their median, minimum and maximum in seconds and the median time of each solver phase (setup, the time steps and the balance checks), with the MATLAB runtime, the operating system, the Cairn revision (the short `HEAD`) and the Mac's CPU name; `--revision` and `--hardware` replace the last two. `benchmark --profile` runs it under MATLAB's `profile` and saves the HTML report in `profile-matlab/` in the output folder.

The `test` action runs every test file of this copy through the installed graph in the run repository, which records the results; the public test is the configured canary for the first run. When the graph asks for `--maintainer-approved N` (the number of files it names), pass it to the CLI; the CLI never adds it. Read the recorded states there with `python -B dev/tools/test_graph.py status`. The tests locate the shared cases in either layout.
