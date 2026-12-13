% SPDX-License-Identifier: MIT
% Promises:
% - Make the native entry points available from this project directory.
function setup_groundwater
root = fileparts(mfilename('fullpath'));
addpath(fullfile(root, 'src'), fullfile(root, 'benchmarks'), fullfile(root, 'tests'));
end
