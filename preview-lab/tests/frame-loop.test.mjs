import { test } from 'node:test';
import assert from 'node:assert/strict';
import { FrameLoop } from '../src/perf/frame-loop.ts';

/** Stands in for requestAnimationFrame: `step` runs everything waiting for the next frame. */
function screen() {
  let waiting = new Map();
  let next = 0;
  return {
    schedule: (callback) => {
      next += 1;
      waiting.set(next, callback);
      return next;
    },
    unschedule: (id) => waiting.delete(id),
    get waiting() {
      return waiting.size;
    },
    step(now = 0) {
      const due = [...waiting.values()];
      waiting = new Map();
      for (const callback of due) callback(now);
    },
  };
}

test('a redraw asked for during a frame does not add a second frame', () => {
  const s = screen();
  let frames = 0;
  // What a drag does: the camera controls report a change from inside every frame.
  const loop = new FrameLoop(
    () => {
      frames += 1;
      loop.request();
      return true;
    },
    () => {},
    s.schedule,
    s.unschedule
  );
  loop.request();
  for (let i = 0; i < 10; i += 1) {
    assert.equal(s.waiting, 1);
    s.step();
  }
  assert.equal(frames, 10);
});

test('the loop wakes once, rests when a frame needs no other, and can be stopped', () => {
  const s = screen();
  let frames = 0;
  let wakes = 0;
  const loop = new FrameLoop(
    () => {
      frames += 1;
      return false;
    },
    () => {
      wakes += 1;
    },
    s.schedule,
    s.unschedule
  );
  loop.request();
  loop.request();
  assert.equal(s.waiting, 1);
  assert.equal(wakes, 1);
  s.step();
  assert.equal(s.waiting, 0);
  assert.equal(frames, 1);
  loop.request();
  assert.equal(wakes, 2);
  loop.stop();
  s.step();
  assert.equal(frames, 1);
});

test('a frame that throws does not leave the loop stuck', () => {
  const s = screen();
  let frames = 0;
  const loop = new FrameLoop(
    () => {
      frames += 1;
      throw new Error('lost context');
    },
    () => {},
    s.schedule,
    s.unschedule
  );
  loop.request();
  assert.throws(() => s.step(), /lost context/);
  loop.request();
  assert.equal(s.waiting, 1);
  assert.equal(frames, 1);
});
