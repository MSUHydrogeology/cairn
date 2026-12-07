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
boundary value.

Run the native tests and the two benchmark workloads.

```sh
matlab -batch "setup_groundwater; run_groundwater_tests;"
matlab -batch "setup_groundwater; groundwater_benchmark('cases/benchmark.json');"
```

The test command requires each expected test to finish and pass. The
benchmark checks head, storage and water balance and prints the five
individual solve times and their median, minimum and maximum in seconds.
Record the source revision, operating system and hardware with the report.
The MATLAB graph run awaits native adapter support.

When working in the Cairn source tree, run from `reference-model/matlab`
and use `../cases/demo.json` and `../cases/benchmark.json` in the public
commands. The tests locate the shared cases in either layout.
