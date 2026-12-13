% SPDX-License-Identifier: MIT
function groundwater_run(caseFile, outputDir)
%GROUNDWATER_RUN Solve a JSON case and write heads.csv and budget.csv.
% Promises:
% - Write the exact CSV headers and ordered binary64-round-trip rows in SPEC.md.
[heads, budget] = groundwater_solve(jsondecode(fileread(caseFile)));
[ok, message] = mkdir(outputDir);
assert(ok, 'groundwater:OutputDirectory', '%s', message);
write_output(fullfile(outputDir, 'heads.csv'), heads);
write_output(fullfile(outputDir, 'budget.csv'), budget);
end

function write_output(path, rows)
% writetable keeps 15 significant digits; fprintf with %.17g keeps every binary64 digit.
[file, message] = fopen(path, 'w', 'n', 'UTF-8');
assert(file >= 0, 'groundwater:OutputFile', '%s', message);
closeFile = onCleanup(@() fclose(file));
fprintf(file, '%s\n', strjoin(rows.Properties.VariableNames, ','));
format = ['%d', repmat(',%.17g', 1, width(rows) - 1), '\n'];
fprintf(file, format, rows{:, :}.');
[message, errorNumber] = ferror(file);
assert(errorNumber == 0, 'groundwater:OutputFile', '%s', message);
end
