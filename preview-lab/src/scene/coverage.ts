import * as THREE from 'three';

/** A see-through surface thinner than this lets the eye reach what is behind it. */
export const HIDES_FROM_OPACITY = 0.5;

function hides(material: THREE.Material | THREE.Material[]): boolean {
  const list = Array.isArray(material) ? material : [material];
  return list.some((m) => !m.transparent || m.opacity >= HIDES_FROM_OPACITY);
}

/**
 * What a camera far out along `dir` meets first on its way to `point`: a shown, opaque surface that
 * the section cut has not removed. X-ray and ghosted parts are seen through, so they never count.
 * `distance` is how far out from `point` that surface lies. Null: nothing stands in front of it.
 */
export function surfaceAbove(
  raycaster: THREE.Raycaster,
  root: THREE.Object3D,
  point: THREE.Vector3,
  dir: THREE.Vector3,
  reach: number,
  clip: THREE.Plane | null
): { mesh: THREE.Mesh; distance: number } | null {
  // Cast from outside inwards, as a camera looks, so one-sided surfaces count.
  raycaster.set(point.clone().addScaledVector(dir, reach), dir.clone().negate());
  for (const hit of raycaster.intersectObject(root, true)) {
    if (hit.distance > reach) break; // behind the point
    const mesh = hit.object as THREE.Mesh;
    if (!mesh.isMesh || !mesh.visible || !hides(mesh.material)) continue;
    if (clip && clip.distanceToPoint(hit.point) < 0) continue;
    return { mesh, distance: reach - hit.distance };
  }
  return null;
}

/** The part's centre, then points on its own surface, to see whether any of it can be seen. */
export function coverageSamples(centre: THREE.Vector3, meshes: THREE.Mesh[], count: number): THREE.Vector3[] {
  const points = [centre];
  const shown = meshes.filter((mesh) => mesh.visible && mesh.geometry.getAttribute('position'));
  for (let i = 0; i < count - 1 && shown.length > 0; i += 1) {
    const mesh = shown[Math.floor(((i + 0.5) * shown.length) / (count - 1))];
    const position = mesh.geometry.getAttribute('position');
    const vertex = Math.floor(((i + 0.5) * position.count) / (count - 1));
    points.push(new THREE.Vector3().fromBufferAttribute(position, vertex).applyMatrix4(mesh.matrixWorld));
  }
  return points;
}

export interface CoverageResult {
  /** Every sample is behind something that hides it. */
  covered: boolean;
  /** How far out, from the samples, the furthest hiding surface lies. */
  cover: number;
}

/**
 * Whether other parts hide a part, seen along `dir`, found one ray at a time so a caller can give
 * the page back between rays: a ray through a cowling of a hundred thousand triangles takes
 * tens of milliseconds. Covered only if every sample is; the first one that is not ends it.
 */
export class CoverageProbe {
  private readonly raycaster: THREE.Raycaster;
  private readonly root: THREE.Object3D;
  private readonly samples: THREE.Vector3[];
  private readonly dir: THREE.Vector3;
  private readonly reach: number;
  private readonly clip: THREE.Plane | null;
  private readonly targets: ReadonlySet<THREE.Object3D>;
  private next = 0;
  private cover = 0;

  constructor(
    raycaster: THREE.Raycaster,
    root: THREE.Object3D,
    samples: THREE.Vector3[],
    dir: THREE.Vector3,
    reach: number,
    clip: THREE.Plane | null,
    targets: ReadonlySet<THREE.Object3D>
  ) {
    this.raycaster = raycaster;
    this.root = root;
    this.samples = samples;
    this.dir = dir;
    this.reach = reach;
    this.clip = clip;
    this.targets = targets;
  }

  /** Casts the next ray. The answer once it is known, else null: call again. */
  step(): CoverageResult | null {
    const point = this.samples[this.next];
    this.next += 1;
    const first = point ? surfaceAbove(this.raycaster, this.root, point, this.dir, this.reach, this.clip) : null;
    if (!first || this.targets.has(first.mesh)) return { covered: false, cover: this.cover };
    this.cover = Math.max(this.cover, first.distance);
    return this.next >= this.samples.length ? { covered: true, cover: this.cover } : null;
  }
}
