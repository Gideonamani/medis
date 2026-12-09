import test from 'node:test';
import assert from 'node:assert/strict';
import { acesFilmic, inverseAcesFilmic } from '../src/perf/still-refiner.ts';

test('inverse ACES maps the viewer backgrounds back onto themselves (issue #29)', () => {
  // Linear values of the light (#edf1f6) and dark (#0f172a) viewer backgrounds.
  const srgbToLinear = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  for (const hex of [0xedf1f6, 0x0f172a]) {
    const target = [(hex >> 16) & 255, (hex >> 8) & 255, hex & 255].map((v) => srgbToLinear(v / 255));
    const pre = inverseAcesFilmic(target, 1.08);
    const back = acesFilmic(pre, 1.08);
    back.forEach((v, i) => assert.ok(Math.abs(v - target[i]) < 1e-4, `channel ${i}: ${v} vs ${target[i]}`));
  }
});
