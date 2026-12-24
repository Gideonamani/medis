import test from 'node:test';
import assert from 'node:assert/strict';
import { EMPTY_STATS, recordRound } from '../src/arcade/arcade-game.ts';
import { loadStats, saveStats } from '../src/arcade/arcade-store.ts';
import {
  activityOfModel, findActivity, maxPoints, nodeSorter, TEARDOWN_ACTIVITIES, teardownBestKey, TeardownRound,
} from '../src/arcade/teardown-order.ts';

const cylinder = findActivity('o320-cylinder');
const magneto = findActivity('slick-4251-magneto');
const ids = cylinder.pieces.map((piece) => piece.id);

for (const activity of TEARDOWN_ACTIVITIES) {
  const order = activity.pieces.map((piece) => piece.id);

  test(`${activity.id}: its order takes it apart without a mistake, and the reverse rebuilds it`, () => {
    assert.equal(new Set(order).size, order.length);
    for (const [direction, way] of [['off', order], ['on', [...order].reverse()]]) {
      const round = new TeardownRound(activity, direction);
      for (const id of way) {
        assert.equal(round.refuse(id), null, `${direction} ${id}`);
        assert.equal(round.move(id), 10);
      }
      assert.ok(round.done);
      assert.equal(round.score, maxPoints(activity));
      assert.deepEqual(round.mistakes, []);
    }
  });

  test(`${activity.id}: any order the rules allow can be finished, both ways`, () => {
    for (const direction of ['off', 'on']) {
      // Always the last piece that can move: as far from the listed order as the rules let it go.
      const round = new TeardownRound(activity, direction);
      while (!round.done) {
        const next = round.left.filter(({ id }) => !round.blockers(id).length).at(direction === 'off' ? -1 : 0);
        assert.ok(next, `${direction}: stuck with ${round.left.map(({ id }) => id)}`);
        round.move(next.id);
      }
    }
  });

  test(`${activity.id}: fitting follows the same rules as taking apart, the other way round`, () => {
    const edges = (key, flip) => activity.pieces.flatMap((piece) =>
      Object.keys(piece[key]).map((other) => (flip ? `${other}>${piece.id}` : `${piece.id}>${other}`))).sort();
    assert.deepEqual(edges('onAfter', true), edges('offAfter', false));
    for (const piece of activity.pieces) {
      assert.ok(piece.path.length && piece.path.every((step) => step.length === 3 && Math.hypot(...step) > 0), piece.id);
      for (const [other, reason] of [...Object.entries(piece.offAfter), ...Object.entries(piece.onAfter)]) {
        assert.ok(order.includes(other), other);
        assert.match(reason, /\.$/);
      }
    }
  });
}

test('the magneto comes apart from both ends, and only what is in the way counts', () => {
  const round = new TeardownRound(magneto, 'off');
  const needs = (id) => round.blockers(id);
  assert.deepEqual(needs('castle-nut'), ['cotter-pin']);
  assert.deepEqual(needs('ignition-harness'), ['harness-screws']);
  assert.ok(needs('distributor-housing-and-gasket').includes('housing-screws'));
  assert.ok(needs('coupling-hub-and-pawls').includes('castle-nut'));
  assert.ok(needs('woodruff-key').includes('coupling-hub-and-pawls'));
  assert.ok(needs('coil').includes('rear-bearing-plate'));
  // The drive end never waits for the distributor end.
  for (const id of ['drive-gear-and-cushions', 'cotter-pin', 'castle-nut', 'coupling-shell-and-spring', 'coupling-hub-and-pawls', 'woodruff-key']) {
    assert.equal(round.refuse(id), null, id);
    round.move(id);
  }
});

test('a nut or clip holds what it is fastened to, which the shapes alone would miss', () => {
  for (const [id, held, fastener] of [
    ['plane-power-10-1051-alternator', 'drive-end-frame', 'case-nuts'],
    ['electro-mz-6222-starter', 'mounting-bolts', 'mounting-nuts'],
    ['lycoming-lw15472-fuel-pump', 'lower-body-and-valves', 'clamp-screws'],
    ['lycoming-lw15472-fuel-pump', 'pivot-pin', 'pivot-pin-clips'],
    ['bendix-s20-magneto', 'breaker-cam', 'cam-screw-and-washer'],
    ['bendix-s20-magneto', 'coil', 'coil-clamps'],
    ['slick-4373-magneto', 'flyweights', 'impulse-drum'],
  ]) {
    const piece = findActivity(id).pieces.find((candidate) => candidate.id === held);
    assert.match(piece.offAfter[fastener], /still holds? it\.$/, `${id}: ${held}`);
  }
});

test('the Bendix breaker cover is its own piece, apart from the screws that leave with it', () => {
  const bendix = findActivity('bendix-s20-magneto');
  const cover = bendix.pieces.find(({ id }) => id === 'breaker-cover');
  assert.deepEqual(cover.nodes, ['pc303_36_breaker_cover_1']);
  assert.ok(cover.offAfter['breaker-cover-screws']);
  // A nut comes off the shaft it is threaded on, never the other way round.
  assert.deepEqual(bendix.pieces.find(({ id }) => id === 'drive-nut-and-cotter-pin').offAfter, {});
});

test('a reason uses "is" for one part, even when its name ends in ss', () => {
  for (const activity of TEARDOWN_ACTIVITIES) {
    for (const { offAfter, onAfter } of activity.pieces) {
      for (const reason of [...Object.values(offAfter), ...Object.values(onAfter)]) assert.doesNotMatch(reason, /harness are/);
    }
  }
});

test('pieces that do not depend on each other go in either order', () => {
  const round = new TeardownRound(cylinder, 'off');
  for (const id of ['screws', 'cover', 'shaft', 'rocker2', 'cap', 'rocker1']) {
    assert.equal(round.refuse(id), null);
    round.move(id);
  }
  assert.equal(round.score, 60);
});

test('the base nuts wait for the shroud tubes', () => {
  const round = new TeardownRound(cylinder, 'off');
  for (const id of ids.slice(0, ids.indexOf('tubes'))) round.move(id);
  assert.match(round.refuse('nuts'), /shroud tubes/);
  round.move('tubes');
  assert.equal(round.refuse('nuts'), null);
});

test('every wrong move costs five, repeats too, and the score can go below zero', () => {
  const round = new TeardownRound(cylinder, 'off');
  for (let i = 0; i < 3; i += 1) assert.match(round.refuse('cylinder'), /base nuts/);
  round.refuse('piston');
  assert.equal(round.score, -20);
  assert.equal(round.wrong, 4);
  assert.deepEqual(round.mistakes.map(({ piece, times }) => [piece, times]), [['cylinder', 3], ['piston', 1]]);
  assert.equal(round.move('cylinder'), 0);
  assert.equal(round.moves, 0);
});

test('a hinted move earns five, and asking twice counts once', () => {
  const round = new TeardownRound(cylinder, 'on');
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
  const key = teardownBestKey(cylinder, 'off');
  saveStats(recordRound(EMPTY_STATS, key, -15, '2026-12-24'));
  assert.equal(loadStats().best[key], -15);
  saveStats(recordRound(loadStats(), key, -40, '2026-12-24'));
  assert.equal(loadStats().best[key], -15);
  saveStats(recordRound(loadStats(), key, 5, '2026-12-24'));
  assert.equal(loadStats().best[key], 5);
});

test('each activity keeps its own best score', () => {
  assert.equal(teardownBestKey(cylinder, 'off'), 'teardown:off');
  assert.equal(teardownBestKey(magneto, 'off'), 'teardown:slick-4251-magneto:off');
});

test('node names go to one piece, and hardware goes with what it holds', () => {
  const pieceOfNode = nodeSorter(cylinder);
  assert.equal(pieceOfNode('Cylinder_1_·_rocker_1'), 'rocker1');
  assert.equal(pieceOfNode('Cylinder_1_·_rocker_support_bushing_1_66610'), 'cylinder');
  assert.equal(pieceOfNode('Cylinder_1_·_rocker_cover_gasket_75906'), 'cover');
  assert.equal(pieceOfNode('Hw_cylinder-small_base_nut__383-B_cyl1_nut_3'), 'nuts');
  assert.equal(pieceOfNode('Hw_cylinder-large_base_nut__STD-2090_cyl3_nut_1'), null);
  assert.equal(pieceOfNode('Cylinder_2_·_pushrod_shroud_1_68987'), null);
  assert.equal(pieceOfNode('Hw_cylinder-lockplate_nut__STD-1411_cyl1_nut_1'), 'tubes');
  assert.equal(pieceOfNode('Hw_cylinder-lockplate_stud__25C-8_cyl1_stud_1'), 'cylinder');
  assert.equal(pieceOfNode('Hw_case-large_cylinder_stud__50-15_cylinder_stud_1'), 'base');
});

test('a model page offers its own activity, and no model has two', () => {
  assert.equal(activityOfModel('plane-power-10-1051-alternator').action, undefined);
  assert.equal(activityOfModel('lycoming-o320-d2j').action, 'Take a cylinder off');
  assert.equal(activityOfModel('airborne-211cc'), undefined);
  const models = TEARDOWN_ACTIVITIES.map(({ model }) => model);
  assert.equal(new Set(models).size, models.length);
});
