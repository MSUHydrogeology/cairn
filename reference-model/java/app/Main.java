// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Usage: java Main run|plot case.json destination | java Main benchmark benchmark.json REVISION [HARDWARE]
import java.nio.file.Path;

public final class Main {
    private Main() {}

    /**
     * Promises:
     * - The run command writes the SPEC.md CSV tables and refuses a nonfinite final time before creating its output
     *   directory.
     * - The plot command writes the SVG with positive-time head profiles.
     * - The benchmark command prints the checked wall times and phase medians of each workload.
     */
    public static void main(String[] args) {
        try {
            String command = args.length > 0 ? args[0] : "";
            if (command.equals("benchmark") && args.length >= 3) {
                for (Benchmark.Row row : Benchmark.run(Path.of(args[1])))
                    System.out.printf("%s median %.6f min %.6f max %.6f seconds (%d runs); phases setup %.6f steps %.6f balance %.6f;"
                            + " revision %s; %s%n", row.id, row.median, row.min, row.max, row.seconds.size(), row.setupMedian,
                            row.stepMedian, row.balanceMedian, args[2], args.length > 3 ? args[3] : "hardware not given");
                return;
            }
            if (args.length != 3 || (!command.equals("run") && !command.equals("plot"))) {
                System.err.println("usage: Main run|plot case.json destination | Main benchmark benchmark.json REVISION [HARDWARE]");
                System.exit(2);
            }
            Output.execute(command, Path.of(args[1]), Path.of(args[2]));
        } catch (RuntimeException error) {
            System.err.println("groundwater: " + error.getMessage());
            System.exit(1);
        }
    }
}
