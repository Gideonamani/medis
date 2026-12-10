import test from 'node:test';
import assert from 'node:assert/strict';
import { timeBasedDampingFactor } from '../src/perf/damping.ts';

test('time-based damping factor stays in (0, 1] for any dt, including negative (issue #29 hotfix)', () => {
  for (const dt of [-0.05, -0.001, 0, 0.001, 1 / 90, 1 / 60, 0.022, 0.1, 5, NaN, Infinity]) {
    const f = timeBasedDampingFactor(dt, 50);
    assert.ok(f > 0 && f <= 1, `dt=${dt} -> ${f}`);
  }
  // tau = 50 ms: about 0.20 per 11.1 ms frame (90 Hz), 0.36 per 22 ms frame.
  assert.ok(Math.abs(timeBasedDampingFactor(1 / 90, 50) - 0.199) < 0.01);
  assert.ok(Math.abs(timeBasedDampingFactor(0.022, 50) - 0.356) < 0.01);
});

test('damping loop converges: simulated OrbitControls delta decays monotonically', () => {
  // OrbitControls applies delta*f to the camera and keeps delta*(1-f). With f in (0,1] the
  // remaining delta shrinks every frame; a negative f made it grow (the fly-off bug).
  let delta = 1;
  let applied = 0;
  for (const dt of [-0.004, 0.011, -0.002, 0.022, 0.011, 0.033, 0.011]) {
    const f = timeBasedDampingFactor(dt, 50);
    applied += delta * f;
    const next = delta * (1 - f);
    assert.ok(next <= delta && next >= 0);
    delta = next;
  }
  assert.ok(applied <= 1 && applied > 0.5);
});
