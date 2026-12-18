import test from 'node:test';
import assert from 'node:assert/strict';
import { layerAfter, teardownStep, teardownWords } from '../src/ui/teardown.ts';

const layers = [0, 1, 2, 3, 4, 5, 6, 7, 8];

test('nothing is off at the start, and the first step takes the outermost layer', () => {
  const step = teardownStep(layers, null);
  assert.deepEqual(step, { removed: 0, total: 9, canPutBack: false, canPeel: true, next: 0 });
});

test('the layer held as the first still on says how many are off', () => {
  assert.deepEqual(teardownStep(layers, 3), { removed: 3, total: 9, canPutBack: true, canPeel: true, next: 3 });
  assert.equal(teardownStep([2, 5, 9], 5).removed, 1);
  assert.equal(teardownStep(layers, 99).removed, 0);
});

test('the innermost layer stays: the last step cannot be taken', () => {
  const last = teardownStep(layers, 8);
  assert.equal(last.removed, 8);
  assert.equal(last.canPeel, false);
  assert.equal(last.next, null);
  assert.equal(teardownStep([], null).canPeel, false);
});

test('a number of layers off maps back to the layer to hold, within what exists', () => {
  assert.equal(layerAfter(layers, 0), null);
  assert.equal(layerAfter(layers, 3), 3);
  assert.equal(layerAfter(layers, 40), 8);
  assert.equal(layerAfter([2, 5, 9], 1), 5);
  assert.equal(layerAfter([], 2), null);
});

test('the words say how far along and what is next', () => {
  assert.deepEqual(teardownWords(teardownStep(layers, 3), 68), { title: '3 of 9 layers removed', next: 'Next: layer 4 · 68 parts' });
  // The first step is the first layer, though the model numbers it 0.
  assert.match(teardownWords(teardownStep(layers, null), 5).next, /^Next: layer 1 · 5 parts$/);
  assert.equal(teardownWords(teardownStep(layers, 8), 0).next, 'The innermost layer stays in place');
  assert.match(teardownWords(teardownStep(layers, null), 1).next, /1 part$/);
});
