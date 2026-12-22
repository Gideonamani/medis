// Poses a finished GLB at one moment of one of its baked clips and writes a static GLB, so the clip can be looked at.
//
//   node pose_clip.mjs <model.glb|.glb.gz> <clip name | role: operating|exploded|reassembly> <seconds> <out.glb>
//
// Reads the same file the viewer plays (meshopt-compressed is fine), samples every translation / rotation / scale track of the clip at
// the time (linear and step interpolation, as the bakers write them), sets those node transforms, drops the animations and writes plain
// geometry. `reassembly` plays the exploded clip in reverse when the file has no clip of its own (the study contract's `reverse: true`).

import fs from 'node:fs';
import zlib from 'node:zlib';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';

const [path, which, seconds, out] = process.argv.slice(2);
if (!out) {
  console.error('usage: node pose_clip.mjs <model.glb|.glb.gz> <clip|operating|exploded|reassembly> <seconds> <out.glb>');
  process.exit(2);
}
await MeshoptDecoder.ready;
const bytes = fs.readFileSync(path);
const glb = bytes[0] === 0x1f && bytes[1] === 0x8b ? zlib.gunzipSync(bytes) : bytes;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const doc = await io.readBinary(new Uint8Array(glb.buffer, glb.byteOffset, glb.byteLength));
const anims = doc.getRoot().listAnimations();
const role = (n) => (/operating/i.test(n) ? 'operating' : /explod/i.test(n) ? 'exploded' : /reassembl/i.test(n) ? 'reassembly' : n);
let clip = anims.find((a) => a.getName() === which || role(a.getName()) === which);
let reverse = false;
if (!clip && which === 'reassembly') {
  clip = anims.find((a) => role(a.getName()) === 'exploded');
  reverse = true;
}
if (!clip) throw new Error(`no clip ${which}; have ${anims.map((a) => a.getName())}`);

const duration = Math.max(...clip.listSamplers().map((s) => s.getInput().getArray().at(-1)));
const t = reverse ? duration - Number(seconds) : Number(seconds);

function slerp(a, b, u) {
  let d = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3];
  const s = d < 0 ? -1 : 1;
  d *= s;
  if (d > 0.9995) {
    const r = a.map((v, i) => v + u * (s * b[i] - v));
    const n = Math.hypot(...r);
    return r.map((v) => v / n);
  }
  const th = Math.acos(d);
  const wa = Math.sin((1 - u) * th) / Math.sin(th);
  const wb = (Math.sin(u * th) / Math.sin(th)) * s;
  return a.map((v, i) => wa * v + wb * b[i]);
}

for (const ch of clip.listChannels()) {
  const sm = ch.getSampler();
  const times = sm.getInput().getArray();
  const vals = sm.getOutput().getArray();
  const w = ch.getTargetPath() === 'rotation' ? 4 : 3;
  const step = sm.getInterpolation() === 'STEP';
  let k = 0;
  while (k < times.length - 1 && times[k + 1] <= t) k += 1;
  const k1 = Math.min(k + 1, times.length - 1);
  const u = t <= times[0] ? 0 : t >= times.at(-1) || times[k1] === times[k] || step ? (t >= times[k1] ? 1 : 0) : (t - times[k]) / (times[k1] - times[k]);
  const at = (i) => Array.from(vals.slice(i * w, i * w + w));
  const a = at(k), b = at(k1);
  const v = w === 4 ? slerp(a, b, u) : a.map((x, i) => x + u * (b[i] - x));
  const node = ch.getTargetNode();
  if (ch.getTargetPath() === 'translation') node.setTranslation(v);
  else if (ch.getTargetPath() === 'rotation') node.setRotation(v);
  else if (ch.getTargetPath() === 'scale') node.setScale(v);
}
for (const a of anims) a.dispose();
for (const ext of doc.getRoot().listExtensionsUsed()) if (ext.extensionName === 'EXT_meshopt_compression') ext.dispose();
await io.write(out, doc);
console.log(`posed ${clip.getName()} at ${t.toFixed(2)} s of ${duration} s${reverse ? ' (reversed)' : ''} -> ${out}`);
