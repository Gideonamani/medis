import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { comparisonTargets, resolveComparison } from '../src/ui/system-comparison.ts';
import { VisibilityHistory } from '../src/history/visibility-history.ts';

const { models } = JSON.parse(readFileSync(new URL('../registry/models.json', import.meta.url)));
const cessna = 'c172p-o320-d2j-installation';
const piper = 'pa30-io320-b1a-left';
const carb = 'lycoming-o320-d2j';
const injected = 'lycoming-io320-b1a';
const hierarchy = { parts: new Map([
  ['servo', { id: 'servo', primarySystem: 'fuel_metering' }],
  ['line', { id: 'line', secondarySystems: ['fuel_metering'] }],
  ['hub', { id: 'hub', primarySystem: 'propeller' }],
]) };

test('switching architectures keeps the system and resolves destination IDs only', () => {
  for (const [source, target, other] of [[cessna, piper, injected], [piper, cessna, carb],
    [carb, injected, piper], [injected, carb, cessna]]) {
    const choices = comparisonTargets(models, source, 'fuel_metering');
    assert.deepEqual(choices.map(item => item.hash.split('?')[0]), [target, other].map(id => '#/viewer/' + id));
    const params = new URLSearchParams(choices[0].hash.split('?')[1]);
    const result = resolveComparison(target, params, hierarchy);
    assert.equal(result.id, 'fuel_metering');
    assert.match(result.note, target === injected || target === piper ? /carburetor.*fuel injection/ : /fuel injection.*carburetor/);
    const history = new VisibilityHistory();
    history.isolate(result.ids);
    assert.deepEqual(history.isolatedIds, new Set(['servo', 'line']));
    history.undo();
    assert.equal(history.isolatedIds, null);
  }
});

test('missing membership yields no IDs and unrelated or mixed routes cannot override shared views', () => {
  const params = new URLSearchParams({ from: carb, compare: 'propeller' });
  assert.deepEqual(resolveComparison(injected, params, hierarchy).ids, ['hub']);
  assert.deepEqual(resolveComparison(injected, params, { parts: new Map() }).ids, []);
  assert.equal(resolveComparison(cessna, params, hierarchy), null);
  params.set('iso', 'hub');
  assert.equal(resolveComparison(injected, params, hierarchy), null);
  assert.deepEqual(comparisonTargets(models, carb, 'unknown'), []);
  assert.deepEqual(comparisonTargets(models, 'bendix-s20-magneto-cutaway', 'propeller'), []);
  assert.deepEqual(comparisonTargets([], carb, 'propeller'), []);
});
