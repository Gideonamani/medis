import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { SceneManager } from '../src/scene/scene-manager.ts';
import { renderPlayerView } from '../src/ui/motion-player.ts';

function sceneWithClip() {
  const clip = new THREE.AnimationClip('flow', 10, []);
  const mixer = new THREE.AnimationMixer(new THREE.Group());
  const scene = Object.assign(Object.create(SceneManager.prototype), {
    mixer, clips: new Map([['flow', clip]]), options: {}, isPlayingAnimation: false,
    flowTimeUniform: { value: 0 }, setMotionHelpers() {}, requestRender() {},
  });
  return { scene, mixer };
}

test('slow motion keeps the position, a pause and the direction, and a chosen motion starts at full speed', () => {
  const { scene, mixer } = sceneWithClip();
  scene.selectClip('flow');
  scene.seekAnimation(2);
  scene.cyclePlaybackSpeed();
  mixer.update(1);
  assert.equal(scene.activeAction.time, 2, 'changing speed does not start a paused motion');
  scene.setAnimationPlaying(true);
  for (const speed of [0.5, 0.25, 1]) {
    assert.equal(scene.playbackSpeed, speed);
    const before = scene.activeAction.time;
    mixer.update(1);
    assert.equal(scene.activeAction.time, before + speed);
    scene.cyclePlaybackSpeed();
  }
  scene.selectClip('flow', true);
  assert.equal(scene.playbackSpeed, 1);
  scene.cyclePlaybackSpeed();
  mixer.update(1);
  assert.equal(scene.activeAction.time, 9.5, 'reassembly slows down backwards');
});

/** Stands in for the player: each element the view writes to, by its selector. */
function player() {
  const found = new Map();
  const element = () => {
    const classes = new Set();
    return {
      textContent: '', attributes: {}, style: {}, children: [], classes,
      setAttribute(name, value) { this.attributes[name] = value; },
      matches: () => false,
      querySelector(selector) { return (this[selector] ??= element()); },
      classList: { toggle: (name, on) => (on ? classes.add(name) : classes.delete(name)) },
    };
  };
  return {
    dataset: {}, classList: { toggle() {} }, builds: 0,
    set innerHTML(html) { this.markup = html; this.builds++; },
    querySelector(selector) {
      const key = selector.match(/data-act="([\w-]+)"|\[([\w-]+)\]/)?.slice(1).find(Boolean);
      if (!key || !this.markup.includes(key)) return null;
      if (!found.has(key)) found.set(key, element());
      return found.get(key);
    },
    querySelectorAll: () => [],
  };
}

const state = {
  mode: 'detail', sheet: true, key: 'operating', name: 'Operating', stages: [], description: '', colors: [],
  position: 1, total: 3, playing: false, progress: 0, stepIndex: null, speed: 1,
};

test('every motion has the speed button, which fills when slowed without redrawing the player', () => {
  for (const sheet of [true, false]) {
    const view = player();
    renderPlayerView(view, { ...state, sheet });
    const speed = view.querySelector('[data-act="motion-speed"]');
    assert.equal(speed.textContent, '1×');
    assert.equal(speed.classes.has('is-slow'), false);
    renderPlayerView(view, { ...state, sheet, speed: 0.25 });
    assert.equal(speed.textContent, '0.25×');
    assert.match(speed.attributes['aria-label'], /0\.25×/);
    assert.ok(speed.classes.has('is-slow'));
    assert.equal(view.builds, 1);
  }
});

test('the one-row player says the speed first, and only when slowed', () => {
  const view = player();
  renderPlayerView(view, { ...state, mode: 'row' });
  assert.equal(view.querySelector('[data-player-sub]').textContent, '1 of 3');
  renderPlayerView(view, { ...state, mode: 'row', speed: 0.5 });
  assert.equal(view.querySelector('[data-player-sub]').textContent, '0.5× · 1 of 3');
});

test('the isolate button reads Isolate, then Unisolate', () => {
  const view = player();
  for (const [isolated, label] of [[false, 'Isolate'], [true, 'Unisolate'], [false, 'Isolate']]) {
    renderPlayerView(view, { ...state, isolated });
    const button = view.querySelector('[data-act="motion-isolate"]');
    assert.equal(button.querySelector('span').textContent, label);
    assert.equal(button.attributes['aria-label'], label);
    assert.equal(button.attributes['aria-pressed'], String(isolated));
  }
});
