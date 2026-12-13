% SPDX-License-Identifier: MIT
function tests = testBenchmark
% Guards:
% - benchmarks/groundwater_benchmark.m::groundwater_benchmark
% - benchmarks/groundwater_benchmark.m::timed_run
% - benchmarks/groundwater_benchmark.m::check
% - benchmarks/groundwater_benchmark.m::operating_system
% - src/groundwater_solve.m::groundwater_solve
% - src/groundwater_solve.m::boundary_terms
% - src/groundwater_solve.m::end_inflow
% - cases/benchmark.json
% Whole-file guard reasons:
% cases/benchmark.json — document
tests = functiontests(localfunctions);
end

function testSmallAndLargeWorkloads(testCase)
% The report fields SPEC.md lists, top level and per case.
fields = {'hardware', 'os', 'runtime', 'source_revision', 'warmups', 'repetitions', 'cases', ...
    'id', 'cells', 'steps', 'wall_seconds', 'median_seconds', 'min_seconds', 'max_seconds', ...
    'phase_median_seconds', 'setup', 'balance', 'midpoint_left_head_m', 'stored_volume_m2', ...
    'integrated_input_m2', 'max_balance_residual_m2_day'};
path = groundwater_test_case_path('benchmark.json');
workload = jsondecode(fileread(path));
text = groundwater_benchmark(path, 'test-revision', 'test-hardware');
keys = regexp(text, '"(\w+)"\s*:', 'tokens');
testCase.verifyEqual(unique(cellfun(@(key) key{1}, keys, 'UniformOutput', false)), sort(fields));
report = jsondecode(text);
testCase.verifyNotEmpty(report.hardware);
testCase.verifyNotEmpty(report.os);
testCase.verifyNotEmpty(report.runtime);
testCase.verifyEqual({report.cases.id}, {'bench-small', 'bench-large'});
for row = report.cases'
    seconds = row.wall_seconds';
    testCase.verifyNumElements(seconds, workload.repetitions);
    testCase.verifyTrue(all(isfinite(seconds)));
    testCase.verifyGreaterThan(seconds, zeros(size(seconds)));
    testCase.verifyEqual(row.min_seconds, min(seconds));
    testCase.verifyEqual(row.max_seconds, max(seconds));
    testCase.verifyTrue(row.min_seconds <= row.median_seconds && row.median_seconds <= row.max_seconds);
    testCase.verifyEqual(string(fieldnames(row.phase_median_seconds)), ["setup"; "steps"; "balance"]);
    phases = row.phase_median_seconds;
    testCase.verifyGreaterThanOrEqual([phases.setup, phases.steps, phases.balance], zeros(1, 3));
end
end
