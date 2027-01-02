import { advanceStage, type StageLoop } from './stage-loop.ts';
import { SurfacePings } from './surface-pings.ts';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import type {
  AnimationPlaybackState,
  ProjectionMode,
  SectionPlaneState,
} from '../types/scene-state.ts';
import type { PerformanceDiagnostics, PresetViewId } from '../types/viewer.ts';
import { disposeObject3D } from '../assets/model-loader.ts';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { currentRenderFlags, type RenderFlags } from '../perf/flags.ts';
import { runBenchmark, type BenchMotion, type BenchResult, type MotionRole } from '../perf/benchmark.ts';
import { StillRefiner } from '../perf/still-refiner.ts';
import { FrameLoop } from '../perf/frame-loop.ts';
import { StagedTask } from '../perf/staged-task.ts';
import { CoverageProbe, coverageSamples } from './coverage.ts';
import { timeBasedDampingFactor } from '../perf/damping.ts';
import { easeInOut, orbitBetween } from './camera-glide.ts';
import { sharedFramingScale } from './shared-framing.ts';
import { isDarkTheme, themeColor } from '../ui/theme.ts';
import { BATCH_SOURCE_LAYER, DrawBatcher } from './draw-batcher.ts';
import { nearPlane } from './near-plane.ts';
import { capQuad, cullCaps } from './section-caps.ts';
import { HELD_LAYER, partPicture, visibleShare } from './part-pass.ts';
import { reduceMotion } from '../ui/preferences.ts';
import {
  FLOW_PATTERN_CODE,
  flowStyleKey,
  parseFlowStyle,
  parseStageIndices,
  stageEmphasisTarget,
} from './flow-helpers.ts';

interface FlowHelperTrack {
  clip: string;
  stageIndices: number[] | null;
  emphasisUniform: { value: number } | null;
  material: THREE.MeshBasicMaterial;
  baseOpacity: number;
  baseTransparent: boolean;
  baseDepthWrite: boolean;
  current: number;
  target: number;
}

export interface SceneManagerOptions {
  container: HTMLElement;
  /**
   * A larger element around `container` for the canvas to cover, so `setHeld` can draw a part
   * outside the stage. The view still fills only `container`, which also takes the pointer; the
   * rest of the canvas is clear and lets touches through.
   */
  surface?: HTMLElement;
  onDiagnostics?: (diag: PerformanceDiagnostics) => void;
  onCameraSettled?: () => void;
  onAnimationTime?: (time: number, duration: number) => void;
  onRender?: () => void;
}

interface CameraTransition {
  startPos: THREE.Vector3;
  endPos: THREE.Vector3;
  startTarget: THREE.Vector3;
  endTarget: THREE.Vector3;
  startZoom?: number;
  endZoom?: number;
  startTime: number;
  durationMs: number;
  /** Go round the model, slow at both ends, instead of straight across. */
  glide?: boolean;
  /** Made by Focus mode, so turning Focus mode off can stop it. */
  focus?: boolean;
}

function detectQualityTier(stable = false): { tier: 'high' | 'balanced' | 'mobile-eco'; maxDpr: number } {
  const isTouch =
    typeof window !== 'undefined' &&
    ('ontouchstart' in window || navigator.maxTouchPoints > 0);
  // tier=stable (issue #29): Brave randomises hardwareConcurrency and deviceMemory per session,
  // so the same phone landed on different tiers. Decide by input type only.
  if (stable) {
    return isTouch ? { tier: 'balanced', maxDpr: 1.75 } : { tier: 'high', maxDpr: 2 };
  }
  const cores = typeof navigator !== 'undefined' ? navigator.hardwareConcurrency ?? 4 : 4;
  const mem =
    typeof navigator !== 'undefined'
      ? (navigator as Navigator & { deviceMemory?: number }).deviceMemory ?? 4
      : 4;

  if (isTouch && (cores <= 4 || mem <= 4)) {
    return { tier: 'mobile-eco', maxDpr: 1.5 };
  }
  if (isTouch) {
    return { tier: 'balanced', maxDpr: 1.75 };
  }
  return { tier: 'high', maxDpr: 2 };
}

/**
 * Manages the Three.js WebGLRenderer, neutral engineering lighting, dual
 * Perspective/Orthographic cameras, OrbitControls, on-demand rendering loop,
 * clipping plane, animation playback, raycast picking, screenshots, and live diagnostics.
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
  private modelBounds = new THREE.Box3();
  private modelCenter = new THREE.Vector3();
  private modelRadius = 1;

  private mixer: THREE.AnimationMixer | null = null;
  private clips = new Map<string, THREE.AnimationClip>();
  private stageLoop: StageLoop | null = null;
  /** The part in the student's hand, and the materials its meshes were wearing. */
  private readonly held = new Map<THREE.Mesh, THREE.Material | THREE.Material[]>();

  setStageLoop(window: StageLoop | null): void {
    this.stageLoop = window;
  }

  private activeAction: THREE.AnimationAction | null = null;
  private activeClipName: string | null = null;
  private isPlayingAnimation = false;
  private isReversedAnimation = false;

  private readonly cap = capQuad();
  private sectionPlane = new THREE.Plane(new THREE.Vector3(1, 0, 0), 0);
  private sectionState: SectionPlaneState = { axis: 'none', position: 0, inverted: false };
  private gridHelper: THREE.GridHelper | null = null;
  private floorGridWanted = true;

  readonly flags: RenderFlags = currentRenderFlags();
  private qualityInfo = detectQualityTier(this.flags.tier === 'stable');
  private refiner: StillRefiner | null = null;
  /** Draw-call batching, when the `batch` flag is on. */
  private batcher: DrawBatcher | null = null;
  private refinerSuspended = false;
  private seeThrough = false;
  /** Draw calls of the last scene render (the refiner's output pass is 1 call and must not count). */
  private lastSceneCalls = 0;
  private benchActive = false;
  private readonly flowTimeUniform = { value: 0 };
  private flowHelpers: FlowHelperTrack[] = [];
  private clipsWithStageTags = new Set<string>();
  private activeMotionStage: number | null = null;
  private readonly loop = new FrameLoop(
    (now) => this.tick(now),
    // Do not mix clocks: rAF timestamps can be earlier than performance.now() taken on waking,
    // which made dt negative and the time-based damping factor negative (camera flew off, #29).
    () => {
      this.lastFrameTime = -1;
    }
  );
  private needsRender = true;
  /** rAF timestamp of the previous tick; -1 after an idle wake-up (first tick then uses 1/60 s). */
  private lastFrameTime = -1;
  private transition: CameraTransition | null = null;
  /** Working out where Focus mode should go, a ray per frame. */
  private readonly focusTask = new StagedTask(
    (turn) => requestAnimationFrame(turn),
    (handle) => cancelAnimationFrame(handle)
  );

  // Performance metrics tracking
  private frameCounter = 0;
  private fpsWindowStart = performance.now();
  private currentFps = 0;
  private lastLoadStats = { transferBytes: 0, decodedBytes: 0, loadTimeMs: 0 };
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
    this.scene.background = themeColor('surface-base', 0x082028);
    // Runs for every render (frames, refinement, screenshots), after matrices are updated.
    this.scene.onBeforeRender = (_renderer, _scene, camera) => {
      if (camera === this.perspCamera) this.moveNearPlane();
      this.batcher?.sync();
      // After the batcher, which puts a mesh wearing another material back on the ordinary layer.
      for (const mesh of this.held.keys()) mesh.layers.set(HELD_LAYER);
      if (this.cap.visible) cullCaps(this.sectionPlane);
    };
    // Batched source meshes sit on their own layer and must still be tappable.
    this.raycaster.layers.enable(BATCH_SOURCE_LAYER);

    const width = Math.max(1, this.container.clientWidth);
    const height = Math.max(1, this.container.clientHeight);
    const aspect = width / height;

    this.perspCamera = new THREE.PerspectiveCamera(38, aspect, 0.01, 5000);
    this.orthoCamera = new THREE.OrthographicCamera(-aspect, aspect, 1, -1, -5000, 5000);
    this.activeCamera = this.perspCamera;

    // Experiment flags (issue #29) override the tier defaults only when set in the URL.
    this.renderer = new THREE.WebGLRenderer({
      // With a surface there is no refining at rest, so edges are always smoothed here.
      antialias: this.flags.aa ?? (Boolean(options.surface) || this.qualityInfo.tier !== 'mobile-eco'),
      alpha: Boolean(options.surface),
      powerPreference: 'high-performance',
      preserveDrawingBuffer: false,
      stencil: true, // filled section faces
      ...(this.flags.prec ? { precision: this.flags.prec } : {}),
    });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, this.flags.dpr ?? this.qualityInfo.maxDpr));
    this.sizeCanvas();
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.08;
    this.renderer.localClippingEnabled = true;
    this.scene.add(this.cap);
    // Asking for each new shader's log makes the driver finish it there and then. Add
    // `?shaderlog=1` to the address to turn it back on when a shader fails to build.
    this.renderer.debug.checkShaderErrors = this.flags.shaderlog;

    const canvas = this.renderer.domElement;
    canvas.style.width = '100%';
    canvas.style.height = '100%';
    canvas.style.display = 'block';
    if (options.surface) {
      canvas.classList.add('scene-surface');
      this.container.style.touchAction = 'none';
      options.surface.appendChild(canvas);
    } else {
      canvas.style.touchAction = 'none';
      this.container.appendChild(canvas);
    }

    this.controls = new OrbitControls(this.activeCamera, options.surface ? this.container : canvas);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.08;
    this.controls.rotateSpeed = 0.85;
    this.controls.panSpeed = 0.85;
    this.controls.zoomSpeed = 1.0;
    this.controls.enablePan = true;
    this.controls.screenSpacePanning = true;
    this.controls.mouseButtons = {
      LEFT: THREE.MOUSE.ROTATE,
      MIDDLE: THREE.MOUSE.PAN,
      RIGHT: THREE.MOUSE.PAN,
    };
    this.controls.touches = {
      ONE: THREE.TOUCH.ROTATE,
      TWO: THREE.TOUCH.DOLLY_PAN,
    };

    this.controls.addEventListener('change', () => {
      this.requestRender();
    });
    // Taking hold of the view ends any move in progress.
    this.controls.addEventListener('start', () => {
      this.transition = null;
      this.focusTask.cancel();
    });
    this.controls.addEventListener('end', () => {
      this.options.onCameraSettled?.();
    });

    this.setupLighting();
    if (this.flags.env) this.setupEnvironment();
    if (this.flags.still && !options.surface && StillRefiner.isSupported(this.renderer)) this.refiner = new StillRefiner(this.renderer, 8);
    if (!this.flags.glass) document.documentElement.classList.add('medis-no-glass');

    this.resizeObserver = new ResizeObserver(() => this.handleResize());
    this.resizeObserver.observe(this.container);
    if (options.surface) this.resizeObserver.observe(options.surface);

    this.requestRender();
  }

  get canvas(): HTMLCanvasElement {
    return this.renderer.domElement;
  }

  get projectionMode(): ProjectionMode {
    return this.projection;
  }

  get currentSectionState(): SectionPlaneState {
    return { ...this.sectionState };
  }

  setBackgroundTheme(dark: boolean): void {
    // The theme's own backdrop, or the opposite neutral when the viewer's backdrop button asks for it.
    this.scene.background =
      dark === isDarkTheme()
        ? themeColor('surface-base', 0x082028)
        : new THREE.Color(dark ? 0x0f172a : 0xedf1f6);
    if (this.gridHelper) {
      const wasVisible = this.gridHelper.visible;
      this.scene.remove(this.gridHelper);
      this.gridHelper.dispose();
      this.createFloorGrid(dark);
      if (this.gridHelper) this.gridHelper.visible = wasVisible;
    }
    this.requestRender();
  }

  setBackgroundColor(hex: number): void {
    this.scene.background = new THREE.Color(hex);
    this.requestRender();
  }

  /** Holds for the models loaded afterwards too. */
  setFloorGridVisible(visible: boolean): void {
    this.floorGridWanted = visible;
    if (this.gridHelper) {
      this.gridHelper.visible = visible;
    }
    this.requestRender();
  }

  /**
   * Suspends StillRefiner temporal jitter (used in Technical Line mode on touch devices
   * so 1px WebGL EdgesGeometry ink lines stay crisp without sub-pixel averaging fade).
   */
  setRefinerSuspended(suspended: boolean): void {
    this.refinerSuspended = suspended;
    this.requestRender();
  }

  /**
   * Refining at rest blends in linear light, unlike a moving frame, which turns see-through
   * surfaces milky once the view stops. It is held off while any are on screen.
   */
  setSeeThrough(on: boolean): void {
    if (on === this.seeThrough) return;
    this.seeThrough = on;
    this.requestRender();
  }

  setModel(
    root: THREE.Object3D,
    animations: THREE.AnimationClip[],
    loadStats: { transferBytes: number; decodedBytes: number; loadTimeMs: number },
    defaultView?: { azimuthDeg?: number; elevationDeg?: number; distanceScale?: number }
  ): void {
    this.clearModel();

    this.modelRoot = root;
    this.scene.add(root);
    this.enhanceFlowRibbons(root);
    this.setMotionHelpers(null);

    // Compute exact model bounding box & framing metrics.
    root.updateMatrixWorld(true);
    this.modelBounds.setFromObject(root);
    const sphere = new THREE.Sphere();
    this.modelBounds.getBoundingSphere(sphere);
    this.modelCenter.copy(sphere.center);
    this.modelRadius = Math.max(sphere.radius, 0.05);

    // Configure camera clip planes & orbit bounds proportionally to model scale (works for mm or m exports!).
    this.perspCamera.near = nearPlane(this.modelRadius, 0);
    this.perspCamera.far = Math.max(this.modelRadius * 80, 100);
    this.perspCamera.updateProjectionMatrix();

    this.orthoCamera.near = -this.modelRadius * 40;
    this.orthoCamera.far = this.modelRadius * 40;
    this.orthoCamera.updateProjectionMatrix();

    this.controls.minDistance = this.modelRadius * 0.15;
    this.controls.maxDistance = this.modelRadius * 12;

    this.createFloorGrid(isDarkTheme());

    // Prepare animations.
    this.clips.clear();
    if (animations.length > 0) {
      this.mixer = new THREE.AnimationMixer(root);
      for (const clip of animations) {
        this.clips.set(clip.name, clip);
      }
    }

    // Built now, while every mesh still wears its loaded material.
    if (this.flags.batch) this.batcher = new DrawBatcher(this.scene, root);
    this.lastLoadStats = loadStats;
    this.computeStaticGeometryStats(root);

    // Frame model with default engineering isometric angle.
    const az = ((defaultView?.azimuthDeg ?? 38) * Math.PI) / 180;
    const el = ((defaultView?.elevationDeg ?? 22) * Math.PI) / 180;
    const dist = this.modelRadius * (defaultView?.distanceScale ?? 2.6) * this.frameScale();
    const pos = new THREE.Vector3(
      this.modelCenter.x + dist * Math.cos(el) * Math.cos(az),
      this.modelCenter.y + dist * Math.sin(el),
      this.modelCenter.z + dist * Math.cos(el) * Math.sin(az)
    );
    this.setCameraPose(pos, this.modelCenter, false);
    this.requestRender();
  }

  private readonly pings = new SurfacePings();

  clearPings(): void {
    this.pings.clear();
    this.requestRender();
  }

  pingAt(clientX: number, clientY: number): void {
    const hit = this.pickHit(clientX, clientY);
    if (!hit) return;
    this.pings.spawn(this.scene, hit, performance.now());
    this.requestRender();
  }

  clearModel(): void {
    this.stageLoop = null;
    this.pings.clear();
    this.cancelFocus();
    this.stopAnimation();
    if (this.mixer) {
      this.mixer.stopAllAction();
      this.mixer = null;
    }
    this.clips.clear();
    this.activeAction = null;
    this.activeClipName = null;

    this.batcher?.dispose();
    this.batcher = null;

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

  /** Portrait screens are narrower than the model is wide, so named views stand further back. */
  private frameScale(): number {
    const aspect = this.perspCamera.aspect;
    return aspect >= 1 ? 1 : Math.min(1.45, Math.pow(1 / aspect, 0.75));
  }

  applyPresetView(preset: PresetViewId, animate = true): void {
    const dist = this.modelRadius * 2.55 * this.frameScale();
    const c = this.modelCenter;
    let dir: THREE.Vector3;

    // glTF exports from build123d/MEDIS are Y-up (+Y up, +X forward, +Z starboard or port).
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
    const pos = this.modelCenter.clone().addScaledVector(dir, this.modelRadius * 2.55 * this.frameScale());
    this.setCameraPose(pos, this.modelCenter, animate);
  }

  /**
   * With `glideMs` the move is slower and stops further back, keeping the part's surroundings in
   * sight. `seen` says the reader is looking at the part already, as when they tapped it.
   *
   * A part you cannot see is not zoomed to: going closer would push the view into what covers it, so
   * the view centres on it and keeps its distance. Telling the two apart casts a few rays through
   * the whole model, one per frame so the page never stops for them; the move starts when they are
   * done. Taking hold of the view, another move, or `cancelFocus` ends the wait.
   */
  focusOnMeshes(meshes: THREE.Mesh[], animate = true, glideMs?: number, seen = false, cameraDir?: [number, number, number]): void {
    this.focusTask.cancel();
    if (meshes.length === 0) return;
    const box = new THREE.Box3();
    for (const m of meshes) {
      if (m.visible) box.expandByObject(m);
    }
    if (box.isEmpty()) return;

    const gentle = glideMs !== undefined;
    const sphere = new THREE.Sphere();
    box.getBoundingSphere(sphere);
    const radius = Math.max(sphere.radius, this.modelRadius * (gentle ? 0.12 : 0.06));
    const dir = cameraDir ? new THREE.Vector3(...cameraDir) : this.activeCamera.position.clone().sub(this.controls.target);
    if (dir.lengthSq() < 1e-6) dir.set(0.75, 0.42, 0.65);
    dir.normalize();

    const near = Math.max(radius * (gentle ? 4.5 : 3.0), this.controls.minDistance * 1.15);
    // A tall screen is narrow: stand further back, as the other views do.
    // Never further out than the view of the whole model.
    const dist = gentle ? Math.min(near, this.modelRadius * 2.55) * this.frameScale() : near;
    const centre = sphere.center;
    const go = (distance: number): void => {
      this.setCameraPose(centre.clone().addScaledVector(dir, distance), centre, animate, glideMs, true);
    };

    if (!gentle || seen || !this.modelRoot) {
      go(dist);
      return;
    }
    const probe = new CoverageProbe(
      this.raycaster,
      this.modelRoot,
      coverageSamples(centre, meshes, 5),
      dir,
      this.modelRadius * 4,
      this.sectionState.axis !== 'none' ? this.sectionPlane : null,
      new Set(meshes)
    );
    // The first turn only waits, so the highlight is on screen before any ray is cast.
    let waited = false;
    this.focusTask.run(() => {
      if (!waited) {
        waited = true;
        return false;
      }
      const result = probe.step();
      if (!result) return false;
      if (result.covered) {
        const now = this.activeCamera.position.distanceTo(this.controls.target);
        go(Math.max(now, result.cover + this.modelRadius * 0.7));
      } else {
        go(dist);
      }
      return true;
    });
  }

  /** Ends a Focus move, whether still being worked out or already under way. */
  cancelFocus(): void {
    this.focusTask.cancel();
    if (this.transition?.focus) this.transition = null;
  }

  setCameraPose(pos: THREE.Vector3, target: THREE.Vector3, animate = false, glideMs?: number, focus = false): void {
    // Any other move of the view settles it: a Focus move still being worked out must not follow.
    if (!focus) this.focusTask.cancel();
    if (!animate || reduceMotion()) {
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
      durationMs: glideMs ?? 360,
      glide: glideMs !== undefined,
      focus,
    };
    this.requestRender();
  }

  /** Vertical field of view, which also sizes the orthographic view at the same distance. */
  get fovDeg(): number {
    return this.perspCamera.fov;
  }

  getCameraState(): { pos: [number, number, number]; target: [number, number, number]; projection: ProjectionMode; up: [number, number, number]; zoom?: number; aspect: number } {
    const p = this.activeCamera.position;
    const t = this.controls.target;
    return {
      pos: [p.x, p.y, p.z],
      target: [t.x, t.y, t.z],
      projection: this.projection,
      up: [this.activeCamera.up.x, this.activeCamera.up.y, this.activeCamera.up.z],
      zoom: this.projection === 'orthographic' ? this.orthoCamera.zoom : undefined,
      aspect: this.perspCamera.aspect,
    };
  }

  /** Restore a shared camera so the view's shorter side shows what the sender's did (see sharedFramingScale). */
  restoreSharedCamera(cam: {
    pos: [number, number, number]; target: [number, number, number];
    up?: [number, number, number]; zoom?: number; aspect?: number; projection?: ProjectionMode;
  }): void {
    const scale = sharedFramingScale(cam.aspect, this.perspCamera.aspect);
    const projection = cam.projection ?? 'perspective';
    const position = new THREE.Vector3(...cam.pos);
    const target = new THREE.Vector3(...cam.target);
    if (projection === 'perspective') position.sub(target).multiplyScalar(scale).add(target);
    const damping = this.controls.enableDamping;
    // Flush pending deltas before replacing the pose, not after.
    this.controls.enableDamping = false;
    this.controls.update();
    try {
      this.setPrintCamera({ ...cam, projection,
        pos: [position.x, position.y, position.z],
        zoom: (cam.zoom ?? 1) / scale,
      }, false);
    } finally {
      this.controls.enableDamping = damping;
    }
  }

  /**
   * Positions the camera to an exact IPC print orientation (orthographic by default)
   * with explicit `up` vector and orthographic `zoom`.
   */
  setPrintCamera(
    cam: {
      pos: [number, number, number];
      target: [number, number, number];
      up?: [number, number, number];
      zoom?: number;
      projection?: ProjectionMode;
    },
    animate = false
  ): void {
    const targetMode: ProjectionMode = cam.projection ?? 'orthographic';
    if (this.projection !== targetMode) {
      this.setProjection(targetMode);
    }
    const up = cam.up ?? [0, 1, 0];
    this.perspCamera.up.set(up[0], up[1], up[2]);
    this.orthoCamera.up.set(up[0], up[1], up[2]);

    const posVec = new THREE.Vector3(cam.pos[0], cam.pos[1], cam.pos[2]);
    const targetVec = new THREE.Vector3(cam.target[0], cam.target[1], cam.target[2]);
    const targetZoom = cam.zoom && cam.zoom > 0 ? cam.zoom : 1;

    if (!animate || reduceMotion()) {
      this.transition = null;
      this.activeCamera.position.copy(posVec);
      this.controls.target.copy(targetVec);
      if (this.projection === 'orthographic') {
        const dist = posVec.distanceTo(targetVec);
        const clipHalf = Math.max(dist * 4, this.modelRadius * 5);
        this.orthoCamera.near = -clipHalf;
        this.orthoCamera.far = clipHalf;
        this.syncOrthoFrustumToDistance(dist);
        this.orthoCamera.zoom = targetZoom;
        this.orthoCamera.updateProjectionMatrix();
      }
      this.controls.update();
      this.requestRender();
      return;
    }

    this.transition = {
      startPos: this.activeCamera.position.clone(),
      endPos: posVec,
      startTarget: this.controls.target.clone(),
      endTarget: targetVec,
      startZoom: this.projection === 'orthographic' ? this.orthoCamera.zoom : undefined,
      endZoom: this.projection === 'orthographic' ? targetZoom : undefined,
      startTime: performance.now(),
      durationMs: 360,
    };
    this.requestRender();
  }

  /**
   * Projects a 3D world position into CSS pixel coordinates inside the renderer container.
   */
  projectWorldToViewport(point: THREE.Vector3): { x: number; y: number; visible: boolean } {
    const projected = point.clone().project(this.activeCamera);
    const width = Math.max(1, this.container.clientWidth);
    const height = Math.max(1, this.container.clientHeight);
    const visible =
      projected.z >= -1 &&
      projected.z <= 1 &&
      projected.x >= -1.05 &&
      projected.x <= 1.05 &&
      projected.y >= -1.05 &&
      projected.y <= 1.05;
    return {
      x: (projected.x * 0.5 + 0.5) * width,
      y: (-projected.y * 0.5 + 0.5) * height,
      visible,
    };
  }

  /** Whether the section cut has removed this point of the model. */
  isCutAway(point: THREE.Vector3): boolean {
    return this.sectionState.axis !== 'none' && this.sectionPlane.distanceToPoint(point) < 0;
  }

  /**
   * Raycasts at viewport client coordinates and returns the nearest VISIBLE mesh hit.
   * Respects clipping plane so hidden/clipped geometry never blocks internal parts.
   * A preference can make opaque system solids pickable behind ghosted context.
   */
  pickMeshAt(clientX: number, clientY: number, prefer?: (mesh: THREE.Mesh) => boolean): THREE.Mesh | null {
    return (this.pickHit(clientX, clientY, prefer)?.object as THREE.Mesh | undefined) ?? null;
  }

  private pickHit(clientX: number, clientY: number, prefer?: (mesh: THREE.Mesh) => boolean) {
    if (!this.modelRoot) return null;
    const rect = (this.options.surface ? this.container : this.renderer.domElement).getBoundingClientRect();
    if (rect.width === 0 || rect.height === 0) return null;

    this.pointerNdc.x = ((clientX - rect.left) / rect.width) * 2 - 1;
    this.pointerNdc.y = -((clientY - rect.top) / rect.height) * 2 + 1;

    this.raycaster.setFromCamera(this.pointerNdc, this.activeCamera);
    const hits = this.raycaster.intersectObject(this.modelRoot, true);

    const clipActive = this.sectionState.axis !== 'none';
    let nearest: THREE.Intersection | null = null;
    for (const hit of hits) {
      const mesh = hit.object as THREE.Mesh;
      if (!mesh.isMesh || !mesh.visible) continue;
      let ancestor: THREE.Object3D | null = mesh;
      let helper = false;
      while (ancestor) {
        if (ancestor.userData?.motion_helper || !ancestor.visible) { helper = true; break; }
        ancestor = ancestor.parent;
      }
      if (helper) continue;
      if (clipActive && this.sectionPlane.distanceToPoint(hit.point) < 0) continue;
      if (!prefer || prefer(mesh)) return hit;
      nearest ??= hit;
    }
    return nearest;
  }

  /** The section slider's value, -1 to 1, that puts the plane at this coordinate. */
  sectionPositionAt(axis: 'x' | 'y' | 'z', at: number): number {
    const min = this.modelBounds.min[axis];
    const span = this.modelBounds.max[axis] - min;
    return span > 0 ? THREE.MathUtils.clamp((2 * (at - min)) / span - 1, -1, 1) : 0;
  }

  updateSectionPlane(next: SectionPlaneState): THREE.Plane[] {
    this.sectionState = { ...next };
    if (next.axis === 'none' || this.modelBounds.isEmpty()) {
      this.cap.visible = false;
      this.clipMotionHelpers([]);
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
    // A hair off the asked place: a face lying exactly on the plane, such as a parting face at mid-model,
    // would speckle.
    pointOnPlane.addScaledVector(normal, this.modelRadius * 2e-4);
    this.sectionPlane.setFromNormalAndCoplanarPoint(normal, pointOnPlane);
    this.cap.position.copy(pointOnPlane);
    this.cap.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), normal);
    this.cap.scale.setScalar(this.modelRadius * 2.5);
    this.cap.visible = true;
    this.clipMotionHelpers([this.sectionPlane]);
    this.requestRender();
    return [this.sectionPlane];
  }

  /** Chamber colours and flows are cut with the model they sit in, but not those drawn in front of the cut. */
  private clipMotionHelpers(planes: THREE.Plane[]): void {
    this.modelRoot?.traverse((node) => {
      if (typeof node.userData?.motion_helper !== 'string' || node.userData.in_front || !(node instanceof THREE.Mesh)) return;
      for (const material of Array.isArray(node.material) ? node.material : [node.material]) {
        const changed = (material.clippingPlanes?.length ?? 0) !== planes.length;
        material.clippingPlanes = planes.length ? planes : null;
        if (changed) material.needsUpdate = true;
      }
    });
  }

  /**
   * Upgrade UV-mapped motion_helper flow ribbons/canopies with medis-flow-ribbon-v2 (Fresnel rim glow +
   * medium-aware animated waves) and register stage-tagged helpers for active-stage spotlighting.
   */
  private enhanceFlowRibbons(root: THREE.Object3D): void {
    this.flowHelpers = [];
    this.clipsWithStageTags ??= new Set();
    this.clipsWithStageTags.clear();
    this.activeMotionStage = null;
    const uFlowTime = this.flowTimeUniform;
    const upgraded = new Map<THREE.Material, Map<string, THREE.MeshBasicMaterial>>();

    const cacheFor = (base: THREE.Material) => {
      let bucket = upgraded.get(base);
      if (!bucket) {
        bucket = new Map();
        upgraded.set(base, bucket);
      }
      return bucket;
    };

    root.traverse((node) => {
      const clip = node.userData?.motion_helper;
      if (typeof clip !== 'string') return;
      if (!(node instanceof THREE.Mesh)) return;
      const base = node.material;
      if (!(base instanceof THREE.MeshBasicMaterial)) return;

      const stageIndices = parseStageIndices(node.userData?.stage_indices);
      if (stageIndices) this.clipsWithStageTags.add(clip);

      const isFlowSurface = Boolean(node.geometry?.attributes?.uv) && base.transparent;
      if (isFlowSurface) {
        if (!node.geometry.attributes.normal) {
          node.geometry.computeVertexNormals();
        }
        const style = parseFlowStyle(node.userData?.flow_style);
        const key = `${clip}|ribbon|${flowStyleKey(style, stageIndices)}`;
        const bucket = cacheFor(base);
        let mat = bucket.get(key);
        if (!mat) {
          const cloned = base.clone();
          cloned.depthWrite = false;
          const uStageEmphasis = { value: 1.0 };
          const uFlowSpeed = { value: style.speed };
          const uFlowDensity = { value: style.density };
          const uFlowPattern = { value: FLOW_PATTERN_CODE[style.pattern] };
          const uFresnelStrength = { value: style.fresnel };
          cloned.onBeforeCompile = (shader) => {
            shader.uniforms.uFlowTime = uFlowTime;
            shader.uniforms.uFlowSpeed = uFlowSpeed;
            shader.uniforms.uFlowDensity = uFlowDensity;
            shader.uniforms.uFlowPattern = uFlowPattern;
            shader.uniforms.uFresnelStrength = uFresnelStrength;
            shader.uniforms.uStageEmphasis = uStageEmphasis;
            shader.vertexShader = shader.vertexShader
              .replace(
                '#include <common>',
                `#include <common>
                varying vec2 vFlowUv;
                varying vec3 vFlowNormal;
                varying vec3 vFlowViewDir;`
              )
              .replace('#include <uv_vertex>', '#include <uv_vertex>\nvFlowUv = uv;')
              .replace(
                '#include <project_vertex>',
                `#include <project_vertex>
                vFlowNormal = normalize(normalMatrix * normal);
                vFlowViewDir = isOrthographic ? vec3(0.0, 0.0, 1.0) : normalize(-mvPosition.xyz);`
              );
            shader.fragmentShader = shader.fragmentShader
              .replace(
                '#include <common>',
                `#include <common>
                uniform float uFlowTime;
                uniform float uFlowSpeed;
                uniform float uFlowDensity;
                uniform float uFlowPattern;
                uniform float uFresnelStrength;
                uniform float uStageEmphasis;
                varying vec2 vFlowUv;
                varying vec3 vFlowNormal;
                varying vec3 vFlowViewDir;`
              )
              .replace(
                '#include <dithering_fragment>',
                `
                float ndv = abs(dot(normalize(vFlowNormal), normalize(vFlowViewDir)));
                float fresnel = pow(clamp(1.0 - ndv, 0.0, 1.0), 1.75) * uFresnelStrength;
                float flowWave = 0.0;
                float edgeFade = 1.0;
                if (uFlowPattern < 0.5) {
                  float phase = fract(vFlowUv.y * uFlowDensity - uFlowTime * uFlowSpeed);
                  float streak = smoothstep(0.04, 0.70, phase) * smoothstep(1.0, 0.78, phase);
                  float wisp = 0.5 + 0.5 * sin(vFlowUv.x * 12.56637 + vFlowUv.y * 6.28318 - uFlowTime * uFlowSpeed * 2.0);
                  flowWave = clamp(streak * (0.82 + 0.28 * wisp), 0.0, 1.0);
                  edgeFade = smoothstep(0.0, 0.06, vFlowUv.y) * smoothstep(1.0, 0.94, vFlowUv.y);
                } else if (uFlowPattern < 1.5) {
                  float wave = 0.5 + 0.5 * sin((vFlowUv.y * uFlowDensity - uFlowTime * uFlowSpeed) * 6.28318);
                  flowWave = smoothstep(0.20, 0.95, wave) * 0.85;
                  edgeFade = smoothstep(0.0, 0.04, vFlowUv.y) * smoothstep(1.0, 0.96, vFlowUv.y);
                } else if (uFlowPattern < 2.5) {
                  float phase = fract(vFlowUv.y * uFlowDensity - uFlowTime * uFlowSpeed);
                  flowWave = smoothstep(0.35, 0.80, phase) * smoothstep(1.0, 0.86, phase);
                  edgeFade = smoothstep(0.0, 0.03, vFlowUv.y) * smoothstep(1.0, 0.97, vFlowUv.y);
                } else if (uFlowPattern < 3.5) {
                  float phase = fract(vFlowUv.x * 2.0 + vFlowUv.y * uFlowDensity - uFlowTime * uFlowSpeed);
                  flowWave = smoothstep(0.15, 0.50, phase) * smoothstep(0.85, 0.50, phase);
                  edgeFade = smoothstep(0.0, 0.05, vFlowUv.y) * smoothstep(1.0, 0.95, vFlowUv.y);
                } else {
                  float drift = 0.5 + 0.5 * sin((vFlowUv.y * uFlowDensity - uFlowTime * uFlowSpeed) * 6.28318);
                  flowWave = 0.25 + 0.35 * drift;
                  edgeFade = 0.65 + 0.85 * fresnel;
                }
                vec3 highlight = min(vec3(1.0), gl_FragColor.rgb * 1.24 + 0.05);
                float rimLift = clamp(fresnel * 0.65 + flowWave * 0.60, 0.0, 1.0);
                gl_FragColor.rgb = mix(gl_FragColor.rgb, highlight, rimLift);
                float baseAlpha = gl_FragColor.a * (0.62 + 0.72 * flowWave + 0.85 * fresnel) * edgeFade;
                gl_FragColor.a = clamp(baseAlpha * uStageEmphasis, 0.0, 0.94);
                #include <dithering_fragment>
                `
              );
          };
          cloned.customProgramCacheKey = () => 'medis-flow-ribbon-v2';
          bucket.set(key, cloned);
          this.flowHelpers.push({
            clip,
            stageIndices,
            emphasisUniform: uStageEmphasis,
            material: cloned,
            baseOpacity: cloned.opacity,
            baseTransparent: cloned.transparent,
            baseDepthWrite: false,
            current: 1.0,
            target: 1.0,
          });
          mat = cloned;
        }
        node.material = mat;
      } else if (stageIndices) {
        const key = `${clip}|solid|s:${stageIndices.join(',')}`;
        const bucket = cacheFor(base);
        let mat = bucket.get(key);
        if (!mat) {
          const cloned = base.clone();
          bucket.set(key, cloned);
          this.flowHelpers.push({
            clip,
            stageIndices,
            emphasisUniform: null,
            material: cloned,
            baseOpacity: cloned.opacity,
            baseTransparent: cloned.transparent,
            baseDepthWrite: cloned.depthWrite,
            current: 1.0,
            target: 1.0,
          });
          mat = cloned;
        }
        node.material = mat;
      }
    });
  }

  private applyHelperEmphasis(helper: FlowHelperTrack, value: number): void {
    helper.current = value;
    if (helper.emphasisUniform) {
      helper.emphasisUniform.value = value;
      return;
    }
    const dimmed = value < 0.99;
    helper.material.opacity = helper.baseOpacity * value;
    const nextTransparent = dimmed ? true : helper.baseTransparent;
    const nextDepthWrite = dimmed ? false : helper.baseDepthWrite;
    if (helper.material.transparent !== nextTransparent || helper.material.depthWrite !== nextDepthWrite) {
      helper.material.transparent = nextTransparent;
      helper.material.depthWrite = nextDepthWrite;
      helper.material.needsUpdate = true;
    }
  }

  /** Spotlight stage-tagged flow helpers belonging to `stageIndex` while softly dimming background stages. */
  setActiveMotionStage(stageIndex: number | null, immediate = false): void {
    const clip = this.activeClipName;
    if (!clip) {
      this.activeMotionStage = null;
      return;
    }
    const hasTags = this.clipsWithStageTags?.has(clip) ?? false;
    if (this.activeMotionStage === stageIndex && !immediate) return;
    this.activeMotionStage = stageIndex;
    let changed = false;
    const snap = immediate || !this.isPlayingAnimation || reduceMotion();
    for (const helper of this.flowHelpers ?? []) {
      if (helper.clip !== clip) continue;
      const next = stageEmphasisTarget(helper.stageIndices, stageIndex, hasTags);
      if (Math.abs(helper.target - next) > 1e-4 || (snap && Math.abs(helper.current - next) > 1e-4)) {
        helper.target = next;
        if (snap) this.applyHelperEmphasis(helper, next);
        changed = true;
      }
    }
    if (changed) this.requestRender();
  }

  /** Helper overlays belong to a single baked clip, never to the physical part tree. */
  private setMotionHelpers(clip: string | null): void {
    this.modelRoot?.traverse(node => {
      const owner = node.userData?.motion_helper;
      if (typeof owner === 'string') node.visible = owner === clip;
    });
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

    this.stageLoop = null;
    this.activeAction = action;
    this.activeClipName = clipName;
    this.activeMotionStage = null;
    this.setMotionHelpers(clipName);
    for (const helper of this.flowHelpers ?? []) {
      if (helper.clip === clipName) {
        helper.target = 1.0;
        this.applyHelperEmphasis(helper, 1.0);
      }
    }
    this.isReversedAnimation = reversed;
    this.flowTimeUniform.value = action.time;

    this.mixer.update(0);
    this.requestRender();
    return { duration: clip.duration };
  }

  get playbackSpeed(): number {
    return Math.abs(this.activeAction?.timeScale ?? 1);
  }

  /** Full, half, then quarter speed. Choosing a motion starts it at full speed again. */
  cyclePlaybackSpeed(): void {
    if (!this.activeAction) return;
    const next = this.playbackSpeed === 1 ? 0.5 : this.playbackSpeed === 0.5 ? 0.25 : 1;
    this.activeAction.timeScale = Math.sign(this.activeAction.timeScale) * next;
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
    this.flowTimeUniform.value = clamped;
    this.activeAction.paused = true;
    this.mixer.update(0);
    this.activeAction.paused = !this.isPlayingAnimation;
    this.options.onAnimationTime?.(clamped, dur);
    this.requestRender();
  }

  stopAnimation(): void {
    this.stageLoop = null;
    this.isPlayingAnimation = false;
    if (this.activeAction) {
      this.activeAction.stop();
      this.activeAction = null;
    }
    this.activeClipName = null;
    this.activeMotionStage = null;
    this.flowTimeUniform.value = 0;
    this.setMotionHelpers(null);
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

  /** Small square pictures of the model from each preset, for the camera view picker. */
  renderViewThumbnails(presets: PresetViewId[], size = 144): string[] {
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = size;
    const context = canvas.getContext('2d');
    if (!context || !this.modelRoot) return [];
    // Draw square views with the perspective camera into a corner of the canvas, then restore.
    const saved = this.getCameraState();
    const view = this.renderer.getSize(new THREE.Vector2());
    const side = Math.min(view.x, view.y);
    const restore = { camera: this.activeCamera, projection: this.projection, aspect: this.perspCamera.aspect };
    this.activeCamera = this.perspCamera;
    this.projection = 'perspective';
    this.perspCamera.aspect = 1;
    this.perspCamera.updateProjectionMatrix();
    this.renderer.setViewport(0, 0, side, side);
    const source = this.renderer.domElement;
    const pixels = side * this.renderer.getPixelRatio();
    const urls = presets.map((preset) => {
      this.applyPresetView(preset, false);
      this.renderer.render(this.scene, this.activeCamera);
      context.clearRect(0, 0, size, size);
      context.drawImage(source, 0, source.height - pixels, pixels, pixels, 0, 0, size, size);
      return canvas.toDataURL('image/png');
    });
    this.renderer.setViewport(0, 0, view.x, view.y);
    this.perspCamera.aspect = restore.aspect;
    this.perspCamera.updateProjectionMatrix();
    this.activeCamera = restore.camera;
    this.projection = restore.projection;
    this.setCameraPose(new THREE.Vector3(...saved.pos), new THREE.Vector3(...saved.target), false);
    this.renderer.render(this.scene, this.activeCamera);
    this.requestRender();
    return urls;
  }

  /**
   * Draws these meshes over everything else, so a part being dragged never vanishes inside the
   * engine. Null puts them back. Their looks must not be changed while they are held.
   */
  setHeld(meshes: readonly THREE.Mesh[] | null): void {
    for (const [mesh, material] of this.held) {
      for (const copy of [mesh.material].flat()) copy.dispose();
      mesh.material = material;
      mesh.layers.set(0);
    }
    this.held.clear();
    for (const mesh of meshes ?? []) {
      this.held.set(mesh, mesh.material);
      // A copy of its own material makes the batcher leave the mesh to be drawn by itself.
      mesh.material = Array.isArray(mesh.material) ? mesh.material.map((m) => m.clone()) : mesh.material.clone();
    }
    this.setRefinerSuspended(this.held.size > 0);
  }

  private renderHeld(): void {
    const { background } = this.scene;
    this.scene.background = null;
    this.renderer.autoClear = false;
    this.renderer.clearDepth();
    this.activeCamera.layers.set(HELD_LAYER);
    this.renderer.render(this.scene, this.activeCamera);
    this.activeCamera.layers.set(0);
    this.renderer.autoClear = true;
    this.scene.background = background;
  }

  /** The engine inside the stage, then the held part over the whole surface. */
  private renderOnSurface(surface: HTMLElement): void {
    const all = surface.getBoundingClientRect();
    const stage = this.container.getBoundingClientRect();
    const x = stage.left - all.left;
    const y = stage.top - all.top;
    const up = all.height - y - stage.height;
    const { renderer, perspCamera } = this;
    renderer.setScissorTest(false);
    renderer.setViewport(0, 0, all.width, all.height);
    renderer.setClearColor(0x000000, 0);
    renderer.clear();
    renderer.setViewport(x, up, stage.width, stage.height);
    renderer.setScissor(x, up, stage.width, stage.height);
    renderer.setScissorTest(true);
    renderer.render(this.scene, this.activeCamera);
    this.lastSceneCalls = renderer.info.render.calls;
    renderer.setScissorTest(false);
    renderer.setViewport(0, 0, all.width, all.height);
    if (!this.held.size) return;
    perspCamera.setViewOffset(stage.width, stage.height, -x, -y, all.width, all.height);
    this.renderHeld();
    perspCamera.clearViewOffset();
  }

  /** How much of a part shows from here, 0 to 1, looking past the meshes in `ignore`. */
  visibleShare(meshes: readonly THREE.Mesh[], ignore: ReadonlySet<THREE.Mesh>): number {
    return visibleShare(this.renderer, this.scene, this.activeCamera, meshes, ignore);
  }

  /** A picture of one part by itself on a clear ground, seen from `direction`. */
  partPicture(meshes: readonly THREE.Mesh[], direction: THREE.Vector3, size: number): string {
    return partPicture(this.renderer, this.scene, meshes, direction, size);
  }

  /** Renders one synchronous frame and captures a PNG data URL (zero persistent drawing-buffer overhead). */
  captureScreenshot(): string {
    this.renderer.render(this.scene, this.activeCamera);
    const url = this.renderer.domElement.toDataURL('image/png');
    // The capture overwrote the refined still image; refine it again.
    if (this.refiner) this.requestRender();
    return url;
  }

  getDiagnostics(): PerformanceDiagnostics {
    const info = this.renderer.info;
    return {
      fileTransferBytes: this.lastLoadStats.transferBytes,
      fileDecodedBytes: this.lastLoadStats.decodedBytes,
      loadTimeMs: this.lastLoadStats.loadTimeMs,
      meshCount: this.cachedMeshCount,
      triangleCount: this.cachedTriangleCount,
      drawCalls: this.lastSceneCalls || info.render.calls,
      fps: this.currentFps,
      textureCount: this.cachedTextureCount,
      geometryCount: this.cachedGeometryCount,
      estimatedGpuMb: this.cachedEstimatedGpuMb,
      pixelRatio: this.renderer.getPixelRatio(),
      qualityTier: this.qualityInfo.tier,
    };
  }

  requestRender(): void {
    if (this.benchActive) return;
    this.needsRender = true;
    this.refiner?.restart();
    this.loop.request();
  }

  /**
   * Runs the fixed-path benchmark (issue #29). Normal on-demand rendering is suspended while it
   * runs, and the camera pose is restored afterwards.
   */
  async runBenchmark(meta: { modelId: string; onStatus?: (t: string) => void }): Promise<BenchResult | null> {
    if (!this.modelRoot || this.benchActive) return null;
    this.loop.stop();
    this.transition = null;
    const savedPos = this.activeCamera.position.clone();
    const savedTarget = this.controls.target.clone();
    this.benchActive = true;
    this.controls.enabled = false;
    const playback = this.getAnimationState();
    const loop = this.stageLoop;
    this.stopAnimation();
    const motion = this.benchMotion();
    try {
      const result = await runBenchmark(
        {
          renderer: this.renderer,
          scene: this.scene,
          camera: this.activeCamera,
          center: this.modelCenter.clone(),
          radius: this.modelRadius,
          motion,
          onStatus: meta.onStatus,
        },
        { modelId: meta.modelId, flags: this.flags, build: typeof __MEDIS_BUILD__ === 'string' ? __MEDIS_BUILD__ : 'local' }
      );
      if (this.refiner) {
        meta.onStatus?.('Benchmark: refine at rest…');
        result.still = await this.measureRefine();
      }
      return result;
    } finally {
      motion.end();
      this.benchActive = false;
      this.controls.enabled = true;
      this.setCameraPose(savedPos, savedTarget, false);
      if (playback) {
        this.isPlayingAnimation = playback.playing;
        this.selectClip(playback.clip, playback.reversed);
        this.stageLoop = loop;
        this.seekAnimation(playback.time);
      }
    }
  }

  /** Poses the model at a point in a clip, so every benchmark run shows the same movement. */
  private benchMotion(): BenchMotion {
    const find = (role: MotionRole) =>
      [...this.clips.values()].find((clip) => clip.name.toLowerCase().includes(role === 'operating' ? 'operating' : 'explode'));
    let action: THREE.AnimationAction | null = null;
    return {
      has: (role) => Boolean(this.mixer && find(role)),
      pose: (role, progress) => {
        const clip = find(role);
        if (!this.mixer || !clip) return;
        if (action?.getClip() !== clip) {
          action?.stop();
          action = this.mixer.clipAction(clip);
          action.reset().play();
        }
        action.time = progress * clip.duration;
        this.mixer.update(0);
      },
      end: () => {
        action?.stop();
        action = null;
      },
    };
  }

  /** Times a full refine-at-rest sequence from the current view (benchmark only). */
  private async measureRefine(): Promise<{ samples: number; totalMs: number; stepMsMedian: number }> {
    const refiner = this.refiner!;
    refiner.restart();
    const steps: number[] = [];
    const t0 = performance.now();
    while (!refiner.done) {
      await new Promise((r) => requestAnimationFrame(() => r(null)));
      const s0 = performance.now();
      refiner.step(this.scene, this.activeCamera);
      steps.push(performance.now() - s0);
    }
    // Wait for the GPU to finish the last frame before stopping the clock.
    const gl = this.renderer.getContext();
    gl.finish();
    const totalMs = performance.now() - t0;
    steps.sort((a, b) => a - b);
    return {
      samples: refiner.samples,
      totalMs: Math.round(totalMs),
      stepMsMedian: Math.round(steps[Math.floor(steps.length / 2)] * 100) / 100,
    };
  }

  dispose(): void {
    this.focusTask.cancel();
    this.refiner?.dispose();
    this.resizeObserver.disconnect();
    this.clearModel();
    // After clearModel, which asks for a redraw.
    this.loop.stop();
    this.controls.dispose();
    this.renderer.dispose();
    this.renderer.domElement.remove();
  }

  /** One frame. Returns whether another is needed. */
  private tick(now: number): boolean {
    const dt = this.lastFrameTime < 0 ? 1 / 60 : Math.min(Math.max((now - this.lastFrameTime) / 1000, 0), 0.1);
    this.lastFrameTime = now;

    let keepGoing = false;

    // 1. Camera transition interpolation.
    if (this.transition) {
      // The frame's clock can read a little earlier than the one that started the move.
      const t = Math.min(1, Math.max(0, (now - this.transition.startTime) / this.transition.durationMs));
      const { startPos, endPos, startTarget, endTarget, glide } = this.transition;
      const eased = glide ? easeInOut(t) : 1 - Math.pow(1 - t, 3);
      if (glide) {
        orbitBetween(
          { position: startPos, target: startTarget },
          { position: endPos, target: endTarget },
          eased,
          this.activeCamera.position,
          this.controls.target
        );
      } else {
        this.activeCamera.position.lerpVectors(startPos, endPos, eased);
        this.controls.target.lerpVectors(startTarget, endTarget, eased);
      }
      if (this.projection === 'orthographic') {
        this.syncOrthoFrustumToDistance(this.activeCamera.position.distanceTo(this.controls.target));
        if (this.transition.startZoom !== undefined && this.transition.endZoom !== undefined) {
          this.orthoCamera.zoom = THREE.MathUtils.lerp(
            this.transition.startZoom,
            this.transition.endZoom,
            eased
          );
          this.orthoCamera.updateProjectionMatrix();
        }
      }
      if (t >= 1) {
        this.transition = null;
      } else {
        keepGoing = true;
      }
      this.needsRender = true;
    }

    // 2. OrbitControls damping. With `damp` (issue #29) the factor follows elapsed time, so the
    // camera trails the finger by ~damp ms at any frame rate (three's default 0.08/frame is
    // ~270 ms of lag at 45 fps).
    if (this.flags.damp) this.controls.dampingFactor = timeBasedDampingFactor(dt, this.flags.damp);
    const moved = this.controls.update();
    if (moved) {
      keepGoing = true;
      this.needsRender = true;
    }

    // 3. Animation playback.
    if (this.mixer && this.isPlayingAnimation && this.activeAction) {
      if (this.stageLoop) {
        // Sample only the wrapped pose, so no out-of-stage frame reaches the renderer.
        const action = this.activeAction;
        action.time = advanceStage(action.time, dt * action.timeScale, this.stageLoop);
        this.mixer.update(0);
      } else {
        this.mixer.update(dt);
      }
      this.flowTimeUniform.value = this.activeAction.time;
      const dur = this.activeAction.getClip().duration;
      this.options.onAnimationTime?.(this.activeAction.time, dur);
      keepGoing = true;
      this.needsRender = true;
    }

    if (this.activeClipName && this.flowHelpers.length) {
      const alpha = Math.min(1, 1 - Math.exp(-Math.max(dt, 0.001) * 10));
      for (const helper of this.flowHelpers) {
        if (helper.clip !== this.activeClipName) continue;
        const diff = helper.target - helper.current;
        if (Math.abs(diff) > 1e-3) {
          this.applyHelperEmphasis(helper, Math.abs(diff) < 0.01 ? helper.target : helper.current + diff * alpha);
          keepGoing = true;
          this.needsRender = true;
        }
      }
    }

    if (this.pings.size) {
      this.pings.update(now, this.activeCamera);
      this.needsRender = true;
      if (this.pings.size) keepGoing = true;
    }

    // 4. Render frame only if dirty (on-demand rendering saves mobile battery).
    let renderedThisTick = false;
    if (this.needsRender) {
      this.needsRender = false;
      renderedThisTick = true;
      if (this.options.surface) this.renderOnSurface(this.options.surface);
      else {
        this.renderer.render(this.scene, this.activeCamera);
        this.lastSceneCalls = this.renderer.info.render.calls;
        if (this.held.size) this.renderHeld();
      }
      this.options.onRender?.();

      this.frameCounter += 1;
      if (now - this.fpsWindowStart >= 600) {
        this.currentFps = Math.round((this.frameCounter * 1000) / (now - this.fpsWindowStart));
        this.frameCounter = 0;
        this.fpsWindowStart = now;
        this.options.onDiagnostics?.(this.getDiagnostics());
      }
    }

    // 5. Refine at rest (flag `still`): once nothing moves, fold in jittered samples, one per frame.
    if (this.refiner && !this.refinerSuspended && !this.seeThrough && !keepGoing && !this.needsRender && !this.refiner.done && this.modelRoot) {
      // Never two full renders in one frame: if this tick already rendered, start on the next one.
      if (!renderedThisTick) {
        this.refiner.step(this.scene, this.activeCamera);
        this.lastSceneCalls = this.refiner.lastSceneCalls;
      }
      if (!this.refiner.done) keepGoing = true;
    }

    // Emit a fresh snapshot when settling so draw calls & triangle counts are always up to date.
    if (!keepGoing && !this.needsRender) this.options.onDiagnostics?.(this.getDiagnostics());
    return keepGoing || this.needsRender;
  }

  /** As the camera moves out, so does its near plane, or faces close together flicker through each other. */
  private moveNearPlane(): void {
    const near = nearPlane(this.modelRadius, this.perspCamera.position.distanceTo(this.controls.target));
    if (near === this.perspCamera.near) return;
    this.perspCamera.near = near;
    this.perspCamera.updateProjectionMatrix();
  }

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

    this.sizeCanvas();
    // Sizing a canvas clears it. Draw before the browser paints, so a view that is being resized does not flicker.
    if (this.modelRoot && !this.options.surface) this.renderer.render(this.scene, this.activeCamera);
    this.requestRender();
  }

  private sizeCanvas(): void {
    const { clientWidth, clientHeight } = this.options.surface ?? this.container;
    this.renderer.setSize(Math.max(1, clientWidth), Math.max(1, clientHeight), false);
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
    const hemi = new THREE.HemisphereLight(0xffffff, 0x94a3b8, 1.15);
    hemi.position.set(0, 10, 0);
    this.scene.add(hemi);

    const key = new THREE.DirectionalLight(0xfffcf5, 1.45);
    key.position.set(6, 10, 8);
    this.scene.add(key);

    const fill = new THREE.DirectionalLight(0xdbeafe, 0.72);
    fill.position.set(-8, 4, -6);
    this.scene.add(fill);

    const rim = new THREE.DirectionalLight(0xf1f5f9, 0.55);
    rim.position.set(0, -6, 6);
    this.scene.add(rim);

    for (const light of [hemi, key, fill, rim]) light.layers.enable(HELD_LAYER);
  }

  /** Pre-filtered environment for PBR reflections (flag `env`, issue #29). Built once; one cube texture. */
  private setupEnvironment(): void {
    const pmrem = new THREE.PMREMGenerator(this.renderer);
    const room = new RoomEnvironment();
    this.scene.environment = pmrem.fromScene(room, 0.04).texture;
    this.scene.environmentIntensity = this.flags.envIntensity;
    room.dispose();
    pmrem.dispose();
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
    grid.visible = this.floorGridWanted;
    this.scene.add(grid);
  }

  private computeStaticGeometryStats(root: THREE.Object3D): void {
    let meshCount = 0;
    let triangleCount = 0;
    // Batches live beside the model root. Count their storage, not their triangles twice.
    let gpuBytes = this.batcher?.geometryBytes ?? 0;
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
