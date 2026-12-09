import assert from 'node:assert/strict';
import test from 'node:test';
import { listRecipes } from '../src/recipes.mjs';
import { renderModule } from '../src/module.mjs';

test('catalog recipes render modules with named outputs and stubs', () => {
  for (const { id, version, parameter } of listRecipes()) {
    const module = renderModule(id, version);
    assert.equal(module, renderModule(id, version));
    assert.match(module, /emit: result/);
    assert.match(module, /stub:/);
    assert.equal(module.includes('val drop_blank'), Boolean(parameter));
    assert.throws(() => renderModule(id, version + 1));
  }
});
