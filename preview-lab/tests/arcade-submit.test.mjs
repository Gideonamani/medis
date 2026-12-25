import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { stripTypeScriptTypes } from 'node:module';
import test from 'node:test';
import { runInNewContext } from 'node:vm';
import { ArcadeRound, formatClock, questionSecondsForMode } from '../src/arcade/arcade-game.ts';

// Exercise the controller with a manual clock, without loading the WebGL scene or creating a canvas.
const source = readFileSync(new URL('../src/ui/arcade-play.ts', import.meta.url), 'utf8');
const controller = stripTypeScriptTypes(source.slice(source.indexOf('export class ArcadePlay ')))
  .replace('export class ArcadePlay', 'class ArcadePlay');

function submitAt(ms, timed = true) {
  let now = 0;
  const prototype = runInNewContext(controller + '\nArcadePlay.prototype', {
    performance: { now: () => now }, document: { hidden: false }, formatClock, questionSecondsForMode,
  });
  const play = Object.assign(Object.create(prototype), {
    round: new ArcadeRound('find', ['pump']), timed, elapsed: 0, lastTick: 0,
    options: { mode: 'find', host: { querySelector: () => null } },
    showAllParts() {}, render() {}, resetView() {},
  });
  play.startQuestion();
  play.marked = { answer: 'pump', partId: 'pump' };
  now = 29900;
  play.tick();
  now = ms;
  play.submit();
  return play;
}

test('a marked answer cannot score at or after expiry between timer callbacks', () => {
  for (const ms of [30000, 30050]) {
    const play = submitAt(ms);
    assert.equal(play.round.score, 0);
    assert.equal(play.round.phase, 'shown');
    assert.equal(play.timedOut, true);
    assert.equal(play.marked, null);
    assert.deepEqual(play.round.review, ['pump']);
  }
});

test('an on-time answer and an untimed answer still score', () => {
  assert.equal(submitAt(29999).round.score, 1);
  assert.equal(submitAt(31000, false).round.score, 1);
});
