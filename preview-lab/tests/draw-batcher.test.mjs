import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { BATCH_SOURCE_LAYER, DrawBatcher } from '../src/scene/draw-batcher.ts';

function box(color, settings = {}) {
  return new THREE.Mesh(
    new THREE.BoxGeometry(1, 1, 1),
    new THREE.MeshStandardMaterial({ color, metalness: 0.5, roughness: 0.5, ...settings })
  );
}

function setUp(...meshes) {
  const scene = new THREE.Scene();
  const root = new THREE.Group();
  root.add(...meshes);
  scene.add(root);
  const batcher = new DrawBatcher(scene, root);
  const frame = () => {
    scene.updateMatrixWorld();
    batcher.sync();
  };
  const batches = () => scene.children.filter((child) => child.isBatchedMesh);
  return { scene, root, batcher, frame, batches };
}

const drawnAlone = (mesh) => mesh.layers.isEnabled(0);

/** Runs the batch material's shader patch on three.js's real standard shader. */
function compile(batch) {
  const { vertexShader, fragmentShader } = THREE.ShaderLib.standard;
  const shader = { vertexShader, fragmentShader, uniforms: {} };
  batch.material.onBeforeCompile(shader);
  return shader;
}

test('meshes that differ only in colour and finish share a batch that keeps each one', () => {
  const red = box(0xff0000);
  const green = box(0x00ff00, { metalness: 0.25, roughness: 0.75 });
  const { batcher, frame, batches } = setUp(red, green);
  frame();
  assert.equal(batcher.batchCount, 1);
  assert.equal(batcher.meshCount, 2);
  const [batch] = batches();
  assert.deepEqual(batch.material.color.toArray(), [1, 1, 1]);
  assert.deepEqual(batch.getColorAt(0, new THREE.Color()).toArray(), [1, 0, 0]);
  assert.deepEqual(batch.getColorAt(1, new THREE.Color()).toArray(), [0, 1, 0]);
  assert.equal(drawnAlone(red), false);
  assert.equal(red.layers.isEnabled(BATCH_SOURCE_LAYER), true);
  assert.equal(batch.getVisibleAt(0), true);
  const finish = compile(batch).uniforms.batchFinish.value.image.data;
  assert.deepEqual([...finish.slice(0, 2), ...finish.slice(4, 6)], [0.5, 0.5, 0.25, 0.75]);
});

test("the shader patch still finds every piece of three.js's shader it replaces", () => {
  const { frame, batches } = setUp(box(0xff0000), box(0x00ff00));
  frame();
  const { vertexShader, fragmentShader } = compile(batches()[0]);
  assert.match(vertexShader, /uniform sampler2D batchFinish;/);
  assert.match(vertexShader, /vFinish = texelFetch/);
  assert.match(fragmentShader, /float metalnessFactor = vFinish\.x;/);
  assert.match(fragmentShader, /float roughnessFactor = vFinish\.y;/);
  assert.doesNotMatch(fragmentShader, /#include <(metalness|roughness)map_fragment>/);
});

test('any other appearance difference keeps meshes apart, and unsupported ones are left alone', () => {
  const clear = box(0xffffff, { transparent: true, opacity: 0.5 });
  const textured = box(0xffffff, { map: new THREE.Texture() });
  const mirrored = box(0xffffff);
  mirrored.scale.x = -1;
  const plain = [box(0x111111), box(0x222222)];
  const glow = [box(0x333333, { emissive: 0x222222 }), box(0x444444, { emissive: 0x222222 })];
  const flat = [box(0x555555, { flatShading: true }), box(0x666666, { flatShading: true })];
  const { batcher, frame } = setUp(clear, textured, mirrored, ...plain, ...glow, ...flat);
  frame();
  assert.equal(batcher.batchCount, 3);
  assert.equal(batcher.meshCount, 6);
  for (const mesh of [clear, textured, mirrored]) assert.equal(drawnAlone(mesh), true);
});

test('the batch follows hiding, a replaced material and movement', () => {
  const a = box(0xff0000);
  const b = box(0x00ff00);
  const { root, frame, batches } = setUp(a, b);
  frame();
  const [batch] = batches();

  a.visible = false;
  frame();
  assert.equal(batch.getVisibleAt(0), false);
  a.visible = true;
  root.visible = false;
  frame();
  assert.equal(batch.getVisibleAt(0), false);
  assert.equal(batch.getVisibleAt(1), false);
  root.visible = true;

  const loaded = b.material;
  b.material = loaded.clone(); // as selection, see-through and section cut do
  frame();
  assert.equal(drawnAlone(b), true);
  assert.equal(batch.getVisibleAt(1), false);
  b.material = loaded;
  frame();
  assert.equal(drawnAlone(b), false);
  assert.equal(batch.getVisibleAt(1), true);

  b.position.set(3, 0, 0);
  frame();
  assert.equal(batch.getMatrixAt(1, new THREE.Matrix4()).elements[12], 3);
});

test('a batched mesh can still be tapped, and dispose puts everything back', () => {
  const a = box(0xff0000);
  const b = box(0x00ff00);
  b.position.x = 5;
  const { scene, root, batcher, frame, batches } = setUp(a, b);
  frame();
  const raycaster = new THREE.Raycaster(new THREE.Vector3(5, 0, 5), new THREE.Vector3(0, 0, -1));
  raycaster.layers.enable(BATCH_SOURCE_LAYER);
  assert.equal(raycaster.intersectObject(root, true)[0]?.object, b);

  batcher.dispose();
  assert.equal(batches().length, 0);
  assert.equal(drawnAlone(a), true);
  assert.equal(drawnAlone(b), true);
  assert.equal(scene.children.length, 1);
});

test('batches and their instances keep the loaded material order, so tied surfaces look the same', () => {
  const black = box(0x111111, { roughness: 0.85 });
  const grey = box(0x888888);
  const flat = [box(0x333333, { flatShading: true }), box(0x444444, { flatShading: true })];
  // In the scene the later materials come first.
  const { frame, batches } = setUp(flat[1], flat[0], grey, black);
  frame();
  const [first, second] = batches();
  assert.equal(first.material.flatShading, false);
  assert.ok(first.material.id < second.material.id);
  const list = [
    { index: 0, z: 1 },
    { index: 1, z: 2 },
  ];
  first.customSort(list);
  // Instance 1 was loaded with the earlier material, so it is drawn first although it is farther.
  assert.deepEqual(list.map((item) => item.index), [1, 0]);
});
