# Rust groundwater reference model

<!-- promises: Describes the Rust project, its one dependency tree, demo outputs, scientific checks and timing workloads. -->

This project uses Rust (checked on 1.100.1) and one direct dependency, `serde_json`, to read the case
files. The solver, the CSV tables and the SVG plot are written here. `Cargo.lock` pins the crates with their checksums:
eleven crates, about 960 KB of downloads, six of which (`serde`, `serde_derive` and its parser tree) are listed but not compiled.
Fetch the crates once into the folder `cargo-home` beside the run repositories. No action downloads anything (each runs cargo offline with the locked crates), so this is the one setup step; the first action exports the run repository and then stops because that folder is missing.

```sh
export CARGO_HOME="$HOME/Modeling/cairn-reference-runs/cargo-home"
mkdir -p "$CARGO_HOME"
cd "$HOME/Modeling/cairn-reference-runs/rust"
cargo fetch --locked
```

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
maximum in seconds, with the rustc version, the Cairn revision (the short `HEAD`, `-dirty` when the copy or its inputs have uncommitted changes) and the Mac's CPU name; `--revision` and `--hardware` replace the last two.

The `test` action runs every test file of this copy through the installed graph in the run repository, which records the results; the public test is the configured canary for the first run. When the graph asks for `--maintainer-approved N` (the number of files it names), pass it to the CLI; the CLI never adds it. Read the recorded states there with `python -B dev/tools/test_graph.py status`. Set `CAIRN_CARGO` and `CAIRN_RUSTC` if the tools are not in `/opt/homebrew/bin`; the CLI sets `CAIRN_CARGO_HOME` to the folder above.

The graph builds offline from the locked crates in that folder, with its own target folder and only the four variables
cargo needs. It refuses a `.cargo` folder, `build.rs`, `rust-toolchain` file, `[patch]`, path or git dependency, a
`harness = false` target and a `Cargo.lock` that differs from the crates cargo resolves. It gives no pass unless the
test list, the case lines and the final result line agree. Like pytest and MATLAB, the plugin runs the branch's code
with your rights: the locked crates' build scripts and the compiled tests run unsandboxed, and cargo checks a crate's
checksum when it unpacks it, so the host folder is trusted as Julia's depot is. The tests find the shared cases in either layout.
