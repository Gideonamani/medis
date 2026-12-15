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

test('restoreLastHidden walks back through hides, one group per call', () => {
  const h = new VisibilityHistory();
  assert.equal(h.restoreLastHidden(), null);
  h.hide(['cowl'], 'Hide Cowl');
  h.hide(['mag_left', 'mag_right'], 'Hide Magnetos');
  h.toggleTranslucent(['case'], 'Translucent Case');

  assert.equal(h.restoreLastHidden(), 'Hide Magnetos', 'skips the later see-through change');
  assert.deepEqual(Array.from(h.hiddenIds), ['cowl']);
  assert.equal(h.translucentIds.has('case'), true);

  assert.equal(h.restoreLastHidden(), 'Hide Cowl');
  assert.equal(h.hiddenCount, 0);
  assert.equal(h.restoreLastHidden(), null);
});

test('restoreLastHidden leaves isolation and brings back a shared view at once', () => {
  const h = new VisibilityHistory();
  h.isolate(['crankshaft'], 'Isolate Crankshaft');
  assert.equal(h.restoreLastHidden(), 'Isolate Crankshaft');
  assert.equal(h.isolatedIds, null);

  h.hydrate({ hidden: ['cowl', 'baffle'] });
  assert.equal(h.restoreLastHidden(), 'Hide');
  assert.equal(h.hiddenCount, 0);
});

test('subset hide and restore materialize active isolation without revealing unrelated parts and undo in one step', () => {
  const allParts = ['crankshaft', 'bolt_1', 'bolt_2', 'cowl', 'baffle'];
  const h = new VisibilityHistory();
  h.isolate(['crankshaft'], 'Isolate Crankshaft');

  // Restoring a filtered subset ("bolt") reveals only the bolts while keeping cowl and baffle hidden.
  assert.equal(
    h.restore(['bolt_1', 'bolt_2'], 'Show 2 matching', { materializeIsolationFrom: allParts }),
    true
  );
  assert.equal(h.isolatedIds, null);
  assert.deepEqual(Array.from(h.hiddenIds).sort(), ['baffle', 'cowl']);

  // Single undo returns directly to the isolated state.
  assert.equal(h.undo(), true);
  assert.deepEqual(Array.from(h.isolatedIds ?? []), ['crankshaft']);
  assert.equal(h.hiddenCount, 0);

  // Hiding the isolated part with materializeIsolationFrom hides all parts without revealing others.
  assert.equal(
    h.hide(['crankshaft'], 'Hide Crankshaft', { materializeIsolationFrom: allParts }),
    true
  );
  assert.equal(h.isolatedIds, null);
  assert.deepEqual(Array.from(h.hiddenIds).sort(), [...allParts].sort());

  // Single undo returns directly to the isolated state.
  assert.equal(h.undo(), true);
  assert.deepEqual(Array.from(h.isolatedIds ?? []), ['crankshaft']);
  assert.equal(h.hiddenCount, 0);
});
