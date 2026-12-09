// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Promises:
// - Find the shared case files in the standalone or Cairn source layout and load them.
import { existsSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const project = dirname(fileURLToPath(import.meta.url));
const cases = existsSync(join(project, 'cases')) ? join(project, 'cases') : join(project, '..', 'cases');

/** The path of a file below the shared cases folder. */
export const casePath = (...parts) => join(cases, ...parts);

/** The parsed case at a path relative to the cases folder, for example ``verification/series.json``. */
export const loadCase = (relative) => JSON.parse(readFileSync(casePath(relative), 'utf8'));
