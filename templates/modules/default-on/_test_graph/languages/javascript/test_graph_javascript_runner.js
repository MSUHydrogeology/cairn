// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Promises:
// - Run exactly the requested test files through node:test in this one process and
//   report every case that was planned and what became of it.
// - Report skipped and todo cases as incomplete, never as passed, and number a repeated case name so a later
//   failure is never hidden behind an earlier pass. Give each a skip line: skipped or (todo) xfailed, its reason
//   (- when none) and the line of the test.
// - The planned list is the cases that reported, so a case that never reports is absent (a hang or abort ends
//   the run with no closing line, and a file with no events at all counts failed).
// - Report the runtime's own path and version, and refuse a request that names
//   another driver or a test file that loads from a path other than the requested one.
// The request arrives on standard input and the report leaves on the descriptor
// named by CAIRN_REPORT_FD, both as tab-separated lines (see languages/launch.py).
// It uses no require, import statement or __filename, so it runs the same under a nearby package.json that sets
// "type" to "module" or to "commonjs".
'use strict';

const fs = process.getBuiltinModule('node:fs');

function field(value) {
  return String(value).replace(/[\t\r\n]/g, ' ');
}

function reason(value) {
  const text = typeof value === 'string' ? value.replace(/[\p{C}\p{Z}]+/gu, ' ').trim() : '';
  return text || '-';
}

function readRequest() {
  const request = { files: [] };
  for (const line of fs.readFileSync(0, 'utf8').split('\n')) {
    if (!line) continue;
    const [key, ...values] = line.split('\t');
    if (key === 'file') request.files.push({ path: values[0], absolute: values[1] });
    else request[key] = values[0];
  }
  return request;
}

async function main() {
  const request = readRequest();
  const out = [];
  const finish = () => {
    out.push('end');
    fs.writeSync(Number(process.env.CAIRN_REPORT_FD), `${out.join('\n')}\n`);
    process.exit(0);
  };
  if (request.protocol !== '1' || request.driver !== process.argv[1]) {
    out.push('refuse\tdriver');
    finish();
  }
  out.push(`commit\t${request.commit}`, `runtime\t${field(process.execPath)}\t${field(process.version)}`);
  const requested = new Map(request.files.map((file) => [file.absolute, file.path]));
  const files = new Map();
  const entry = (absolute) => {
    if (!files.has(absolute)) files.set(absolute, { planned: [], rows: new Map(), counts: new Map(), skips: [] });
    return files.get(absolute);
  };

  const { run } = await import('node:test');
  const stack = [];
  let foreign = false;
  const stream = run({ files: [...requested.keys()], isolation: 'none', concurrency: 1 });
  for await (const event of stream) {
    const data = event.data;
    if (!data || typeof data.file !== 'string') continue;
    if (!requested.has(data.file)) {
      foreign = foreign || ['test:enqueue', 'test:pass', 'test:fail'].includes(event.type);
      continue;
    }
    const target = entry(data.file);
    if (event.type === 'test:start') {
      stack.push(data.name);
    } else if (event.type === 'test:pass' || event.type === 'test:fail') {
      stack.pop();
      const parents = stack.slice();
      const name = [...parents, data.name].join(' > ');
      const suite = data.details && data.details.type === 'suite';
      const seconds = (data.details && data.details.duration_ms ? data.details.duration_ms : 0) / 1000;
      let outcome = event.type === 'test:pass' ? 'passed' : 'failed';
      if (data.skip || data.todo) outcome = 'incomplete';
      if (suite && outcome === 'passed') continue; // a passing suite is its cases
      const seen = (target.counts.get(name) || 0) + 1;  // a repeated name gets "name (2)", so no result is lost
      target.counts.set(name, seen);
      const unique = seen === 1 ? name : `${name} (${seen})`;
      target.planned.push(unique);
      target.rows.set(unique, { outcome, seconds });
      if (outcome === 'incomplete') {
        const why = data.skip ? data.skip : data.todo;
        const line = Number.isInteger(data.line) && data.line > 0 ? data.line : '-';
        target.skips.push([unique, data.skip ? 'skipped' : 'xfailed', reason(why), line]);
      }
    }
  }
  if (foreign) {
    out.length = 0;
    out.push('refuse\torigin');
    finish();
  }
  for (const [absolute, { planned, rows, skips }] of files) {
    out.push(`file\t${field(requested.get(absolute))}\t${field(absolute)}`);
    for (const name of planned) out.push(`plan\t${field(requested.get(absolute))}\t${field(name)}`);
    for (const name of planned) {
      const row = rows.get(name);
      out.push(`case\t${field(requested.get(absolute))}\t${field(name)}\t${row.outcome}\t${row.seconds}`);
    }
    for (const [name, kind, why, line] of skips) {
      out.push(`skip\t${field(requested.get(absolute))}\t${field(name)}\t${kind}\t${why}\t${line}`);
    }
  }
  finish();
}

main().catch((error) => {
  process.stderr.write(`${error && error.stack}\n`);
  process.exit(1);
});
