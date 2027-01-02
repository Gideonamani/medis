import test from 'node:test';
import assert from 'node:assert/strict';
import { depthStep, nearPlane } from '../src/scene/near-plane.ts';

const COMANCHE = 1.2; // m, the radius of the largest model's sphere

test('two faces 1 mm apart stay apart at every distance the controls allow', () => {
  for (let away = 0.15 * COMANCHE; away <= 12 * COMANCHE; away *= 1.2) {
    const step = depthStep(away, nearPlane(COMANCHE, away));
    assert.ok(step < 0.0001, `${step * 1000} mm at ${away.toFixed(1)} m`);
  }
  assert.ok(depthStep(10, 0.002 * COMANCHE) > 0.001, 'as it was with a fixed near plane');
});

test('nothing near the target is cut off, and close up it stays where it was', () => {
  for (const away of [0.18, 1, 14]) assert.ok(nearPlane(COMANCHE, away) < 0.05 * away);
  assert.equal(nearPlane(COMANCHE, 0.05), 0.002 * COMANCHE);
  assert.equal(nearPlane(0.05, 0.01), 0.001);
});
