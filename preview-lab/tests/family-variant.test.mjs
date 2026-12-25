import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { applyFamilyVariant, mergeFamilyParts, variantOf } from '../src/assets/family-variant.ts';

/** A library as GLTFLoader leaves it: flat named parts and per-engine clips that target them by name. */
function library() {
  const scene = new THREE.Group();
  for (const name of ['crankshaft', 'piston_1', 'piston_1@lycoming-o320-e2d', 'fuel pump@lycoming-o320-e2d']) {
    const part = new THREE.Object3D();
    part.name = THREE.PropertyBinding.sanitizeNodeName(name);
    scene.add(part);
  }
  const spin = (target) => new THREE.QuaternionKeyframeTrack(`${target}.quaternion`, [0, 1], [0, 0, 0, 1, 0, 0, 0, 1]);
  const animations = [
    new THREE.AnimationClip('operating-cycle@lycoming-o320-d2j', 8, [spin('crankshaft'), spin('piston_1')]),
    new THREE.AnimationClip('operating-cycle@lycoming-o320-e2d', 8,
      [spin('crankshaft'), spin('piston_1@lycoming-o320-e2d'), spin('fuel_pump@lycoming-o320-e2d')]),
  ];
  return { scene, animations };
}

const manifest = {
  schema: 'medis.family-library/v1',
  library: { nodes: 4, shared_by_all: 1, variants: ['lycoming-o320-d2j', 'lycoming-o320-e2d'] },
  variants: {
    'lycoming-o320-d2j': {
      parts: 2, rename: {}, clips: { 'operating-cycle': 'operating-cycle@lycoming-o320-d2j' },
      hide: ['fuel pump@lycoming-o320-e2d', 'piston_1@lycoming-o320-e2d'],
    },
    'lycoming-o320-e2d': {
      parts: 3, clips: { 'operating-cycle': 'operating-cycle@lycoming-o320-e2d' }, hide: ['piston_1'],
      rename: { 'piston_1@lycoming-o320-e2d': 'piston_1', 'fuel pump@lycoming-o320-e2d': 'fuel pump' },
    },
  },
};

const names = (scene) => scene.children.map((c) => c.name).sort();

test('the first engine of a library keeps its own parts and names, and drops the others', () => {
  const gltf = library();
  assert.equal(applyFamilyVariant(gltf, variantOf(manifest, 'lycoming-o320-d2j')), 2);
  assert.deepEqual(names(gltf.scene), ['crankshaft', 'piston_1']);
  assert.deepEqual(gltf.animations.map((a) => a.name), ['operating-cycle']);
  assert.deepEqual(gltf.animations[0].tracks.map((t) => t.name), ['crankshaft.quaternion', 'piston_1.quaternion']);
});

test('another engine gets its own parts back under their own names, and its clips follow them', () => {
  const gltf = library();
  const e2dPiston = gltf.scene.children[2];
  assert.equal(applyFamilyVariant(gltf, variantOf(manifest, 'lycoming-o320-e2d')), 1);
  assert.deepEqual(names(gltf.scene), ['crankshaft', 'fuel_pump', 'piston_1']);
  assert.equal(gltf.scene.getObjectByName('piston_1'), e2dPiston, 'the E2D piston, not the D2J one');
  assert.deepEqual(gltf.animations.map((a) => a.name), ['operating-cycle']);
  assert.deepEqual(gltf.animations[0].tracks.map((t) => t.name),
    ['crankshaft.quaternion', 'piston_1.quaternion', 'fuel_pump.quaternion']);
  const mixer = new THREE.AnimationMixer(gltf.scene);
  mixer.clipAction(gltf.animations[0]).play();
  mixer.update(0.5); // every track finds its part
});

test('a manifest that is not a family library, or lacks the engine, is refused', () => {
  assert.throws(() => variantOf({ schema: 'other' }, 'lycoming-o320-d2j'), /not a medis.family-library/);
  assert.throws(() => variantOf(manifest, 'lycoming-o320-h2ad'), /no engine "lycoming-o320-h2ad"/);
});

test('a recipe with a missing or null name map, a bad hide list or no part count is refused before loading', () => {
  const recipe = manifest.variants['lycoming-o320-e2d'];
  const broken = [
    { rename: null }, { clips: null }, { rename: [] }, { clips: { 'operating-cycle': 3 } },
    { hide: null }, { hide: [1] }, { parts: undefined }, { parts: -1 },
  ];
  for (const change of broken) {
    const bad = { ...manifest, variants: { 'lycoming-o320-e2d': { ...recipe, ...change } } };
    assert.throws(() => variantOf(bad, 'lycoming-o320-e2d'), /recipe for "lycoming-o320-e2d" is malformed/,
      JSON.stringify(change));
  }
  assert.throws(() => variantOf({ ...manifest, variants: { 'lycoming-o320-e2d': null } }, 'lycoming-o320-e2d'),
    /no engine/);
  assert.throws(() => variantOf({ ...manifest, variants: null }, 'lycoming-o320-e2d'), /not a medis.family-library/);
  assert.throws(() => variantOf(manifest, 'toString'), /no engine "toString"/, 'inherited keys are not engines');
  // A valid recipe still loads.
  assert.deepEqual(variantOf(manifest, 'lycoming-o320-e2d'), recipe);
});

/** A split library as GLTFLoader leaves its two files: the base's shared parts, and an engine's own parts and clips,
 * with an empty stand-in for the base part its clip turns. */
function split() {
  const part = (name, standIn = false) => {
    const obj = new THREE.Object3D();
    obj.name = THREE.PropertyBinding.sanitizeNodeName(name);
    if (standIn) obj.userData = { familyBasePart: true };
    return obj;
  };
  const base = { scene: new THREE.Group(), animations: [] };
  base.scene.add(part('crankshaft'), part('cam'));
  const own = { scene: new THREE.Group(), animations: [] };
  own.scene.add(part('piston 1'), part('fuel pump'), part('crankshaft', true));
  const spin = (target) => new THREE.QuaternionKeyframeTrack(`${target}.quaternion`, [0, 1], [0, 0, 0, 1, 0, 0, 0, 1]);
  own.animations = [new THREE.AnimationClip('operating-cycle', 8, [spin('crankshaft'), spin('piston_1')])];
  return { base, own };
}

test('an engine of a split library is its base parts and its own, with its own clips moving both', () => {
  const { base, own } = split();
  assert.equal(mergeFamilyParts(base, own), 2);
  assert.deepEqual(names(base.scene), ['cam', 'crankshaft', 'fuel_pump', 'piston_1']);
  assert.deepEqual(base.animations.map((clip) => clip.name), ['operating-cycle']);
  // The clip's tracks find the base part by name, through the stand-in's name.
  const mixer = new THREE.AnimationMixer(base.scene);
  const action = mixer.clipAction(base.animations[0]);
  action.play();
  mixer.update(0.5);
  assert.equal(action.isRunning(), true);
  const bindings = mixer._bindings.map((b) => b.binding.node?.name).sort();
  assert.deepEqual(bindings, ['crankshaft', 'piston_1']);
});

test('a split library whose clip moves a part the base lacks, or that repeats a base part, is refused', () => {
  const lacking = split();
  lacking.own.scene.add(Object.assign(new THREE.Object3D(), { name: 'gear', userData: { familyBasePart: true } }));
  assert.throws(() => mergeFamilyParts(lacking.base, lacking.own), /gear/);
  const twice = split();
  twice.own.scene.add(Object.assign(new THREE.Object3D(), { name: 'cam' }));
  assert.throws(() => mergeFamilyParts(twice.base, twice.own), /cam/);
});
