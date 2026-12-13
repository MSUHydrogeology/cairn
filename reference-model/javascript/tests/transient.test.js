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
// - cases/verification/refinement.json
// Whole-file guard reasons:
// cases/verification/refinement.json — document
import assert from 'node:assert/strict';
import test from 'node:test';

import { fsum, solve } from '../src/groundwater.js';
import { loadCase } from '../setup_groundwater.js';
import { balance, closeTo } from './support.js';

const exact = (x) => 1 - x - fsum(Array.from({ length: 16 }, (_, i) => {
  const k = i + 1;
  return (2 * Math.sin(k * Math.PI * x) * Math.exp(-((k * Math.PI) ** 2) * 0.1)) / (k * Math.PI);
}));

function errors(trials) {
  return trials.map((model) => {
    const result = solve(model);
    closeTo(model.steps * model.dt_day, 0.1, 1e-12);
    const heads = result.heads.get(model.steps);
    assert.equal(heads.length, model.cells);
    balance(model, result);
    return Math.max(...heads.map((head, i) => Math.abs(head - exact(result.x_m[i]))));
  });
}

function study(name, expected, limits) {
  const cases = loadCase('verification/refinement.json')[name];
  assert.deepEqual(cases.map((c) => c.id), [4, 8, 16].map((n) => `${name}-${n}`));
  const found = errors(cases);
  found.forEach((value, i) => closeTo(value, expected[i], 0.02 * expected[i], `${name} error ${i}`));
  for (let i = 0; i < 2; i++) {
    const ratio = found[i] / found[i + 1];
    assert.ok(limits[0] <= ratio && ratio <= limits[1], `${name} ratio ${ratio}`);
  }
  return found;
}

test('space-4, space-8, space-16', () => {
  const found = study('space', [0.0224828, 0.00530547, 0.00136912], [3.5, 4.6]);
  assert.ok(found.at(-1) > 0.001);
});

test('time-4, time-8, time-16', () => {
  study('time', [0.0352781, 0.0178109, 0.00894935], [1.8, 2.2]);
});
