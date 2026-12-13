% SPDX-License-Identifier: MIT
function tests = testSteady
% Guards:
% - src/groundwater_solve.m::groundwater_solve
% - src/groundwater_solve.m::boundary_terms
% - src/groundwater_solve.m::end_inflow
% - cases/verification/series.json
% - cases/verification/recharge.json
% - cases/verification/mixed-pump.json
% - cases/verification/mirrored-pump.json
% Whole-file guard reasons:
% cases/verification/series.json — document
% cases/verification/recharge.json — document
% cases/verification/mixed-pump.json — document
% cases/verification/mirrored-pump.json — document
tests = functiontests(localfunctions);
end

function testSeries(testCase)
[model, heads, budget] = solve_case('series');
[~, ~, ~, col] = groundwater_columns;
[x, finalHead] = final_profile(model, heads);
testCase.verifyEqual(x, 0.25 + 0.5 * (0:7)');
expected = 4 - min(x, 1) - max(x - 1, 0) / 3;
headLimit = steady_limit(model, expected);
testCase.verifyEqual(finalHead, expected, 'AbsTol', headLimit);
slope = diff(finalHead) / (model.length_m / model.cells);
sameLeft = x(2:end) < 1;
sameRight = x(1:end-1) > 1;
slopeLimit = 2 * headLimit / (model.length_m / model.cells);
testCase.verifyEqual(slope(sameLeft), -ones(1, 1), 'AbsTol', slopeLimit);
testCase.verifyEqual(slope(sameRight), -ones(5, 1) / 3, 'AbsTol', slopeLimit);
testCase.verifyEqual(budget(end, col.left_in_m2_day:col.right_in_m2_day), [1, -1], 'AbsTol', steady_limit(model, [1, -1]));
% The arithmetic-mean interface flux 24/23 is the known wrong answer and must fail this limit.
testCase.verifyGreaterThan(abs(24 / 23 - budget(end, col.left_in_m2_day)), steady_limit(model, [1, -1]));
verify_groundwater_balance(testCase, model, heads, budget);
end

function testEqualZones(testCase)
model = load_case('series');
model.k_right_m_day = model.k_left_m_day;
[heads, budget] = groundwater_solve(model);
[~, ~, ~, col] = groundwater_columns;
[x, finalHead] = final_profile(model, heads);
expected = 4 - x / 2;
testCase.verifyEqual(finalHead, expected, 'AbsTol', steady_limit(model, expected));
testCase.verifyEqual(budget(end, col.left_in_m2_day:col.right_in_m2_day), [0.5, -0.5], 'AbsTol', steady_limit(model, [0.5, -0.5]));
verify_groundwater_balance(testCase, model, heads, budget);
end

function testRecharge(testCase)
[model, heads, budget] = solve_case('recharge');
[~, ~, ~, col] = groundwater_columns;
[x, finalHead] = final_profile(model, heads);
continuum = 2 + 0.25 * x .* (4 - x) / (2 * 2);
offset = 0.00390625;
expected = continuum + offset;
limit = steady_limit(model, expected);
testCase.verifyEqual(finalHead, expected, 'AbsTol', limit);
testCase.verifyEqual(finalHead - continuum, repmat(offset, model.cells, 1), 'AbsTol', limit);
testCase.verifyEqual(budget(end, col.left_in_m2_day:col.right_in_m2_day), [-0.5, -0.5], 'AbsTol', steady_limit(model, [-0.5, -0.5]));
verify_groundwater_balance(testCase, model, heads, budget);
end

function testMixedPumpAndMirroredPump(testCase)
[model, heads, budget] = solve_case('mixed-pump');
[mirror, mirroredHeads, mirroredBudget] = solve_case('mirrored-pump');
[~, ~, headColumn, col] = groundwater_columns;
[x, finalHead] = final_profile(model, heads);
expected = 2 + 0.25 * (4 - x) / 2 + (0.5 - 0.25) * max(1.25 - x, 0) / 2;
limit = steady_limit(model, expected);
rateLimit = steady_limit(model, [0.5, -0.25]);
testCase.verifyEqual(finalHead, expected, 'AbsTol', limit);
slope = diff(finalHead) / (model.length_m / model.cells);
testCase.verifyEqual(slope(1:2), [-0.25; -0.25], 'AbsTol', 4 * limit);
testCase.verifyEqual(slope(3:end), repmat(-0.125, 5, 1), 'AbsTol', 4 * limit);
testCase.verifyEqual(budget(end, col.left_in_m2_day:col.storage_m2_day), [0.5, -0.25, 0, 0.25, 0], 'AbsTol', rateLimit);
for step = [1, 96]
    normal = heads(heads(:, headColumn.step) == step, headColumn.head_m);
    reflected = mirroredHeads(mirroredHeads(:, headColumn.step) == step, headColumn.head_m);
    testCase.verifyEqual(normal, flipud(reflected), 'AbsTol', steady_limit(model, normal));
    rates = col.left_in_m2_day:col.residual_m2_day;
    testCase.verifyEqual(budget(step, rates), mirroredBudget(step, [col.right_in_m2_day, col.left_in_m2_day, col.recharge_m2_day:col.residual_m2_day]), ...
        'AbsTol', steady_limit(model, budget(step, rates)));
end
verify_groundwater_balance(testCase, model, heads, budget);
verify_groundwater_balance(testCase, mirror, mirroredHeads, mirroredBudget);
end

function testWellFace(testCase)
[model, heads, budget] = solve_case('mixed-pump');
model.well.x_m = 1;
[faceHeads, faceBudget] = groundwater_solve(model);
[~, ~, headColumn, budgetColumn] = groundwater_columns;
testCase.verifyEqual(faceHeads(:, headColumn.step), heads(:, headColumn.step));
testCase.verifyEqual(faceHeads(:, headColumn.time_day:headColumn.x_m), heads(:, headColumn.time_day:headColumn.x_m), 'AbsTol', 1e-12);
testCase.verifyEqual(faceHeads(:, headColumn.head_m), heads(:, headColumn.head_m), 'AbsTol', 1e-9);
testCase.verifyEqual(faceBudget(:, budgetColumn.step), budget(:, budgetColumn.step));
testCase.verifyEqual(faceBudget(:, budgetColumn.time_day), budget(:, budgetColumn.time_day), 'AbsTol', 1e-12);
testCase.verifyEqual(faceBudget(:, budgetColumn.left_in_m2_day:end), budget(:, budgetColumn.left_in_m2_day:end), 'AbsTol', 1e-8);
verify_groundwater_balance(testCase, model, faceHeads, faceBudget);

% Decimal faces can fall on opposite sides of their intended face in binary64.
model.cells = 10;
placements = [1, 0.3, 0.35, 0.299; 0.2, 0.06, 0.07, 0.059];
for placement = placements.'
    model.length_m = placement(1);
    model.interface_m = model.length_m / 2;
    model.well.x_m = placement(2);
    [faceHeads, faceBudget] = groundwater_solve(model);
    verify_groundwater_balance(testCase, model, faceHeads, faceBudget);

    model.well.x_m = placement(3);
    [rightHeads, rightBudget] = groundwater_solve(model);
    testCase.verifyEqual(faceHeads, rightHeads, 'AbsTol', 1e-9);
    testCase.verifyEqual(faceBudget, rightBudget, 'AbsTol', 1e-8);

    model.well.x_m = placement(4);
    leftHeads = groundwater_solve(model);
    testCase.verifyGreaterThan(max(abs(faceHeads(:, headColumn.head_m) - leftHeads(:, headColumn.head_m))), 1e-9);
end
end

function testClosedRecharge(testCase)
model = load_case('recharge');
model.left = struct('kind', 'inflow', 'value', 0);
model.right = model.left;
model.output_steps = 0:model.steps;
[heads, budget] = groundwater_solve(model);
[~, ~, headColumn] = groundwater_columns;
expected = 2 + (0.25 / 0.125) * heads(:, headColumn.time_day);
testCase.verifyEqual(heads(:, headColumn.head_m), expected, 'AbsTol', steady_limit(model, expected));
expectedRates = repmat([0, 0, 1, 0, 1], model.steps, 1);
[~, ~, ~, budgetColumn] = groundwater_columns;
testCase.verifyEqual(budget(:, budgetColumn.left_in_m2_day:budgetColumn.storage_m2_day), expectedRates, 'AbsTol', steady_limit(model, 1));
verify_groundwater_balance(testCase, model, heads, budget);

% At this datum the representable storage increments cannot match the source.
model.initial_head_m = 2^55;
model.storativity = 1;
testCase.verifyError(@() groundwater_solve(model), 'groundwater:StepBalance');
end

function model = load_case(id)
model = jsondecode(fileread(groundwater_test_case_path('verification', [id '.json'])));
end

function [model, heads, budget] = solve_case(id)
model = load_case(id);
[heads, budget] = groundwater_solve(model);
end

function [x, head] = final_profile(model, heads)
% The cell centers and heads at the last step.
[~, ~, headColumn] = groundwater_columns;
final = heads(heads(:, headColumn.step) == model.steps, :);
x = final(:, headColumn.x_m);
head = final(:, headColumn.head_m);
end

function limit = steady_limit(model, expected)
limit = 512 * eps * model.cells * max(1, max(abs(expected)));
end
