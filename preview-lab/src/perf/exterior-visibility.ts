import * as THREE from 'three';

/**
 * Exterior potentially-visible set (issue #29, flag `cull=1`).
 *
 * Principle: from-region visibility (Teller & Séquin 1991; "PVS"). Render a per-mesh ID buffer
 * from many viewpoints on shells *outside* the model's bounding box and record which meshes ever
 * cover a pixel. A mesh never seen from outside (an engine fully enclosed by a closed cowling) can
 * be skipped while the model is in its intact state: every mesh shown, every material opaque and
 * solid, no section cut, no clip posed, and the camera outside the bounding box.
 *
 * Model-agnostic: no part names or engine-specific rules. Computed progressively in idle frames.
 * Sampling is conservative in practice but not a proof, so it is verified by pixel-diffing full vs
 * culled renders from random exterior views (see scripts in issue #29 / rendering-research.md).
 */

const ID_SIZE = 160;
const DIRECTIONS = 64;

function fibonacciDirections(n: number): THREE.Vector3[] {
  const out: THREE.Vector3[] = [];
  const golden = Math.PI * (3 - Math.sqrt(5));
  for (let i = 0; i < n; i += 1) {
    const y = 1 - (2 * (i + 0.5)) / n;
    const r = Math.sqrt(1 - y * y);
    const th = golden * i;
    out.push(new THREE.Vector3(Math.cos(th) * r, y, Math.sin(th) * r));
  }
  return out;
}

interface Viewpoint {
  pos: THREE.Vector3;
  fov: number;
}

export class ExteriorVisibility {
  readonly meshes: THREE.Mesh[] = [];
  readonly seen = new Set<THREE.Mesh>();
  private readonly views: Viewpoint[] = [];
  private next = 0;
  private readonly target: THREE.WebGLRenderTarget;
  private readonly idMaterials: THREE.MeshBasicMaterial[] = [];
  private readonly camera = new THREE.PerspectiveCamera(100, 1, 0.01, 10);
  private readonly pixels = new Uint8Array(ID_SIZE * ID_SIZE * 4);
  private readonly center = new THREE.Vector3();
  private readonly bounds: THREE.Box3;
  private culledApplied = false;

  constructor(
    private readonly renderer: THREE.WebGLRenderer,
    private readonly root: THREE.Object3D,
    bounds: THREE.Box3
  ) {
    this.bounds = bounds.clone();
    bounds.getCenter(this.center);
    const radius = Math.max(bounds.getSize(new THREE.Vector3()).length() / 2, 1e-3);

    root.traverse((o) => {
      const m = o as THREE.Mesh;
      if (m.isMesh) this.meshes.push(m);
    });
    this.meshes.forEach((_, i) => {
      const id = i + 1;
      const mat = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide, toneMapped: false });
      mat.color.setRGB(((id >> 16) & 255) / 255, ((id >> 8) & 255) / 255, (id & 255) / 255, THREE.LinearSRGBColorSpace);
      this.idMaterials.push(mat);
    });

    // Viewpoints: just outside the box along each direction (wide FOV, to see into inlets and gaps),
    // a mid shell and the default framing distance.
    const ray = new THREE.Ray();
    const hit = new THREE.Vector3();
    for (const dir of fibonacciDirections(DIRECTIONS)) {
      ray.set(this.center.clone().addScaledVector(dir, radius * 4), dir.clone().negate());
      const surface = ray.intersectBox(this.bounds, hit) ? hit.clone() : this.center.clone().addScaledVector(dir, radius);
      this.views.push({ pos: surface.addScaledVector(dir, radius * 0.03), fov: 130 });
      this.views.push({ pos: this.center.clone().addScaledVector(dir, radius * 1.4), fov: 90 });
      this.views.push({ pos: this.center.clone().addScaledVector(dir, radius * 2.6), fov: 60 });
    }
    this.camera.near = radius * 0.002;
    this.camera.far = radius * 10;

    this.target = new THREE.WebGLRenderTarget(ID_SIZE, ID_SIZE, {
      depthBuffer: true,
      type: THREE.UnsignedByteType,
      format: THREE.RGBAFormat,
    });
  }

  get ready(): boolean {
    return this.next >= this.views.length;
  }

  get progress(): number {
    return this.next / this.views.length;
  }

  get culledCount(): number {
    return this.ready ? this.meshes.length - this.seen.size : 0;
  }

  /** Renders up to `count` viewpoints. Returns true when the set is complete. */
  step(count = 1): boolean {
    if (this.ready) return true;
    const r = this.renderer;
    const prevTarget = r.getRenderTarget();
    const prevClear = r.getClearColor(new THREE.Color());
    const prevAlpha = r.getClearAlpha();
    const prevLocalClip = r.localClippingEnabled;
    const saved = this.meshes.map((m) => ({ mat: m.material, vis: m.visible, mask: m.layers.mask }));

    this.meshes.forEach((m, i) => {
      m.material = this.idMaterials[i];
      m.visible = true;
      m.layers.set(0);
    });
    r.localClippingEnabled = false;
    r.setRenderTarget(this.target);
    r.setClearColor(0x000000, 1);

    for (let k = 0; k < count && !this.ready; k += 1) {
      const v = this.views[this.next];
      this.next += 1;
      this.camera.fov = v.fov;
      this.camera.updateProjectionMatrix();
      this.camera.position.copy(v.pos);
      this.camera.lookAt(this.center);
      this.camera.updateMatrixWorld();
      r.clear();
      r.render(this.root, this.camera);
      r.readRenderTargetPixels(this.target, 0, 0, ID_SIZE, ID_SIZE, this.pixels);
      const px = this.pixels;
      for (let p = 0; p < px.length; p += 4) {
        const id = (px[p] << 16) | (px[p + 1] << 8) | px[p + 2];
        if (id > 0 && id <= this.meshes.length) this.seen.add(this.meshes[id - 1]);
      }
    }

    this.meshes.forEach((m, i) => {
      m.material = saved[i].mat;
      m.visible = saved[i].vis;
      m.layers.mask = saved[i].mask;
    });
    r.setRenderTarget(prevTarget);
    r.setClearColor(prevClear, prevAlpha);
    r.localClippingEnabled = prevLocalClip;
    return this.ready;
  }

  /** True when skipping unseen meshes cannot change the image (see class comment). */
  isIntact(camera: THREE.Camera, sectionActive: boolean, clipActive: boolean): boolean {
    if (sectionActive || clipActive) return false;
    if (this.bounds.containsPoint(camera.position)) return false;
    for (const m of this.meshes) {
      if (!m.visible) return false;
      const mats = Array.isArray(m.material) ? m.material : [m.material];
      for (const mat of mats) {
        if (mat.transparent || mat.opacity < 1 || (mat as THREE.MeshStandardMaterial).wireframe) return false;
        if (mat.clippingPlanes && mat.clippingPlanes.length > 0) return false;
      }
    }
    return true;
  }

  /** Moves unseen meshes off the camera's layer (and back). Cheap when the state is unchanged. */
  apply(cull: boolean): void {
    const want = cull && this.ready;
    if (want === this.culledApplied) return;
    this.culledApplied = want;
    for (const m of this.meshes) {
      if (this.seen.has(m)) continue;
      if (want) m.layers.set(1);
      else m.layers.set(0);
    }
  }

  dispose(): void {
    this.apply(false);
    this.target.dispose();
    for (const m of this.idMaterials) m.dispose();
  }
}
