// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Guards:
// - benchmarks/benchmark.rs::benchmark_report
// - benchmarks/benchmark.rs::run_case
// - benchmarks/benchmark.rs::STORAGE_REFERENCE
// - benchmarks/benchmark.rs::check
// - src/lib.rs::solve
// - src/lib.rs::invalid
// - src/lib.rs::finite
// - src/lib.rs::positive
// - src/lib.rs::within_balance
// - cases/benchmark.json
// Whole-file guard reasons:
// cases/benchmark.json — document
#[path = "../setup_groundwater.rs"]
mod setup;
#[path = "../benchmarks/benchmark.rs"]
mod benchmark;

use serde_json::Value;
use setup::read;
use std::collections::BTreeSet;

// The report fields SPEC.md lists, top level and per case.
const FIELDS: [&str; 21] = [
    "hardware", "os", "runtime", "source_revision", "warmups", "repetitions", "cases",
    "id", "cells", "steps", "wall_seconds", "median_seconds", "min_seconds", "max_seconds", "phase_median_seconds",
    "setup", "balance", "midpoint_left_head_m", "stored_volume_m2", "integrated_input_m2", "max_balance_residual_m2_day",
];

// Every "name": key in a JSON text.
fn keys(text: &str) -> BTreeSet<String> {
    text.split('"').collect::<Vec<_>>().windows(2).enumerate()
        .filter(|(index, pair)| index % 2 == 1 && pair[1].trim_start().starts_with(':'))
        .map(|(_, pair)| pair[0].to_string())
        .collect()
}

#[test]
fn small_and_large_workloads() {
    let workload: benchmark::Workload = read("benchmark.json");
    let text = benchmark::benchmark_report(&workload, "test-revision", "test-hardware").unwrap();
    assert_eq!(keys(&text), FIELDS.iter().map(|name| name.to_string()).collect::<BTreeSet<_>>());
    let report: Value = serde_json::from_str(&text).unwrap();
    for name in ["hardware", "os", "runtime"] {
        assert!(!report[name].as_str().unwrap().is_empty(), "{name} is empty");
    }
    let rows = report["cases"].as_array().unwrap();
    let ids: Vec<&str> = rows.iter().map(|row| row["id"].as_str().unwrap()).collect();
    assert_eq!(ids, ["bench-small", "bench-large"]);
    for row in rows {
        let seconds: Vec<f64> = row["wall_seconds"].as_array().unwrap().iter().map(|v| v.as_f64().unwrap()).collect();
        assert_eq!(seconds.len(), workload.repetitions);
        assert!(seconds.iter().all(|v| v.is_finite() && *v > 0.0));
        let (min, median, max) = (row["min_seconds"].as_f64().unwrap(), row["median_seconds"].as_f64().unwrap(), row["max_seconds"].as_f64().unwrap());
        assert_eq!(min, seconds.iter().copied().fold(f64::INFINITY, f64::min));
        assert_eq!(max, seconds.iter().copied().fold(0.0, f64::max));
        assert!(min <= median && median <= max);
        let phases = row["phase_median_seconds"].as_object().unwrap();
        assert_eq!(phases.keys().map(String::as_str).collect::<Vec<_>>(), ["balance", "setup", "steps"]);
        assert!(phases.values().all(|v| v.as_f64().unwrap() >= 0.0));
    }
}
