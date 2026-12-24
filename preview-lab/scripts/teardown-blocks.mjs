/**
 * Works out a "take it apart" activity from a published model: which parts leave together, the way
 * they leave (both from the baked `exploded` clip), and which parts are in whose way (from the
 * parts' real shapes, swept along that way). The clip's order is one good order, not a rule: only a
 * part that is truly in the way counts.
 */
import fs from 'node:fs';
import { gunzipSync } from 'node:zlib';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

/** Everything here is in millimetres except the model itself, which is in metres. */
const MM = 1000;
/** The grid the parts are compared on. Overlaps thinner than about three cells are fits, not blocks. */
const CELL = 0.15;
const MAX_CELLS = 1100;
/** Faces this close count as touching, so a head resting on a plate still blocks it. */
const TOUCH = 0.3;
/** The least area, in square millimetres, that makes a part an obstacle. */
export const MIN_AREA = 0.4;
const STILL = 0.05;

export async function readModel(file) {
  let bytes = fs.readFileSync(file);
  if (bytes[0] === 0x1f) bytes = gunzipSync(bytes);
  // GLTFLoader asks for these when a file has textures; the models have none that matter here.
  globalThis.self ??= globalThis;
  await MeshoptDecoder.ready;
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const data = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
  return loader.parseAsync(data, '');
}

/** The parts that move in the clip, each with its start time and its way out in world millimetres. */
export function movingParts(scene, clip) {
  scene.updateMatrixWorld(true);
  const moving = new Map();
  for (const track of clip.tracks) {
    if (!track.name.endsWith('.position')) continue;
    const name = track.name.slice(0, -'.position'.length);
    const node = scene.getObjectByName(name);
    if (!node) continue;
    const turn = new THREE.Matrix3().setFromMatrix4(node.parent.matrixWorld);
    const path = [];
    let start = null;
    for (let i = 1; i < track.times.length; i += 1) {
      const step = new THREE.Vector3().fromArray(track.values, i * 3)
        .sub(new THREE.Vector3().fromArray(track.values, (i - 1) * 3)).applyMatrix3(turn).multiplyScalar(MM);
      if (step.length() < STILL) continue;
      start ??= track.times[i - 1];
      const last = path.at(-1);
      if (last && last.angleTo(step) < 0.03) last.add(step);
      else path.push(step);
    }
    if (start !== null) moving.set(name, { node, start, path });
  }
  return moving;
}

/** World triangles of some nodes, in millimetres, nine numbers each. */
export function trianglesOf(nodes) {
  const out = [];
  const v = new THREE.Vector3();
  for (const root of nodes) {
    root.traverse((mesh) => {
      if (!mesh.isMesh) return;
      const position = mesh.geometry.getAttribute('position');
      const index = mesh.geometry.getIndex();
      const mirrored = mesh.matrixWorld.determinant() < 0;
      const count = index ? index.count : position.count;
      for (let i = 0; i < count; i += 3) {
        for (const k of mirrored ? [0, 2, 1] : [0, 1, 2]) {
          v.fromBufferAttribute(position, index ? index.getX(i + k) : i + k).applyMatrix4(mesh.matrixWorld);
          out.push(v.x * MM, v.y * MM, v.z * MM);
        }
      }
    });
  }
  return new Float32Array(out);
}

function extent(points, axis) {
  let min = Infinity;
  let max = -Infinity;
  for (let i = 0; i < points.length; i += 3) {
    const at = points[i] * axis.x + points[i + 1] * axis.y + points[i + 2] * axis.z;
    if (at < min) min = at;
    if (at > max) max = at;
  }
  return [min, max];
}

/** Calls `hit(cell, depth)` for every grid cell each triangle facing `side` along `d` covers. */
function raster(points, shift, { u, v, d }, grid, side, hit) {
  const { u0, v0, cell, nu, nv } = grid;
  for (let i = 0; i < points.length; i += 9) {
    const p = [0, 3, 6].map((k) => {
      const x = points[i + k] + shift.x;
      const y = points[i + k + 1] + shift.y;
      const z = points[i + k + 2] + shift.z;
      return [(x * u.x + y * u.y + z * u.z - u0) / cell, (x * v.x + y * v.y + z * v.z - v0) / cell, x * d.x + y * d.y + z * d.z];
    });
    const area = (p[1][0] - p[0][0]) * (p[2][1] - p[0][1]) - (p[2][0] - p[0][0]) * (p[1][1] - p[0][1]);
    if (area * side <= 1e-9) continue;
    const from = [0, 1].map((k) => Math.max(0, Math.ceil(Math.min(p[0][k], p[1][k], p[2][k]) - 0.5)));
    const to = [nu, nv].map((n, k) => Math.min(n - 1, Math.floor(Math.max(p[0][k], p[1][k], p[2][k]) - 0.5)));
    for (let b = from[1]; b <= to[1]; b += 1) {
      for (let a = from[0]; a <= to[0]; a += 1) {
        const x = a + 0.5;
        const y = b + 0.5;
        const w1 = ((x - p[0][0]) * (p[2][1] - p[0][1]) - (p[2][0] - p[0][0]) * (y - p[0][1])) / area;
        const w2 = ((p[1][0] - p[0][0]) * (y - p[0][1]) - (x - p[0][0]) * (p[1][1] - p[0][1])) / area;
        if (w1 < 0 || w2 < 0 || w1 + w2 > 1) continue;
        hit(b * nu + a, p[0][2] + w1 * (p[1][2] - p[0][2]) + w2 * (p[2][2] - p[0][2]));
      }
    }
  }
}

/** How much of `still` stands in the way of `mover` along its path, in square millimetres. */
export function blockedArea(mover, path, still) {
  let worst = 0;
  const shift = new THREE.Vector3();
  const none = new THREE.Vector3();
  for (const step of path) {
    const length = step.length();
    const d = step.clone().normalize();
    const u = new THREE.Vector3(Math.abs(d.x) < 0.9 ? 1 : 0, Math.abs(d.x) < 0.9 ? 0 : 1, 0).cross(d).normalize();
    const v = d.clone().cross(u);
    const axes = { u, v, d };
    const span = (points, axis, by) => extent(points, axis).map((at) => at + by.dot(axis));
    const along = [span(mover, d, shift), span(still, d, none)];
    const across = [u, v].map((axis) => {
      const [a, b] = [span(mover, axis, shift), span(still, axis, none)];
      return [Math.max(a[0], b[0]), Math.min(a[1], b[1])];
    });
    const [[u0, u1], [v0, v1]] = across;
    if (along[1][1] > along[0][0] && along[1][0] < along[0][1] + length && u1 > u0 && v1 > v0) {
      const cell = Math.max(CELL, (u1 - u0) / MAX_CELLS, (v1 - v0) / MAX_CELLS);
      const grid = { u0, v0, cell, nu: Math.ceil((u1 - u0) / cell), nv: Math.ceil((v1 - v0) / cell) };
      const exits = new Map();
      raster(mover, shift, axes, grid, 1, (at, depth) => {
        const list = exits.get(at);
        if (list) list.push(depth);
        else exits.set(at, [depth]);
      });
      const blocked = new Uint8Array(grid.nu * grid.nv);
      raster(still, none, axes, grid, -1, (at, depth) => {
        if (exits.get(at)?.some((exit) => depth > exit - TOUCH && depth < exit + length)) blocked[at] = 1;
      });
      // Only cells with blocked neighbours all round: a sliver round a shaft is its clearance.
      let solid = 0;
      for (let b = 1; b < grid.nv - 1; b += 1) {
        for (let a = 1; a < grid.nu - 1; a += 1) {
          const at = b * grid.nu + a;
          if (blocked[at] && blocked[at - 1] && blocked[at + 1] && blocked[at - grid.nu] && blocked[at + grid.nu]) solid += 1;
        }
      }
      worst = Math.max(worst, solid * cell * cell);
    }
    shift.add(step);
  }
  return worst;
}

/** For each group of nodes with a path: the other groups in its way, the biggest obstacle first. */
export function findBlocks(groups) {
  const solids = groups.map(({ nodes }) => trianglesOf(nodes));
  return groups.map((group, i) =>
    groups
      .map((other, j) => ({ id: other.id, area: i === j ? 0 : blockedArea(solids[i], group.path, solids[j]) }))
      .filter(({ area }) => area >= MIN_AREA)
      .sort((a, b) => b.area - a.area));
}
