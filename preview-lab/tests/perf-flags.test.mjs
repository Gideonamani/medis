import test from 'node:test';
import assert from 'node:assert/strict';
import { parseRenderFlags } from '../src/perf/flags.ts';
import { summarize } from '../src/perf/benchmark.ts';

test('render flags default to current behaviour when absent (issue #29)', () => {
  const f = parseRenderFlags('#/viewer/c172p-o320-d2j-installation');
  assert.equal(f.bench, false);
  assert.equal(f.aa, null);
  assert.equal(f.dpr, null);
  assert.equal(f.env, false);
  assert.equal(f.glass, true);
  assert.equal(f.prec, null);
  assert.deepEqual(f.setKeys, []);
});

test('render flags parse overrides and clamp values', () => {
  const f = parseRenderFlags('#/viewer/x?bench=1&aa=1&dpr=9&env=on&envi=0.8&glass=0&prec=medium&sel=foo');
  assert.equal(f.bench, true);
  assert.equal(f.aa, true);
  assert.equal(f.dpr, 4);
  assert.equal(f.env, true);
  assert.equal(f.envIntensity, 0.8);
  assert.equal(f.glass, false);
  assert.equal(f.prec, 'mediump');
  assert.deepEqual(f.setKeys, ['bench=1', 'aa=1', 'dpr=9', 'env=on', 'envi=0.8', 'glass=0', 'prec=medium']);
  assert.equal(parseRenderFlags('#/viewer/x?aa=0').aa, false);
});

test('summarize gives nearest-rank percentiles', () => {
  const s = summarize(Array.from({ length: 100 }, (_, i) => i + 1));
  assert.equal(s.median, 50);
  assert.equal(s.p90, 90);
  assert.equal(s.p99, 99);
  assert.equal(s.mean, 50.5);
  assert.equal(summarize([]).n, 0);
});

test('q=next preset expands to the quality-first candidate, and explicit flags override it', () => {
  const f = parseRenderFlags('#/viewer/x?q=next&bench=1');
  assert.equal(f.glass, false);
  assert.equal(f.env, true);
  assert.equal(f.aa, false);
  assert.equal(f.dpr, 1.5);
  assert.equal(f.still, true);
  assert.equal(f.tier, 'stable');
  assert.deepEqual(f.setKeys, ['q=next', 'bench=1']);
  const g = parseRenderFlags('#/viewer/x?q=next&aa=1&dpr=1.75');
  assert.equal(g.aa, true);
  assert.equal(g.dpr, 1.75);
  assert.equal(parseRenderFlags('#/viewer/x').still, false);
});
