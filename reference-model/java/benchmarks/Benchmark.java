// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

public final class Benchmark {
    private static final double STORAGE_REFERENCE = 0.0436176191392;

    private Benchmark() {}

    /**
     * Promises:
     * - Row holds one workload's checked results and wall times in seconds.
     */
    public static final class Row {
        public String id;
        public final List<Double> seconds = new ArrayList<>();
        public double min, median, max, headM, storedM2, enteredM2, residual;
        /** Median wall seconds of the solver's setup, time steps and balance checks. */
        public double setupMedian, stepMedian, balanceMedian;
    }

    private static double median(List<Double> values) {
        double[] sorted = values.stream().mapToDouble(Double::doubleValue).sorted().toArray();
        int mid = sorted.length / 2;
        return sorted.length % 2 == 1 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2.0;
    }

    private static void check(CaseData model, Groundwater.Solution solution, Row row) {
        double headReference, headLimit, volumeLimit;
        if (model.id.equals("bench-small")) { headReference = 0.266529629940; headLimit = 0.005; volumeLimit = 0.0004; }
        else if (model.id.equals("bench-large")) { headReference = 0.263696260131; headLimit = 0.0015; volumeLimit = 0.00012; }
        else throw new IllegalStateException(model.id + " has no reference");
        double[] heads = solution.heads.get(model.steps);
        double width = model.lengthM / model.cells;
        double gain = 0.0, input = 0.0;
        for (double h : heads) gain += h - model.initialHeadM;
        for (double[] r : solution.budget) {
            input += r[0] + r[1] + r[2] - r[3];
            row.residual = Math.max(row.residual, Math.abs(r[5]));
            double magnitude = Math.abs(r[0]) + Math.abs(r[1]) + Math.abs(r[2]) + Math.abs(r[3]) + Math.abs(r[4]);
            if (Math.abs(r[5]) > 1e-9 * Math.max(magnitude, 1.0))
                throw new IllegalStateException(model.id + " failed the per-step balance tolerance");
        }
        row.headM = heads[(int) model.cells / 2 - 1];
        row.storedM2 = model.storativity * width * gain;
        row.enteredM2 = model.dtDay * input;
        if (!(Math.abs(row.headM - headReference) <= headLimit && Math.abs(row.storedM2 - STORAGE_REFERENCE) <= volumeLimit
                && Math.abs(row.enteredM2 - STORAGE_REFERENCE) <= volumeLimit))
            throw new IllegalStateException(model.id + " failed its reference head or volume tolerance");
    }

    /**
     * Time fresh in-memory solves of a workload's cases and check each result.
     * Promises:
     * - run checks the per-step budget, the midpoint-adjacent head and two measures of stored water for each
     *   workload, outside the timed region.
     * - It reports five wall times, their median and range and the median time of each solver phase (setup, steps,
     *   balance) per workload; the command line adds the runtime and the supplied host details.
     */
    public static List<Row> run(Path path) {
        int cases = CaseData.count(path, "cases");
        long warmups = CaseData.integer(path, "warmups"), repetitions = CaseData.integer(path, "repetitions");
        List<Row> report = new ArrayList<>();
        for (int index = 0; index < cases; index++) {
            CaseData model = CaseData.readAt(path, "cases", index);
            Row row = new Row();
            row.id = model.id;
            Groundwater.Solution solution = null;
            List<Double> setup = new ArrayList<>(), steps = new ArrayList<>(), balance = new ArrayList<>();
            for (long run = 0; run < warmups + repetitions; run++) {
                long started = System.nanoTime();
                solution = Groundwater.solve(model);
                double seconds = (System.nanoTime() - started) / 1e9;
                if (run < warmups) continue;
                row.seconds.add(seconds);
                setup.add(solution.setupSeconds);
                steps.add(solution.stepSeconds);
                balance.add(solution.balanceSeconds);
            }
            check(model, solution, row);
            row.min = Collections.min(row.seconds);
            row.max = Collections.max(row.seconds);
            row.median = median(row.seconds);
            row.setupMedian = median(setup);
            row.stepMedian = median(steps);
            row.balanceMedian = median(balance);
            report.add(row);
        }
        return report;
    }
}
