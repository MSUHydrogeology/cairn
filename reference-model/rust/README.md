# Rust groundwater reference model

<!-- promises: Describes the Rust project, its one dependency tree, demo outputs, scientific checks and timing workloads. -->

This project uses Rust (checked on 1.100.1) and two direct dependencies, `serde` with its `derive` feature and
`serde_json`, to read a case file into a typed `Case`; a missing field or a wrong type is refused. The solver, the CSV
tables and the SVG plot are written here. `Cargo.lock` pins the crates with their checksums: eleven crates, about 960 KB
of downloads, all compiled.
`build` does the setup: it fetches the crates into the folder `packages/rust` beside the run repositories, and it is the only action that downloads (each other action runs cargo offline with the locked crates).

Run each action from the Cairn checkout with the [shared CLI](../README.md#prepare-a-run-repository): `reference-model/commands.json` holds the steps, and the CLI works in this copy's run repository below the modeling folder, writing output to `<run repository>/out`.

```sh
python -B reference-model/reference_cli.py rust run
python -B reference-model/reference_cli.py rust plot
```

The first command writes `heads.csv` and `budget.csv`; the second writes an SVG with the numerical profiles and the
exact finite-interval curves. Use another case file to exercise different aquifer and boundary properties.

Run the native tests (each file in `tests/` is one cargo test target) and the two benchmark workloads.

```sh
python -B reference-model/reference_cli.py rust test
python -B reference-model/reference_cli.py rust benchmark
```

The benchmark checks head, storage and water balance and prints the five solve times, their median, minimum and
maximum in seconds and the median time of each solver phase (setup, the time steps and the balance checks), with the rustc version, the Cairn revision (the short `HEAD`) and the Mac's CPU name; `--revision` and `--hardware` replace the last two.
`benchmark --profile` runs the same benchmark: Rust has no built-in profiler, so the phase times are the report.

The `test` action runs every test file of this copy through the installed graph in the run repository, which records the results; the public test is the configured canary for the first run. When the graph asks for `--maintainer-approved N` (the number of files it names), pass it to the CLI; the CLI never adds it. Read the recorded states there with `python -B dev/tools/test_graph.py status`. Set `CAIRN_CARGO` and `CAIRN_RUSTC` if the tools are not in `/opt/homebrew/bin`; the CLI sets `CAIRN_CARGO_HOME` to that folder.

The graph builds offline from the locked crates in that folder, with its own target folder and only the four variables
cargo needs. It refuses a `.cargo` folder, `build.rs`, `rust-toolchain` file, `[patch]`, path or git dependency, a
`harness = false` target and a `Cargo.lock` that differs from the crates cargo resolves. It gives no pass unless the
test list, the case lines and the final result line agree. Like pytest and MATLAB, the plugin runs the branch's code
with your rights: the locked crates' build scripts and the compiled tests run unsandboxed, and cargo checks a crate's
checksum when it unpacks it, so the host folder is trusted as Julia's depot is. The tests find the shared cases in either layout.
