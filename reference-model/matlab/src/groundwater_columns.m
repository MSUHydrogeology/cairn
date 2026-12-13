% SPDX-License-Identifier: MIT
function [headNames, budgetNames, headColumn, budgetColumn] = groundwater_columns
%GROUNDWATER_COLUMNS Name the columns of the solve's two numeric arrays.
% Promises:
% - Give the column names of heads.csv and budget.csv in the order SPEC.md fixes.
% - Give each name's column index as a field of a struct, so readers never count columns.
headNames = ["step", "time_day", "x_m", "head_m"];
budgetNames = ["step", "time_day", "left_in_m2_day", "right_in_m2_day", ...
    "recharge_m2_day", "well_out_m2_day", "storage_m2_day", "residual_m2_day"];
headColumn = cell2struct(num2cell(1:numel(headNames)), cellstr(headNames), 2);
budgetColumn = cell2struct(num2cell(1:numel(budgetNames)), cellstr(budgetNames), 2);
end
