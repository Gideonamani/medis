import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { workableOrder } from '../scripts/make-teardown.mjs';
import { findBlocks } from '../scripts/teardown-blocks.mjs';

/** Shapes are drawn in millimetres; the models are in metres. */
const solid = (geometry, x = 0, y = 0, z = 0) => {
  const mesh = new THREE.Mesh(geometry.scale(0.001, 0.001, 0.001));
  mesh.position.set(x, y, z).multiplyScalar(0.001);
  mesh.updateMatrixWorld(true);
  return mesh;
};
const box = (w, h, d, ...at) => solid(new THREE.BoxGeometry(w, h, d), ...at);
const ring = (inner, outer, height) => {
  const wall = [[inner, 0], [outer, 0], [outer, height], [inner, height], [inner, 0]].map(([r, y]) => new THREE.Vector2(r, y));
  return solid(new THREE.LatheGeometry(wall, 64));
};
const up = [new THREE.Vector3(0, 50, 0)];
const inTheWay = (groups) => Object.fromEntries(findBlocks(groups).map((blocks, i) => [groups[i].id, blocks.map(({ id }) => id)]));

test('a screw head holds the plate under it, and the plate does not hold the screw', () => {
  const screw = [solid(new THREE.CylinderGeometry(4, 4, 3, 32), 0, 3.5), solid(new THREE.CylinderGeometry(2, 2, 10, 32), 0, -3)];
  const plate = ring(2.2, 15, 2);
  assert.deepEqual(inTheWay([{ id: 'screw', nodes: screw, path: up }, { id: 'plate', nodes: [plate], path: up }]),
    { screw: [], plate: ['screw'] });
});

test('a shaft slides out of a hole it fits, and a shoulder stops it', () => {
  const shaft = solid(new THREE.CylinderGeometry(5, 5, 40, 64), 0, -10);
  const shouldered = [shaft, solid(new THREE.CylinderGeometry(7, 7, 5, 64), 0, -10)];
  const plate = { id: 'plate', nodes: [ring(5.1, 15, 4)], path: [] };
  assert.deepEqual(inTheWay([{ id: 'shaft', nodes: [shaft], path: up }, plate]).shaft, []);
  assert.deepEqual(inTheWay([{ id: 'shaft', nodes: shouldered, path: up }, plate]).shaft, ['plate']);
});

test('only what is on the way counts, at every turn of the way', () => {
  const others = [
    { id: 'beside', nodes: [box(10, 10, 10, 11, 20)], path: [] },
    { id: 'behind', nodes: [box(10, 10, 10, 0, -20)], path: [] },
    { id: 'beyond', nodes: [box(10, 10, 10, 0, 90)], path: [] },
    { id: 'round-the-corner', nodes: [box(10, 10, 10, 40, 50)], path: [] },
  ];
  const mover = (path) => inTheWay([{ id: 'mover', nodes: [box(10, 10, 10)], path }, ...others]).mover;
  assert.deepEqual(mover(up), []);
  assert.deepEqual(mover([...up, new THREE.Vector3(60, 0, 0)]), ['round-the-corner']);
  assert.deepEqual(mover([new THREE.Vector3(0, -30, 0)]), ['behind']);
});

test('the order goes by what is in the way, and a tight fit cannot lock it up', () => {
  const [pulley, nut, seal, shaft] = ['pulley', 'nut', 'seal', 'shaft'].map((id) => ({ id, areas: new Map() }));
  pulley.areas.set(nut, 131);
  seal.areas.set(shaft, 8);
  shaft.areas.set(seal, 2).set(pulley, 50);
  const dropped = [];
  const order = workableOrder([pulley, nut, seal, shaft], (piece, other) => dropped.push([piece.id, other.id]));
  assert.deepEqual(order.map(({ id }) => id), ['nut', 'pulley', 'shaft', 'seal']);
  assert.deepEqual(dropped, [['shaft', 'seal']]);
});
