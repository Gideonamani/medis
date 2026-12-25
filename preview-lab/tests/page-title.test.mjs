import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { readFigures } from '../scripts/ipc-figures.mjs';
import { figurePageTitle, pageTitle } from '../src/ui/page-title.ts';

const { models } = JSON.parse(fs.readFileSync(new URL('../registry/models.json', import.meta.url), 'utf8'));

test('a tab names its page first and the site last; Home is the site', () => {
  assert.equal(pageTitle(), 'MEDIS Preview Lab');
  assert.equal(pageTitle('Quick Fire', 'Arcade'), 'Quick Fire · Arcade · MEDIS');
});

test('a catalogue figure is named with its engine and number, and no two share a name', () => {
  const engine = models.find(({ id }) => id === 'lycoming-o320-d2j');
  assert.equal(figurePageTitle(engine, 'Figure 8 — Cylinder Assembly'), 'Cylinder Assembly · O-320-D2J Figure 8 · MEDIS');
  assert.equal(figurePageTitle(engine, 'Power Section — Crankcase, Crankshaft & Camshaft'), 'Power Section · O-320-D2J parts catalogue · MEDIS');
  const titles = readFigures().map((f) => figurePageTitle(models.find(({ id }) => id === f.engineId), f.title));
  assert.equal(new Set(titles).size, titles.length);
});

test('every page main.ts draws sets its name', () => {
  const main = fs.readFileSync(new URL('../src/main.ts', import.meta.url), 'utf8');
  const drawn = main.slice(main.indexOf('function renderRoute')).match(/new (ViewerShell|ArcadePlay|QuizPlay)\(|\brender(?!Route)\w+\(/g);
  // Pipeline and About share one call.
  assert.equal(main.match(/\bsetPageTitle\(/g).length, drawn.length - 1);
});
