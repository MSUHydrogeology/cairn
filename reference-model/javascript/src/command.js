// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Promises:
// - execute reads a case file and writes the SPEC.md CSV tables (run) or the SVG (plot) to the destination.
// - It refuses an invalid case, including a nonfinite final time, by throwing before it creates anything.
import { readFileSync } from 'node:fs';

import { solve } from './groundwater.js';
import { writeSvg, writeTables } from './output.js';

/** Run the `run` or `plot` command on a case file and write its output to `destination`. */
export function execute(command, caseFile, destination) {
  const model = JSON.parse(readFileSync(caseFile, 'utf8'));
  const result = solve(model);
  if (command === 'run') writeTables(model, result, destination);
  else writeSvg(model, result, destination);
}
