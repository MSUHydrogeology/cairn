// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors

const EPSILON = 2 ** -52;

/**
 * Sum of finite numbers by Shewchuk's partials, so storage and residual do not depend on the order of terms.
 * Promises:
 * - fsum sums finite numbers by exact partials, so the total does not depend on the order of terms.
 */
export function fsum(values) {
  const partials = [];
  for (let x of values) {
    let i = 0;
    for (let y of partials) {
      if (Math.abs(x) < Math.abs(y)) [x, y] = [y, x];
      const high = x + y;
      const low = y - (high - x);
      if (low) partials[i++] = low;
      x = high;
    }
    partials.length = i;
    partials.push(x);
  }
  return partials.reduce((total, part) => total + part, 0);
}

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
 * @returns {{x_m: number[], heads: Map<number, number[]>, budget: number[][]}}
 * Promises:
 * - Backward Euler conserves water with half-cell fixed-head faces, series
 *   resistance at interfaces, inward-signed end rates and one cell extraction.
 * - Output heads include exactly the requested steps in order. Each budget
 *   row has left, right, recharge, well, storage and residual rates in order.
 * - A well on a cell face goes to the right-hand cell by the SPEC.md
 *   floating-point tie rule. The right end belongs to the final cell.
 * - Invalid case fields, including overflow at the final time, throw a
 *   RangeError, and a failed balance throws an Error named BalanceError.
 */
export function solve(model) {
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

  const transmissivity = Array.from({ length: count }, (_, i) => (i < split ? leftT : rightT));
  const faces = Array.from({ length: count - 1 }, (_, i) => (
    1 / (width / (2 * transmissivity[i]) + width / (2 * transmissivity[i + 1]))));
  const diagonal = new Array(count).fill(storage);
  faces.forEach((face, i) => {
    diagonal[i] += face;
    diagonal[i + 1] += face;
  });
  const source = new Array(count).fill(recharge * width);
  source[pumpedCell] -= pumping;
  const boundaries = [];
  for (const [cell, side] of [[0, 'left'], [count - 1, 'right']]) {
    const [kind, value] = boundary(model, side);
    const conductance = kind === 'head' ? (2 * transmissivity[cell]) / width : 0;
    diagonal[cell] += conductance;
    source[cell] += kind === 'head' ? conductance * value : value;
    boundaries.push([cell, conductance, value]);
  }

  // Thomas factorization for off-diagonal entries -faces, reused at every step.
  const pivots = diagonal.slice();
  const factors = faces.map((face, i) => {
    const factor = face / pivots[i];
    pivots[i + 1] -= factor * face;
    return factor;
  });
  const advance = (old) => {
    const next = source.map((rate, i) => rate + storage * old[i]);
    for (let i = 0; i < factors.length; i++) next[i + 1] += factors[i] * next[i];
    next[count - 1] /= pivots[count - 1];
    for (let i = faces.length - 1; i >= 0; i--) next[i] = (next[i] + faces[i] * next[i + 1]) / pivots[i];
    return next;
  };

  const heads = new Map();
  const budget = [];
  let head = new Array(count).fill(initial);
  if (output.has(0)) heads.set(0, head.slice());
  for (let step = 1; step <= steps; step++) {
    const next = advance(head);
    const [left, right] = boundaries.map(([cell, conductance, value]) => (
      conductance ? conductance * (value - next[cell]) : value));
    const storageRate = storage * fsum(next.map((after, i) => after - head[i]));
    const rates = [left, right, recharge * length, pumping, storageRate];
    const residual = fsum([left, right, rates[2], -pumping, -storageRate]);
    if (!withinBalance(residual, fsum(rates.map(Math.abs)))) throw balanceError(`water balance failed at step ${step}`);
    budget.push([...rates, residual]);
    head = next;
    if (output.has(step)) heads.set(step, head.slice());
  }

  const volume = storagePerM * fsum(head.map((value) => value - initial));
  const inputVolume = dt * fsum(budget.map(([left, right, sourceRate, wellRate]) => left + right + sourceRate - wellRate));
  const volumeScale = dt * fsum(budget.flatMap((row) => row.slice(0, 4).map(Math.abs)));
  if (!withinBalance(volume - inputVolume, volumeScale)) throw balanceError('water balance failed over the full run');
  return { x_m: Array.from({ length: count }, (_, i) => (i + 0.5) * width), heads, budget };
}
