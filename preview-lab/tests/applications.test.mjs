import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { applicationGroups } from '../src/ui/applications.ts';

const read = (file) => JSON.parse(fs.readFileSync(new URL(`../registry/${file}`, import.meta.url), 'utf8'));
const data = read('applications.json');
const listed = new Set(read('models.json').models.map((m) => m.id));
const ARCHERS = ['pa28-181-o360-a4m-installation', 'pa28-181-archer3-o360-a4m-installation'];
const titles = (id, ids = listed) => applicationGroups(data, id, ids).groups.map((g) => g.title);

test('every name and model in applications.json resolves', () => {
  const engines = new Set(data.engines.map((e) => e.name));
  assert.equal(engines.size, data.engines.length);
  for (const engine of data.engines) if (engine.model) assert.ok(listed.has(engine.model), engine.model);
  for (const craft of data.aircraft) {
    assert.ok(craft.source, `${craft.name} needs a source`);
    for (const name of [craft.engine, ...(craft.otherEngines ?? [])]) assert.ok(engines.has(name), `${craft.name}: ${name}`);
    if (craft.model) assert.equal(listed.has(craft.model), !craft.planned, `${craft.model}: drop "planned" once the Lab lists it`);
  }
});

test('an unlisted installation is never a link', () => {
  const without = new Set([...listed].filter((id) => !ARCHERS.includes(id)));
  const { groups } = applicationGroups(data, 'lycoming-o360-a4m', without);
  assert.deepEqual(groups.map((g) => g.title), ['Also used on']);
  assert.ok(groups[0].items.every((item) => !item.model));
  assert.ok(groups[0].items.some((item) => item.note.includes('Archer III')));
});

test('listing both Archers links them to the engine and to each other', () => {
  const both = new Set([...listed, ...ARCHERS]);
  const engine = applicationGroups(data, 'lycoming-o360-a4m', both).groups;
  assert.deepEqual(engine[0].items.map((i) => i.model), ARCHERS);
  const three = applicationGroups(data, ARCHERS[1], both).groups;
  assert.deepEqual(three.map((g) => g.title), ['Engine', 'Other engines for this aircraft', 'Same engine, other aircraft']);
  assert.equal(three[0].items[0].model, 'lycoming-o360-a4m');
  assert.deepEqual(three[2].items.map((i) => i.model), [ARCHERS[0]]);
});

test('no evidence, no section', () => {
  assert.deepEqual(titles('c172p-o320-d2j-installation'), ['Engine']);
  assert.deepEqual(titles('lycoming-o320-d2g'), []);
  assert.deepEqual(applicationGroups(data, 'lycoming-o320-d2g', listed).sources, []);
});
