% SPDX-License-Identifier: MIT
function [heads, budget, phaseSeconds] = groundwater_solve(model)
%GROUNDWATER_SOLVE Advance a confined aquifer by backward Euler.
% Promises:
% - Accept a case struct with the geometry, sources and boundary data in SPEC.md.
% - Use the two half-cell resistances at each face and pump from one cell.
% - Return every requested head profile and one signed water budget per step, as
%   tables whose variables are the heads.csv and budget.csv columns of SPEC.md.
% - Refuse a case whose final time (steps times dt_day) is not finite, and any other invalid field.
% - Enforce per-step and integrated water-balance limits before returning.
% - Give the wall time of setup, stepping and the balance checks in phaseSeconds.
arguments
    model (1, 1) struct
end
started = tic;

validateattributes(model.cells, {'double'}, {'scalar', 'real', 'finite', 'integer', '>=', 2});
validateattributes(model.steps, {'double'}, {'scalar', 'real', 'finite', 'integer', 'positive'});
positiveFields = {'length_m', 'thickness_m', 'storativity', 'k_left_m_day', ...
    'k_right_m_day', 'dt_day'};
for name = positiveFields
    validateattributes(model.(name{1}), {'double'}, {'scalar', 'real', 'finite', 'positive'});
end
assert(isfinite(model.steps * model.dt_day), 'groundwater:FinalTime', ...
    'The final time (steps times dt_day) must be finite.');
finiteFields = {'interface_m', 'initial_head_m', 'recharge_m_day'};
for name = finiteFields
    validateattributes(model.(name{1}), {'double'}, {'scalar', 'real', 'finite'});
end
assert((ischar(model.id) && isrow(model.id) && ~isempty(model.id)) || ...
    (isstring(model.id) && isscalar(model.id) && ~ismissing(model.id) && strlength(model.id) > 0), ...
    'groundwater:CaseId', 'The case id must be a nonempty name.');
validateattributes(model.well.x_m, {'double'}, {'scalar', 'real', 'finite', '>=', 0, '<=', model.length_m});
validateattributes(model.well.extraction_m2_day, {'double'}, {'scalar', 'real', 'finite', 'nonnegative'});
validateattributes(model.output_steps, {'double'}, ...
    {'vector', 'nonempty', 'real', 'finite', 'integer', '>=', 0, '<=', model.steps});
requested = model.output_steps(:);
assert(all(diff(requested) > 0), 'groundwater:OutputSteps', ...
    'Output steps must be strictly increasing.');

n = model.cells;
d = model.length_m / n;
centers = ((1:n)' - 0.5) * d;
face = model.interface_m / d;
split = round(face);
assert(split >= 1 && split < n && abs(face - split) <= 64 * eps * n, ...
    'groundwater:Interface', 'The conductivity interface must lie on an interior cell face.');

transmissivity = model.thickness_m * [repmat(model.k_left_m_day, split, 1); ...
    repmat(model.k_right_m_day, n - split, 1)];
conductance = 1 ./ (d ./ (2 * transmissivity(1:end-1)) + d ./ (2 * transmissivity(2:end)));
[leftG, leftSource] = boundary_terms(model.left, transmissivity(1), d);
[rightG, rightSource] = boundary_terms(model.right, transmissivity(end), d);
storageCoefficient = model.storativity * d / model.dt_day;

diagonal = storageCoefficient + [0; conductance] + [conductance; 0];
diagonal(1) = diagonal(1) + leftG;
diagonal(end) = diagonal(end) + rightG;
upper = sparse(1:n-1, 2:n, -conductance, n, n);
% The matrix is symmetric positive definite by construction, so skip the per-solve condition estimate.
system = decomposition(spdiags(diagonal, 0, n, n) + upper + upper.', 'chol', 'CheckCondition', false);

wellCoordinate = (model.well.x_m / model.length_m) * n;
nearestFace = round(wellCoordinate);
if nearestFace > 0 && nearestFace < n && ...
        abs(wellCoordinate - nearestFace) <= 8 * eps * max(1, abs(wellCoordinate))
    wellCoordinate = nearestFace;
end
wellCell = min(n, floor(wellCoordinate) + 1);
pumping = model.well.extraction_m2_day;
recharge = model.recharge_m_day * model.length_m;
source = repmat(model.recharge_m_day * d, n, 1);
source(wellCell) = source(wellCell) - pumping;
source(1) = source(1) + leftSource;
source(end) = source(end) + rightSource;

setupSeconds = toc(started);
stepping = tic;
head = repmat(model.initial_head_m, n, 1);
snapshots = zeros(n, numel(requested));
outputIndex = 1;
if requested(1) == 0
    snapshots(:, 1) = head;
    outputIndex = 2;
end
rates = zeros(model.steps, 6);
for step = 1:model.steps
    nextHead = system \ (storageCoefficient * head + source);
    leftIn = end_inflow(model.left, leftG, nextHead(1));
    rightIn = end_inflow(model.right, rightG, nextHead(end));
    storage = storageCoefficient * sum(nextHead - head);
    rates(step, 1:5) = [leftIn, rightIn, recharge, pumping, storage];
    head = nextHead;

    if outputIndex <= numel(requested) && step == requested(outputIndex)
        snapshots(:, outputIndex) = head;
        outputIndex = outputIndex + 1;
    end
end

stepSeconds = toc(stepping);
checking = tic;
rates(:, 6) = rates(:, 1) + rates(:, 2) + rates(:, 3) - rates(:, 4) - rates(:, 5);
rateScale = max(1, sum(abs(rates(:, 1:5)), 2));
assert(all(abs(rates(:, 6)) <= 1e-9 * rateScale), ...
    'groundwater:StepBalance', 'A step exceeds the water-balance residual limit.');
externalRates = rates(:, 1:4);
netVolume = model.dt_day * sum(sum(externalRates(:, 1:3), 2) - externalRates(:, 4));
storageChange = model.storativity * d * sum(head - model.initial_head_m);
volumeScale = max(1, model.dt_day * sum(abs(externalRates), 'all'));
assert(abs(storageChange - netVolume) <= 1e-9 * volumeScale, ...
    'groundwater:IntegratedBalance', 'The simulation exceeds the integrated water-balance limit.');

phaseSeconds = struct('setup', setupSeconds, 'steps', stepSeconds, 'balance', toc(checking));

step = repelem(requested, n, 1);
heads = table(step, step * model.dt_day, repmat(centers, numel(requested), 1), snapshots(:), ...
    'VariableNames', ["step", "time_day", "x_m", "head_m"]);
step = (1:model.steps)';
budget = [table(step, step * model.dt_day, 'VariableNames', ["step", "time_day"]), ...
    array2table(rates, 'VariableNames', ["left_in_m2_day", "right_in_m2_day", "recharge_m2_day", ...
    "well_out_m2_day", "storage_m2_day", "residual_m2_day"])];
assert(all(isfinite(snapshots), 'all') && all(isfinite(rates), 'all'), ...
    'groundwater:NonfiniteOutput', 'The simulation did not produce finite outputs.');
end

function [conductance, source] = boundary_terms(boundary, transmissivity, d)
validateattributes(boundary.value, {'double'}, {'scalar', 'real', 'finite'});
switch boundary.kind
    case 'head'
        conductance = 2 * transmissivity / d;
        source = conductance * boundary.value;
    case 'inflow'
        conductance = 0;
        source = boundary.value;
    otherwise
        error('groundwater:BoundaryKind', 'Boundary kind must be head or inflow.');
end
end

function inflow = end_inflow(boundary, conductance, head)
if strcmp(boundary.kind, 'head')
    inflow = (boundary.value - head) * conductance;
else
    inflow = boundary.value;
end
end
