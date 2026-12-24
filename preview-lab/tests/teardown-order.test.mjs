import test from 'node:test';
import assert from 'node:assert/strict';
import { EMPTY_STATS, recordRound } from '../src/arcade/arcade-game.ts';
import { loadStats, saveStats } from '../src/arcade/arcade-store.ts';
import {
  pieceOfNode, TEARDOWN_BASE, TEARDOWN_MAX, TEARDOWN_PIECES, teardownBestKey, TeardownRound,
} from '../src/arcade/teardown-order.ts';

const ids = TEARDOWN_PIECES.map((piece) => piece.id);

test('the manual\'s order takes the cylinder off without a mistake, and its reverse refits it', () => {
  for (const [direction, order] of [['off', ids], ['on', [...ids].reverse()]]) {
    const round = new TeardownRound(direction);
    for (const id of order) {
      assert.equal(round.refuse(id), null, `${direction} ${id}`);
      assert.equal(round.move(id), 10);
    }
    assert.ok(round.done);
    assert.equal(round.score, TEARDOWN_MAX);
    assert.deepEqual(round.mistakes, []);
  }
});

test('fitting follows the same rules as taking apart, the other way round', () => {
  const edges = (key, flip) => TEARDOWN_PIECES.flatMap((piece) =>
    Object.keys(piece[key]).map((other) => (flip ? `${other}>${piece.id}` : `${piece.id}>${other}`))).sort();
  assert.deepEqual(edges('onAfter', true), edges('offAfter', false));
  for (const piece of TEARDOWN_PIECES) {
    for (const [other, reason] of [...Object.entries(piece.offAfter), ...Object.entries(piece.onAfter)]) {
      assert.ok(ids.includes(other), other);
      assert.match(reason, /\.$/);
    }
  }
});

test('pieces that do not depend on each other go in either order', () => {
  const round = new TeardownRound('off');
  for (const id of ['screws', 'cover', 'shaft', 'rocker2', 'cap', 'rocker1']) {
    assert.equal(round.refuse(id), null);
    round.move(id);
  }
  assert.equal(round.score, 60);
});

test('the base nuts wait for the shroud tubes', () => {
  const round = new TeardownRound('off');
  for (const id of ids.slice(0, ids.indexOf('tubes'))) round.move(id);
  assert.match(round.refuse('nuts'), /shroud tubes/);
  round.move('tubes');
  assert.equal(round.refuse('nuts'), null);
});

test('every wrong move costs five, repeats too, and the score can go below zero', () => {
  const round = new TeardownRound('off');
  for (let i = 0; i < 3; i += 1) assert.match(round.refuse('cylinder'), /base nuts/);
  round.refuse('piston');
  assert.equal(round.score, -20);
  assert.equal(round.wrong, 4);
  assert.deepEqual(round.mistakes.map(({ piece, times }) => [piece, times]), [['cylinder', 3], ['piston', 1]]);
  assert.equal(round.move('cylinder'), 0);
  assert.equal(round.moves, 0);
});

test('a hinted move earns five, and asking twice counts once', () => {
  const round = new TeardownRound('on');
  assert.equal(round.hint().id, 'piston');
  round.hint();
  assert.equal(round.hints, 1);
  assert.equal(round.move('piston'), 5);
  assert.equal(round.move('pin'), 10);
  assert.equal(round.move('pin'), 0);
});

test('a best score below zero is kept, and beaten by a better one', (t) => {
  const kept = new Map();
  globalThis.localStorage = { getItem: (key) => kept.get(key) ?? null, setItem: (key, value) => kept.set(key, value) };
  t.after(() => delete globalThis.localStorage);
  const key = teardownBestKey('off');
  saveStats(recordRound(EMPTY_STATS, key, -15, '2026-12-24'));
  assert.equal(loadStats().best[key], -15);
  saveStats(recordRound(loadStats(), key, -40, '2026-12-24'));
  assert.equal(loadStats().best[key], -15);
  saveStats(recordRound(loadStats(), key, 5, '2026-12-24'));
  assert.equal(loadStats().best[key], 5);
});

test('node names go to one piece, and hardware goes with what it holds', () => {
  assert.equal(pieceOfNode('Cylinder_1_·_rocker_1'), 'rocker1');
  assert.equal(pieceOfNode('Cylinder_1_·_rocker_support_bushing_1_66610'), 'cylinder');
  assert.equal(pieceOfNode('Cylinder_1_·_rocker_cover_gasket_75906'), 'cover');
  assert.equal(pieceOfNode('Hw_cylinder-small_base_nut__383-B_cyl1_nut_3'), 'nuts');
  assert.equal(pieceOfNode('Hw_cylinder-large_base_nut__STD-2090_cyl3_nut_1'), null);
  assert.equal(pieceOfNode('Cylinder_2_·_pushrod_shroud_1_68987'), null);
  assert.equal(pieceOfNode('Hw_cylinder-lockplate_nut__STD-1411_cyl1_nut_1'), 'tubes');
  assert.equal(pieceOfNode('Hw_cylinder-lockplate_stud__25C-8_cyl1_stud_1'), 'cylinder');
  assert.ok(TEARDOWN_BASE.test('Hw_case-large_cylinder_stud__50-15_cylinder_stud_1'));
});
