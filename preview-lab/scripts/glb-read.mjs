/**
 * Just enough of a GLB reader for checks that need real geometry: the JSON chunk, and one node's vertex
 * positions, meshopt-compressed or not. Positions come back in the mesh's own coordinates, which is the frame
 * feature anchors are written in.
 */
import fs from 'node:fs';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

const FLOAT = 5126;

export function readGlb(file) {
  let bytes = fs.readFileSync(file);
  if (file.endsWith('.gz')) bytes = zlib.gunzipSync(bytes);
  const jsonLength = bytes.readUInt32LE(12);
  const json = JSON.parse(bytes.toString('utf8', 20, 20 + jsonLength));
  // The binary chunk follows its own 8-byte header.
  const bin = bytes.subarray(20 + jsonLength + 8);
  return { json, bin };
}

/** The node whose name is `partId`, or undefined. */
export function findNode(glb, partId) {
  return glb.json.nodes.find((n) => n.name === partId);
}

async function unpack(glb, index) {
  const view = glb.json.bufferViews[index];
  const packed = view.extensions?.EXT_meshopt_compression;
  if (!packed) {
    const start = view.byteOffset ?? 0;
    return { bytes: glb.bin.subarray(start, start + view.byteLength), stride: view.byteStride };
  }
  await MeshoptDecoder.ready;
  const source = glb.bin.subarray(packed.byteOffset ?? 0, (packed.byteOffset ?? 0) + packed.byteLength);
  const target = new Uint8Array(packed.count * packed.byteStride);
  MeshoptDecoder.decodeGltfBuffer(target, packed.count, packed.byteStride, source, packed.mode, packed.filter);
  return { bytes: target, stride: packed.byteStride };
}

/** A buffer view's bytes, unpacked once a file: many parts share one. */
function viewBytes(glb, index) {
  glb.views ??= new Map();
  if (!glb.views.has(index)) glb.views.set(index, unpack(glb, index));
  return glb.views.get(index);
}

/** Every vertex of a node's mesh as [x, y, z] in the mesh's own coordinates. */
export async function nodePositions(glb, node) {
  const points = [];
  for (const primitive of glb.json.meshes[node.mesh].primitives) {
    const accessor = glb.json.accessors[primitive.attributes.POSITION];
    if (accessor.componentType !== FLOAT) {
      throw new Error(`${node.name}: positions are quantised; anchors need a float-position part`);
    }
    const { bytes, stride = 12 } = await viewBytes(glb, accessor.bufferView);
    const data = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    const start = accessor.byteOffset ?? 0;
    for (let i = 0; i < accessor.count; i += 1) {
      const at = start + i * stride;
      points.push([data.getFloat32(at, true), data.getFloat32(at + 4, true), data.getFloat32(at + 8, true)]);
    }
  }
  return points;
}

const COMPONENTS = {
  5120: ['getInt8', 1, 127], 5121: ['getUint8', 1, 255], 5122: ['getInt16', 2, 32767],
  5123: ['getUint16', 2, 65535], 5125: ['getUint32', 4, 1], [FLOAT]: ['getFloat32', 4, 1],
};
const WIDTHS = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 };

/** An accessor's numbers, `width` to an element, with normalized integers turned into the fractions they stand for. */
export async function accessorValues(glb, index) {
  const accessor = glb.json.accessors[index];
  const width = WIDTHS[accessor.type];
  const [read, size, full] = COMPONENTS[accessor.componentType];
  const values = new Float64Array(accessor.count * width);
  if (accessor.bufferView === undefined) return { values, width };
  const { bytes, stride = size * width } = await viewBytes(glb, accessor.bufferView);
  const data = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const start = accessor.byteOffset ?? 0;
  if (accessor.componentType === FLOAT && stride === 4 * width && (data.byteOffset + start) % 4 === 0) {
    values.set(new Float32Array(data.buffer, data.byteOffset + start, values.length)); // the common case, and much faster
    return { values, width };
  }
  for (let i = 0; i < accessor.count; i += 1) {
    for (let k = 0; k < width; k += 1) {
      const value = data[read](start + i * stride + k * size, true);
      values[i * width + k] = accessor.normalized ? Math.max(value / full, -1) : value;
    }
  }
  return { values, width };
}

const INDEX_READERS = { 5123: ['getUint16', 2], 5125: ['getUint32', 4], 5121: ['getUint8', 1] };

/** A node's triangles as a flat Float64Array, nine numbers each, in the mesh's own coordinates. */
export async function nodeTriangles(glb, node) {
  const corners = [];
  const points = await nodePositions(glb, node);
  let offset = 0;
  for (const primitive of glb.json.meshes[node.mesh].primitives) {
    const count = glb.json.accessors[primitive.attributes.POSITION].count;
    if (primitive.indices === undefined) {
      for (let i = 0; i < count; i += 1) corners.push(offset + i);
    } else {
      const accessor = glb.json.accessors[primitive.indices];
      const [read, size] = INDEX_READERS[accessor.componentType];
      const { bytes, stride = size } = await viewBytes(glb, accessor.bufferView);
      const data = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
      const start = accessor.byteOffset ?? 0;
      for (let i = 0; i < accessor.count; i += 1) corners.push(offset + data[read](start + i * stride, true));
    }
    offset += count;
  }
  const triangles = new Float64Array(corners.length * 3);
  corners.forEach((corner, i) => triangles.set(points[corner], i * 3));
  return triangles;
}

/**
 * The files a model is drawn from, in the order they are put together: its family base, where it has one (a split
 * family library, scripts/family_library.py), then its own file.
 */
export function modelFiles(entry) {
  return [entry?.familyVariant?.base?.file, entry?.asset?.file].filter(Boolean);
}

/**
 * A model's glTF JSON, put together from its files as the Preview Lab does: the base's nodes, then the engine's own
 * nodes without the empty stand-ins for base parts, and the engine's clips retargeted to the joined node list. For
 * checks of part names and clip targets; mesh and accessor numbers still point into each node's own file.
 */
export function readModelJson(dir, entry) {
  const docs = modelFiles(entry).map((file) => readGlb(fileURLToPath(new URL(file, dir))).json);
  if (docs.length === 1) return docs[0];
  const [base, own] = docs;
  const nodes = [...base.nodes];
  const byName = new Map(base.nodes.map((node, index) => [node.name, index]));
  const index = own.nodes.map((node) => {
    if (node.extras?.familyBasePart) {
      if (!byName.has(node.name)) throw new Error(`${entry.id}: a clip moves "${node.name}", which the base does not have`);
      return byName.get(node.name);
    }
    nodes.push(node);
    return nodes.length - 1;
  });
  const animations = (own.animations ?? []).map((clip) => ({
    ...clip,
    channels: clip.channels.map((ch) => ({ ...ch, target: { ...ch.target, node: index[ch.target.node] } })),
  }));
  const roots = (doc) => doc.scenes?.[doc.scene ?? 0]?.nodes ?? [];
  const ownRoots = roots(own).filter((i) => !own.nodes[i].extras?.familyBasePart).map((i) => index[i]);
  return { ...own, nodes, animations, scene: 0, scenes: [{ nodes: [...roots(base), ...ownRoots] }] };
}
