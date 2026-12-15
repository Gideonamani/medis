import { test } from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { SelectionVisualManager } from '../src/selection/selection-manager.ts';

/** Two parts that share one loaded material, as most parts of a model do. */
function model() {
  const paint = new THREE.MeshStandardMaterial({ color: 0x808080 });
  const meshes = [new THREE.Mesh(new THREE.BoxGeometry(), paint), new THREE.Mesh(new THREE.BoxGeometry(), paint)];
  const parts = new Map(meshes.map((mesh, i) => [`p${i}`, { id: `p${i}`, meshes: [mesh] }]));
  const visuals = new SelectionVisualManager();
  visuals.attachHierarchy({ parts });
  return { paint, meshes, visuals };
}

test('a look is made once and reused, not copied again on each change', () => {
  const { paint, meshes, visuals } = model();
  visuals.setVisualizationMode('xray');
  const dimmed = meshes[0].material;
  assert.notEqual(dimmed, paint);
  assert.equal(meshes[1].material, dimmed);
  visuals.setSelection(['p0']);
  const picked = meshes[0].material;
  assert.notEqual(picked, dimmed);
  visuals.setSelection(['p1']);
  assert.equal(meshes[0].material, dimmed);
  assert.equal(meshes[1].material, picked);
  visuals.setSelection([]);
  visuals.setVisualizationMode('solid');
  assert.equal(meshes[0].material, paint);
  visuals.setVisualizationMode('xray');
  assert.equal(meshes[0].material, dimmed);
});

test('moving a section cut keeps the materials; ending it restores them', () => {
  const { paint, meshes, visuals } = model();
  const plane = new THREE.Plane(new THREE.Vector3(1, 0, 0), 0);
  visuals.setClippingPlanes([plane]);
  const cut = meshes[0].material;
  assert.deepEqual(cut.clippingPlanes, [plane]);
  plane.constant = 2;
  visuals.setClippingPlanes([plane]);
  assert.equal(meshes[0].material, cut);
  visuals.setClippingPlanes([]);
  assert.equal(meshes[0].material, paint);
});
