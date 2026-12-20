import assert from 'node:assert/strict';
import test from 'node:test';
import { kindLine } from '../src/ui/model-text.ts';

const entry = (name, category, designation) => ({ name, category, designation });

test('a sectioned accessory reads as a cutaway and a whole one as an accessory', () => {
  assert.equal(kindLine(entry('Bendix S-20 Magneto Cutaway', 'Accessory Component', 'Bendix S4LN-21 · P/N 10-51360-37')),
    'Cutaway · S4LN-21');
  assert.equal(kindLine(entry('Bendix S-20 Magneto', 'Accessory Component', 'Bendix S4LN-21 · P/N 10-51360-37')),
    'Accessory · S4LN-21');
  assert.equal(kindLine(entry('Electro MZ-6222 Starter', 'Accessory Component', 'Electro MZ-6222 · 12 V direct drive')),
    'Accessory · Electro MZ-6222');
});

test('engines and powerplants keep their kinds', () => {
  assert.equal(kindLine(entry('Lycoming O-320-D2J Engine', 'Piston Engine', 'O-320-D2J · 160 HP Wide-Deck Carbureted')),
    'Engine · 160 HP Wide-Deck Carbureted');
});
