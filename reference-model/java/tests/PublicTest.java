// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Guards:
// - src/Output.java::Output.execute
// - src/Output.java::Output.writeTables
// - src/Output.java::Output.text
// - src/Output.java::Output.write
// - src/Output.java::Output.writeSvg
// - src/Output.java::Output.escape
// - src/Output.java::Output.exactHead
// - src/Output.java::Output.join
// - src/Output.java::Output.label
// - src/Output.java::Output.line
// - src/Output.java::Output.shown
// - src/Groundwater.java::Groundwater.solve
// - src/Groundwater.java::Groundwater.invalid
// - src/Groundwater.java::Groundwater.positive
// - src/Groundwater.java::Groundwater.withinBalance
// - src/CaseData.java::CaseData.read
// - src/CaseData.java::CaseData.IoError
// - cases/demo.json
// Whole-file guard reasons:
// cases/demo.json — document
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class PublicTest {
    @TempDir
    Path out;

    private static double[] numbers(String text) {
        return Arrays.stream(text.trim().split("[ ,]+")).filter(s -> !s.isEmpty()).mapToDouble(Double::parseDouble).toArray();
    }

    private static String attribute(String tag, String name) {
        Matcher found = Pattern.compile(" " + Pattern.quote(name) + "=\"([^\"]*)\"").matcher(tag);
        return found.find() ? found.group(1) : null;
    }

    @Test
    void demoTables() throws IOException {
        CaseData model = SetupGroundwater.loadCase("demo.json");
        Groundwater.Solution solution = Groundwater.solve(model);
        Output.writeTables(model, solution, out);
        List<String> heads = Files.readAllLines(out.resolve("heads.csv")), budget = Files.readAllLines(out.resolve("budget.csv"));
        assertEquals("step,time_day,x_m,head_m", heads.get(0));
        assertEquals("step,time_day,left_in_m2_day,right_in_m2_day,recharge_m2_day,well_out_m2_day,storage_m2_day,residual_m2_day", budget.get(0));
        assertEquals(model.outputSteps.length * model.cells, heads.size() - 1);
        assertEquals(model.steps, budget.size() - 1);
        for (int i = 1; i < heads.size(); i++) {
            String[] f = heads.get(i).split(",");
            long step = model.outputSteps[(int) ((i - 1) / model.cells)];
            int cell = (int) ((i - 1) % model.cells);
            assertEquals(step, Long.parseLong(f[0]));
            assertTrue(Math.abs(Double.parseDouble(f[1]) - step * model.dtDay) <= 1e-12);
            assertTrue(Math.abs(Double.parseDouble(f[2]) - solution.xM[cell]) <= 1e-12);
            assertEquals(solution.heads.get(step)[cell], Double.parseDouble(f[3]));
        }
        for (int i = 1; i < budget.size(); i++) {
            double[] f = numbers(budget.get(i));
            assertEquals(i, (long) f[0]);
            assertTrue(Math.abs(f[1] - i * model.dtDay) <= 1e-12);
            for (int k = 0; k < 6; k++) assertEquals(solution.budget.get(i - 1)[k], f[2 + k]);
        }
        SetupGroundwater.balance(model, solution);
    }

    @Test
    void demoPlot() throws IOException {
        CaseData model = SetupGroundwater.loadCase("demo.json");
        Groundwater.Solution solution = Groundwater.solve(model);
        Output.writeSvg(model, solution, out.resolve("heads.svg"));
        String svg = new String(Files.readAllBytes(out.resolve("heads.svg")), StandardCharsets.UTF_8);
        for (String label : new String[] {"Distance (m)", "Head (m)", "Time (days)"}) assertTrue(svg.contains(">" + label + "</text>"));
        for (String kind : new String[] {"Model", "Exact"})
            for (String time : new String[] {"0.025", "0.05", "0.1"}) assertTrue(svg.contains(">" + kind + ", " + time + " days</text>"));
        List<String> tags = new ArrayList<>();
        Matcher polyline = Pattern.compile("<polyline[^>]*>").matcher(svg);
        while (polyline.find()) tags.add(polyline.group());
        assertEquals(6, tags.size());
        double[] times = {0.025, 0.05, 0.1};
        long[] steps = {32, 64, 128};
        for (int k = 0; k < 3; k++) {
            String modeled = null, exact = null;
            for (String tag : tags) {
                if (!Long.toString(steps[k]).equals(attribute(tag, "data-step"))) continue;
                if ("model".equals(attribute(tag, "data-kind"))) modeled = tag;
                if ("exact".equals(attribute(tag, "data-kind"))) exact = tag;
            }
            assertTrue(modeled != null && exact != null, "a model and an exact curve for each time");
            assertEquals(attribute(modeled, "stroke"), attribute(exact, "stroke"));
            assertTrue(attribute(exact, "stroke-dasharray") != null && attribute(modeled, "stroke-dasharray") == null);
            assertEquals(times[k], Double.parseDouble(attribute(exact, "data-time-day")));
            double[] xs = numbers(attribute(exact, "data-x-m"));
            double[] expectedXs = new double[solution.xM.length + 2];
            System.arraycopy(solution.xM, 0, expectedXs, 1, solution.xM.length);
            expectedXs[expectedXs.length - 1] = 1.0;
            assertTrue(Arrays.equals(xs, expectedXs), "the exact curve samples the centers and ends");
            assertTrue(Arrays.equals(numbers(attribute(modeled, "data-head-m")), solution.heads.get(steps[k])), "the model curve holds the solved heads");
            double[] expected = new double[xs.length];
            for (int i = 0; i < xs.length; i++) {
                double series = 0.0;
                for (int n = 1; n <= 16; n++) series += Math.sin(n * Math.PI * xs[i]) * Math.exp(-times[k] * Math.pow(n * Math.PI, 2)) / n;
                expected[i] = 1.0 - xs[i] - 2.0 / Math.PI * series;
            }
            SetupGroundwater.assertClose(numbers(attribute(exact, "data-head-m")), expected, 1e-9, "the exact heads match the finite-interval series");
            double[] points = numbers(attribute(exact, "points"));
            assertEquals(2 * xs.length, points.length);
            double x0 = points[0], y1 = points[1], x1 = points[points.length - 2], y0 = points[points.length - 1];
            assertTrue(x0 < x1 && y1 < y0, "the axes are oriented");
            for (int i = 0; i < xs.length; i++) {
                assertTrue(Math.abs((points[2 * i] - x0) / (x1 - x0) - xs[i]) <= 1e-9);
                assertTrue(Math.abs((points[2 * i + 1] - y0) / (y1 - y0) - expected[i]) <= 1e-9);
            }
        }
    }

    @Test
    void invalidCases() {
        CaseData demo = SetupGroundwater.loadCase("demo.json");
        CaseData model = demo.copy();
        model.interfaceM = 0.51;
        assertThrows(Groundwater.CaseError.class, () -> Groundwater.solve(model));
        CaseData repeated = demo.copy();
        repeated.outputSteps = new long[] {0, 64, 64};
        assertThrows(Groundwater.CaseError.class, () -> Groundwater.solve(repeated));
        CaseData nan = demo.copy();
        nan.storativity = Double.NaN;
        assertThrows(Groundwater.CaseError.class, () -> Groundwater.solve(nan));
        CaseData overflow = demo.copy();
        overflow.dtDay = 1e308;
        overflow.steps = 2;
        overflow.outputSteps = new long[] {0, 2};
        overflow.left.value = 0.0;
        assertThrows(Groundwater.CaseError.class, () -> Groundwater.solve(overflow));
        assertFalse(demo.id.isEmpty());
        // The public run command refuses the same case before it creates its output directory.
        try {
            Path path = out.resolve("overflow.json");
            Files.writeString(path, "{\"id\":\"demo\",\"length_m\":1,\"cells\":32,\"thickness_m\":0.5,\"storativity\":0.125,"
                    + "\"interface_m\":0.5,\"k_left_m_day\":0.25,\"k_right_m_day\":0.25,\"initial_head_m\":0,"
                    + "\"left\":{\"kind\":\"head\",\"value\":0},\"right\":{\"kind\":\"head\",\"value\":0},"
                    + "\"recharge_m_day\":0,\"well\":{\"x_m\":0,\"extraction_m2_day\":0},\"dt_day\":1e308,\"steps\":2,"
                    + "\"output_steps\":[0,2]}\n", StandardCharsets.UTF_8);
            Path destination = out.resolve("outputs");
            Groundwater.CaseError refusal = assertThrows(Groundwater.CaseError.class, () -> Output.execute("run", path, destination));
            assertTrue(refusal.getMessage().contains("final time"));
            assertFalse(Files.exists(destination));
            // The case reader refuses the demo case with a required field missing or a number given as text.
            JsonObject missing = JsonParser.parseString(Files.readString(SetupGroundwater.casePath("demo.json"))).getAsJsonObject();
            JsonObject text = missing.deepCopy();
            missing.remove("dt_day");
            text.addProperty("steps", "128");
            for (String key : new String[] {"dt_day", "steps"}) {
                Path broken = out.resolve("broken.json");
                Files.writeString(broken, (key.equals("dt_day") ? missing : text).toString(), StandardCharsets.UTF_8);
                CaseData.IoError error = assertThrows(CaseData.IoError.class, () -> CaseData.read(broken));
                assertTrue(error.getMessage().contains(key), key);
            }
        } catch (IOException error) {
            throw new AssertionError(error);
        }
    }
}
