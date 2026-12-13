# JavaScript groundwater reference model

<!-- promises: Describes the dependency-free JavaScript project, demo outputs, scientific checks and timing workloads. -->

This project uses plain Node.js (ES modules, no packages) and was checked on Node 26. JSON reading and the
`node:test` runner are built in, and the solver, the CSV tables and the SVG plot are written here: no package gives
the solver, and a plotting library would add a dependency tree for about 50 lines of polyline. Run the demo with the commands below.

Run each action from the Cairn checkout with the [shared CLI](../README.md#prepare-a-run-repository): `reference-model/commands.json` holds the steps, and the CLI works in this copy's run repository below the modeling folder, writing output to `<run repository>/out`.

```sh
python -B reference-model/reference_cli.py javascript run
python -B reference-model/reference_cli.py javascript plot
```

The first command writes `heads.csv` and `budget.csv`; the second writes an SVG with the numerical profiles and the
exact finite-interval curves. Use another case file to exercise different aquifer and boundary properties. The exact
curves need uniform conductivity, no recharge or pumping, fixed heads and an initial head equal to the right
boundary value, and they appear from dimensionless time 0.025 on.

Run the native tests and the two benchmark workloads.

```sh
python -B reference-model/reference_cli.py javascript test
python -B reference-model/reference_cli.py javascript benchmark
```

The benchmark checks head, storage and water balance and prints the five solve times, their median, minimum and
maximum in seconds and the median time of each solver phase (setup, the time steps and the balance checks), with the Node version, the Cairn revision (the short `HEAD`) and the Mac's CPU name; `--revision` and `--hardware` replace the last two.
`benchmark --profile` runs it under `node --cpu-prof` and saves the profile in `profile-javascript/` in the output folder.

The `test` action runs every test file of this copy through the installed graph in the run repository, which records the results; the public test is the configured canary for the first run. When the graph asks for `--maintainer-approved N` (the number of files it names), pass it to the CLI; the CLI never adds it. Read the recorded states there with `python -B dev/tools/test_graph.py status`. Set `CAIRN_NODE` to the installed `node` if it is not `/opt/homebrew/bin/node`.

The graph runs the tests in one `node --permission` process: reads are limited to the checkout and one temporary
folder, writes to that folder, and no network, child process or worker is allowed. Like pytest and MATLAB, the
plugin runs the branch's code with your rights; the flags stop honest mistakes and do not hold against malicious
code. The tests find the shared cases in either layout.
