# Julia groundwater reference model

<!-- promises: Describes the Julia project, its one package, demo outputs, scientific checks and timing workloads. -->

This project uses Julia 1.10 or later (checked on 1.13) and one package, JSON.jl, pinned by the committed
`Manifest.toml`; JSON reading is the one job a package does here. The solver, the CSV tables and the SVG plot are written
here: no package gives the solver, and a plotting package would add a large dependency tree for about 50 lines of
polyline. Install the package once into the depot folder `julia-depot` beside the run repositories (this downloads about 110 MB with compile caches). No action downloads anything, so this is the one setup step; the first action exports the run repository and then stops because the depot folder is missing.

```sh
export JULIA_DEPOT_PATH="$HOME/Modeling/cairn-reference-runs/julia-depot"
mkdir -p "$JULIA_DEPOT_PATH"
cd "$HOME/Modeling/cairn-reference-runs/julia"
julia --project=. -e 'using Pkg; Pkg.Registry.add("General"); Pkg.instantiate()'
```

Run each action from the Cairn checkout with the [shared CLI](../README.md#prepare-a-run-repository): `reference-model/commands.json` holds the steps, and the CLI works in this copy's run repository below the modeling folder, writing output to `<run repository>/out`.

```sh
python -B reference-model/reference_cli.py julia run
python -B reference-model/reference_cli.py julia plot
```

The first command writes `heads.csv` and `budget.csv`; the second writes an SVG with the numerical profiles and the
exact finite-interval curves. Use another case file to exercise different aquifer and boundary properties. The exact
curves need uniform conductivity, no recharge or pumping, fixed heads and an initial head equal to the right
boundary value, and they appear from dimensionless time 0.025 on.

Run the native tests and the two benchmark workloads.

```sh
python -B reference-model/reference_cli.py julia test
python -B reference-model/reference_cli.py julia benchmark
```

The benchmark checks head, storage and water balance and prints the five solve times, their median, minimum and
maximum in seconds, with the Julia version, the Cairn revision (the short `HEAD`, `-dirty` when the copy or its inputs have uncommitted changes) and the Mac's CPU name; `--revision` and `--hardware` replace the last two.

The `test` action runs every test file of this copy through the installed graph in the run repository, which records the results; the public test is the configured canary for the first run. When the graph asks for `--maintainer-approved N` (the number of files it names), pass it to the CLI; the CLI never adds it. Read the recorded states there with `python -B dev/tools/test_graph.py status`. Set `CAIRN_JULIA` to the installed `julia` if it is not `/opt/homebrew/bin/julia`; the CLI sets `CAIRN_JULIA_DEPOT` to the depot folder above.

The graph starts Julia with no start-up file, offline, with a load path of the standard library and this folder only,
and a temporary depot ahead of yours so compile caches never reach it. Like pytest and MATLAB, the plugin runs the
branch's code with your rights; Julia has no read sandbox, so the run protects the packages it loads, not the host.
The tests find the shared cases in either layout.
