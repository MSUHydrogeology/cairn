// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
import assert from 'node:assert/strict';

const EPSILON = Number.EPSILON;

/**
 * Promises:
 * - sum adds a list of numbers.
 */
export const sum = (values) => values.reduce((total, value) => total + value, 0);

/**
 * Assert two numbers, or two same-length lists of numbers, differ by at most ``tolerance``.
 * Promises:
 * - closeTo gives a tolerance check the test files share.
 */
export function closeTo(actual, expected, tolerance, message = '') {
  if (Array.isArray(expected)) {
    assert.equal(actual.length, expected.length, `${message} length`);
    expected.forEach((value, i) => closeTo(actual[i], value, tolerance, `${message}[${i}]`));
    return;
  }
  assert.ok(Math.abs(actual - expected) <= tolerance, `${message} ${actual} differs from ${expected} by more than ${tolerance}`);
}

/**
 * Promises:
 * - steadyLimit gives the steady limit of SPEC.md: 512 eps N times the larger of one and the largest reference
 *   magnitude.
 */
export const steadyLimit = (model, expected) => 512 * EPSILON * model.cells * Math.max(1, ...[].concat(expected).map(Math.abs));

/**
 * Check each step's residual and the end-to-end storage balance of a solved case.
 * Promises:
 * - balance gives a tolerance check the test files share.
 */
export function balance(model, result) {
  result.budget.forEach(([left, right, recharge, well, storage, residual], i) => {
    const net = left + right + recharge - well;
    const scale = Math.max(1, Math.abs(left) + Math.abs(right) + Math.abs(recharge) + Math.abs(well) + Math.abs(storage));
    closeTo(residual, net - storage, 1e-12, `residual of step ${i + 1}`);
    assert.ok(Math.abs(residual) / scale <= 1e-9, `step ${i + 1} balance`);
  });
  const initial = result.heads.get(0);
  const final = result.heads.get(model.steps);
  if (initial && final) {
    const change = model.storativity * (model.length_m / model.cells) * sum(final.map((head, i) => head - initial[i]));
    const input = model.dt_day * sum(result.budget.map(([l, r, g, w]) => l + r + g - w));
    const scale = model.dt_day * sum(result.budget.flatMap((row) => row.slice(0, 4).map(Math.abs)));
    closeTo(change, input, 1e-9 * Math.max(1, scale), 'stored volume');
  }
}
