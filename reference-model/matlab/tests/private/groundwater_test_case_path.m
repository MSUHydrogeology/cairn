% SPDX-License-Identifier: MIT
function path = groundwater_test_case_path(varargin)
% Resolve the copied case tree first, then the shared Cairn source tree.
project = fileparts(fileparts(fileparts(mfilename('fullpath'))));
cases = fullfile(project, 'cases');
if ~isfolder(cases)
    cases = fullfile(project, '..', 'cases');
end
path = fullfile(cases, varargin{:});
end
