// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Usage: cargo run --release --example benchmark -- cases/benchmark.json REVISION [HARDWARE]
#![allow(dead_code)]
use groundwater::{solve, Case, Solution};
use serde::Deserialize;
use serde_json::{json, Value};
use std::time::Instant;

const STORAGE_REFERENCE: f64 = 0.0436176191392;

/// The benchmark file: its warm-up and timed repetition counts and its cases.
#[derive(Debug, Clone, Deserialize)]
pub struct Workload {
    pub warmups: usize,
    pub repetitions: usize,
    pub cases: Vec<Case>,
}

fn check(model: &Case, solution: &Solution) -> Result<Value, String> {
    let id = model.id.as_str();
    let (head_reference, head_limit, volume_limit) = match id {
        "bench-small" => (0.266529629940, 0.005, 0.0004),
        "bench-large" => (0.263696260131, 0.0015, 0.00012),
        _ => return Err(format!("{id} has no reference")),
    };
    let heads = &solution.heads[&model.steps];
    let head = heads[model.cells / 2 - 1];
    let width = model.length_m / model.cells as f64;
    let stored = model.storativity * width * heads.iter().map(|h| h - model.initial_head_m).sum::<f64>();
    let entered = model.dt_day * solution.budget.iter().map(|r| r[0] + r[1] + r[2] - r[3]).sum::<f64>();
    for row in &solution.budget {
        if row[5].abs() > 1e-9 * row[..5].iter().map(|v| v.abs()).sum::<f64>().max(1.0) {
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

fn median(values: &[f64]) -> f64 {
    let mut sorted = values.to_vec();
    sorted.sort_by(f64::total_cmp);
    let middle = sorted.len() / 2;
    if sorted.len() % 2 == 1 { sorted[middle] } else { (sorted[middle - 1] + sorted[middle]) / 2.0 }
}

fn run_case(model: &Case, warmups: usize, repetitions: usize) -> Result<Value, String> {
    for _ in 0..warmups {
        check(model, &solve(model).map_err(|e| e.to_string())?)?;
    }
    let mut seconds = Vec::new();
    let (mut setup, mut steps, mut balance) = (Vec::new(), Vec::new(), Vec::new());
    let mut checked = Value::Null;
    for _ in 0..repetitions {
        let started = Instant::now();
        let solution = solve(model).map_err(|e| e.to_string())?;
        seconds.push(started.elapsed().as_secs_f64());
        setup.push(solution.phase_seconds.setup);
        steps.push(solution.phase_seconds.steps);
        balance.push(solution.phase_seconds.balance);
        checked = check(model, &solution)?;
    }
    let minimum = seconds.iter().copied().fold(f64::INFINITY, f64::min);
    let maximum = seconds.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    let mut row = json!({"id": model.id, "cells": model.cells, "steps": model.steps, "wall_seconds": seconds,
                         "median_seconds": median(&seconds), "min_seconds": minimum, "max_seconds": maximum,
                         "phase_median_seconds": {"setup": median(&setup), "steps": median(&steps),
                                                  "balance": median(&balance)}});
    row.as_object_mut().unwrap().extend(checked.as_object().unwrap().clone());
    Ok(row)
}

/// Time fresh in-memory solves of each workload case, check every run and return the SPEC.md report as JSON text.
///
/// Promises:
/// - benchmark_report solves and checks every warm-up and timed run of each workload case
///   (the per-step budget, the head and two measures of stored water, outside the timed
///   region) and returns an error when a check fails.
/// - It returns one JSON object with exactly the SPEC.md report fields: the hardware label
///   (the machine architecture when none is given), the OS, the rustc runtime, the
///   revision, the schedule, and per case the wall time of every timed run, their median,
///   minimum and maximum, the median time of each solver phase (setup, steps, balance) and
///   the checked values of the last timed run.
pub fn benchmark_report(workload: &Workload, revision: &str, hardware: &str) -> Result<String, String> {
    let mut cases = Vec::new();
    for model in &workload.cases {
        cases.push(run_case(model, workload.warmups, workload.repetitions)?);
    }
    let rustc = std::env::var("RUSTC").unwrap_or_else(|_| "rustc".to_string());
    let version = std::process::Command::new(rustc).arg("--version").output().ok().and_then(|o| String::from_utf8(o.stdout).ok());
    let hardware = if hardware.is_empty() { std::env::consts::ARCH } else { hardware };
    let report = json!({"hardware": hardware, "os": std::env::consts::OS, "runtime": version.unwrap_or_default().trim(),
                        "source_revision": revision, "warmups": workload.warmups,
                        "repetitions": workload.repetitions, "cases": cases});
    Ok(serde_json::to_string_pretty(&report).unwrap())
}

// Print the benchmark report of a workload file.
fn main() {
    let arguments: Vec<String> = std::env::args().skip(1).collect();
    if arguments.len() < 2 {
        eprintln!("usage: cargo run --release --example benchmark -- cases/benchmark.json REVISION [HARDWARE]");
        std::process::exit(2);
    }
    let workload: Workload = std::fs::read_to_string(&arguments[0])
        .map_err(|e| e.to_string())
        .and_then(|text| serde_json::from_str(&text).map_err(|e| e.to_string()))
        .unwrap_or_else(|e| {
            eprintln!("groundwater: {}: {e}", arguments[0]);
            std::process::exit(1)
        });
    match benchmark_report(&workload, &arguments[1], arguments.get(2).map_or("", String::as_str)) {
        Ok(text) => println!("{text}"),
        Err(message) => {
            eprintln!("groundwater: {message}");
            std::process::exit(1);
        }
    }
}
