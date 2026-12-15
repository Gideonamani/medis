import { test } from 'node:test';
import assert from 'node:assert/strict';
import { InputTracker, wheelKind } from '../src/ui/input-kind.ts';

const wheel = (deltaY, timeStamp, more = {}) => ({ deltaX: 0, deltaY, deltaMode: 0, shiftKey: false, timeStamp, ...more });

test('a wheel notch reads as a mouse, a gentle or sideways scroll as a touchpad', () => {
  assert.equal(wheelKind(wheel(100, 0)), 'mouse');
  assert.equal(wheelKind(wheel(3, 0, { deltaMode: 1 })), 'mouse');
  assert.equal(wheelKind(wheel(4, 0)), 'touchpad');
  assert.equal(wheelKind(wheel(60, 0, { deltaX: 8 })), 'touchpad');
});

test('the guide opens on the kind of input used last', () => {
  const input = new InputTracker();
  assert.equal(input.current(false), 'mouse');
  assert.equal(input.current(true), 'touch');
  input.wheel(wheel(3, 1000));
  input.wheel(wheel(120, 1020)); // the same swipe, faster
  input.press('mouse');
  assert.equal(input.current(false), 'touchpad');
  input.press('touch');
  assert.equal(input.current(false), 'touch');
  input.press('mouse');
  assert.equal(input.current(true), 'mouse');
  input.wheel(wheel(4, 2000));
  assert.equal(input.current(false), 'touchpad');
  input.wheel(wheel(100, 3000));
  assert.equal(input.current(false), 'mouse');
});
