// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Guards:
// - benchmarks/benchmark.js::runBenchmark
// - benchmarks/benchmark.js::REFERENCES
// - benchmarks/benchmark.js::STORAGE_REFERENCE
// - benchmarks/benchmark.js::check
// - benchmarks/benchmark.js::median
// - src/groundwater.js::solve
// - src/groundwater.js::EPSILON
// - src/groundwater.js::balanceError
// - src/groundwater.js::boundary
// - src/groundwater.js::integer
// - src/groundwater.js::number
// - src/groundwater.js::withinBalance
// - cases/benchmark.json
// Whole-file guard reasons:
// cases/benchmark.json — document
import assert from 'node:assert/strict';
import test from 'node:test';

import { runBenchmark } from '../benchmarks/benchmark.js';
import { loadCase } from '../setup_groundwater.js';

test('small and large workloads', () => {
  const report = runBenchmark(loadCase('benchmark.json'));
  assert.deepEqual(report.map((row) => row.id), ['bench-small', 'bench-large']);
  for (const row of report) {
    assert.equal(row.wall_seconds.length, 5);
    assert.ok(row.wall_seconds.every((value) => Number.isFinite(value) && value > 0));
    assert.equal(row.min_seconds, Math.min(...row.wall_seconds));
    assert.equal(row.max_seconds, Math.max(...row.wall_seconds));
    assert.ok(row.min_seconds <= row.median_seconds && row.median_seconds <= row.max_seconds);
    assert.deepEqual(Object.keys(row.phase_median_seconds), ['setup', 'steps', 'balance']);
    assert.ok(Object.values(row.phase_median_seconds).every((value) => value >= 0));
  }
});
