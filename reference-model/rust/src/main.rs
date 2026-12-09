// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Promises:
// - The run command writes the SPEC.md CSV tables and refuses a nonfinite final time
//   before creating its output directory.
// - The plot command writes the SVG with positive-time head profiles.
// Usage: cargo run --release -- run|plot case.json destination
use groundwater::{load_case, solve, write_svg, write_tables};
use std::process::ExitCode;

fn main() -> ExitCode {
    let arguments: Vec<String> = std::env::args().skip(1).collect();
    if arguments.len() != 3 || !matches!(arguments[0].as_str(), "run" | "plot") {
        eprintln!("usage: cargo run --release -- run|plot case.json destination");
        return ExitCode::from(2);
    }
    let outcome = load_case(&arguments[1]).and_then(|model| {
        let solution = solve(&model)?;
        if arguments[0] == "run" {
            write_tables(&model, &solution, &arguments[2])
        } else {
            write_svg(&model, &solution, &arguments[2])
        }
    });
    match outcome {
        Ok(()) => ExitCode::SUCCESS,
        Err(error) => {
            eprintln!("groundwater: {error}");
            ExitCode::from(1)
        }
    }
}
