// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Guards:
// - src/Groundwater.java::Groundwater.solve
// - src/Groundwater.java::Groundwater.invalid
// - src/Groundwater.java::Groundwater.magnitudes
// - src/Groundwater.java::Groundwater.positive
// - src/Groundwater.java::Groundwater.withinBalance
// - src/Groundwater.java::Groundwater.fsum
// - cases/verification/series.json
// - cases/verification/recharge.json
// - cases/verification/mixed-pump.json
// - cases/verification/mirrored-pump.json
// Whole-file guard reasons:
// cases/verification/series.json — document
// cases/verification/recharge.json — document
// cases/verification/mixed-pump.json — document
// cases/verification/mirrored-pump.json — document
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.Arrays;
import java.util.function.DoubleUnaryOperator;
import org.junit.jupiter.api.Test;

class SteadyTest {
    private static double[] last(CaseData model, Groundwater.Solution solution) { return solution.heads.get(model.steps); }

    private static double[] slopes(double[] heads, double width) {
        double[] found = new double[heads.length - 1];
        for (int i = 0; i < found.length; i++) found[i] = (heads[i + 1] - heads[i]) / width;
        return found;
    }

    private static double[] centers(Groundwater.Solution solution, DoubleUnaryOperator f) {
        return Arrays.stream(solution.xM).map(f).toArray();
    }

    private static double[] filled(int n, double v) {
        double[] found = new double[n];
        Arrays.fill(found, v);
        return found;
    }

    private static void sameOutputs(Groundwater.Solution a, Groundwater.Solution b, double headLimit, double rateLimit) {
        for (long step : a.steps) SetupGroundwater.assertClose(a.heads.get(step), b.heads.get(step), headLimit, "the heads agree");
        for (int i = 0; i < a.budget.size(); i++) SetupGroundwater.assertClose(a.budget.get(i), b.budget.get(i), rateLimit, "the rates agree");
    }

    @Test
    void series() {
        CaseData model = SetupGroundwater.loadCase("verification/series.json");
        Groundwater.Solution solution = Groundwater.solve(model);
        double[] heads = last(model, solution);
        for (int i = 0; i < 8; i++) assertTrue(solution.xM[i] == 0.25 + 0.5 * i, "the cell centers are exact");
        double[] expected = centers(solution, x -> 4.0 - Math.min(x, 1.0) - Math.max(x - 1.0, 0.0) / 3.0);
        double headLimit = SetupGroundwater.steadyLimit(model, expected), width = SetupGroundwater.cellWidth(model);
        SetupGroundwater.assertClose(heads, expected, headLimit, "heads match the series answer");
        double[] slope = slopes(heads, width);
        SetupGroundwater.assertClose(new double[] {slope[0]}, new double[] {-1.0}, 2.0 * headLimit / width, "the left slope is -1");
        SetupGroundwater.assertClose(Arrays.copyOfRange(slope, 2, slope.length), filled(5, -1.0 / 3), 2.0 * headLimit / width, "the right slope is -1/3");
        double[] row = solution.budget.get(solution.budget.size() - 1);
        double rateLimit = SetupGroundwater.steadyLimit(model, 1.0, -1.0);
        SetupGroundwater.assertClose(new double[] {row[0], row[1]}, new double[] {1.0, -1.0}, rateLimit, "the end rates are +1 and -1");
        // The arithmetic-mean interface flux 24/23 is the known wrong answer and must fail this limit.
        assertTrue(Math.abs(24.0 / 23.0 - row[0]) > rateLimit);
        SetupGroundwater.balance(model, solution);
    }

    @Test
    void equalZones() {
        CaseData model = SetupGroundwater.loadCase("verification/series.json");
        model.kRightMDay = model.kLeftMDay;
        Groundwater.Solution solution = Groundwater.solve(model);
        double[] expected = centers(solution, x -> 4.0 - x / 2.0);
        SetupGroundwater.assertClose(last(model, solution), expected, SetupGroundwater.steadyLimit(model, expected), "the head is a straight line");
        double[] row = solution.budget.get(solution.budget.size() - 1);
        SetupGroundwater.assertClose(new double[] {row[0], row[1]}, new double[] {0.5, -0.5}, SetupGroundwater.steadyLimit(model, 0.5, -0.5), "the end rates are +1/2 and -1/2");
        SetupGroundwater.balance(model, solution);
    }

    @Test
    void recharge() {
        CaseData model = SetupGroundwater.loadCase("verification/recharge.json");
        Groundwater.Solution solution = Groundwater.solve(model);
        double offset = 0.00390625;
        double[] continuum = centers(solution, x -> 2.0 + 0.25 * x * (4.0 - x) / (2.0 * 2.0));
        double[] expected = Arrays.stream(continuum).map(c -> c + offset).toArray();
        double limit = SetupGroundwater.steadyLimit(model, expected);
        double[] heads = last(model, solution), differences = new double[heads.length];
        SetupGroundwater.assertClose(heads, expected, limit, "heads match the discrete parabola");
        for (int i = 0; i < heads.length; i++) differences[i] = heads[i] - continuum[i];
        SetupGroundwater.assertClose(differences, filled(8, offset), limit, "the discrete head sits above the continuum by the offset");
        double[] row = solution.budget.get(solution.budget.size() - 1);
        SetupGroundwater.assertClose(new double[] {row[0], row[1]}, new double[] {-0.5, -0.5}, SetupGroundwater.steadyLimit(model, -0.5, -0.5), "both ends lose 1/2");
        SetupGroundwater.balance(model, solution);
    }

    @Test
    void mixedPumpAndMirroredPump() {
        CaseData model = SetupGroundwater.loadCase("verification/mixed-pump.json"), mirror = SetupGroundwater.loadCase("verification/mirrored-pump.json");
        Groundwater.Solution solution = Groundwater.solve(model), mirrored = Groundwater.solve(mirror);
        double[] expected = centers(solution, x -> 2.0 + 0.25 * (4.0 - x) / 2.0 + (0.5 - 0.25) * Math.max(1.25 - x, 0.0) / 2.0);
        double limit = SetupGroundwater.steadyLimit(model, expected);
        double[] heads = last(model, solution);
        SetupGroundwater.assertClose(heads, expected, limit, "heads match the pumped profile");
        double[] slope = slopes(heads, SetupGroundwater.cellWidth(model));
        SetupGroundwater.assertClose(Arrays.copyOfRange(slope, 0, 2), new double[] {-0.25, -0.25}, 4.0 * limit, "the slope left of the well");
        SetupGroundwater.assertClose(Arrays.copyOfRange(slope, 2, slope.length), filled(5, -0.125), 4.0 * limit, "the slope right of the well");
        double[] end = solution.budget.get(solution.budget.size() - 1);
        SetupGroundwater.assertClose(Arrays.copyOfRange(end, 0, 5), new double[] {0.5, -0.25, 0.0, 0.25, 0.0}, SetupGroundwater.steadyLimit(model, 0.5, -0.25), "the signed rates");
        for (long step : new long[] {1L, 96L}) {
            double[] normal = solution.heads.get(step), reversed = new double[normal.length];
            for (int i = 0; i < normal.length; i++) reversed[i] = normal[normal.length - 1 - i];
            SetupGroundwater.assertClose(mirrored.heads.get(step), reversed, SetupGroundwater.steadyLimit(model, normal), "the mirror reverses the heads");
            double[] row = solution.budget.get((int) step - 1);
            double[] swapped = {row[1], row[0], row[2], row[3], row[4], row[5]};
            SetupGroundwater.assertClose(mirrored.budget.get((int) step - 1), swapped, SetupGroundwater.steadyLimit(model, row), "the mirror swaps the ends");
        }
        SetupGroundwater.balance(model, solution);
        SetupGroundwater.balance(mirror, mirrored);
    }

    @Test
    void wellFace() {
        CaseData model = SetupGroundwater.loadCase("verification/mixed-pump.json");
        Groundwater.Solution solution = Groundwater.solve(model);
        CaseData moved = model.copy();
        moved.wellXM = 1.0;
        Groundwater.Solution face = Groundwater.solve(moved);
        assertTrue(Arrays.equals(face.steps, solution.steps));
        SetupGroundwater.assertClose(face.xM, solution.xM, 1e-12, "the centers agree");
        sameOutputs(face, solution, 1e-9, 1e-8);
        SetupGroundwater.balance(moved, face);
        // Decimal faces can fall on opposite sides of their intended face in binary64.
        for (double[] v : new double[][] {{1.0, 0.3, 0.35, 0.299}, {0.2, 0.06, 0.07, 0.059}}) {
            CaseData variant = model.copy();
            variant.cells = 10;
            variant.lengthM = v[0];
            variant.interfaceM = v[0] / 2.0;
            variant.wellXM = v[1];
            Groundwater.Solution onFace = Groundwater.solve(variant);
            SetupGroundwater.balance(variant, onFace);
            variant.wellXM = v[2];
            sameOutputs(Groundwater.solve(variant), onFace, 1e-9, 1e-8);
            variant.wellXM = v[3];
            Groundwater.Solution left = Groundwater.solve(variant);
            double largest = 0.0;
            for (int i = 0; i < 10; i++) largest = Math.max(largest, Math.abs(onFace.heads.get(variant.steps)[i] - left.heads.get(variant.steps)[i]));
            assertTrue(largest > 1e-9, "a well left of the face differs");
        }
    }

    @Test
    void closedRecharge() {
        CaseData model = SetupGroundwater.loadCase("verification/recharge.json");
        model.leftIsHead = model.rightIsHead = false;
        model.leftValue = model.rightValue = 0.0;
        model.outputSteps = new long[(int) model.steps + 1];
        for (int i = 0; i < model.outputSteps.length; i++) model.outputSteps[i] = i;
        Groundwater.Solution solution = Groundwater.solve(model);
        for (long step : solution.steps) {
            double expected = 2.0 + (0.25 / 0.125) * step * model.dtDay;
            SetupGroundwater.assertClose(solution.heads.get(step), filled(8, expected), SetupGroundwater.steadyLimit(model, expected), "every cell holds H + Rt/S");
        }
        for (double[] row : solution.budget)
            SetupGroundwater.assertClose(Arrays.copyOfRange(row, 0, 5), new double[] {0.0, 0.0, 1.0, 0.0, 1.0}, SetupGroundwater.steadyLimit(model, 1.0), "the closed rates");
        SetupGroundwater.balance(model, solution);

        // At this datum the representable storage increments cannot match the source.
        CaseData huge = model.copy();
        huge.initialHeadM = Math.pow(2.0, 55);
        huge.storativity = 1.0;
        huge.outputSteps = new long[] {0, huge.steps};
        assertThrows(Groundwater.BalanceError.class, () -> Groundwater.solve(huge));
    }
}
