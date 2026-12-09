// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Promises:
// - Find the shared case files in the standalone or Cairn source layout and load them.
// - closeTo, steadyLimit and balance give the tolerance checks the test files share, as JUnit assertions.
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

public final class SetupGroundwater {
    private SetupGroundwater() {}

    /** The folder of this copy: the parent of the test file the graph runs (property cairn.source), else the working folder. */
    private static Path copy() {
        String source = System.getProperty("cairn.source");
        return source == null ? Path.of("").toAbsolutePath() : Path.of(source).toAbsolutePath().getParent().getParent();
    }

    /** The path of a file below the shared cases folder: {@code cases} beside the copy's tests folder, else {@code ../cases}. */
    public static Path casePath(String relative) {
        Path folder = copy();
        return (Files.isRegularFile(folder.resolve("cases/demo.json")) ? folder.resolve("cases") : folder.resolve("../cases")).resolve(relative).normalize();
    }

    public static CaseData loadCase(String relative) { return CaseData.read(casePath(relative)); }

    public static CaseData loadStudyCase(String relative, String key, int index) { return CaseData.readAt(casePath(relative), key, index); }

    /** The values of an array as a list, for the checks below. */
    public static double[] array(double... values) { return values; }

    /** True when every pair of values differs by at most {@code tolerance}. */
    public static boolean closeTo(double[] actual, double[] expected, double tolerance) {
        if (actual.length != expected.length) return false;
        for (int i = 0; i < actual.length; i++) if (!(Math.abs(actual[i] - expected[i]) <= tolerance)) return false;
        return true;
    }

    /** The steady limit of SPEC.md: 512 eps N times the larger of one and the largest reference magnitude. */
    public static double steadyLimit(CaseData model, double... expected) {
        double scale = 1.0;
        for (double v : expected) scale = Math.max(scale, Math.abs(v));
        return 512.0 * Math.ulp(1.0) * model.cells * scale;
    }

    public static double cellWidth(CaseData model) { return model.lengthM / model.cells; }

    /** Check each step's residual and the end-to-end storage balance of a solved case. */
    public static void balance(CaseData model, Groundwater.Solution solution) {
        for (double[] r : solution.budget) {
            double net = r[0] + r[1] + r[2] - r[3];
            double scale = Math.max(Math.abs(r[0]) + Math.abs(r[1]) + Math.abs(r[2]) + Math.abs(r[3]) + Math.abs(r[4]), 1.0);
            assertTrue(Math.abs(r[5] - (net - r[4])) <= 1e-12, "the residual equals net input minus storage");
            assertTrue(Math.abs(r[5]) / scale <= 1e-9, "the step balances");
        }
        double[] first = solution.heads.get(0L), last = solution.heads.get(model.steps);
        if (first == null || last == null) return;
        double[] gain = new double[last.length];
        List<Double> net = new ArrayList<>(), scale = new ArrayList<>();
        for (int i = 0; i < last.length; i++) gain[i] = last[i] - first[i];
        for (double[] r : solution.budget) {
            net.add(r[0] + r[1] + r[2] - r[3]);
            scale.add(Math.abs(r[0]) + Math.abs(r[1]) + Math.abs(r[2]) + Math.abs(r[3]));
        }
        double stored = model.storativity * cellWidth(model) * Groundwater.fsum(gain);
        double entered = model.dtDay * Groundwater.fsum(net.stream().mapToDouble(Double::doubleValue).toArray());
        double size = model.dtDay * Groundwater.fsum(scale.stream().mapToDouble(Double::doubleValue).toArray());
        assertTrue(Math.abs(stored - entered) <= 1e-9 * Math.max(size, 1.0), "the run balances");
    }

    public static void assertClose(double[] actual, double[] expected, double tolerance, String what) {
        assertEquals(expected.length, actual.length, what);
        assertTrue(closeTo(actual, expected, tolerance), what);
    }
}
