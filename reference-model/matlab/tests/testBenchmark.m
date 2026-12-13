% SPDX-License-Identifier: MIT
function tests = testBenchmark
% Guards:
% - benchmarks/groundwater_benchmark.m::groundwater_benchmark
% - src/groundwater_solve.m::groundwater_solve
% - src/groundwater_solve.m::boundary_terms
% - src/groundwater_solve.m::end_inflow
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
    testCase.verifyEqual(string(fieldnames(workload.phase_median_s)), ["setup"; "steps"; "balance"]);
    phases = workload.phase_median_s;
    testCase.verifyGreaterThanOrEqual([phases.setup, phases.steps, phases.balance], zeros(1, 3));
end
end
