// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Promises:
// - The run command writes the SPEC.md CSV tables and refuses a nonfinite final time before creating its output
//   directory.
// - The plot command writes the SVG with positive-time head profiles.
// - The benchmark command prints the checked wall times of each workload.
// Usage: java Main run|plot case.json destination | java Main benchmark benchmark.json REVISION [HARDWARE]
import java.nio.file.Path;

public final class Main {
    private Main() {}

    public static void main(String[] args) {
        try {
            String command = args.length > 0 ? args[0] : "";
            if (command.equals("benchmark") && args.length >= 3) {
                for (Benchmark.Row row : Benchmark.run(Path.of(args[1])))
                    System.out.printf("%s median %.6f min %.6f max %.6f seconds (%d runs); revision %s; %s%n", row.id, row.median,
                            row.min, row.max, row.seconds.size(), args[2], args.length > 3 ? args[3] : "hardware not given");
                return;
            }
            if (args.length != 3 || (!command.equals("run") && !command.equals("plot"))) {
                System.err.println("usage: Main run|plot case.json destination | Main benchmark benchmark.json REVISION [HARDWARE]");
                System.exit(2);
            }
            CaseData model = CaseData.read(Path.of(args[1]));
            Groundwater.Solution solution = Groundwater.solve(model);
            if (command.equals("run")) Output.writeTables(model, solution, Path.of(args[2]));
            else Output.writeSvg(model, solution, Path.of(args[2]));
        } catch (RuntimeException error) {
            System.err.println("groundwater: " + error.getMessage());
            System.exit(1);
        }
    }
}
