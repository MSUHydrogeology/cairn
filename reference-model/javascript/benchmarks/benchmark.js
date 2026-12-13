// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Usage: node benchmarks/benchmark.js cases/benchmark.json --revision REV [--hardware TEXT]
import { readFileSync } from 'node:fs';
import { arch, platform, release } from 'node:os';
import { pathToFileURL } from 'node:url';

import { fsum, solve } from '../src/groundwater.js';

const REFERENCES = { 'bench-small': [0.266529629940, 0.005, 0.0004], 'bench-large': [0.263696260131, 0.0015, 0.00012] };
const STORAGE_REFERENCE = 0.0436176191392;

function check(model, result) {
  const [headReference, headLimit, volumeLimit] = REFERENCES[model.id];
  const heads = result.heads.get(model.steps);
  const head = heads[model.cells / 2 - 1];
  const width = model.length_m / model.cells;
  const stored = model.storativity * width * fsum(heads.map((value) => value - model.initial_head_m));
  const entered = model.dt_day * fsum(result.budget.map(([left, right, recharge, well]) => left + right + recharge - well));
  for (const rates of result.budget) {
    const scale = fsum(rates.slice(0, -1).map(Math.abs));
    if (!(Math.abs(rates.at(-1)) <= 1e-9 * Math.max(1, scale))) throw new Error(`${model.id} failed the per-step balance tolerance`);
  }
  if (!(Math.abs(head - headReference) <= headLimit && Math.abs(stored - STORAGE_REFERENCE) <= volumeLimit
      && Math.abs(entered - STORAGE_REFERENCE) <= volumeLimit)) {
    throw new Error(`${model.id} failed its reference head or volume tolerance`);
  }
  return { midpoint_left_head_m: head, stored_volume_m2: stored, integrated_input_m2: entered,
    max_balance_residual_m2_day: Math.max(...result.budget.map((rates) => Math.abs(rates.at(-1)))) };
}

const median = (values) => {
  const sorted = values.slice().sort((a, b) => a - b);
  const middle = sorted.length >> 1;
  return sorted.length % 2 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2;
};

/**
 * Time fresh in-memory solves of a workload file's cases and check each result.
 * Promises:
 * - runBenchmark checks the per-step budget, the midpoint-adjacent head and two
 *   measures of stored water for each workload, outside the timed region.
 * - It reports five wall times, their median and range per workload; the command
 *   line adds the runtime and the supplied host details.
 */
export function runBenchmark(workload) {
  return workload.cases.map((model) => {
    for (let i = 0; i < workload.warmups; i++) check(model, solve(model));
    const seconds = [];
    let checked;
    for (let i = 0; i < workload.repetitions; i++) {
      const started = performance.now();
      const result = solve(model);
      seconds.push((performance.now() - started) / 1000);
      checked = check(model, result);
    }
    return { id: model.id, cells: model.cells, steps: model.steps, wall_seconds: seconds,
      median_seconds: median(seconds), min_seconds: Math.min(...seconds), max_seconds: Math.max(...seconds), ...checked };
  });
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const args = process.argv.slice(2);
  const option = (name, fallback) => (args.includes(name) ? args[args.indexOf(name) + 1] : fallback);
  const revision = option('--revision');
  if (!args[0] || !revision) {
    process.stderr.write('usage: node benchmarks/benchmark.js cases/benchmark.json --revision REV [--hardware TEXT]\n');
    process.exit(2);
  }
  const workload = JSON.parse(readFileSync(args[0], 'utf8'));
  process.stdout.write(`${JSON.stringify({
    hardware: option('--hardware', arch()), os: `${platform()} ${release()}`, runtime: `node ${process.version}`,
    source_revision: revision, warmups: workload.warmups, repetitions: workload.repetitions,
    cases: runBenchmark(workload),
  }, null, 2)}\n`);
}
