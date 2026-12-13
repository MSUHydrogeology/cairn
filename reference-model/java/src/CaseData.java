// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
import com.google.gson.Strictness;
import com.google.gson.stream.JsonReader;
import com.google.gson.stream.JsonToken;
import java.io.IOException;
import java.io.Reader;
import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * Promises:
 * - CaseData holds the fields of one SPEC.md case.
 */
public final class CaseData {
    /**
     * A case file that is unreadable or outside the closed schema.
     * Promises:
     * - IoError carries the reason a case file is unreadable or outside the closed schema.
     */
    public static final class IoError extends RuntimeException {
        private IoError(String message) { super(message); }
    }

    public String id;
    public double lengthM, thicknessM, storativity, interfaceM, kLeftMDay, kRightMDay, initialHeadM;
    public long cells, steps;
    public boolean leftIsHead, rightIsHead;
    public double leftValue, rightValue, rechargeMDay, wellXM, wellExtractionM2Day, dtDay;
    public long[] outputSteps;

    /**
     * Promises:
     * - copy returns an independent copy of the case, output steps included.
     */
    public CaseData copy() {
        CaseData other = new CaseData();
        other.id = id;
        other.lengthM = lengthM; other.thicknessM = thicknessM; other.storativity = storativity; other.interfaceM = interfaceM;
        other.kLeftMDay = kLeftMDay; other.kRightMDay = kRightMDay; other.initialHeadM = initialHeadM;
        other.cells = cells; other.steps = steps;
        other.leftIsHead = leftIsHead; other.rightIsHead = rightIsHead; other.leftValue = leftValue; other.rightValue = rightValue;
        other.rechargeMDay = rechargeMDay; other.wellXM = wellXM; other.wellExtractionM2Day = wellExtractionM2Day; other.dtDay = dtDay;
        other.outputSteps = outputSteps.clone();
        return other;
    }

    private static final Set<String> NAMES = Set.of("id", "length_m", "cells", "thickness_m", "storativity", "interface_m",
            "k_left_m_day", "k_right_m_day", "initial_head_m", "left", "right", "recharge_m_day", "well", "dt_day", "steps",
            "output_steps");
    private static final Set<String> FILE_NAMES = Set.of("space", "time", "cases", "warmups", "repetitions");

    /** A JSON number, kept as its text until a field asks for a double or a whole number. */
    private static final class Num {
        final String text;
        Num(String text) { this.text = text; }
    }

    private static Object value(JsonReader in, int depth) throws IOException {
        if (depth > 16) throw new IoError("the JSON nests too deeply");
        JsonToken token = in.peek();
        switch (token) {
            case BEGIN_OBJECT: {
                Map<String, Object> object = new LinkedHashMap<>();
                in.beginObject();
                while (in.hasNext()) {
                    String key = in.nextName();
                    if (object.containsKey(key)) throw new IoError("the field " + key + " is repeated");
                    object.put(key, value(in, depth + 1));
                }
                in.endObject();
                return object;
            }
            case BEGIN_ARRAY: {
                List<Object> list = new ArrayList<>();
                in.beginArray();
                while (in.hasNext()) list.add(value(in, depth + 1));
                in.endArray();
                return list;
            }
            case STRING: return in.nextString();
            case NUMBER: return new Num(in.nextString());
            case BOOLEAN: return in.nextBoolean();
            default: in.nextNull(); return null;
        }
    }

    private static Object parse(Path path) {
        try (Reader reader = Files.newBufferedReader(path, StandardCharsets.UTF_8); JsonReader in = new JsonReader(reader)) {
            in.setStrictness(Strictness.STRICT);
            Object found = value(in, 0);
            if (in.peek() != JsonToken.END_DOCUMENT) throw new IoError("text follows the JSON value");
            return found;
        } catch (IoError error) {
            throw new IoError(path + ": " + error.getMessage());
        } catch (IOException | RuntimeException error) {
            throw new IoError(path + ": " + (Files.isReadable(path) ? "is not valid JSON" : "cannot be read"));
        }
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> object(Object node, Set<String> names, boolean required, String what) {
        if (!(node instanceof Map)) throw new IoError(what + " must be a JSON object");
        Map<String, Object> map = (Map<String, Object>) node;
        for (String key : map.keySet()) if (!names.contains(key)) throw new IoError(what + " holds the unknown field " + key);
        if (required) for (String name : names) if (!map.containsKey(name)) throw new IoError(name + " is required in " + what);
        return map;
    }

    private static double number(Map<String, Object> map, String key) {
        if (map.get(key) instanceof Num) {
            double v = Double.parseDouble(((Num) map.get(key)).text);
            if (Double.isFinite(v)) return v;
        }
        throw new IoError(key + " must be a finite number");
    }

    private static long whole(Map<String, Object> map, String key) {
        double v = number(map, key);
        if (v != Math.floor(v) || Math.abs(v) > 9e15) throw new IoError(key + " must be a whole number");
        return new BigDecimal(((Num) map.get(key)).text).longValue();
    }

    @SuppressWarnings("unchecked")
    private static CaseData convert(Object node) {
        Map<String, Object> map = object(node, NAMES, true, "the case");
        CaseData c = new CaseData();
        if (!(map.get("id") instanceof String) || ((String) map.get("id")).length() >= 64) throw new IoError("id must be a string of under 64 bytes");
        c.id = (String) map.get("id");
        c.lengthM = number(map, "length_m");
        c.cells = whole(map, "cells");
        c.thicknessM = number(map, "thickness_m");
        c.storativity = number(map, "storativity");
        c.interfaceM = number(map, "interface_m");
        c.kLeftMDay = number(map, "k_left_m_day");
        c.kRightMDay = number(map, "k_right_m_day");
        c.initialHeadM = number(map, "initial_head_m");
        for (String side : new String[] {"left", "right"}) {
            Map<String, Object> boundary = object(map.get(side), Set.of("kind", "value"), true, side);
            Object kind = boundary.get("kind");
            if (!"head".equals(kind) && !"inflow".equals(kind)) throw new IoError(side + ".kind must be head or inflow");
            double v = number(boundary, "value");
            if (side.equals("left")) { c.leftIsHead = "head".equals(kind); c.leftValue = v; }
            else { c.rightIsHead = "head".equals(kind); c.rightValue = v; }
        }
        c.rechargeMDay = number(map, "recharge_m_day");
        Map<String, Object> well = object(map.get("well"), Set.of("x_m", "extraction_m2_day"), true, "well");
        c.wellXM = number(well, "x_m");
        c.wellExtractionM2Day = number(well, "extraction_m2_day");
        c.dtDay = number(map, "dt_day");
        c.steps = whole(map, "steps");
        if (!(map.get("output_steps") instanceof List) || ((List<?>) map.get("output_steps")).size() > 256) throw new IoError("output_steps must be an array of at most 256 steps");
        List<?> list = (List<?>) map.get("output_steps");
        c.outputSteps = new long[list.size()];
        for (int i = 0; i < list.size(); i++) {
            Map<String, Object> holder = new LinkedHashMap<>();
            holder.put("output_steps", list.get(i));
            double v = holder.get("output_steps") instanceof Num ? number(holder, "output_steps") : -1.0;
            if (v < 0 || v != Math.floor(v) || v > 9e15) throw new IoError("output_steps must hold whole numbers");
            c.outputSteps[i] = (long) v;
        }
        return c;
    }

    @SuppressWarnings("unchecked")
    private static List<Object> list(Path path, String key) {
        Object root = parse(path);
        if (!(root instanceof Map)) throw new IoError(path + ": the file is not a JSON object");
        Map<String, Object> map = object(root, FILE_NAMES, false, "the file");
        if (!(map.get(key) instanceof List)) throw new IoError(key + " must be an array of cases");
        return (List<Object>) map.get(key);
    }

    /**
     * Read the file as one case.
     * Promises:
     * - read parses a case file with Gson's JsonReader in strict mode and refuses anything outside the closed schema
     *   of SPEC.md: an unknown, missing or repeated field, a wrong type, a nonfinite or non-whole number.
     */
    public static CaseData read(Path path) { return convert(parse(path)); }

    /**
     * Read case {@code index} (zero-based) of the array {@code key} of a study or workload file.
     * Promises:
     * - readAt parses a case file with Gson's JsonReader in strict mode and refuses anything outside the closed
     *   schema of SPEC.md: an unknown, missing or repeated field, a wrong type, a nonfinite or non-whole number.
     */
    public static CaseData readAt(Path path, String key, int index) {
        List<Object> found = list(path, key);
        if (index < 0 || index >= found.size()) throw new IoError(key + " has no case " + index);
        return convert(found.get(index));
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
    @SuppressWarnings("unchecked")
    public static long integer(Path path, String key) {
        list(path, "cases");
        return whole((Map<String, Object>) parse(path), key);
    }
}
