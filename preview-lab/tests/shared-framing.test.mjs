import test from 'node:test';
import assert from 'node:assert/strict';
import { sharedFramingScale } from '../src/scene/shared-framing.ts';

const close = (a, b) => assert.ok(Math.abs(a - b) < 1e-12, `${a} != ${b}`);

test('a shared view matches the shorter side of the sender and receiver viewports', () => {
  close(sharedFramingScale(1.8, 0.48), 1 / 0.48); // laptop to phone
  close(sharedFramingScale(0.48, 1.8), 0.48);     // phone to laptop
  close(sharedFramingScale(1.8, 1.33), 1);        // both landscape: heights already match
  close(sharedFramingScale(0.6, 0.48), 0.6 / 0.48);
  close(sharedFramingScale(0.48, 0.48), 1);
});

test('a link with no usable viewport shape keeps the sender camera', () => {
  for (const aspect of [undefined, 0, -1, Number.NaN]) close(sharedFramingScale(aspect, 0.48), 1);
});
