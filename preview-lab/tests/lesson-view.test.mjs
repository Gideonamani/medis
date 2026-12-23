import assert from 'node:assert/strict';
import test from 'node:test';
import * as THREE from 'three';
import { isClosed } from '../src/scene/section-caps.ts';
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
