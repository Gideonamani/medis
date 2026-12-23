import * as THREE from 'three';

/**
 * Filled faces on a section cut, by the stencil method. Each cut solid writes its back faces up and
 * its front faces down in the stencil buffer; where the count is not zero, the cut plane runs
 * through material, and one quad on the plane paints it cutaway red.
 */
export const CUT_RED = 0xc62828;

/** Writers in use, so each frame draws only those whose part the plane crosses. */
const writersInUse = new Set<THREE.Mesh>();
const sphere = new THREE.Sphere();

/** Call before a frame, with world matrices current. */
export function cullCaps(plane: THREE.Plane): void {
  for (const writer of writersInUse) {
    const geometry = writer.geometry;
    if (!geometry.boundingSphere) geometry.computeBoundingSphere();
    sphere.copy(geometry.boundingSphere!).applyMatrix4(writer.matrixWorld);
    writer.visible = Boolean(writer.userData.wanted) && plane.intersectsSphere(sphere);
  }
}

export function removeCapWriter(writer: THREE.Mesh): void {
  writersInUse.delete(writer);
  (writer.material as THREE.Material).dispose();
  writer.removeFromParent();
}

/** Writers draw after the opaque model, then the quad; see-through parts blend over both. */
const WRITE_ORDER = 10;

function stencilMaterial(side: THREE.Side, op: THREE.StencilOp, planes: THREE.Plane[]): THREE.MeshBasicMaterial {
  return new THREE.MeshBasicMaterial({
    side,
    colorWrite: false,
    depthWrite: false,
    depthTest: false,
    clippingPlanes: planes,
    stencilWrite: true,
    stencilFunc: THREE.AlwaysStencilFunc,
    stencilFail: op,
    stencilZFail: op,
    stencilZPass: op,
  });
}

export function capWriters(mesh: THREE.Mesh, planes: THREE.Plane[]): THREE.Mesh[] {
  return [
    stencilMaterial(THREE.BackSide, THREE.IncrementWrapStencilOp, planes),
    stencilMaterial(THREE.FrontSide, THREE.DecrementWrapStencilOp, planes),
  ].map((material) => {
    const writer = new THREE.Mesh(mesh.geometry, material);
    writer.name = 'section-cap-writer';
    writer.renderOrder = WRITE_ORDER;
    writer.raycast = () => {};
    mesh.add(writer);
    writersInUse.add(writer);
    return writer;
  });
}

export function capQuad(): THREE.Mesh {
  const material = new THREE.MeshBasicMaterial({
    color: CUT_RED,
    side: THREE.DoubleSide,
    toneMapped: false,
    stencilWrite: true,
    stencilRef: 0,
    stencilFunc: THREE.NotEqualStencilFunc,
    stencilFail: THREE.ZeroStencilOp,
    stencilZFail: THREE.ZeroStencilOp,
    stencilZPass: THREE.ZeroStencilOp,
  });
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), material);
  quad.name = 'section-cap';
  quad.renderOrder = WRITE_ORDER + 1;
  quad.visible = false;
  quad.raycast = () => {};
  quad.onAfterRender = (renderer) => renderer.clearStencil();
  return quad;
}

/**
 * Whether these meshes together enclose a volume: every edge shared by an even number of triangles.
 * An open skin would leave the stencil count wrong and smear red across the cut.
 */
export function isClosed(geometries: readonly THREE.BufferGeometry[], tolerance = 1e-6): boolean {
  const points = new Map<string, number>();
  const edges = new Set<number>();
  for (const geometry of geometries) {
    const position = geometry.getAttribute('position');
    if (!position) return false;
    const ids = new Uint32Array(position.count);
    for (let i = 0; i < position.count; i += 1) {
      const key = `${Math.round(position.getX(i) / tolerance)},${Math.round(position.getY(i) / tolerance)},${Math.round(position.getZ(i) / tolerance)}`;
      let id = points.get(key);
      if (id === undefined) points.set(key, (id = points.size));
      ids[i] = id;
    }
    const index = geometry.getIndex();
    const count = index ? index.count : position.count;
    for (let i = 0; i + 2 < count; i += 3) {
      const corner = [0, 1, 2].map((k) => ids[index ? index.getX(i + k) : i + k]);
      for (let k = 0; k < 3; k += 1) {
        const a = corner[k];
        const b = corner[(k + 1) % 3];
        if (a === b) continue;
        const edge = a < b ? a * 0x4000000 + b : b * 0x4000000 + a;
        if (!edges.delete(edge)) edges.add(edge);
      }
    }
  }
  return points.size > 0 && edges.size === 0;
}
