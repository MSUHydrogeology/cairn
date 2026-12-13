// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

import { fsum } from './groundwater.js';

const HEAD_HEADER = 'step,time_day,x_m,head_m';
const BUDGET_HEADER = 'step,time_day,left_in_m2_day,right_in_m2_day,recharge_m2_day,well_out_m2_day,'
  + 'storage_m2_day,residual_m2_day';

/** Shortest decimal text that reads back as the same binary64 value. */
const text = (value) => String(value);

/**
 * Write heads.csv and budget.csv for a solved case into ``destination`` (created when absent).
 * Promises:
 * - writeTables writes the SPEC.md CSV tables with every required row and
 *   binary64 round-trip precision.
 */
export function writeTables(model, result, destination) {
  const dt = model.dt_day;
  const heads = [HEAD_HEADER];
  for (const [step, values] of result.heads) {
    values.forEach((head, i) => heads.push([step, step * dt, result.x_m[i], head].map(text).join(',')));
  }
  const budget = [BUDGET_HEADER];
  result.budget.forEach((rates, i) => budget.push([i + 1, (i + 1) * dt, ...rates].map(text).join(',')));
  mkdirSync(destination, { recursive: true });
  writeFileSync(join(destination, 'heads.csv'), `${heads.join('\n')}\n`, 'utf8');
  writeFileSync(join(destination, 'budget.csv'), `${budget.join('\n')}\n`, 'utf8');
}

function exact(x, length, time, diffusivity, left, right) {
  const u = x / length;
  const tau = (diffusivity * time) / length ** 2;
  const terms = [];
  for (let k = 1; k <= 16; k++) terms.push((2 * Math.sin(k * Math.PI * u) * Math.exp(-((k * Math.PI) ** 2) * tau)) / (k * Math.PI));
  return right + (left - right) * (1 - u - fsum(terms));
}

function* profiles(model, result) {
  const { length_m: length, dt_day: dt, left, right } = model;
  const diffusivity = (model.thickness_m * model.k_left_m_day) / model.storativity;
  const reference = left.kind === 'head' && right.kind === 'head' && right.value === model.initial_head_m
    && model.k_left_m_day === model.k_right_m_day
    && model.recharge_m_day === 0 && model.well.extraction_m2_day === 0;
  for (const [step, heads] of result.heads) {
    if (step === 0) continue;
    const time = step * dt;
    yield { step, time, kind: 'Model', xs: result.x_m, heads };
    if (reference && (diffusivity * time) / length ** 2 >= 0.025) {
      const xs = [0, ...result.x_m, length];
      yield { step, time, kind: 'Exact', xs, heads: xs.map((x) => exact(x, length, time, diffusivity, left.value, right.value)) };
    }
  }
}

const escape = (value) => String(value).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
  .replace(/"/g, '&quot;');
const significant = (value) => Number(value.toPrecision(3)).toString();
const general = (value) => Number(value.toPrecision(12)).toString();

/**
 * Write the positive-time model profiles of a solved case to an SVG file.
 * Promises:
 * - writeSvg writes an SVG with positive-time head profiles and labeled
 *   exact overlays for the demo.
 */
export function writeSvg(model, result, destination) {
  const curves = [...profiles(model, result)];
  if (curves.length === 0) throw new RangeError('the plot needs at least one positive output step');
  let low = Math.min(...curves.map((c) => Math.min(...c.heads)));
  let high = Math.max(...curves.map((c) => Math.max(...c.heads)));
  const pad = 0.05 * (high - low || Math.max(Math.abs(high), 1));
  low -= pad;
  high += pad;
  const length = model.length_m;
  const [left, top, width, height] = [82, 42, 526, 300];
  const bottom = top + height;
  const legend = bottom + 84;
  const x = (value) => left + (width * value) / length;
  const y = (head) => top + (height * (high - head)) / (high - low);
  const out = [];
  const line = (x0, y0, x1, y1, color = '#334155', extra = '') => out.push(
    `<line x1="${x0}" y1="${y0}" x2="${x1}" y2="${y1}" stroke="${color}"${extra}/>`);
  const label = (px, py, content, attrs = '') => out.push(`<text x="${px}" y="${py}"${attrs}>${escape(content)}</text>`);
  out.push(`<title>${escape(`Groundwater head profiles, ${model.id}`)}</title>`);
  out.push('<rect width="100%" height="100%" fill="white"/>');
  for (let index = 0; index < 5; index++) {
    const value = low + ((high - low) * index) / 4;
    line(left, y(value), left + width, y(value), '#e2e8f0');
    label(left - 9, y(value) + 4, significant(value), ' text-anchor="end"');
    label(x((length * index) / 4), bottom + 19, significant((length * index) / 4), ' text-anchor="middle"');
  }
  line(left, top, left, bottom);
  line(left, bottom, left + width, bottom);
  label(345, bottom + 44, 'Distance (m)', ' text-anchor="middle"');
  label(24, 192, 'Head (m)', ' transform="rotate(-90 24 192)" text-anchor="middle"');
  label(left, legend - 20, 'Time (days)', ' font-weight="bold"');
  const palette = ['#1251a0', '#a84515', '#137354', '#7e3987', '#57530d'];
  const colors = new Map();
  curves.forEach(({ step, time, kind, xs, heads }, index) => {
    if (!colors.has(step)) colors.set(step, palette[colors.size % palette.length]);
    const color = colors.get(step);
    const name = `${kind}, ${Number(time.toPrecision(6))} days`;
    const row = legend + 23 * index;
    const points = xs.map((value, i) => `${general(x(value))},${general(y(heads[i]))}`).join(' ');
    const dash = kind === 'Exact' ? ' stroke-dasharray="6 4"' : '';
    out.push(`<polyline points="${points}" fill="none" stroke="${color}" stroke-width="2"${dash}`
      + ` data-kind="${kind.toLowerCase()}" data-step="${step}" data-time-day="${time}"`
      + ` data-x-m="${xs.join(' ')}" data-head-m="${heads.join(' ')}"><title>${escape(name)}</title></polyline>`);
    line(left, row - 4, left + 26, row - 4, color, dash);
    label(left + 36, row, name);
  });
  const rows = legend + 24 * curves.length;
  writeFileSync(destination, '<?xml version="1.0" encoding="utf-8"?>\n'
    + `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 650 ${rows}" font-family="sans-serif" font-size="13"`
    + ' role="img" aria-label="Groundwater head profiles">\n'
    + `${out.join('\n')}\n</svg>\n`, 'utf8');
}
