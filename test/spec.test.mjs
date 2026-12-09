import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { validateSpec } from '../src/spec.mjs';

const fixture = () => JSON.parse(readFileSync(new URL('../examples/lines/spec.json', import.meta.url)));

test('accepts the example and reports all missing requirements', () => {
  assert.deepEqual(validateSpec(fixture()), { valid: true, diagnostics: [] });
  assert.deepEqual(validateSpec({}).diagnostics.map(item => item.path),
    ['version', 'input', 'parameters', 'steps', 'outputs']);
});

test('rejects cycles, incompatible ports, and unknown recipes', () => {
  const spec = fixture();
  spec.steps[0].from = 'count';
  assert.equal(validateSpec(spec).diagnostics[0].path, 'steps[0].from');
  spec.steps[0].from = 'input';
  spec.steps.push({ id: 'recount', recipe: 'count_lines', version: 1, from: 'count' });
  assert.equal(validateSpec(spec).diagnostics[0].path, 'steps[2].from');
  spec.steps[0].recipe = 'constructor';
  assert.equal(validateSpec(spec).diagnostics[0].path, 'steps[0].recipe');
});
