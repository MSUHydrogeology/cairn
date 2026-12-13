// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Guards:
// - src/lib.rs::solve
// - src/lib.rs::EPSILON
// - src/lib.rs::boundary
// - src/lib.rs::field
// - src/lib.rs::integer
// - src/lib.rs::invalid
// - src/lib.rs::number
// - src/lib.rs::within_balance
// - src/lib.rs::fsum
// - cases/verification/series.json
// - cases/verification/recharge.json
// - cases/verification/mixed-pump.json
// - cases/verification/mirrored-pump.json
// Whole-file guard reasons:
// cases/verification/series.json — document
// cases/verification/recharge.json — document
// cases/verification/mixed-pump.json — document
// cases/verification/mirrored-pump.json — document
#[path = "../setup_groundwater.rs"]
mod setup;
mod support;

use groundwater::{solve, Error, Solution};
use serde_json::{json, Value};
use setup::case;
use support::{balance, closeto, steady_limit};

fn last_head<'a>(model: &Value, solution: &'a Solution) -> &'a [f64] {
    &solution.heads[&(model["steps"].as_u64().unwrap() as usize)]
}

fn last_rates(solution: &Solution) -> [f64; 6] {
    *solution.budget.last().unwrap()
}

fn width(model: &Value) -> f64 {
    model["length_m"].as_f64().unwrap() / model["cells"].as_f64().unwrap()
}

#[test]
fn series() {
    let model = case("verification/series.json");
    let solution = solve(&model).unwrap();
    let heads = last_head(&model, &solution);
    let centers: Vec<f64> = (0..8).map(|i| 0.25 + 0.5 * i as f64).collect();
    assert_eq!(solution.x_m, centers);
    let expected: Vec<f64> = solution.x_m.iter().map(|x| 4.0 - x.min(1.0) - (x - 1.0).max(0.0) / 3.0).collect();
    let head_limit = steady_limit(&model, &expected);
    assert!(closeto(heads, &expected, head_limit));
    let slope: Vec<f64> = heads.windows(2).map(|pair| (pair[1] - pair[0]) / width(&model)).collect();
    let slope_limit = 2.0 * head_limit / width(&model);
    assert!(closeto(&slope[..1], &[-1.0], slope_limit));
    assert!(closeto(&slope[2..], &[-1.0 / 3.0; 5], slope_limit));
    let [left, right, ..] = last_rates(&solution);
    assert!(closeto(&[left, right], &[1.0, -1.0], steady_limit(&model, &[1.0, -1.0])));
    // The arithmetic-mean interface flux 24/23 is the known wrong answer and must fail this limit.
    assert!((24.0 / 23.0 - left).abs() > steady_limit(&model, &[1.0, -1.0]));
    balance(&model, &solution);
}

#[test]
fn equal_zones() {
    let mut model = case("verification/series.json");
    model["k_right_m_day"] = model["k_left_m_day"].clone();
    let solution = solve(&model).unwrap();
    let expected: Vec<f64> = solution.x_m.iter().map(|x| 4.0 - x / 2.0).collect();
    assert!(closeto(last_head(&model, &solution), &expected, steady_limit(&model, &expected)));
    let [left, right, ..] = last_rates(&solution);
    assert!(closeto(&[left, right], &[0.5, -0.5], steady_limit(&model, &[0.5, -0.5])));
    balance(&model, &solution);
}

#[test]
fn recharge() {
    let model = case("verification/recharge.json");
    let solution = solve(&model).unwrap();
    let continuum: Vec<f64> = solution.x_m.iter().map(|x| 2.0 + 0.25 * x * (4.0 - x) / (2.0 * 2.0)).collect();
    let offset = 0.00390625;
    let expected: Vec<f64> = continuum.iter().map(|c| c + offset).collect();
    let limit = steady_limit(&model, &expected);
    let heads = last_head(&model, &solution);
    assert!(closeto(heads, &expected, limit));
    let differences: Vec<f64> = heads.iter().zip(&continuum).map(|(h, c)| h - c).collect();
    assert!(closeto(&differences, &[offset; 8], limit));
    let [left, right, ..] = last_rates(&solution);
    assert!(closeto(&[left, right], &[-0.5, -0.5], steady_limit(&model, &[-0.5, -0.5])));
    balance(&model, &solution);
}

#[test]
fn mixed_pump_and_mirrored_pump() {
    let model = case("verification/mixed-pump.json");
    let mirror = case("verification/mirrored-pump.json");
    let solution = solve(&model).unwrap();
    let mirrored = solve(&mirror).unwrap();
    let expected: Vec<f64> =
        solution.x_m.iter().map(|x| 2.0 + 0.25 * (4.0 - x) / 2.0 + (0.5 - 0.25) * (1.25 - x).max(0.0) / 2.0).collect();
    let limit = steady_limit(&model, &expected);
    let heads = last_head(&model, &solution);
    assert!(closeto(heads, &expected, limit));
    let slope: Vec<f64> = heads.windows(2).map(|pair| (pair[1] - pair[0]) / width(&model)).collect();
    assert!(closeto(&slope[..2], &[-0.25, -0.25], 4.0 * limit));
    assert!(closeto(&slope[2..], &[-0.125; 5], 4.0 * limit));
    let end = last_rates(&solution);
    assert!(closeto(&end[..5], &[0.5, -0.25, 0.0, 0.25, 0.0], steady_limit(&model, &[0.5, -0.25])));
    for step in [1_usize, 96] {
        let normal = &solution.heads[&step];
        let reversed: Vec<f64> = normal.iter().rev().copied().collect();
        assert!(closeto(&mirrored.heads[&step], &reversed, steady_limit(&model, normal)));
        let row = solution.budget[step - 1];
        let swapped = [row[1], row[0], row[2], row[3], row[4], row[5]];
        assert!(closeto(&mirrored.budget[step - 1], &swapped, steady_limit(&model, &row)));
    }
    balance(&model, &solution);
    balance(&mirror, &mirrored);
}

fn same_outputs(a: &Solution, b: &Solution, head_limit: f64, rate_limit: f64) {
    for step in &a.steps {
        assert!(closeto(&a.heads[step], &b.heads[step], head_limit));
    }
    for (row, expected) in a.budget.iter().zip(&b.budget) {
        assert!(closeto(row, expected, rate_limit));
    }
}

#[test]
fn well_face() {
    let model = case("verification/mixed-pump.json");
    let solution = solve(&model).unwrap();
    let mut moved = model.clone();
    moved["well"]["x_m"] = json!(1);
    let face = solve(&moved).unwrap();
    assert_eq!(face.steps, solution.steps);
    assert!(closeto(&face.x_m, &solution.x_m, 1e-12));
    same_outputs(&face, &solution, 1e-9, 1e-8);
    balance(&moved, &face);

    // Decimal faces can fall on opposite sides of their intended face in binary64.
    for (length_m, face_x, center_x, left_x) in [(1.0, 0.3, 0.35, 0.299), (0.2, 0.06, 0.07, 0.059)] {
        let mut variant = model.clone();
        variant["cells"] = json!(10);
        variant["length_m"] = json!(length_m);
        variant["interface_m"] = json!(length_m / 2.0);
        variant["well"]["x_m"] = json!(face_x);
        let on_face = solve(&variant).unwrap();
        balance(&variant, &on_face);
        variant["well"]["x_m"] = json!(center_x);
        let in_cell = solve(&variant).unwrap();
        same_outputs(&in_cell, &on_face, 1e-9, 1e-8);
        variant["well"]["x_m"] = json!(left_x);
        let left = solve(&variant).unwrap();
        let last = variant["steps"].as_u64().unwrap() as usize;
        let largest = on_face.heads[&last].iter().zip(&left.heads[&last]).map(|(a, b)| (a - b).abs()).fold(0.0, f64::max);
        assert!(largest > 1e-9);
    }
}

#[test]
fn closed_recharge() {
    let mut model = case("verification/recharge.json");
    model["left"] = json!({"kind": "inflow", "value": 0});
    model["right"] = json!({"kind": "inflow", "value": 0});
    let steps = model["steps"].as_u64().unwrap();
    model["output_steps"] = json!((0..=steps).collect::<Vec<_>>());
    let solution = solve(&model).unwrap();
    let cells = model["cells"].as_u64().unwrap() as usize;
    let dt = model["dt_day"].as_f64().unwrap();
    for step in &solution.steps {
        let expected = 2.0 + (0.25 / 0.125) * *step as f64 * dt;
        assert!(closeto(&solution.heads[step], &vec![expected; cells], steady_limit(&model, &[expected])));
    }
    for row in &solution.budget {
        assert!(closeto(&row[..5], &[0.0, 0.0, 1.0, 0.0, 1.0], steady_limit(&model, &[1.0])));
    }
    balance(&model, &solution);

    // At this datum the representable storage increments cannot match the source.
    let mut huge = model.clone();
    huge["initial_head_m"] = json!(2.0_f64.powi(55));
    huge["storativity"] = json!(1);
    huge["output_steps"] = json!([0, steps]);
    assert!(matches!(solve(&huge), Err(Error::Balance(_))));
}
