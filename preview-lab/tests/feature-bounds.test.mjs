import test from 'node:test';
import assert from 'node:assert/strict';
import { meshBounds, placeFits } from '../scripts/feature-bounds.mjs';
import { surfaceDistance } from '../scripts/surface-distance.mjs';

test('a ring can exceed a flat mesh between all eight accepted surface samples', () => {
  const triangles = new Float64Array([
    -1, -1, 0, 0.995, -1, 0, 0.995, 1, 0,
    -1, -1, 0, 0.995, 1, 0, -1, 1, 0,
  ]);
  const bounds = meshBounds(triangles);
  for (let i = 0; i < 8; i++) {
    const angle = i * Math.PI / 4 + 0.13;
    assert.ok(surfaceDistance([Math.cos(angle), Math.sin(angle), 0], triangles) < 0.0006);
  }
  const ring = { center: [0, 0, 0], axis: [0, 0, 2], radius: 1 };
  assert.equal(placeFits({ ring }, bounds, 0.0006), false);
  assert.equal(placeFits({ ring: { ...ring, radius: 0.995 } }, bounds, 0.0006), true);
});

test('tilted ring uses projected radii and points respect the tolerance on both sides', () => {
  const bounds = { min: [-0.71, -1, -0.71], max: [0.71, 1, 0.71] };
  const ring = { center: [0, 0, 0], axis: [2, 0, -2], radius: 1 };
  assert.ok(placeFits({ ring }, bounds, 0));
  for (const sign of [-1, 1]) {
    const point = x => ({ points: [{ at: [sign * x, 0, 0] }] });
    assert.ok(placeFits(point(0.7105), bounds, 0.0006));
    assert.equal(placeFits(point(0.711), bounds, 0.0006), false);
  }
});

test('empty, incomplete and non-finite meshes cannot verify anchors', () => {
  for (const invalid of [[], [1, 2, 3], Array(9).fill(NaN)]) assert.throws(() => meshBounds(invalid));
});
