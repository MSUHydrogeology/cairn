// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Promises:
// - Find the shared case files in the standalone or Cairn source layout and load them.
#include <cstdio>
#include <string>
#include "support.h"

// The path of a file below the shared cases folder: `cases` beside this file, else `../cases`.
std::string case_path(const std::string& relative) {
    const std::string here = __FILE__;
    const std::string folder = here.substr(0, here.rfind('/') == std::string::npos ? 0 : here.rfind('/'));
    std::FILE* probe = std::fopen((folder + "/cases/demo.json").c_str(), "r");
    if (probe) std::fclose(probe);
    return folder + (probe ? "/cases/" : "/../cases/") + relative;
}

// The case at a path relative to the cases folder, for example `verification/series.json`.
cj_case load_case(const std::string& relative) { return gw::load_case(case_path(relative)); }

// Case `index` of the array `key` of a study file below the cases folder.
cj_case load_study_case(const std::string& relative, const std::string& key, int index) {
    return gw::load_study_case(case_path(relative), key, index);
}
