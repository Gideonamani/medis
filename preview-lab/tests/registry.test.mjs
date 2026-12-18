import test from 'node:test';
import assert from 'node:assert/strict';
import { hasBakeDetails, validateRegistries } from '../scripts/validate-registry.mjs';

test('models.json and pipeline.json pass full schema and integrity validation', () => {
  const result = validateRegistries();
  assert.deepEqual(result.errors, []);
  assert.ok(result.modelCount >= 5, 'expected at least 5 staged flagship models');
  assert.ok(result.pipelineCount >= 5, 'expected pipeline tracking entries');
});

test('current descriptions exclude bake details but allow hardware and evidence references', () => {
  for (const text of ['615-part engine', '1,071 labelled solids', '9-solid draft', '42 parts',
    'CAD a46bfac', 'main (a46bfac)', 'commit: 0123456789abcdef']) {
    assert.equal(hasBakeDetails(text), true, text);
  }
  for (const text of ['Lycoming O-320-D2J', 'Champion CH48000', 'P696-12 IPC Figs. 64/67A',
    '79 spec claims', '2-piece spinner', '6/6 MEDIS gates passed']) {
    assert.equal(hasBakeDetails(text), false, text);
  }
});
