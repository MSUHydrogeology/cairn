// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors

const EPSILON = Number.EPSILON;

function number(value, name, positive = false) {
  if (typeof value !== 'number' || !Number.isFinite(value)) throw new RangeError(`${name} must be a finite number`);
  if (positive && value <= 0) throw new RangeError(`${name} must be positive`);
  return value;
}

function integer(value, name, minimum) {
  if (!Number.isInteger(value) || value < minimum) throw new RangeError(`${name} must be an integer of at least ${minimum}`);
  return value;
}

function boundary(model, side) {
  const { kind, value } = model[side] ?? {};
  if (kind !== 'head' && kind !== 'inflow') throw new RangeError(`${side}.kind must be head or inflow`);
  return [kind, number(value, `${side}.value`)];
}

function withinBalance(error, scale) {
  return Number.isFinite(error) && Number.isFinite(scale) && Math.abs(error) <= 1e-9 * Math.max(1, scale);
}

function balanceError(message) {
  const error = new Error(message);
  error.name = 'BalanceError';
  return error;
}

/**
 * Use the SPEC.md fields and return cell centers, requested heads and budget rates.
 * @returns {{x_m: number[], heads: Map<number, number[]>, budget: number[][],
 *   phase_seconds: {setup: number, steps: number, balance: number}}}
 * Promises:
 * - Backward Euler conserves water with half-cell fixed-head faces, series
 *   resistance at interfaces, inward-signed end rates and one cell extraction.
 * - Output heads include exactly the requested steps in order. Each budget
 *   row has left, right, recharge, well, storage and residual rates in order.
 * - A well on a cell face goes to the right-hand cell by the SPEC.md
 *   floating-point tie rule. The right end belongs to the final cell.
 * - Invalid case fields, including overflow at the final time, throw a
 *   RangeError, and a failed balance throws an Error named BalanceError.
 * - phase_seconds gives the wall time of setup, stepping and the balance checks.
 */
export function solve(model) {
  const started = performance.now();
  if (model === null || typeof model !== 'object' || typeof model.id !== 'string' || model.id === '') {
    throw new RangeError('id must be a nonempty string');
  }
  const count = integer(model.cells, 'cells', 2);
  const steps = integer(model.steps, 'steps', 1);
  const requested = model.output_steps;
  if (!Array.isArray(requested) || requested.length === 0
      || requested.some((n) => !Number.isInteger(n) || n < 0 || n > steps)
      || requested.some((n, i) => i > 0 && requested[i - 1] >= n)) {
    throw new RangeError('output_steps must be increasing integers from zero through steps');
  }
  const output = new Set(requested);

  const length = number(model.length_m, 'length_m', true);
  const width = length / count;
  const dt = number(model.dt_day, 'dt_day', true);
  if (!Number.isFinite(steps * dt)) throw new RangeError('final time (steps times dt_day) must be finite');
  const storagePerM = number(model.storativity, 'storativity', true) * width;
  const storage = storagePerM / dt;
  const initial = number(model.initial_head_m, 'initial_head_m');
  const thickness = number(model.thickness_m, 'thickness_m', true);
  const leftT = thickness * number(model.k_left_m_day, 'k_left_m_day', true);
  const rightT = thickness * number(model.k_right_m_day, 'k_right_m_day', true);
  const interface_ = number(model.interface_m, 'interface_m') / width;
  const split = Math.round(interface_);
  if (!(split > 0 && split < count) || Math.abs(interface_ - split) > 64 * EPSILON * count) {
    throw new RangeError('interface_m must be on an interior cell face');
  }

  const recharge = number(model.recharge_m_day, 'recharge_m_day');
  const location = number(model.well?.x_m, 'well.x_m');
  const pumping = number(model.well?.extraction_m2_day, 'well.extraction_m2_day');
  if (!(location >= 0 && location <= length) || pumping < 0) {
    throw new RangeError('well requires x_m within the domain and nonnegative extraction');
  }
  let coordinate = (location / length) * count;
  const nearest = Math.round(coordinate);
  if (nearest > 0 && nearest < count && Math.abs(coordinate - nearest) <= 8 * EPSILON * Math.max(1, Math.abs(coordinate))) {
    coordinate = nearest;
  }
  const pumpedCell = Math.min(count - 1, Math.floor(coordinate));

  const transmissivity = Float64Array.from({ length: count }, (_, i) => (i < split ? leftT : rightT));
  const faces = Float64Array.from({ length: count - 1 }, (_, i) => (
    1 / (width / (2 * transmissivity[i]) + width / (2 * transmissivity[i + 1]))));
  const pivots = new Float64Array(count).fill(storage);
  faces.forEach((face, i) => {
    pivots[i] += face;
    pivots[i + 1] += face;
  });
  const source = new Float64Array(count).fill(recharge * width);
  source[pumpedCell] -= pumping;
  const boundaries = [];
  for (const [cell, side] of [[0, 'left'], [count - 1, 'right']]) {
    const [kind, value] = boundary(model, side);
    const conductance = kind === 'head' ? (2 * transmissivity[cell]) / width : 0;
    pivots[cell] += conductance;
    source[cell] += kind === 'head' ? conductance * value : value;
    boundaries.push([cell, conductance, value]);
  }

  // Thomas factorization for off-diagonal entries -faces, reused at every step.
  const factors = new Float64Array(count - 1);
  for (let i = 0; i < count - 1; i++) {
    factors[i] = faces[i] / pivots[i];
    pivots[i + 1] -= factors[i] * faces[i];
  }
  const stepping = performance.now();

  const heads = new Map();
  const budget = [];
  let head = new Float64Array(count).fill(initial);
  let next = new Float64Array(count);
  if (output.has(0)) heads.set(0, Array.from(head));
  for (let step = 1; step <= steps; step++) {
    for (let i = 0; i < count; i++) next[i] = source[i] + storage * head[i];
    for (let i = 0; i < count - 1; i++) next[i + 1] += factors[i] * next[i];
    next[count - 1] /= pivots[count - 1];
    for (let i = count - 2; i >= 0; i--) next[i] = (next[i] + faces[i] * next[i + 1]) / pivots[i];
    const [left, right] = boundaries.map(([cell, conductance, value]) => (
      conductance ? conductance * (value - next[cell]) : value));
    let change = 0;
    for (let i = 0; i < count; i++) change += next[i] - head[i];
    budget.push([left, right, recharge * length, pumping, storage * change]);
    [head, next] = [next, head];
    if (output.has(step)) heads.set(step, Array.from(head));
  }
  const checking = performance.now();

  let inputVolume = 0;
  let volumeScale = 0;
  budget.forEach((row, i) => {
    const [left, right, sourceRate, wellRate, storageRate] = row;
    const residual = left + right + sourceRate - wellRate - storageRate;
    const external = Math.abs(left) + Math.abs(right) + Math.abs(sourceRate) + Math.abs(wellRate);
    if (!withinBalance(residual, external + Math.abs(storageRate))) throw balanceError(`water balance failed at step ${i + 1}`);
    row.push(residual);
    inputVolume += left + right + sourceRate - wellRate;
    volumeScale += external;
  });
  let gain = 0;
  for (const value of head) gain += value - initial;
  if (!withinBalance(storagePerM * gain - dt * inputVolume, dt * volumeScale)) {
    throw balanceError('water balance failed over the full run');
  }
  const finished = performance.now();
  return {
    x_m: Array.from({ length: count }, (_, i) => (i + 0.5) * width),
    heads,
    budget,
    phase_seconds: { setup: (stepping - started) / 1000, steps: (checking - stepping) / 1000, balance: (finished - checking) / 1000 },
  };
}
