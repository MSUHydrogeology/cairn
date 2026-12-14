// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Promises:
// - Run one JUnit 5 test class through JUnit's launcher and write the report in the line form native.parse_lines
//   reads, to the path in CAIRN_REPORT: commit, runtime (java.home and java.version), file, a plan line for every
//   test before any runs, one case line per test and a closing end line.
// - Set the system property cairn.source to the absolute path of the test source, so a test finds its copy's folders.
// - Refuse a class whose code source is not the build folder given as the first argument.
// - A successful test is passed, a failed one failed, and an aborted or skipped one incomplete, with a skip line: a
//   skipped (disabled) test's reason at its mark, an aborted one's message at the test class's first stack line.
import java.io.IOException;
import java.io.PrintWriter;
import java.net.URISyntaxException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.Map;
import java.util.Set;
import org.junit.platform.engine.TestExecutionResult;
import org.junit.platform.engine.support.descriptor.MethodSource;
import org.junit.platform.launcher.Launcher;
import org.junit.platform.launcher.TestExecutionListener;
import org.junit.platform.launcher.TestIdentifier;
import org.junit.platform.launcher.TestPlan;
import org.junit.platform.launcher.core.LauncherDiscoveryRequestBuilder;
import org.junit.platform.launcher.core.LauncherFactory;
import static org.junit.platform.engine.discovery.DiscoverySelectors.selectClass;

public final class CairnJUnitDriver {
    private static PrintWriter out;
    private static String file;

    private static void line(String... fields) {
        out.println(String.join("\t", fields));
        out.flush();
    }

    private static String reason(String text) {
        String clean = text == null ? "" : text.replaceAll("[\\p{C}\\p{Z}]+", " ").trim();
        return clean.isEmpty() ? "-" : clean;
    }

    /** The first line of the test class (or a class nested in it) in an abort's stack, or "-". */
    private static String where(Throwable error, Class<?> test) {
        for (StackTraceElement frame : error.getStackTrace()) {
            String name = frame.getClassName();
            if ((name.equals(test.getName()) || name.startsWith(test.getName() + "$")) && frame.getLineNumber() > 0) {
                return String.valueOf(frame.getLineNumber());
            }
        }
        return "-";
    }

    private static String caseName(TestIdentifier id) {
        return id.getSource().filter(MethodSource.class::isInstance).map(s -> ((MethodSource) s).getMethodName())
                .orElse(id.getDisplayName());
    }

    /** Arguments: build folder, class name, tracked test path, absolute source path. */
    public static void main(String[] args) throws IOException, ClassNotFoundException, URISyntaxException {
        if (args.length != 4) {
            System.err.println("usage: CairnJUnitDriver build class tracked source");
            System.exit(2);
        }
        Class<?> test = Class.forName(args[1]);
        Path source = Path.of(test.getProtectionDomain().getCodeSource().getLocation().toURI()).toRealPath();
        if (!source.equals(Path.of(args[0]).toRealPath())) {
            System.err.println("the test class was not loaded from the build folder");
            System.exit(2);
        }
        file = args[2];
        System.setProperty("cairn.source", args[3]);
        String path = System.getenv("CAIRN_REPORT");
        out = new PrintWriter(path == null || path.isEmpty() ? java.io.Writer.nullWriter()
                : Files.newBufferedWriter(Path.of(path)));
        line("commit", System.getenv().getOrDefault("CAIRN_COMMIT", "none"));
        line("runtime", System.getProperty("java.home"), System.getProperty("java.version"));
        line("file", file, args[3]);
        Launcher launcher = LauncherFactory.create();
        TestPlan plan = launcher.discover(LauncherDiscoveryRequestBuilder.request().selectors(selectClass(test)).build());
        Set<String> planned = new LinkedHashSet<>();
        plan.getRoots().forEach(root -> plan.getDescendants(root).stream().filter(TestIdentifier::isTest)
                .forEach(id -> planned.add(caseName(id))));
        for (String name : planned) line("plan", file, name);
        Map<String, Long> started = new LinkedHashMap<>();
        boolean[] failed = {false};
        launcher.execute(plan, new TestExecutionListener() {
            @Override
            public void executionStarted(TestIdentifier id) {
                if (id.isTest()) started.put(caseName(id), System.nanoTime());
            }

            @Override
            public void executionSkipped(TestIdentifier id, String reason) {
                if (id.isTest()) {
                    line("case", file, caseName(id), "incomplete", "0");
                    // A condition annotation's reason reads "<condition> ==> <reason>"; keep the author's reason.
                    line("skip", file, caseName(id), "skipped", reason(reason == null ? null
                            : reason.replaceFirst("(?s)^.*? ==> ", "")), "mark");
                }
            }

            @Override
            public void executionFinished(TestIdentifier id, TestExecutionResult result) {
                if (!id.isTest()) return;
                long begin = started.getOrDefault(caseName(id), System.nanoTime());
                String outcome = result.getStatus() == TestExecutionResult.Status.SUCCESSFUL ? "passed"
                        : result.getStatus() == TestExecutionResult.Status.FAILED ? "failed" : "incomplete";
                if (outcome.equals("failed")) {
                    failed[0] = true;
                    result.getThrowable().ifPresent(error -> System.err.println("FAIL " + caseName(id) + ": " + error));
                }
                line("case", file, caseName(id), outcome, String.format("%.9f", (System.nanoTime() - begin) / 1e9));
                if (outcome.equals("incomplete")) {
                    Throwable error = result.getThrowable().orElse(null);
                    String message = error == null || error.getMessage() == null ? null
                            : error.getMessage().replaceFirst("^Assumption failed: ", "");  // JUnit's own prefix
                    line("skip", file, caseName(id), "skipped", reason(message),
                            error == null ? "-" : where(error, test));
                }
            }
        });
        line("end");
        out.close();
        System.exit(failed[0] ? 1 : 0);
    }
}
