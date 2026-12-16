/**
 * Just enough of a GLB reader for checks that need real geometry: the JSON chunk, and one node's vertex
 * positions, meshopt-compressed or not. Positions come back in the mesh's own coordinates, which is the frame
 * feature anchors are written in.
 */
import fs from 'node:fs';
import zlib from 'node:zlib';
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

async function viewBytes(glb, index) {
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
