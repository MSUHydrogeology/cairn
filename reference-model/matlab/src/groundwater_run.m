% SPDX-License-Identifier: MIT
function groundwater_run(caseFile, outputDir)
%GROUNDWATER_RUN Solve a JSON case and write heads.csv and budget.csv.
% Promises:
% - Write the exact CSV headers and ordered binary64-round-trip rows in SPEC.md.
[heads, budget] = groundwater_solve(jsondecode(fileread(caseFile)));
[ok, message] = mkdir(outputDir);
assert(ok, 'groundwater:OutputDirectory', '%s', message);
[headNames, budgetNames] = groundwater_columns;
write_output(fullfile(outputDir, 'heads.csv'), headNames, heads);
write_output(fullfile(outputDir, 'budget.csv'), budgetNames, budget);
end

function write_output(path, names, rows)
% writetable keeps 15 significant digits; fprintf with %.17g keeps every binary64 digit.
[file, message] = fopen(path, 'w', 'n', 'UTF-8');
assert(file >= 0, 'groundwater:OutputFile', '%s', message);
closeFile = onCleanup(@() fclose(file));
fprintf(file, '%s\n', strjoin(names, ','));
format = ['%d', repmat(',%.17g', 1, numel(names) - 1), '\n'];
fprintf(file, format, rows.');
[message, errorNumber] = ferror(file);
assert(errorNumber == 0, 'groundwater:OutputFile', '%s', message);
end
