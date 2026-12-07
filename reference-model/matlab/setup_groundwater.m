% SPDX-License-Identifier: MIT
function setup_groundwater
% Promises:
% - Make the native entry points available from this project directory.
root = fileparts(mfilename('fullpath'));
addpath(fullfile(root, 'src'), fullfile(root, 'benchmarks'), fullfile(root, 'tests'));
end
