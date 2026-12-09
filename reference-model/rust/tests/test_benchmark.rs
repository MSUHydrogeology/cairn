// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Guards:
// - benchmarks/benchmark.rs
// - src/lib.rs
// - cases/benchmark.json
// Whole-file guard reasons:
// - The benchmark, solve and frozen workload cases define this run.
#[path = "../setup_groundwater.rs"]
mod setup;
#[path = "../benchmarks/benchmark.rs"]
mod benchmark;

use setup::case;

#[test]
fn small_and_large_workloads() {
    let report = benchmark::run_benchmark(&case("benchmark.json")).unwrap();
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
    }
}
