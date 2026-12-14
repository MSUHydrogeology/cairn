# Java groundwater reference model

<!-- promises: Describes the Java project, its build lines, demo outputs, scientific checks and timing workloads. -->

This project uses Java 11 or later (checked on OpenJDK 11.0.26), JUnit 5 for the tests and Gson 2.15.0 to read the case files: `Gson.fromJson` reads a case into a class after the copy checks that every required field is present with its JSON type, so a missing field or a quoted number is refused; the solver, the CSV tables and the SVG plot are written here. JUnit is a tool, like the JDK: a host file you fetch once into a folder you own; the graph reads its path from the host setting `CAIRN_JUNIT` (default `~/.local/share/junit/junit-platform-console-standalone-1.13.4.jar`). Gson is a package this copy's code loads, so it has no default. `build` fetches Gson into `<modeling folder>/packages/java` by URL and SHA-256 from `build.json` (Maven Central's SHA-1 for it is `3c8f3903bd90f774de74f126be756bbc1408abcb`), checks the hash again each time it hands the jar out, and the CLI passes that path to the graph as `CAIRN_GSON`, so the graph's identity hashes the jar `run` uses. The graph never downloads.

Run each action from the Cairn checkout with the [shared CLI](../README.md#prepare-a-run-repository): `reference-model/commands.json` and `build.json` hold the steps, and the CLI works in this copy's run repository below the modeling folder, writing output to `<run repository>/out`. `run`, `plot` and `benchmark` build the program first, once per output folder; `build` runs the build alone.

```sh
python -B reference-model/reference_cli.py java build
python -B reference-model/reference_cli.py java run
python -B reference-model/reference_cli.py java plot
python -B reference-model/reference_cli.py java benchmark
```

The first command writes `heads.csv` and `budget.csv`; the second writes an SVG with the numerical profiles and the exact finite-interval curves. The benchmark checks head, storage and water balance on every run and prints the [JSON report](../SPEC.md#benchmarks): the five solve times, their median, minimum and maximum in seconds and the median time of each solver phase (setup, the time steps and the balance checks), with the Java runtime, the operating system, the Cairn revision (the short `HEAD`) and the Mac's CPU name; `--revision` and `--hardware` replace the last two. `benchmark --profile` runs it under Java Flight Recorder and saves `profile-java.jfr` in the output folder.

The `test` action runs every test file of this copy through the installed graph in the run repository, which records the results; the public test is the configured canary for the first run. When the graph asks for `--maintainer-approved N` (the number of files it names), pass it to the CLI; the CLI never adds it. Read the recorded states there with `python -B dev/tools/test_graph.py status`.

The graph compiles each test class with `javac -proc:none`, puts only the two jars and its build folder on the class path, and refuses a class that did not come from that folder. Tests and the JVM run with your rights and can read any file and use the network.
