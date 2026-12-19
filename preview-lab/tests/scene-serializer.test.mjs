import test from 'node:test';
import assert from 'node:assert/strict';
import {
  buildShareableUrl,
  deserializeSceneStateFromParams,
  serializeSceneStateToParams,
} from '../src/state/scene-serializer.ts';

test('round-trips complete medis.scene-state/v1 through URL parameters', () => {
  const original = {
    schema: 'medis.scene-state/v1',
    v: 1,
    model: 'c172p-o320-d2j-installation',
    rev: 'rev-2026.12.06-issue51',
    camera: {
      pos: [1.234567, 0.54321, -2.11111],
      target: [0.1, 0.2, 0.3],
      projection: 'orthographic',
    },
    selected: 'Crankshaft__crankshaft_forging_75008',
    selectionLevel: 'subassembly',
    hidden: ['Cowling__upper_cowl', 'Baffles__rh_rear_baffle'],
    translucent: ['Crankcase__Crankcase_Left_Half_72081'],
    isolated: ['Crankshaft__crankshaft_forging_75008'],
    vizMode: 'xray',
    section: { axis: 'x', position: 0.25, inverted: true },
    animation: { clip: 'exploded', time: 12.5, playing: false, reversed: true },
  };

  const params = serializeSceneStateToParams(original);
  const restored = deserializeSceneStateFromParams(original.model, params);

  assert.ok(restored);
  assert.equal(restored.schema, 'medis.scene-state/v1');
  assert.equal(restored.rev, original.rev);
  assert.equal(restored.camera.projection, 'orthographic');
  assert.deepEqual(restored.camera.pos, [1.2346, 0.54321, -2.1111]);
  assert.deepEqual(restored.camera.target, [0.1, 0.2, 0.3]);
  assert.equal(restored.selected, original.selected);
  assert.equal(restored.selectionLevel, 'subassembly');
  assert.deepEqual(restored.hidden, original.hidden);
  assert.deepEqual(restored.translucent, original.translucent);
  assert.deepEqual(restored.isolated, original.isolated);
  assert.equal(restored.vizMode, 'xray');
  assert.deepEqual(restored.section, { axis: 'x', position: 0.25, inverted: true });
  assert.deepEqual(restored.animation, { clip: 'exploded', time: 12.5, playing: false, reversed: true });

  const shareUrl = buildShareableUrl(original, 'https://gideonamani.github.io/medis/');
  assert.ok(shareUrl.startsWith('https://gideonamani.github.io/medis/#/viewer/c172p-o320-d2j-installation?v=1'));
});

test('ignores malformed or unsupported version parameters gracefully', () => {
  const unsupported = deserializeSceneStateFromParams('m1', new URLSearchParams('v=99'));
  assert.equal(unsupported, null);

  const partial = deserializeSceneStateFromParams('m1', new URLSearchParams('v=1&cam=bad&viz=unknown&sec=q:NaN:0'));
  assert.ok(partial);
  assert.equal(partial.camera, undefined);
  assert.equal(partial.vizMode, undefined);
  assert.equal(partial.section, undefined);
});

test('supports viz=lines and maps legacy viz=wireframe URLs to lines', () => {
  const lines = deserializeSceneStateFromParams('m1', new URLSearchParams('v=1&viz=lines'));
  assert.equal(lines?.vizMode, 'lines');

  const legacy = deserializeSceneStateFromParams('m1', new URLSearchParams('v=1&viz=wireframe'));
  assert.equal(legacy?.vizMode, 'lines');

  const params = serializeSceneStateToParams({
    schema: 'medis.scene-state/v1',
    v: 1,
    model: 'm1',
    vizMode: 'lines',
  });
  assert.equal(params.get('viz'), 'lines');
});

test('large visibility sets fit a short link and restore regardless of catalogue insertion order', async () => {
  const { resolveVisibilityMasks } = await import('../src/state/scene-serializer.ts');
  const ids = Array.from({ length: 1033 }, (_, i) => 'Long_Engineering_Subassembly__part_' + i);
  const hidden = ids.slice(0, 200);
  const state = { schema: 'medis.scene-state/v1', v: 1, model: 'c172p-o320-d2j-installation', rev: 'rev-test', hidden };
  const url = buildShareableUrl(state, 'https://gideonamani.github.io/medis/', ids);
  assert.ok(url.length < 500, String(url.length));
  const params = new URLSearchParams(new URL(url).hash.split('?')[1]);
  const pending = deserializeSceneStateFromParams(state.model, params);
  const result = resolveVisibilityMasks(pending, [...ids].reverse(), state.rev);
  assert.deepEqual([...result.hidden].sort(), [...hidden].sort());
  assert.equal(resolveVisibilityMasks(pending, ids, 'other-rev').visibilityWarning, true);
  assert.equal(resolveVisibilityMasks(pending, [...ids.slice(1), 'other'], state.rev).visibilityWarning, true);
  params.set('hid', params.get('hid').slice(0, -3));
  assert.equal(resolveVisibilityMasks(deserializeSceneStateFromParams(state.model, params), ids, state.rev).visibilityWarning, true);
});

test('camera up, orthographic zoom and aspect round-trip without losing near-pole direction', () => {
  const camera = { pos: [0.000000021, -3, 0.000000073], target: [0, 0, 0], up: [0, 1, 0], zoom: 2.75, aspect: 0.65, projection: 'orthographic' };
  const state = { schema: 'medis.scene-state/v1', v: 1, model: 'm', camera };
  assert.deepEqual(deserializeSceneStateFromParams('m', serializeSceneStateToParams(state)).camera, camera);
});
