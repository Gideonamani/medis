import * as THREE from 'three';
import { FullScreenQuad } from 'three/examples/jsm/postprocessing/Pass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';

/**
 * Refine at rest (issue #29, flag `still=1`).
 *
 * Principle: temporal supersampling of a static view. When the camera stops, render N frames with
 * sub-pixel projection jitter (Halton 2,3 sequence) into a linear half-float target and keep a
 * running average; output with the renderer's tone mapping and colour space. The still image gets
 * N-sample antialiasing (smoother than 4x MSAA for N >= 8) while moving frames pay nothing for AA.
 * Any change restarts the sequence; motion aborts it.
 */

function halton(index: number, base: number): number {
  let f = 1;
  let r = 0;
  let i = index;
  while (i > 0) {
    f /= base;
    r += f * (i % base);
    i = Math.floor(i / base);
  }
  return r;
}

// three.js ACESFilmicToneMapping (tonemapping_pars_fragment), GLSL mat3 columns.
const ACES_IN = [
  [0.59719, 0.076, 0.0284],
  [0.35458, 0.90834, 0.13383],
  [0.04823, 0.01566, 0.83777],
];
const ACES_OUT = [
  [1.60475, -0.10208, -0.00327],
  [-0.53108, 1.10813, -0.07276],
  [-0.07367, -0.00605, 1.07602],
];
function mulCols(cols: number[][], v: number[]): number[] {
  return [0, 1, 2].map((i) => cols[0][i] * v[0] + cols[1][i] * v[1] + cols[2][i] * v[2]);
}
export function acesFilmic(rgb: number[], exposure: number): number[] {
  let c = rgb.map((x) => (x * exposure) / 0.6);
  c = mulCols(ACES_IN, c);
  c = c.map((v) => (v * (v + 0.0245786) - 0.000090537) / (v * (0.983729 * v + 0.432951) + 0.238081));
  return mulCols(ACES_OUT, c).map((x) => Math.min(1, Math.max(0, x)));
}

/**
 * Linear colour that ACES (at `exposure`) maps onto `target`, found by Newton iteration with a
 * numeric Jacobian. The normal render clears the background without tone mapping; the refined
 * path tone-maps everything in the output pass, so the background is pre-compensated.
 */
export function inverseAcesFilmic(target: number[], exposure: number): number[] {
  // Start above the toe of the curve: near black it clamps to zero, where there is no slope to
  // follow and the dark theme backdrops would come back darker than they went in.
  let x = target.map((v) => Math.max(v, 0.05));
  for (let it = 0; it < 40; it += 1) {
    const f = acesFilmic(x, exposure);
    const err = f.map((v, i) => target[i] - v);
    if (Math.max(...err.map(Math.abs)) < 1e-5) break;
    const J = new THREE.Matrix3();
    const e = J.elements; // column-major
    for (let j = 0; j < 3; j += 1) {
      const h = Math.max(1e-4, x[j] * 1e-3);
      const xp = x.slice();
      xp[j] += h;
      const fp = acesFilmic(xp, exposure);
      for (let i = 0; i < 3; i += 1) e[j * 3 + i] = (fp[i] - f[i]) / h;
    }
    const d = new THREE.Vector3(err[0], err[1], err[2]).applyMatrix3(J.invert());
    x = x.map((v, i) => Math.max(0, v + d.getComponent(i)));
  }
  return x;
}

export class StillRefiner {
  readonly samples: number;
  private index = 0;
  private readonly sampleTarget: THREE.WebGLRenderTarget;
  private readonly accumTarget: THREE.WebGLRenderTarget;
  private readonly blendQuad: FullScreenQuad;
  private readonly blendMaterial: THREE.ShaderMaterial;
  private readonly output: OutputPass;
  private readonly size = new THREE.Vector2();
  private readonly bgCompensated = new THREE.Color();
  private bgKey = '';
  lastSceneCalls = 0;

  static isSupported(renderer: THREE.WebGLRenderer): boolean {
    return renderer.extensions.has('EXT_color_buffer_half_float') || renderer.extensions.has('EXT_color_buffer_float');
  }

  private readonly renderer: THREE.WebGLRenderer;

  constructor(renderer: THREE.WebGLRenderer, samples = 8) {
    this.renderer = renderer;
    this.samples = samples;
    renderer.getDrawingBufferSize(this.size);
    const opts = { type: THREE.HalfFloatType, depthBuffer: true, stencilBuffer: true, samples: 0 };
    this.sampleTarget = new THREE.WebGLRenderTarget(this.size.x, this.size.y, opts);
    this.accumTarget = new THREE.WebGLRenderTarget(this.size.x, this.size.y, { ...opts, depthBuffer: false, stencilBuffer: false });

    this.blendMaterial = new THREE.ShaderMaterial({
      uniforms: { tDiffuse: { value: null }, weight: { value: 1 } },
      vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader:
        'uniform sampler2D tDiffuse; uniform float weight; varying vec2 vUv; void main() { gl_FragColor = vec4(texture2D(tDiffuse, vUv).rgb, weight); }',
      transparent: true,
      blending: THREE.CustomBlending,
      blendSrc: THREE.SrcAlphaFactor,
      blendDst: THREE.OneMinusSrcAlphaFactor,
      blendEquation: THREE.AddEquation,
      depthTest: false,
      depthWrite: false,
    });
    this.blendQuad = new FullScreenQuad(this.blendMaterial);
    this.output = new OutputPass();
    this.output.renderToScreen = true;
    // The accumulation alpha holds blend weights, not coverage: present the frame fully opaque.
    const outMat = (this.output as unknown as { material: THREE.ShaderMaterial }).material;
    outMat.fragmentShader = outMat.fragmentShader.replace(
      'gl_FragColor = texture2D( tDiffuse, vUv );',
      'gl_FragColor = vec4( texture2D( tDiffuse, vUv ).rgb, 1.0 );'
    );
  }

  get done(): boolean {
    return this.index >= this.samples;
  }

  get progress(): number {
    return this.index;
  }

  restart(): void {
    this.index = 0;
  }

  /** Renders one jittered sample, folds it into the average and presents the result. */
  step(scene: THREE.Scene, camera: THREE.PerspectiveCamera | THREE.OrthographicCamera): void {
    if (this.done) return;
    const r = this.renderer;
    r.getDrawingBufferSize(this.size);
    if (this.sampleTarget.width !== this.size.x || this.sampleTarget.height !== this.size.y) {
      this.sampleTarget.setSize(this.size.x, this.size.y);
      this.accumTarget.setSize(this.size.x, this.size.y);
    }

    // Sample 0 is unjittered so the first refined frame matches the normal frame exactly.
    const jx = this.index === 0 ? 0 : halton(this.index, 2) - 0.5;
    const jy = this.index === 0 ? 0 : halton(this.index, 3) - 0.5;
    camera.setViewOffset(this.size.x, this.size.y, jx, jy, this.size.x, this.size.y);

    const prevTarget = r.getRenderTarget();
    const bg = scene.background;
    if (bg instanceof THREE.Color && r.toneMapping === THREE.ACESFilmicToneMapping) {
      const key = `${bg.getHexString()}:${r.toneMappingExposure}`;
      if (key !== this.bgKey) {
        this.bgKey = key;
        const inv = inverseAcesFilmic([bg.r, bg.g, bg.b], r.toneMappingExposure);
        this.bgCompensated.setRGB(inv[0], inv[1], inv[2], THREE.LinearSRGBColorSpace);
      }
      scene.background = this.bgCompensated;
    }
    r.setRenderTarget(this.sampleTarget);
    r.render(scene, camera);
    this.lastSceneCalls = r.info.render.calls;
    scene.background = bg;
    camera.clearViewOffset();

    this.blendMaterial.uniforms.tDiffuse.value = this.sampleTarget.texture;
    this.blendMaterial.uniforms.weight.value = 1 / (this.index + 1);
    // The running average lives in accumTarget: it must not be cleared between samples.
    const prevAutoClear = r.autoClear;
    r.autoClear = false;
    r.setRenderTarget(this.accumTarget);
    this.blendQuad.render(r);
    r.autoClear = prevAutoClear;

    this.output.render(r, null as unknown as THREE.WebGLRenderTarget, this.accumTarget, 0, false);
    r.setRenderTarget(prevTarget);
    this.index += 1;
  }

  dispose(): void {
    this.sampleTarget.dispose();
    this.accumTarget.dispose();
    this.blendMaterial.dispose();
    this.blendQuad.dispose();
    this.output.dispose();
  }
}
