// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Guards:
// - benchmarks/benchmark.rs::run_benchmark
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

use setup::read;

#[test]
fn small_and_large_workloads() {
    let report = benchmark::run_benchmark(&read("benchmark.json")).unwrap();
    let ids: Vec<&str> = report.iter().map(|row| row["id"].as_str().unwrap()).collect();
    assert_eq!(ids, ["bench-small", "bench-large"]);
    for row in &report {
        let seconds: Vec<f64> = row["wall_seconds"].as_array().unwrap().iter().map(|v| v.as_f64().unwrap()).collect();
        assert_eq!(seconds.len(), 5);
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
