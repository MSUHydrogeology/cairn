// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Guards:
// - src/lib.rs::solve
// - src/lib.rs::invalid
// - src/lib.rs::finite
// - src/lib.rs::positive
// - src/lib.rs::within_balance
// - cases/verification/refinement.json
// Whole-file guard reasons:
// cases/verification/refinement.json — document
#[path = "../setup_groundwater.rs"]
mod setup;
mod support;

use groundwater::{solve, Case};
use serde_json::Value;
use setup::read;
use support::balance;

fn exact(x: f64) -> f64 {
    let pi = std::f64::consts::PI;
    1.0 - x
        - (1..=16)
            .map(|k| {
                let k = k as f64;
                2.0 * (k * pi * x).sin() * (-(k * pi).powi(2) * 0.1).exp() / (k * pi)
            })
            .sum::<f64>()
}

fn errors(trials: &[Case]) -> Vec<f64> {
    trials
        .iter()
        .map(|model| {
            let solution = solve(model).unwrap();
            assert!((model.steps as f64 * model.dt_day - 0.1).abs() <= 1e-12);
            let heads = &solution.heads[&model.steps];
            assert_eq!(heads.len(), model.cells);
            balance(model, &solution);
            heads.iter().zip(&solution.x_m).map(|(h, x)| (h - exact(*x)).abs()).fold(0.0, f64::max)
        })
        .collect()
}

fn study(name: &str, expected: [f64; 3], limits: (f64, f64)) -> Vec<f64> {
    let study: Value = read("verification/refinement.json");
    let cases: Vec<Case> = serde_json::from_value(study[name].clone()).unwrap();
    let ids: Vec<&str> = cases.iter().map(|c| c.id.as_str()).collect();
    assert_eq!(ids, [format!("{name}-4"), format!("{name}-8"), format!("{name}-16")]);
    let found = errors(&cases);
    assert!(found.iter().zip(expected).all(|(f, e)| (f - e).abs() <= 0.02 * e));
    for i in 0..2 {
        let ratio = found[i] / found[i + 1];
        assert!(limits.0 <= ratio && ratio <= limits.1);
    }
    found
}

#[test]
fn space_4_8_16() {
    let found = study("space", [0.0224828, 0.00530547, 0.00136912], (3.5, 4.6));
    assert!(found[2] > 0.001);
}

#[test]
fn time_4_8_16() {
    study("time", [0.0352781, 0.0178109, 0.00894935], (1.8, 2.2));
}
