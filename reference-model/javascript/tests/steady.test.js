// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Guards:
// - src/groundwater.js::solve
// - src/groundwater.js::EPSILON
// - src/groundwater.js::balanceError
// - src/groundwater.js::boundary
// - src/groundwater.js::integer
// - src/groundwater.js::number
// - src/groundwater.js::withinBalance
// - src/groundwater.js::fsum
// - cases/verification/series.json
// - cases/verification/recharge.json
// - cases/verification/mixed-pump.json
// - cases/verification/mirrored-pump.json
// Whole-file guard reasons:
// cases/verification/series.json — document
// cases/verification/recharge.json — document
// cases/verification/mixed-pump.json — document
// cases/verification/mirrored-pump.json — document
import assert from 'node:assert/strict';
import test from 'node:test';

import { solve } from '../src/groundwater.js';
import { loadCase } from '../setup_groundwater.js';
import { balance, closeTo, steadyLimit } from './support.js';

const final = (model, result) => result.heads.get(model.steps);

test('series', () => {
  const model = loadCase('verification/series.json');
  const result = solve(model);
  const heads = final(model, result);
  assert.deepEqual(result.x_m, Array.from({ length: 8 }, (_, i) => 0.25 + 0.5 * i));
  const expected = result.x_m.map((x) => 4 - Math.min(x, 1) - Math.max(x - 1, 0) / 3);
  const headLimit = steadyLimit(model, expected);
  closeTo(heads, expected, headLimit, 'heads');
  const width = model.length_m / model.cells;
  const slope = heads.slice(1).map((h, i) => (h - heads[i]) / width);
  const slopeLimit = (2 * headLimit) / width;
  closeTo(slope[0], -1, slopeLimit);
  closeTo(slope.slice(2), new Array(5).fill(-1 / 3), slopeLimit);
  const [left, right] = result.budget.at(-1);
  closeTo([left, right], [1, -1], steadyLimit(model, [1, -1]));
  // The arithmetic-mean interface flux 24/23 is the known wrong answer and must fail this limit.
  assert.ok(Math.abs(24 / 23 - left) > steadyLimit(model, [1, -1]));
  balance(model, result);
});

test('equal-zones', () => {
  const model = loadCase('verification/series.json');
  model.k_right_m_day = model.k_left_m_day;
  const result = solve(model);
  const expected = result.x_m.map((x) => 4 - x / 2);
  closeTo(final(model, result), expected, steadyLimit(model, expected));
  closeTo(result.budget.at(-1).slice(0, 2), [0.5, -0.5], steadyLimit(model, [0.5, -0.5]));
  balance(model, result);
});

test('recharge', () => {
  const model = loadCase('verification/recharge.json');
  const result = solve(model);
  const continuum = result.x_m.map((x) => 2 + (0.25 * x * (4 - x)) / (2 * 2));
  const offset = 0.00390625;
  const expected = continuum.map((value) => value + offset);
  const limit = steadyLimit(model, expected);
  const heads = final(model, result);
  closeTo(heads, expected, limit);
  closeTo(heads.map((head, i) => head - continuum[i]), new Array(model.cells).fill(offset), limit);
  closeTo(result.budget.at(-1).slice(0, 2), [-0.5, -0.5], steadyLimit(model, [-0.5, -0.5]));
  balance(model, result);
});

test('mixed-pump and mirrored-pump', () => {
  const model = loadCase('verification/mixed-pump.json');
  const mirror = loadCase('verification/mirrored-pump.json');
  const result = solve(model);
  const mirrored = solve(mirror);
  const expected = result.x_m.map((x) => 2 + (0.25 * (4 - x)) / 2 + ((0.5 - 0.25) * Math.max(1.25 - x, 0)) / 2);
  const limit = steadyLimit(model, expected);
  const heads = final(model, result);
  closeTo(heads, expected, limit);
  const width = model.length_m / model.cells;
  const slope = heads.slice(1).map((h, i) => (h - heads[i]) / width);
  closeTo(slope.slice(0, 2), [-0.25, -0.25], 4 * limit);
  closeTo(slope.slice(2), new Array(5).fill(-0.125), 4 * limit);
  closeTo(result.budget.at(-1).slice(0, 5), [0.5, -0.25, 0, 0.25, 0], steadyLimit(model, [0.5, -0.25]));
  for (const step of [1, 96]) {
    const normal = result.heads.get(step);
    closeTo(mirrored.heads.get(step), normal.slice().reverse(), steadyLimit(model, normal));
    const [left, right, ...rest] = result.budget[step - 1];
    closeTo(mirrored.budget[step - 1], [right, left, ...rest], steadyLimit(model, result.budget[step - 1]));
  }
  balance(model, result);
  balance(mirror, mirrored);
});

test('well-face', () => {
  const model = loadCase('verification/mixed-pump.json');
  const result = solve(model);
  const moved = structuredClone(model);
  moved.well.x_m = 1;
  const face = solve(moved);
  assert.deepEqual([...face.heads.keys()], [...result.heads.keys()]);
  closeTo(face.x_m, result.x_m, 1e-12);
  for (const [step, heads] of result.heads) closeTo(face.heads.get(step), heads, 1e-9);
  face.budget.forEach((row, i) => closeTo(row, result.budget[i], 1e-8));
  balance(moved, face);

  // Decimal faces can fall on opposite sides of their intended face in binary64.
  for (const [length, face_x, center_x, left_x] of [[1, 0.3, 0.35, 0.299], [0.2, 0.06, 0.07, 0.059]]) {
    const variant = structuredClone(model);
    Object.assign(variant, { cells: 10, length_m: length, interface_m: length / 2 });
    variant.well.x_m = face_x;
    const onFace = solve(variant);
    balance(variant, onFace);
    variant.well.x_m = center_x;
    const inCell = solve(variant);
    for (const [step, heads] of onFace.heads) closeTo(inCell.heads.get(step), heads, 1e-9);
    onFace.budget.forEach((row, i) => closeTo(inCell.budget[i], row, 1e-8));
    variant.well.x_m = left_x;
    const left = solve(variant);
    const a = onFace.heads.get(variant.steps);
    const b = left.heads.get(variant.steps);
    assert.ok(Math.max(...a.map((head, i) => Math.abs(head - b[i]))) > 1e-9, 'the left-cell well differs');
  }
});

test('closed-recharge', () => {
  const model = loadCase('verification/recharge.json');
  model.left = { kind: 'inflow', value: 0 };
  model.right = { kind: 'inflow', value: 0 };
  model.output_steps = Array.from({ length: model.steps + 1 }, (_, i) => i);
  const result = solve(model);
  for (const [step, heads] of result.heads) {
    const expected = 2 + (0.25 / 0.125) * step * model.dt_day;
    closeTo(heads, new Array(model.cells).fill(expected), steadyLimit(model, expected), `step ${step}`);
  }
  for (const row of result.budget) closeTo(row.slice(0, 5), [0, 0, 1, 0, 1], steadyLimit(model, 1));
  balance(model, result);

  // At this datum the representable storage increments cannot match the source.
  const huge = structuredClone(model);
  Object.assign(huge, { initial_head_m: 2 ** 55, storativity: 1, output_steps: [0, huge.steps] });
  assert.throws(() => solve(huge), { name: 'BalanceError' });
});
