// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Promises:
// - Find the shared case files in the standalone or Cairn source layout and load them.
#![allow(dead_code)]
use groundwater::Case;
use serde::de::DeserializeOwned;
use std::path::{Path, PathBuf};

fn cases() -> PathBuf {
    let project = Path::new(env!("CARGO_MANIFEST_DIR"));
    if project.join("cases").is_dir() {
        project.join("cases")
    } else {
        project.join("..").join("cases")
    }
}

/// The path of a file below the shared cases folder.
pub fn case_path(relative: &str) -> PathBuf {
    cases().join(relative)
}

/// The case at a path relative to the cases folder, for example `verification/series.json`.
pub fn case(relative: &str) -> Case {
    groundwater::load_case(case_path(relative)).expect("the case file loads")
}

/// Any JSON file below the cases folder (a study or workload file), read into its type.
pub fn read<T: DeserializeOwned>(relative: &str) -> T {
    serde_json::from_str(&std::fs::read_to_string(case_path(relative)).expect("the file reads")).expect("the file parses")
}
