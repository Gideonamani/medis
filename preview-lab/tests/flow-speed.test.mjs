import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { renderPlayerView } from '../src/ui/motion-player.ts';
import { SceneManager } from '../src/scene/scene-manager.ts';

test('slow motion preserves pause, scrub position and direction and resets on selection', () => {
  const clip = new THREE.AnimationClip('flow', 10, []);
  const mixer = new THREE.AnimationMixer(new THREE.Group());
  const scene = Object.assign(Object.create(SceneManager.prototype), {
    mixer, clips: new Map([['flow', clip]]), options: {}, isPlayingAnimation: false,
    setMotionHelpers() {}, requestRender() {},
  });
  scene.selectClip('flow');
  scene.seekAnimation(2);
  scene.cyclePlaybackSpeed();
  mixer.update(1);
  assert.equal(scene.activeAction.time, 2);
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
  assert.equal(scene.activeAction.time, 9.5);
});

test('the flow card and phone sheet update speed without rebuilding the scrubber', () => {
  for (const sheet of [false, true]) {
    const button = { setAttribute(name, value) { this[name] = value; } };
    let builds = 0;
    const player = {
      dataset: {}, classList: { toggle() {} },
      set innerHTML(html) { this.markup = html; builds++; },
      querySelector(selector) { return selector.includes('motion-speed') ? button : null; },
      querySelectorAll() { return []; },
    };
    const state = { mode: 'detail', sheet, key: 'flow', name: 'Starting', stages: [],
      description: '', colors: [], position: 1, total: 1, playing: false, progress: 0 };
    renderPlayerView(player, { ...state, speed: 1 });
    assert.match(player.markup, /data-act="motion-speed"/);
    renderPlayerView(player, { ...state, speed: 0.25 });
    assert.equal(builds, 1);
    assert.equal(button.textContent, '0.25×');
    assert.match(button['aria-label'], /0\.25×/);
    renderPlayerView(player, state);
    assert.doesNotMatch(player.markup, /motion-speed/);
  }
});
