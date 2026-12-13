// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

public final class Groundwater {
    private static final double EPSILON = Math.ulp(1.0);  // machine epsilon, 2^-52

    /**
     * Promises:
     * - CaseError carries the reason a case field was refused.
     */
    public static final class CaseError extends RuntimeException {
        /**
         * Promises:
         * - CaseError keeps the given reason as its message.
         */
        public CaseError(String message) { super(message); }
    }

    /**
     * Promises:
     * - BalanceError carries the step or run whose water balance failed.
     */
    public static final class BalanceError extends RuntimeException {
        private BalanceError(String message) { super(message); }
    }

    /**
     * Promises:
     * - Solution holds the cell centers, the heads at each requested step, the per-step budget and the phase times
     *   of a solved case.
     */
    public static final class Solution {
        public double[] xM;
        public long[] steps;
        public final Map<Long, double[]> heads = new TreeMap<>();
        public final List<double[]> budget = new ArrayList<>();
        /** Wall seconds of setup, the time steps and the balance checks. */
        public double setupSeconds, stepSeconds, balanceSeconds;
    }

    private Groundwater() {}

    private static boolean positive(double v) { return Double.isFinite(v) && v > 0.0; }

    private static boolean withinBalance(double error, double scale) {
        return Double.isFinite(error) && Double.isFinite(scale) && Math.abs(error) <= 1e-9 * Math.max(scale, 1.0);
    }

    private static void invalid(String message) { throw new CaseError(message); }

    /**
     * Use the SPEC.md fields of a case and return centers, requested heads and budget rates.
     * Promises:
     * - solve conserves water with backward Euler, half-cell fixed-head faces, series resistance at interfaces,
     *   inward-signed end rates and one cell extraction.
     * - The solution holds exactly the requested output steps. Each budget row has left, right, recharge, well,
     *   storage and residual rates in order.
     * - A well on a cell face goes to the right-hand cell by the SPEC.md floating-point tie rule. The right end
     *   belongs to the final cell.
     * - An invalid case field, including overflow at the final time, throws CaseError and a failed balance throws
     *   BalanceError.
     * - The solution records the wall time of setup, stepping and the balance checks.
     */
    public static Solution solve(CaseData m) {
        final long started = System.nanoTime();
        if (m.id == null || m.id.isEmpty()) invalid("id must be a nonempty string");
        if (m.cells < 2) invalid("cells must be an integer of at least 2");
        if (m.steps < 1) invalid("steps must be an integer of at least 1");
        boolean increasing = m.outputSteps.length > 0;
        for (int i = 0; i < m.outputSteps.length; i++)
            increasing = increasing && m.outputSteps[i] >= 0 && m.outputSteps[i] <= m.steps && (i == 0 || m.outputSteps[i] > m.outputSteps[i - 1]);
        if (!increasing) invalid("output_steps must be increasing integers from zero through steps");
        for (double v : new double[] {m.lengthM, m.dtDay, m.storativity, m.thicknessM, m.kLeftMDay, m.kRightMDay})
            if (!positive(v)) invalid("a length, step, storage or conductivity field must be a positive finite number");
        if (!Double.isFinite((double) m.steps * m.dtDay)) invalid("final time (steps times dt_day) must be finite");
        if (!(m.left.isHead() || "inflow".equals(m.left.kind)) || !(m.right.isHead() || "inflow".equals(m.right.kind)))
            invalid("a boundary kind must be head or inflow");
        for (double v : new double[] {m.initialHeadM, m.interfaceM, m.rechargeMDay, m.left.value, m.right.value})
            if (!Double.isFinite(v)) invalid("a head, rate or position field must be a finite number");

        final int n = (int) m.cells;
        final double width = m.lengthM / n, dt = m.dtDay;
        final double storagePerM = m.storativity * width, storage = storagePerM / dt;
        final double position = m.interfaceM / width, rounded = Math.round(position);
        if (!(0.0 < rounded && rounded < n && Math.abs(position - rounded) <= 64.0 * EPSILON * n))
            invalid("interface_m must be on an interior cell face");
        final int split = (int) rounded;
        if (!(m.well.xM >= 0.0 && m.well.xM <= m.lengthM && m.well.extractionM2Day >= 0.0 && Double.isFinite(m.well.extractionM2Day)))
            invalid("well requires x_m within the domain and nonnegative extraction");
        double coordinate = (m.well.xM / m.lengthM) * n;
        final double nearest = Math.round(coordinate);
        if (0.0 < nearest && nearest < n && Math.abs(coordinate - nearest) <= 8.0 * EPSILON * Math.max(Math.abs(coordinate), 1.0))
            coordinate = nearest;
        final int pumped = Math.min((int) Math.floor(coordinate), n - 1);

        // Each cell's transmissivity, each interior face's conductance, and the diagonal and source of the linear system.
        double[] trans = new double[n], face = new double[n - 1], diagonal = new double[n], source = new double[n];
        for (int i = 0; i < n; i++) {
            trans[i] = m.thicknessM * (i < split ? m.kLeftMDay : m.kRightMDay);
            diagonal[i] = storage;
            source[i] = m.rechargeMDay * width;
        }
        for (int i = 0; i + 1 < n; i++) {
            face[i] = 1.0 / (width / (2.0 * trans[i]) + width / (2.0 * trans[i + 1]));
            diagonal[i] += face[i];
            diagonal[i + 1] += face[i];
        }
        source[pumped] -= m.well.extractionM2Day;
        final int[] endCell = {0, n - 1};
        final boolean[] fixed = {m.left.isHead(), m.right.isHead()};
        final double[] value = {m.left.value, m.right.value};
        double[] conductance = new double[2];
        for (int side = 0; side < 2; side++) {
            conductance[side] = fixed[side] ? 2.0 * trans[endCell[side]] / width : 0.0;
            diagonal[endCell[side]] += conductance[side];
            source[endCell[side]] += fixed[side] ? conductance[side] * value[side] : value[side];
        }
        // Thomas factorization for off-diagonal entries -face, reused at every step.
        double[] factor = new double[n - 1];
        for (int i = 0; i + 1 < n; i++) {
            factor[i] = face[i] / diagonal[i];
            diagonal[i + 1] -= factor[i] * face[i];
        }

        final long stepping = System.nanoTime();
        Solution solution = new Solution();
        solution.xM = new double[n];
        for (int i = 0; i < n; i++) solution.xM[i] = (i + 0.5) * width;
        solution.steps = m.outputSteps.clone();
        java.util.Set<Long> wanted = new java.util.HashSet<>();
        for (long step : m.outputSteps) wanted.add(step);
        double[] head = new double[n], next = new double[n];
        java.util.Arrays.fill(head, m.initialHeadM);
        if (wanted.contains(0L)) solution.heads.put(0L, head.clone());
        final double recharge = m.rechargeMDay * m.lengthM, pumping = m.well.extractionM2Day;
        for (long step = 1; step <= m.steps; step++) {
            for (int i = 0; i < n; i++) next[i] = source[i] + storage * head[i];
            for (int i = 0; i + 1 < n; i++) next[i + 1] += factor[i] * next[i];
            next[n - 1] /= diagonal[n - 1];
            for (int i = n - 2; i >= 0; i--) next[i] = (next[i] + face[i] * next[i + 1]) / diagonal[i];
            double[] end = new double[2];
            for (int side = 0; side < 2; side++)
                end[side] = conductance[side] != 0.0 ? conductance[side] * (value[side] - next[endCell[side]]) : value[side];
            double change = 0.0;
            for (int i = 0; i < n; i++) change += next[i] - head[i];
            solution.budget.add(new double[] {end[0], end[1], recharge, pumping, storage * change, 0.0});
            double[] swap = head;
            head = next;
            next = swap;
            if (wanted.contains(step)) solution.heads.put(step, head.clone());
        }
        final long checking = System.nanoTime();
        double gain = 0.0, input = 0.0, scale = 0.0;
        for (int i = 0; i < n; i++) gain += head[i] - m.initialHeadM;
        for (int k = 0; k < solution.budget.size(); k++) {
            double[] row = solution.budget.get(k);
            row[5] = row[0] + row[1] + row[2] - row[3] - row[4];
            if (!withinBalance(row[5], Math.abs(row[0]) + Math.abs(row[1]) + Math.abs(row[2]) + Math.abs(row[3]) + Math.abs(row[4])))
                throw new BalanceError("water balance failed at step " + (k + 1));
            input += row[0] + row[1] + row[2] - row[3];
            scale += Math.abs(row[0]) + Math.abs(row[1]) + Math.abs(row[2]) + Math.abs(row[3]);
        }
        if (!withinBalance(storagePerM * gain - dt * input, dt * scale))
            throw new BalanceError("water balance failed over the full run");
        solution.setupSeconds = (stepping - started) / 1e9;
        solution.stepSeconds = (checking - stepping) / 1e9;
        solution.balanceSeconds = (System.nanoTime() - checking) / 1e9;
        return solution;
    }
}
