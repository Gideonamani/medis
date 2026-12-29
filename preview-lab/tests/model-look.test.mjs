import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { carriedLook } from '../scripts/carry-looks.mjs';
import { duePictures, isCurrent, lookOf, madeFrom, modelKey } from '../scripts/home-picture-recipes.mjs';
import { readFigures } from '../scripts/ipc-figures.mjs';
import { changedClips, changedParts, readClips, readParts } from '../scripts/model-look.mjs';

const { models: published } = JSON.parse(fs.readFileSync(new URL('../registry/models.json', import.meta.url), 'utf8'));
const RED = { name: 'mat_0', pbrMetallicRoughness: { baseColorFactor: [0.8, 0.1, 0.1, 1] } };

/** A plate, 100 x 60 mm: its four corners and, inside, a square hole's worth of them. `cut` picks how a face is split. */
function plate({ hole = 0.02, cut = 0, up = 1 } = {}) {
  const points = [[0, 0, 0], [0.1, 0, 0], [0.1, 0.06, 0], [0, 0.06, 0], [hole, 0.02, 0], [hole + 0.01, 0.02, 0], [hole + 0.01, 0.03, 0], [hole, 0.03, 0]];
  const ring = [0, 1, 2, 3].flatMap((i) => {
    const j = (i + 1) % 4;
    return cut ? [i, j, 4 + i, j, 4 + j, 4 + i] : [i, j, 4 + j, i, 4 + j, 4 + i];
  });
  return { points, normals: points.map(() => [0, 0, up]), triangles: ring };
}

function glb(parts, { material = RED, clips = [] } = {}) {
  const [accessors, bufferViews, chunks] = [[], [], []];
  let size = 0;
  const store = (numbers, type, Kind, componentType) => {
    const bytes = Buffer.from(new Kind(numbers).buffer);
    bufferViews.push({ byteOffset: size, byteLength: bytes.length });
    accessors.push({ bufferView: bufferViews.length - 1, componentType, type, count: numbers.length / { SCALAR: 1, VEC3: 3, VEC4: 4 }[type] });
    chunks.push(bytes);
    size += bytes.length;
    return accessors.length - 1;
  };
  const floats = (numbers, type) => store(numbers, type, Float32Array, 5126);
  const names = Object.keys(parts);
  const meshes = names.map((name) => {
    const { points, normals, triangles } = parts[name];
    return { primitives: [{ material: 0, indices: store(triangles, 'SCALAR', Uint32Array, 5125),
      attributes: { POSITION: floats(points.flat(), 'VEC3'), NORMAL: floats(normals.flat(), 'VEC3') } }] };
  });
  const nodes = names.map((name, mesh) => ({ name, mesh, translation: parts[name].at ?? [0, 0, 0] }));
  const animations = clips.map(({ name, part, times, moves, path = 'translation' }) => ({ name,
    samplers: [{ input: floats(times, 'SCALAR'), output: floats(moves.flat(), path === 'rotation' ? 'VEC4' : 'VEC3') }],
    channels: [{ sampler: 0, target: { node: names.indexOf(part), path } }] }));
  return { json: { accessors, bufferViews, meshes, nodes, animations, materials: [material], scene: 0, scenes: [{ nodes: names.map((_, i) => i) }] }, bin: Buffer.concat(chunks) };
}

const parts = async (a, b) => changedParts(await readParts([a]), await readParts([b]));
const clips = async (a, b) => changedClips(await readClips(a), await readClips(b));

test('a face cut into other triangles, or a point moved by rounding, looks the same', async () => {
  const before = glb({ plate: plate() });
  assert.deepEqual(await parts(before, glb({ plate: plate({ cut: 1 }) })), []);
  assert.deepEqual(await parts(before, glb({ plate: { ...plate(), at: [1e-7, 0, 0] } })), []);
  assert.deepEqual(await parts(before, glb({ plate: plate() }, { material: { ...RED, name: 'mat_7' } })), []);
});

test('a hole that moved half a millimetre, another colour, shading or place looks different', async () => {
  const before = glb({ plate: plate(), nut: plate() });
  for (const [what, after] of Object.entries({
    hole: glb({ plate: plate({ hole: 0.0205 }), nut: plate() }),
    shading: glb({ plate: plate({ up: -1 }), nut: plate() }),
    place: glb({ plate: { ...plate(), at: [0, 0, 0.0005] }, nut: plate() }),
    gone: glb({ nut: plate() }),
  })) assert.deepEqual(await parts(before, after), ['plate'], what);
  const blue = { pbrMetallicRoughness: { baseColorFactor: [0.1, 0.1, 0.8, 1] } };
  assert.deepEqual(await parts(before, glb({ plate: plate(), nut: plate() }, { material: blue })), ['plate', 'nut']);
  assert.deepEqual(await parts(before, glb({ plate: plate(), nut: plate(), washer: plate() })), ['washer']);
});

test('halves that swapped numbers look the same; one that also moved does not', async () => {
  const [left, right] = [{ ...plate(), at: [0, 0.2, 0] }, { ...plate(), at: [0, -0.2, 0] }];
  const before = glb({ Stripe_1: left, Stripe_2: right });
  assert.deepEqual(await parts(before, glb({ Stripe_1: right, Stripe_2: left })), []);
  assert.equal((await parts(before, glb({ Stripe_1: right, Stripe_2: { ...left, at: [0, 0.21, 0] } }))).length > 0, true);
});

test('a part of the family base counts, and its stand-in in the engine\'s own file does not', async () => {
  const own = glb({ rod: plate(), case: plate() });
  own.json.nodes[1] = { name: 'case', extras: { familyBasePart: true } };
  const found = await readParts([glb({ case: plate({ hole: 0.03 }) }), own]);
  assert.deepEqual([...found.keys()].sort(), ['case', 'rod']);
  assert.deepEqual(changedParts(await readParts([glb({ case: plate() }), own]), found), ['case']);
});

test('a clip is the same when its parts move the same, however its keys are written', async () => {
  const move = (extra) => glb({ rod: plate() }, { clips: [{ name: 'exploded', part: 'rod', times: [0, 2], moves: [[0, 0, 0], [0.1, 0, 0]], ...extra }] });
  assert.deepEqual(await clips(move(), move({ times: [0, 1, 2], moves: [[0, 0, 0], [0.05, 0, 0], [0.1, 0, 0]] })), []);
  assert.deepEqual(await clips(move(), move({ moves: [[0, 0, 0], [0.11, 0, 0]] })), ['exploded']);
  assert.deepEqual(await clips(move(), move({ times: [0, 3] })), ['exploded']);
  assert.deepEqual(await clips(move(), glb({ rod: plate() })), ['exploded']);
  const turn = (q) => move({ path: 'rotation', moves: [[0, 0, 0, 1], q] });
  assert.deepEqual(await clips(turn([0, 0, 0.6, 0.8]), turn([0, 0, -0.6, -0.8])), [], 'the same turn, written with the other sign');
  assert.deepEqual(await clips(turn([0, 0, 0.6, 0.8]), turn([0, 0, -0.6, 0.8])), ['exploded']);
});

const model = (sha, look) => ({ id: 'engine', asset: { sha256: sha.repeat(64) }, animations: [{ name: 'exploded' }, { name: 'oil-flow' }], ...(look && { look }) });
const figures = [{ engineId: 'engine', figureId: 'fig07', parts: ['rod'], sha256: 'f'.repeat(64) }, { engineId: 'engine', figureId: 'fig08', parts: ['case'], sha256: 'f'.repeat(64) }];
const whole = { shots: [{ model: 'engine' }] };
const clip = { shots: [{ model: 'engine', clip: 'exploded' }] };
const drawn = (figure) => ({ paper: true, shots: [{ model: 'engine', figure }] });
const key = (recipe, m) => madeFrom(recipe, [m], figures).models.engine;
const rebuilt = (before, sha, change) => model(sha, carriedLook(before, model(sha), figures, { parts: [], clips: [], ...change }));

test('only the pictures of what changed are taken again', () => {
  const a = model('a');
  const same = rebuilt(a, 'b');
  for (const recipe of [whole, clip, drawn('fig07')]) assert.equal(key(recipe, same), key(recipe, a));

  const moved = rebuilt(same, 'c', { clips: ['exploded'] });
  assert.equal(key(whole, moved), key(whole, a));
  assert.notEqual(key(clip, moved), key(clip, a));

  const rod = rebuilt(moved, 'd', { parts: ['rod'] });
  assert.equal(key(whole, rod), 'd'.repeat(12));
  assert.notEqual(key(clip, rod), key(clip, moved));
  assert.notEqual(key(drawn('fig07'), rod), key(drawn('fig07'), a));
  assert.equal(key(drawn('fig08'), rod), key(drawn('fig08'), a), 'a figure that does not show the rod');

  const again = rebuilt(rod, 'e');
  for (const recipe of [whole, clip, drawn('fig07'), drawn('fig08')]) assert.equal(key(recipe, again), key(recipe, rod));
});

test('a model that is new, or was not compared, is photographed', () => {
  const stale = { ...rebuilt(model('a'), 'b'), asset: { sha256: 'c'.repeat(64) } };
  assert.equal(lookOf(stale).model, 'c'.repeat(12));
  const due = duePictures({}, [...published, model('a')], readFigures()).map(([id]) => id);
  assert.ok(due.includes('model-engine'));
});

test('a picture recorded with whole file hashes is still current', () => {
  const m = { ...model('a'), familyVariant: { base: { sha256: 'b'.repeat(64) } } };
  assert.equal(modelKey(m), `${'a'.repeat(12)}+${'b'.repeat(12)}`);
  const made = madeFrom(whole, [m], []);
  assert.ok(isCurrent({ madeFrom: { ...made, models: { engine: `${'a'.repeat(64)}+${'b'.repeat(64)}` } } }, made));
});
