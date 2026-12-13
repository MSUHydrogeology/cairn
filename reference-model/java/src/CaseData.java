// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
import com.google.gson.FieldNamingPolicy;
import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParseException;
import com.google.gson.Strictness;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;

/**
 * Promises:
 * - CaseData holds the fields of one SPEC.md case.
 */
public final class CaseData {
    /**
     * A case file that is unreadable or misses a required field.
     * Promises:
     * - IoError carries the reason a case file is unreadable, is not JSON or misses or mistypes a required field.
     */
    public static final class IoError extends RuntimeException {
        private IoError(String message) { super(message); }
    }

    /**
     * Promises:
     * - Boundary holds one end's condition kind ("head" or "inflow") and its value.
     */
    public static final class Boundary {
        public String kind;
        public double value;

        public boolean isHead() { return "head".equals(kind); }
    }

    /**
     * Promises:
     * - Well holds the pumping position (m) and extraction rate (m2/day).
     */
    public static final class Well {
        public double xM, extractionM2Day;
    }

    public String id;
    public double lengthM, thicknessM, storativity, interfaceM, kLeftMDay, kRightMDay, initialHeadM, rechargeMDay, dtDay;
    public long cells, steps;
    public Boundary left, right;
    public Well well;
    public long[] outputSteps;

    private static final Gson GSON = new GsonBuilder().setStrictness(Strictness.STRICT)
            .setFieldNamingPolicy(FieldNamingPolicy.LOWER_CASE_WITH_UNDERSCORES).create();
    private static final String[] NUMBERS = {"length_m", "thickness_m", "storativity", "interface_m", "k_left_m_day",
            "k_right_m_day", "initial_head_m", "recharge_m_day", "dt_day"};

    /**
     * Promises:
     * - copy returns an independent copy of the case, boundaries, well and output steps included.
     */
    public CaseData copy() { return GSON.fromJson(GSON.toJsonTree(this), CaseData.class); }

    private static boolean isNumber(JsonElement element) {
        return element != null && element.isJsonPrimitive() && element.getAsJsonPrimitive().isNumber();
    }

    private static boolean isWhole(JsonElement element) {
        if (!isNumber(element)) return false;
        double v = element.getAsDouble();
        return v == Math.floor(v) && Math.abs(v) <= 9e15;
    }

    private static JsonObject object(JsonObject parent, String key) {
        JsonElement found = parent.get(key);
        if (found == null || !found.isJsonObject()) throw new IoError(key + " is required and must be a JSON object");
        return found.getAsJsonObject();
    }

    private static void requireNumber(JsonObject parent, String key, String name) {
        if (!isNumber(parent.get(key))) throw new IoError(name + " is required and must be a JSON number");
    }

    /** Check that every SPEC.md field is present with its JSON type, then read the case with Gson. */
    private static CaseData convert(JsonElement node) {
        if (node == null || !node.isJsonObject()) throw new IoError("the case must be a JSON object");
        JsonObject c = node.getAsJsonObject();
        JsonElement id = c.get("id");
        if (id == null || !id.isJsonPrimitive() || !id.getAsJsonPrimitive().isString()) throw new IoError("id is required and must be a string");
        for (String key : NUMBERS) requireNumber(c, key, key);
        for (String key : new String[] {"cells", "steps"})
            if (!isWhole(c.get(key))) throw new IoError(key + " is required and must be a whole number");
        for (String side : new String[] {"left", "right"}) {
            JsonObject boundary = object(c, side);
            JsonElement kind = boundary.get("kind");
            if (kind == null || !("head".equals(kind.isJsonPrimitive() ? kind.getAsString() : null)
                    || "inflow".equals(kind.isJsonPrimitive() ? kind.getAsString() : null)))
                throw new IoError(side + ".kind must be head or inflow");
            requireNumber(boundary, "value", side + ".value");
        }
        JsonObject well = object(c, "well");
        requireNumber(well, "x_m", "well.x_m");
        requireNumber(well, "extraction_m2_day", "well.extraction_m2_day");
        JsonElement outputs = c.get("output_steps");
        if (outputs == null || !outputs.isJsonArray()) throw new IoError("output_steps is required and must be an array");
        for (JsonElement step : outputs.getAsJsonArray())
            if (!isWhole(step)) throw new IoError("output_steps must hold whole numbers");
        return GSON.fromJson(c, CaseData.class);
    }

    private static JsonObject parse(Path path) {
        String text;
        try {
            text = Files.readString(path, StandardCharsets.UTF_8);
        } catch (IOException error) {
            throw new IoError(path + ": cannot be read");
        }
        try {
            JsonElement root = GSON.fromJson(text, JsonElement.class);
            if (root == null || !root.isJsonObject()) throw new IoError("the file is not a JSON object");
            return root.getAsJsonObject();
        } catch (JsonParseException error) {
            throw new IoError(path + ": is not valid JSON");
        } catch (IoError error) {
            throw new IoError(path + ": " + error.getMessage());
        }
    }

    private static JsonArray list(Path path, String key) {
        JsonElement found = parse(path).get(key);
        if (found == null || !found.isJsonArray()) throw new IoError(path + ": " + key + " must be an array of cases");
        return found.getAsJsonArray();
    }

    private static CaseData convert(Path path, JsonElement node) {
        try {
            return convert(node);
        } catch (IoError error) {
            throw new IoError(path + ": " + error.getMessage());
        }
    }

    /**
     * Read the file as one case.
     * Promises:
     * - read parses a case file with Gson in strict mode and refuses a missing field, a field of the wrong JSON type
     *   (a quoted number included), a nonfinite or non-whole number and text after the JSON value.
     */
    public static CaseData read(Path path) { return convert(path, parse(path)); }

    /**
     * Read case {@code index} (zero-based) of the array {@code key} of a study or workload file.
     * Promises:
     * - readAt reads one case of a study or workload file with the same checks as read.
     */
    public static CaseData readAt(Path path, String key, int index) {
        JsonArray found = list(path, key);
        if (index < 0 || index >= found.size()) throw new IoError(key + " has no case " + index);
        return convert(path, found.get(index));
    }

    /**
     * The number of cases in the array {@code key} of the file.
     * Promises:
     * - count reads the study and workload files (the arrays space, time and cases).
     */
    public static int count(Path path, String key) { return list(path, key).size(); }

    /**
     * A whole-number field (warmups, repetitions) of a workload file.
     * Promises:
     * - integer reads the workload files (the whole numbers warmups and repetitions).
     */
    public static long integer(Path path, String key) {
        JsonElement found = parse(path).get(key);
        if (!isWhole(found)) throw new IoError(path + ": " + key + " must be a whole number");
        return found.getAsLong();
    }
}
