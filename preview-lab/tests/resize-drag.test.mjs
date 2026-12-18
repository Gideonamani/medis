import test from 'node:test';
import assert from 'node:assert/strict';
import { dragHeight, tappedHeight } from '../src/ui/resize-drag.ts';

test('dragging the handle up makes the sheet taller, within its limits', () => {
  assert.equal(dragHeight(300, 500, 400, 200, 700), 400);
  assert.equal(dragHeight(300, 500, 600, 200, 700), 200);
  assert.equal(dragHeight(300, 500, 100, 200, 700), 700);
  assert.equal(dragHeight(300.4, 500, 499.6, 200, 700), 301);
});

test('a tap opens a short sheet tall and brings a tall one back', () => {
  assert.equal(tappedHeight(300, 700), 700);
  assert.equal(tappedHeight(700, 700), null);
  assert.equal(tappedHeight(670, 700), null);
});
