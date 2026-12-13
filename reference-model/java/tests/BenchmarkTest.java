// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Guards:
// - benchmarks/Benchmark.java::Benchmark.run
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
            assertTrue(row.setupMedian >= 0.0 && row.stepMedian >= 0.0 && row.balanceMedian >= 0.0, "the phase medians are times");
        }
    }
}
