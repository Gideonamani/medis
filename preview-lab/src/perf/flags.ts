/**
 * Rendering experiment flags (issue #29).
 *
 * Every rendering optimisation ships behind a URL flag whose default is the current
 * behaviour, so the same deployed build can be A/B-measured on a real phone:
 *
 *   #/viewer/<model-id>?bench=1&aa=1&dpr=1.5&env=1&glass=0
 *
 * `q=next` is the candidate quality-first default measured on the owner's phone (issue #29):
 * glass=0, env=1, aa=0, dpr=1.5, still=1, tier=stable. Individual flags override the preset.
 *
 * Flags are read from the hash query once, when the viewer opens.
 */

export interface RenderFlags {
  /** Run the fixed-path benchmark after the model loads. */
  bench: boolean;
  /** MSAA override. null = tier default (off on mobile-eco). */
  aa: boolean | null;
  /** Device-pixel-ratio cap override. null = tier default. */
  dpr: number | null;
  /** Pre-filtered environment map (PMREM RoomEnvironment) for PBR reflections. */
  env: boolean;
  /** scene.environmentIntensity when env is on. */
  envIntensity: number;
  /** Glass UI (backdrop-filter blur over the canvas). false removes the blur. */
  glass: boolean;
  /** Shader precision override. */
  prec: 'highp' | 'mediump' | null;
  /** Refine at rest: jittered temporal supersampling when the view is still. */
  still: boolean;
  /** Quality tier detection: 'stable' ignores hardwareConcurrency/deviceMemory (randomised by Brave). */
  tier: 'stable' | null;
  /** Camera damping time constant in ms (frame-rate independent). null = three.js per-frame default. */
  damp: number | null;
  /** Draw-call batching: parts that differ only in colour are drawn together. */
  batch: boolean;
  /** Ask the driver for each new shader's log, so a shader that fails says why. Off: it stalls the page. */
  shaderlog: boolean;
  /** Preset in effect ('next', 'legacy', 'desktop'), explicit or chosen by default. */
  preset: string;
  /** Raw list of the flags that were set, for result records. */
  setKeys: string[];
}

const KNOWN_KEYS = ['q', 'bench', 'aa', 'dpr', 'env', 'envi', 'glass', 'prec', 'still', 'tier', 'damp', 'batch', 'shaderlog'] as const;

/**
 * Presets (issue #29). Defaults since the 2026-12-10 phone sign-off: touch devices get `next`,
 * desktop gets `desktop` (its MSAA path unchanged, plus the reflections fix). `q=legacy` restores
 * the behaviour before #29 for A/B runs.
 */
const PRESETS: Record<string, Record<string, string>> = {
  next: { glass: '0', env: '1', aa: '0', dpr: '1.5', still: '1', tier: 'stable', damp: '50' },
  desktop: { env: '1', tier: 'stable', damp: '50' },
  legacy: {},
};

function detectTouch(): boolean {
  return typeof window !== 'undefined' && ('ontouchstart' in window || navigator.maxTouchPoints > 0);
}

function parseBool(v: string | null): boolean | null {
  if (v === null) return null;
  if (v === '1' || v === 'true' || v === 'on') return true;
  if (v === '0' || v === 'false' || v === 'off') return false;
  return null;
}

export function parseRenderFlags(hash: string, isTouch = false): RenderFlags {
  const query = hash.includes('?') ? hash.slice(hash.indexOf('?') + 1) : '';
  const p = new URLSearchParams(query);
  const requested = p.get('q');
  const presetName = requested && PRESETS[requested] ? requested : isTouch ? 'next' : 'desktop';
  const preset = PRESETS[presetName];
  if (preset) {
    for (const [k, v] of Object.entries(preset)) if (!p.has(k)) p.set(k, v);
  }
  const explicit = new URLSearchParams(query);
  const dprRaw = p.get('dpr');
  const dpr = dprRaw !== null && Number.isFinite(Number(dprRaw)) ? Math.min(4, Math.max(0.25, Number(dprRaw))) : null;
  const precRaw = p.get('prec');
  const prec = precRaw === 'mediump' || precRaw === 'medium' ? 'mediump' : precRaw === 'highp' || precRaw === 'high' ? 'highp' : null;
  return {
    bench: parseBool(p.get('bench')) ?? false,
    aa: parseBool(p.get('aa')),
    dpr,
    env: parseBool(p.get('env')) ?? false,
    envIntensity: Number.isFinite(Number(p.get('envi'))) && p.get('envi') !== null ? Math.min(3, Math.max(0, Number(p.get('envi')))) : 0.6,
    glass: parseBool(p.get('glass')) ?? true,
    prec,
    still: parseBool(p.get('still')) ?? false,
    tier: p.get('tier') === 'stable' ? 'stable' : null,
    damp: p.get('damp') !== null && Number.isFinite(Number(p.get('damp'))) && Number(p.get('damp')) > 0 ? Math.min(1000, Number(p.get('damp'))) : null,
    batch: parseBool(p.get('batch')) ?? false,
    shaderlog: parseBool(p.get('shaderlog')) ?? false,
    preset: presetName,
    setKeys: KNOWN_KEYS.filter((k) => explicit.has(k)).map((k) => `${k}=${explicit.get(k)}`),
  };
}

export function currentRenderFlags(): RenderFlags {
  return parseRenderFlags(typeof window === 'undefined' ? '' : window.location.hash, detectTouch());
}
