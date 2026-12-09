import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { buildEngineeringHierarchy } from '../src/selection/hierarchy-resolver.ts';
import { RenderBatcher } from '../src/scene/render-batcher.ts';

function makeBoxMesh(name, sx, sy, sz, pos, colorHex, metalness = 0.2, roughness = 0.5) {
  const geo = new THREE.BoxGeometry(sx, sy, sz);
  geo.computeBoundingBox();
  geo.computeBoundingSphere();
  const mat = new THREE.MeshStandardMaterial({ color: colorHex, metalness, roughness });
  const mesh = new THREE.Mesh(geo, mat);
  mesh.name = name;
  mesh.position.set(pos[0], pos[1], pos[2]);
  return mesh;
}

test('RenderBatcher packs same-material meshes, preserves per-part raycast & visibility, and supports Eco + culling', () => {
  const root = new THREE.Group();
  const upperCowl = makeBoxMesh('Cowl__0552162-24_Upper_Cowl_Assembly', 1.0, 0.5, 1.0, [0, 0.25, 0], 0xffffff, 0.2, 0.5);
  const lowerCowl = makeBoxMesh('Cowl__0552162-35_Lower_Cowl_Assembly', 1.0, 0.5, 1.0, [0, -0.25, 0], 0xffffff, 0.2, 0.5);
  // Deeply interior part strictly inside cowling box and aft of front inlet cutoff
  const piston = makeBoxMesh('Cylinder_3__piston', 0.1, 0.1, 0.1, [-0.25, 0.0, 0.0], 0xaaaaaa, 0.2, 0.5);
  // Tiny exterior fastener
  const bolt = makeBoxMesh('Cowl__Nose_Cap_Attach_Screw_Upper_1', 0.01, 0.01, 0.01, [0.55, 0.1, 0.0], 0x888888, 0.9, 0.3);

  root.add(upperCowl, lowerCowl, piston, bolt);
  root.updateMatrixWorld(true);

  const hierarchy = buildEngineeringHierarchy(root);
  const batcher = new RenderBatcher(root, hierarchy, 1.0);

  // 4 meshes sharing 2 material/roughness bins -> 2 BatchedMesh buckets!
  assert.equal(batcher.batchedMeshCount, 4);
  assert.equal(batcher.bucketCount, 2);
  assert.equal(batcher.hasCowlingEnclosure, true);

  // Original meshes are hidden while batched instances render.
  assert.equal(upperCowl.visible, false);
  assert.equal(piston.visible, false);

  // Raycasting hits the BatchedMesh and resolves back to the exact original THREE.Mesh.
  const rc = new THREE.Raycaster(new THREE.Vector3(0, 0.25, 4), new THREE.Vector3(0, 0, -1));
  const hitMesh = batcher.pickMesh(rc, null);
  assert.equal(hitMesh, upperCowl);

  // Hiding upperCowl removes it from raycast immediately.
  batcher.setMeshState(upperCowl, false, false);
  const hitAfterHide = batcher.pickMesh(rc, null);
  assert.notEqual(hitAfterHide, upperCowl);
  batcher.setMeshState(upperCowl, true, false);

  // Promoting upperCowl for selection shows its original mesh while hiding its batched instance.
  batcher.setMeshState(upperCowl, true, true);
  assert.equal(upperCowl.visible, true);
  batcher.setMeshState(upperCowl, true, false);
  assert.equal(upperCowl.visible, false);

  // Eco mode swaps buckets to lightweight Lambert / Phong materials.
  batcher.setEcoMaterials(true);
  const mats = batcher.group.children.map((c) => c.material);
  assert.ok(mats.some((m) => m.isMeshLambertMaterial));
  assert.ok(mats.some((m) => m.isMeshPhongMaterial));

  // Cowling intact -> interior piston is culled; hiding upperCowl restores it immediately.
  const culledIntact = batcher.updateInteriorCulling({
    hiddenPartIds: new Set(),
    translucentPartIds: new Set(),
    isolatedPartIds: null,
    vizMode: 'solid',
    hasClipping: false,
    hasMovingAnimation: false,
  });
  assert.equal(culledIntact, 1);

  const culledOpen = batcher.updateInteriorCulling({
    hiddenPartIds: new Set(['Cowl__0552162-24_Upper_Cowl_Assembly']),
    translucentPartIds: new Set(),
    isolatedPartIds: null,
    vizMode: 'solid',
    hasClipping: false,
    hasMovingAnimation: false,
  });
  assert.equal(culledOpen, 0);

  // Interaction culling hides tiny bolt when viewed from far away (< 4px projected radius) and restores on end.
  const cam = new THREE.PerspectiveCamera(40, 1, 0.1, 100);
  cam.position.set(0, 0, 10);
  cam.lookAt(0, 0, 0);
  cam.updateMatrixWorld(true);
  const culledFasteners = batcher.updateInteractionCulling(cam, 800, 4.0);
  assert.ok(culledFasteners >= 1);
  batcher.clearInteractionCulling();
  assert.equal(batcher.interactionCulledCount, 0);

  batcher.dispose();
});
