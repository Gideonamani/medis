import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import type {
  AnimationPlaybackState,
  ProjectionMode,
  SectionPlaneState,
} from '../types/scene-state.ts';
import type {
  AssetVariant,
  EngineeringHierarchy,
  PerformanceDiagnostics,
  PresetViewId,
  QualityTier,
} from '../types/viewer.ts';
import { disposeObject3D } from '../assets/model-loader.ts';
import { RenderBatcher } from './render-batcher.ts';

export interface SceneManagerOptions {
  container: HTMLElement;
  onDiagnostics?: (diag: PerformanceDiagnostics) => void;
  onCameraSettled?: () => void;
  onAnimationTime?: (time: number, duration: number) => void;
  onQualityAutoDowngraded?: (from: QualityTier, to: QualityTier, avgFrameMs: number) => void;
}

export interface ModelLoadStats {
  transferBytes: number;
  decodedBytes: number;
  loadTimeMs: number;
  fromCache: boolean;
  assetVariant: AssetVariant;
}

interface CameraTransition {
  startPos: THREE.Vector3;
  endPos: THREE.Vector3;
  startTarget: THREE.Vector3;
  endTarget: THREE.Vector3;
  startTime: number;
  durationMs: number;
}

interface QualityPreset {
  restMaxDpr: number;
  interactDpr: number;
  ecoMaterials: boolean;
  twoLightRig: boolean;
  cullRadiusPx: number;
}

const QUALITY_PRESETS: Record<QualityTier, QualityPreset> = {
  eco: {
    restMaxDpr: 1.25,
    interactDpr: 0.75,
    ecoMaterials: true,
    twoLightRig: true,
    cullRadiusPx: 4.5,
  },
  balanced: {
    restMaxDpr: 1.5,
    interactDpr: 0.85,
    ecoMaterials: false,
    twoLightRig: false,
    cullRadiusPx: 4.0,
  },
  hd: {
    restMaxDpr: 2.0,
    interactDpr: 0.85,
    ecoMaterials: false,
    twoLightRig: false,
    cullRadiusPx: 3.5,
  },
};

const AUTO_DOWNGRADE_FRAME_MS = 50;
const MAX_COUNTED_FRAME_INTERVAL_MS = 500;
const AUTO_DOWNGRADE_MIN_SAMPLES = 6;
const AUTO_DOWNGRADE_COOLDOWN_MS = 2000;

export function detectInitialQualityTier(): QualityTier {
  if (typeof window === 'undefined') return 'hd';
  const isTouch = 'ontouchstart' in window || navigator.maxTouchPoints > 0;
  const isNarrow = window.innerWidth <= 820;
  const cores = typeof navigator !== 'undefined' ? navigator.hardwareConcurrency ?? 4 : 4;
  const mem =
    typeof navigator !== 'undefined'
      ? (navigator as Navigator & { deviceMemory?: number }).deviceMemory ?? 4
      : 4;

  if ((isTouch || isNarrow) && (cores <= 6 || mem <= 6 || isNarrow)) {
    return 'eco';
  }
  if (isTouch) {
    return 'balanced';
  }
  return 'hd';
}

/**
 * Manages the Three.js WebGLRenderer, adaptive Eco/Balanced/HD quality tiers,
 * dynamic interaction resolution scaling, BatchedMesh static draw-call packing,
 * interaction-time micro-hardware culling, dual Perspective/Orthographic cameras,
 * OrbitControls, on-demand rendering loop, clipping plane, animation playback,
 * raycast picking, screenshots, and accurate active-interaction FPS diagnostics.
 */
export class SceneManager {
  readonly container: HTMLElement;
  readonly renderer: THREE.WebGLRenderer;
  readonly scene: THREE.Scene;

  private perspCamera: THREE.PerspectiveCamera;
  private orthoCamera: THREE.OrthographicCamera;
  private activeCamera: THREE.PerspectiveCamera | THREE.OrthographicCamera;
  private projection: ProjectionMode = 'perspective';

  readonly controls: OrbitControls;
  private readonly raycaster = new THREE.Raycaster();
  private readonly pointerNdc = new THREE.Vector2();

  private modelRoot: THREE.Object3D | null = null;
  private renderBatcher: RenderBatcher | null = null;
  private modelBounds = new THREE.Box3();
  private modelCenter = new THREE.Vector3();
  private modelRadius = 1;

  private hemiLight!: THREE.HemisphereLight;
  private keyLight!: THREE.DirectionalLight;
  private fillLight!: THREE.DirectionalLight;
  private rimLight!: THREE.DirectionalLight;

  private mixer: THREE.AnimationMixer | null = null;
  private clips = new Map<string, THREE.AnimationClip>();
  private activeAction: THREE.AnimationAction | null = null;
  private activeClipName: string | null = null;
  private isPlayingAnimation = false;
  private isReversedAnimation = false;

  private sectionPlane = new THREE.Plane(new THREE.Vector3(1, 0, 0), 0);
  private sectionState: SectionPlaneState = { axis: 'none', position: 0, inverted: false };
  private gridHelper: THREE.GridHelper | null = null;

  // Quality & dynamic resolution scaling state
  private qualityTier: QualityTier = detectInitialQualityTier();
  private readonly msaaEnabled: boolean;
  private userPinnedQuality = false;
  private autoDowngraded = false;
  private lastDowngradeAt = 0;
  private isInteracting = false;
  private restoreDprTimer: number | null = null;
  private lastInteractCullUpdate = 0;

  private rafId: number | null = null;
  private needsRender = true;
  private lastFrameTime = performance.now();
  private transition: CameraTransition | null = null;

  // Active-interaction FPS & frame-time diagnostics (never diluted by idle sleep)
  /** True when the previous tick requested the next RAF, so the gap to this frame is a real frame interval. */
  private scheduledFramePreviousTick = false;
  private lastActiveRenderTimestamp = 0;
  private readonly activeFrameIntervals: number[] = [];
  private activeFps = 0;
  private avgFrameTimeMs = 0;
  private lastRenderTimeMs = 0;
  private isIdle = true;
  private lastDiagEmit = 0;

  private lastLoadStats: ModelLoadStats = {
    transferBytes: 0,
    decodedBytes: 0,
    loadTimeMs: 0,
    fromCache: false,
    assetVariant: 'hd',
  };
  private cachedMeshCount = 0;
  private cachedTriangleCount = 0;
  private cachedTextureCount = 0;
  private cachedGeometryCount = 0;
  private cachedEstimatedGpuMb = 0;

  private readonly resizeObserver: ResizeObserver;
  private readonly options: SceneManagerOptions;

  constructor(options: SceneManagerOptions) {
    this.options = options;
    this.container = options.container;

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0xedf1f6);

    const width = Math.max(1, this.container.clientWidth);
    const height = Math.max(1, this.container.clientHeight);
    const aspect = width / height;

    this.perspCamera = new THREE.PerspectiveCamera(38, aspect, 0.01, 5000);
    this.orthoCamera = new THREE.OrthographicCamera(-aspect, aspect, 1, -1, -5000, 5000);
    this.activeCamera = this.perspCamera;

    // Eco disables MSAA at WebGL context creation to eliminate mobile tile-memory resolve overhead.
    this.msaaEnabled = this.qualityTier !== 'eco';
    this.renderer = new THREE.WebGLRenderer({
      antialias: this.msaaEnabled,
      alpha: false,
      powerPreference: 'high-performance',
      preserveDrawingBuffer: false,
    });
    this.renderer.setSize(width, height, false);
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.toneMappingExposure = 1.08;
    this.renderer.localClippingEnabled = true;

    const canvas = this.renderer.domElement;
    canvas.style.width = '100%';
    canvas.style.height = '100%';
    canvas.style.display = 'block';
    canvas.style.touchAction = 'none';
    this.container.appendChild(canvas);

    this.controls = new OrbitControls(this.activeCamera, canvas);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.08;
    this.controls.rotateSpeed = 0.85;
    this.controls.panSpeed = 0.85;
    this.controls.zoomSpeed = 1.0;
    this.controls.screenSpacePanning = true;
    this.controls.mouseButtons = {
      LEFT: THREE.MOUSE.ROTATE,
      MIDDLE: THREE.MOUSE.DOLLY,
      RIGHT: THREE.MOUSE.PAN,
    };
    this.controls.touches = {
      ONE: THREE.TOUCH.ROTATE,
      TWO: THREE.TOUCH.DOLLY_PAN,
    };

    this.controls.addEventListener('start', () => {
      this.beginInteractionPerformanceMode();
    });
    this.controls.addEventListener('change', () => {
      if (this.isInteracting) {
        const now = performance.now();
        if (now - this.lastInteractCullUpdate >= 140) {
          this.lastInteractCullUpdate = now;
          this.refreshInteractionCulling();
        }
      }
      this.requestRender();
    });
    this.controls.addEventListener('end', () => {
      this.scheduleEndInteractionPerformanceMode();
      this.options.onCameraSettled?.();
    });

    this.setupLighting();
    this.applyQualityTierSettings();

    this.resizeObserver = new ResizeObserver(() => this.handleResize());
    this.resizeObserver.observe(this.container);

    this.requestRender();
  }

  get canvas(): HTMLCanvasElement {
    return this.renderer.domElement;
  }

  get projectionMode(): ProjectionMode {
    return this.projection;
  }

  get currentQualityTier(): QualityTier {
    return this.qualityTier;
  }

  get currentSectionState(): SectionPlaneState {
    return { ...this.sectionState };
  }

  get batcher(): RenderBatcher | null {
    return this.renderBatcher;
  }

  setQualityTier(tier: QualityTier, userSelected = true): void {
    if (userSelected) {
      this.userPinnedQuality = true;
    }
    if (this.qualityTier === tier) {
      this.options.onDiagnostics?.(this.getDiagnostics());
      return;
    }
    this.qualityTier = tier;
    this.activeFrameIntervals.length = 0;
    this.applyQualityTierSettings();
    this.requestRender();
    this.options.onDiagnostics?.(this.getDiagnostics());
  }

  setBackgroundTheme(dark: boolean): void {
    this.scene.background = new THREE.Color(dark ? 0x0f172a : 0xedf1f6);
    if (this.gridHelper) {
      this.scene.remove(this.gridHelper);
      this.gridHelper.dispose();
      this.createFloorGrid(dark);
    }
    this.requestRender();
  }

  setModel(
    root: THREE.Object3D,
    animations: THREE.AnimationClip[],
    hierarchy: EngineeringHierarchy,
    loadStats: ModelLoadStats,
    defaultView?: { azimuthDeg?: number; elevationDeg?: number; distanceScale?: number }
  ): RenderBatcher {
    this.clearModel();

    this.modelRoot = root;
    this.scene.add(root);

    // Compute exact model bounding box & framing metrics.
    root.updateMatrixWorld(true);
    this.modelBounds.setFromObject(root);
    const sphere = new THREE.Sphere();
    this.modelBounds.getBoundingSphere(sphere);
    this.modelCenter.copy(sphere.center);
    this.modelRadius = Math.max(sphere.radius, 0.05);

    // Tighter near/far ratio (10,000:1 vs 40,000:1) improves mobile depth precision on thin propeller tips.
    this.perspCamera.near = Math.max(this.modelRadius * 0.005, 0.005);
    this.perspCamera.far = Math.max(this.modelRadius * 50, 100);
    this.perspCamera.updateProjectionMatrix();

    this.orthoCamera.near = -this.modelRadius * 40;
    this.orthoCamera.far = this.modelRadius * 40;
    this.orthoCamera.updateProjectionMatrix();

    this.controls.minDistance = this.modelRadius * 0.15;
    this.controls.maxDistance = this.modelRadius * 12;

    this.createFloorGrid(false);

    // Build static BatchedMesh buckets & culling metadata before first render.
    const batcher = new RenderBatcher(root, hierarchy, this.modelRadius);
    batcher.setEcoMaterials(QUALITY_PRESETS[this.qualityTier].ecoMaterials);
    this.renderBatcher = batcher;
    this.scene.add(batcher.group);

    // Prepare animations.
    this.clips.clear();
    if (animations.length > 0) {
      this.mixer = new THREE.AnimationMixer(root);
      for (const clip of animations) {
        this.clips.set(clip.name, clip);
      }
    }

    // Measure static geometry stats for diagnostics.
    this.lastLoadStats = loadStats;
    this.computeStaticGeometryStats(root);

    // Reset active FPS rolling window for the freshly loaded model.
    this.activeFrameIntervals.length = 0;
    this.activeFps = 0;
    this.avgFrameTimeMs = 0;

    // Frame model with default engineering isometric angle.
    const az = ((defaultView?.azimuthDeg ?? 38) * Math.PI) / 180;
    const el = ((defaultView?.elevationDeg ?? 22) * Math.PI) / 180;
    const dist = this.modelRadius * (defaultView?.distanceScale ?? 2.6);
    const pos = new THREE.Vector3(
      this.modelCenter.x + dist * Math.cos(el) * Math.cos(az),
      this.modelCenter.y + dist * Math.sin(el),
      this.modelCenter.z + dist * Math.cos(el) * Math.sin(az)
    );
    this.setCameraPose(pos, this.modelCenter, false);
    this.requestRender();
    return batcher;
  }

  clearModel(): void {
    this.stopAnimation();
    if (this.mixer) {
      this.mixer.stopAllAction();
      this.mixer = null;
    }
    this.clips.clear();
    this.activeAction = null;
    this.activeClipName = null;

    if (this.renderBatcher) {
      this.scene.remove(this.renderBatcher.group);
      this.renderBatcher.dispose();
      this.renderBatcher = null;
    }
    if (this.modelRoot) {
      this.scene.remove(this.modelRoot);
      disposeObject3D(this.modelRoot);
      this.modelRoot = null;
    }
    if (this.gridHelper) {
      this.scene.remove(this.gridHelper);
      this.gridHelper.dispose();
      this.gridHelper = null;
    }
    this.requestRender();
  }

  setProjection(mode: ProjectionMode): void {
    if (this.projection === mode) return;
    const prevPos = this.activeCamera.position.clone();
    const target = this.controls.target.clone();
    const dist = prevPos.distanceTo(target);

    this.projection = mode;
    if (mode === 'orthographic') {
      const aspect = Math.max(1, this.container.clientWidth) / Math.max(1, this.container.clientHeight);
      const halfH = dist * Math.tan(THREE.MathUtils.degToRad(this.perspCamera.fov * 0.5));
      this.orthoCamera.left = -halfH * aspect;
      this.orthoCamera.right = halfH * aspect;
      this.orthoCamera.top = halfH;
      this.orthoCamera.bottom = -halfH;
      this.orthoCamera.zoom = 1;
      this.orthoCamera.position.copy(prevPos);
      this.orthoCamera.lookAt(target);
      this.orthoCamera.updateProjectionMatrix();
      this.activeCamera = this.orthoCamera;
    } else {
      const halfH = (this.orthoCamera.top - this.orthoCamera.bottom) / (2 * this.orthoCamera.zoom);
      const newDist = Math.max(
        this.controls.minDistance,
        halfH / Math.tan(THREE.MathUtils.degToRad(this.perspCamera.fov * 0.5))
      );
      const dir = prevPos.sub(target).normalize();
      this.perspCamera.position.copy(target).addScaledVector(dir, newDist);
      this.perspCamera.lookAt(target);
      this.perspCamera.updateProjectionMatrix();
      this.activeCamera = this.perspCamera;
    }

    this.controls.object = this.activeCamera;
    this.controls.target.copy(target);
    this.controls.update();
    this.requestRender();
  }

  applyPresetView(preset: PresetViewId, animate = true): void {
    const dist = this.modelRadius * 2.55;
    const c = this.modelCenter;
    let dir: THREE.Vector3;

    switch (preset) {
      case 'front':
        dir = new THREE.Vector3(1, 0.04, 0);
        break;
      case 'rear':
        dir = new THREE.Vector3(-1, 0.04, 0);
        break;
      case 'top':
        dir = new THREE.Vector3(0.02, 1, 0.02);
        break;
      case 'bottom':
        dir = new THREE.Vector3(0.02, -1, 0.02);
        break;
      case 'port':
        dir = new THREE.Vector3(0, 0.06, -1);
        break;
      case 'starboard':
        dir = new THREE.Vector3(0, 0.06, 1);
        break;
      case 'iso':
      default:
        dir = new THREE.Vector3(0.75, 0.42, 0.65);
        break;
    }

    dir.normalize();
    const pos = c.clone().addScaledVector(dir, dist);
    this.setCameraPose(pos, c, animate);
  }

  fitToView(animate = true): void {
    if (!this.modelRoot) return;
    const dir = this.activeCamera.position.clone().sub(this.controls.target);
    if (dir.lengthSq() < 1e-6) dir.set(0.75, 0.42, 0.65);
    dir.normalize();
    const pos = this.modelCenter.clone().addScaledVector(dir, this.modelRadius * 2.55);
    this.setCameraPose(pos, this.modelCenter, animate);
  }

  focusOnMeshes(meshes: THREE.Mesh[], animate = true): void {
    if (meshes.length === 0) return;
    const box = new THREE.Box3();
    for (const m of meshes) {
      const batched = this.renderBatcher?.hasMesh(m) ?? false;
      if (batched ? this.renderBatcher!.isMeshUserVisible(m) : m.visible) {
        box.expandByObject(m);
      }
    }
    if (box.isEmpty()) return;

    const sphere = new THREE.Sphere();
    box.getBoundingSphere(sphere);
    const radius = Math.max(sphere.radius, this.modelRadius * 0.06);
    const dir = this.activeCamera.position.clone().sub(this.controls.target);
    if (dir.lengthSq() < 1e-6) dir.set(0.75, 0.42, 0.65);
    dir.normalize();

    const dist = Math.max(radius * 3.0, this.controls.minDistance * 1.15);
    const pos = sphere.center.clone().addScaledVector(dir, dist);
    this.setCameraPose(pos, sphere.center, animate);
  }

  setCameraPose(pos: THREE.Vector3, target: THREE.Vector3, animate = false): void {
    if (!animate) {
      this.transition = null;
      this.activeCamera.position.copy(pos);
      this.controls.target.copy(target);
      if (this.projection === 'orthographic') {
        this.syncOrthoFrustumToDistance(pos.distanceTo(target));
      }
      this.controls.update();
      this.requestRender();
      return;
    }

    this.transition = {
      startPos: this.activeCamera.position.clone(),
      endPos: pos.clone(),
      startTarget: this.controls.target.clone(),
      endTarget: target.clone(),
      startTime: performance.now(),
      durationMs: 360,
    };
    this.requestRender();
  }

  getCameraState(): { pos: [number, number, number]; target: [number, number, number]; projection: ProjectionMode } {
    const p = this.activeCamera.position;
    const t = this.controls.target;
    return {
      pos: [p.x, p.y, p.z],
      target: [t.x, t.y, t.z],
      projection: this.projection,
    };
  }

  /**
   * Raycasts at viewport client coordinates and returns the nearest VISIBLE mesh hit.
   * Works seamlessly with BatchedMesh (`hit.batchId` -> original mesh) and clipping planes.
   */
  pickMeshAt(clientX: number, clientY: number): THREE.Mesh | null {
    if (!this.modelRoot) return null;
    const rect = this.renderer.domElement.getBoundingClientRect();
    if (rect.width === 0 || rect.height === 0) return null;

    this.pointerNdc.x = ((clientX - rect.left) / rect.width) * 2 - 1;
    this.pointerNdc.y = -((clientY - rect.top) / rect.height) * 2 + 1;

    this.raycaster.setFromCamera(this.pointerNdc, this.activeCamera);
    const clipPlane = this.sectionState.axis !== 'none' ? this.sectionPlane : null;

    if (this.renderBatcher) {
      return this.renderBatcher.pickMesh(this.raycaster, clipPlane);
    }

    const hits = this.raycaster.intersectObject(this.modelRoot, true);
    for (const hit of hits) {
      const mesh = hit.object as THREE.Mesh;
      if (!mesh.isMesh || !mesh.visible) continue;
      if (clipPlane && clipPlane.distanceToPoint(hit.point) < 0) continue;
      return mesh;
    }
    return null;
  }

  updateSectionPlane(next: SectionPlaneState): THREE.Plane[] {
    this.sectionState = { ...next };
    if (next.axis === 'none' || this.modelBounds.isEmpty()) {
      this.requestRender();
      return [];
    }

    const normal = new THREE.Vector3(
      next.axis === 'x' ? 1 : 0,
      next.axis === 'y' ? 1 : 0,
      next.axis === 'z' ? 1 : 0
    );
    if (next.inverted) normal.negate();

    const minVal = this.modelBounds.min[next.axis];
    const maxVal = this.modelBounds.max[next.axis];
    const t = (next.position + 1) * 0.5;
    const coord = THREE.MathUtils.lerp(minVal, maxVal, t);

    const pointOnPlane = this.modelCenter.clone();
    pointOnPlane[next.axis] = coord;
    this.sectionPlane.setFromNormalAndCoplanarPoint(normal, pointOnPlane);
    this.requestRender();
    return [this.sectionPlane];
  }

  // --- Animation playback ---

  selectClip(clipName: string, reversed = false): { duration: number } | null {
    if (!this.mixer) return null;
    const clip = this.clips.get(clipName);
    if (!clip) return null;

    if (this.activeAction) {
      this.activeAction.stop();
    }
    const action = this.mixer.clipAction(clip);
    action.reset();
    action.clampWhenFinished = true;
    action.loop = THREE.LoopRepeat;
    action.timeScale = reversed ? -1 : 1;
    action.time = reversed ? clip.duration : 0;
    action.play();
    action.paused = !this.isPlayingAnimation;

    this.activeAction = action;
    this.activeClipName = clipName;
    this.isReversedAnimation = reversed;

    this.renderBatcher?.setAnimationActive(true);
    this.mixer.update(0);
    this.syncBatchedAnimationMatrices();
    this.requestRender();
    return { duration: clip.duration };
  }

  setAnimationPlaying(playing: boolean): void {
    this.isPlayingAnimation = playing;
    if (this.activeAction) {
      this.activeAction.paused = !playing;
      if (playing && !this.activeAction.isRunning()) {
        this.activeAction.play();
      }
    }
    this.requestRender();
  }

  seekAnimation(timeSec: number): void {
    if (!this.mixer || !this.activeAction) return;
    const dur = this.activeAction.getClip().duration;
    const clamped = Math.max(0, Math.min(dur, timeSec));
    this.activeAction.time = clamped;
    this.activeAction.paused = true;
    this.mixer.update(0);
    this.syncBatchedAnimationMatrices();
    this.activeAction.paused = !this.isPlayingAnimation;
    this.options.onAnimationTime?.(clamped, dur);
    this.requestRender();
  }

  stopAnimation(): void {
    this.isPlayingAnimation = false;
    if (this.activeAction) {
      this.activeAction.stop();
      this.activeAction = null;
    }
    this.activeClipName = null;
    if (this.renderBatcher) {
      this.renderBatcher.setAnimationActive(false);
      this.syncBatchedAnimationMatrices();
    }
    this.requestRender();
  }

  getAnimationState(): AnimationPlaybackState | null {
    if (!this.activeAction || !this.activeClipName) return null;
    return {
      clip: this.activeClipName,
      time: this.activeAction.time,
      playing: this.isPlayingAnimation,
      reversed: this.isReversedAnimation,
    };
  }

  /** Renders one synchronous frame and captures a PNG data URL (zero persistent drawing-buffer overhead). */
  captureScreenshot(): string {
    this.renderer.render(this.scene, this.activeCamera);
    return this.renderer.domElement.toDataURL('image/png');
  }

  getDiagnostics(): PerformanceDiagnostics {
    const info = this.renderer.info;
    return {
      fileTransferBytes: this.lastLoadStats.transferBytes,
      fileDecodedBytes: this.lastLoadStats.decodedBytes,
      loadTimeMs: this.lastLoadStats.loadTimeMs,
      fromCache: this.lastLoadStats.fromCache,
      assetVariant: this.lastLoadStats.assetVariant,
      meshCount: this.cachedMeshCount,
      triangleCount: this.cachedTriangleCount,
      drawCalls: info.render.calls,
      batchedBuckets: this.renderBatcher?.bucketCount ?? 0,
      interactionCulledCount: this.renderBatcher?.interactionCulledCount ?? 0,
      interiorCulledCount: this.renderBatcher?.interiorCulledCount ?? 0,
      fps: this.activeFps,
      frameTimeMs: Number(this.avgFrameTimeMs.toFixed(1)),
      renderTimeMs: Number(this.lastRenderTimeMs.toFixed(1)),
      isIdle: this.isIdle,
      textureCount: this.cachedTextureCount,
      geometryCount: this.cachedGeometryCount,
      estimatedGpuMb: this.cachedEstimatedGpuMb,
      pixelRatio: this.renderer.getPixelRatio(),
      msaaEnabled: this.msaaEnabled,
      qualityTier: this.qualityTier,
      autoDowngraded: this.autoDowngraded,
    };
  }

  requestRender(): void {
    this.needsRender = true;
    if (this.rafId === null) {
      this.lastFrameTime = performance.now();
      this.rafId = requestAnimationFrame(this.tick);
    }
  }

  dispose(): void {
    if (this.rafId !== null) {
      cancelAnimationFrame(this.rafId);
      this.rafId = null;
    }
    if (this.restoreDprTimer !== null) {
      window.clearTimeout(this.restoreDprTimer);
      this.restoreDprTimer = null;
    }
    this.resizeObserver.disconnect();
    this.clearModel();
    this.controls.dispose();
    this.renderer.dispose();
    this.renderer.domElement.remove();
  }

  private beginInteractionPerformanceMode(): void {
    if (this.restoreDprTimer !== null) {
      window.clearTimeout(this.restoreDprTimer);
      this.restoreDprTimer = null;
    }
    if (!this.isInteracting) {
      this.isInteracting = true;
      this.applyActivePixelRatio();
      this.refreshInteractionCulling();
      this.requestRender();
    }
  }

  private scheduleEndInteractionPerformanceMode(): void {
    if (this.restoreDprTimer !== null) {
      window.clearTimeout(this.restoreDprTimer);
    }
    // Brief debounce keeps rapid multi-stroke touch gestures from thrashing DPR.
    this.restoreDprTimer = window.setTimeout(() => {
      this.restoreDprTimer = null;
      this.isInteracting = false;
      this.applyActivePixelRatio();
      this.renderBatcher?.clearInteractionCulling();
      this.requestRender();
    }, 110);
  }

  private refreshInteractionCulling(): void {
    if (!this.renderBatcher) return;
    const preset = QUALITY_PRESETS[this.qualityTier];
    this.renderBatcher.updateInteractionCulling(
      this.activeCamera,
      this.container.clientHeight,
      preset.cullRadiusPx
    );
  }

  private applyQualityTierSettings(): void {
    const preset = QUALITY_PRESETS[this.qualityTier];
    this.applyActivePixelRatio();

    // 2-light rig in Eco mode cuts fragment lighting ALU by ~50% while maintaining bright clarity.
    if (preset.twoLightRig) {
      this.hemiLight.intensity = 1.38;
      this.keyLight.intensity = 1.55;
      this.fillLight.visible = false;
      this.rimLight.visible = false;
      this.renderer.toneMapping = THREE.NoToneMapping;
    } else {
      this.hemiLight.intensity = 1.15;
      this.keyLight.intensity = 1.45;
      this.fillLight.visible = true;
      this.rimLight.visible = true;
      this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    }

    this.renderBatcher?.setEcoMaterials(preset.ecoMaterials);
  }

  private applyActivePixelRatio(): void {
    const nativeDpr = typeof window !== 'undefined' ? window.devicePixelRatio || 1 : 1;
    const preset = QUALITY_PRESETS[this.qualityTier];
    const targetDpr = this.isInteracting
      ? Math.min(nativeDpr, preset.interactDpr)
      : Math.min(nativeDpr, preset.restMaxDpr);

    if (Math.abs(this.renderer.getPixelRatio() - targetDpr) > 0.01) {
      this.renderer.setPixelRatio(targetDpr);
    }
  }

  private syncBatchedAnimationMatrices(): void {
    if (!this.modelRoot || !this.renderBatcher) return;
    this.modelRoot.updateMatrixWorld(true);
    this.renderBatcher.syncMatricesFromSource();
  }

  private maybeAutoDowngradeQuality(now: number): void {
    if (this.userPinnedQuality || this.qualityTier === 'eco') return;
    if (this.activeFrameIntervals.length < AUTO_DOWNGRADE_MIN_SAMPLES) return;
    if (now - this.lastDowngradeAt < AUTO_DOWNGRADE_COOLDOWN_MS) return;

    if (this.avgFrameTimeMs > AUTO_DOWNGRADE_FRAME_MS) {
      const prev = this.qualityTier;
      const next: QualityTier = prev === 'hd' ? 'balanced' : 'eco';
      const triggerMs = this.avgFrameTimeMs;
      this.qualityTier = next;
      this.autoDowngraded = true;
      this.lastDowngradeAt = now;
      this.activeFrameIntervals.length = 0;
      this.applyQualityTierSettings();
      this.options.onQualityAutoDowngraded?.(prev, next, Math.round(triggerMs));
    }
  }

  private tick = (now: number): void => {
    this.rafId = null;
    const dt = Math.min((now - this.lastFrameTime) / 1000, 0.1);
    this.lastFrameTime = now;

    let keepGoing = false;

    // 1. Camera transition interpolation.
    if (this.transition) {
      const t = Math.min(1, (now - this.transition.startTime) / this.transition.durationMs);
      const eased = 1 - Math.pow(1 - t, 3);
      this.activeCamera.position.lerpVectors(this.transition.startPos, this.transition.endPos, eased);
      this.controls.target.lerpVectors(this.transition.startTarget, this.transition.endTarget, eased);
      if (this.projection === 'orthographic') {
        this.syncOrthoFrustumToDistance(this.activeCamera.position.distanceTo(this.controls.target));
      }
      if (t >= 1) {
        this.transition = null;
      } else {
        keepGoing = true;
      }
      this.needsRender = true;
    }

    // 2. OrbitControls damping.
    const moved = this.controls.update();
    if (moved) {
      keepGoing = true;
      this.needsRender = true;
    }

    // 3. Animation playback.
    if (this.mixer && this.isPlayingAnimation && this.activeAction) {
      this.mixer.update(dt);
      this.syncBatchedAnimationMatrices();
      const dur = this.activeAction.getClip().duration;
      this.options.onAnimationTime?.(this.activeAction.time, dur);
      keepGoing = true;
      this.needsRender = true;
    }

    // 4. Render frame only if dirty (on-demand rendering saves mobile battery).
    if (this.needsRender) {
      this.needsRender = false;
      const renderStart = performance.now();
      this.renderer.render(this.scene, this.activeCamera);
      this.lastRenderTimeMs = performance.now() - renderStart;

      // Record strictly active-interaction frame intervals (ignore idle sleep gaps).
      // Count only back-to-back RAF frames: a pause while a finger or button is held still
      // stops the RAF loop, and that gap is not render cost (PR #25 review).
      if (this.scheduledFramePreviousTick && this.lastActiveRenderTimestamp > 0) {
        const frameInterval = now - this.lastActiveRenderTimestamp;
        if (frameInterval > 1 && frameInterval < MAX_COUNTED_FRAME_INTERVAL_MS) {
          this.activeFrameIntervals.push(frameInterval);
          if (this.activeFrameIntervals.length > 20) {
            this.activeFrameIntervals.shift();
          }
          const sum = this.activeFrameIntervals.reduce((a, b) => a + b, 0);
          this.avgFrameTimeMs = sum / this.activeFrameIntervals.length;
          this.activeFps = Math.min(240, Math.round(1000 / this.avgFrameTimeMs));
          this.maybeAutoDowngradeQuality(now);
        }
      }
      this.lastActiveRenderTimestamp = now;

      if (now - this.lastDiagEmit >= 250) {
        this.lastDiagEmit = now;
        this.isIdle = !keepGoing;
        this.options.onDiagnostics?.(this.getDiagnostics());
      }
    }

    const activeNext = keepGoing || this.needsRender || this.isInteracting;
    this.isIdle = !activeNext;

    this.scheduledFramePreviousTick = keepGoing || this.needsRender;
    if (keepGoing || this.needsRender) {
      this.rafId = requestAnimationFrame(this.tick);
    } else {
      // Emit a fresh snapshot when settling so draw calls, DPR, & last active FPS are up to date.
      this.options.onDiagnostics?.(this.getDiagnostics());
    }
  };

  private handleResize(): void {
    const width = Math.max(1, this.container.clientWidth);
    const height = Math.max(1, this.container.clientHeight);
    const aspect = width / height;

    this.perspCamera.aspect = aspect;
    this.perspCamera.updateProjectionMatrix();

    if (this.projection === 'orthographic') {
      const halfH = (this.orthoCamera.top - this.orthoCamera.bottom) / 2;
      this.orthoCamera.left = -halfH * aspect;
      this.orthoCamera.right = halfH * aspect;
      this.orthoCamera.updateProjectionMatrix();
    }

    this.renderer.setSize(width, height, false);
    this.requestRender();
  }

  private syncOrthoFrustumToDistance(dist: number): void {
    const aspect = Math.max(1, this.container.clientWidth) / Math.max(1, this.container.clientHeight);
    const halfH = dist * Math.tan(THREE.MathUtils.degToRad(this.perspCamera.fov * 0.5));
    this.orthoCamera.left = -halfH * aspect;
    this.orthoCamera.right = halfH * aspect;
    this.orthoCamera.top = halfH;
    this.orthoCamera.bottom = -halfH;
    this.orthoCamera.zoom = 1;
    this.orthoCamera.updateProjectionMatrix();
  }

  private setupLighting(): void {
    this.hemiLight = new THREE.HemisphereLight(0xffffff, 0x94a3b8, 1.15);
    this.hemiLight.position.set(0, 10, 0);
    this.scene.add(this.hemiLight);

    this.keyLight = new THREE.DirectionalLight(0xfffcf5, 1.45);
    this.keyLight.position.set(6, 10, 8);
    this.scene.add(this.keyLight);

    this.fillLight = new THREE.DirectionalLight(0xdbeafe, 0.72);
    this.fillLight.position.set(-8, 4, -6);
    this.scene.add(this.fillLight);

    this.rimLight = new THREE.DirectionalLight(0xf1f5f9, 0.55);
    this.rimLight.position.set(0, -6, 6);
    this.scene.add(this.rimLight);
  }

  private createFloorGrid(dark: boolean): void {
    if (this.modelBounds.isEmpty()) return;
    const size = this.modelRadius * 4.2;
    const grid = new THREE.GridHelper(
      size,
      18,
      dark ? 0x334155 : 0xcbd5e1,
      dark ? 0x1e293b : 0xdce4ee
    );
    grid.position.set(
      this.modelCenter.x,
      this.modelBounds.min.y - this.modelRadius * 0.04,
      this.modelCenter.z
    );
    this.gridHelper = grid;
    this.scene.add(grid);
  }

  private computeStaticGeometryStats(root: THREE.Object3D): void {
    let meshCount = 0;
    let triangleCount = 0;
    let gpuBytes = 0;
    const geos = new Set<THREE.BufferGeometry>();
    const texs = new Set<THREE.Texture>();

    root.traverse((obj) => {
      const mesh = obj as THREE.Mesh;
      if (!mesh.isMesh) return;
      meshCount += 1;
      const geo = mesh.geometry;
      if (geo) {
        const idx = geo.getIndex();
        const pos = geo.getAttribute('position');
        triangleCount += Math.round((idx ? idx.count : pos ? pos.count : 0) / 3);
        if (!geos.has(geo)) {
          geos.add(geo);
          if (idx) gpuBytes += idx.array.byteLength;
          for (const attr of Object.values(geo.attributes)) {
            gpuBytes += attr.array.byteLength;
          }
        }
      }
      const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
      for (const mat of mats) {
        if (!mat) continue;
        for (const v of Object.values(mat)) {
          if (v && typeof v === 'object' && (v as THREE.Texture).isTexture && !texs.has(v as THREE.Texture)) {
            texs.add(v as THREE.Texture);
            const img = (v as THREE.Texture).image as { width?: number; height?: number } | undefined;
            if (img?.width && img?.height) {
              gpuBytes += img.width * img.height * 4;
            }
          }
        }
      }
    });

    this.cachedMeshCount = meshCount;
    this.cachedTriangleCount = triangleCount;
    this.cachedGeometryCount = geos.size;
    this.cachedTextureCount = texs.size;
    this.cachedEstimatedGpuMb = Number((gpuBytes / 1048576).toFixed(2));
  }
}
