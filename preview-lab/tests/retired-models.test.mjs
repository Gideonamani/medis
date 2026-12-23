import assert from 'node:assert/strict';
import test from 'node:test';
import { readFileSync } from 'node:fs';
import { RETIRED_MODELS, currentModelId } from '../src/retired-models.ts';

const registry = JSON.parse(readFileSync(new URL('../registry/models.json', import.meta.url), 'utf8'));
const ids = new Set(registry.models.map((m) => m.id));

test('old Bendix cutaway links open the full magneto', () => {
  assert.equal(currentModelId('bendix-s20-magneto-cutaway'), 'bendix-s20-magneto');
  assert.equal(currentModelId('slick-4373-magneto'), 'slick-4373-magneto');
});

test('old carburetor parts links open the one carburetor card', () => {
  assert.equal(currentModelId('bendix-psh5bd-carburetor-parts'), 'bendix-psh5bd-carburetor');
});

test('every retired card is gone and points at a live card', () => {
  for (const [oldId, newId] of Object.entries(RETIRED_MODELS)) {
    assert.equal(ids.has(oldId), false, `${oldId} is still in models.json`);
    assert.equal(ids.has(newId), true, `${newId} is not in models.json`);
  }
});
