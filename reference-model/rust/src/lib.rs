// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use std::fmt::{self, Write as _};
use std::fs;
use std::path::Path;
use std::time::Instant;

/// Promises:
/// - Error says whether a case field (Case), a water balance (Balance) or a file (Io) failed, with the reason.
#[derive(Debug, Clone, PartialEq)]
pub enum Error {
    /// A case field is missing or invalid.
    Case(String),
    /// A water balance check failed.
    Balance(String),
    /// A file could not be read or written.
    Io(String),
}

impl fmt::Display for Error {
    /// Promises:
    /// - fmt shows the reason, after "BalanceError: " for a failed balance.
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Error::Case(message) => write!(f, "{message}"),
            Error::Balance(message) => write!(f, "BalanceError: {message}"),
            Error::Io(message) => write!(f, "{message}"),
        }
    }
}

impl std::error::Error for Error {}

fn invalid<T>(message: impl Into<String>) -> Result<T, Error> {
    Err(Error::Case(message.into()))
}

/// Promises:
/// - Kind names a boundary condition: a prescribed head or a prescribed inflow.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Kind {
    Head,
    Inflow,
}

/// Promises:
/// - Boundary holds one end's condition and its value (head in m or inflow in m2/day).
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct Boundary {
    pub kind: Kind,
    pub value: f64,
}

/// Promises:
/// - Well holds the pumping position (m) and extraction rate (m2/day).
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct Well {
    pub x_m: f64,
    pub extraction_m2_day: f64,
}

/// The SPEC.md case fields; every field is required.
///
/// Promises:
/// - Case holds the fields of one SPEC.md case, read from JSON with every field required.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct Case {
    pub id: String,
    pub length_m: f64,
    pub cells: usize,
    pub thickness_m: f64,
    pub storativity: f64,
    pub interface_m: f64,
    pub k_left_m_day: f64,
    pub k_right_m_day: f64,
    pub initial_head_m: f64,
    pub left: Boundary,
    pub right: Boundary,
    pub recharge_m_day: f64,
    pub well: Well,
    pub dt_day: f64,
    pub steps: usize,
    pub output_steps: Vec<usize>,
}

/// Promises:
/// - Phases holds the wall time in seconds of setup, stepping and the balance checks of one solve.
#[derive(Debug, Clone, Copy, PartialEq, Default)]
pub struct Phases {
    pub setup: f64,
    pub steps: f64,
    pub balance: f64,
}

/// Promises:
/// - Solution holds the head vectors by step, the cell centers, the per-step budget and the phase times of a solved
///   case.
#[derive(Debug, Clone)]
pub struct Solution {
    pub x_m: Vec<f64>,
    /// The requested output steps, in order.
    pub steps: Vec<usize>,
    pub heads: BTreeMap<usize, Vec<f64>>,
    /// One row per step: left, right, recharge, well, storage and residual rates.
    pub budget: Vec<[f64; 6]>,
    pub phase_seconds: Phases,
}

fn finite(value: f64, name: &str) -> Result<f64, Error> {
    if value.is_finite() {
        Ok(value)
    } else {
        invalid(format!("{name} must be a finite number"))
    }
}

fn positive(value: f64, name: &str) -> Result<f64, Error> {
    if finite(value, name)? > 0.0 {
        Ok(value)
    } else {
        invalid(format!("{name} must be positive"))
    }
}

fn within_balance(error: f64, scale: f64) -> bool {
    error.is_finite() && scale.is_finite() && error.abs() <= 1e-9 * scale.max(1.0)
}

/// Use the SPEC.md fields of a case and return centers, requested heads and budget rates.
///
/// Promises:
/// - solve conserves water with backward Euler, half-cell fixed-head faces, series
///   resistance at interfaces, inward-signed end rates and one cell extraction.
/// - The solution holds exactly the requested output steps. Each budget row has left, right,
///   recharge, well, storage and residual rates in order.
/// - A well on a cell face goes to the right-hand cell by the SPEC.md floating-point tie rule.
///   The right end belongs to the final cell.
/// - An invalid case field, including overflow at the final time, returns Error::Case and a
///   failed balance returns Error::Balance.
/// - phase_seconds gives the wall time of setup, stepping and the balance checks.
pub fn solve(model: &Case) -> Result<Solution, Error> {
    let started = Instant::now();
    if model.id.is_empty() {
        return invalid("id must be a nonempty string");
    }
    let (count, steps) = (model.cells, model.steps);
    if count < 2 {
        return invalid("cells must be an integer of at least 2");
    }
    if steps < 1 {
        return invalid("steps must be an integer of at least 1");
    }
    let requested = &model.output_steps;
    if requested.is_empty() || requested.iter().any(|&n| n > steps) || requested.windows(2).any(|pair| pair[0] >= pair[1]) {
        return invalid("output_steps must be increasing integers from zero through steps");
    }

    let length_m = positive(model.length_m, "length_m")?;
    let width = length_m / count as f64;
    let dt = positive(model.dt_day, "dt_day")?;
    if !(steps as f64 * dt).is_finite() {
        return invalid("final time (steps times dt_day) must be finite");
    }
    let storage_per_m = positive(model.storativity, "storativity")? * width;
    let storage = storage_per_m / dt;
    let initial = finite(model.initial_head_m, "initial_head_m")?;
    let thickness = positive(model.thickness_m, "thickness_m")?;
    let left_t = thickness * positive(model.k_left_m_day, "k_left_m_day")?;
    let right_t = thickness * positive(model.k_right_m_day, "k_right_m_day")?;
    let face_position = finite(model.interface_m, "interface_m")? / width;
    let split = face_position.round();
    if !(0.0 < split && split < count as f64 && (face_position - split).abs() <= 64.0 * f64::EPSILON * count as f64) {
        return invalid("interface_m must be on an interior cell face");
    }
    let split = split as usize;

    let recharge = finite(model.recharge_m_day, "recharge_m_day")?;
    let location = finite(model.well.x_m, "well.x_m")?;
    let pumping = finite(model.well.extraction_m2_day, "well.extraction_m2_day")?;
    if !(0.0 <= location && location <= length_m && pumping >= 0.0) {
        return invalid("well requires x_m within the domain and nonnegative extraction");
    }
    let mut coordinate = (location / length_m) * count as f64;
    let nearest = coordinate.round();
    if 0.0 < nearest && nearest < count as f64 && (coordinate - nearest).abs() <= 8.0 * f64::EPSILON * coordinate.abs().max(1.0) {
        coordinate = nearest;
    }
    let pumped_cell = (coordinate.floor() as usize).min(count - 1); // zero-based

    let transmissivity: Vec<f64> =
        std::iter::repeat_n(left_t, split).chain(std::iter::repeat_n(right_t, count - split)).collect();
    let faces: Vec<f64> = transmissivity
        .windows(2)
        .map(|pair| 1.0 / (width / (2.0 * pair[0]) + width / (2.0 * pair[1])))
        .collect();
    let mut pivots = vec![storage; count];
    for (cell, face) in pivots[1..].iter_mut().zip(&faces) {
        *cell += face;
    }
    for (cell, face) in pivots.iter_mut().zip(&faces) {
        *cell += face;
    }
    let mut source = vec![recharge * width; count];
    source[pumped_cell] -= pumping;
    let mut boundaries: Vec<(usize, f64, f64)> = Vec::new();
    for (cell, side, end) in [(0, "left", model.left), (count - 1, "right", model.right)] {
        let value = finite(end.value, &format!("{side}.value"))?;
        let fixed = end.kind == Kind::Head;
        let conductance = if fixed { 2.0 * transmissivity[cell] / width } else { 0.0 };
        pivots[cell] += conductance;
        source[cell] += if fixed { conductance * value } else { value };
        boundaries.push((cell, conductance, value));
    }

    // Thomas factorization for off-diagonal entries -faces, reused at every step.
    let mut factors = vec![0.0; count - 1];
    for (i, face) in faces.iter().enumerate() {
        factors[i] = face / pivots[i];
        pivots[i + 1] -= factors[i] * face;
    }
    let stepping = Instant::now();

    let mut heads = BTreeMap::new();
    let mut budget: Vec<[f64; 6]> = Vec::with_capacity(steps);
    let mut head = vec![initial; count];
    let mut next = vec![0.0; count];
    if requested.contains(&0) {
        heads.insert(0, head.clone());
    }
    for step in 1..=steps {
        for (i, value) in next.iter_mut().enumerate() {
            *value = source[i] + storage * head[i];
        }
        for i in 0..count - 1 {
            next[i + 1] += factors[i] * next[i];
        }
        next[count - 1] /= pivots[count - 1];
        for i in (0..count - 1).rev() {
            next[i] = (next[i] + faces[i] * next[i + 1]) / pivots[i];
        }
        let end = |(cell, conductance, value): (usize, f64, f64)| {
            if conductance == 0.0 { value } else { conductance * (value - next[cell]) }
        };
        let storage_rate = storage * next.iter().zip(&head).map(|(n, o)| n - o).sum::<f64>();
        budget.push([end(boundaries[0]), end(boundaries[1]), recharge * length_m, pumping, storage_rate, 0.0]);
        std::mem::swap(&mut head, &mut next);
        if requested.contains(&step) {
            heads.insert(step, head.clone());
        }
    }
    let checking = Instant::now();

    for (index, row) in budget.iter_mut().enumerate() {
        row[5] = row[0] + row[1] + row[2] - row[3] - row[4];
        if !within_balance(row[5], row[..5].iter().map(|r| r.abs()).sum()) {
            return Err(Error::Balance(format!("water balance failed at step {}", index + 1)));
        }
    }
    let volume = storage_per_m * head.iter().map(|h| h - initial).sum::<f64>();
    let input_volume = dt * budget.iter().map(|row| row[0] + row[1] + row[2] - row[3]).sum::<f64>();
    let volume_scale = dt * budget.iter().flat_map(|row| row[..4].iter().map(|v| v.abs())).sum::<f64>();
    if !within_balance(volume - input_volume, volume_scale) {
        return Err(Error::Balance("water balance failed over the full run".to_string()));
    }
    let phase_seconds = Phases {
        setup: (stepping - started).as_secs_f64(),
        steps: (checking - stepping).as_secs_f64(),
        balance: checking.elapsed().as_secs_f64(),
    };
    Ok(Solution {
        x_m: (0..count).map(|i| (i as f64 + 0.5) * width).collect(),
        steps: requested.clone(),
        heads,
        budget,
        phase_seconds,
    })
}

/// The case of a file.
///
/// Promises:
/// - load_case returns Error::Io with the path when the file cannot be read or is not JSON, and Error::Case when a
///   case field is missing or has the wrong type.
pub fn load_case(path: impl AsRef<Path>) -> Result<Case, Error> {
    let path = path.as_ref();
    let text = fs::read_to_string(path).map_err(|e| Error::Io(format!("{}: {e}", path.display())))?;
    serde_json::from_str(&text).map_err(|e| {
        let message = format!("{}: {e}", path.display());
        if e.is_data() { Error::Case(message) } else { Error::Io(message) }
    })
}

// ---------------------------------------------------------------------------
// Output
// ---------------------------------------------------------------------------

const HEAD_HEADER: &str = "step,time_day,x_m,head_m";
const BUDGET_HEADER: &str =
    "step,time_day,left_in_m2_day,right_in_m2_day,recharge_m2_day,well_out_m2_day,storage_m2_day,residual_m2_day";

/// Write heads.csv and budget.csv for a solved case into `destination` (created when absent).
///
/// Promises:
/// - write_tables writes the SPEC.md CSV tables at binary64 round-trip precision, each number in Rust's standard
///   decimal form, which reads back as the same binary64 number.
pub fn write_tables(model: &Case, solution: &Solution, destination: impl AsRef<Path>) -> Result<(), Error> {
    let dt = model.dt_day;
    let destination = destination.as_ref();
    let io = |e: std::io::Error| Error::Io(format!("{}: {e}", destination.display()));
    fs::create_dir_all(destination).map_err(io)?;
    let mut heads = format!("{HEAD_HEADER}\n");
    for step in &solution.steps {
        for (x, head) in solution.x_m.iter().zip(&solution.heads[step]) {
            let _ = writeln!(heads, "{step},{},{x},{head}", *step as f64 * dt);
        }
    }
    fs::write(destination.join("heads.csv"), heads).map_err(io)?;
    let mut budget = format!("{BUDGET_HEADER}\n");
    for (index, rates) in solution.budget.iter().enumerate() {
        let step = index + 1;
        let cells: Vec<String> = rates.iter().map(f64::to_string).collect();
        let _ = writeln!(budget, "{step},{},{}", step as f64 * dt, cells.join(","));
    }
    fs::write(destination.join("budget.csv"), budget).map_err(io)?;
    Ok(())
}

struct Curve {
    step: usize,
    time: f64,
    kind: &'static str,
    xs: Vec<f64>,
    heads: Vec<f64>,
}

/// The exact finite-interval head at x (m) and time (day); see SPEC.md "Transient and refinement".
fn exact(x: f64, length_m: f64, time: f64, diffusivity: f64, left: f64, right: f64) -> f64 {
    let u = x / length_m;
    let tau = diffusivity * time / length_m.powi(2);
    let departure: f64 = (1..=16)
        .map(|k| {
            let k = k as f64;
            2.0 * (k * std::f64::consts::PI * u).sin() * (-(k * std::f64::consts::PI).powi(2) * tau).exp()
                / (k * std::f64::consts::PI)
        })
        .sum();
    right + (left - right) * (1.0 - u - departure)
}

fn profiles(model: &Case, solution: &Solution) -> Vec<Curve> {
    let (length_m, dt) = (model.length_m, model.dt_day);
    let (left, right) = (model.left, model.right);
    let diffusivity = model.thickness_m * model.k_left_m_day / model.storativity;
    let reference = left.kind == Kind::Head
        && right.kind == Kind::Head
        && right.value == model.initial_head_m
        && model.k_left_m_day == model.k_right_m_day
        && model.recharge_m_day == 0.0
        && model.well.extraction_m2_day == 0.0;
    let mut found = Vec::new();
    for &step in &solution.steps {
        if step == 0 {
            continue;
        }
        let time = step as f64 * dt;
        found.push(Curve { step, time, kind: "Model", xs: solution.x_m.clone(), heads: solution.heads[&step].clone() });
        if reference && diffusivity * time / length_m.powi(2) >= 0.025 {
            let mut xs = vec![0.0];
            xs.extend(&solution.x_m);
            xs.push(length_m);
            let heads = xs.iter().map(|&x| exact(x, length_m, time, diffusivity, left.value, right.value)).collect();
            found.push(Curve { step, time, kind: "Exact", xs, heads });
        }
    }
    found
}

fn escape(content: &str) -> String {
    content.replace('&', "&amp;").replace('<', "&lt;").replace('>', "&gt;").replace('"', "&quot;")
}

/// `value` to `digits` significant digits, for labels and coordinates.
fn shown(value: f64, digits: usize) -> String {
    let rounded: f64 = format!("{:.*e}", digits.saturating_sub(1), value).parse().unwrap_or(value);
    rounded.to_string()
}

/// Write the positive-time model profiles of a solved case to an SVG file.
///
/// Promises:
/// - write_svg writes the positive-time profiles with labeled exact overlays.
pub fn write_svg(model: &Case, solution: &Solution, destination: impl AsRef<Path>) -> Result<(), Error> {
    let curves = profiles(model, solution);
    if curves.is_empty() {
        return invalid("the plot needs at least one positive output step");
    }
    let low = curves.iter().flat_map(|c| c.heads.iter().copied()).fold(f64::INFINITY, f64::min);
    let high = curves.iter().flat_map(|c| c.heads.iter().copied()).fold(f64::NEG_INFINITY, f64::max);
    let pad = 0.05 * if high - low == 0.0 { high.abs().max(1.0) } else { high - low };
    let (low, high) = (low - pad, high + pad);
    let length_m = model.length_m;
    let (left, top, width, height) = (82.0, 42.0, 526.0, 300.0);
    let bottom = top + height;
    let legend = bottom + 84.0;
    let sx = |x: f64| left + width * x / length_m;
    let sy = |head: f64| top + height * (high - head) / (high - low);
    let mut out: Vec<String> = Vec::new();
    let line = |out: &mut Vec<String>, x0: f64, y0: f64, x1: f64, y1: f64, color: &str, extra: &str| {
        out.push(format!(
            "<line x1=\"{x0}\" y1=\"{y0}\" x2=\"{x1}\" y2=\"{y1}\" stroke=\"{color}\"{extra}/>"
        ));
    };
    let label = |out: &mut Vec<String>, x: f64, y: f64, content: &str, attrs: &str| {
        out.push(format!("<text x=\"{x}\" y=\"{y}\"{attrs}>{}</text>", escape(content)));
    };
    out.push(format!("<title>{}</title>", escape(&format!("Groundwater head profiles, {}", model.id))));
    out.push("<rect width=\"100%\" height=\"100%\" fill=\"white\"/>".to_string());
    for index in 0..=4 {
        let fraction = index as f64 / 4.0;
        let value = low + (high - low) * fraction;
        line(&mut out, left, sy(value), left + width, sy(value), "#e2e8f0", "");
        label(&mut out, left - 9.0, sy(value) + 4.0, &shown(value, 3), " text-anchor=\"end\"");
        label(&mut out, sx(length_m * fraction), bottom + 19.0, &shown(length_m * fraction, 3), " text-anchor=\"middle\"");
    }
    line(&mut out, left, top, left, bottom, "#334155", "");
    line(&mut out, left, bottom, left + width, bottom, "#334155", "");
    label(&mut out, 345.0, bottom + 44.0, "Distance (m)", " text-anchor=\"middle\"");
    label(&mut out, 24.0, 192.0, "Head (m)", " transform=\"rotate(-90 24 192)\" text-anchor=\"middle\"");
    label(&mut out, left, legend - 20.0, "Time (days)", " font-weight=\"bold\"");
    let palette = ["#1251a0", "#a84515", "#137354", "#7e3987", "#57530d"];
    let mut colors: BTreeMap<usize, &str> = BTreeMap::new();
    for (index, curve) in curves.iter().enumerate() {
        let next = palette[colors.len() % palette.len()];
        let color = *colors.entry(curve.step).or_insert(next);
        let name = format!("{}, {} days", curve.kind, shown(curve.time, 6));
        let row = legend + 23.0 * index as f64;
        let points: Vec<String> = curve
            .xs
            .iter()
            .zip(&curve.heads)
            .map(|(x, h)| format!("{},{}", shown(sx(*x), 12), shown(sy(*h), 12)))
            .collect();
        let dash = if curve.kind == "Exact" { " stroke-dasharray=\"6 4\"" } else { "" };
        let joined = |values: &[f64]| values.iter().map(f64::to_string).collect::<Vec<_>>().join(" ");
        out.push(format!(
            "<polyline points=\"{}\" fill=\"none\" stroke=\"{color}\" stroke-width=\"2\"{dash} data-kind=\"{}\" data-step=\"{}\" data-time-day=\"{}\" data-x-m=\"{}\" data-head-m=\"{}\"><title>{}</title></polyline>",
            points.join(" "),
            curve.kind.to_lowercase(),
            curve.step,
            curve.time,
            joined(&curve.xs),
            joined(&curve.heads),
            escape(&name)
        ));
        line(&mut out, left, row - 4.0, left + 26.0, row - 4.0, color, dash);
        label(&mut out, left + 36.0, row, &name, "");
    }
    let rows = legend + 24.0 * curves.len() as f64;
    let svg = format!(
        "<?xml version=\"1.0\" encoding=\"utf-8\"?>\n<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 650 {}\" font-family=\"sans-serif\" font-size=\"13\" role=\"img\" aria-label=\"Groundwater head profiles\">\n{}\n</svg>\n",
        rows,
        out.join("\n")
    );
    let destination = destination.as_ref();
    fs::write(destination, svg).map_err(|e| Error::Io(format!("{}: {e}", destination.display())))
}
