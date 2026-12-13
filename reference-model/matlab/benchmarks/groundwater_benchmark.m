% SPDX-License-Identifier: MIT
function text = groundwater_benchmark(caseFile, revision, hardware)
%GROUNDWATER_BENCHMARK Time fresh in-memory solves of each workload case, check every run and return the SPEC.md report as JSON text.
% Promises:
% - Solve and check every warm-up and timed run of each workload case (the per-step
%   budget, the head and two measures of stored water, outside the timed region) and
%   raise an error when a check fails.
% - Return one JSON object with exactly the SPEC.md report fields: the hardware label
%   (the machine architecture when none is given), the OS, the MATLAB runtime, the
%   revision, the schedule, and per case the wall time of every timed run, their median,
%   minimum and maximum, the median time of each solver phase (setup, steps, balance)
%   and the checked values of the last timed run.
if nargin < 3 || isempty(hardware)
    hardware = computer('arch');
end
suite = jsondecode(fileread(caseFile));
models = suite.cases;
if ~iscell(models)
    models = num2cell(models);
end
cases = cell(1, numel(models));
for workload = 1:numel(models)
    model = models{workload};
    for warmup = 1:suite.warmups
        timed_run(model);
    end
    seconds = zeros(1, suite.repetitions);
    phases = zeros(suite.repetitions, 3);
    for repetition = 1:suite.repetitions
        [seconds(repetition), phases(repetition, :), checked] = timed_run(model);
    end
    phaseMedians = median(phases, 1);
    row = struct('id', model.id, 'cells', model.cells, 'steps', model.steps, ...
        'wall_seconds', {num2cell(seconds)}, 'median_seconds', median(seconds), ...
        'min_seconds', min(seconds), 'max_seconds', max(seconds), ...
        'phase_median_seconds', struct('setup', phaseMedians(1), 'steps', phaseMedians(2), ...
        'balance', phaseMedians(3)));
    for name = fieldnames(checked)'
        row.(name{1}) = checked.(name{1});
    end
    cases{workload} = row;
end
report = struct('hardware', hardware, 'os', operating_system, 'runtime', ['MATLAB ' version], ...
    'source_revision', revision, 'warmups', suite.warmups, 'repetitions', suite.repetitions, ...
    'cases', {cases});
text = jsonencode(report, 'PrettyPrint', true);
end

function [seconds, phases, checked] = timed_run(model)
% Time one solve and check it; its arrays are released when this function returns, after the timer stopped.
started = tic;
[heads, budget, phaseSeconds] = groundwater_solve(model);
seconds = toc(started);
phases = [phaseSeconds.setup, phaseSeconds.steps, phaseSeconds.balance];
checked = check(model, heads, budget);
end

function checked = check(model, heads, budget)
switch model.id
    case 'bench-small'
        [exactHead, headLimit, volumeLimit] = deal(0.266529629940, 0.005, 0.0004);
    case 'bench-large'
        [exactHead, headLimit, volumeLimit] = deal(0.263696260131, 0.0015, 0.00012);
    otherwise
        error('groundwater:BenchmarkReference', '%s has no reference.', model.id);
end
exactVolume = 0.0436176191392;
[~, ~, headColumn, budgetColumn] = groundwater_columns;
rates = budget(:, budgetColumn.left_in_m2_day:budgetColumn.storage_m2_day);
residuals = budget(:, budgetColumn.residual_m2_day);
assert(max(abs(residuals) ./ max(1, sum(abs(rates), 2))) <= 1e-9, 'groundwater:BenchmarkBalance', ...
    '%s budget exceeds the per-step residual limit.', model.id);
final = heads(heads(:, headColumn.step) == model.steps, headColumn.head_m);
midpointHead = final(model.cells / 2);
assert(abs(midpointHead - exactHead) <= headLimit, ...
    'groundwater:BenchmarkHead', '%s midpoint-adjacent head exceeds the limit.', model.id);
stored = model.storativity * (model.length_m / model.cells) * sum(final - model.initial_head_m);
net = model.dt_day * sum(sum(rates(:, 1:3), 2) - rates(:, 4));
balanceLimit = 1e-9 * max(1, model.dt_day * sum(abs(rates(:, 1:4)), 'all'));
assert(abs(stored - net) <= balanceLimit && all(abs([stored, net] - exactVolume) <= volumeLimit), ...
    'groundwater:BenchmarkStorage', '%s integrated water balance exceeds the limit.', model.id);
checked = struct('midpoint_left_head_m', midpointHead, 'stored_volume_m2', stored, ...
    'integrated_input_m2', net, 'max_balance_residual_m2_day', max(abs(residuals)));
end

function name = operating_system
% The operating system name and release.
if ispc
    name = 'Windows';
    return
end
[status, name] = system('uname -sr');
name = strtrim(name);
if status ~= 0 || isempty(name)
    name = computer;
end
end
