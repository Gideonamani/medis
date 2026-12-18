import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ISO_BASIS, markerMarkup, viewBasis } from '../src/ui/orientation-marker.ts';
import { orientationMarker, setOrientationMarker, showTriad } from '../src/ui/preferences.ts';

function withStorage(initial, run) {
  const prev = globalThis.window;
  const local = { ...initial };
  globalThis.window = {
    localStorage: {
      getItem: (k) => (k in local ? local[k] : null),
      setItem: (k, v) => { local[k] = String(v); },
      removeItem: (k) => { delete local[k]; },
    },
  };
  try {
    run(local);
  } finally {
    globalThis.window = prev;
  }
}

test('the marker is axis dots unless chosen otherwise, and an old off setting still means off', () => {
  withStorage({}, () => {
    assert.equal(orientationMarker(), 'axes');
    assert.equal(showTriad(), true);
  });
  withStorage({ 'medis.show-triad': '0' }, () => {
    assert.equal(orientationMarker(), 'off');
    assert.equal(showTriad(), false);
  });
  withStorage({ 'medis.show-triad': '0' }, (local) => {
    setOrientationMarker('aircraft');
    assert.equal(orientationMarker(), 'aircraft');
    assert.equal(local['medis.orientation-marker'], 'aircraft');
  });
  withStorage({ 'medis.orientation-marker': 'nonsense' }, () => assert.equal(orientationMarker(), 'axes'));
});

test('a camera looking along the model sees forward down the view and up above it', () => {
  // Looking at the origin from the side the model's left is on, along -Z: right is +X.
  const basis = viewBasis([0, 0, 10], [0, 0, 0]);
  assert.deepEqual(basis.forward.map(Math.round), [0, 0, -1]);
  assert.deepEqual(basis.up.map(Math.round), [0, 1, 0]);
  assert.equal(Math.round(basis.right[0]), 1);
});

test('the axes show a lettered dot for each, and the nearest are drawn last', () => {
  const html = markerMarkup('axes', ISO_BASIS);
  for (const letter of ['U', 'L', 'F']) assert.match(html, new RegExp(`>${letter}</text>`));
  assert.equal((html.match(/<line /g) ?? []).length, 6);
  // Looking straight along forward, F points at the viewer: its dot lies over the centre.
  const along = markerMarkup('axes', viewBasis([-10, 0, 0], [0, 0, 0]));
  assert.match(along, /cx="24\.0" cy="24\.0"[^>]*fill="#ff7f50"/);
});

test('the aircraft is five surfaces, a body and a nose, whichever way it is seen', () => {
  for (const basis of [ISO_BASIS, viewBasis([0, 10, 0.01], [0, 0, 0]), viewBasis([10, 0, 0], [0, 0, 0])]) {
    const html = markerMarkup('aircraft', basis);
    assert.equal((html.match(/<polygon /g) ?? []).length, 5);
    assert.equal((html.match(/<line /g) ?? []).length, 1);
    assert.equal(html.includes('NaN'), false);
  }
});
