/**
 * Makes a Practice activity for Teardown order from a published model:
 *
 *   npm run fetch:assets
 *   node scripts/make-teardown.mjs slick-4251-magneto          # writes src/arcade/activities/<id>.json
 *   node scripts/make-teardown.mjs --report lycoming-lw15472-fuel-pump   # only says what it would make
 *
 * Parts that leave together in the model's `exploded` clip are one piece. `teardown-recipes.json`
 * may join, split and name them, say which to offer first, and say which nut, screw or clamp holds what
 * (`fastened`), which a shape cannot show. The rules come from the shapes (`teardown-blocks.mjs`).
 */
import fs from 'node:fs';
import { blockedArea, findBlocks, MIN_AREA, movingParts, readModel, trianglesOf } from './teardown-blocks.mjs';
import { mergeFamilyParts } from '../src/assets/family-variant.ts';

const at = (path) => new URL(`../${path}`, import.meta.url);
const json = (path) => JSON.parse(fs.readFileSync(at(path), 'utf8'));

const plural = (name) => / and |[^s]s$/.test(name);
/** "The base nuts", but "The P-lead nut": only a plain first word loses its capital. */
const lower = (name) => (/^[A-Z][a-z]+\b/.test(name) ? name[0].toLowerCase() + name.slice(1) : name);
const slug = (name) => name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

/**
 * The pieces in an order that works, as near the given one as the shapes allow. Pieces that wait for
 * each other, straight or in a ring, are a snug fit and not a block: the smallest touch in the ring is
 * taken out of `areas` until something can move.
 */
export function workableOrder(pieces, drop = () => {}) {
  const left = new Set(pieces);
  const order = [];
  const waits = (piece) => [...piece.areas.keys()].filter((other) => left.has(other));
  const leadsTo = (from, to, seen = new Set()) =>
    from === to || (!seen.has(from) && Boolean(seen.add(from)) && waits(from).some((next) => leadsTo(next, to, seen)));
  while (left.size) {
    const next = [...left].find((piece) => waits(piece).length === 0);
    if (next) {
      left.delete(next);
      order.push(next);
      continue;
    }
    const [piece, other, area] = [...left]
      .flatMap((from) => waits(from).filter((to) => leadsTo(to, from)).map((to) => [from, to, from.areas.get(to)]))
      .reduce((a, b) => (b[2] < a[2] ? b : a));
    piece.areas.delete(other);
    drop(piece, other, area);
  }
  return order;
}

export async function makeTeardown(entry, recipe = {}) {
  const model = await readModel(at(`public/assets/models/${entry.asset.file}`));
  // An engine of a split family library is drawn with the family base, as the Preview Lab does it.
  const baseFile = entry.familyVariant?.base?.file;
  const { scene, animations } = baseFile
    ? await readModel(at(`public/assets/models/${baseFile}`)).then((base) => (mergeFamilyParts(base, model), base))
    : model;
  const clip = animations.find(({ name }) => name === 'exploded' || name === `exploded@${entry.id}`);
  if (!clip) throw new Error(`${entry.id} has no exploded clip`);
  const labels = new Map(json(`public/assets/models/${entry.contract.file}`).parts.map(({ id, label }) => [id, label]));
  const moving = movingParts(scene, clip);

  // Parts that start together and go the same way are one group, unless the recipe splits one off.
  const groups = new Map();
  for (const [name, { node, start, path }] of moving) {
    const key = JSON.stringify([start.toFixed(2), path.map((step) => step.toArray().map((x) => x.toFixed(1))), recipe.split?.includes(name) && name]);
    if (!groups.has(key)) groups.set(key, { id: name, names: [], nodes: [], start, path });
    groups.get(key).names.push(name);
    groups.get(key).nodes.push(node);
  }
  const still = { id: 'base', names: [], nodes: [], start: Infinity, path: [] };
  scene.traverse((node) => {
    if (!node.isMesh || node.userData.motion_helper) return;
    for (let up = node; up; up = up.parent) if (moving.has(up.name) || up.userData.motion_helper) return;
    still.names.push(node.name);
    still.nodes.push(node);
  });
  const all = [...[...groups.values()].sort((a, b) => a.start - b.start), still];
  const blocks = findBlocks(all);

  // Groups become pieces: the recipe's first, then one each for the rest.
  const pieces = [];
  const unused = new Set(all.filter((group) => group !== still));
  const add = (name, tile, face, members) => {
    members.forEach((group) => unused.delete(group));
    // The part the recipe names first is the one in the piece's picture.
    const names = members.flatMap((group) => group.names).sort((a, b) => (b === face) - (a === face));
    pieces.push({ id: slug(name), name, tile, names, members });
  };
  for (const { name, tile, of } of recipe.pieces ?? []) {
    add(name, tile, of[0], of.map((part) => {
      const group = [...unused].find(({ names }) => names.includes(part));
      if (!group) throw new Error(`${entry.id}: no group left for "${part}" (${name})`);
      return group;
    }));
  }
  const size = ({ nodes }) => trianglesOf(nodes).length;
  // In the clip's order, which `all` is in.
  for (const group of [...unused]) {
    const biggest = group.names.reduce((a, b, i) => (size({ nodes: [group.nodes[i]] }) > size({ nodes: [scene.getObjectByName(a)] }) ? b : a));
    add(labels.get(biggest) ?? biggest, undefined, biggest, [group]);
  }
  const ids = pieces.map(({ id }) => id);
  if (new Set(ids).size !== ids.length) throw new Error(`${entry.id}: two pieces are called the same`);

  const owner = new Map(pieces.flatMap((piece) => piece.members.map((group) => [group.id, piece])));
  const notes = [];
  for (const piece of pieces) {
    const areas = new Map();
    for (const group of piece.members) {
      for (const { id, area } of blocks[all.indexOf(group)]) {
        const other = owner.get(id);
        if (!other) notes.push(`${piece.name} meets what stays put (${area.toFixed(1)} mm²)`);
        else if (other !== piece) areas.set(other, Math.max(areas.get(other) ?? 0, area));
      }
    }
    piece.areas = areas;
  }
  // A nut goes along with its stud until it is undone. If it then catches on anything, it holds that piece.
  const holds = new Map();
  for (const [fastener, held] of recipe.fastened ?? []) {
    const [nut, stud] = [fastener, held].map((name) => {
      const piece = pieces.find((candidate) => candidate.name === name);
      if (!piece) throw new Error(`${entry.id}: no piece called "${name}" (fastened)`);
      return piece;
    });
    const nuts = trianglesOf(nut.members.flatMap(({ nodes }) => nodes));
    const own = new Set([...nut.members, ...stud.members]);
    const caught = Math.max(...all.filter((group) => !own.has(group))
      .map((group) => blockedArea(nuts, stud.members[0].path, trianglesOf(group.nodes))));
    if (caught < MIN_AREA) notes.push(`${held} waits for ${fastener} only because the recipe says so`);
    nut.areas.delete(stud); // It comes off what it holds, however snug the two are.
    stud.areas.set(nut, Math.max(caught, MIN_AREA, stud.areas.get(nut) ?? 0));
    holds.set(stud, [...(holds.get(stud) ?? []), nut]);
  }
  const order = workableOrder(pieces, (piece, other, area) =>
    notes.push(`${piece.name} and ${other.name} are in each other's way: ${other.name} does not count (${area.toFixed(1)} mm²)`));
  for (const piece of pieces) piece.after = [...piece.areas].sort((a, b) => b[1] - a[1]).map(([other]) => other);

  const why = (piece, other) => {
    const many = plural(other.name);
    return holds.get(piece)?.includes(other)
      ? `${the(other)} still ${many ? 'hold' : 'holds'} it.`
      : `${the(other)} ${many ? 'are' : 'is'} in the way.`;
  };
  const notYet = (piece, other) => `${the(other)} ${plural(other.name) ? 'are' : 'is'} not in yet, ${
    holds.get(other)?.includes(piece) ? 'so there is nothing to hold.' : 'and could not get past this.'}`;
  const the = ({ name }) => `The ${lower(name)}`;
  const metres = (mm) => Number((mm / 1000).toFixed(4));
  const activity = {
    schema: 'medis.teardown-activity/v1',
    id: entry.id,
    model: entry.id,
    level: 'practice',
    title: recipe.title ?? entry.name,
    summary: recipe.summary ?? entry.designation,
    ...(recipe.intro && { intro: recipe.intro }),
    source: 'Practice: worked out from the shapes of the model, not from a manual. A part only has to wait for what is in its way. Use the current manual for real work.',
    done: { off: `${recipe.short ?? entry.name} apart`, on: `${recipe.short ?? entry.name} together` },
    ...(recipe.exposure && { exposure: recipe.exposure }),
    ...(recipe.side && { side: recipe.side }),
    base: still.names,
    pieces: order.map((piece) => ({
      id: piece.id,
      name: piece.name,
      ...(piece.tile && { tile: piece.tile }),
      nodes: piece.names,
      path: piece.members[0].path.map((step) => step.toArray().map(metres)),
      offAfter: Object.fromEntries(piece.after.map((other) =>
        [other.id, why(piece, other)])),
      onAfter: Object.fromEntries(order.filter((other) => other.after.includes(piece)).map((other) =>
        [other.id, notYet(piece, other)])),
    })),
  };
  return { activity, notes };
}

/** One line for a short list, so the file reads well. */
export const print = (activity) => `${JSON.stringify(activity, null, 2).replace(/\[\s+([-\d.,\s]+?)\s+\]/g, (_, list) => `[${list.replace(/\s+/g, ' ')}]`)}\n`;

if (process.argv[1]?.endsWith('make-teardown.mjs')) {
  const report = process.argv.includes('--report');
  const id = process.argv.slice(2).find((word) => !word.startsWith('--'));
  const entry = json('registry/models.json').models.find((model) => model.id === id);
  if (!entry) throw new Error(`No model "${id}" in registry/models.json`);
  const { activity, notes } = await makeTeardown(entry, json('scripts/teardown-recipes.json')[id]);
  if (!report) fs.writeFileSync(at(`src/arcade/activities/${id}.json`), print(activity));
  const rules = activity.pieces.map(({ offAfter }) => Object.keys(offAfter).length);
  console.log(`${id}: ${activity.pieces.length} pieces, ${rules.filter(Boolean).length} of them wait for another, ${rules.reduce((a, b) => a + b, 0)} rules`);
  if (!report) for (const piece of activity.pieces) console.log(`  ${piece.name} <- ${Object.keys(piece.offAfter).join(', ')}`);
  for (const note of new Set(notes)) console.log(`  note: ${note}`);
}
