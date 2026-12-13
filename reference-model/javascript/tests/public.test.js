// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Guards:
// - src/command.js::execute
// - src/output.js::writeTables
// - src/output.js::BUDGET_HEADER
// - src/output.js::HEAD_HEADER
// - src/output.js::text
// - src/output.js::writeSvg
// - src/output.js::escape
// - src/output.js::exact
// - src/output.js::general
// - src/output.js::profiles
// - src/output.js::significant
// - src/groundwater.js::solve
// - src/groundwater.js::EPSILON
// - src/groundwater.js::balanceError
// - src/groundwater.js::boundary
// - src/groundwater.js::integer
// - src/groundwater.js::number
// - src/groundwater.js::withinBalance
// - src/groundwater.js::fsum
// - cases/demo.json
// Whole-file guard reasons:
// cases/demo.json — document
import assert from 'node:assert/strict';
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';

import { execute } from '../src/command.js';
import { fsum, solve } from '../src/groundwater.js';
import { writeSvg, writeTables } from '../src/output.js';
import { loadCase } from '../setup_groundwater.js';
import { balance, closeTo } from './support.js';

const folder = () => mkdtempSync(join(tmpdir(), 'groundwater-'));

test('demo tables', () => {
  const model = loadCase('demo.json');
  const result = solve(model);
  const out = folder();
  try {
    writeTables(model, result, out);
    const read = (name) => readFileSync(join(out, name), 'utf8').trimEnd().split('\n').map((line) => line.split(','));
    const [headHeader, ...heads] = read('heads.csv');
    const [budgetHeader, ...budget] = read('budget.csv');
    assert.deepEqual(headHeader, ['step', 'time_day', 'x_m', 'head_m']);
    assert.deepEqual(budgetHeader, ['step', 'time_day', 'left_in_m2_day', 'right_in_m2_day', 'recharge_m2_day',
      'well_out_m2_day', 'storage_m2_day', 'residual_m2_day']);
    assert.equal(heads.length, model.output_steps.length * model.cells);
    assert.equal(budget.length, model.steps);
    assert.ok([...heads, ...budget].every((row) => row.every((value) => Number.isFinite(Number(value)))));
    heads.forEach((row, i) => {
      const step = model.output_steps[Math.floor(i / model.cells)];
      assert.equal(Number(row[0]), step);
      closeTo(Number(row[1]), step * model.dt_day, 1e-12);
      closeTo(Number(row[2]), result.x_m[i % model.cells], 1e-12);
      if (step === 0) assert.equal(Number(row[3]), 0);
      assert.equal(Number(row[3]), result.heads.get(step)[i % model.cells]);
    });
    budget.forEach((row, i) => {
      assert.equal(Number(row[0]), i + 1);
      closeTo(Number(row[1]), (i + 1) * model.dt_day, 1e-12);
      row.slice(2).forEach((value, j) => assert.equal(Number(value), result.budget[i][j]));
    });
    balance(model, result);
    const stored = fsum(result.heads.get(model.steps)) * 0.125 / model.cells;
    const entered = model.dt_day * fsum(result.budget.map(([l, r, g, w]) => l + r + g - w));
    closeTo(stored, entered, 1e-9 * Math.max(1, model.dt_day * fsum(result.budget.flatMap((row) => row.slice(0, 4).map(Math.abs)))));
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});

const attribute = (tag, name) => new RegExp(`${name}="([^"]*)"`).exec(tag)?.[1];

test('demo plot', () => {
  const model = loadCase('demo.json');
  const result = solve(model);
  const out = folder();
  try {
    const path = join(out, 'heads.svg');
    writeSvg(model, result, path);
    const svg = readFileSync(path, 'utf8');
    const labels = new Set([...svg.matchAll(/<text[^>]*>([^<]*)<\/text>/g)].map((m) => m[1]));
    for (const label of ['Distance (m)', 'Head (m)', 'Time (days)']) assert.ok(labels.has(label), label);
    for (const kind of ['Model', 'Exact']) for (const time of [0.025, 0.05, 0.1]) assert.ok(labels.has(`${kind}, ${time} days`));
    const curves = new Map([...svg.matchAll(/<polyline[^>]*>/g)].map((m) => [`${attribute(m[0], 'data-kind')}/${attribute(m[0], 'data-step')}`, m[0]]));
    assert.equal(curves.size, 6);
    const numbers = (value) => value.split(' ').map(Number);
    [[32, 0.025], [64, 0.05], [128, 0.1]].forEach(([step, time]) => {
      const modeled = curves.get(`model/${step}`);
      const exact = curves.get(`exact/${step}`);
      assert.equal(attribute(modeled, 'stroke'), attribute(exact, 'stroke'));
      assert.ok(attribute(exact, 'stroke-dasharray') && !attribute(modeled, 'stroke-dasharray'));
      assert.equal(Number(attribute(exact, 'data-time-day')), time);
      const xs = numbers(attribute(exact, 'data-x-m'));
      assert.deepEqual(xs, [0, ...result.x_m, 1]);
      assert.deepEqual(numbers(attribute(modeled, 'data-head-m')), result.heads.get(step));
      const expected = xs.map((x) => 1 - x - (2 / Math.PI) * fsum(Array.from({ length: 16 }, (_, i) => (
        Math.sin((i + 1) * Math.PI * x) * Math.exp(-time * ((i + 1) * Math.PI) ** 2)) / (i + 1))));
      closeTo(numbers(attribute(exact, 'data-head-m')), expected, 1e-9);
      const points = attribute(exact, 'points').split(' ').map((p) => p.split(',').map(Number));
      const [[x0, y1], [x1, y0]] = [points[0], points.at(-1)];
      assert.ok(x0 < x1 && y1 < y0);
      points.forEach(([px, py], i) => {
        closeTo((px - x0) / (x1 - x0), xs[i], 1e-9);
        closeTo((py - y0) / (y1 - y0), expected[i], 1e-9);
      });
    });
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});

test('invalid cases', () => {
  for (const [field, value] of [['interface_m', 0.51], ['output_steps', [0, 64, 64]], ['storativity', NaN]]) {
    const model = loadCase('demo.json');
    model[field] = value;
    assert.throws(() => solve(model), RangeError, field);
  }
  const overflow = loadCase('demo.json');
  Object.assign(overflow, { dt_day: 1e308, steps: 2, output_steps: [0, 2] });
  overflow.left.value = 0;
  assert.throws(() => solve(overflow), /final time/);
  // The public run command refuses the same case before it creates its output directory.
  const out = folder();
  try {
    const path = join(out, 'overflow.json');
    writeFileSync(path, JSON.stringify(overflow));
    const destination = join(out, 'outputs');
    assert.throws(() => execute('run', path, destination), /final time/);
    assert.ok(!existsSync(destination));
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});
