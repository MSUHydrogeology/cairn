% SPDX-License-Identifier: MIT
function tests = testValidation
% Guards:
% - src/groundwater_solve.m
% - src/groundwater_columns.m
% - cases/validation/two-zone.json
% - cases/validation/observations.csv
% - tests/private/groundwater_test_case_path.m
% - tests/private/verify_groundwater_balance.m
% Whole-file guard reasons:
% - The solve, fitted case, fixed split and shared checks determine the held-out score.
tests = functiontests(localfunctions);
end

function testHeldOutHeadScore(testCase)
model = jsondecode(fileread(groundwater_test_case_path('validation', 'two-zone.json')));
observations = readtable(groundwater_test_case_path('validation', 'observations.csv'), 'TextType', 'string');
[heads, budget] = groundwater_solve(model);

holdout = observations(observations.split == "holdout", :);
testCase.assertEqual(height(holdout), 6);
[~, ~, headColumn] = groundwater_columns;
final = heads(heads(:, headColumn.step) == model.steps, :);
[matched, indices] = ismember(holdout.x_m, final(:, headColumn.x_m));
testCase.assertTrue(all(matched));
rmse = sqrt(mean((final(indices, headColumn.head_m) - holdout.observed_head_m).^2));
testCase.verifyLessThanOrEqual(rmse, 0.125);
testCase.verifyEqual(rmse, 0.0524402658411, 'AbsTol', 1e-9);
verify_groundwater_balance(testCase, model, heads, budget);
fprintf('Held-out RMSE (%d points, m): %.13f\n', height(holdout), rmse);
end
