% SPDX-License-Identifier: MIT
% Copyright (c) 2026 Anthony Kendall and the Cairn contributors
function test_graph_matlab_runner
% Promises:
% - Collect exactly the requested files through MATLAB's native test API.
% - Report the observed setup, driver, runtime, and cases as structured data.
% - Check declared function and test origins before reporting their results.
% - Give an incomplete case the text of its first assumption failure and that failure's line in the test file.
request_path = getenv('CAIRN_MATLAB_GRAPH_REQUEST');
report_path = getenv('CAIRN_MATLAB_GRAPH_REPORT');
request = jsondecode(fileread(request_path));
try
    response = execute_request(request);
catch problem
    refusals = {'Cairn:NativeDriver', 'Cairn:NativeOrigin', 'Cairn:NativeSetup'};
    if ~ismember(problem.identifier, refusals)
        rethrow(problem);
    end
    response = struct('protocol', 1, 'error', problem.identifier);
end
handle = fopen(report_path, 'w');
assert(handle >= 0, 'Cairn:NativeReport', 'Could not open the runner report.');
cleanup = onCleanup(@() fclose(handle)); %#ok<NASGU>
encoded = unicode2native(jsonencode(response), 'UTF-8');
assert(fwrite(handle, encoded, 'uint8') == numel(encoded), ...
    'Cairn:NativeReport', 'Could not write the complete runner report.');
end

function response = execute_request(request)
driver = [mfilename('fullpath') '.m'];
assert(request.protocol == 1 && strcmp(driver, request.driver), ...
    'Cairn:NativeDriver', 'MATLAB driver differs from the requested file.');

response.protocol = request.protocol;
response.commit = request.commit;
response.matlabroot = matlabroot;
response.version = regexp(version, '^\d+(?:\.\d+){2,3}', 'match', 'once');
response.release = version('-release');
if ~startsWith(response.release, 'R')
    response.release = ['R' response.release];
end
response.architecture = computer('arch');
response.driver = driver;

cd(request.root);
addpath(fileparts(request.setup), '-begin');
response.setup = checked_origin(request.setup_name, request.setup);
feval(request.setup_name);
checked_origin(request.setup_name, request.setup);
assert(strcmp(pwd, request.root), 'Cairn:NativeSetup', ...
    'MATLAB setup must leave the acquisition directory as the working directory.');

setup_path = path;
response.files = cell(numel(request.files), 1);
for index = 1:numel(request.files)
    file = request.files(index);
    path(setup_path);
    cd(request.root);
    addpath(fileparts(file.absolute), '-begin');
    entry.path = file.path;
    entry.origin = checked_origin(file.name, file.absolute);
    for dependency = file.bindings(:)'
        checked_origin(dependency.name, dependency.absolute);
    end
    suite = testsuite(file.absolute);
    entry.collected = {suite.Name};
    runner = matlab.unittest.TestRunner.withTextOutput;
    runner.addPlugin(matlab.unittest.plugins.DiagnosticsRecordingPlugin);
    results = runner.run(suite);
    entry.outcomes = cell(numel(results), 1);
    for number = 1:numel(results)
        result = results(number);
        elapsed = result.Duration;
        if isduration(elapsed)
            elapsed = seconds(elapsed);
        end
        [reason, line] = assumption(result, file.absolute);
        entry.outcomes{number} = struct('name', result.Name, 'passed', result.Passed, ...
            'failed', result.Failed, 'incomplete', result.Incomplete, 'duration', elapsed, ...
            'reason', reason, 'line', line);
    end
    response.files{index} = entry;
end
end

function [reason, line] = assumption(result, source)
% The text of an incomplete case's first assumption failure and its line in the test file (0: none).
reason = '';
line = 0;
if ~result.Incomplete || result.Failed
    return
end
for record = result.Details.DiagnosticRecord(:)'
    if strcmp(record.Event, 'AssumptionFailed')
        reason = char(strjoin(string({record.TestDiagnosticResults.DiagnosticText}), ' '));
        for frame = record.Stack(:)'
            if strcmp(frame.file, source)
                line = frame.line;
                break
            end
        end
        return
    end
end
end

function actual = checked_origin(name, expected)
actual = which(name);
assert(strcmp(actual, expected), 'Cairn:NativeOrigin', ...
    'MATLAB resolved a different file from the requested origin.');
end
