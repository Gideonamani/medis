import test from 'node:test';
import assert from 'node:assert/strict';
import { VisibilityHistory } from '../src/history/visibility-history.ts';

test('progressive hide, undo, redo, and individual restore work reversibly', () => {
  const h = new VisibilityHistory();
  assert.equal(h.canUndo, false);
  assert.equal(h.canRedo, false);

  h.hide(['cowling_upper'], 'Hide upper cowl');
  h.hide(['baffle_rh'], 'Hide RH baffle');
  assert.deepEqual(Array.from(h.hiddenIds), ['cowling_upper', 'baffle_rh']);
  assert.equal(h.canUndo, true);

  assert.equal(h.undo(), true);
  assert.deepEqual(Array.from(h.hiddenIds), ['cowling_upper']);
  assert.equal(h.canRedo, true);

  assert.equal(h.redo(), true);
  assert.deepEqual(Array.from(h.hiddenIds), ['cowling_upper', 'baffle_rh']);

  h.restore(['cowling_upper']);
  assert.deepEqual(Array.from(h.hiddenIds), ['baffle_rh']);
  assert.equal(h.canRedo, false, 'new action clears redo stack');

  h.restoreAll();
  assert.equal(h.hiddenCount, 0);

  // Restore all is itself undoable!
  h.undo();
  assert.deepEqual(Array.from(h.hiddenIds), ['baffle_rh']);
});

test('isolation and translucency participate in undo/redo and reset cleanly', () => {
  const h = new VisibilityHistory();
  h.toggleTranslucent(['cowling_upper']);
  assert.equal(h.translucentIds.has('cowling_upper'), true);

  h.isolate(['crankshaft']);
  assert.deepEqual(Array.from(h.isolatedIds ?? []), ['crankshaft']);

  h.clearIsolation();
  assert.equal(h.isolatedIds, null);

  h.undo();
  assert.deepEqual(Array.from(h.isolatedIds ?? []), ['crankshaft']);

  h.reset();
  assert.equal(h.hiddenCount, 0);
  assert.equal(h.isolatedIds, null);
  assert.equal(h.canUndo, false);
});
