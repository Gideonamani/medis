import test from 'node:test';
import assert from 'node:assert/strict';
import { nextPingState, presentFullscreenAction, presentShortcut, syncPresentDock } from '../src/ui/present.ts';

test('Present takes the full screen, and gives back only what it took', () => {
  assert.equal(presentFullscreenAction(true, false, false), 'enter');
  assert.equal(presentFullscreenAction(true, true, false), 'none');
  assert.equal(presentFullscreenAction(false, true, true), 'exit');
  assert.equal(presentFullscreenAction(false, true, false), 'none');
  assert.equal(presentFullscreenAction(false, false, true), 'none');
});

test('presentation entry, playback and exit respect the current state', () => {
  assert.equal(presentShortcut({ key: 'P' }, false, false), 'present');
  assert.equal(presentShortcut({ key: 'p' }, true, false), 'present');
  assert.equal(presentShortcut({ key: 'Escape' }, true, false), 'present');
  assert.equal(presentShortcut({ key: 'Escape' }, false, true), null);
  assert.equal(presentShortcut({ key: ' ' }, true, true), 'play');
  assert.equal(presentShortcut({ key: ' ' }, false, true), null);
  assert.equal(presentShortcut({ key: ' ' }, true, false), null);
  assert.equal(presentShortcut({ key: ' ', repeat: true }, true, true), 'ignore');
  assert.equal(presentShortcut({ key: 'p', repeat: true }, false, true), 'ignore');
});

test('shortcuts leave editing, native button activation and browser commands alone', () => {
  for (const key of ['p', 'q', 'l', ' ', 'Escape']) {
    for (const flag of ['ctrlKey', 'metaKey', 'altKey', 'defaultPrevented', 'isComposing']) {
      assert.equal(presentShortcut({ key, [flag]: true }, true, true), null);
    }
    for (const tag of ['input', 'textarea', 'select']) {
      const target = { matches: selector => selector.split(', ').includes(tag) };
      assert.equal(presentShortcut({ key, target }, true, true), null);
    }
    assert.equal(presentShortcut({ key, target: { isContentEditable: true } }, true, true), null);
  }
  assert.equal(presentShortcut({ key: ' ', target: { closest: () => ({}) } }, true, true), null);
});

test('projector controls follow clip availability and leave the existing panels intact', () => {
  const play = { dataset: {}, innerHTML: '' };
  const dock = { querySelector: () => play };
  const root = { dataset: {}, querySelector: () => dock };
  syncPresentDock(root, true, false, false);
  assert.equal(root.dataset.present, 'true');
  assert.equal(dock.hidden, false);
  assert.equal(play.hidden, true);
  syncPresentDock(root, true, true, true);
  assert.equal(play.hidden, false);
  assert.match(play.innerHTML, /Pause/);
  assert.equal(play.dataset.playing, 'true');
  syncPresentDock(root, true, true, false);
  assert.match(play.innerHTML, /Play/);
  assert.doesNotMatch(play.innerHTML, /Pause/);
  syncPresentDock(root, false, true, false);
  assert.equal(root.dataset.present, 'false');
  assert.equal(dock.hidden, true);
});

import * as THREE from 'three';
import { SurfacePings } from '../src/scene/surface-pings.ts';
import { qrSvg } from '../src/ui/qr-modal.ts';
import { stageAt } from '../src/ui/motion-player.ts';
import { clipProgress } from '../src/ui/motions.ts';
import { buildShareableUrl, deserializeSceneStateFromParams } from '../src/state/scene-serializer.ts';

test('QR and Ping are present-only and Ping resets on exit', () => {
  for (const [key, action] of [['Q', 'qr'], ['l', 'ping']]) {
    assert.equal(presentShortcut({ key }, false, true), null);
    assert.equal(presentShortcut({ key }, true, false), action);
    assert.equal(presentShortcut({ key, repeat: true }, true, false), 'ignore');
  }
  assert.equal(nextPingState(false, false, 'ping'), false);
  assert.equal(nextPingState(true, false, 'ping'), true);
  assert.equal(nextPingState(true, true, 'ping'), false);
  assert.equal(nextPingState(true, true, 'present'), false);
});

test('QR renders a live share URL with a four-module white quiet zone and no remote resources', () => {
  const url = buildShareableUrl({
    model: 'engine', rev: 'r1', hidden: ['case'], camera: { pos: [1, 2, 3], target: [0, 0, 0] },
    animation: { clip: 'cycle', time: 1, playing: true },
  }, 'https://example.org/view', ['case', 'shaft']);
  assert.match(url, /hid=b\./);
  const svg = qrSvg(url);
  assert.match(svg, /fill="white".*fill="black"/);
  assert.doesNotMatch(svg, /href|<image/);
  const size = Number(svg.match(/viewBox="0 0 (\d+)/)[1]);
  const modules = [...svg.matchAll(/M(\d+) (\d+)/g)].map(m => [+m[1], +m[2]]);
  for (const axis of [0, 1]) {
    const coords = modules.map(pair => pair[axis]);
    assert.equal(Math.min(...coords), 4);
    assert.equal(Math.max(...coords), size - 5);
  }
  assert.notEqual(svg, qrSvg(url.replace('cycle', 'flow')));
  assert.throws(() => qrSvg('a'.repeat(3000)));
});

test('surface rings track moving parts, cap at three hits and release resources', () => {
  const scene = new THREE.Scene();
  const object = new THREE.Object3D();
  const camera = new THREE.OrthographicCamera(-10, 10, 10, -10);
  const hit = { object, point: new THREE.Vector3(1, 0, 0), face: { normal: new THREE.Vector3(0, 0, 1) } };
  const pings = new SurfacePings();
  pings.spawn(scene, hit, 0);
  const ring = scene.children[0];
  let disposed = 0;
  for (const resource of [ring.geometry, ring.material]) resource.addEventListener('dispose', () => disposed++);
  object.position.x = 3;
  object.rotation.y = Math.PI / 2;
  pings.update(500, camera);
  assert.ok(Math.abs(ring.position.z + 1) < 1e-6);
  assert.ok(ring.position.x > 3);
  assert.ok(ring.material.opacity < 1);
  for (let i = 0; i < 3; i++) pings.spawn(scene, hit, 500);
  assert.equal(scene.children.length, 9);
  assert.equal(disposed, 2);
  pings.update(3200, camera);
  assert.equal(scene.children.length, 0);
  pings.spawn(scene, hit, 3300);
  pings.clear();
  assert.equal(scene.children.length, 0);
});

test('sharing a paused induction flow keeps the same cylinder near a stage boundary', () => {
  const stages = [0, 25, 50, 75].map((progress) => ({ progress }));
  const stage = (motion) => stageAt(stages, clipProgress(motion.time, 8, motion.reversed));
  const animation = { clip: 'airflow-induction', time: 1.9959, playing: false, reversed: false };
  const model = 'lycoming-io320-b1a';
  const url = buildShareableUrl({ model, animation }, 'https://example.org/medis/');
  assert.doesNotThrow(() => qrSvg(url));
  const params = new URLSearchParams(new URL(url).hash.split('?')[1]);
  const restored = deserializeSceneStateFromParams(model, params);
  assert.equal(stage(restored.animation), stage(animation));
  assert.deepEqual(restored.animation, animation);
});
