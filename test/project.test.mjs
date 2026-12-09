import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import { renderProject, writeProject } from '../src/project.mjs';

const fixture = () => JSON.parse(readFileSync(new URL('../examples/lines/spec.json', import.meta.url)));

test('generates identical files for reordered spec fields and wires the two modules', () => {
  const spec = fixture();
  const reordered = Object.fromEntries(Object.entries(spec).reverse());
  const { files } = renderProject(spec);
  assert.deepEqual(files, renderProject(reordered).files);
  assert.match(files.get('main.nf'), /STEP_COUNT\(ch_normalize\)\.result/);
  assert.match(files.get('nextflow.config'), /results\/count/);
});

test('validates before writing and protects an existing destination', async () => {
  const root = await mkdtemp(join(tmpdir(), 'nextflow-project-test-'));
  try {
    assert.equal((await writeProject({}, root)).valid, false);
    await assert.rejects(writeProject(fixture(), root), { code: 'EEXIST' });
    assert.equal((await writeProject(fixture(), join(root, 'new'))).valid, true);
  } finally {
    await rm(root, { recursive: true, force: true });
  }
});
