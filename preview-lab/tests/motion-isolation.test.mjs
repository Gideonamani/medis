import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { SelectionVisualManager } from '../src/selection/selection-manager.ts';
import { buildEngineeringHierarchy } from '../src/selection/hierarchy-resolver.ts';
import { operatingParts, resolveMotionParts } from '../src/selection/motion-parts.ts';

function fixture() {
  const root = new THREE.Group();
  const meshes = ['starter', 'case', 'context', 'bolt', 'arrow'].map(name => {
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(), new THREE.MeshStandardMaterial());
    mesh.name = name;
    root.add(mesh);
    return mesh;
  });
  meshes[4].userData.motion_helper = 'starting-system';
  const hierarchy = buildEngineeringHierarchy(root, null);
  const visuals = new SelectionVisualManager();
  visuals.attachHierarchy(hierarchy);
  return { meshes, hierarchy, visuals };
}

test('motion isolation retains reveal ghosts and helpers, then restores context', () => {
  const { meshes, hierarchy, visuals } = fixture();
  assert.equal(hierarchy.parts.size, 4);
  const state = { systemPartIds: ['starter'], peeledPartIds: [], hideHardware: false };
  visuals.setExplorerState({ ...state, motionPartIds: ['starter', 'case'] });
  assert.deepEqual(meshes.map(m => m.visible), [true, true, false, false, true]);
  assert.ok(meshes[1].material.opacity < 1);
  visuals.setExplorerState(state);
  assert.ok(meshes.every(m => m.visible));
  assert.ok(meshes[2].material.opacity < 1);
});

test('motion overlay intersects manual hide, isolate, teardown and hardware filters', () => {
  const { meshes, hierarchy, visuals } = fixture();
  hierarchy.parts.get('bolt').role = 'hardware';
  visuals.setVisibilityState({ hidden: new Set(['case']), isolated: new Set(['case','context','bolt']), translucent: new Set() });
  const state = { systemPartIds: null, peeledPartIds: ['context'], hideHardware: true };
  visuals.setExplorerState({ ...state, motionPartIds: ['starter','case','context','bolt'] });
  assert.deepEqual(meshes.map(m => m.visible), [false,false,false,false,true]);
  visuals.setExplorerState({ ...state, peeledPartIds: [], hideHardware: false });
  assert.deepEqual(meshes.map(m => m.visible), [false,false,true,true,true]);
});

test('operating focus resolves contract IDs and falls back to animated ancestors', () => {
  const { meshes, hierarchy } = fixture();
  const group = new THREE.Group();
  group.name = 'rotor';
  group.add(meshes[0]);
  const clip = new THREE.AnimationClip('operating-cycle', 1, [
    new THREE.VectorKeyframeTrack('rotor.position', [0, 1], [0, 0, 0, 1, 0, 0]),
  ]);
  assert.deepEqual(operatingParts(hierarchy, clip), ['starter']);
  assert.deepEqual(operatingParts(hierarchy, clip, ['case']), ['case']);
  assert.deepEqual(resolveMotionParts(hierarchy, ['case', 'case', 'missing']), ['case']);
});
