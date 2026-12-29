import test from 'node:test';
import assert from 'node:assert/strict';
import {
  DEFAULT_FLOW_STYLE,
  DIMMED_STAGE_EMPHASIS,
  FLOW_PATTERN_CODE,
  flowStyleKey,
  parseFlowStyle,
  parseStageIndices,
  stageEmphasisTarget,
} from '../src/scene/flow-helpers.ts';

test('parseFlowStyle falls back cleanly for legacy GLBs without flow_style extras', () => {
  assert.deepEqual(parseFlowStyle(undefined), DEFAULT_FLOW_STYLE);
  assert.deepEqual(parseFlowStyle(null), DEFAULT_FLOW_STYLE);
  assert.deepEqual(parseFlowStyle('gas'), DEFAULT_FLOW_STYLE);
  assert.deepEqual(parseFlowStyle({ pattern: 'unknown', speed: NaN }), DEFAULT_FLOW_STYLE);
});

test('parseFlowStyle parses valid patterns and clamps out-of-range shader parameters', () => {
  assert.deepEqual(
    parseFlowStyle({ speed: 1.5, density: 6.5, pattern: 'plenum', fresnel: 0.78 }),
    { speed: 1.5, density: 6.5, pattern: 'plenum', fresnel: 0.78 },
  );
  assert.deepEqual(
    parseFlowStyle({ speed: 99, density: -2, pattern: 'electric', fresnel: 3.5 }),
    { speed: 4.0, density: 0.5, pattern: 'electric', fresnel: 1.0 },
  );
  assert.equal(FLOW_PATTERN_CODE.gas, 0);
  assert.equal(FLOW_PATTERN_CODE.liquid, 1);
  assert.equal(FLOW_PATTERN_CODE.electric, 2);
  assert.equal(FLOW_PATTERN_CODE.helix, 3);
  assert.equal(FLOW_PATTERN_CODE.plenum, 4);
});

test('parseStageIndices normalizes, deduplicates, and sorts valid stage lists', () => {
  assert.equal(parseStageIndices(undefined), null);
  assert.equal(parseStageIndices([]), null);
  assert.equal(parseStageIndices([-1, 1.5, '0']), null);
  assert.deepEqual(parseStageIndices([3, 1, 3, 0]), [0, 1, 3]);
});

test('stageEmphasisTarget keeps legacy untagged clips at 1.0 and spotlights active stages', () => {
  // Legacy clip without any stage tags: never dim
  assert.equal(stageEmphasisTarget(null, 2, false), 1.0);
  assert.equal(stageEmphasisTarget([0], 2, false), 1.0);
  // Clip with stage tags, no active stage selected: full intensity
  assert.equal(stageEmphasisTarget([0], null, true), 1.0);
  // Active stage matches -> 1.0; inactive stage -> dimmed context
  assert.equal(stageEmphasisTarget([1, 2], 1, true), 1.0);
  assert.equal(stageEmphasisTarget([1, 2], 4, true), DIMMED_STAGE_EMPHASIS);
  // Untagged helper inside a tagged clip stays full intensity
  assert.equal(stageEmphasisTarget(null, 4, true), 1.0);
});

test('flowStyleKey distinguishes distinct styles and stage assignments for material caching', () => {
  const s1 = parseFlowStyle({ speed: 1.35, density: 5.5, pattern: 'gas', fresnel: 0.55 });
  const s2 = parseFlowStyle({ speed: 0.62, density: 3.5, pattern: 'gas', fresnel: 0.58 });
  assert.notEqual(flowStyleKey(s1, [0]), flowStyleKey(s2, [1]));
  assert.notEqual(flowStyleKey(s1, [0]), flowStyleKey(s1, [1]));
  assert.equal(flowStyleKey(s1, null), flowStyleKey(s1, null));
});
