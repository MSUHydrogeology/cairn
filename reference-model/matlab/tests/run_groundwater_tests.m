% SPDX-License-Identifier: MIT
function results = run_groundwater_tests
% Promises:
% - Run the expected native tests and fail on missing or incomplete outcomes.
expected = [
    "testBenchmark/testSmallAndLargeWorkloads"
    "testPublic/testDemoTables"
    "testPublic/testDemoPlot"
    "testPublic/testInvalidCases"
    "testSteady/testSeries"
    "testSteady/testEqualZones"
    "testSteady/testRecharge"
    "testSteady/testMixedPumpAndMirroredPump"
    "testSteady/testWellFace"
    "testSteady/testClosedRecharge"
    "testTransient/testSpace_4_8_16"
    "testTransient/testTime_4_8_16"
    "testValidation/testHeldOutHeadScore"
];
results = runtests(fileparts(mfilename('fullpath')));
actual = string({results.Name});
assert(isequal(sort(actual(:)), sort(expected)), 'groundwater:NativeTestRoster', ...
    'The native test run did not contain exactly the expected tests.');
assert(all([results.Passed]) && ~any([results.Failed]) && ~any([results.Incomplete]), ...
    'groundwater:NativeTestResult', 'A native test did not complete and pass.');
fprintf('Native MATLAB tests: %d passed, 0 failed, 0 incomplete.\n', numel(results));
end
