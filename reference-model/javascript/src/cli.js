// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Promises:
// - The run command writes the SPEC.md CSV tables and refuses a nonfinite
//   final time before creating its output directory.
// - The plot command writes the SVG with positive-time head profiles.
// Usage: node src/cli.js run|plot case.json destination
import { readFileSync } from 'node:fs';

import { solve } from './groundwater.js';
import { writeSvg, writeTables } from './output.js';

const [command, caseFile, destination] = process.argv.slice(2);
if (!['run', 'plot'].includes(command) || !caseFile || !destination) {
  process.stderr.write('usage: node src/cli.js run|plot case.json destination\n');
  process.exit(2);
}
try {
  const model = JSON.parse(readFileSync(caseFile, 'utf8'));
  const result = solve(model);
  if (command === 'run') writeTables(model, result, destination);
  else writeSvg(model, result, destination);
} catch (error) {
  process.stderr.write(`groundwater: ${error.message}\n`);
  process.exit(1);
}
