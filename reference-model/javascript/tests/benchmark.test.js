// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Guards:
// - benchmarks/benchmark.js::benchmarkReport
// - benchmarks/benchmark.js::runCase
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

import { benchmarkReport } from '../benchmarks/benchmark.js';
import { loadCase } from '../setup_groundwater.js';

// The report fields SPEC.md lists, top level and per case.
const FIELDS = [
  'hardware', 'os', 'runtime', 'source_revision', 'warmups', 'repetitions', 'cases',
  'id', 'cells', 'steps', 'wall_seconds', 'median_seconds', 'min_seconds', 'max_seconds', 'phase_median_seconds',
  'setup', 'balance', 'midpoint_left_head_m', 'stored_volume_m2', 'integrated_input_m2', 'max_balance_residual_m2_day',
];

test('small and large workloads', () => {
  const workload = loadCase('benchmark.json');
  const text = benchmarkReport(workload, 'test-revision', 'test-hardware');
  const names = new Set([...text.matchAll(/"(\w+)"\s*:/g)].map((match) => match[1]));
  assert.deepEqual([...names].sort(), [...FIELDS].sort());
  const report = JSON.parse(text);
  assert.ok(report.hardware && report.os && report.runtime);
  assert.deepEqual(report.cases.map((row) => row.id), ['bench-small', 'bench-large']);
  for (const row of report.cases) {
    assert.equal(row.wall_seconds.length, workload.repetitions);
    assert.ok(row.wall_seconds.every((value) => Number.isFinite(value) && value > 0));
    assert.equal(row.min_seconds, Math.min(...row.wall_seconds));
    assert.equal(row.max_seconds, Math.max(...row.wall_seconds));
    assert.ok(row.min_seconds <= row.median_seconds && row.median_seconds <= row.max_seconds);
    assert.deepEqual(Object.keys(row.phase_median_seconds), ['setup', 'steps', 'balance']);
    assert.ok(Object.values(row.phase_median_seconds).every((value) => value >= 0));
  }
});
