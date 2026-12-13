// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Guards:
// - benchmarks/Benchmark.java::Benchmark.report
// - benchmarks/Benchmark.java::Benchmark.runCase
// - benchmarks/Benchmark.java::Benchmark.check
// - src/CaseData.java::CaseData.count
// - src/CaseData.java::CaseData.integer
// - src/Groundwater.java::Groundwater.solve
// - src/Groundwater.java::Groundwater.invalid
// - src/Groundwater.java::Groundwater.positive
// - src/Groundwater.java::Groundwater.withinBalance
// - cases/benchmark.json
// Whole-file guard reasons:
// cases/benchmark.json — document
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.TreeSet;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.junit.jupiter.api.Test;

class BenchmarkTest {
    /** The report fields SPEC.md lists, top level and per case. */
    private static final Set<String> FIELDS = new TreeSet<>(List.of(
            "hardware", "os", "runtime", "source_revision", "warmups", "repetitions", "cases",
            "id", "cells", "steps", "wall_seconds", "median_seconds", "min_seconds", "max_seconds", "phase_median_seconds",
            "setup", "balance", "midpoint_left_head_m", "stored_volume_m2", "integrated_input_m2", "max_balance_residual_m2_day"));

    @Test
    void smallAndLargeWorkloads() {
        Path path = SetupGroundwater.casePath("benchmark.json");
        String text = Benchmark.report(path, "test-revision", "test-hardware");
        Set<String> names = new TreeSet<>();
        Matcher key = Pattern.compile("\"(\\w+)\"\\s*:").matcher(text);
        while (key.find()) names.add(key.group(1));
        assertEquals(FIELDS, names);
        JsonObject report = JsonParser.parseString(text).getAsJsonObject();
        for (String name : List.of("hardware", "os", "runtime")) assertFalse(report.get(name).getAsString().isEmpty(), name);
        List<JsonElement> rows = report.getAsJsonArray("cases").asList();
        assertEquals(2, rows.size());
        assertEquals("bench-small", rows.get(0).getAsJsonObject().get("id").getAsString());
        assertEquals("bench-large", rows.get(1).getAsJsonObject().get("id").getAsString());
        for (JsonElement element : rows) {
            JsonObject row = element.getAsJsonObject();
            List<Double> seconds = new ArrayList<>();
            for (JsonElement value : row.getAsJsonArray("wall_seconds")) seconds.add(value.getAsDouble());
            assertEquals(CaseData.integer(path, "repetitions"), seconds.size());
            for (double v : seconds) assertTrue(Double.isFinite(v) && v > 0.0, "a positive wall time");
            double min = row.get("min_seconds").getAsDouble(), median = row.get("median_seconds").getAsDouble();
            double max = row.get("max_seconds").getAsDouble();
            assertEquals(min, seconds.stream().mapToDouble(Double::doubleValue).min().getAsDouble());
            assertEquals(max, seconds.stream().mapToDouble(Double::doubleValue).max().getAsDouble());
            assertTrue(min <= median && median <= max, "the median lies in the range");
            JsonObject phases = row.getAsJsonObject("phase_median_seconds");
            assertEquals(List.of("setup", "steps", "balance"), new ArrayList<>(phases.keySet()));
            for (String name : phases.keySet()) assertTrue(phases.get(name).getAsDouble() >= 0.0, "the phase medians are times");
        }
    }
}
