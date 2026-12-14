import * as THREE from 'three';
import type { RenderFlags } from './flags.ts';

/**
 * Fixed-camera-path rendering benchmark (issue #29).
 *
 * Drives the camera along a deterministic path, renders every animation frame, and records:
 *  - frame interval (rAF timestamp delta): what the user feels, capped by display refresh;
 *  - CPU time per frame (posing a motion, then renderer.render): JS work + WebGL call cost;
 *  - GPU time (EXT_disjoint_timer_query_webgl2), when the browser exposes it;
 *  - draw calls and triangles actually submitted per frame.
 *
 * The same path runs for every flag combination, so results are directly comparable.
 */

export type MotionRole = 'operating' | 'exploded';

export interface BenchMotion {
  has: (role: MotionRole) => boolean;
  /** Puts the model `progress` (0 to 1) of the way through the motion. */
  pose: (role: MotionRole, progress: number) => void;
  end: () => void;
}

export interface BenchContext {
  renderer: THREE.WebGLRenderer;
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera | THREE.OrthographicCamera;
  center: THREE.Vector3;
  radius: number;
  motion?: BenchMotion;
  /** Called with a status line while the benchmark runs. */
  onStatus?: (text: string) => void;
}

interface PhaseSpec {
  name: string;
  durationMs: number;
  measured: boolean;
  /** Motion played during the phase; a model without it skips the phase. */
  motion?: MotionRole;
  /** t in [0,1] -> azimuth (deg), elevation (deg), distance (in model radii). */
  pose: (t: number) => { az: number; el: number; dist: number };
}

export interface Summary {
  n: number;
  median: number;
  p90: number;
  p99: number;
  mean: number;
}

export interface PhaseResult {
  name: string;
  frames: number;
  fps: number;
  intervalMs: Summary;
  cpuMs: Summary;
  gpuMs: Summary | null;
  over33ms: number;
  over50ms: number;
  drawCalls: number;
  triangles: number;
}

export interface BenchResult {
  schema: 'medis-preview-bench/v1';
  at: string;
  build: string;
  modelId: string;
  flags: string[];
  device: Record<string, string | number | boolean | null>;
  phases: PhaseResult[];
  /** Refine-at-rest timing (flag `still`). */
  still?: { samples: number; totalMs: number; stepMsMedian: number };
}

const PHASES: PhaseSpec[] = [
  { name: 'warmup', durationMs: 1500, measured: false, pose: (t) => ({ az: 38 + 40 * t, el: 22, dist: 2.6 }) },
  // Whole model in view, full turn: vertex/draw-call bound.
  { name: 'orbit', durationMs: 8000, measured: true, pose: (t) => ({ az: 78 + 360 * t, el: 22, dist: 2.6 }) },
  // Close-up sweep: fills the screen, fragment/fill-rate bound.
  {
    name: 'closeup',
    durationMs: 6000,
    measured: true,
    pose: (t) => ({ az: 20 + 100 * t, el: 8 + 30 * Math.sin(Math.PI * t), dist: 1.15 }),
  },
  // Parts moving while the camera turns slowly: the engine running, then coming apart. Each phase
  // plays its whole clip, so a long disassembly is measured at every stage (faster than real time).
  { name: 'running', motion: 'operating', durationMs: 6000, measured: true, pose: (t) => ({ az: 40 + 60 * t, el: 22, dist: 2.6 }) },
  { name: 'exploding', motion: 'exploded', durationMs: 6000, measured: true, pose: (t) => ({ az: 40 + 60 * t, el: 22, dist: 3.2 }) },
];

export function summarize(values: number[]): Summary {
  if (values.length === 0) return { n: 0, median: 0, p90: 0, p99: 0, mean: 0 };
  const s = [...values].sort((a, b) => a - b);
  const q = (p: number) => s[Math.min(s.length - 1, Math.max(0, Math.ceil(p * s.length) - 1))];
  const r = (x: number) => Math.round(x * 100) / 100;
  return {
    n: s.length,
    median: r(q(0.5)),
    p90: r(q(0.9)),
    p99: r(q(0.99)),
    mean: r(s.reduce((a, b) => a + b, 0) / s.length),
  };
}

interface TimerExt {
  TIME_ELAPSED_EXT: number;
  GPU_DISJOINT_EXT: number;
}

class GpuTimer {
  private readonly gl: WebGL2RenderingContext;
  private readonly ext: TimerExt | null;
  private readonly pending: { q: WebGLQuery; phase: number }[] = [];
  private active: WebGLQuery | null = null;
  readonly samples = new Map<number, number[]>();

  constructor(gl: WebGL2RenderingContext) {
    this.gl = gl;
    this.ext = gl.getExtension('EXT_disjoint_timer_query_webgl2') as TimerExt | null;
  }

  get available(): boolean {
    return this.ext !== null;
  }

  begin(phase: number): void {
    if (!this.ext || this.pending.length >= 12) return;
    const q = this.gl.createQuery();
    if (!q) return;
    this.gl.beginQuery(this.ext.TIME_ELAPSED_EXT, q);
    this.active = q;
    this.pending.push({ q, phase });
  }

  end(): void {
    if (!this.ext || !this.active) return;
    this.gl.endQuery(this.ext.TIME_ELAPSED_EXT);
    this.active = null;
  }

  poll(): void {
    if (!this.ext) return;
    const gl = this.gl;
    const disjoint = Boolean(gl.getParameter(this.ext.GPU_DISJOINT_EXT));
    while (this.pending.length > 0) {
      const { q, phase } = this.pending[0];
      if (!gl.getQueryParameter(q, gl.QUERY_RESULT_AVAILABLE)) break;
      const ns = gl.getQueryParameter(q, gl.QUERY_RESULT) as number;
      gl.deleteQuery(q);
      this.pending.shift();
      if (disjoint) continue;
      const list = this.samples.get(phase) ?? [];
      list.push(ns / 1e6);
      this.samples.set(phase, list);
    }
  }

  dispose(): void {
    for (const { q } of this.pending) this.gl.deleteQuery(q);
    this.pending.length = 0;
  }
}

export function collectDeviceInfo(renderer: THREE.WebGLRenderer): BenchResult['device'] {
  const gl = renderer.getContext() as WebGL2RenderingContext;
  const dbg = gl.getExtension('WEBGL_debug_renderer_info');
  const hp = gl.getShaderPrecisionFormat(gl.FRAGMENT_SHADER, gl.HIGH_FLOAT);
  const nav = navigator as Navigator & { deviceMemory?: number };
  const size = renderer.getDrawingBufferSize(new THREE.Vector2());
  return {
    gpu: dbg ? String(gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL)) : String(gl.getParameter(gl.RENDERER)),
    gpuVendor: dbg ? String(gl.getParameter(dbg.UNMASKED_VENDOR_WEBGL)) : String(gl.getParameter(gl.VENDOR)),
    glVersion: String(gl.getParameter(gl.VERSION)),
    userAgent: nav.userAgent,
    cores: nav.hardwareConcurrency ?? null,
    deviceMemoryGb: nav.deviceMemory ?? null,
    devicePixelRatio: window.devicePixelRatio,
    rendererPixelRatio: renderer.getPixelRatio(),
    drawingBuffer: `${size.x}x${size.y}`,
    msaaSamples: Number(gl.getParameter(gl.SAMPLES)),
    fragmentHighpBits: hp ? hp.precision : null,
    shaderPrecision: renderer.capabilities.precision,
    timerQuery: Boolean(gl.getExtension('EXT_disjoint_timer_query_webgl2')),
    multiDraw: Boolean(gl.getExtension('WEBGL_multi_draw')),
  };
}

export async function runBenchmark(
  ctx: BenchContext,
  meta: { modelId: string; flags: RenderFlags; build: string }
): Promise<BenchResult> {
  const { renderer, scene, camera, center, radius } = ctx;
  const gl = renderer.getContext() as WebGL2RenderingContext;
  const timer = new GpuTimer(gl);
  const results: PhaseResult[] = [];
  const toRad = THREE.MathUtils.degToRad;

  for (let pi = 0; pi < PHASES.length; pi += 1) {
    const phase = PHASES[pi];
    if (phase.motion && !ctx.motion?.has(phase.motion)) continue;
    ctx.onStatus?.(`Benchmark: ${phase.name}…`);
    const intervals: number[] = [];
    const cpu: number[] = [];
    let calls = 0;
    let tris = 0;

    await new Promise<void>((resolve) => {
      let start = -1;
      let prev = -1;
      const frame = (now: number) => {
        if (start < 0) start = now;
        const t = Math.min(1, (now - start) / phase.durationMs);
        const { az, el, dist } = phase.pose(t);
        const d = radius * dist;
        camera.position.set(
          center.x + d * Math.cos(toRad(el)) * Math.cos(toRad(az)),
          center.y + d * Math.sin(toRad(el)),
          center.z + d * Math.cos(toRad(el)) * Math.sin(toRad(az))
        );
        camera.lookAt(center);
        camera.updateMatrixWorld();

        timer.poll();
        const c0 = performance.now();
        if (phase.motion) ctx.motion?.pose(phase.motion, t);
        timer.begin(pi);
        renderer.render(scene, camera);
        timer.end();
        const c1 = performance.now();

        if (phase.measured) {
          cpu.push(c1 - c0);
          if (prev >= 0) intervals.push(now - prev);
          calls = Math.max(calls, renderer.info.render.calls);
          tris = Math.max(tris, renderer.info.render.triangles);
        }
        prev = now;
        if (t < 1) requestAnimationFrame(frame);
        else resolve();
      };
      requestAnimationFrame(frame);
    });

    if (phase.motion) ctx.motion?.end();

    if (phase.measured) {
      const iv = summarize(intervals);
      results.push({
        name: phase.name,
        frames: intervals.length,
        fps: iv.mean > 0 ? Math.round((1000 / iv.mean) * 10) / 10 : 0,
        intervalMs: iv,
        cpuMs: summarize(cpu),
        gpuMs: null,
        over33ms: intervals.filter((x) => x > 33.4).length,
        over50ms: intervals.filter((x) => x > 50).length,
        drawCalls: calls,
        triangles: tris,
      });
    }
  }

  // Let outstanding GPU queries resolve.
  for (let i = 0; i < 20 && timer.available; i += 1) {
    await new Promise((r) => requestAnimationFrame(() => r(null)));
    timer.poll();
  }
  PHASES.forEach((phase, pi) => {
    const res = results.find((r) => r.name === phase.name);
    const g = timer.samples.get(pi);
    if (res && g && g.length > 0) res.gpuMs = summarize(g);
  });
  timer.dispose();

  return {
    schema: 'medis-preview-bench/v1',
    at: new Date().toISOString(),
    build: meta.build,
    modelId: meta.modelId,
    // Name the preset in effect even when it was chosen by default (issue #29).
    flags: [
      ...(meta.flags.setKeys.some((k) => k.startsWith('q=')) ? [] : [`q=${meta.flags.preset}(default)`]),
      ...meta.flags.setKeys.filter((k) => !k.startsWith('bench=')),
    ],
    device: collectDeviceInfo(renderer),
    phases: results,
  };
}
