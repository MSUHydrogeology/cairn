// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Guards:
// - src/lib.rs::write_tables
// - src/lib.rs::BUDGET_HEADER
// - src/lib.rs::HEAD_HEADER
// - src/lib.rs::invalid
// - src/lib.rs::finite
// - src/lib.rs::positive
// - src/lib.rs::shown
// - src/lib.rs::write_svg
// - src/lib.rs::escape
// - src/lib.rs::exact
// - src/lib.rs::profiles
// - src/lib.rs::solve
// - src/lib.rs::within_balance
// - src/lib.rs::load_case
// - src/main.rs
// - cases/demo.json
// Whole-file guard reasons:
// src/main.rs — program
// cases/demo.json — document
#[path = "../setup_groundwater.rs"]
mod setup;
mod support;

use groundwater::{load_case, solve, write_svg, write_tables, Error};
use setup::{case, read};
use std::fs;
use support::{balance, closeto};

fn rows(path: std::path::PathBuf) -> Vec<Vec<String>> {
    fs::read_to_string(path).unwrap().lines().map(|line| line.split(',').map(String::from).collect()).collect()
}

fn scratch(name: &str) -> std::path::PathBuf {
    let folder = std::env::temp_dir().join(format!("groundwater-{name}-{}", std::process::id()));
    let _ = fs::remove_dir_all(&folder);
    fs::create_dir_all(&folder).unwrap();
    folder
}

#[test]
fn demo_tables() {
    let model = case("demo.json");
    let solution = solve(&model).unwrap();
    let out = scratch("tables");
    write_tables(&model, &solution, &out).unwrap();
    let heads = rows(out.join("heads.csv"));
    let budget = rows(out.join("budget.csv"));
    assert_eq!(heads[0], ["step", "time_day", "x_m", "head_m"]);
    assert_eq!(
        budget[0],
        ["step", "time_day", "left_in_m2_day", "right_in_m2_day", "recharge_m2_day", "well_out_m2_day", "storage_m2_day", "residual_m2_day"]
    );
    let (steps, cells, dt) = (&model.output_steps, model.cells, model.dt_day);
    assert_eq!(heads.len() - 1, steps.len() * cells);
    assert_eq!(budget.len() - 1, model.steps);
    for (i, row) in heads[1..].iter().enumerate() {
        let (step, cell) = (steps[i / cells], i % cells);
        assert_eq!(row[0].parse::<usize>().unwrap(), step);
        assert!((row[1].parse::<f64>().unwrap() - step as f64 * dt).abs() <= 1e-12);
        assert!((row[2].parse::<f64>().unwrap() - solution.x_m[cell]).abs() <= 1e-12);
        assert_eq!(row[3].parse::<f64>().unwrap(), solution.heads[&step][cell]);
    }
    for (i, row) in budget[1..].iter().enumerate() {
        assert_eq!(row[0].parse::<usize>().unwrap(), i + 1);
        assert!((row[1].parse::<f64>().unwrap() - (i + 1) as f64 * dt).abs() <= 1e-12);
        let values: Vec<f64> = row[2..].iter().map(|v| v.parse().unwrap()).collect();
        assert_eq!(values, solution.budget[i]);
    }
    balance(&model, &solution);
    fs::remove_dir_all(out).unwrap();
}

fn attribute(tag: &str, name: &str) -> Option<String> {
    let start = tag.find(&format!(" {name}=\""))? + name.len() + 3;
    Some(tag[start..start + tag[start..].find('"')?].to_string())
}

fn numbers(text: &str) -> Vec<f64> {
    text.split_whitespace().map(|v| v.parse().unwrap()).collect()
}

#[test]
fn demo_plot() {
    let model = case("demo.json");
    let solution = solve(&model).unwrap();
    let out = scratch("plot");
    let path = out.join("heads.svg");
    write_svg(&model, &solution, &path).unwrap();
    let svg = fs::read_to_string(&path).unwrap();
    let labels: Vec<&str> = svg
        .split("<text")
        .skip(1)
        .map(|piece| &piece[piece.find('>').unwrap() + 1..piece.find("</text>").unwrap()])
        .collect();
    for label in ["Distance (m)", "Head (m)", "Time (days)"] {
        assert!(labels.contains(&label));
    }
    for kind in ["Model", "Exact"] {
        for time in ["0.025", "0.05", "0.1"] {
            assert!(labels.contains(&format!("{kind}, {time} days").as_str()));
        }
    }
    let tags: Vec<&str> = svg.split("<polyline").skip(1).map(|piece| &piece[..piece.find('>').unwrap()]).collect();
    assert_eq!(tags.len(), 6);
    let find = |kind: &str, step: usize| {
        tags.iter()
            .find(|tag| attribute(tag, "data-kind").as_deref() == Some(kind) && attribute(tag, "data-step") == Some(step.to_string()))
            .unwrap()
    };
    for (step, time) in [(32_usize, 0.025), (64, 0.05), (128, 0.1)] {
        let (modeled, exact) = (find("model", step), find("exact", step));
        assert_eq!(attribute(modeled, "stroke"), attribute(exact, "stroke"));
        assert!(attribute(exact, "stroke-dasharray").is_some() && attribute(modeled, "stroke-dasharray").is_none());
        assert_eq!(attribute(exact, "data-time-day").unwrap().parse::<f64>().unwrap(), time);
        let xs = numbers(&attribute(exact, "data-x-m").unwrap());
        let mut expected_xs = vec![0.0];
        expected_xs.extend(&solution.x_m);
        expected_xs.push(1.0);
        assert_eq!(xs, expected_xs);
        assert_eq!(numbers(&attribute(modeled, "data-head-m").unwrap()), solution.heads[&step]);
        let expected: Vec<f64> = xs
            .iter()
            .map(|&x| {
                1.0 - x
                    - 2.0 / std::f64::consts::PI
                        * (1..=16)
                            .map(|n| {
                                let n = n as f64;
                                (n * std::f64::consts::PI * x).sin() * (-time * (n * std::f64::consts::PI).powi(2)).exp() / n
                            })
                            .sum::<f64>()
            })
            .collect();
        assert!(closeto(&numbers(&attribute(exact, "data-head-m").unwrap()), &expected, 1e-9));
        let points: Vec<(f64, f64)> = attribute(exact, "points")
            .unwrap()
            .split_whitespace()
            .map(|p| {
                let (x, y) = p.split_once(',').unwrap();
                (x.parse().unwrap(), y.parse().unwrap())
            })
            .collect();
        let ((x0, y1), (x1, y0)) = (points[0], points[points.len() - 1]);
        assert!(x0 < x1 && y1 < y0);
        for ((px, py), (x, h)) in points.iter().zip(xs.iter().zip(&expected)) {
            assert!(((px - x0) / (x1 - x0) - x).abs() <= 1e-9);
            assert!(((py - y0) / (y1 - y0) - h).abs() <= 1e-9);
        }
    }
    fs::remove_dir_all(out).unwrap();
}

#[test]
fn invalid_cases() {
    let edits: [(&str, fn(&mut groundwater::Case)); 3] = [
        ("interface_m", |model| model.interface_m = 0.51),
        ("output_steps", |model| model.output_steps = vec![0, 64, 64]),
        ("storativity", |model| model.storativity = f64::NAN),
    ];
    for (field, edit) in edits {
        let mut model = case("demo.json");
        edit(&mut model);
        assert!(matches!(solve(&model), Err(Error::Case(_))), "{field}");
    }
    let mut overflow = case("demo.json");
    overflow.dt_day = 1e308;
    overflow.steps = 2;
    overflow.output_steps = vec![0, 2];
    overflow.left.value = 0.0;
    let Err(Error::Case(reason)) = solve(&overflow) else {
        panic!("expected a case refusal for overflow");
    };
    // The public run command refuses the same case before it creates its output directory.
    let folder = scratch("overflow");
    let path = folder.join("overflow.json");
    fs::write(&path, serde_json::to_string(&overflow).unwrap()).unwrap();
    let destination = folder.join("outputs");
    let output = std::process::Command::new(env!("CARGO_BIN_EXE_groundwater"))
        .args(["run", path.to_str().unwrap(), destination.to_str().unwrap()])
        .output()
        .unwrap();
    assert_eq!(output.status.code(), Some(1));
    assert!(!reason.is_empty() && String::from_utf8_lossy(&output.stderr).contains(reason.as_str()));
    assert!(!destination.exists());
    // The case reader refuses the demo case with a required field missing or a number given as text.
    let demo: serde_json::Value = read("demo.json");
    let mut missing = demo.clone();
    missing.as_object_mut().unwrap().remove("dt_day");
    let mut text = demo;
    text["steps"] = "128".into();
    for (name, broken) in [("missing", missing), ("text", text)] {
        let path = folder.join(format!("{name}.json"));
        fs::write(&path, broken.to_string()).unwrap();
        assert!(matches!(load_case(&path), Err(Error::Case(_))), "{name}");
    }
    fs::remove_dir_all(folder).unwrap();
}
