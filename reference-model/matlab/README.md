# MATLAB groundwater reference model

<!-- promises: Describes the base MATLAB project, demo outputs, scientific checks and timing workloads. -->

This project uses base MATLAB and was checked on MATLAB R2026a Update 2.
Run each action from the Cairn checkout with the [shared CLI](../README.md#prepare-a-run-repository): `reference-model/commands.json` holds the steps, and the CLI works in this copy's run repository below the modeling folder, writing output to `<run repository>/out`.

```sh
python -B reference-model/reference_cli.py matlab run
python -B reference-model/reference_cli.py matlab plot
```

The solve writes `heads.csv` and `budget.csv`. The plot command writes a PNG
with numerical profiles and the exact finite-interval curves. With a returned
figure handle, MATLAB callers can also inspect the lines and their data. Use
another case JSON file with `groundwater_run` to exercise different aquifer
and boundary properties. The exact plot requires uniform conductivity, no
recharge or pumping, fixed heads and an initial head equal to the right
boundary value. At dimensionless times below 0.025 the figure shows only
the numerical profile because the 16-term reference is checked for the
demo times and later.

Run the native tests and the two benchmark workloads.

```sh
python -B reference-model/reference_cli.py matlab test
python -B reference-model/reference_cli.py matlab benchmark
```

The benchmark checks head, storage and water balance and prints the five individual solve times and their median, minimum and maximum in seconds. It prints the Cairn revision (the short `HEAD`, with `-dirty` when the copy or its inputs have uncommitted changes), the Mac's CPU name and operating system, and the MATLAB runtime alongside the timings; `--revision` and `--hardware` replace the first two.

The `test` action runs every test file of this copy through the installed graph in the run repository, which records the results; the public test is the configured canary for the first run. When the graph asks for `--maintainer-approved N` (the number of files it names), pass it to the CLI; the CLI never adds it. Read the recorded states there with `python -B dev/tools/test_graph.py status`. The tests locate the shared cases in either layout.
