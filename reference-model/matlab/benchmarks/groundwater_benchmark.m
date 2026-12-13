% SPDX-License-Identifier: MIT
function report = groundwater_benchmark(caseFile)
%GROUNDWATER_BENCHMARK Time and check the two warmed solves from SPEC.md.
% Promises:
% - Check the per-step budget, the midpoint-adjacent head and two measures of
%   stored water for each workload, outside the timed region.
% - Report five wall times, their median and range, the median time of each solver phase
%   (setup, steps, balance), runtime and supplied host metadata.
suite = jsondecode(fileread(caseFile));
expectedIds = {'bench-small', 'bench-large'};
assert(isequal({suite.cases.id}, expectedIds) && suite.warmups == 1 && suite.repetitions == 5, ...
    'groundwater:BenchmarkSchedule', 'Expected the two workloads and the frozen run schedule.');
exactHeads = [0.266529629940, 0.263696260131];
headLimits = [0.005, 0.0015];
volumeLimits = [0.0004, 0.00012];
exactVolume = 0.0436176191392;
[~, ~, headColumn, budgetColumn] = groundwater_columns;

fprintf('MATLAB %s (%s)\n', version, computer);
fprintf('Cairn revision: %s\nHardware: %s\nOS: %s\n', ...
    getenv('GROUNDWATER_SOURCE_REVISION'), getenv('GROUNDWATER_HARDWARE'), getenv('GROUNDWATER_OS'));
report = struct([]);
for workload = 1:numel(suite.cases)
    model = suite.cases(workload);
    for warmup = 1:suite.warmups
        groundwater_solve(model);
    end

    seconds = zeros(1, suite.repetitions);
    phases = zeros(suite.repetitions, 3);
    for repetition = 1:suite.repetitions
        started = tic;
        [heads, budget, phaseSeconds] = groundwater_solve(model);
        seconds(repetition) = toc(started);
        phases(repetition, :) = [phaseSeconds.setup, phaseSeconds.steps, phaseSeconds.balance];

        rates = budget(:, budgetColumn.left_in_m2_day:budgetColumn.storage_m2_day);
        residual = max(abs(budget(:, budgetColumn.residual_m2_day)) ./ max(1, sum(abs(rates), 2)));
        assert(residual <= 1e-9, 'groundwater:BenchmarkBalance', ...
            '%s budget exceeds the per-step residual limit.', model.id);
        final = heads(heads(:, headColumn.step) == model.steps, headColumn.head_m);
        midpointHead = final(model.cells / 2);
        assert(abs(midpointHead - exactHeads(workload)) <= headLimits(workload), ...
            'groundwater:BenchmarkHead', '%s midpoint-adjacent head exceeds the limit.', model.id);
        stored = model.storativity * (model.length_m / model.cells) * sum(final - model.initial_head_m);
        netRate = sum(rates(:, 1:3), 2) - rates(:, 4);
        net = model.dt_day * sum(netRate);
        balanceLimit = 1e-9 * max(1, model.dt_day * sum(abs(rates(:, 1:4)), 'all'));
        assert(abs(stored - net) <= balanceLimit && ...
            all(abs([stored, net] - exactVolume) <= volumeLimits(workload)), ...
            'groundwater:BenchmarkStorage', '%s integrated water balance exceeds the limit.', model.id);
    end

    report(workload).id = model.id;
    report(workload).seconds = seconds;
    report(workload).median_s = median(seconds);
    report(workload).min_s = min(seconds);
    report(workload).max_s = max(seconds);
    phaseMedians = median(phases, 1);
    report(workload).phase_median_s = struct('setup', phaseMedians(1), 'steps', phaseMedians(2), ...
        'balance', phaseMedians(3));
    report(workload).head_m = midpointHead;
    report(workload).stored_m2 = stored;
    report(workload).net_m2 = net;
    report(workload).max_scaled_residual = residual;
    fprintf('%s (%d cells x %d steps; %d warm-up, %d timed)\n', ...
        model.id, model.cells, model.steps, suite.warmups, suite.repetitions);
    fprintf('  Wall times (s): %s\n', strtrim(sprintf('%.9f ', seconds)));
    fprintf('  Median / min / max (s): %.9f / %.9f / %.9f\n', ...
        report(workload).median_s, report(workload).min_s, report(workload).max_s);
    fprintf('  Phase medians, setup / steps / balance (s): %.9f / %.9f / %.9f\n', phaseMedians);
    fprintf('  Head (m): %.12f; stored and net input (m^2): %.12f %.12f; scaled residual: %.3g\n', ...
        midpointHead, stored, net, residual);
end
end
