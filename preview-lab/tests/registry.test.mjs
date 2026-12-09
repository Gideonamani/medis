import test from 'node:test';
import assert from 'node:assert/strict';
import { validateRegistries } from '../scripts/validate-registry.mjs';

test('models.json and pipeline.json pass full schema and integrity validation', () => {
  const result = validateRegistries();
  assert.deepEqual(result.errors, []);
  assert.ok(result.modelCount >= 5, 'expected at least 5 staged flagship models');
  assert.ok(result.pipelineCount >= 5, 'expected pipeline tracking entries');
});
