import { missingParts, snapParts } from '../src/arcade/missing-parts.ts';
import { findActivity, nodeSorter, TEARDOWN_ACTIVITIES } from '../src/arcade/teardown-order.ts';
import { QUICK_PARTS, quickPartOf } from '../src/arcade/quick-fire.ts';
import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { PropertyBinding } from 'three';
import {
  ARCADE_HIDDEN,
  ARCADE_MODEL_ID,
  ARCADE_PARTS,
  INTERNALS_MODEL_ID,
  INTERNAL_ARCADE_PARTS,
} from '../src/arcade/arcade-parts.ts';

const registry = JSON.parse(readFileSync(new URL('../registry/models.json', import.meta.url), 'utf8'));
const entry = registry.models.find((model) => model.id === ARCADE_MODEL_ID);

test('the Arcade model is published', () => {
  assert.ok(entry, `${ARCADE_MODEL_ID} is not in registry/models.json`);
});

const file = new URL(`../public/assets/models/${entry?.asset.file}`, import.meta.url);
// Where the models have just been fetched (CI), a missing file is a failure, never a skip.
const required = process.env.MEDIS_REQUIRE_MODELS === '1';

test(
  'the published Arcade model has been downloaded',
  { skip: !required && 'only required where the models are fetched (MEDIS_REQUIRE_MODELS=1)' },
  () => {
    assert.ok(existsSync(file), `${entry?.asset.file} is missing: the asset fetch did not bring it`);
  }
);

/** The node tree of a .glb, from its JSON chunk. */
function readGltf(url) {
  const bytes = gunzipSync(readFileSync(url));
  return JSON.parse(bytes.subarray(20, 20 + bytes.readUInt32LE(12)).toString('utf8'));
}

test(
  'every Arcade question still finds its part in the published model',
  { skip: !required && !existsSync(file) && 'model not downloaded: npm run fetch:assets' },
  () => {
    const gltf = readGltf(file);
    const found = new Set();
    // As the game does it: covers come off, then each mesh takes the nearest name that matches.
    const visit = (index, above) => {
      const node = gltf.nodes[index];
      const name = PropertyBinding.sanitizeNodeName(node.name ?? '');
      if (ARCADE_HIDDEN.test(name)) return;
      const names = [name, ...above];
      if (node.mesh !== undefined) {
        for (const candidate of names) {
          const match = ARCADE_PARTS.find((part) => part.match.test(candidate));
          if (match) {
            found.add(match.id);
            break;
          }
        }
      }
      for (const child of node.children ?? []) visit(child, names);
    };
    for (const root of gltf.scenes[gltf.scene ?? 0].nodes) visit(root, []);
    for (const part of missingParts) assert.ok(found.has(part.id), `Missing Parts target absent: ${part.id}`);
    const names = gltf.nodes.map((node) => PropertyBinding.sanitizeNodeName(node.name ?? ''));
    for (const part of snapParts) assert.ok(names.some((name) => part.match.test(name)), `Missing Parts target absent: ${part.id}`);
    // Neither magneto may leave a piece floating when both are missing.
    const magnetos = ARCADE_PARTS.find((part) => part.id === 'magnetos');
    for (const name of names.filter((n) => magnetos.match.test(n))) {
      assert.equal(snapParts.filter((part) => part.match.test(name)).length, 1, name);
    }
    const missing = ARCADE_PARTS.filter((part) => !found.has(part.id)).map((part) => part.id);
    assert.deepEqual(missing, [], `no part in ${entry.asset.file} for: ${missing.join(', ')}`);
  }
);

test(
  'every internal target still resolves to a mesh in the standalone engine',
  { skip: !required && !existsSync(file) && 'model not downloaded: npm run fetch:assets' },
  () => {
    const internalsEntry = registry.models.find((model) => model.id === INTERNALS_MODEL_ID);
    assert.ok(internalsEntry, `${INTERNALS_MODEL_ID} is not in registry/models.json`);
    const internalsFile = new URL(`../public/assets/models/${internalsEntry.asset.file}`, import.meta.url);
    assert.ok(existsSync(internalsFile), `${internalsEntry.asset.file} is missing`);
    const gltf = readGltf(internalsFile);
    const found = new Set();
    const visit = (index, above) => {
      const node = gltf.nodes[index];
      const name = PropertyBinding.sanitizeNodeName(node.name ?? '');
      const names = [name, ...above];
      if (node.mesh !== undefined) {
        for (const candidate of names) {
          const match = INTERNAL_ARCADE_PARTS.find((part) => part.match.test(candidate));
          if (match) {
            found.add(match.id);
            break;
          }
        }
      }
      for (const child of node.children ?? []) visit(child, names);
    };
    for (const root of gltf.scenes[gltf.scene ?? 0].nodes) visit(root, []);
    const missing = INTERNAL_ARCADE_PARTS.filter((part) => !found.has(part.id)).map((part) => part.id);
    assert.deepEqual(missing, [], `no mesh in ${internalsEntry.asset.file} for: ${missing.join(', ')}`);
  }
);

// The engine internals quiz shows each answer on its own model (the O-320-D2J engine).
const quizBanks = readdirSync(new URL('../src/quiz/banks/', import.meta.url))
  .filter((name) => name.endsWith('.json'))
  .map((name) => JSON.parse(readFileSync(new URL(`../src/quiz/banks/${name}`, import.meta.url), 'utf8')));

for (const bank of quizBanks) {
  const quizEntry = registry.models.find((model) => model.id === bank.model);
  const quizFile = new URL(`../public/assets/models/${quizEntry?.asset.file}`, import.meta.url);

  test(
    `every ${bank.id} quiz answer still finds its part in the published model`,
    { skip: !required && !existsSync(quizFile) && 'model not downloaded: npm run fetch:assets' },
    () => {
      assert.ok(quizEntry, `${bank.model} is not in registry/models.json`);
      const gltf = readGltf(quizFile);
      const found = new Set();
      const patterns = bank.questions.filter((q) => q.parts !== null).map((q) => [q.id, new RegExp(q.parts)]);
      const visit = (index, above) => {
        const node = gltf.nodes[index];
        const names = [PropertyBinding.sanitizeNodeName(node.name ?? ''), ...above];
        if (node.mesh !== undefined) {
          for (const [id, match] of patterns) if (names.some((name) => match.test(name))) found.add(id);
        }
        for (const child of node.children ?? []) visit(child, names);
      };
      for (const root of gltf.scenes[gltf.scene ?? 0].nodes) visit(root, []);
      const missing = patterns.map(([id]) => id).filter((id) => !found.has(id));
      assert.deepEqual(missing, [], `no part in ${quizEntry.asset.file} for: ${missing.join(', ')}`);
    }
  );
}

test(
  'every Teardown order piece still has its parts in the standalone engine',
  { skip: !required && !existsSync(file) && 'model not downloaded: npm run fetch:assets' },
  () => {
    const activity = findActivity('o320-cylinder');
    const pieceOfNode = nodeSorter(activity);
    const engine = registry.models.find((model) => model.id === activity.model);
    const gltf = readGltf(new URL(`../public/assets/models/${engine.asset.file}`, import.meta.url));
    const names = gltf.nodes
      .filter((node) => !/@/.test(node.name ?? ''))
      .map((node) => PropertyBinding.sanitizeNodeName(node.name ?? ''));
    const count = (id) => names.filter((name) => pieceOfNode(name) === id).length;
    for (const { id } of activity.pieces) {
      assert.ok(count(id) > 0, `no part in ${engine.asset.file} for: ${id}`);
    }
    assert.equal(count('screws'), 6);
    assert.equal(count('nuts'), 8);
    assert.ok(names.some((name) => /cylinder_stud/.test(name) && pieceOfNode(name) === 'base'), 'no deck studs');
    assert.equal(count('rods'), 2);
    assert.equal(names.filter((name) => /^Crankcase_/.test(name) && pieceOfNode(name) === 'base').length, 2);
    assert.ok(
      gltf.animations.some((clip) => clip.name.startsWith('operating-cycle')),
      'the operating cycle sets piston 1 at top centre'
    );
  }
);

for (const activity of TEARDOWN_ACTIVITIES.filter(({ level }) => level === 'practice')) {
  const { asset } = registry.models.find((model) => model.id === activity.model);
  const model = new URL(`../public/assets/models/${asset.file}`, import.meta.url);
  test(
    `${activity.id}: the activity names every part of the published model, and no others`,
    { skip: !required && !existsSync(model) && 'model not downloaded: npm run fetch:assets' },
    () => {
      const gltf = readGltf(model);
      const name = (node) => PropertyBinding.sanitizeNodeName(node.name ?? '');
      const parts = new Set(activity.pieces.flatMap(({ nodes }) => nodes));
      const known = new Set([...parts, ...activity.base]);
      const names = new Set(gltf.nodes.map(name));
      const again = `run: node scripts/make-teardown.mjs ${activity.id}`;
      assert.deepEqual([...known].filter((part) => !names.has(part)), [], `gone from ${asset.file}; ${again}`);
      const moving = gltf.animations.find((clip) => clip.name === 'exploded' || clip.name === `exploded@${activity.model}`)
        .channels.map(({ target }) => name(gltf.nodes[target.node]));
      assert.deepEqual([...new Set(moving)].filter((part) => !known.has(part)), [], `new in ${asset.file}; ${again}`);
    }
  );
}

test(
  'every Quick Fire part is in the standalone engine, and nothing else on it can be tapped by mistake',
  { skip: !required && !existsSync(file) && 'model not downloaded: npm run fetch:assets' },
  () => {
    const engine = registry.models.find((model) => model.id === INTERNALS_MODEL_ID);
    const family = engine.familyVariant;
    const gltf = readGltf(new URL(`../public/assets/models/${engine.asset.file}`, import.meta.url));
    const manifest = JSON.parse(readFileSync(new URL(`../public/assets/models/${family.manifest.file}`, import.meta.url), 'utf8'));
    const hidden = new Set(manifest.variants[family.key].hide);
    const names = gltf.nodes
      .filter((node) => node.mesh !== undefined && !hidden.has(node.name))
      .map((node) => PropertyBinding.sanitizeNodeName(node.name));
    const found = new Set(names.map((name) => quickPartOf(name)?.id));
    for (const { id } of QUICK_PARTS) assert.ok(found.has(id), `no part in ${engine.asset.file} for: ${id}`);
    // A new part of the engine must be given a place in the game, or be left out on purpose.
    const leftOut = /^Hw_|ribbon|_#\d$|terminal_cue|tachometer_drive_shaft|port_gasket/;
    assert.deepEqual(names.filter((name) => !quickPartOf(name) && !leftOut.test(name)), []);
  }
);
