import test from 'node:test';
import assert from 'node:assert/strict';
import { recordRound, EMPTY_STATS } from '../src/arcade/arcade-game.ts';
import { loadStats, QUICK_SECONDS, quickSeconds, saveStats, setQuickSeconds } from '../src/arcade/arcade-store.ts';
import {
  factOf, moreAbout, pickClues, QUICK_CLUES, QUICK_NAMES, QUICK_PARTS, QUICK_ROUND, quickPartOf, QuickRound,
} from '../src/arcade/quick-fire.ts';

const ids = new Set(QUICK_PARTS.map(({ id }) => id));

test('every clue is about a part on the engine, and every part has a name', () => {
  for (const { part, also } of QUICK_CLUES) for (const id of [part, ...also]) assert.ok(ids.has(id), id);
  assert.deepEqual([...ids].filter((id) => !QUICK_NAMES[id]), []);
});

test('every clue but a plain name has a source, and an FAA one its page and words', () => {
  for (const { kind, text, source } of QUICK_CLUES) {
    if (kind === 'Name') continue;
    assert.ok(source?.doc, text);
    if (/^(FAA|Lycoming)/.test(source.doc)) assert.ok(/^\d+-\d+$/.test(source.page) && source.quote.length > 20, text);
  }
});

test('no clue gives its own answer away', () => {
  for (const { part, kind, text } of QUICK_CLUES) {
    if (kind === 'Name') continue;
    assert.ok(!text.toLowerCase().includes(QUICK_NAMES[part].toLowerCase()), `${QUICK_NAMES[part]}: ${text}`);
  }
});

test('no two parts share a clue', () => {
  const texts = QUICK_CLUES.map(({ text }) => text);
  assert.equal(new Set(texts).size, texts.length);
});

test('a round has ten different parts, at most two plain names, and a mix of kinds', () => {
  for (let i = 0; i < 300; i += 1) {
    const clues = pickClues();
    assert.equal(clues.length, QUICK_ROUND);
    assert.equal(new Set(clues.map(({ part }) => part)).size, QUICK_ROUND);
    assert.ok(clues.filter(({ kind }) => kind === 'Name').length <= 2);
    assert.ok(new Set(clues.map(({ kind }) => kind)).size >= 4);
  }
});

test('one tap answers; a wrong one and a clock that runs out are both missed', () => {
  const cam = QUICK_CLUES.find(({ also }) => also.includes('cam-gear'));
  const [a, b] = QUICK_CLUES.filter(({ also }) => !also.length);
  const round = new QuickRound([cam, a, b]);
  assert.ok(round.answer('cam-gear'), 'a part that also fits counts');
  assert.ok(!round.answer(b.part === a.part ? 'sump' : b.part));
  assert.ok(!round.answer(null));
  assert.ok(round.done);
  assert.equal(round.score, 1);
  assert.deepEqual(round.missed, [a, b]);
  assert.ok(!round.answer(a.part), 'a finished round takes no more answers');
  assert.equal(round.score, 1);
});

test('a right answer teaches something other than the clue just read, where there is more', () => {
  const head = QUICK_CLUES.filter(({ part }) => part === 'head');
  assert.ok(!moreAbout(head[0]).includes(head[0].text));
  assert.equal(moreAbout(head.find(({ kind }) => kind === 'Name')), factOf('head'));
  for (const clue of QUICK_CLUES) assert.ok(moreAbout(clue), clue.text);
});

test('names read as three.js writes them, and hardware is left out', () => {
  assert.equal(quickPartOf('Cylinder_1_·_cast_head')?.id, 'head');
  assert.equal(quickPartOf('Cylinder_3_·_cover_screw')?.id, 'rocker-cover');
  assert.equal(quickPartOf('Hw_housing-breather_shield__72059_breather_shield_1'), undefined);
});

test('the time for a clue is remembered, and a bad saved one is ignored', (t) => {
  const kept = new Map();
  globalThis.localStorage = { getItem: (key) => kept.get(key) ?? null, setItem: (key, value) => kept.set(key, value) };
  t.after(() => delete globalThis.localStorage);
  assert.equal(quickSeconds(), 15);
  for (const seconds of QUICK_SECONDS) {
    setQuickSeconds(seconds);
    assert.equal(quickSeconds(), seconds);
  }
  for (const key of kept.keys()) kept.set(key, 'soon');
  assert.equal(quickSeconds(), 15);
  saveStats(recordRound(EMPTY_STATS, 'quick', 7, '2026-12-24'));
  assert.equal(loadStats().best.quick, 7);
});
