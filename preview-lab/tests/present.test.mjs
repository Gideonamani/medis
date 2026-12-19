import test from 'node:test';
import assert from 'node:assert/strict';
import { presentShortcut, syncPresentDock } from '../src/ui/present.ts';

test('presentation entry, playback and exit respect the current state', () => {
  assert.equal(presentShortcut({ key: 'P' }, false, false), 'present');
  assert.equal(presentShortcut({ key: 'p' }, true, false), 'present');
  assert.equal(presentShortcut({ key: 'Escape' }, true, false), 'present');
  assert.equal(presentShortcut({ key: 'Escape' }, false, true), null);
  assert.equal(presentShortcut({ key: ' ' }, true, true), 'play');
  assert.equal(presentShortcut({ key: ' ' }, false, true), null);
  assert.equal(presentShortcut({ key: ' ' }, true, false), null);
  assert.equal(presentShortcut({ key: ' ', repeat: true }, true, true), 'ignore');
  assert.equal(presentShortcut({ key: 'p', repeat: true }, false, true), 'ignore');
});

test('shortcuts leave editing, native button activation and browser commands alone', () => {
  for (const key of ['p', ' ', 'Escape']) {
    for (const flag of ['ctrlKey', 'metaKey', 'altKey', 'defaultPrevented', 'isComposing']) {
      assert.equal(presentShortcut({ key, [flag]: true }, true, true), null);
    }
    for (const tag of ['input', 'textarea', 'select']) {
      const target = { matches: selector => selector.split(', ').includes(tag) };
      assert.equal(presentShortcut({ key, target }, true, true), null);
    }
    assert.equal(presentShortcut({ key, target: { isContentEditable: true } }, true, true), null);
  }
  assert.equal(presentShortcut({ key: ' ', target: { closest: () => ({}) } }, true, true), null);
});

test('projector controls follow clip availability and leave the existing panels intact', () => {
  const play = {};
  const dock = { querySelector: () => play };
  const root = { dataset: {}, querySelector: () => dock };
  syncPresentDock(root, true, false, false);
  assert.equal(root.dataset.present, 'true');
  assert.equal(dock.hidden, false);
  assert.equal(play.hidden, true);
  syncPresentDock(root, true, true, true);
  assert.equal(play.hidden, false);
  assert.equal(play.textContent, 'Pause');
  syncPresentDock(root, true, true, false);
  assert.equal(play.textContent, 'Play');
  syncPresentDock(root, false, true, false);
  assert.equal(root.dataset.present, 'false');
  assert.equal(dock.hidden, true);
});
