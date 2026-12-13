// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Usage: cargo run --release --example benchmark -- cases/benchmark.json REVISION [HARDWARE]
#![allow(dead_code)]
use groundwater::{fsum, load_case, solve, Solution};
use serde_json::{json, Value};
use std::time::Instant;

const STORAGE_REFERENCE: f64 = 0.0436176191392;

fn check(model: &Value, solution: &Solution) -> Result<Value, String> {
    let id = model["id"].as_str().unwrap_or("");
    let (head_reference, head_limit, volume_limit) = match id {
        "bench-small" => (0.266529629940, 0.005, 0.0004),
        "bench-large" => (0.263696260131, 0.0015, 0.00012),
        _ => return Err(format!("{id} has no reference")),
    };
    let steps = model["steps"].as_u64().unwrap() as usize;
    let cells = model["cells"].as_u64().unwrap() as usize;
    let heads = &solution.heads[&steps];
    let head = heads[cells / 2 - 1];
    let width = model["length_m"].as_f64().unwrap() / cells as f64;
    let initial = model["initial_head_m"].as_f64().unwrap();
    let stored = model["storativity"].as_f64().unwrap() * width * fsum(heads.iter().map(|h| h - initial));
    let entered = model["dt_day"].as_f64().unwrap() * fsum(solution.budget.iter().map(|r| r[0] + r[1] + r[2] - r[3]));
    for row in &solution.budget {
        if row[5].abs() > 1e-9 * fsum(row[..5].iter().map(|v| v.abs())).max(1.0) {
            return Err(format!("{id} failed the per-step balance tolerance"));
        }
    }
    if !((head - head_reference).abs() <= head_limit
        && (stored - STORAGE_REFERENCE).abs() <= volume_limit
        && (entered - STORAGE_REFERENCE).abs() <= volume_limit)
    {
        return Err(format!("{id} failed its reference head or volume tolerance"));
    }
    let residual = solution.budget.iter().map(|r| r[5].abs()).fold(0.0, f64::max);
    Ok(json!({"midpoint_left_head_m": head, "stored_volume_m2": stored, "integrated_input_m2": entered,
              "max_balance_residual_m2_day": residual}))
}

/// Time fresh in-memory solves of a workload's cases and check each result.
///
/// Promises:
/// - run_benchmark checks the per-step budget, the midpoint-adjacent head and two measures
///   of stored water for each workload, outside the timed region.
/// - It reports five wall times, their median and range per workload.
pub fn run_benchmark(workload: &Value) -> Result<Vec<Value>, String> {
    let (warmups, repetitions) = (workload["warmups"].as_u64().unwrap(), workload["repetitions"].as_u64().unwrap());
    let mut report = Vec::new();
    for model in workload["cases"].as_array().unwrap() {
        for _ in 0..warmups {
            check(model, &solve(model).map_err(|e| e.to_string())?)?;
        }
        let mut seconds = Vec::new();
        let mut checked = Value::Null;
        for _ in 0..repetitions {
            let started = Instant::now();
            let solution = solve(model).map_err(|e| e.to_string())?;
            seconds.push(started.elapsed().as_secs_f64());
            checked = check(model, &solution)?;
        }
        let mut sorted = seconds.clone();
        sorted.sort_by(f64::total_cmp);
        let middle = sorted.len() / 2;
        let median = if sorted.len() % 2 == 1 { sorted[middle] } else { (sorted[middle - 1] + sorted[middle]) / 2.0 };
        let mut row = json!({"id": model["id"], "cells": model["cells"], "steps": model["steps"], "wall_seconds": seconds,
                             "median_seconds": median, "min_seconds": sorted[0], "max_seconds": sorted[sorted.len() - 1]});
        row.as_object_mut().unwrap().extend(checked.as_object().unwrap().clone());
        report.push(row);
    }
    Ok(report)
}

// Promises:
// - The command line adds the runtime and the supplied host details to the report.
fn main() {
    let arguments: Vec<String> = std::env::args().skip(1).collect();
    if arguments.len() < 2 {
        eprintln!("usage: cargo run --release --example benchmark -- cases/benchmark.json REVISION [HARDWARE]");
        std::process::exit(2);
    }
    let workload = load_case(&arguments[0]).unwrap_or_else(|e| {
        eprintln!("groundwater: {e}");
        std::process::exit(1)
    });
    match run_benchmark(&workload) {
        Ok(cases) => {
            let version = std::process::Command::new("rustc").arg("--version").output().ok().and_then(|o| String::from_utf8(o.stdout).ok());
            let report = json!({"hardware": arguments.get(2).cloned().unwrap_or_else(|| std::env::consts::ARCH.to_string()),
                                "os": std::env::consts::OS, "runtime": version.unwrap_or_default().trim(),
                                "source_revision": arguments[1], "warmups": workload["warmups"],
                                "repetitions": workload["repetitions"], "cases": cases});
            println!("{}", serde_json::to_string_pretty(&report).unwrap());
        }
        Err(message) => {
            eprintln!("groundwater: {message}");
            std::process::exit(1);
        }
    }
}
