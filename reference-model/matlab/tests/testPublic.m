% SPDX-License-Identifier: MIT
function tests = testPublic
% Guards:
% - src/groundwater_solve.m
% - src/groundwater_run.m
% - src/groundwater_plot.m
% - cases/demo.json
% - tests/private/groundwater_test_case_path.m
% - tests/private/verify_groundwater_balance.m
% Whole-file guard reasons:
% - Both public routes use this source, demo data and shared budget check.
tests = functiontests(localfunctions);
end

function testDemoTables(testCase)
casePath = groundwater_test_case_path('demo.json');
model = jsondecode(fileread(casePath));
outputDir = tempname;
groundwater_run(casePath, outputDir);
testCase.addTeardown(@rmdir, outputDir, 's');

headPath = fullfile(outputDir, 'heads.csv');
budgetPath = fullfile(outputDir, 'budget.csv');
headHeader = "step,time_day,x_m,head_m";
budgetHeader = "step,time_day,left_in_m2_day,right_in_m2_day,recharge_m2_day,well_out_m2_day,storage_m2_day,residual_m2_day";
headLines = readlines(headPath, 'EmptyLineRule', 'skip');
budgetLines = readlines(budgetPath, 'EmptyLineRule', 'skip');
testCase.verifyEqual(headLines(1), headHeader);
testCase.verifyEqual(budgetLines(1), budgetHeader);
heads = readtable(headPath);
budget = readtable(budgetPath);
testCase.verifyTrue(all(isfinite(heads{:,:}), 'all'));
testCase.verifyTrue(all(isfinite(budget{:,:}), 'all'));

steps = repelem(model.output_steps(:), model.cells);
d = model.length_m / model.cells;
x = ((1:model.cells)' - 0.5) * d;
testCase.verifyEqual(heads.step, steps);
testCase.verifyEqual(heads.time_day, steps * model.dt_day, 'AbsTol', 1e-12);
testCase.verifyEqual(heads.x_m, repmat(x, numel(model.output_steps), 1), 'AbsTol', 1e-12);
testCase.verifyEqual(heads.head_m(heads.step == 0), zeros(model.cells, 1));
testCase.verifyEqual(budget.time_day, (1:model.steps)' * model.dt_day, 'AbsTol', 1e-12);
verify_groundwater_balance(testCase, model, heads, budget);

[expectedHeads, expectedBudget] = groundwater_solve(model);
testCase.verifyEqual(heads{:,:}, expectedHeads{:,:});
testCase.verifyEqual(budget{:,:}, expectedBudget{:,:});
end

function testDemoPlot(testCase)
casePath = groundwater_test_case_path('demo.json');
model = jsondecode(fileread(casePath));
outputDir = tempname;
mkdir(outputDir);
testCase.addTeardown(@rmdir, outputDir, 's');
[heads, ~] = groundwater_solve(model);

png = fullfile(outputDir, 'heads.png');
fig = groundwater_plot(casePath, png);
testCase.addTeardown(@close, fig);
testCase.verifyTrue(isfile(png));
info = imfinfo(png);
testCase.verifyEqual(info.Format, 'png');
ax = findobj(fig, 'Type', 'axes');
testCase.assertNumElements(ax, 1);
testCase.verifyEqual(ax.XLabel.String, 'Distance (m)');
testCase.verifyEqual(ax.YLabel.String, 'Hydraulic head (m)');
positive = model.output_steps(model.output_steps > 0);
testCase.verifyNumElements(findobj(ax, 'Type', 'line'), 2 * numel(positive));
for step = positive(:)'
    t = step * model.dt_day;
    sample = heads(heads.step == step, :);
    numeric = findobj(ax, 'Type', 'line', 'DisplayName', sprintf('Model, t = %.6g days', t));
    reference = findobj(ax, 'Type', 'line', 'DisplayName', sprintf('Exact, t = %.6g days', t));
    testCase.assertNumElements(numeric, 1);
    testCase.assertNumElements(reference, 1);
    testCase.verifyNotEqual(numeric.LineStyle, reference.LineStyle);
    testCase.verifyEqual(numeric.XData(:), sample.x_m, 'AbsTol', 1e-12);
    testCase.verifyEqual(numeric.YData(:), sample.head_m, 'AbsTol', 1e-9);
    x = reference.XData(:);
    testCase.verifyEqual(x([1 end]), [0; model.length_m], 'AbsTol', 1e-12);
    testCase.verifyGreaterThan(numel(x), model.cells);
    expected = 1 - x;
    for k = 1:16
        expected = expected - 2 * sin(k * pi * x) * exp(-(k * pi)^2 * t) / (k * pi);
    end
    testCase.verifyEqual(reference.YData(:), expected, 'AbsTol', 1e-9);
end

model.output_steps = [1, 32];
earlyCase = fullfile(outputDir, 'early.json');
writelines(string(jsonencode(model)), earlyCase);
earlyFig = groundwater_plot(earlyCase, fullfile(outputDir, 'early.png'));
testCase.addTeardown(@close, earlyFig);
lines = findobj(earlyFig, 'Type', 'line');
testCase.verifyNumElements(lines, 3);
testCase.verifyNumElements(findobj(lines, 'DisplayName', 'Exact, t = 0.025 days'), 1);
end

function testInvalidCases(testCase)
casePath = groundwater_test_case_path('demo.json');
fields = {'interface_m', 'output_steps', 'storativity'};
values = {0.51, [0, 64, 64], NaN};
for index = 1:numel(fields)
    model = jsondecode(fileread(casePath));
    model.(fields{index}) = values{index};
    testCase.verifyError(@() groundwater_solve(model), ?MException, fields{index});
end
overflow = jsondecode(fileread(casePath));
overflow.dt_day = 1e308;
overflow.steps = 2;
overflow.output_steps = [0, 2];
overflow.left.value = 0;
testCase.verifyError(@() groundwater_solve(overflow), 'groundwater:FinalTime');
% The public run command refuses the same case before it creates its output directory.
outputDir = tempname;
overflowPath = [tempname '.json'];
writelines(string(jsonencode(overflow)), overflowPath);
testCase.addTeardown(@delete, overflowPath);
testCase.verifyError(@() groundwater_run(overflowPath, outputDir), 'groundwater:FinalTime');
testCase.verifyFalse(isfolder(outputDir));
end
