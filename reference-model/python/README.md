# Python groundwater reference project

The CSV writer and SVG plot use the Python 3.11+ standard library. The solver uses NumPy and SciPy's LAPACK tridiagonal routines (`dpttrf` factors once, `dpttrs` solves each step), pinned by hash in `requirements.txt`. `build` makes the venv in `<modeling folder>/packages/python`, outside the repository, from `build.json`; `{python}` is that venv's interpreter for every action and language. Run each action from the Cairn checkout with the [shared CLI](../README.md#prepare-a-run-repository): `reference-model/commands.json` holds the steps, and the CLI works in this copy's run repository below the modeling folder, writing output to `<run repository>/out`.

```sh
python -B reference-model/reference_cli.py python run
python -B reference-model/reference_cli.py python plot
```

The run writes `heads.csv` and `budget.csv` to the output folder. The plot uses solid lines for simulated heads and dashed lines for the exact transient at the matching times. Use `groundwater.solve(case)` with a dictionary loaded from a case JSON file to run in memory. Its result contains cell centers `x_m`, the output `steps`, a 2-D `heads` array with one row per output step (`result.head(step)` picks one), a `budget` array with one row per step in CSV column order after the step and time columns, and `phase_seconds`.

Run the native tests (the import canary and the public, steady, transient, benchmark and validation files) through the exported graph tools, which record results against the committed source and case data.

```sh
python -B reference-model/reference_cli.py python test
```

The `test` action runs every test file of this copy through the installed graph in the run repository, which records the results; the public test is the configured canary for the first run. When the graph asks for `--maintainer-approved N` (the number of files it names), pass it to the CLI; the CLI never adds it. Read the recorded states there with `python -B dev/tools/test_graph.py status`.

Run both warm workloads with the same interpreter for timing comparisons. The benchmark reports the median time of each solver phase (setup, the time steps and the balance checks) beside each median, and labels its report with the short Cairn `HEAD` and this Mac's CPU name; `--revision` and `--hardware` replace them. `benchmark --profile` runs it under `cProfile` and saves `profile-python.pstats` and a text summary, `profile-python.txt`, in the output folder.

```sh
python -B reference-model/reference_cli.py python benchmark
```
