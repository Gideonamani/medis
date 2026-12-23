import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { SceneManager } from '../src/scene/scene-manager.ts';

// Exercise setModel's measurement order with real Three.js buffers, without a WebGL context.
function measure(batch) {
  const manager = Object.assign(Object.create(SceneManager.prototype), {
    scene: new THREE.Scene(), modelBounds: new THREE.Box3(), modelCenter: new THREE.Vector3(),
    perspCamera: new THREE.PerspectiveCamera(), orthoCamera: new THREE.OrthographicCamera(),
    controls: {}, flags: { batch }, clips: new Map(),
    clearModel() {}, createFloorGrid() {}, frameScale: () => 1, setCameraPose() {}, requestRender() {},
  });
  const root = new THREE.Group();
  const shared = new THREE.PlaneGeometry(1, 1, 40, 40);
  for (let i = 0; i < 2; i++) root.add(new THREE.Mesh(shared, new THREE.MeshStandardMaterial()));
  const glass = new THREE.MeshStandardMaterial({ transparent: true, opacity: 0.5 });
  root.add(new THREE.Mesh(shared, glass));
  manager.setModel(root, [], { transferBytes: 0, decodedBytes: 0, loadTimeMs: 0 });
  return { manager, shared };
}

function bytes(geometry) {
  return [geometry.index, ...Object.values(geometry.attributes)]
    .reduce((total, attr) => total + attr.array.byteLength, 0);
}

test('Stats include allocated batch buffers without inflating source counts', t => {
  const original = globalThis.document;
  globalThis.document = { documentElement: { dataset: {} } };
  t.after(() => { globalThis.document = original; });
  const plain = measure(false);
  const { manager, shared } = measure(true);
  const batches = manager.scene.children.filter(child => child.isBatchedMesh);
  assert.equal(batches.length, 1);
  const mb = n => Number((n / 1048576).toFixed(2));
  assert.equal(plain.manager.cachedEstimatedGpuMb, mb(bytes(shared)));
  assert.equal(manager.cachedEstimatedGpuMb, mb(bytes(shared) + bytes(batches[0].geometry)));
  assert.equal(manager.cachedMeshCount, 3);
  assert.equal(manager.cachedGeometryCount, 1);
  assert.equal(manager.cachedTriangleCount, plain.manager.cachedTriangleCount);
  manager.batcher.dispose();
});
