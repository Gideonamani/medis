/**
 * What a published model looks like, and whether a rebuilt one looks different (issue #658).
 *
 * The same code gives a slightly different file from one bake to the next: a few faces are cut into other triangles
 * over the same points. So two models are compared part by part, as the viewer places them: the points of each part,
 * its area, its shading and its material, and the movement of each clip.
 */
import { accessorValues } from './glb-read.mjs';

const POINT = 0.05e-3; // metres: further than this from every point of the other model is a change
const AREA = 1e-3; // of the part's own area
const SHADING = 0.02; // of the mean agreement between a part's faces and its normals
const QUARTER_DEGREE = 1 - Math.cos((0.25 * Math.PI) / 360);
const SAMPLES = 24;

const IDENTITY = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];

function local({ matrix, translation: t = [0, 0, 0], rotation: [x, y, z, w] = [0, 0, 0, 1], scale: s = [1, 1, 1] }) {
  if (matrix) return matrix;
  return [
    (1 - 2 * (y * y + z * z)) * s[0], 2 * (x * y + z * w) * s[0], 2 * (x * z - y * w) * s[0], 0,
    2 * (x * y - z * w) * s[1], (1 - 2 * (x * x + z * z)) * s[1], 2 * (y * z + x * w) * s[1], 0,
    2 * (x * z + y * w) * s[2], 2 * (y * z - x * w) * s[2], (1 - 2 * (x * x + y * y)) * s[2], 0,
    t[0], t[1], t[2], 1,
  ];
}

function times(a, b) {
  const m = new Array(16);
  for (let c = 0; c < 4; c += 1) {
    for (let r = 0; r < 4; r += 1) m[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3];
  }
  return m;
}

function place(m, values, w) {
  const out = new Float64Array(values.length);
  for (let i = 0; i < values.length; i += 3) {
    for (let k = 0; k < 3; k += 1) out[i + k] = m[k] * values[i] + m[4 + k] * values[i + 1] + m[8 + k] * values[i + 2] + m[12 + k] * w;
  }
  return out;
}

/** A material without its name, to three decimals. A picture on it is not compared, so it never counts as the same. */
function finish(glb, index) {
  if (index === undefined) return 'none';
  const { name, ...rest } = glb.json.materials[index];
  const text = JSON.stringify(rest, (_, v) => (typeof v === 'number' ? Math.round(v * 1000) / 1000 : v));
  return /texture/i.test(text) ? Symbol('a textured material') : text;
}

/** One mesh as drawn: its points, area, shading and finishes. */
async function describe(glb, mesh, matrix) {
  const part = { points: [], area: 0, shading: 0, finish: [] };
  for (const primitive of glb.json.meshes[mesh].primitives) {
    const points = place(matrix, (await accessorValues(glb, primitive.attributes.POSITION)).values, 1);
    const normal = primitive.attributes.NORMAL;
    const normals = normal === undefined ? null : place(matrix, (await accessorValues(glb, normal)).values, 0);
    const corners = primitive.indices === undefined
      ? Array.from({ length: points.length / 3 }, (_, i) => i)
      : (await accessorValues(glb, primitive.indices)).values;
    part.points.push(points);
    part.finish.push(finish(glb, primitive.material), String(primitive.mode ?? 4));
    if ((primitive.mode ?? 4) !== 4) continue;
    for (let i = 0; i < corners.length; i += 3) {
      const [a, b, c] = [corners[i] * 3, corners[i + 1] * 3, corners[i + 2] * 3];
      const [ux, uy, uz] = [points[b] - points[a], points[b + 1] - points[a + 1], points[b + 2] - points[a + 2]];
      const [vx, vy, vz] = [points[c] - points[a], points[c + 1] - points[a + 1], points[c + 2] - points[a + 2]];
      const [fx, fy, fz] = [uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx]; // as long as twice the area
      part.area += Math.sqrt(fx * fx + fy * fy + fz * fz) / 2;
      if (!normals) continue;
      for (const n of [a, b, c]) {
        const [x, y, z] = [normals[n], normals[n + 1], normals[n + 2]];
        part.shading += (fx * x + fy * y + fz * z) / (Math.sqrt(x * x + y * y + z * z) || 1) / 6;
      }
    }
  }
  return part;
}

/** Every drawn part of a model by name. `glbs` are its files: a family base, where it has one, and its own. */
export async function readParts(glbs) {
  const parts = new Map();
  for (const glb of glbs) {
    const walk = async (index, above) => {
      const node = glb.json.nodes[index];
      if (node.extras?.familyBasePart) return; // stands in for a part that the base draws
      const matrix = times(above, local(node));
      if (node.mesh !== undefined) {
        const name = node.name ?? '';
        parts.set(name, [...(parts.get(name) ?? []), await describe(glb, node.mesh, matrix)]);
      }
      for (const child of node.children ?? []) await walk(child, matrix);
    };
    for (const root of glb.json.scenes[glb.json.scene ?? 0].nodes) await walk(root, IDENTITY);
  }
  return parts;
}

const SPAN = 2 ** 17; // cells along an axis: 6.5 m of them, and a cell's number still fits a double exactly
const cell = (x, y, z) => (x * SPAN + y) * SPAN + z;
const grid = (v) => Math.floor(v / POINT) + SPAN / 2;

function cells(part) {
  const set = new Set();
  for (const points of part.points) {
    for (let i = 0; i < points.length; i += 3) set.add(cell(grid(points[i]), grid(points[i + 1]), grid(points[i + 2])));
  }
  return set;
}

/** Whether every point of `part` has one of the cells' points in its own cell or the next. */
function covered(part, set) {
  for (const points of part.points) {
    for (let i = 0; i < points.length; i += 3) {
      const [x, y, z] = [grid(points[i]), grid(points[i + 1]), grid(points[i + 2])];
      if (set.has(cell(x, y, z))) continue;
      let near = false;
      for (let n = 0; n < 27 && !near; n += 1) near = set.has(cell(x + (n % 3) - 1, y + (Math.floor(n / 3) % 3) - 1, z + Math.floor(n / 9) - 1));
      if (!near) return false;
    }
  }
  return true;
}

function samePart(a, b) {
  if (a.finish.length !== b.finish.length || a.finish.some((f, i) => f !== b.finish[i])) return false;
  const area = Math.max(a.area, b.area);
  if (Math.abs(a.area - b.area) > area * AREA || Math.abs(a.shading - b.shading) > area * SHADING) return false;
  if (a.points.every((points, i) => points.length === b.points[i].length && points.every((v, k) => Math.abs(v - b.points[i][k]) < POINT))) return true;
  return covered(a, cells(b)) && covered(b, cells(a));
}

/** A part's name without the number at its end: the letters of a label, or a stripe's two halves, change places from bake to bake. */
const kind = (name) => name.replace(/[_\s]*[s#]?\d+$/, '');

/** The names of the parts that look different, came or went. Alike parts that only swapped numbers did not. */
export function changedParts(before, after) {
  const same = (a, b) => a.length === b.length && a.every((part, i) => samePart(part, b[i]));
  const gone = [...before.keys()].filter((name) => !after.has(name) || !same(before.get(name), after.get(name)));
  const come = [...after.keys()].filter((name) => !before.has(name) || gone.includes(name));
  for (const name of [...gone]) {
    const twin = come.find((other) => kind(other) === kind(name) && same(before.get(name), after.get(other)));
    if (twin === undefined) continue;
    gone.splice(gone.indexOf(name), 1);
    come.splice(come.indexOf(twin), 1);
  }
  return [...new Set([...gone, ...come])];
}

/** Every clip of a model's own file by name: how long it is, and what each part it moves does. */
export async function readClips(glb) {
  const clips = new Map();
  for (const clip of glb.json.animations ?? []) {
    const tracks = new Map();
    let end = 0;
    for (const { sampler, target } of clip.channels) {
      const { input, output, interpolation = 'LINEAR' } = clip.samplers[sampler];
      const at = (await accessorValues(glb, input)).values;
      const { values } = await accessorValues(glb, output);
      // Morph weights hold several numbers a key; a cubic spline holds its tangents beside each value.
      const size = values.length / at.length;
      end = Math.max(end, at.at(-1) ?? 0);
      const node = glb.json.nodes[target.node]?.name ?? JSON.stringify(target.extensions ?? null);
      tracks.set(`${node} ${target.path}`, { at, values, size, interpolation, path: target.path });
    }
    clips.set(clip.name, { end, tracks });
  }
  return clips;
}

function sample({ at, values, size, interpolation }, time) {
  let [i, above] = [0, at.length];
  while (above - i > 1) {
    const middle = (i + above) >> 1;
    if (at[middle] <= time) i = middle;
    else above = middle;
  }
  const key = (n) => [...values.subarray(n * size, (n + 1) * size)];
  const from = key(i);
  if (interpolation !== 'LINEAR' || i === at.length - 1 || time <= at[i]) return from;
  const to = key(i + 1);
  const f = (time - at[i]) / (at[i + 1] - at[i]);
  // The two ends of a turn may be written with opposite signs.
  const sign = size === 4 && from.reduce((sum, v, k) => sum + v * to[k], 0) < 0 ? -1 : 1;
  return from.map((v, k) => v * (1 - f) + sign * to[k] * f);
}

function samePose(path, a, b) {
  if (a.length !== b.length) return false;
  if (path === 'rotation') {
    const dot = a.reduce((sum, v, k) => sum + v * b[k], 0) / (Math.hypot(...a) * Math.hypot(...b) || 1);
    return 1 - Math.abs(dot) <= QUARTER_DEGREE;
  }
  const near = path === 'translation' ? 2 * POINT : 1e-3;
  return a.every((v, k) => Math.abs(v - b[k]) <= near);
}

/** The names of the clips that move differently, came or went. */
export function changedClips(before, after) {
  return [...new Set([...before.keys(), ...after.keys()])].filter((name) => {
    const [a, b] = [before.get(name), after.get(name)];
    if (!a || !b || Math.abs(a.end - b.end) > 0.01 || a.tracks.size !== b.tracks.size) return true;
    return [...a.tracks].some(([key, track]) => {
      const other = b.tracks.get(key);
      if (!other || other.interpolation !== track.interpolation) return true;
      for (let i = 0; i <= SAMPLES; i += 1) {
        const time = (a.end * i) / SAMPLES;
        if (!samePose(track.path, sample(track, time), sample(other, time))) return true;
      }
      return false;
    });
  });
}
