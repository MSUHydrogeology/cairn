// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Promises:
// - The run command writes the SPEC.md CSV tables and refuses a nonfinite
//   final time before creating its output directory.
// - The plot command writes the SVG with positive-time head profiles.
// Usage: node src/cli.js run|plot case.json destination
import { parseArgs } from 'node:util';

import { execute } from './command.js';

let positionals = [];
try {
  ({ positionals } = parseArgs({ allowPositionals: true }));
} catch {
  positionals = [];
}
const [command, caseFile, destination] = positionals;
if (positionals.length !== 3 || !['run', 'plot'].includes(command)) {
  process.stderr.write('usage: node src/cli.js run|plot case.json destination\n');
  process.exit(2);
}
try {
  execute(command, caseFile, destination);
} catch (error) {
  process.stderr.write(`groundwater: ${error.message}\n`);
  process.exit(1);
}
