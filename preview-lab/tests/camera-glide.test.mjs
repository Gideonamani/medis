import { test } from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { easeInOut, orbitBetween } from '../src/scene/camera-glide.ts';

const view = (x, y, z) => ({ position: new THREE.Vector3(x, y, z), target: new THREE.Vector3() });
const near = (a, b) => assert.ok(a.distanceTo(b) < 1e-6, `${a.toArray()} is not ${b.toArray()}`);

test('a glide starts and ends on the two views and eases at both ends', () => {
  const start = view(10, 0, 0);
  const end = { position: new THREE.Vector3(1, 2, 7), target: new THREE.Vector3(1, 2, 3) };
  const position = new THREE.Vector3();
  const target = new THREE.Vector3();
  orbitBetween(start, end, 0, position, target);
  near(position, start.position);
  orbitBetween(start, end, 1, position, target);
  near(position, end.position);
  near(target, end.target);
  assert.equal(easeInOut(0), 0);
  assert.equal(easeInOut(1), 1);
  assert.ok(easeInOut(0.1) < 0.01 && easeInOut(0.9) > 0.99);
});

test('a half turn goes round the model, keeping its distance', () => {
  const position = new THREE.Vector3();
  const target = new THREE.Vector3();
  orbitBetween(view(0, 0, 10), view(0, 0, -10), 0.5, position, target);
  assert.ok(Math.abs(position.length() - 10) < 1e-6);
});

test('the turn takes the short way past the back of the model', () => {
  const position = new THREE.Vector3();
  const target = new THREE.Vector3();
  const at = (degrees) => view(10 * Math.sin((degrees * Math.PI) / 180), 0, 10 * Math.cos((degrees * Math.PI) / 180));
  orbitBetween(at(170), at(-170), 0.5, position, target);
  near(position, at(180).position);
});
