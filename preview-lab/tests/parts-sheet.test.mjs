import test from 'node:test';
import assert from 'node:assert/strict';
import { restingStop, sheetLayout, sheetStops } from '../src/ui/parts-sheet.ts';

const upright = { stage: 700, explode: 53, side: false, column: 390 };
const sideways = { stage: 342, explode: 69, side: true, column: 340 };

test('an upright phone has one row, half and full height', () => {
  assert.deepEqual(sheetStops(upright).map((s) => [s.stop, s.height]), [['row', 81], ['half', 350], ['full', 700]]);
});

test('a sideways phone opens the whole column, from a row level with the explode bar', () => {
  assert.deepEqual(sheetStops(sideways).map((s) => [s.stop, s.height]), [['row', 69], ['full', 342]]);
});

test('stops never cross on a very short screen', () => {
  for (const stage of [0, 60, 120, 200]) {
    const heights = sheetStops({ ...upright, stage }).map((s) => s.height);
    assert.deepEqual(heights, [...heights].sort((a, b) => a - b));
  }
});

test('a released sheet goes to the nearest stop, or on with a flick', () => {
  assert.equal(restingStop(upright, 100), 'row');
  assert.equal(restingStop(upright, 300), 'half');
  assert.equal(restingStop(upright, 600), 'full');
  assert.equal(restingStop(upright, 150, 0.8), 'half');
  assert.equal(restingStop(upright, 330, -1), 'row');
  assert.equal(restingStop(sideways, 250), 'full');
});

test('the drawing gets the space above an upright sheet, and keeps half of it under a full one', () => {
  assert.deepEqual(sheetLayout(upright, 81), { bottom: 53, stageBottom: 134, stageRight: 0 });
  assert.deepEqual(sheetLayout(upright, 350), { bottom: 53, stageBottom: 403, stageRight: 0 });
  assert.deepEqual(sheetLayout(upright, 700), { bottom: 0, stageBottom: 403, stageRight: 0 });
});

test('a sideways column takes width from the drawing as it opens', () => {
  assert.deepEqual(sheetLayout(sideways, 69), { bottom: 0, stageBottom: 69, stageRight: 0 });
  assert.deepEqual(sheetLayout(sideways, 342), { bottom: 0, stageBottom: 69, stageRight: 340 });
});
