// Reopens a finished GLB and measures what its animation clips really do, so "this model has an exploded view" is a measurement and not a claim.
//
//   node inspect_motion.mjs <model.glb|model.glb.gz>        prints one JSON document on stdout
//
// Written in this repository (it is not part of 4212PistonEngine's optimizer, which is vendored unchanged next to it). It reads what the
// 4212 viewer plays: glTF animation clips baked into the file, bound to parts by node. For every clip it reports the duration and, for every
// node the clip animates, the largest distance (millimetres) and the largest turn (degrees) that node travels from its first keyframe.
// A clip whose tracks never change anything therefore reports no travel: an empty or frozen clip cannot pass for motion.
//
// A part is named by its `extras.cad_part_id` when the exporter wrote one (the 4212 animated studies do), otherwise by its node name.

import fs from 'node:fs';
import zlib from 'node:zlib';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';

const path = process.argv[2];
if (!path) {
  console.error('usage: node inspect_motion.mjs <model.glb|model.glb.gz>');
  process.exit(2);
}

await MeshoptDecoder.ready;
const bytes = fs.readFileSync(path);
const glb = bytes[0] === 0x1f && bytes[1] === 0x8b ? zlib.gunzipSync(bytes) : bytes;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const document = await io.readBinary(new Uint8Array(glb.buffer, glb.byteOffset, glb.byteLength));
const root = document.getRoot();

const partName = (node) => node.getExtras()?.cad_part_id ?? node.getName() ?? '';

/** The values a track holds at its keyframes, as arrays of `width` numbers (a cubic-spline track keeps a tangent before and after each value). */
function keyframeValues(sampler, width) {
  const output = sampler.getOutput().getArray();
  const stride = sampler.getInterpolation() === 'CUBICSPLINE' ? 3 : 1;
  const times = sampler.getInput().getArray().length;
  const values = [];
  for (let k = 0; k < times; k += 1) {
    const at = (k * stride + (stride === 3 ? 1 : 0)) * width;
    values.push(Array.from(output.slice(at, at + width)));
  }
  return values;
}

/** Largest straight-line distance from the first keyframe, in metres (glTF's unit). */
function translationTravel(values) {
  const [first, ...rest] = values;
  return rest.reduce((worst, value) => Math.max(worst, Math.hypot(value[0] - first[0], value[1] - first[1], value[2] - first[2])), 0);
}

/** Largest turn from the first keyframe, in degrees: the angle between two unit quaternions is 2 acos |q . q0|. */
function rotationTravel(values) {
  const [first, ...rest] = values;
  const norm = (q) => Math.hypot(...q) || 1;
  return rest.reduce((worst, value) => {
    const dot = Math.abs(value.reduce((sum, v, i) => sum + v * first[i], 0)) / (norm(value) * norm(first));
    return Math.max(worst, (2 * Math.acos(Math.min(1, dot)) * 180) / Math.PI);
  }, 0);
}

const animations = root.listAnimations().map((animation) => {
  const moved = new Map();
  let duration = 0;
  for (const sampler of animation.listSamplers()) {
    const times = sampler.getInput().getArray();
    if (times.length) duration = Math.max(duration, times[times.length - 1]);
  }
  for (const channel of animation.listChannels()) {
    const node = channel.getTargetNode();
    const path = channel.getTargetPath();
    if (!node || !['translation', 'rotation'].includes(path)) continue;
    const values = keyframeValues(channel.getSampler(), path === 'translation' ? 3 : 4);
    const entry = moved.get(partName(node)) ?? { part: partName(node), translation_mm: 0, rotation_deg: 0 };
    if (path === 'translation') entry.translation_mm = Math.max(entry.translation_mm, translationTravel(values) * 1000);
    else entry.rotation_deg = Math.max(entry.rotation_deg, rotationTravel(values));
    moved.set(entry.part, entry);
  }
  const round = (n) => Math.round(n * 1000) / 1000;
  return {
    name: animation.getName(),
    duration_s: round(duration),
    channels: animation.listChannels().length,
    parts: [...moved.values()].map((entry) => ({ ...entry, translation_mm: round(entry.translation_mm), rotation_deg: round(entry.rotation_deg) })),
  };
});

console.log(JSON.stringify({
  file: path.split('/').pop(),
  parts_with_meshes: root.listNodes().filter((node) => node.getMesh()).length,
  animations,
}));
