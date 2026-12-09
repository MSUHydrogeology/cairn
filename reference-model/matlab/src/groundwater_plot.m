% SPDX-License-Identifier: MIT
function figureHandle = groundwater_plot(caseFile, outputPng)
%GROUNDWATER_PLOT Draw the numeric profiles and their finite-interval reference.
% Promises:
% - Plot every positive requested time, with labeled exact curves when
%   dimensionless time is at least 0.025.
% - Write a PNG and return the figure for inspection when requested.
model = jsondecode(fileread(caseFile));
assert(strcmp(model.left.kind, 'head') && strcmp(model.right.kind, 'head') && ...
    model.initial_head_m == model.right.value && model.k_left_m_day == model.k_right_m_day && ...
    model.recharge_m_day == 0 && model.well.extraction_m2_day == 0, ...
    'groundwater:PlotCase', 'The exact overlay requires a uniform aquifer with a left head step.');
heads = groundwater_solve(model);
[~, ~, col] = groundwater_columns;
figureHandle = figure('Visible', 'off', 'Theme', 'light', 'Color', 'w');
try
    axesHandle = axes(figureHandle);
    hold(axesHandle, 'on');
    colors = colororder(axesHandle);
    steps = unique(heads(heads(:, col.step) > 0, col.step));
    diffusivity = model.thickness_m * model.k_left_m_day / model.storativity;
    for index = 1:numel(steps)
        sample = heads(heads(:, col.step) == steps(index), :);
        t = sample(1, col.time_day);
        color = colors(mod(index - 1, size(colors, 1)) + 1, :);
        plot(axesHandle, sample(:, col.x_m), sample(:, col.head_m), '-', 'Color', color, ...
            'DisplayName', sprintf('Model, t = %.6g days', t));
        tau = diffusivity * t / model.length_m^2;
        if tau >= 0.025
            x = linspace(0, model.length_m, 257)';
            plot(axesHandle, x, exact_head(model, x, tau), '--', 'Color', color, ...
                'DisplayName', sprintf('Exact, t = %.6g days', t));
        end
    end
    xlabel(axesHandle, 'Distance (m)');
    ylabel(axesHandle, 'Hydraulic head (m)');
    legend(axesHandle, 'Location', 'best');
    exportgraphics(axesHandle, outputPng);
catch problem
    close(figureHandle);
    rethrow(problem);
end
if nargout == 0
    close(figureHandle);
end
end

function head = exact_head(model, x, tau)
u = x / model.length_m;
kPi = (1:16) * pi;
departure = sin(u * kPi) * (2 * exp(-kPi.^2 * tau) ./ kPi).';
head = model.right.value + (model.left.value - model.right.value) * (1 - u - departure);
end
