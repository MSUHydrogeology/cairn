% SPDX-License-Identifier: MIT
function tests = testTransient
% Guards:
% - src/groundwater_solve.m
% - src/groundwater_columns.m
% - cases/verification/refinement.json
% - tests/private/groundwater_test_case_path.m
% - tests/private/verify_groundwater_balance.m
% Whole-file guard reasons:
% - The solve, the frozen study and the shared check helpers determine these errors.
tests = functiontests(localfunctions);
end

function testSpace_4_8_16(testCase)
study = read_study();
testCase.verifyEqual({study.space.id}, {'space-4', 'space-8', 'space-16'});
errors = refinement_errors(testCase, study.space);
testCase.verifyEqual(errors, [0.0224828, 0.00530547, 0.00136912], 'RelTol', 0.02);
ratios = errors(1:2) ./ errors(2:3);
testCase.verifyGreaterThanOrEqual(ratios, [3.5, 3.5]);
testCase.verifyLessThanOrEqual(ratios, [4.6, 4.6]);
testCase.verifyGreaterThan(errors(end), 0.001);
fprintf('Space errors (m): %s; ratios: %s\n', mat2str(errors, 9), mat2str(ratios, 9));
end

function testTime_4_8_16(testCase)
study = read_study();
testCase.verifyEqual({study.time.id}, {'time-4', 'time-8', 'time-16'});
errors = refinement_errors(testCase, study.time);
testCase.verifyEqual(errors, [0.0352781, 0.0178109, 0.00894935], 'RelTol', 0.02);
ratios = errors(1:2) ./ errors(2:3);
testCase.verifyGreaterThanOrEqual(ratios, [1.8, 1.8]);
testCase.verifyLessThanOrEqual(ratios, [2.2, 2.2]);
fprintf('Time errors (m): %s; ratios: %s\n', mat2str(errors, 9), mat2str(ratios, 9));
end

function study = read_study
study = jsondecode(fileread(groundwater_test_case_path('verification', 'refinement.json')));
end

function errors = refinement_errors(testCase, trials)
errors = zeros(1, numel(trials));
[headNames, ~, headColumn] = groundwater_columns;
for index = 1:numel(trials)
    model = trials(index);
    [heads, budget] = groundwater_solve(model);
    final = heads(heads(:, headColumn.step) == model.steps, :);
    testCase.assertSize(final, [model.cells, numel(headNames)]);
    testCase.verifyEqual(final(:, headColumn.time_day), repmat(0.1, model.cells, 1), 'AbsTol', 1e-12);
    x = final(:, headColumn.x_m);
    expected = 1 - x;
    for k = 1:16
        expected = expected - 2 * sin(k * pi * x) * exp(-(k * pi)^2 * 0.1) / (k * pi);
    end
    errors(index) = max(abs(final(:, headColumn.head_m) - expected));
    verify_groundwater_balance(testCase, model, heads, budget);
end
end
