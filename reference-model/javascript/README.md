# JavaScript groundwater reference model

<!-- promises: Describes the dependency-free JavaScript project, demo outputs, scientific checks and timing workloads. -->

This project uses plain Node.js (ES modules, no packages) and was checked on Node 26. JSON reading and the
`node:test` runner are built in, and the solver, the CSV tables and the SVG plot are written here: no package gives
the solver, and a plotting library would add a dependency tree for about 50 lines of polyline. From the standalone
project root, run the demo with the commands below. Use a writable scratch directory for output.

```sh
out="$(mktemp -d)"
node src/cli.js run cases/demo.json "$out"
node src/cli.js plot cases/demo.json "$out/heads.svg"
```

The first command writes `heads.csv` and `budget.csv`; the second writes an SVG with the numerical profiles and the
exact finite-interval curves. Use another case file to exercise different aquifer and boundary properties. The exact
curves need uniform conductivity, no recharge or pumping, fixed heads and an initial head equal to the right
boundary value, and they appear from dimensionless time 0.025 on.

Run the native tests and the two benchmark workloads.

```sh
node --test tests/
node benchmarks/benchmark.js cases/benchmark.json --revision MODEL_REVISION --hardware "$(sysctl -n machdep.cpu.brand_string)"
```

The benchmark checks head, storage and water balance and prints the five solve times, their median, minimum and
maximum in seconds, with the Node version and the supplied revision and hardware.

In the [standalone run repository](../README.md#prepare-a-run-repository), the installed graph can record the
native tests. The public test is the configured canary for the first run. Set `CAIRN_NODE` to the installed `node`
if it is not `/opt/homebrew/bin/node`.

```sh
python -B dev/tools/test_graph.py run --files tests/public.test.js tests/steady.test.js
python -B dev/tools/test_graph.py status
```

The graph runs the tests in one `node --permission` process: reads are limited to the checkout and one temporary
folder, writes to that folder, and no network, child process or worker is allowed. Like pytest and MATLAB, the
plugin runs the branch's code with your rights; the flags stop honest mistakes and do not hold against malicious
code. When working in the Cairn source tree, run from `reference-model/javascript`; the tests find the shared cases
in either layout.
