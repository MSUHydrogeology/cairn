# Java groundwater reference model

<!-- promises: Describes the Java project, its build lines, demo outputs, scientific checks and timing workloads. -->

This project uses Java 11 or later (checked on OpenJDK 11.0.26), JUnit 5 for the tests and Gson 2.15.0 to read the case
files; the solver, the CSV tables and the SVG plot are written here. The two jars are host files, not repository files.
Fetch each once into a folder you own and check its SHA-1 against Maven Central's published value
(`gson-2.15.0.jar`: `3c8f3903bd90f774de74f126be756bbc1408abcb`). The graph reads their paths from the host
settings `CAIRN_JUNIT` (default `~/.local/share/junit/junit-platform-console-standalone-1.13.4.jar`) and `CAIRN_GSON`
(default `~/.local/share/gson/gson-2.15.0.jar`), and records each jar's SHA-256 in its identity. It never downloads.

Run each action from the Cairn checkout with the [shared CLI](../README.md#prepare-a-run-repository): `reference-model/commands.json` holds the steps, and the CLI works in this copy's run repository below the modeling folder, writing output to `<run repository>/out`. `run`, `plot` and `benchmark` build the program first, once per output folder; `build` runs the build alone.

```sh
python -B reference-model/reference_cli.py java build
python -B reference-model/reference_cli.py java run
python -B reference-model/reference_cli.py java plot
python -B reference-model/reference_cli.py java benchmark
```

The first command writes `heads.csv` and `budget.csv`; the second writes an SVG with the numerical profiles and the
exact finite-interval curves. The benchmark checks head, storage and water balance and prints the five solve times, their
median, minimum and maximum in seconds, with the Cairn revision (the short `HEAD`, `-dirty` when the copy or its inputs have uncommitted changes) and the Mac's CPU name; `--revision` and `--hardware` replace them.

The `test` action runs every test file of this copy through the installed graph in the run repository, which records the results; the public test is the configured canary for the first run. When the graph asks for `--maintainer-approved N` (the number of files it names), pass it to the CLI; the CLI never adds it. Read the recorded states there with `python -B dev/tools/test_graph.py status`.

The graph compiles each test class with `javac -proc:none`, puts only the two jars and its build folder on the class
path, and refuses a class that did not come from that folder. Tests and the JVM run with your rights and can read any
file and use the network.
