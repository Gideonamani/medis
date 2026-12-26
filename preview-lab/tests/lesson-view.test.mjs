import assert from 'node:assert/strict';
import test from 'node:test';
import * as THREE from 'three';
import { isClosed } from '../src/scene/section-caps.ts';
import { SceneManager } from '../src/scene/scene-manager.ts';
import { LessonView } from '../src/ui/lesson-view.ts';

const off = { axis: 'none', position: 0, inverted: false };
const reader = { vizMode: 'solid', section: off };
const lesson = { vizMode: 'xray', section: { axis: 'z', position: 0.1, inverted: true }, coverIds: [], wholeIds: [] };

test('a lesson opens in its own view and gives the reader theirs back', () => {
  const view = new LessonView();
  assert.deepEqual(view.enter('operating-cycle', lesson, reader), { vizMode: 'xray', section: lesson.section });
  // Choosing it again keeps whatever the reader changed it to while it played.
  assert.equal(view.enter('operating-cycle', lesson, reader), null);
  assert.deepEqual(view.enter('exploded', undefined, { vizMode: 'lines', section: off }), reader);
  assert.equal(view.enter(null, undefined, reader), null);
});

test('motions with no view of their own leave the view alone', () => {
  assert.equal(new LessonView().enter('operating-cycle', undefined, reader), null);
});

test('only closed meshes are capped', () => {
  const box = new THREE.BoxGeometry(1, 1, 1);
  assert.equal(isClosed([box]), true);
  assert.equal(isClosed([new THREE.PlaneGeometry(1, 1)]), false);
  const open = box.clone();
  open.setIndex(Array.from(box.getIndex().array).slice(6));
  assert.equal(isClosed([open]), false);
});

test('a cut removes the flows inside the model and keeps those drawn in front of it', () => {
  const flow = (extras) => Object.assign(new THREE.Mesh(new THREE.BoxGeometry(), new THREE.MeshBasicMaterial()), { userData: { motion_helper: 'operating-cycle', ...extras } });
  const inside = flow({}), front = flow({ in_front: true });
  const modelRoot = new THREE.Group().add(inside, front);
  const plane = new THREE.Plane();
  Object.assign(Object.create(SceneManager.prototype), { modelRoot }).clipMotionHelpers([plane]);
  assert.deepEqual(inside.material.clippingPlanes, [plane]);
  assert.equal(front.material.clippingPlanes, null);
});
