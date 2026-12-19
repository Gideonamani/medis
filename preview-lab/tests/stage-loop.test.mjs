import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { advanceStage } from '../src/scene/stage-loop.ts';
import { motionStage } from '../src/ui/stage-focus.ts';
import { stageWindow, stageSegments } from '../src/ui/stage-segments.ts';
import { resolveMotionParts } from '../src/selection/motion-parts.ts';

test('non-zero lead-ins retain their exact first stage and final boundary', () => {
  const stages = [8, 32, 56, 80].map(progress => ({ progress, label: 'Stage' }));
  assert.match(stageSegments(stages), /data-stage-index="0"/);
  assert.deepEqual(stageWindow(stages, 0), [.08, .32]);
  assert.deepEqual(stageWindow(stages, 3), [.8, 1]);
});

test('stage wrapping retains overshoot at both speeds and in both directions', () => {
  assert.equal(advanceStage(3.75, .25, [2, 4]), 2);
  assert.equal(advanceStage(2.25, -.25, [4, 2]), 4);
  assert.equal(advanceStage(3.75, 4.5, [2, 4]), 2.25);
  assert.equal(advanceStage(2.25, -4.5, [4, 2]), 3.75);
  assert.equal(advanceStage(3, 1, [3, 3]), 3);
});

test('sampled poses stay inside the stage and continuous playback resumes at that pose', () => {
  const target = new THREE.Object3D();
  const mixer = new THREE.AnimationMixer(target);
  const clip = new THREE.AnimationClip('flow', 8, [
    new THREE.NumberKeyframeTrack('.position[x]', [0, 8], [0, 8]),
  ]);
  const action = mixer.clipAction(clip).play();
  for (const speed of [1, .5, .25, -1, -.25]) {
    const window = speed > 0 ? [6, 8] : [2, 0];
    action.timeScale = speed;
    action.time = window[0];
    for (let frame = 0; frame < 200; frame++) {
      action.time = advanceStage(action.time, .0625 * action.timeScale, window);
      mixer.update(0);
      assert.equal(target.position.x, action.time);
      assert.ok(speed > 0 ? action.time >= 6 && action.time < 8 : action.time > 0 && action.time <= 2);
    }
    const t = action.time;
    mixer.update(.0625);
    assert.equal(action.time, t + .0625 * speed);
  }
});

test('C172P starting reference resolves only participating pinion and ring meshes', () => {
  const ids = ['MZ_6222_sliding_pinion_study', 'StarterRing__72566_149_tooth_visual_ring', 'MZ_6222_motor_can'];
  const stage = motionStage('c172p-o320-d2j-installation', 'starting-system',
    { progress: 56, label: 'Pinion torque' }, ids);
  const hierarchy = { parts: new Map(ids.map(id => [id, {}])) };
  assert.deepEqual(resolveMotionParts(hierarchy, stage.focusParts), ids.slice(0, 2));
});

test('legacy stages leave the camera alone and explicit annotations take precedence', () => {
  const stage = { progress: 10, label: 'Starter supply' };
  const ids = ['MZ_6222_terminal_post'];
  assert.equal(motionStage('other', 'starting-system', stage, ids).focusParts, undefined);
  assert.equal(motionStage('lycoming-o320-d2j', 'other', stage, ids).focusParts, undefined);
  const annotated = motionStage('lycoming-o320-d2j', 'starting-system',
    { ...stage, focusParts: ['shaft'], cameraDir: [1, 0, 0] }, ids);
  assert.deepEqual(annotated.focusParts, ['shaft']);
  assert.deepEqual(annotated.cameraDir, [1, 0, 0]);
  assert.equal(motionStage('other', 'other', { ...stage, cameraDir: [0, 0, 0] }, []).cameraDir, undefined);
});
