% SPDX-License-Identifier: MIT
function verify_groundwater_balance(testCase, model, heads, budget)
% Check the step balance and independently integrate the end-to-end balance.
[~, ~, headColumn, budgetColumn] = groundwater_columns;
rates = budget(:, budgetColumn.left_in_m2_day:budgetColumn.storage_m2_day);
residual = budget(:, budgetColumn.residual_m2_day);
net = sum(rates(:, 1:3), 2) - rates(:, 4);
scale = max(1, sum(abs(rates), 2));
testCase.verifyEqual(budget(:, budgetColumn.step), (1:model.steps)');
testCase.verifyEqual(residual, net - rates(:, 5), 'AbsTol', 1e-12);
testCase.verifyLessThanOrEqual(abs(residual) ./ scale, ones(model.steps, 1) * 1e-9);

initial = heads(heads(:, headColumn.step) == 0, headColumn.head_m);
final = heads(heads(:, headColumn.step) == model.steps, headColumn.head_m);
if ~isempty(initial) && ~isempty(final)
    storageChange = model.storativity * (model.length_m / model.cells) * sum(final - initial);
    integratedNet = model.dt_day * sum(net);
    limit = 1e-9 * max(1, model.dt_day * sum(abs(rates(:, 1:4)), 'all'));
    testCase.verifyEqual(storageChange, integratedNet, 'AbsTol', limit);
end
end
