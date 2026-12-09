# Python groundwater reference project

The solver, CSV writer and SVG plot use the Python 3.11+ standard library.
Run these commands from this project's standalone repository root, where
`SPEC.md` and `cases/` sit beside `src/`. In Cairn's source tree use
`../cases/` in the commands below.

```sh
out=$(mktemp -d)
PYTHONPATH=src python -B -m groundwater run cases/demo.json "$out"
PYTHONPATH=src python -B -m groundwater plot cases/demo.json "$out/heads.svg"
```

The run writes `heads.csv` and `budget.csv` to that directory. The plot uses
solid lines for simulated heads and dashed lines for the exact transient at
the matching times. Use `groundwater.solve(case)` with a dictionary loaded
from a case JSON file to run in memory. Its result contains cell centers
`x_m`, a `heads` mapping keyed by output step, and `budget` rate tuples in
CSV column order after the step and time columns.

With pytest available, run the native tests (public, steady, transient, benchmark and validation files) and
both benchmark workloads.

```sh
python -B -m pytest -p no:cacheprovider
```

Use the exported graph tools to record results against the committed source
and case data. Include the import canary in the first run.

```sh
python -B dev/tools/test_graph.py select
python -B dev/tools/test_graph.py run --files tests/canary/test_import.py tests/test_public.py tests/test_steady.py
python -B dev/tools/test_graph.py status
```

Run both warm workloads with the same interpreter for timing comparisons.
Record the CPU or machine model and the source revision used for each run.

```sh
PYTHONPATH=src python -B benchmarks/benchmark.py cases/benchmark.json \
  --revision "$(git rev-parse HEAD)" --hardware "CPU or machine model" > "$out/benchmark.json"
```
