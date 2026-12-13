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
// - cases/validation/two-zone.json
// - cases/validation/observations.csv
// Whole-file guard reasons:
// cases/validation/two-zone.json — document
// cases/validation/observations.csv — document
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

import { solve } from '../src/groundwater.js';
import { casePath, loadCase } from '../setup_groundwater.js';
import { balance, closeTo } from './support.js';

test('validation', () => {
  const model = loadCase('validation/two-zone.json');
  const result = solve(model);
  const heads = result.heads.get(model.steps);
  const [header, ...lines] = readFileSync(casePath('validation/observations.csv'), 'utf8').trim().split('\n');
  const columns = header.split(',');
  const rows = lines.map((line) => Object.fromEntries(line.split(',').map((value, i) => [columns[i], value])));
  const holdout = rows.filter((row) => row.split === 'holdout');
  assert.equal(holdout.length, 6);
  const errors = holdout.map((row) => {
    const index = result.x_m.indexOf(Number(row.x_m));
    assert.ok(index >= 0, `no cell center at ${row.x_m}`);
    return heads[index] - Number(row.observed_head_m);
  });
  const rmse = Math.sqrt(errors.reduce((sum, error) => sum + error ** 2, 0) / errors.length);
  assert.ok(rmse <= 0.125);
  closeTo(rmse, 0.0524402658411, 1e-9);
  balance(model, result);
});
