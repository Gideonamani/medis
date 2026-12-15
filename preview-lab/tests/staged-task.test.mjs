import test from 'node:test';
import assert from 'node:assert/strict';
import { StagedTask } from '../src/perf/staged-task.ts';

/** A browser's turns, driven by hand. */
function turns() {
  const queue = new Map();
  let next = 1;
  return {
    schedule: (run) => {
      queue.set(next, run);
      return next++;
    },
    unschedule: (handle) => queue.delete(handle),
    pending: () => queue.size,
    /** One turn: runs whatever was waiting when it began. */
    turn() {
      const waiting = [...queue.entries()];
      queue.clear();
      for (const [, run] of waiting) run();
    },
  };
}

test('a step runs on each turn until it says it is done, the first on the next turn', () => {
  const t = turns();
  const task = new StagedTask(t.schedule, t.unschedule);
  const seen = [];
  task.run(() => {
    seen.push(seen.length);
    return seen.length === 3;
  });
  assert.deepEqual(seen, [], 'nothing runs before the next turn');
  assert.equal(task.running, true);
  t.turn();
  t.turn();
  t.turn();
  assert.deepEqual(seen, [0, 1, 2]);
  assert.equal(task.running, false);
  t.turn();
  assert.equal(seen.length, 3, 'a finished run asks for no more turns');
  assert.equal(t.pending(), 0);
});

test('starting another run ends the one in progress for good', () => {
  const t = turns();
  const task = new StagedTask(t.schedule, t.unschedule);
  const log = [];
  task.run(() => (log.push('a'), false));
  t.turn();
  task.run(() => (log.push('b'), true));
  t.turn();
  t.turn();
  assert.deepEqual(log, ['a', 'b']);
});

test('cancel stops a run that has not finished, and what was already queued does nothing', () => {
  const t = turns();
  const task = new StagedTask(t.schedule, t.unschedule);
  let steps = 0;
  task.run(() => (steps += 1, false));
  t.turn();
  assert.equal(steps, 1);
  task.cancel();
  assert.equal(task.running, false);
  assert.equal(t.pending(), 0, 'the waiting turn is given back');
  t.turn();
  assert.equal(steps, 1);
});

test('a turn that was already running when cancel came does not carry on', () => {
  const t = turns();
  const task = new StagedTask(t.schedule, t.unschedule);
  let steps = 0;
  task.run(() => {
    steps += 1;
    task.cancel(); // as when a tap lands in the middle of a step
    return false;
  });
  t.turn();
  t.turn();
  assert.equal(steps, 1);
  assert.equal(t.pending(), 0);
});

test('a step that throws leaves the task free for the next run', () => {
  const t = turns();
  const task = new StagedTask(t.schedule, t.unschedule);
  task.run(() => {
    throw new Error('boom');
  });
  assert.throws(() => t.turn(), /boom/);
  assert.equal(task.running, false);
  let ran = false;
  task.run(() => (ran = true));
  t.turn();
  assert.equal(ran, true);
});
