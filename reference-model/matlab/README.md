# MATLAB groundwater reference model

<!-- promises: Describes the base MATLAB project, demo outputs, scientific checks and timing workloads. -->

This project uses base MATLAB and was checked on MATLAB R2026a Update 2.
From the standalone MATLAB project root, set up the native paths and run the
demo with the commands below. Use a writable scratch directory for output.

```sh
out="$(mktemp -d)"
export GROUNDWATER_OUT="$out"
matlab -batch "setup_groundwater; groundwater_run('cases/demo.json', getenv('GROUNDWATER_OUT')); groundwater_plot('cases/demo.json', fullfile(getenv('GROUNDWATER_OUT'), 'heads.png'))"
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
matlab -batch "setup_groundwater; run_groundwater_tests;"
export GROUNDWATER_SOURCE_REVISION=MODEL_REVISION
export GROUNDWATER_HARDWARE="$(sysctl -n machdep.cpu.brand_string)"
export GROUNDWATER_OS="$(sw_vers -productName) $(sw_vers -productVersion)"
matlab -batch "setup_groundwater; groundwater_benchmark('cases/benchmark.json');"
```

The test command requires each expected test to finish and pass. The
benchmark checks head, storage and water balance and prints the five
individual solve times and their median, minimum and maximum in seconds.
For a Mac benchmark report, replace `MODEL_REVISION` with the pinned
Cairn model revision. The benchmark prints that revision, the supplied host
details and the MATLAB runtime alongside the timings.

In the [standalone run repository](../README.md#prepare-a-run-repository),
the installed graph can record the native tests. The public test is the
configured MATLAB canary for the first run.

```sh
python -B dev/tools/test_graph_run.py run --files tests/testPublic.m tests/testSteady.m
python -B dev/tools/test_graph_run.py status
```

When working in the Cairn source tree, run from `reference-model/matlab`
and use `../cases/demo.json` and `../cases/benchmark.json` in the public
commands. The tests locate the shared cases in either layout.
