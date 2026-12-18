import test from 'node:test';
import assert from 'node:assert/strict';
import { moveRole, orderMotions, parseOrderChoice, startOwnOrder, toggleSkipped, STANDARD_ORDER } from '../src/ui/motion-order.ts';

const motion = (role) => ({ role, label: role.toUpperCase(), clip: role, reversed: false });
const standard = ['a', 'b', 'c', 'd'].map(motion);
const roles = (list) => list.map((m) => m.role);

test('the standard order plays everything in order', () => {
  const { played, skipped } = orderMotions(standard, STANDARD_ORDER);
  assert.deepEqual(roles(played), ['a', 'b', 'c', 'd']);
  assert.deepEqual(skipped, []);
});

test('the reader\'s order replaces it, skipped motions are left out, and new ones follow', () => {
  const choice = { mine: true, order: ['c', 'a', 'gone', 'b'], skipped: ['a'] };
  const { played, skipped } = orderMotions(standard, choice);
  assert.deepEqual(roles(played), ['c', 'b', 'd']);
  assert.deepEqual(roles(skipped), ['a']);
});

test('switching back to the standard order keeps the reader\'s order saved', () => {
  const mine = { mine: true, order: ['d', 'c', 'b', 'a'], skipped: ['b'] };
  const back = { ...mine, mine: false };
  assert.deepEqual(roles(orderMotions(standard, back).played), ['a', 'b', 'c', 'd']);
  assert.deepEqual(roles(orderMotions(standard, startOwnOrder(standard, back)).played), ['d', 'c', 'a']);
  assert.deepEqual(startOwnOrder(standard, STANDARD_ORDER).order, ['a', 'b', 'c', 'd']);
});

test('moving and skipping change one thing each', () => {
  assert.deepEqual(moveRole(['a', 'b', 'c'], 'c', 0), ['c', 'a', 'b']);
  assert.deepEqual(moveRole(['a', 'b', 'c'], 'a', 99), ['b', 'c', 'a']);
  assert.deepEqual(moveRole(['a', 'b'], 'zzz', 0), ['a', 'b']);
  assert.deepEqual(toggleSkipped({ mine: true, order: [], skipped: [] }, 'x').skipped, ['x']);
  assert.deepEqual(toggleSkipped({ mine: true, order: [], skipped: ['x'] }, 'x').skipped, []);
});

test('what was saved is read carefully', () => {
  assert.deepEqual(parseOrderChoice(null), STANDARD_ORDER);
  assert.deepEqual(parseOrderChoice('not json'), STANDARD_ORDER);
  assert.deepEqual(parseOrderChoice('{"mine":true,"order":["a",3,"b"],"skipped":"no"}'), { mine: true, order: ['a', 'b'], skipped: [] });
});
