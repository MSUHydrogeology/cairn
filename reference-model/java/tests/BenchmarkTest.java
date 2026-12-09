// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Guards:
// - benchmarks/Benchmark.java
// - src/Groundwater.java
// - src/CaseData.java
// - cases/benchmark.json
// - SetupGroundwater.java
// Whole-file guard reasons:
// - The benchmark, solve and frozen workload cases define this run.
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;
import org.junit.jupiter.api.Test;

class BenchmarkTest {
    @Test
    void smallAndLargeWorkloads() {
        List<Benchmark.Row> report = Benchmark.run(SetupGroundwater.casePath("benchmark.json"));
        assertEquals(2, report.size());
        assertEquals("bench-small", report.get(0).id);
        assertEquals("bench-large", report.get(1).id);
        for (Benchmark.Row row : report) {
            assertEquals(5, row.seconds.size());
            for (double v : row.seconds) assertTrue(Double.isFinite(v) && v > 0.0, "a positive wall time");
            assertEquals(row.min, row.seconds.stream().mapToDouble(Double::doubleValue).min().getAsDouble());
            assertEquals(row.max, row.seconds.stream().mapToDouble(Double::doubleValue).max().getAsDouble());
            assertTrue(row.min <= row.median && row.median <= row.max, "the median lies in the range");
        }
    }
}
