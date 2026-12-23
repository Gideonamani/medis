import * as THREE from 'three';

/**
 * Draw-call batching (flag `batch`, issue #29).
 *
 * The model's meshes stay where they are: they are still what the viewer hides, highlights,
 * animates and taps. Only what gets drawn changes. Meshes whose materials differ only in colour,
 * metalness and roughness are copied into one BatchedMesh, those three kept per instance, and the
 * originals move to a layer the cameras do not render.
 *
 * Where two skins lie exactly on each other (a propeller blade's black face and grey back) the one
 * drawn last shows, so a batch keeps three.js's own order: by loaded material, then by depth.
 *
 * `sync()` runs just before each frame and reads each source mesh:
 *  - still wearing its loaded material: the batch draws it, at the mesh's world matrix;
 *  - given another material (selected, see-through, X-ray, wireframe, section cut, technical):
 *    it is drawn by itself, exactly as without batching.
 */

/** Layer of a source mesh while its batch draws it. Raycasters must enable it to keep hitting it. */
export const BATCH_SOURCE_LAYER = 1;

interface Entry {
  mesh: THREE.Mesh;
  /** The material the mesh was loaded with; any other one means "draw me yourself". */
  material: THREE.Material;
  batch: THREE.BatchedMesh;
  instance: number;
  /** Matrix last written to the batch. */
  matrix: THREE.Matrix4;
  batched: boolean;
  shown: boolean;
}

/**
 * Everything about a material except what a batch keeps per instance. Any other difference keeps
 * meshes in separate batches, so a batch never drops an appearance setting (the lesson of #26).
 */
function materialSignature(material: THREE.MeshStandardMaterial): string | null {
  if (!material.isMeshStandardMaterial || material.transparent || material.opacity < 1) return null;
  if (Object.values(material).some((value) => (value as THREE.Texture | null)?.isTexture)) return null;
  const json = material.toJSON() as unknown as Record<string, unknown>;
  for (const key of ['metadata', 'uuid', 'name', 'color', 'metalness', 'roughness', 'userData']) delete json[key];
  return JSON.stringify(json);
}

function geometrySignature(geometry: THREE.BufferGeometry): string | null {
  if (!geometry.getAttribute('position') || Object.keys(geometry.morphAttributes).length > 0) return null;
  const attributes = Object.keys(geometry.attributes)
    .sort()
    .map((name) => {
      const attribute = geometry.getAttribute(name);
      return `${name}:${attribute.itemSize}:${attribute.normalized}:${attribute.array.constructor.name}`;
    });
  return [geometry.getIndex() ? 'indexed' : 'soup', ...attributes].join(' ');
}

function batchKey(mesh: THREE.Mesh): string | null {
  const kind = mesh as unknown as { isSkinnedMesh?: boolean; isInstancedMesh?: boolean; isBatchedMesh?: boolean };
  if (!mesh.isMesh || kind.isSkinnedMesh || kind.isInstancedMesh || kind.isBatchedMesh) return null;
  if (Array.isArray(mesh.material)) return null;
  // A mirrored mesh would be turned inside out by the batch's single winding order.
  if (mesh.matrixWorld.determinant() < 0) return null;
  const material = materialSignature(mesh.material as THREE.MeshStandardMaterial);
  const geometry = geometrySignature(mesh.geometry);
  return material && geometry ? `${material}|${geometry}|${mesh.renderOrder}` : null;
}

/** three.js numbers materials as they are created and sorts opaque draws by that number. */
function materialOrder(mesh: THREE.Mesh): number {
  return (mesh.material as unknown as { id: number }).id;
}

function visibleInScene(object: THREE.Object3D): boolean {
  for (let node: THREE.Object3D | null = object; node; node = node.parent) if (!node.visible) return false;
  return true;
}

/** Reads each instance's metalness and roughness from a texture in place of the material's one pair. */
function useInstanceFinish(material: THREE.Material, finish: THREE.DataTexture): void {
  material.onBeforeCompile = (shader) => {
    shader.uniforms.batchFinish = { value: finish };
    shader.vertexShader = shader.vertexShader
      .replace('#include <batching_pars_vertex>', `#include <batching_pars_vertex>
uniform sampler2D batchFinish;
flat varying vec2 vFinish;`)
      .replace('#include <batching_vertex>', `#include <batching_vertex>
{
  int finishIndex = int(getIndirectIndex(gl_DrawID));
  int finishWidth = textureSize(batchFinish, 0).x;
  vFinish = texelFetch(batchFinish, ivec2(finishIndex % finishWidth, finishIndex / finishWidth), 0).xy;
}`);
    shader.fragmentShader = shader.fragmentShader
      .replace('void main() {', `flat varying vec2 vFinish;
void main() {`)
      .replace('#include <metalnessmap_fragment>', 'float metalnessFactor = vFinish.x;')
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = vFinish.y;');
  };
  material.customProgramCacheKey = () => 'medis-batch-finish';
}

export class DrawBatcher {
  private readonly batches: THREE.BatchedMesh[] = [];
  private readonly textures: THREE.DataTexture[] = [];
  private readonly entries: Entry[] = [];
  private readonly scene: THREE.Scene;

  constructor(scene: THREE.Scene, root: THREE.Object3D) {
    this.scene = scene;
    root.updateMatrixWorld(true);
    const groups = new Map<string, THREE.Mesh[]>();
    root.traverse((object) => {
      const mesh = object as THREE.Mesh;
      const key = mesh.isMesh ? batchKey(mesh) : null;
      if (key === null) return;
      const group = groups.get(key);
      if (group) group.push(mesh);
      else groups.set(key, [mesh]);
    });
    // Batch materials are created, and so drawn, in the order of their earliest source material.
    const batched = [...groups.values()].filter((meshes) => meshes.length > 1);
    const first = (meshes: THREE.Mesh[]) => Math.min(...meshes.map(materialOrder));
    for (const meshes of batched.sort((a, b) => first(a) - first(b))) this.addBatch(meshes);
  }

  get batchCount(): number {
    return this.batches.length;
  }

  /** Additional vertex and index allocations. The originals remain available for picking. */
  get geometryBytes(): number {
    let bytes = 0;
    for (const { geometry } of this.batches) {
      bytes += geometry.getIndex()?.array.byteLength ?? 0;
      for (const attribute of Object.values(geometry.attributes)) bytes += attribute.array.byteLength;
    }
    return bytes;
  }

  /** Source meshes the batches can draw. */
  get meshCount(): number {
    return this.entries.length;
  }

  sync(): void {
    for (const entry of this.entries) {
      const { mesh, batch, instance } = entry;
      const batched = mesh.material === entry.material;
      if (batched !== entry.batched) {
        mesh.layers.set(batched ? BATCH_SOURCE_LAYER : 0);
        entry.batched = batched;
      }
      const shown = batched && visibleInScene(mesh);
      if (shown !== entry.shown) {
        batch.setVisibleAt(instance, shown);
        entry.shown = shown;
      }
      if (shown && !entry.matrix.equals(mesh.matrixWorld)) {
        entry.matrix.copy(mesh.matrixWorld);
        batch.setMatrixAt(instance, entry.matrix);
      }
    }
  }

  dispose(): void {
    for (const entry of this.entries) entry.mesh.layers.set(0);
    for (const batch of this.batches) {
      this.scene.remove(batch);
      (batch.material as THREE.Material).dispose();
      batch.dispose();
    }
    for (const texture of this.textures) texture.dispose();
    this.textures.length = 0;
    this.entries.length = 0;
    this.batches.length = 0;
  }

  private addBatch(meshes: THREE.Mesh[]): void {
    let vertices = 0;
    let indices = 0;
    for (const mesh of meshes) {
      vertices += mesh.geometry.getAttribute('position').count;
      indices += mesh.geometry.getIndex()?.count ?? 0;
    }
    const material = (meshes[0].material as THREE.MeshStandardMaterial).clone();
    material.color.setRGB(1, 1, 1);
    const side = Math.ceil(Math.sqrt(meshes.length));
    const finish = new Float32Array(side * side * 4);
    const texture = new THREE.DataTexture(finish, side, side, THREE.RGBAFormat, THREE.FloatType);
    texture.needsUpdate = true;
    useInstanceFinish(material, texture);
    this.textures.push(texture);
    const batch = new THREE.BatchedMesh(meshes.length, vertices, Math.max(indices, 1), material);
    batch.name = 'draw-batch';
    batch.renderOrder = meshes[0].renderOrder;
    const order: number[] = [];
    batch.setCustomSort((list) => {
      const items = list as unknown as { index: number; z: number }[];
      items.sort((a, b) => order[a.index] - order[b.index] || a.z - b.z);
    });
    // Its overall bounds are taken at rest and would cull exploded parts; each instance is still culled.
    batch.frustumCulled = false;
    for (const mesh of meshes) {
      const instance = batch.addInstance(batch.addGeometry(mesh.geometry));
      batch.setMatrixAt(instance, mesh.matrixWorld);
      const loaded = mesh.material as THREE.MeshStandardMaterial;
      batch.setColorAt(instance, loaded.color);
      finish.set([loaded.metalness, loaded.roughness], instance * 4);
      batch.setVisibleAt(instance, false);
      order[instance] = materialOrder(mesh);
      this.entries.push({
        mesh,
        material: mesh.material as THREE.Material,
        batch,
        instance,
        matrix: mesh.matrixWorld.clone(),
        batched: false,
        shown: false,
      });
    }
    this.scene.add(batch);
    this.batches.push(batch);
  }
}
