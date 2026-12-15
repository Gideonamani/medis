import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { CoverageProbe, coverageSamples, surfaceAbove } from '../src/scene/coverage.ts';

const REACH = 10;
const OUT = new THREE.Vector3(1, 0, 0); // the camera is far out along +x, looking back at the origin

function box(size, at = [0, 0, 0], material = new THREE.MeshStandardMaterial()) {
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(...size), material);
  mesh.position.set(...at);
  mesh.updateMatrixWorld(true);
  return mesh;
}

/** A small part inside a shell, as an engine sits in its cowling. */
function scene({ shell = {}, withShell = true } = {}) {
  const root = new THREE.Group();
  const part = box([0.2, 0.2, 0.2]);
  root.add(part);
  let cowl = null;
  if (withShell) {
    cowl = box([2, 2, 2], [0, 0, 0], new THREE.MeshStandardMaterial(shell.material ?? {}));
    if (shell.visible === false) cowl.visible = false;
    root.add(cowl);
  }
  root.updateMatrixWorld(true);
  return { root, part, cowl };
}

function probeOf(root, part, clip = null) {
  const samples = coverageSamples(new THREE.Vector3(), [part], 3);
  return new CoverageProbe(new THREE.Raycaster(), root, samples, OUT, REACH, clip, new Set([part]));
}

function answer(probe) {
  for (let i = 0; i < 10; i += 1) {
    const result = probe.step();
    if (result) return result;
  }
  throw new Error('no answer');
}

test('a part inside an opaque shell is covered, and how far out the shell lies is reported', () => {
  const { root, part } = scene();
  const result = answer(probeOf(root, part));
  assert.equal(result.covered, true);
  // The shell's face is 1 out from the centre; the samples on the part's own faces are 0.1 either side.
  assert.ok(result.cover >= 1 - 1e-6 && result.cover <= 1.1 + 1e-6, `shell face is about 1 out, got ${result.cover}`);
});

test('a part with nothing in front of it is not covered', () => {
  const { root, part } = scene({ withShell: false });
  assert.equal(answer(probeOf(root, part)).covered, false);
});

test('X-ray and ghosted surfaces are seen through; solid ones are not', () => {
  const faint = scene({ shell: { material: { transparent: true, opacity: 0.22 } } });
  assert.equal(answer(probeOf(faint.root, faint.part)).covered, false);
  const dense = scene({ shell: { material: { transparent: true, opacity: 0.8 } } });
  assert.equal(answer(probeOf(dense.root, dense.part)).covered, true);
  const mixed = scene({ shell: { material: { transparent: true, opacity: 0.22 } } });
  // A box has six sides, each with its own material slot: five faint, the side facing the camera solid.
  mixed.cowl.material = [new THREE.MeshStandardMaterial(), ...Array.from({ length: 5 }, () => mixed.cowl.material)];
  assert.equal(answer(probeOf(mixed.root, mixed.part)).covered, true, 'one solid layer is enough to hide it');
});

test('a hidden surface does not hide anything', () => {
  const { root, part } = scene({ shell: { visible: false } });
  assert.equal(answer(probeOf(root, part)).covered, false);
});

test('a surface the section cut has removed does not hide anything', () => {
  const { root, part } = scene();
  const kept = new THREE.Plane(new THREE.Vector3(1, 0, 0), 0); // keeps x >= 0: the face at x = 1 stays
  const cut = new THREE.Plane(new THREE.Vector3(1, 0, 0), -2); // keeps x >= 2: the face at x = 1 is gone
  assert.equal(answer(probeOf(root, part, kept)).covered, true);
  assert.equal(answer(probeOf(root, part, cut)).covered, false);
});

test('something behind the part does not hide it; the part itself seen first means it is seen', () => {
  const root = new THREE.Group();
  const part = box([0.2, 0.2, 0.2]);
  const wall = box([0.1, 2, 2], [-1, 0, 0]);
  root.add(part, wall);
  root.updateMatrixWorld(true);
  assert.equal(answer(probeOf(root, part)).covered, false);
});

test('the rays are cast one at a time, and the last one decides a covered part', () => {
  const { root, part } = scene();
  const probe = probeOf(root, part);
  assert.equal(probe.step(), null);
  assert.equal(probe.step(), null);
  assert.equal(probe.step()?.covered, true);
});

test('the first ray that sees the part ends the search', () => {
  const root = new THREE.Group();
  const part = box([0.2, 0.2, 0.2]);
  root.add(part);
  root.updateMatrixWorld(true);
  const probe = probeOf(root, part);
  assert.equal(probe.step()?.covered, false);
});

test('samples start at the centre and lie on the part, wherever it has been moved to', () => {
  const part = box([0.2, 0.2, 0.2], [5, 0, 0]);
  const centre = new THREE.Vector3(5, 0, 0);
  const samples = coverageSamples(centre, [part], 3);
  assert.equal(samples.length, 3);
  assert.equal(samples[0], centre);
  for (const point of samples.slice(1)) {
    assert.ok(Math.abs(point.x - 5) <= 0.1 + 1e-6 && Math.abs(point.y) <= 0.1 + 1e-6, `${point.toArray()} is off the part`);
  }
  part.visible = false;
  assert.equal(coverageSamples(centre, [part], 3).length, 1, 'a hidden part has no surface to sample');
});

test('surfaceAbove reports nothing when the line to the point is clear', () => {
  const { root } = scene({ withShell: false });
  assert.equal(surfaceAbove(new THREE.Raycaster(), root, new THREE.Vector3(0, 5, 0), OUT, REACH, null), null);
});
