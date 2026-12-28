import test from 'node:test';
import assert from 'node:assert/strict';
import { Vector3 } from 'three';
import { anchorCandidates, layoutLabels, pickAnchor, placesInMesh, visibleArcs } from '../src/features/feature-layout.ts';
import { featureLabel, featureListRows, targetHasFeatures } from '../src/features/feature-panel.ts';
import { deserializeSceneStateFromParams, serializeSceneStateToParams } from '../src/state/scene-serializer.ts';
import { selectAllState, selectionLevelLabels } from '../src/ui/viewer-helpers.ts';
import { readFeatureSheets, validateFeatures, validateFeatureSheet } from '../scripts/validate-features.mjs';

const [{ sheet, name }] = readFeatureSheets();
const models = new Set(sheet.appliesTo.map((a) => a.model));

test('the published feature sheets are valid', () => {
  assert.deepEqual(validateFeatures().errors, []);
});

test('only a single part with a recorded sheet is offered its features', () => {
  // The catalogue answers null for a part with no sheet: the cowl in the Cessna installation showed the button.
  const sheetFor = (partId) => (partId === 'crankshaft' ? { id: 'sheet' } : null);
  assert.equal(targetHasFeatures(['crankshaft'], sheetFor), true);
  assert.equal(targetHasFeatures(['upper_cowl'], sheetFor), false, 'a part with no sheet gets no button');
  assert.equal(targetHasFeatures(['upper_cowl'], () => undefined), false);
  assert.equal(targetHasFeatures(['crankshaft', 'upper_cowl'], sheetFor), false, 'features belong to one part');
  assert.equal(targetHasFeatures([], sheetFor), false);
});

test('the validator catches a wrong count, a missing model and a place with no anchor', () => {
  const broken = structuredClone(sheet);
  broken.appliesTo[0].model = 'no-such-model';
  broken.features[0].count = 9;
  broken.features[1].places[0] = {};
  const errors = validateFeatureSheet(broken, name, models).join('\n');
  assert.match(errors, /no model "no-such-model"/);
  assert.match(errors, /count 9 but 3 places/);
  assert.match(errors, /needs a ring or points/);
});

const ring = { center: [0, 0, 0], axis: [1, 0, 0], radius: 2 };

test('a ring is labelled on the side that faces the camera', () => {
  const [anchor] = anchorCandidates([{ ring }], new Vector3(5, 0, 100));
  assert.ok(anchor.point.distanceTo(new Vector3(0, 0, 2)) < 1e-9);
  assert.ok(anchor.facing > 0.99);
});

test('a flat ring seen from behind is turned away', () => {
  const [anchor] = anchorCandidates([{ ring: { ...ring, normal: [1, 0, 0] } }], new Vector3(-100, 10, 0));
  assert.ok(anchor.facing < 0);
});

test('only the half of a shaft ring that can be seen is drawn', () => {
  const arcs = visibleArcs(ring, new Vector3(0, 0, 100));
  assert.equal(arcs.length, 1);
  assert.ok(arcs[0].every((p) => p.z > 0));
  assert.equal(visibleArcs({ ...ring, normal: [1, 0, 0] }, new Vector3(-100, 0, 0)).length, 0);
});

test('the label points at a spot that faces the camera, and keeps it while it stays nearly as good', () => {
  const places = [{ points: [{ at: [0, 0, 1], normal: [0, 0, 1] }, { at: [0, 0, -1], normal: [0, 0, -1] }] }];
  const above = new Vector3(0, 1, 50);
  assert.equal(pickAnchor(anchorCandidates(places, above), above).key, '0:0');
  const below = new Vector3(0, 1, -50);
  assert.equal(pickAnchor(anchorCandidates(places, below), below, '0:0').key, '0:1');
  const twins = [{ points: [{ at: [-1, 0, 0], normal: [0, 0, 1] }, { at: [1, 0, 0], normal: [0, 0, 1] }] }];
  const nearRight = new Vector3(1, 0, 50);
  assert.equal(pickAnchor(anchorCandidates(twins, nearRight), nearRight, '0:0').key, '0:0');
  assert.equal(pickAnchor([], above), null);
  const taken = (c) => (c.key === '0:1' ? 1 : 0);
  assert.equal(pickAnchor(anchorCandidates(twins, nearRight), nearRight, undefined, taken).key, '0:0');
});

const area = { left: 8, right: 392, top: 8, bottom: 592 };
const chip = (id, x, y) => ({ id, x, y, width: 110, height: 30 });
const overlaps = (placed) =>
  placed.some((a, i) =>
    placed.some(
      (b, j) => i < j && a.side === b.side && a.top < b.top + b.height - 0.01 && b.top < a.top + a.height - 0.01
    )
  );

test('labels go to the side their anchor is on, without overlapping or leaving the stage', () => {
  const placed = layoutLabels(
    [chip('a', 150, 100), chip('b', 160, 104), chip('c', 260, 590), chip('d', 270, 592)],
    area,
    { minX: 130, maxX: 280 }
  );
  assert.deepEqual(
    placed.map((p) => [p.id, p.side]),
    [['a', 'left'], ['b', 'left'], ['c', 'right'], ['d', 'right']]
  );
  assert.equal(overlaps(placed), false);
  for (const p of placed) {
    assert.ok(p.left >= area.left && p.left + p.width <= area.right, `${p.id} left ${p.left}`);
    assert.ok(p.top >= area.top && p.top + p.height <= area.bottom + 0.01, `${p.id} top ${p.top}`);
  }
});

test('a crowded side hands labels to the other one', () => {
  const short = { ...area, bottom: 120 };
  const placed = layoutLabels(
    [chip('a', 20, 20), chip('b', 30, 30), chip('c', 40, 40), chip('d', 190, 50)],
    short,
    { minX: 10, maxX: 390 }
  );
  assert.equal(placed.filter((p) => p.side === 'left').length, 3);
  const crowded = layoutLabels(
    [chip('a', 20, 20), chip('b', 30, 30), chip('c', 40, 40), chip('d', 190, 50), chip('e', 195, 60)],
    short,
    { minX: 10, maxX: 390 }
  );
  assert.equal(crowded.filter((p) => p.side === 'left').length, 3);
  assert.equal(crowded.filter((p) => p.side === 'right').length, 2);
});

test('labels keep off a side that has no space beside the part', () => {
  const placed = layoutLabels([chip('a', 300, 100), chip('b', 340, 140)], area, { minX: 250, maxX: 390 });
  assert.deepEqual(placed.map((p) => p.side), ['left', 'left']);
});

test('a label stays on its side until its anchor is well past the middle', () => {
  const span = { minX: 100, maxX: 300 };
  const previous = new Map([['a', 'left']]);
  assert.equal(layoutLabels([chip('a', 215, 100)], area, span, previous)[0].side, 'left');
  assert.equal(layoutLabels([chip('a', 260, 100)], area, span, previous)[0].side, 'right');
});

test('the feature level has its own names and share link', () => {
  assert.equal(selectionLevelLabels('feature').toolbarLabel, 'Features');
  const all = selectAllState({ listedIds: ['a', 'b'], isHidden: (id) => id === 'b', filtered: false, matchedGroups: 2, level: 'feature' });
  assert.equal(all.label, 'All features (1 hidden)');
  assert.equal(all.indeterminate, true);
  const params = serializeSceneStateToParams({ schema: 'medis.scene-state/v1', v: 1, model: 'm', selectionLevel: 'feature' });
  assert.equal(deserializeSceneStateFromParams('m', params).selectionLevel, 'feature');
});

test('the feature list groups by kind, opens one feature in full and says its text is unchecked', () => {
  const [journals, pins] = sheet.features;
  assert.equal(featureLabel(journals), 'Main journals ×3');
  const rows = featureListRows([journals, pins], new Set([journals.id]), journals.id);
  assert.match(rows[0], /v-feature-kind">Bearing surface</);
  const [open, off] = rows.filter((row) => row.includes('data-act="feature-pick"'));
  assert.match(open, /aria-expanded="true"/);
  assert.match(open, /not yet checked against a publication/);
  assert.match(off, /is-hidden/);
  assert.doesNotMatch(off, /v-feature-text/);
  const kinds = featureListRows(sheet.features, new Set(), null).filter((row) => row.includes('v-feature-kind'));
  assert.equal(kinds.length, new Set(sheet.features.map((f) => f.kind)).size);
});

import { featureIdsFor, featuresViewMatches } from '../src/features/feature-panel.ts';

test('the labels can be set to all, the default few, or none', () => {
  const features = [
    { id: 'a', defaultVisible: true },
    { id: 'b', defaultVisible: false },
    { id: 'c', defaultVisible: true },
  ];
  assert.deepEqual([...featureIdsFor(features, 'all')], ['a', 'b', 'c']);
  assert.deepEqual([...featureIdsFor(features, 'default')], ['a', 'c']);
  assert.deepEqual([...featureIdsFor(features, 'none')], []);
  assert.equal(featuresViewMatches(features, new Set(['a', 'c']), 'default'), true);
  assert.equal(featuresViewMatches(features, new Set(['a']), 'default'), false);
  assert.equal(featuresViewMatches(features, new Set(), 'none'), true);
  assert.equal(featuresViewMatches(features, new Set(['a', 'b', 'c']), 'all'), true);
});

test('a feature place has exactly one anchor and a finite numeric ring radius', () => {
  const point = { at: [0, 0, 0], normal: [0, 1, 0] };
  const errorsFor = (place) => {
    const copy = structuredClone(sheet);
    copy.features[0].places[0] = place;
    return validateFeatureSheet(copy, name, models);
  };
  assert.deepEqual(errorsFor({ ring }), []);
  assert.deepEqual(errorsFor({ points: [point] }), []);
  for (const radius of ['2', true, Infinity, 0, -1]) {
    assert.match(errorsFor({ ring: { ...ring, radius } }).join(), /ring.radius/);
  }
  assert.match(errorsFor({ ring, points: [point] }).join(), /ring or points/);
});

test('a null point reports its location and validation continues', () => {
  const copy = structuredClone(sheet);
  copy.features[0].places[0] = { points: [null, { at: [1, 2, 3], normal: [0, 0, 0] }] };
  const errors = validateFeatureSheet(copy, name, models).join();
  assert.match(errors, /places\[0\]\.points\[0\]/);
  assert.match(errors, /places\[0\]\.points\[1\].*normal/);
});

test('a feature measured from the front follows the end of the part', () => {
  const places = [{ ring }, { points: [{ at: [-0.02, 1, 2], normal: [1, 0, 0] }] }];
  assert.deepEqual(placesInMesh({ places }, 0.07), places);
  const [turned, spot] = placesInMesh({ places, measuredFrom: 'front' }, 0.07);
  assert.deepEqual(turned.ring, { ...ring, center: [0.07 + ring.center[0], ring.center[1], ring.center[2]] });
  assert.deepEqual(spot.points[0], { at: [0.07 - 0.02, 1, 2], normal: [1, 0, 0] });
  const copy = structuredClone(sheet);
  copy.features[0].measuredFrom = 'back';
  assert.match(validateFeatureSheet(copy, name, models).join(), /measuredFrom/);
});
