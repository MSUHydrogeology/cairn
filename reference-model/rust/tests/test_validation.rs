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
// - cases/validation/two-zone.json
// - cases/validation/observations.csv
// Whole-file guard reasons:
// cases/validation/two-zone.json — document
// cases/validation/observations.csv — document
#[path = "../setup_groundwater.rs"]
mod setup;
mod support;

use groundwater::solve;
use setup::{case, case_path};
use support::balance;

#[test]
fn validation() {
    let model = case("validation/two-zone.json");
    let solution = solve(&model).unwrap();
    let heads = &solution.heads[&(model["steps"].as_u64().unwrap() as usize)];
    let text = std::fs::read_to_string(case_path("validation/observations.csv")).unwrap();
    let mut lines = text.trim().lines();
    let columns: Vec<&str> = lines.next().unwrap().split(',').collect();
    let column = |name: &str| columns.iter().position(|c| *c == name).unwrap();
    let (x_at, split_at, observed_at) = (column("x_m"), column("split"), column("observed_head_m"));
    let mut errors = Vec::new();
    for line in lines {
        let cells: Vec<&str> = line.split(',').collect();
        if cells[split_at] != "holdout" {
            continue;
        }
        let x: f64 = cells[x_at].parse().unwrap();
        let index = solution.x_m.iter().position(|&center| center == x).expect("a holdout location is a cell center");
        errors.push(heads[index] - cells[observed_at].parse::<f64>().unwrap());
    }
    assert_eq!(errors.len(), 6);
    let rmse = (errors.iter().map(|e| e * e).sum::<f64>() / errors.len() as f64).sqrt();
    assert!(rmse <= 0.125);
    assert!((rmse - 0.0524402658411).abs() <= 1e-9);
    balance(&model, &solution);
}
