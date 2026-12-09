import * as THREE from 'three';
import type { VisualizationMode } from '../types/scene-state.ts';
import type { EngineeringHierarchy } from '../types/viewer.ts';

interface BatchBucket {
  key: string;
  batchedMesh: THREE.BatchedMesh;
  pbrMaterial: THREE.MeshStandardMaterial;
  ecoMaterial: THREE.MeshLambertMaterial | THREE.MeshPhongMaterial;
  instanceToMesh: THREE.Mesh[];
  baseSide: THREE.Side;
}

interface BatchRecord {
  bucket: BatchBucket;
  instanceId: number;
  mesh: THREE.Mesh;
  partId: string;
  baseColor: THREE.Color;
  worldCenter: THREE.Vector3;
  worldRadius: number;
  isFastener: boolean;
  isInterior: boolean;
  userVisible: boolean;
  overrideMeshActive: boolean;
  interactionCulled: boolean;
  interiorCulled: boolean;
}

interface CandidateBucketSpec {
  key: string;
  metalness: number;
  roughness: number;
  side: THREE.Side;
  emissiveHex: number;
  indexed: boolean;
  items: Array<{ mesh: THREE.Mesh; partId: string; baseColor: THREE.Color }>;
}

const MAX_VERTICES_PER_BUCKET = 450_000;
const MAX_INDICES_PER_BUCKET = 1_500_000;
const MICRO_FASTENER_NAME_RE =
  /(bolt|screw|stud|nut|washer|camloc|rivet|clamp|pin|shim|keeper|cotter|fastener|plug|bushing|gasket|o_ring|circlip|bnut|bracket_stay|clip)/i;
const EXTERIOR_KEEP_RE =
  /(cowl|livery|placard|landing_light|lamp|firewall|prop|spinner|blade|baffle|tailpipe|nose_cap)/i;
const INTERIOR_ENGINE_RE =
  /(crankshaft|crankcase|piston|conrod|connecting_rod|camshaft|tappet|pushrod|valve|spring|retainer|keeper|rocker|shroud|cylinder_[34]|cyl-[34]|magneto|slick|bendix|starter|mz_6222|alternator|sump|oil_pump|oil_filter|oil_cooler|oil_drain|oil_filler|dipstick|carb|10-5217|31c-15|66224|induction|intake|harness|mount|isolator|battery|solenoid|breather|muffler|riser|accessory)/i;

function quantizeStep(v: number, step = 0.05): number {
  return Math.round(v / step) * step;
}

function geometryAttributeSignature(geo: THREE.BufferGeometry): string | null {
  const keys = Object.keys(geo.attributes).sort();
  if (!keys.includes('position')) return null;
  const parts: string[] = [geo.index ? 'I' : 'N'];
  for (const name of keys) {
    const attr = geo.attributes[name];
    if (!attr) return null;
    const isInterleaved = Boolean((attr as THREE.InterleavedBufferAttribute).isInterleavedBufferAttribute);
    const arrayCtor = isInterleaved
      ? (attr as THREE.InterleavedBufferAttribute).data?.array?.constructor?.name ?? 'Unknown'
      : (attr as THREE.BufferAttribute).array?.constructor?.name ?? 'Unknown';
    parts.push(`${name}:${attr.itemSize}:${arrayCtor}:${attr.normalized ? 1 : 0}`);
  }
  return parts.join('|');
}

function isBatchableMesh(mesh: THREE.Mesh): THREE.MeshStandardMaterial | null {
  if (!mesh.geometry || Array.isArray(mesh.material)) return null;
  const mat = mesh.material as THREE.MeshStandardMaterial;
  if (!mat || !mat.isMaterial) return null;
  // Skip textured or natively transparent materials so they preserve exact visual fidelity.
  if (mat.map || mat.normalMap || mat.roughnessMap || mat.metalnessMap || mat.alphaMap) return null;
  if (mat.transparent || mat.opacity < 0.99) return null;
  // Bucket materials copy only color, metalness, roughness, side and emissive colour, so any
  // other appearance input would be silently dropped. Keep such meshes unbatched (PR #25 review).
  if (!(mat as THREE.MeshStandardMaterial).isMeshStandardMaterial) return null;
  if ((mat as unknown as THREE.MeshPhysicalMaterial).isMeshPhysicalMaterial) return null;
  if (mat.emissiveMap || mat.aoMap || mat.bumpMap || mat.lightMap || mat.displacementMap || mat.envMap) return null;
  if (mat.vertexColors || mat.flatShading || mat.alphaTest > 0) return null;
  if (mat.emissiveIntensity !== 1) return null;
  return mat;
}

/**
 * Packs static CAD meshes sharing material properties into Three.js `BatchedMesh` buckets
 * while preserving 100% independent per-part visibility, highlight, hiding, isolation,
 * raycast picking, live Eco/PBR material switching, interaction-time micro-fastener culling,
 * and cowling-intact enclosed interior culling.
 */
export class RenderBatcher {
  readonly group = new THREE.Group();

  private readonly buckets: BatchBucket[] = [];
  private readonly meshToRecord = new Map<THREE.Mesh, BatchRecord>();
  private readonly batchedMeshToBucket = new Map<THREE.BatchedMesh, BatchBucket>();
  private readonly unbatchedMeshes = new Set<THREE.Mesh>();
  private readonly fastenerRecords: BatchRecord[] = [];
  private readonly interiorRecords: BatchRecord[] = [];
  private readonly cowlingShellPartIds = new Set<string>();

  private readonly modelRadius: number;
  private ecoMode = false;
  private vizMode: VisualizationMode = 'solid';
  private clippingPlanes: THREE.Plane[] = [];
  private isInteractionCullingActive = false;
  private isInteriorCullingActive = false;
  private isAnimationActive = false;
  private lastInteractionCulledCount = 0;
  private lastInteriorCulledCount = 0;

  constructor(root: THREE.Object3D, hierarchy: EngineeringHierarchy, modelRadius: number) {
    this.group.name = '__medis_batched_render_group__';
    this.modelRadius = Math.max(modelRadius, 0.05);

    root.updateMatrixWorld(true);
    const cowlingInfo = this.detectCowlingEnclosure(hierarchy);
    this.buildBuckets(hierarchy, cowlingInfo);
  }

  get bucketCount(): number {
    return this.buckets.length;
  }

  get batchedMeshCount(): number {
    return this.meshToRecord.size;
  }

  get unbatchedCount(): number {
    return this.unbatchedMeshes.size;
  }

  get interactionCulledCount(): number {
    return this.lastInteractionCulledCount;
  }

  get interiorCulledCount(): number {
    return this.lastInteriorCulledCount;
  }

  get hasCowlingEnclosure(): boolean {
    return this.cowlingShellPartIds.size >= 2;
  }

  hasMesh(mesh: THREE.Mesh): boolean {
    return this.meshToRecord.has(mesh);
  }

  /** True when a batched part is shown by the user (not hidden), whatever its render path. */
  isMeshUserVisible(mesh: THREE.Mesh): boolean {
    return this.meshToRecord.get(mesh)?.userVisible ?? false;
  }

  /**
   * Updates a batched mesh's visibility and whether its original THREE.Mesh
   * should take over rendering (for selection glow or per-part translucency).
   */
  setMeshState(mesh: THREE.Mesh, visible: boolean, useOverrideMesh: boolean): boolean {
    const rec = this.meshToRecord.get(mesh);
    if (!rec) return false;

    rec.userVisible = visible;
    rec.overrideMeshActive = useOverrideMesh;
    this.applyRecordVisibility(rec);
    return true;
  }

  /**
   * Swaps all BatchedMesh bucket materials between lightweight Lambert/Phong (Eco)
   * and PBR MeshStandardMaterial (Balanced / HD) in O(buckets) without re-uploading geometry.
   */
  setEcoMaterials(enabled: boolean): void {
    if (this.ecoMode === enabled) return;
    this.ecoMode = enabled;
    this.refreshBucketMaterials();
  }

  setVisualizationMode(mode: VisualizationMode): void {
    if (this.vizMode === mode) return;
    this.vizMode = mode;
    this.refreshBucketMaterials();
  }

  setClippingPlanes(planes: THREE.Plane[]): void {
    const same =
      planes.length === this.clippingPlanes.length &&
      planes.every((pl, i) => pl === this.clippingPlanes[i] || pl.equals(this.clippingPlanes[i]));
    this.clippingPlanes = planes;
    if (same) return;
    this.refreshBucketMaterials();
  }

  /**
   * Synchronizes per-instance world matrices during animation playback so draw calls
   * stay batched even while pistons, valves, propeller, or exploded parts are moving.
   */
  setAnimationActive(active: boolean): void {
    if (this.isAnimationActive === active) return;
    this.isAnimationActive = active;
    for (const bucket of this.buckets) {
      // Disable static per-object frustum culling while parts move far from rest bounds.
      bucket.batchedMesh.perObjectFrustumCulled = !active;
      // The object-level bounding sphere is computed at rest and setMatrixAt never refreshes it,
      // so an exploded part far from rest would cull its whole bucket (PR #25 review).
      bucket.batchedMesh.frustumCulled = !active;
    }
    if (active) {
      this.clearInteractionCulling();
      this.setInteriorCulling(false);
    }
  }

  syncMatricesFromSource(): void {
    for (const rec of this.meshToRecord.values()) {
      rec.bucket.batchedMesh.setMatrixAt(rec.instanceId, rec.mesh.matrixWorld);
    }
    if (!this.isAnimationActive) {
      // Back at rest: refresh the bounds used for object-level culling before it is re-enabled.
      for (const bucket of this.buckets) {
        bucket.batchedMesh.computeBoundingBox();
        bucket.batchedMesh.computeBoundingSphere();
      }
    }
  }

  /**
   * While actively orbiting/pinching, temporarily hides tiny fasteners/hardware whose
   * projected screen-space radius is under `minRadiusPx` (default 4 px).
   */
  updateInteractionCulling(
    camera: THREE.PerspectiveCamera | THREE.OrthographicCamera,
    viewportHeightPx: number,
    minRadiusPx = 4.0
  ): number {
    if (this.isAnimationActive || this.fastenerRecords.length === 0 || viewportHeightPx <= 0) {
      return 0;
    }
    this.isInteractionCullingActive = true;
    const camPos = camera.position;
    const isPersp = (camera as THREE.PerspectiveCamera).isPerspectiveCamera;
    const halfH = viewportHeightPx * 0.5;
    const tanHalfFov = isPersp
      ? Math.tan(THREE.MathUtils.degToRad((camera as THREE.PerspectiveCamera).fov * 0.5))
      : 1;
    const orthoHalfSpan = !isPersp
      ? ((camera as THREE.OrthographicCamera).top - (camera as THREE.OrthographicCamera).bottom) /
        (2 * Math.max((camera as THREE.OrthographicCamera).zoom, 1e-4))
      : 1;

    let culled = 0;
    for (const rec of this.fastenerRecords) {
      if (!rec.userVisible || rec.overrideMeshActive || rec.interiorCulled) {
        if (rec.interactionCulled) {
          rec.interactionCulled = false;
          this.applyRecordVisibility(rec);
        }
        continue;
      }
      let projectedPx: number;
      if (isPersp) {
        const dist = Math.max(camPos.distanceTo(rec.worldCenter), 1e-4);
        projectedPx = (rec.worldRadius / (dist * tanHalfFov)) * halfH;
      } else {
        projectedPx = (rec.worldRadius / Math.max(orthoHalfSpan, 1e-4)) * halfH;
      }
      const shouldCull = projectedPx < minRadiusPx;
      if (rec.interactionCulled !== shouldCull) {
        rec.interactionCulled = shouldCull;
        this.applyRecordVisibility(rec);
      }
      if (shouldCull) culled += 1;
    }
    this.lastInteractionCulledCount = culled;
    return culled;
  }

  clearInteractionCulling(): void {
    if (!this.isInteractionCullingActive && this.lastInteractionCulledCount === 0) return;
    this.isInteractionCullingActive = false;
    for (const rec of this.fastenerRecords) {
      if (rec.interactionCulled) {
        rec.interactionCulled = false;
        this.applyRecordVisibility(rec);
      }
    }
    this.lastInteractionCulledCount = 0;
  }

  /**
   * Evaluates whether the outer cowling enclosure is fully opaque & intact.
   * When intact (solid mode, no clipping, no exploded animation, all outer cowl shells
   * visible and opaque), skips rendering deeply enclosed interior engine parts.
   */
  updateInteriorCulling(params: {
    hiddenPartIds: ReadonlySet<string>;
    translucentPartIds: ReadonlySet<string>;
    isolatedPartIds: ReadonlySet<string> | null;
    vizMode: VisualizationMode;
    hasClipping: boolean;
    hasMovingAnimation: boolean;
  }): number {
    if (this.cowlingShellPartIds.size < 2 || this.interiorRecords.length === 0) {
      this.setInteriorCulling(false);
      return 0;
    }

    let cowlIntact =
      params.vizMode === 'solid' &&
      !params.hasClipping &&
      !params.hasMovingAnimation;

    if (cowlIntact) {
      for (const cowlId of this.cowlingShellPartIds) {
        if (params.hiddenPartIds.has(cowlId) || params.translucentPartIds.has(cowlId)) {
          cowlIntact = false;
          break;
        }
        if (params.isolatedPartIds !== null && !params.isolatedPartIds.has(cowlId)) {
          cowlIntact = false;
          break;
        }
      }
    }

    return this.setInteriorCulling(cowlIntact);
  }

  private setInteriorCulling(enable: boolean): number {
    if (this.isInteriorCullingActive === enable && (!enable || this.lastInteriorCulledCount > 0)) {
      return this.lastInteriorCulledCount;
    }
    this.isInteriorCullingActive = enable;
    let culled = 0;
    for (const rec of this.interiorRecords) {
      const shouldCull = enable && rec.userVisible && !rec.overrideMeshActive;
      if (rec.interiorCulled !== shouldCull) {
        rec.interiorCulled = shouldCull;
        this.applyRecordVisibility(rec);
      }
      if (shouldCull) culled += 1;
    }
    this.lastInteriorCulledCount = culled;
    return culled;
  }

  /**
   * Raycasts against batched instances plus any active override/unbatched meshes,
   * returning the nearest visible, non-clipped original `THREE.Mesh`.
   */
  pickMesh(
    raycaster: THREE.Raycaster,
    sectionPlane: THREE.Plane | null
  ): THREE.Mesh | null {
    const targets: THREE.Object3D[] = [];
    for (const bucket of this.buckets) {
      targets.push(bucket.batchedMesh);
    }
    for (const rec of this.meshToRecord.values()) {
      if (rec.userVisible && rec.overrideMeshActive && rec.mesh.visible) {
        targets.push(rec.mesh);
      }
    }
    for (const mesh of this.unbatchedMeshes) {
      if (mesh.visible) targets.push(mesh);
    }

    const hits = raycaster.intersectObjects(targets, false);
    for (const hit of hits) {
      if (sectionPlane && sectionPlane.distanceToPoint(hit.point) < 0) continue;

      const batched = hit.object as THREE.BatchedMesh;
      if (batched.isBatchedMesh) {
        const bucket = this.batchedMeshToBucket.get(batched);
        const batchId = hit.batchId;
        if (bucket && typeof batchId === 'number') {
          const orig = bucket.instanceToMesh[batchId];
          if (orig) return orig;
        }
        continue;
      }

      const mesh = hit.object as THREE.Mesh;
      if (mesh.isMesh && mesh.visible) {
        return mesh;
      }
    }
    return null;
  }

  dispose(): void {
    for (const bucket of this.buckets) {
      bucket.batchedMesh.dispose();
      bucket.pbrMaterial.dispose();
      bucket.ecoMaterial.dispose();
    }
    this.buckets.length = 0;
    this.meshToRecord.clear();
    this.batchedMeshToBucket.clear();
    this.unbatchedMeshes.clear();
    this.fastenerRecords.length = 0;
    this.interiorRecords.length = 0;
    this.cowlingShellPartIds.clear();
    this.group.clear();
  }

  private applyRecordVisibility(rec: BatchRecord): void {
    const showInBatch =
      rec.userVisible &&
      !rec.overrideMeshActive &&
      !rec.interactionCulled &&
      !rec.interiorCulled;
    rec.bucket.batchedMesh.setVisibleAt(rec.instanceId, showInBatch);
    rec.mesh.visible = rec.userVisible && rec.overrideMeshActive;
  }

  private refreshBucketMaterials(): void {
    const hasClipping = this.clippingPlanes.length > 0;
    const isXray = this.vizMode === 'xray';
    const isWire = this.vizMode === 'wireframe';

    for (const bucket of this.buckets) {
      const mat = this.ecoMode ? bucket.ecoMaterial : bucket.pbrMaterial;
      mat.clippingPlanes = hasClipping ? this.clippingPlanes : null;
      mat.clipShadows = hasClipping;
      mat.side = hasClipping ? THREE.DoubleSide : bucket.baseSide;
      mat.wireframe = isWire;
      mat.transparent = isXray;
      mat.opacity = isXray ? 0.16 : 1.0;
      mat.depthWrite = !isXray;
      mat.needsUpdate = true;
      bucket.batchedMesh.material = mat;
      bucket.batchedMesh.renderOrder = isXray ? 1 : 0;
    }
  }

  private detectCowlingEnclosure(hierarchy: EngineeringHierarchy): {
    cowlBox: THREE.Box3 | null;
    frontInletCutoffX: number;
    bellyCutoffY: number;
  } {
    let hasUpper = false;
    let hasLower = false;
    const cowlBox = new THREE.Box3();
    const tmpBox = new THREE.Box3();
    const tmpSize = new THREE.Vector3();

    for (const part of hierarchy.parts.values()) {
      const lowerId = part.id.toLowerCase();
      const isUpper = /upper_cowl|cowl.*upper/.test(lowerId) && !/(screw|stud|channel|stiffener|lip|placard)/.test(lowerId);
      const isLower = /lower_cowl|cowl.*lower/.test(lowerId) && !/(screw|stud|channel|stiffener|lip|placard|exit)/.test(lowerId);
      if (!isUpper && !isLower) continue;

      tmpBox.makeEmpty();
      for (const m of part.meshes) tmpBox.expandByObject(m);
      if (tmpBox.isEmpty()) continue;
      tmpBox.getSize(tmpSize);
      if (tmpSize.length() < this.modelRadius * 0.35) continue;

      this.cowlingShellPartIds.add(part.id);
      cowlBox.union(tmpBox);
      if (isUpper) hasUpper = true;
      if (isLower) hasLower = true;
    }

    if (!hasUpper || !hasLower || cowlBox.isEmpty()) {
      this.cowlingShellPartIds.clear();
      return { cowlBox: null, frontInletCutoffX: -Infinity, bellyCutoffY: -Infinity };
    }

    const xSpan = cowlBox.max.x - cowlBox.min.x;
    const ySpan = cowlBox.max.y - cowlBox.min.y;
    // Keep front 24% of cowling interior visible through nose cooling inlets and bottom 6% visible at cooling exit lip.
    return {
      cowlBox,
      frontInletCutoffX: cowlBox.max.x - xSpan * 0.24,
      bellyCutoffY: cowlBox.min.y + ySpan * 0.06,
    };
  }

  private buildBuckets(
    hierarchy: EngineeringHierarchy,
    cowlingInfo: { cowlBox: THREE.Box3 | null; frontInletCutoffX: number; bellyCutoffY: number }
  ): void {
    const groups = new Map<string, CandidateBucketSpec>();

    for (const part of hierarchy.parts.values()) {
      for (const mesh of part.meshes) {
        const mat = isBatchableMesh(mesh);
        const attrSig = mat ? geometryAttributeSignature(mesh.geometry) : null;
        if (!mat || !attrSig) {
          this.unbatchedMeshes.add(mesh);
          continue;
        }

        const metalness = quantizeStep(typeof mat.metalness === 'number' ? mat.metalness : 0);
        const roughness = quantizeStep(typeof mat.roughness === 'number' ? mat.roughness : 0.5);
        const side = mat.side ?? THREE.FrontSide;
        const emissiveHex = mat.emissive ? mat.emissive.getHex() : 0x000000;
        const baseColor = mat.color ? mat.color.clone() : new THREE.Color(0xffffff);
        const key = `${attrSig}|m=${metalness.toFixed(2)}|r=${roughness.toFixed(2)}|s=${side}|e=${emissiveHex}`;

        let spec = groups.get(key);
        if (!spec) {
          spec = {
            key,
            metalness,
            roughness,
            side,
            emissiveHex,
            indexed: Boolean(mesh.geometry.index),
            items: [],
          };
          groups.set(key, spec);
        }
        spec.items.push({ mesh, partId: part.id, baseColor });
      }
    }

    const tmpBox = new THREE.Box3();
    const tmpSphere = new THREE.Sphere();

    for (const spec of groups.values()) {
      // Split large material groups into chunks <= MAX_VERTICES_PER_BUCKET to stay mobile-RAM-friendly.
      const chunks: Array<{
        items: CandidateBucketSpec['items'];
        uniqueGeos: THREE.BufferGeometry[];
        totalVerts: number;
        totalIndices: number;
      }> = [];

      let curItems: CandidateBucketSpec['items'] = [];
      let curGeoSet = new Set<THREE.BufferGeometry>();
      let curVerts = 0;
      let curIndices = 0;

      for (const item of spec.items) {
        const geo = item.mesh.geometry;
        const alreadyInChunk = curGeoSet.has(geo);
        const vCount = geo.attributes.position.count;
        const iCount = geo.index ? geo.index.count : 0;

        if (
          curItems.length > 0 &&
          !alreadyInChunk &&
          (curVerts + vCount > MAX_VERTICES_PER_BUCKET ||
            (spec.indexed && curIndices + iCount > MAX_INDICES_PER_BUCKET))
        ) {
          chunks.push({
            items: curItems,
            uniqueGeos: Array.from(curGeoSet),
            totalVerts: curVerts,
            totalIndices: curIndices,
          });
          curItems = [];
          curGeoSet = new Set();
          curVerts = 0;
          curIndices = 0;
        }

        curItems.push(item);
        if (!curGeoSet.has(geo)) {
          curGeoSet.add(geo);
          curVerts += vCount;
          curIndices += iCount;
        }
      }
      if (curItems.length > 0) {
        chunks.push({
          items: curItems,
          uniqueGeos: Array.from(curGeoSet),
          totalVerts: curVerts,
          totalIndices: curIndices,
        });
      }

      for (let chunkIdx = 0; chunkIdx < chunks.length; chunkIdx += 1) {
        const chunk = chunks[chunkIdx];
        const pbrMaterial = new THREE.MeshStandardMaterial({
          color: 0xffffff,
          metalness: spec.metalness,
          roughness: spec.roughness,
          side: spec.side,
          emissive: new THREE.Color(spec.emissiveHex),
        });

        const ecoMaterial =
          spec.metalness >= 0.45
            ? new THREE.MeshPhongMaterial({
                color: 0xffffff,
                shininess: Math.round(Math.max(12, (1 - spec.roughness) * 90)),
                specular: new THREE.Color(0x94a3b8),
                side: spec.side,
                emissive: new THREE.Color(spec.emissiveHex),
              })
            : new THREE.MeshLambertMaterial({
                color: 0xffffff,
                side: spec.side,
                emissive: new THREE.Color(spec.emissiveHex),
              });

        const batchedMesh = new THREE.BatchedMesh(
          chunk.items.length,
          Math.max(1, chunk.totalVerts),
          spec.indexed ? Math.max(1, chunk.totalIndices) : 0,
          pbrMaterial
        );
        batchedMesh.name = `batch_${this.buckets.length}_${chunkIdx}`;
        batchedMesh.perObjectFrustumCulled = true;
        batchedMesh.sortObjects = false;

        const geoIdMap = new Map<THREE.BufferGeometry, number>();
        let buildFailed = false;

        try {
          for (const geo of chunk.uniqueGeos) {
            geoIdMap.set(geo, batchedMesh.addGeometry(geo));
          }
        } catch {
          buildFailed = true;
        }

        if (buildFailed) {
          batchedMesh.dispose();
          pbrMaterial.dispose();
          ecoMaterial.dispose();
          for (const item of chunk.items) {
            this.unbatchedMeshes.add(item.mesh);
          }
          continue;
        }

        const bucket: BatchBucket = {
          key: `${spec.key}#${chunkIdx}`,
          batchedMesh,
          pbrMaterial,
          ecoMaterial,
          instanceToMesh: [],
          baseSide: spec.side,
        };

        for (const item of chunk.items) {
          const geoId = geoIdMap.get(item.mesh.geometry)!;
          const instanceId = batchedMesh.addInstance(geoId);
          batchedMesh.setMatrixAt(instanceId, item.mesh.matrixWorld);
          batchedMesh.setColorAt(instanceId, item.baseColor);
          batchedMesh.setVisibleAt(instanceId, true);
          bucket.instanceToMesh[instanceId] = item.mesh;

          // Hide original mesh so it is not double-rendered (kept in scene graph for hierarchy & animation).
          item.mesh.visible = false;

          tmpBox.setFromObject(item.mesh);
          tmpBox.getBoundingSphere(tmpSphere);
          const worldCenter = tmpSphere.center.clone();
          const worldRadius = Math.max(tmpSphere.radius, 1e-4);

          const isFastener =
            MICRO_FASTENER_NAME_RE.test(item.partId) || worldRadius < this.modelRadius * 0.032;

          let isInterior = false;
          if (
            cowlingInfo.cowlBox &&
            !this.cowlingShellPartIds.has(item.partId) &&
            !EXTERIOR_KEEP_RE.test(item.partId) &&
            INTERIOR_ENGINE_RE.test(item.partId) &&
            !tmpBox.isEmpty()
          ) {
            const cb = cowlingInfo.cowlBox;
            const enclosedInBox =
              tmpBox.min.x >= cb.min.x &&
              tmpBox.max.x <= cowlingInfo.frontInletCutoffX &&
              tmpBox.min.y >= cowlingInfo.bellyCutoffY &&
              tmpBox.max.y <= cb.max.y &&
              tmpBox.min.z >= cb.min.z &&
              tmpBox.max.z <= cb.max.z;
            if (enclosedInBox) {
              isInterior = true;
            }
          }

          const record: BatchRecord = {
            bucket,
            instanceId,
            mesh: item.mesh,
            partId: item.partId,
            baseColor: item.baseColor,
            worldCenter,
            worldRadius,
            isFastener,
            isInterior,
            userVisible: true,
            overrideMeshActive: false,
            interactionCulled: false,
            interiorCulled: false,
          };

          this.meshToRecord.set(item.mesh, record);
          if (isFastener) this.fastenerRecords.push(record);
          if (isInterior) this.interiorRecords.push(record);
        }

        batchedMesh.computeBoundingBox();
        batchedMesh.computeBoundingSphere();

        this.buckets.push(bucket);
        this.batchedMeshToBucket.set(batchedMesh, bucket);
        this.group.add(batchedMesh);
      }
    }
  }
}
