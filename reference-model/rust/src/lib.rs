// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
use serde_json::Value;
use std::collections::BTreeMap;
use std::fmt::{self, Write as _};
use std::fs;
use std::path::Path;

const EPSILON: f64 = 2.220446049250313e-16; // 2^-52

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
/// - Solution holds the head vectors by step, the cell centers and the per-step budget of a solved case.
#[derive(Debug, Clone)]
pub struct Solution {
    pub x_m: Vec<f64>,
    /// The requested output steps, in order.
    pub steps: Vec<usize>,
    pub heads: BTreeMap<usize, Vec<f64>>,
    /// One row per step: left, right, recharge, well, storage and residual rates.
    pub budget: Vec<[f64; 6]>,
}

/// Sum of finite numbers by Shewchuk's partials, so storage and residual do not depend on term order.
///
/// Promises:
/// - fsum sums finite numbers by exact partials, so the total does not depend on term order.
pub fn fsum<I: IntoIterator<Item = f64>>(values: I) -> f64 {
    let mut partials: Vec<f64> = Vec::new();
    for value in values {
        let mut x = value;
        let mut kept = 0;
        for index in 0..partials.len() {
            let mut y = partials[index];
            if x.abs() < y.abs() {
                std::mem::swap(&mut x, &mut y);
            }
            let high = x + y;
            let low = y - (high - x);
            if low != 0.0 {
                partials[kept] = low;
                kept += 1;
            }
            x = high;
        }
        partials.truncate(kept);
        partials.push(x);
    }
    partials.iter().fold(0.0, |total, part| total + part)
}

fn field<'a>(model: &'a Value, name: &str) -> Result<&'a Value, Error> {
    model.get(name).map_or_else(|| invalid(format!("{name} is required")), Ok)
}

fn number(model: &Value, name: &str, positive: bool) -> Result<f64, Error> {
    let value = field(model, name)?.as_f64().filter(|v| v.is_finite());
    match value {
        None => invalid(format!("{name} must be a finite number")),
        Some(v) if positive && v <= 0.0 => invalid(format!("{name} must be positive")),
        Some(v) => Ok(v),
    }
}

fn integer(model: &Value, name: &str, minimum: i64) -> Result<usize, Error> {
    match field(model, name)?.as_i64() {
        Some(v) if v >= minimum => Ok(v as usize),
        _ => invalid(format!("{name} must be an integer of at least {minimum}")),
    }
}

fn boundary(model: &Value, side: &str) -> Result<(bool, f64), Error> {
    let entry = field(model, side)?;
    let head = match field(entry, "kind")?.as_str() {
        Some("head") => true,
        Some("inflow") => false,
        _ => return invalid(format!("{side}.kind must be head or inflow")),
    };
    Ok((head, number(entry, "value", false)?))
}

fn within_balance(error: f64, scale: f64) -> bool {
    error.is_finite() && scale.is_finite() && error.abs() <= 1e-9 * scale.max(1.0)
}

/// Use the SPEC.md fields of a case (a JSON value) and return centers, requested heads and budget rates.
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
pub fn solve(model: &Value) -> Result<Solution, Error> {
    match model.get("id").and_then(Value::as_str) {
        Some(id) if !id.is_empty() => {}
        _ => return invalid("id must be a nonempty string"),
    }
    let count = integer(model, "cells", 2)?;
    let steps = integer(model, "steps", 1)?;
    let requested: Vec<usize> = match field(model, "output_steps")?.as_array() {
        Some(list) if !list.is_empty() => {
            let found: Option<Vec<usize>> = list
                .iter()
                .map(|v| v.as_u64().filter(|n| (*n as usize) <= steps).map(|n| n as usize))
                .collect();
            match found {
                Some(found) if found.windows(2).all(|pair| pair[0] < pair[1]) => found,
                _ => return invalid("output_steps must be increasing integers from zero through steps"),
            }
        }
        _ => return invalid("output_steps must be increasing integers from zero through steps"),
    };

    let length_m = number(model, "length_m", true)?;
    let width = length_m / count as f64;
    let dt = number(model, "dt_day", true)?;
    if !(steps as f64 * dt).is_finite() {
        return invalid("final time (steps times dt_day) must be finite");
    }
    let storage_per_m = number(model, "storativity", true)? * width;
    let storage = storage_per_m / dt;
    let initial = number(model, "initial_head_m", false)?;
    let thickness = number(model, "thickness_m", true)?;
    let left_t = thickness * number(model, "k_left_m_day", true)?;
    let right_t = thickness * number(model, "k_right_m_day", true)?;
    let face_position = number(model, "interface_m", false)? / width;
    let split = face_position.round_ties_even();
    if !(0.0 < split && split < count as f64 && (face_position - split).abs() <= 64.0 * EPSILON * count as f64) {
        return invalid("interface_m must be on an interior cell face");
    }
    let split = split as usize;

    let recharge = number(model, "recharge_m_day", false)?;
    let well = field(model, "well")?;
    let location = number(well, "x_m", false)?;
    let pumping = number(well, "extraction_m2_day", false)?;
    if !(0.0 <= location && location <= length_m && pumping >= 0.0) {
        return invalid("well requires x_m within the domain and nonnegative extraction");
    }
    let mut coordinate = (location / length_m) * count as f64;
    let nearest = coordinate.round_ties_even();
    if 0.0 < nearest && nearest < count as f64 && (coordinate - nearest).abs() <= 8.0 * EPSILON * coordinate.abs().max(1.0) {
        coordinate = nearest;
    }
    let pumped_cell = (coordinate.floor() as usize).min(count - 1); // zero-based

    let transmissivity: Vec<f64> =
        std::iter::repeat_n(left_t, split).chain(std::iter::repeat_n(right_t, count - split)).collect();
    let faces: Vec<f64> = transmissivity
        .windows(2)
        .map(|pair| 1.0 / (width / (2.0 * pair[0]) + width / (2.0 * pair[1])))
        .collect();
    let mut diagonal = vec![storage; count];
    for (cell, face) in diagonal[1..].iter_mut().zip(&faces) {
        *cell += face;
    }
    for (cell, face) in diagonal.iter_mut().zip(&faces) {
        *cell += face;
    }
    let mut source = vec![recharge * width; count];
    source[pumped_cell] -= pumping;
    let mut boundaries: Vec<(usize, f64, f64)> = Vec::new();
    for (cell, side) in [(0, "left"), (count - 1, "right")] {
        let (fixed, value) = boundary(model, side)?;
        let conductance = if fixed { 2.0 * transmissivity[cell] / width } else { 0.0 };
        diagonal[cell] += conductance;
        source[cell] += if fixed { conductance * value } else { value };
        boundaries.push((cell, conductance, value));
    }

    // Thomas factorization for off-diagonal entries -faces, reused at every step.
    let mut pivots = diagonal.clone();
    let mut factors = vec![0.0; count - 1];
    for (i, face) in faces.iter().enumerate() {
        factors[i] = face / pivots[i];
        pivots[i + 1] -= factors[i] * face;
    }
    let advance = |old: &[f64]| -> Vec<f64> {
        let mut new: Vec<f64> = source.iter().zip(old).map(|(s, o)| s + storage * o).collect();
        for i in 0..count - 1 {
            new[i + 1] += factors[i] * new[i];
        }
        new[count - 1] /= pivots[count - 1];
        for i in (0..count - 1).rev() {
            new[i] = (new[i] + faces[i] * new[i + 1]) / pivots[i];
        }
        new
    };

    let mut heads = BTreeMap::new();
    let mut budget: Vec<[f64; 6]> = Vec::with_capacity(steps);
    let mut head = vec![initial; count];
    if requested.contains(&0) {
        heads.insert(0, head.clone());
    }
    for step in 1..=steps {
        let new = advance(&head);
        let ends: Vec<f64> = boundaries
            .iter()
            .map(|&(cell, conductance, value)| if conductance == 0.0 { value } else { conductance * (value - new[cell]) })
            .collect();
        let (left, right) = (ends[0], ends[1]);
        let storage_rate = storage * fsum(new.iter().zip(&head).map(|(n, o)| n - o));
        let rates = [left, right, recharge * length_m, pumping, storage_rate];
        let residual = fsum([left, right, rates[2], -pumping, -storage_rate]);
        if !within_balance(residual, fsum(rates.iter().map(|r| r.abs()))) {
            return Err(Error::Balance(format!("water balance failed at step {step}")));
        }
        budget.push([rates[0], rates[1], rates[2], rates[3], rates[4], residual]);
        head = new;
        if requested.contains(&step) {
            heads.insert(step, head.clone());
        }
    }

    let volume = storage_per_m * fsum(head.iter().map(|h| h - initial));
    let input_volume = dt * fsum(budget.iter().map(|row| row[0] + row[1] + row[2] - row[3]));
    let volume_scale = dt * fsum(budget.iter().flat_map(|row| row[..4].iter().map(|v| v.abs())));
    if !within_balance(volume - input_volume, volume_scale) {
        return Err(Error::Balance("water balance failed over the full run".to_string()));
    }
    Ok(Solution { x_m: (0..count).map(|i| (i as f64 + 0.5) * width).collect(), steps: requested, heads, budget })
}

/// The case (a JSON value) of a file.
///
/// Promises:
/// - load_case returns Error::Io with the path when the file cannot be read or is not JSON.
pub fn load_case(path: impl AsRef<Path>) -> Result<Value, Error> {
    let path = path.as_ref();
    let text = fs::read_to_string(path).map_err(|e| Error::Io(format!("{}: {e}", path.display())))?;
    serde_json::from_str(&text).map_err(|e| Error::Io(format!("{}: {e}", path.display())))
}

// ---------------------------------------------------------------------------
// Output
// ---------------------------------------------------------------------------

const HEAD_HEADER: &str = "step,time_day,x_m,head_m";
const BUDGET_HEADER: &str =
    "step,time_day,left_in_m2_day,right_in_m2_day,recharge_m2_day,well_out_m2_day,storage_m2_day,residual_m2_day";

/// The shortest text that reads back as the same binary64 number (a whole number has no point).
fn text(value: f64) -> String {
    let shown = format!("{value:?}");
    shown.strip_suffix(".0").map(String::from).unwrap_or(shown)
}

/// Write heads.csv and budget.csv for a solved case into `destination` (created when absent).
///
/// Promises:
/// - write_tables writes the SPEC.md CSV tables at binary64 round-trip precision, each number as the shortest text
///   that reads back as the same binary64 number (a whole number has no point).
pub fn write_tables(model: &Value, solution: &Solution, destination: impl AsRef<Path>) -> Result<(), Error> {
    let dt = model["dt_day"].as_f64().ok_or_else(|| Error::Case("dt_day must be a finite number".to_string()))?;
    let destination = destination.as_ref();
    let io = |e: std::io::Error| Error::Io(format!("{}: {e}", destination.display()));
    fs::create_dir_all(destination).map_err(io)?;
    let mut heads = format!("{HEAD_HEADER}\n");
    for step in &solution.steps {
        for (x, head) in solution.x_m.iter().zip(&solution.heads[step]) {
            let _ = writeln!(heads, "{step},{},{},{}", text(*step as f64 * dt), text(*x), text(*head));
        }
    }
    fs::write(destination.join("heads.csv"), heads).map_err(io)?;
    let mut budget = format!("{BUDGET_HEADER}\n");
    for (index, rates) in solution.budget.iter().enumerate() {
        let step = index + 1;
        let cells: Vec<String> = rates.iter().map(|rate| text(*rate)).collect();
        let _ = writeln!(budget, "{step},{},{}", text(step as f64 * dt), cells.join(","));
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
    let departure = fsum((1..=16).map(|k| {
        let k = k as f64;
        2.0 * (k * std::f64::consts::PI * u).sin() * (-(k * std::f64::consts::PI).powi(2) * tau).exp()
            / (k * std::f64::consts::PI)
    }));
    right + (left - right) * (1.0 - u - departure)
}

fn profiles(model: &Value, solution: &Solution) -> Vec<Curve> {
    let length_m = model["length_m"].as_f64().unwrap_or(0.0);
    let dt = model["dt_day"].as_f64().unwrap_or(0.0);
    let (left, right) = (&model["left"], &model["right"]);
    let diffusivity = model["thickness_m"].as_f64().unwrap_or(0.0) * model["k_left_m_day"].as_f64().unwrap_or(0.0)
        / model["storativity"].as_f64().unwrap_or(1.0);
    let reference = left["kind"] == "head"
        && right["kind"] == "head"
        && right["value"].as_f64() == model["initial_head_m"].as_f64()
        && model["k_left_m_day"].as_f64() == model["k_right_m_day"].as_f64()
        && model["recharge_m_day"].as_f64() == Some(0.0)
        && model["well"]["extraction_m2_day"].as_f64() == Some(0.0);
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
            let (l, r) = (left["value"].as_f64().unwrap_or(0.0), right["value"].as_f64().unwrap_or(0.0));
            let heads = xs.iter().map(|&x| exact(x, length_m, time, diffusivity, l, r)).collect();
            found.push(Curve { step, time, kind: "Exact", xs, heads });
        }
    }
    found
}

fn escape(content: &str) -> String {
    content.replace('&', "&amp;").replace('<', "&lt;").replace('>', "&gt;").replace('"', "&quot;")
}

/// `value` to `digits` significant digits, without trailing zeros.
fn shown(value: f64, digits: usize) -> String {
    let rounded: f64 = format!("{:.*e}", digits.saturating_sub(1), value).parse().unwrap_or(value);
    text(rounded)
}

/// Write the positive-time model profiles of a solved case to an SVG file.
///
/// Promises:
/// - write_svg writes the positive-time profiles with labeled exact overlays.
pub fn write_svg(model: &Value, solution: &Solution, destination: impl AsRef<Path>) -> Result<(), Error> {
    let curves = profiles(model, solution);
    if curves.is_empty() {
        return invalid("the plot needs at least one positive output step");
    }
    let low = curves.iter().flat_map(|c| c.heads.iter().copied()).fold(f64::INFINITY, f64::min);
    let high = curves.iter().flat_map(|c| c.heads.iter().copied()).fold(f64::NEG_INFINITY, f64::max);
    let pad = 0.05 * if high - low == 0.0 { high.abs().max(1.0) } else { high - low };
    let (low, high) = (low - pad, high + pad);
    let length_m = model["length_m"].as_f64().unwrap_or(1.0);
    let (left, top, width, height) = (82.0, 42.0, 526.0, 300.0);
    let bottom = top + height;
    let legend = bottom + 84.0;
    let sx = |x: f64| left + width * x / length_m;
    let sy = |head: f64| top + height * (high - head) / (high - low);
    let mut out: Vec<String> = Vec::new();
    let line = |out: &mut Vec<String>, x0: f64, y0: f64, x1: f64, y1: f64, color: &str, extra: &str| {
        out.push(format!(
            "<line x1=\"{}\" y1=\"{}\" x2=\"{}\" y2=\"{}\" stroke=\"{color}\"{extra}/>",
            text(x0),
            text(y0),
            text(x1),
            text(y1)
        ));
    };
    let label = |out: &mut Vec<String>, x: f64, y: f64, content: &str, attrs: &str| {
        out.push(format!("<text x=\"{}\" y=\"{}\"{attrs}>{}</text>", text(x), text(y), escape(content)));
    };
    let id = model["id"].as_str().unwrap_or("");
    out.push(format!("<title>{}</title>", escape(&format!("Groundwater head profiles, {id}"))));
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
        let joined = |values: &[f64]| values.iter().map(|v| text(*v)).collect::<Vec<_>>().join(" ");
        out.push(format!(
            "<polyline points=\"{}\" fill=\"none\" stroke=\"{color}\" stroke-width=\"2\"{dash} data-kind=\"{}\" data-step=\"{}\" data-time-day=\"{}\" data-x-m=\"{}\" data-head-m=\"{}\"><title>{}</title></polyline>",
            points.join(" "),
            curve.kind.to_lowercase(),
            curve.step,
            text(curve.time),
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
        text(rows),
        out.join("\n")
    );
    let destination = destination.as_ref();
    fs::write(destination, svg).map_err(|e| Error::Io(format!("{}: {e}", destination.display())))
}
