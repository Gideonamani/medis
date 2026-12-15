import test from 'node:test';
import assert from 'node:assert/strict';
import { GestureRecognizer } from '../src/interaction/gesture-controller.ts';

function createFakeTimers() {
  let now = 1000;
  let nextId = 1;
  const scheduled = new Map();

  return {
    timers: {
      now: () => now,
      setTimeout: (fn, ms) => {
        const id = nextId++;
        scheduled.set(id, { fn, at: now + ms });
        return id;
      },
      clearTimeout: (id) => {
        scheduled.delete(id);
      },
    },
    advance(ms) {
      now += ms;
      for (const [id, item] of Array.from(scheduled.entries())) {
        if (item.at <= now) {
          scheduled.delete(id);
          item.fn();
        }
      }
    },
  };
}

function tap(rec, { x = 100, y = 100, pointerType = 'mouse', button = 0, id = 1, dx = 0, dy = 0 } = {}) {
  rec.handlePointerDown({ pointerId: id, pointerType, button, clientX: x, clientY: y });
  if (dx !== 0 || dy !== 0) {
    rec.handlePointerMove({ pointerId: id, clientX: x + dx, clientY: y + dy });
  }
  rec.handlePointerUp({ pointerId: id, pointerType, button, clientX: x + dx, clientY: y + dy });
}

test('single click fires immediately and does not trigger double or triple tap', () => {
  const clock = createFakeTimers();
  const events = [];
  const rec = new GestureRecognizer(
    {
      onSingleTap: () => events.push('single'),
      onDoubleTap: () => events.push('double'),
      onTripleTap: () => events.push('triple'),
    },
    {},
    clock.timers
  );

  tap(rec);
  assert.deepEqual(events, ['single']);
  clock.advance(500);
  assert.deepEqual(events, ['single']);
});

test('double click fires after triple-tap grace window expires', () => {
  const clock = createFakeTimers();
  const events = [];
  const rec = new GestureRecognizer(
    {
      onSingleTap: () => events.push('single'),
      onDoubleTap: () => events.push('double'),
      onTripleTap: () => events.push('triple'),
    },
    { multiTapWindowMs: 300, tripleTapGraceMs: 250 },
    clock.timers
  );

  tap(rec);
  clock.advance(100);
  tap(rec);
  assert.deepEqual(events, ['single']); // Not fired yet during grace window.
  clock.advance(260);
  assert.deepEqual(events, ['single', 'double']);
});

test('triple click cancels pending double-click hide and fires triple-tap instead', () => {
  const clock = createFakeTimers();
  const events = [];
  const rec = new GestureRecognizer(
    {
      onSingleTap: () => events.push('single'),
      onDoubleTap: () => events.push('double'),
      onTripleTap: () => events.push('triple'),
    },
    { multiTapWindowMs: 300, tripleTapGraceMs: 250 },
    clock.timers
  );

  tap(rec);
  clock.advance(110);
  tap(rec);
  clock.advance(110);
  tap(rec);
  clock.advance(500);

  assert.equal(events.includes('double'), false, 'double-tap hide MUST NOT fire on triple-click');
  assert.deepEqual(events, ['single', 'triple']);
});

test('camera orbit drag suppresses accidental click selection', () => {
  const clock = createFakeTimers();
  const events = [];
  const rec = new GestureRecognizer(
    { onSingleTap: () => events.push('single') },
    { mouseMoveThresholdPx: 7 },
    clock.timers
  );

  tap(rec, { dx: 24, dy: 4 });
  assert.deepEqual(events, []);
});

test('right-click without drag fires context action; right-drag pan does not', () => {
  const clock = createFakeTimers();
  const events = [];
  const rec = new GestureRecognizer(
    { onContextAction: () => events.push('context') },
    { mouseMoveThresholdPx: 7 },
    clock.timers
  );

  tap(rec, { button: 2, dx: 0, dy: 0 });
  assert.deepEqual(events, ['context']);

  tap(rec, { button: 2, dx: 30, dy: 12 });
  assert.deepEqual(events, ['context']);
});

test('mobile long-press triggers context action and suppresses subsequent tap', () => {
  const clock = createFakeTimers();
  const events = [];
  const rec = new GestureRecognizer(
    {
      onSingleTap: () => events.push('single'),
      onContextAction: () => events.push('context'),
    },
    { longPressMs: 500 },
    clock.timers
  );

  rec.handlePointerDown({ pointerId: 1, pointerType: 'touch', button: 0, clientX: 50, clientY: 50 });
  clock.advance(520);
  rec.handlePointerUp({ pointerId: 1, pointerType: 'touch', button: 0, clientX: 50, clientY: 50 });

  assert.deepEqual(events, ['context']);
});

test('multi-touch pinch/pan cancels tap and long-press cleanly', () => {
  const clock = createFakeTimers();
  const events = [];
  const rec = new GestureRecognizer(
    {
      onSingleTap: () => events.push('single'),
      onContextAction: () => events.push('context'),
    },
    { longPressMs: 500 },
    clock.timers
  );

  rec.handlePointerDown({ pointerId: 1, pointerType: 'touch', button: 0, clientX: 40, clientY: 40 });
  rec.handlePointerDown({ pointerId: 2, pointerType: 'touch', button: 0, clientX: 90, clientY: 90 });
  clock.advance(600);
  rec.handlePointerUp({ pointerId: 2, pointerType: 'touch', button: 0, clientX: 90, clientY: 90 });
  rec.handlePointerUp({ pointerId: 1, pointerType: 'touch', button: 0, clientX: 40, clientY: 40 });

  assert.deepEqual(events, []);
});

test('pointercancel and wheel zoom abort pending multi-tap sequences', () => {
  const clock = createFakeTimers();
  const events = [];
  const rec = new GestureRecognizer(
    {
      onSingleTap: () => events.push('single'),
      onDoubleTap: () => events.push('double'),
    },
    { multiTapWindowMs: 300, tripleTapGraceMs: 250 },
    clock.timers
  );

  tap(rec);
  clock.advance(80);
  rec.handleWheel();
  clock.advance(30);
  tap(rec);
  clock.advance(400);
  assert.deepEqual(events, ['single']);

  rec.handlePointerDown({ pointerId: 9, pointerType: 'touch', button: 0, clientX: 20, clientY: 20 });
  rec.handlePointerCancel({ pointerId: 9 });
  clock.advance(600);
  assert.deepEqual(events, ['single']);
});

test('without a triple-tap callback, a double tap fires at once', () => {
  const clock = createFakeTimers();
  const events = [];
  const rec = new GestureRecognizer(
    { onSingleTap: () => events.push('single'), onDoubleTap: () => events.push('double') },
    {},
    clock.timers
  );

  tap(rec);
  clock.advance(100);
  tap(rec);
  assert.deepEqual(events, ['single', 'double']);
  clock.advance(100);
  tap(rec);
  assert.deepEqual(events, ['single', 'double', 'single'], 'a third tap starts over');
});
