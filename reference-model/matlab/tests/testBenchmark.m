% SPDX-License-Identifier: MIT
function tests = testBenchmark
% Guards:
% - benchmarks/groundwater_benchmark.m
% - src/groundwater_solve.m
% - src/groundwater_columns.m
% - cases/benchmark.json
% - tests/private/groundwater_test_case_path.m
% Whole-file guard reasons:
% - The benchmark, solve, frozen workload cases and case lookup define this run.
tests = functiontests(localfunctions);
end

function testSmallAndLargeWorkloads(testCase)
report = groundwater_benchmark(groundwater_test_case_path('benchmark.json'));
testCase.verifyEqual({report.id}, {'bench-small', 'bench-large'});
for workload = report
    testCase.verifyNumElements(workload.seconds, 5);
    testCase.verifyTrue(all(isfinite(workload.seconds)));
    testCase.verifyGreaterThan(workload.seconds, zeros(1, 5));
    testCase.verifyEqual(workload.median_s, median(workload.seconds));
    testCase.verifyEqual(workload.min_s, min(workload.seconds));
    testCase.verifyEqual(workload.max_s, max(workload.seconds));
end
end
