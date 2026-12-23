import test from 'node:test';
import assert from 'node:assert/strict';
import { figureCoverage, partNumberCount, searchParts, singleFigures } from '../src/ipc/ipc-search.ts';
import { BIG_DOWNLOAD_BYTES, needsDownloadConsent } from '../src/ui/preferences.ts';

const item = (partNumber, nomenclature) => ({ partNumber, nomenclature });
const figures = [
  { figureId: 'fig8', items: [item('LW-12416', 'CYLINDER ASSEMBLY, Nitrided'), item('72057', 'SEAT, Intake valve')] },
  { figureId: 'fig9', items: [item('72057', 'SEAT, Intake valve')] },
  { figureId: 'all', viewType: 'combined', items: [item('LW-12416', 'CYLINDER ASSEMBLY, Nitrided')] },
];

test('combined views are not counted twice', () => {
  assert.equal(singleFigures(figures).length, 2);
  assert.equal(partNumberCount(figures), 2);
  assert.equal(searchParts(figures, 'cylinder').length, 1);
});

test('parts are found by words in any order and by number without dashes', () => {
  assert.equal(searchParts(figures, 'valve seat').length, 2);
  assert.equal(searchParts(figures, 'lw12416')[0].item.partNumber, 'LW-12416');
  assert.equal(searchParts(figures, 'LW-12416')[0].figure.figureId, 'fig8');
  assert.equal(searchParts(figures, 'turbocharger').length, 0);
  assert.equal(searchParts(figures, '   ').length, 0);
});

test('only a large download on mobile data asks first', () => {
  const big = BIG_DOWNLOAD_BYTES + 1;
  assert.equal(needsDownloadConsent(big, true, true), true);
  assert.equal(needsDownloadConsent(big, false, true), false);
  assert.equal(needsDownloadConsent(big, true, false), false);
  assert.equal(needsDownloadConsent(BIG_DOWNLOAD_BYTES, true, true), false);
});

test('a figure says whether all, some or none of its rows are modeled', () => {
  const of = (...flags) => figureCoverage({ items: flags.map((modeled) => ({ modeled })) });
  assert.deepEqual(of(true, true), { state: 'full', modeled: 2, total: 2 });
  assert.deepEqual(of(true, false), { state: 'partial', modeled: 1, total: 2 });
  assert.deepEqual(of(false, false), { state: 'none', modeled: 0, total: 2 });
});
