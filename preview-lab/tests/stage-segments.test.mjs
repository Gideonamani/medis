import test from 'node:test';
import assert from 'node:assert/strict';
import { renderPlayerView } from '../src/ui/motion-player.ts';
import { stageWindow, stageSegments, stageFill } from '../src/ui/stage-segments.ts';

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
