import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { closeSync, mkdtempSync, openSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

const cli = fileURLToPath(new URL('../src/cli.mjs', import.meta.url));

function doctor(python, ...args) {
  // Capture in files so the CLI also runs in environments that restrict pipes.
  const root = mkdtempSync(join(tmpdir(), 'doctor-output-'));
  const out = openSync(join(root, 'out'), 'w');
  const err = openSync(join(root, 'err'), 'w');
  try {
    const result = spawnSync(process.execPath, [cli, 'doctor', ...args], {
      stdio: ['ignore', out, err], timeout: 15000,
      env: { ...process.env, NEXTFLOW_AUTHOR_PYTHON: python, PATH: '/nonexistent' },
    });
    if (result.error) throw result.error;
    return {
      status: result.status,
      stdout: readFileSync(join(root, 'out'), 'utf8'),
      stderr: readFileSync(join(root, 'err'), 'utf8'),
    };
  } finally {
    closeSync(out);
    closeSync(err);
    rmSync(root, { force: true, recursive: true });
  }
}

test('npm doctor requires the current Node and configured Python, independent of PATH', () => {
  const python = spawnSync(process.env.NEXTFLOW_AUTHOR_PYTHON ?? 'python3',
    ['-c', 'import sys; print(sys.executable)'], { encoding: 'utf8' }).stdout.trim();
  const result = doctor(python, '--json');
  assert.equal(result.status, 0, result.stderr);
  const { passed, groups } = JSON.parse(result.stdout);
  assert.equal(passed, true);
  assert.deepEqual(groups.core.map(item => item.name), ['Python', 'Node.js']);
  assert.equal(groups.core[1].detail, process.version);
  assert.equal(groups.pipeline[0].status, 'warn');
  assert.equal(doctor(python, '--bad').status, 2);
});

test('npm doctor explains missing or old Python without a traceback', () => {
  const root = mkdtempSync(join(tmpdir(), 'doctor-test-'));
  try {
    const old = join(root, 'python');
    writeFileSync(old, '#!/bin/sh\necho "Python 3.9.8"\n', { mode: 0o755 });
    for (const path of [old, join(root, 'missing')]) {
      const result = doctor(path, '--json');
      assert.equal(result.status, 1);
      assert.equal(result.stderr, '');
      const report = JSON.parse(result.stdout);
      assert.equal(report.passed, false);
      assert.equal(report.groups.core[0].status, 'fail');
      assert.match(report.groups.core[0].detail, /NEXTFLOW_AUTHOR_PYTHON/);
      assert.equal(doctor(path, '--bad').status, 2);
      assert.match(doctor(path).stdout, /Python 3.10/);
    }
  } finally {
    rmSync(root, { force: true, recursive: true });
  }
});
