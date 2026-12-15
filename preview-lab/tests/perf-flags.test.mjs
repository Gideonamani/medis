import test from 'node:test';
import assert from 'node:assert/strict';
import { parseRenderFlags } from '../src/perf/flags.ts';
import { summarize } from '../src/perf/benchmark.ts';

test('defaults: desktop keeps MSAA path plus reflections; touch gets q=next; q=legacy restores pre-#29 (issue #29)', () => {
  const d = parseRenderFlags('#/viewer/c172p-o320-d2j-installation', false);
  assert.equal(d.preset, 'desktop');
  assert.equal(d.bench, false);
  assert.equal(d.aa, null);
  assert.equal(d.dpr, null);
  assert.equal(d.env, true);
  assert.equal(d.glass, true);
  assert.equal(d.still, false);
  assert.equal(d.damp, 50);
  assert.equal(d.shaderlog, false);
  assert.deepEqual(d.setKeys, []);

  const t = parseRenderFlags('#/viewer/c172p-o320-d2j-installation', true);
  assert.equal(t.preset, 'next');
  assert.equal(t.aa, false);
  assert.equal(t.dpr, 1.5);
  assert.equal(t.env, true);
  assert.equal(t.glass, false);
  assert.equal(t.still, true);
  assert.equal(t.tier, 'stable');
  assert.equal(t.damp, 50);

  const l = parseRenderFlags('#/viewer/x?q=legacy', true);
  assert.equal(l.preset, 'legacy');
  assert.equal(l.aa, null);
  assert.equal(l.dpr, null);
  assert.equal(l.env, false);
  assert.equal(l.glass, true);
  assert.equal(l.still, false);
  assert.equal(l.tier, null);
  assert.equal(l.damp, null);
});

test('render flags parse overrides and clamp values', () => {
  const f = parseRenderFlags('#/viewer/x?q=legacy&bench=1&aa=1&dpr=9&env=on&envi=0.8&glass=0&prec=medium&sel=foo');
  assert.equal(f.bench, true);
  assert.equal(f.aa, true);
  assert.equal(f.dpr, 4);
  assert.equal(f.env, true);
  assert.equal(f.envIntensity, 0.8);
  assert.equal(f.glass, false);
  assert.equal(f.prec, 'mediump');
  assert.deepEqual(f.setKeys, ['q=legacy', 'bench=1', 'aa=1', 'dpr=9', 'env=on', 'envi=0.8', 'glass=0', 'prec=medium']);
  assert.equal(parseRenderFlags('#/viewer/x?aa=0').aa, false);
  assert.equal(parseRenderFlags('#/viewer/x?shaderlog=1').shaderlog, true);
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
  assert.equal(parseRenderFlags('#/viewer/x', false).still, false);
  assert.equal(parseRenderFlags('#/viewer/x?q=next&damp=0').damp, null);
});

test('draw-call batching is off unless asked for (issue #29)', () => {
  assert.equal(parseRenderFlags('#/viewer/x', true).batch, false);
  assert.equal(parseRenderFlags('#/viewer/x', false).batch, false);
  const on = parseRenderFlags('#/viewer/x?batch=1&bench=1', true);
  assert.equal(on.batch, true);
  assert.deepEqual(on.setKeys, ['bench=1', 'batch=1']);
});
