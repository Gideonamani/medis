import assert from 'node:assert/strict';
import test from 'node:test';
import { EMPTY_STATS, recordRound } from '../src/arcade/arcade-game.ts';
import { loadStats, saveStats } from '../src/arcade/arcade-store.ts';

function storage(t, initial) {
  const original = Object.getOwnPropertyDescriptor(globalThis, 'localStorage');
  const data = new Map([['medis.arcade', JSON.stringify(initial)]]);
  Object.defineProperty(globalThis, 'localStorage', {
    configurable: true,
    value: { getItem: (key) => data.get(key) ?? null, setItem: (key, value) => data.set(key, value) },
  });
  t.after(() => {
    if (original) Object.defineProperty(globalThis, 'localStorage', original);
    else delete globalThis.localStorage;
  });
}

test('a damaged best-score table does not prevent completing the next quiz', (t) => {
  storage(t, { rounds: 8, best: null, lastDay: '2026-12-20', streakDays: 3 });
  saveStats(recordRound(loadStats(), 'quiz:engine', 7, '2026-12-21'));
  assert.deepEqual(loadStats(), { rounds: 9, best: { 'quiz:engine': 7 }, lastDay: '2026-12-21', streakDays: 4 });
});

test('invalid counters restart without discarding valid game and quiz scores', (t) => {
  storage(t, {
    rounds: '8', streakDays: '3', lastDay: '2026-12-21',
    best: { find: 6, job: -1, internals: 1.5, 'quiz:engine': 0, 'quiz:old': '9' },
  });
  const stats = loadStats();
  assert.deepEqual(stats, { ...EMPTY_STATS, best: { find: 6, 'quiz:engine': 0 } });
  const next = recordRound(stats, 'find', 4, '2026-12-21');
  assert.equal(next.streakDays, 1);
  assert.equal(next.rounds, 1);
  assert.equal(next.best.find, 6);
});

test('invalid dates and score arrays do not survive a read', (t) => {
  storage(t, { rounds: 4, lastDay: '2026-02-30', streakDays: 2, best: [3] });
  assert.deepEqual(loadStats(), { ...EMPTY_STATS, rounds: 4 });
});
