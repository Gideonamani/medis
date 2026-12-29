import test from 'node:test';
import assert from 'node:assert/strict';
import { advanceStage } from '../src/scene/stage-loop.ts';
import { renderPlayerView } from '../src/ui/motion-player.ts';
import { stageWindow, stageSegments, stageFill, updateSegments } from '../src/ui/stage-segments.ts';

const stages = [0, 15, 75].map(progress => ({ progress, label: 'Oil & "air"', note: '' }));

test('uneven windows seek to normalized starts and end at clip duration', () => {
  assert.deepEqual(stageWindow(stages, 0), [0, .15]);
  assert.deepEqual(stageWindow(stages, 1), [.15, .75]);
  assert.deepEqual(stageWindow(stages, 2), [.75, 1]);
  assert.equal(stageFill(stages, 1, .1), 0);
  assert.equal(stageFill(stages, 1, .45).toFixed(2), '0.50');
  assert.equal(stageFill(stages, 1, .75), 1);
  assert.equal(stageFill(stages, 2, 1), 1);
});

test('each stage has an accessible seek target with escaped text and proportional width', () => {
  const html = stageSegments(stages);
  assert.equal(html.match(/data-stage-index=/g).length, 3);
  assert.match(html, /data-stage-index="1"/);
  assert.match(html, /Oil &amp; &quot;air&quot;/);
  assert.match(html, /flex-basis:60%/);
});

test('missing, single and invalid stage lists fall back to the original scrubber', () => {
  for (const list of [[], stages.slice(0, 1), [{ progress: -1 }, ...stages], [...stages, stages[1]],
    [...stages, { progress: 100 }], [...stages, { progress: NaN }]]) {
    assert.equal(stageSegments(list), '');
  }
});

test('phone sheet and desktop card use segments only for multi-stage motions', () => {
  for (const sheet of [true, false]) {
    const element = {
      dataset: {}, classList: { toggle() {} },
      querySelector: () => null, querySelectorAll: () => [],
    };
    const state = {
      mode: 'detail', sheet, key: 'flow', name: 'Flow', description: 'Oil',
      position: 0, colors: [], total: 1, playing: false, progress: .5, stages,
    };
    renderPlayerView(element, state);
    assert.match(element.innerHTML, /data-stage-index="2"/);
    assert.match(element.innerHTML, /data-id="step"/);
    assert.match(element.innerHTML, /data-id="continuous"/);
    assert.doesNotMatch(element.innerHTML, /data-scrub/);
    for (const fallback of [[], stages.slice(0, 1)]) {
      renderPlayerView(element, { ...state, stages: fallback });
      assert.match(element.innerHTML, /data-scrub/);
      assert.doesNotMatch(element.innerHTML, /motion-step-toggle/);
      assert.doesNotMatch(element.innerHTML, /data-stage-index/);
    }
  }
});

test('decimal Step windows wrap at the boundary without sampling the next stage', () => {
  const steps = [8, 32, 56, 80].map(progress => ({ progress }));
  for (const index of steps.keys()) {
    const [start, end] = stageWindow(steps, index).map(fraction => fraction * 8);
    for (const window of [[start, end], [8 - start, 8 - end]]) {
      const [from, to] = window;
      const delta = (to - from) / 10;
      assert.equal(advanceStage(from + 9 * delta, delta, window), from);
      const before = advanceStage(from + 9 * delta, delta * .999999, window);
      assert.ok(Math.abs(before - to) < 1e-6 && before !== to);
      const after = advanceStage(from + 9 * delta, delta * 1.000001, window);
      assert.ok(Math.abs(after - from - delta * .000001) < 1e-12);
    }
  }
});

test('a turn carried over the start of the loop leaves this round\u2019s stages undone', () => {
  const fires = [21, 46, 71, 96].map(progress => ({ progress, label: '', note: '' }));
  const children = fires.map(() => ({
    done: false, current: '', style: { setProperty() {} },
    setAttribute(_, value) { this.current = value; },
    classList: { toggle(_, on) { this.owner.done = on; } },
  }));
  children.forEach(child => { child.classList.owner = child; });
  const track = { dataset: {}, children };
  updateSegments(track, fires, 3, .97);
  assert.deepEqual(children.map(c => c.done), [true, true, true, false]);
  updateSegments(track, fires, 3, .1);
  assert.deepEqual(children.map(c => c.done), [false, false, false, false]);
  assert.equal(children[3].current, 'step');
});
