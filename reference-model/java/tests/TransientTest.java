// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Guards:
// - src/Groundwater.java::Groundwater.solve
// - src/Groundwater.java::Groundwater.invalid
// - src/Groundwater.java::Groundwater.magnitudes
// - src/Groundwater.java::Groundwater.positive
// - src/Groundwater.java::Groundwater.withinBalance
// - src/Groundwater.java::Groundwater.fsum
// - cases/verification/refinement.json
// Whole-file guard reasons:
// cases/verification/refinement.json — document
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class TransientTest {
    private static double exact(double x) {
        double[] terms = new double[16];
        for (int k = 1; k <= 16; k++) terms[k - 1] = 2.0 * Math.sin(k * Math.PI * x) * Math.exp(-Math.pow(k * Math.PI, 2) * 0.1) / (k * Math.PI);
        return 1.0 - x - Groundwater.fsum(terms);
    }

    private static double[] study(String name, double[] expected, double low, double high) {
        double[] errors = new double[3];
        for (int trial = 0; trial < 3; trial++) {
            CaseData model = SetupGroundwater.loadStudyCase("verification/refinement.json", name, trial);
            assertEquals(name + "-" + (4 << trial), model.id);
            assertTrue(Math.abs(model.steps * model.dtDay - 0.1) <= 1e-12, "the study ends at 0.1 day");
            Groundwater.Solution solution = Groundwater.solve(model);
            double[] heads = solution.heads.get(model.steps);
            assertEquals(model.cells, heads.length);
            double worst = 0.0;
            for (int i = 0; i < heads.length; i++) worst = Math.max(worst, Math.abs(heads[i] - exact(solution.xM[i])));
            assertTrue(Math.abs(worst - expected[trial]) <= 0.02 * expected[trial], "the error is within 2% of its prediction");
            SetupGroundwater.balance(model, solution);
            errors[trial] = worst;
        }
        for (int i = 0; i < 2; i++) assertTrue(low <= errors[i] / errors[i + 1] && errors[i] / errors[i + 1] <= high, "the ratio lies in its band");
        return errors;
    }

    @Test
    void space4816() {
        double[] errors = study("space", new double[] {0.0224828, 0.00530547, 0.00136912}, 3.5, 4.6);
        assertTrue(errors[2] > 0.001, "the finest spatial error is above round-off");
    }

    @Test
    void time4816() { study("time", new double[] {0.0352781, 0.0178109, 0.00894935}, 1.8, 2.2); }
}
