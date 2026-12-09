# Julia groundwater reference model

<!-- promises: Describes the Julia project, its one package, demo outputs, scientific checks and timing workloads. -->

This project uses Julia 1.10 or later (checked on 1.13) and one package, JSON.jl, pinned by the committed
`Manifest.toml`; JSON reading is the one job a package does here. The solver, the CSV tables and the SVG plot are written
here: no package gives the solver, and a plotting package would add a large dependency tree for about 50 lines of
polyline. Install the package once into a depot folder you choose (this downloads about 110 MB with compile caches), then
run the demo from the standalone project root. Use a writable scratch directory for output.

```sh
export JULIA_DEPOT_PATH="$HOME/Modeling/cairn-reference-runs/julia-depot"
julia --project=. -e 'using Pkg; Pkg.Registry.add("General"); Pkg.instantiate()'
out="$(mktemp -d)"
julia --project=. src/main.jl run cases/demo.json "$out"
julia --project=. src/main.jl plot cases/demo.json "$out/heads.svg"
```

The first command writes `heads.csv` and `budget.csv`; the second writes an SVG with the numerical profiles and the
exact finite-interval curves. Use another case file to exercise different aquifer and boundary properties. The exact
curves need uniform conductivity, no recharge or pumping, fixed heads and an initial head equal to the right
boundary value, and they appear from dimensionless time 0.025 on.

Run the native tests (one file each) and the two benchmark workloads.

```sh
for f in test/test_*.jl; do julia --project=. "$f"; done
julia --project=. benchmarks/benchmark.jl cases/benchmark.json MODEL_REVISION "$(sysctl -n machdep.cpu.brand_string)"
```

The benchmark checks head, storage and water balance and prints the five solve times, their median, minimum and
maximum in seconds, with the Julia version and the supplied revision and hardware.

In the [standalone run repository](../README.md#prepare-a-run-repository), the installed graph can record the
native tests. The public test is the configured canary for the first run. Set `CAIRN_JULIA` to the installed
`julia` if it is not `/opt/homebrew/bin/julia`, and `CAIRN_JULIA_DEPOT` to the depot folder above.

```sh
python -B dev/tools/test_graph.py run --files test/test_public.jl test/test_steady.jl
python -B dev/tools/test_graph.py status
```

The graph starts Julia with no start-up file, offline, with a load path of the standard library and this folder only,
and a temporary depot ahead of yours so compile caches never reach it. Like pytest and MATLAB, the plugin runs the
branch's code with your rights; Julia has no read sandbox, so the run protects the packages it loads, not the host.
When working in the Cairn source tree, run from `reference-model/julia`; the tests find the shared cases in either
layout.
