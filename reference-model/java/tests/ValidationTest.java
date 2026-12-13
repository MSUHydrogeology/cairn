// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Guards:
// - src/Groundwater.java::Groundwater.solve
// - src/Groundwater.java::Groundwater.invalid
// - src/Groundwater.java::Groundwater.magnitudes
// - src/Groundwater.java::Groundwater.positive
// - src/Groundwater.java::Groundwater.withinBalance
// - src/Groundwater.java::Groundwater.fsum
// - cases/validation/two-zone.json
// - cases/validation/observations.csv
// Whole-file guard reasons:
// cases/validation/two-zone.json — document
// cases/validation/observations.csv — document
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.file.Files;
import java.util.List;
import org.junit.jupiter.api.Test;

class ValidationTest {
    @Test
    void validation() throws IOException {
        CaseData model = SetupGroundwater.loadCase("validation/two-zone.json");
        Groundwater.Solution solution = Groundwater.solve(model);
        double[] heads = solution.heads.get(model.steps);
        List<String> lines = Files.readAllLines(SetupGroundwater.casePath("validation/observations.csv"));
        assertEquals("x_m,split,truth_head_m,noise_m,observed_head_m", lines.get(0));
        double sum = 0.0;
        int holdouts = 0;
        for (String line : lines.subList(1, lines.size())) {
            String[] fields = line.split(",");
            if (!fields[1].equals("holdout")) continue;
            double x = Double.parseDouble(fields[0]);
            int cell = -1;
            for (int i = 0; i < solution.xM.length; i++) if (solution.xM[i] == x) cell = i;
            assertTrue(cell >= 0, "a holdout location is a cell center");
            double difference = heads[cell] - Double.parseDouble(fields[4]);
            sum += difference * difference;
            holdouts++;
        }
        assertEquals(6, holdouts);
        double rmse = Math.sqrt(sum / Math.max(holdouts, 1));
        assertTrue(rmse <= 0.125, "the held-out error is within the acceptance limit");
        assertTrue(Math.abs(rmse - 0.0524402658411) <= 1e-9, "the held-out error matches the independent score");
        SetupGroundwater.balance(model, solution);
    }
}
