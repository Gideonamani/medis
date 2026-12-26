import test from 'node:test';
import assert from 'node:assert/strict';
import { keyboardRoom, openingPick, PARTS_PICKS, PARTS_SHEET_MIN, visibleFilter } from '../src/ui/parts-picker.ts';
import { partsPick, setPartsPick } from '../src/ui/preferences.ts';

test('the title names each pick', () => {
  assert.deepEqual(PARTS_PICKS.map((p) => p.title),
    ['Part Selection', 'Assembly Selection', 'System Selection', 'Teardown Interaction']);
});

test('the panel opens on Part, then on the last pick', () => {
  const saved = new Map();
  const before = globalThis.window;
  globalThis.window = { localStorage: { getItem: (k) => saved.get(k) ?? null, setItem: (k, v) => saved.set(k, v) } };
  try {
    assert.equal(partsPick(true), 'part');
    for (const { id } of PARTS_PICKS) {
      setPartsPick(id);
      assert.equal(partsPick(true), id);
    }
    assert.equal(partsPick(false), 'part', 'a model without layers opens on Part');
    assert.equal(partsPick(true), 'teardown', 'and Teardown is still remembered for the next one');
  } finally {
    globalThis.window = before;
  }
  assert.equal(openingPick('feature', true), 'part');
});

test('the Visible filter is offered only while something is hidden', () => {
  assert.deepEqual(visibleFilter(586, 586), { offered: false, label: 'Visible (586)' });
  assert.deepEqual(visibleFilter(1494, 1050), { offered: true, label: 'Visible (1,050)' });
  assert.deepEqual(visibleFilter(586, 0), { offered: true, label: 'Visible (0)' });
});

test('the sheet makes room for a keyboard, not for a browser bar or a pinched page', () => {
  assert.deepEqual(keyboardRoom(844, 508, 1), { covered: 336, sheet: 305 });
  assert.equal(keyboardRoom(640, 380, 1).sheet, PARTS_SHEET_MIN);
  assert.equal(keyboardRoom(844, 784, 1), null);
  assert.equal(keyboardRoom(844, 422, 2), null);
});
