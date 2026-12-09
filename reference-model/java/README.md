# Java groundwater reference model

<!-- promises: Describes the Java project, its build lines, demo outputs, scientific checks and timing workloads. -->

This project uses Java 11 or later (checked on OpenJDK 11.0.26), JUnit 5 for the tests and Gson 2.15.0 to read the case
files; the solver, the CSV tables and the SVG plot are written here. The two jars are host files, not repository files.
Fetch each once into a folder you own and check its SHA-1 against Maven Central's published value
(`gson-2.15.0.jar`: `3c8f3903bd90f774de74f126be756bbc1408abcb`). The graph reads their paths from the host
settings `CAIRN_JUNIT` (default `~/.local/share/junit/junit-platform-console-standalone-1.13.4.jar`) and `CAIRN_GSON`
(default `~/.local/share/gson/gson-2.15.0.jar`), and records each jar's SHA-256 in its identity. It never downloads.

Build and run the demo from `reference-model/java`, using a writable scratch directory for output (in a run repository,
replace `../cases` with `cases`).

```sh
out="$(mktemp -d)"
GSON="$HOME/.local/share/gson/gson-2.15.0.jar"
javac --release 11 -proc:none -d "$out/classes" -cp "$GSON" src/*.java benchmarks/*.java app/*.java
java -cp "$out/classes:$GSON" Main run ../cases/demo.json "$out"
java -cp "$out/classes:$GSON" Main plot ../cases/demo.json "$out/heads.svg"
java -cp "$out/classes:$GSON" Main benchmark ../cases/benchmark.json MODEL_REVISION "$(sysctl -n machdep.cpu.brand_string)"
```

The first command writes `heads.csv` and `budget.csv`; the second writes an SVG with the numerical profiles and the
exact finite-interval curves. The benchmark checks head, storage and water balance and prints the five solve times, their
median, minimum and maximum in seconds, with the supplied revision and hardware.

In the [standalone run repository](../README.md#prepare-a-run-repository), the installed graph can record the native
tests. The public test is the configured canary for the first run.

```sh
python -B dev/tools/test_graph.py run --files tests/PublicTest.java tests/SteadyTest.java
python -B dev/tools/test_graph.py status
```

The graph compiles each test class with `javac -proc:none`, puts only the two jars and its build folder on the class
path, and refuses a class that did not come from that folder. Tests and the JVM run with your rights and can read any
file and use the network.
