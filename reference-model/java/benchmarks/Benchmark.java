// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
import com.google.gson.GsonBuilder;
import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

public final class Benchmark {
    private static final double STORAGE_REFERENCE = 0.0436176191392;

    private Benchmark() {}

    private static double median(List<Double> values) {
        double[] sorted = values.stream().mapToDouble(Double::doubleValue).sorted().toArray();
        int mid = sorted.length / 2;
        return sorted.length % 2 == 1 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2.0;
    }

    private static void check(CaseData model, Groundwater.Solution solution, JsonObject row) {
        double headReference, headLimit, volumeLimit;
        if (model.id.equals("bench-small")) { headReference = 0.266529629940; headLimit = 0.005; volumeLimit = 0.0004; }
        else if (model.id.equals("bench-large")) { headReference = 0.263696260131; headLimit = 0.0015; volumeLimit = 0.00012; }
        else throw new IllegalStateException(model.id + " has no reference");
        double[] heads = solution.heads.get(model.steps);
        double width = model.lengthM / model.cells;
        double gain = 0.0, input = 0.0, residual = 0.0;
        for (double h : heads) gain += h - model.initialHeadM;
        for (double[] r : solution.budget) {
            input += r[0] + r[1] + r[2] - r[3];
            residual = Math.max(residual, Math.abs(r[5]));
            double magnitude = Math.abs(r[0]) + Math.abs(r[1]) + Math.abs(r[2]) + Math.abs(r[3]) + Math.abs(r[4]);
            if (Math.abs(r[5]) > 1e-9 * Math.max(magnitude, 1.0))
                throw new IllegalStateException(model.id + " failed the per-step balance tolerance");
        }
        double head = heads[(int) model.cells / 2 - 1];
        double stored = model.storativity * width * gain;
        double entered = model.dtDay * input;
        if (!(Math.abs(head - headReference) <= headLimit && Math.abs(stored - STORAGE_REFERENCE) <= volumeLimit
                && Math.abs(entered - STORAGE_REFERENCE) <= volumeLimit))
            throw new IllegalStateException(model.id + " failed its reference head or volume tolerance");
        row.addProperty("midpoint_left_head_m", head);
        row.addProperty("stored_volume_m2", stored);
        row.addProperty("integrated_input_m2", entered);
        row.addProperty("max_balance_residual_m2_day", residual);
    }

    private static JsonObject runCase(CaseData model, long warmups, long repetitions) {
        List<Double> seconds = new ArrayList<>(), setup = new ArrayList<>(), steps = new ArrayList<>(), balance = new ArrayList<>();
        JsonObject checked = new JsonObject();
        for (long run = 0; run < warmups + repetitions; run++) {
            long started = System.nanoTime();
            Groundwater.Solution solution = Groundwater.solve(model);
            double elapsed = (System.nanoTime() - started) / 1e9;
            check(model, solution, checked);
            if (run < warmups) continue;
            seconds.add(elapsed);
            setup.add(solution.setupSeconds);
            steps.add(solution.stepSeconds);
            balance.add(solution.balanceSeconds);
        }
        JsonObject row = new JsonObject();
        row.addProperty("id", model.id);
        row.addProperty("cells", model.cells);
        row.addProperty("steps", model.steps);
        JsonArray wall = new JsonArray();
        for (double value : seconds) wall.add(value);
        row.add("wall_seconds", wall);
        row.addProperty("median_seconds", median(seconds));
        row.addProperty("min_seconds", Collections.min(seconds));
        row.addProperty("max_seconds", Collections.max(seconds));
        JsonObject phases = new JsonObject();
        phases.addProperty("setup", median(setup));
        phases.addProperty("steps", median(steps));
        phases.addProperty("balance", median(balance));
        row.add("phase_median_seconds", phases);
        for (String name : checked.keySet()) row.add(name, checked.get(name));
        return row;
    }

    /**
     * Time fresh in-memory solves of each workload case, check every run and return the SPEC.md report as JSON text.
     * Promises:
     * - report solves and checks every warm-up and timed run of each workload case (the per-step budget, the head
     *   and two measures of stored water, outside the timed region) and throws IllegalStateException when a check
     *   fails.
     * - It returns one JSON object with exactly the SPEC.md report fields: the hardware label (the machine
     *   architecture when none is given), the OS, the Java runtime, the revision, the schedule, and per case the
     *   wall time of every timed run, their median, minimum and maximum, the median time of each solver phase
     *   (setup, steps, balance) and the checked values of the last timed run.
     */
    public static String report(Path path, String revision, String hardware) {
        int count = CaseData.count(path, "cases");
        long warmups = CaseData.integer(path, "warmups"), repetitions = CaseData.integer(path, "repetitions");
        JsonArray cases = new JsonArray();
        for (int index = 0; index < count; index++) cases.add(runCase(CaseData.readAt(path, "cases", index), warmups, repetitions));
        JsonObject report = new JsonObject();
        report.addProperty("hardware", hardware == null || hardware.isEmpty() ? System.getProperty("os.arch") : hardware);
        report.addProperty("os", System.getProperty("os.name") + " " + System.getProperty("os.version"));
        report.addProperty("runtime", System.getProperty("java.vm.name") + " " + Runtime.version());
        report.addProperty("source_revision", revision);
        report.addProperty("warmups", warmups);
        report.addProperty("repetitions", repetitions);
        report.add("cases", cases);
        return new GsonBuilder().setPrettyPrinting().create().toJson(report);
    }
}
