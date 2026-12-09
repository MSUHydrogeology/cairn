# Rust groundwater reference model

<!-- promises: Describes the Rust project, its one dependency tree, demo outputs, scientific checks and timing workloads. -->

This project uses Rust (checked on 1.100.1) and one direct dependency, `serde_json`, to read the case
files. The solver, the CSV tables and the SVG plot are written here. `Cargo.lock` pins the crates with their checksums:
eleven crates, about 960 KB of downloads, six of which (`serde`, `serde_derive` and its parser tree) are listed but not compiled.
Run the demo from the standalone project root. Use a writable scratch directory for output.

```sh
out="$(mktemp -d)"
cargo run --locked -- run cases/demo.json "$out"
cargo run --locked -- plot cases/demo.json "$out/heads.svg"
```

The first command writes `heads.csv` and `budget.csv`; the second writes an SVG with the numerical profiles and the
exact finite-interval curves. Use another case file to exercise different aquifer and boundary properties.

Run the native tests (each file in `tests/` is one cargo test target) and the two benchmark workloads.

```sh
cargo test --locked
cargo run --release --locked --example benchmark -- cases/benchmark.json MODEL_REVISION "$(sysctl -n machdep.cpu.brand_string)"
```

The benchmark checks head, storage and water balance and prints the five solve times, their median, minimum and
maximum in seconds, with the rustc version and the supplied revision and hardware.

In the [standalone run repository](../README.md#prepare-a-run-repository), the installed graph can record the native
tests. The public test is the configured canary for the first run. Fetch the crates once into a folder you own, set
`CAIRN_CARGO_HOME` to it, and set `CAIRN_CARGO` and `CAIRN_RUSTC` if the tools are not in `/opt/homebrew/bin`.

```sh
CARGO_HOME="$CAIRN_CARGO_HOME" cargo fetch --locked
python -B dev/tools/test_graph.py run --files tests/test_public.rs tests/test_steady.rs
python -B dev/tools/test_graph.py status
```

The graph builds offline from the locked crates in that folder, with its own target folder and only the four variables
cargo needs. It refuses a `.cargo` folder, `build.rs`, `rust-toolchain` file, `[patch]`, path or git dependency, a
`harness = false` target and a `Cargo.lock` that differs from the crates cargo resolves. It gives no pass unless the
test list, the case lines and the final result line agree. Like pytest and MATLAB, the plugin runs the branch's code
with your rights: the locked crates' build scripts and the compiled tests run unsandboxed, and cargo checks a crate's
checksum when it unpacks it, so the host folder is trusted as Julia's depot is. When working in the Cairn source tree,
run from `reference-model/rust`; the tests find the shared cases in either layout.
