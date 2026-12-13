// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
import java.io.IOException;
import java.math.BigDecimal;
import java.math.MathContext;
import java.math.RoundingMode;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public final class Output {
    private Output() {}

    /**
     * A failure to create or write an output file.
     * Promises:
     * - WriteError carries the path that could not be created or written.
     */
    public static final class WriteError extends RuntimeException {
        private WriteError(String message) { super(message); }
    }

    /**
     * The public run (tables) or plot (SVG) command on a case file; a refused case throws before anything is written.
     * Promises:
     * - execute runs the public run or plot command on a case file and writes nothing when the case is refused.
     */
    public static void execute(String command, Path caseFile, Path destination) {
        CaseData model = CaseData.read(caseFile);
        Groundwater.Solution solution = Groundwater.solve(model);
        if (command.equals("run")) writeTables(model, solution, destination);
        else writeSvg(model, solution, destination);
    }

    /** The shortest text that reads back as the same binary64 number (plain decimal for exponents -5 to 15). */
    private static String text(double value) {
        if (value == 0.0) return "0";
        BigDecimal exact = new BigDecimal(Math.abs(value)), found = exact;
        for (int digits = 1; digits <= 17; digits++) {
            found = exact.round(new MathContext(digits, RoundingMode.HALF_EVEN));
            if (found.doubleValue() == Math.abs(value)) break;
        }
        found = found.stripTrailingZeros();
        String digits = found.unscaledValue().toString();
        int exponent = digits.length() - 1 - found.scale();
        String out;
        if (exponent >= -5 && exponent < 16) {
            if (exponent < 0) out = "0." + "0".repeat(-exponent - 1) + digits;
            else if (digits.length() <= exponent + 1) out = digits + "0".repeat(exponent + 1 - digits.length());
            else out = digits.substring(0, exponent + 1) + "." + digits.substring(exponent + 1);
        } else {
            out = digits.substring(0, 1) + (digits.length() > 1 ? "." + digits.substring(1) : "") + "e" + (exponent < 0 ? "-" : "+") + Math.abs(exponent);
        }
        return value < 0.0 ? "-" + out : out;
    }

    /** {@code value} to {@code digits} significant digits, without trailing zeros. */
    static String shown(double value, int digits) {
        return text(new BigDecimal(value).round(new MathContext(digits, RoundingMode.HALF_EVEN)).doubleValue());
    }

    private static void write(Path path, String content) {
        try {
            Files.createDirectories(path.getParent());
            Files.write(path, content.getBytes(StandardCharsets.UTF_8));
        } catch (IOException error) {
            throw new WriteError(path + ": cannot be written");
        }
    }

    /**
     * Promises:
     * - writeTables writes the SPEC.md CSV tables at binary64 round-trip precision, each number as the shortest decimal
     *   text that reads back as the same binary64 number.
     */
    public static void writeTables(CaseData model, Groundwater.Solution solution, Path directory) {
        StringBuilder heads = new StringBuilder("step,time_day,x_m,head_m\n");
        for (long step : solution.steps)
            for (int i = 0; i < solution.xM.length; i++)
                heads.append(step).append(',').append(text(step * model.dtDay)).append(',').append(text(solution.xM[i])).append(',')
                        .append(text(solution.heads.get(step)[i])).append('\n');
        write(directory.resolve("heads.csv"), heads.toString());
        StringBuilder budget = new StringBuilder(
                "step,time_day,left_in_m2_day,right_in_m2_day,recharge_m2_day,well_out_m2_day,storage_m2_day,residual_m2_day\n");
        for (int index = 0; index < solution.budget.size(); index++) {
            long step = index + 1L;
            budget.append(step).append(',').append(text(step * model.dtDay));
            for (double rate : solution.budget.get(index)) budget.append(',').append(text(rate));
            budget.append('\n');
        }
        write(directory.resolve("budget.csv"), budget.toString());
    }

    private static final double PI = Math.PI;

    private static final class Curve {
        final long step;
        final double time;
        final boolean exact;
        final double[] xs, heads;

        Curve(long step, double time, boolean exact, double[] xs, double[] heads) {
            this.step = step; this.time = time; this.exact = exact; this.xs = xs; this.heads = heads;
        }
    }

    /** The exact finite-interval head at x (m) and time (day); see SPEC.md "Transient and refinement". */
    static double exactHead(double x, double length, double time, double diffusivity, double left, double right) {
        double u = x / length, tau = diffusivity * time / (length * length);
        double[] terms = new double[16];
        for (int k = 1; k <= 16; k++) terms[k - 1] = 2.0 * Math.sin(k * PI * u) * Math.exp(-Math.pow(k * PI, 2) * tau) / (k * PI);
        return right + (left - right) * (1.0 - u - Groundwater.fsum(terms));
    }

    private static String escape(String content) {
        return content.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\"", "&quot;");
    }

    private static String join(double[] values) {
        StringBuilder out = new StringBuilder();
        for (int i = 0; i < values.length; i++) out.append(i > 0 ? " " : "").append(text(values[i]));
        return out.toString();
    }

    /**
     * Write the positive-time model profiles of a solved case to an SVG file.
     * Promises:
     * - writeSvg writes the positive-time profiles with labeled exact overlays.
     */
    public static void writeSvg(CaseData model, Groundwater.Solution solution, Path path) {
        final double length = model.lengthM, diffusivity = model.thicknessM * model.kLeftMDay / model.storativity;
        final boolean reference = model.leftIsHead && model.rightIsHead && model.rightValue == model.initialHeadM
                && model.kLeftMDay == model.kRightMDay && model.rechargeMDay == 0.0 && model.wellExtractionM2Day == 0.0;
        List<Curve> curves = new ArrayList<>();
        for (long step : solution.steps) {
            if (step == 0) continue;
            double time = step * model.dtDay;
            curves.add(new Curve(step, time, false, solution.xM, solution.heads.get(step)));
            if (reference && diffusivity * time / (length * length) >= 0.025) {
                double[] xs = new double[solution.xM.length + 2], hs = new double[xs.length];
                System.arraycopy(solution.xM, 0, xs, 1, solution.xM.length);
                xs[xs.length - 1] = length;
                for (int i = 0; i < xs.length; i++) hs[i] = exactHead(xs[i], length, time, diffusivity, model.leftValue, model.rightValue);
                curves.add(new Curve(step, time, true, xs, hs));
            }
        }
        if (curves.isEmpty()) throw new Groundwater.CaseError("the plot needs at least one positive output step");
        double low = Double.POSITIVE_INFINITY, high = Double.NEGATIVE_INFINITY;
        for (Curve curve : curves) for (double h : curve.heads) { low = Math.min(low, h); high = Math.max(high, h); }
        double pad = 0.05 * (high - low == 0.0 ? Math.max(Math.abs(high), 1.0) : high - low);
        final double lo = low - pad, hi = high + pad;
        final double left = 82.0, top = 42.0, width = 526.0, height = 300.0, bottom = top + height, legend = bottom + 84.0;
        java.util.function.DoubleUnaryOperator sx = x -> left + width * x / length;
        java.util.function.DoubleUnaryOperator sy = h -> top + height * (hi - h) / (hi - lo);
        List<String> out = new ArrayList<>();
        out.add("<title>" + escape("Groundwater head profiles, " + model.id) + "</title>");
        out.add("<rect width=\"100%\" height=\"100%\" fill=\"white\"/>");
        for (int index = 0; index <= 4; index++) {
            double fraction = index / 4.0, value = lo + (hi - lo) * fraction;
            out.add(line(left, sy.applyAsDouble(value), left + width, sy.applyAsDouble(value), "#e2e8f0", ""));
            out.add(label(left - 9.0, sy.applyAsDouble(value) + 4.0, shown(value, 3), " text-anchor=\"end\""));
            out.add(label(sx.applyAsDouble(length * fraction), bottom + 19.0, shown(length * fraction, 3), " text-anchor=\"middle\""));
        }
        out.add(line(left, top, left, bottom, "#334155", ""));
        out.add(line(left, bottom, left + width, bottom, "#334155", ""));
        out.add(label(345.0, bottom + 44.0, "Distance (m)", " text-anchor=\"middle\""));
        out.add(label(24.0, 192.0, "Head (m)", " transform=\"rotate(-90 24 192)\" text-anchor=\"middle\""));
        out.add(label(left, legend - 20.0, "Time (days)", " font-weight=\"bold\""));
        String[] palette = {"#1251a0", "#a84515", "#137354", "#7e3987", "#57530d"};
        Map<Long, String> colors = new LinkedHashMap<>();
        for (int index = 0; index < curves.size(); index++) {
            Curve curve = curves.get(index);
            String color = colors.computeIfAbsent(curve.step, key -> palette[colors.size() % 5]);
            String name = (curve.exact ? "Exact" : "Model") + ", " + shown(curve.time, 6) + " days";
            double row = legend + 23.0 * index;
            StringBuilder points = new StringBuilder();
            for (int i = 0; i < curve.xs.length; i++)
                points.append(i > 0 ? " " : "").append(shown(sx.applyAsDouble(curve.xs[i]), 12)).append(',').append(shown(sy.applyAsDouble(curve.heads[i]), 12));
            String dash = curve.exact ? " stroke-dasharray=\"6 4\"" : "";
            out.add("<polyline points=\"" + points + "\" fill=\"none\" stroke=\"" + color + "\" stroke-width=\"2\"" + dash
                    + " data-kind=\"" + (curve.exact ? "exact" : "model") + "\" data-step=\"" + curve.step + "\" data-time-day=\""
                    + text(curve.time) + "\" data-x-m=\"" + join(curve.xs) + "\" data-head-m=\"" + join(curve.heads) + "\"><title>"
                    + escape(name) + "</title></polyline>");
            out.add(line(left, row - 4.0, left + 26.0, row - 4.0, color, dash));
            out.add(label(left + 36.0, row, name, ""));
        }
        StringBuilder file = new StringBuilder("<?xml version=\"1.0\" encoding=\"utf-8\"?>\n<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 650 "
                + text(legend + 24.0 * curves.size())
                + "\" font-family=\"sans-serif\" font-size=\"13\" role=\"img\" aria-label=\"Groundwater head profiles\">\n");
        for (String item : out) file.append(item).append('\n');
        file.append("</svg>\n");
        write(path, file.toString());
    }

    private static String line(double x0, double y0, double x1, double y1, String color, String extra) {
        return "<line x1=\"" + text(x0) + "\" y1=\"" + text(y0) + "\" x2=\"" + text(x1) + "\" y2=\"" + text(y1) + "\" stroke=\"" + color + "\""
                + extra + "/>";
    }

    private static String label(double x, double y, String content, String attributes) {
        return "<text x=\"" + text(x) + "\" y=\"" + text(y) + "\"" + attributes + ">" + escape(content) + "</text>";
    }
}
