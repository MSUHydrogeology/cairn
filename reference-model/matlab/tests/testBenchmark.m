% SPDX-License-Identifier: MIT
function tests = testBenchmark
% Guards:
% - benchmarks/groundwater_benchmark.m::groundwater_benchmark
% - cases/benchmark.json
% Whole-file guard reasons:
% cases/benchmark.json — document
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
