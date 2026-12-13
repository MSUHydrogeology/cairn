// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
#![allow(dead_code)]
use groundwater::{Case, Solution};

/// True when every pair of values differs by at most `tolerance`.
///
/// Promises:
/// - closeto gives a tolerance check the test files share.
pub fn closeto(actual: &[f64], expected: &[f64], tolerance: f64) -> bool {
    actual.len() == expected.len() && actual.iter().zip(expected).all(|(a, e)| (a - e).abs() <= tolerance)
}

/// The steady limit of SPEC.md: 512 eps N times the larger of one and the largest reference magnitude.
///
/// Promises:
/// - steady_limit gives a tolerance the test files share.
pub fn steady_limit(model: &Case, expected: &[f64]) -> f64 {
    512.0 * f64::EPSILON * model.cells as f64 * expected.iter().fold(1.0_f64, |m, v| m.max(v.abs()))
}

/// Check each step's residual and the end-to-end storage balance of a solved case.
///
/// Promises:
/// - balance gives a tolerance check the test files share.
pub fn balance(model: &Case, solution: &Solution) {
    for row in &solution.budget {
        let [left, right, recharge, well, storage, residual] = *row;
        let net = left + right + recharge - well;
        let scale = (left.abs() + right.abs() + recharge.abs() + well.abs() + storage.abs()).max(1.0);
        assert!((residual - (net - storage)).abs() <= 1e-12);
        assert!(residual.abs() / scale <= 1e-9);
    }
    if let (Some(initial), Some(last)) = (solution.heads.get(&0), solution.heads.get(&model.steps)) {
        let dt = model.dt_day;
        let width = model.length_m / model.cells as f64;
        let change = model.storativity * width * last.iter().zip(initial).map(|(a, b)| a - b).sum::<f64>();
        let input = dt * solution.budget.iter().map(|r| r[0] + r[1] + r[2] - r[3]).sum::<f64>();
        let scale = dt * solution.budget.iter().flat_map(|r| r[..4].iter().map(|v| v.abs())).sum::<f64>();
        assert!((change - input).abs() <= 1e-9 * scale.max(1.0));
    }
}
