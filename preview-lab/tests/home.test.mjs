import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { HomeCarousel, VIEW_MS } from '../src/ui/home-carousel.ts';
import { HERO_MODEL, motionHash, PICKS, SAMPLE_QUESTION, SYSTEMS } from '../src/ui/home-view.ts';
import { lastSection, setLastSection } from '../src/ui/preferences.ts';
import { deserializeSceneStateFromParams } from '../src/state/scene-serializer.ts';
import { QUIZ_BANKS } from '../src/quiz/quiz-banks.ts';

const { models } = JSON.parse(fs.readFileSync(new URL('../registry/models.json', import.meta.url), 'utf8'));

function carousel(t, still = () => false) {
  t.mock.timers.enable({ apis: ['setTimeout'] });
  const shown = [];
  const it = new HomeCarousel(5, still, (c) => shown.push([c.index, c.moving]));
  it.start();
  return { it, shown, pass: (ms) => t.mock.timers.tick(ms) };
}

test('the hero goes round its views by itself', (t) => {
  const { it, pass } = carousel(t);
  const seen = [];
  for (let i = 0; i < 6; i += 1) {
    seen.push(it.index);
    pass(VIEW_MS);
  }
  assert.deepEqual(seen, [0, 1, 2, 3, 4, 0]);
  it.stop();
});

test('a pressed view stays until a press elsewhere, then gets its full time', (t) => {
  const { it, shown, pass } = carousel(t);
  it.hold(3);
  pass(VIEW_MS * 10);
  assert.equal(it.index, 3);
  assert.deepEqual(shown.at(-1), [3, false]);
  it.release();
  pass(VIEW_MS - 1);
  assert.equal(it.index, 3);
  pass(1);
  assert.equal(it.index, 4);
  it.stop();
});

test('a press elsewhere does not disturb views that are already moving', (t) => {
  const { it, pass } = carousel(t);
  pass(VIEW_MS - 1);
  it.release();
  pass(1);
  assert.equal(it.index, 1);
  it.stop();
});

test('reduced motion keeps the hero still, also when switched on while it moves', (t) => {
  let still = false;
  const { it, shown, pass } = carousel(t, () => still);
  still = true;
  pass(VIEW_MS * 5);
  assert.equal(it.index, 0);
  assert.deepEqual(shown.at(-1), [0, false]);
  it.hold(2);
  assert.equal(it.index, 2);
});

test('leaving the page stops it', (t) => {
  const { it, pass } = carousel(t);
  it.stop();
  pass(VIEW_MS * 5);
  assert.equal(it.index, 0);
});

test('Home names only models and motions that are published', () => {
  for (const id of [HERO_MODEL, ...PICKS]) assert.ok(models.some((m) => m.id === id), id);
  for (const { model, clip } of [...SYSTEMS, { model: HERO_MODEL, clip: 'operating-cycle' }]) {
    assert.ok(models.find((m) => m.id === model)?.animations.some((a) => a.name === clip), `${model}: ${clip}`);
    const state = deserializeSceneStateFromParams(model, new URLSearchParams(motionHash(model, clip).split('?')[1]));
    assert.equal(state.vizMode, 'xray');
    assert.deepEqual([state.animation.clip, state.animation.playing], [clip, true]);
  }
});

test('the sample question has its answer among the two options shown', () => {
  const question = QUIZ_BANKS[0].questions.find((q) => q.id === SAMPLE_QUESTION);
  assert.ok(question && question.answer < 2);
});

test('the app reopens on the tab last used, and on Home the first time', () => {
  const saved = new Map();
  globalThis.window = { localStorage: { getItem: (k) => saved.get(k) ?? null, setItem: (k, v) => saved.set(k, v) } };
  try {
    assert.equal(lastSection(), 'home');
    setLastSection('manuals');
    assert.equal(lastSection(), 'manuals');
    saved.set('medis.last-section', 'no-such-tab');
    assert.equal(lastSection(), 'home');
  } finally {
    delete globalThis.window;
  }
});
