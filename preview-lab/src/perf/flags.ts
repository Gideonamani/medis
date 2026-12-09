/**
 * Rendering experiment flags (issue #29).
 *
 * Every rendering optimisation ships behind a URL flag whose default is the current
 * behaviour, so the same deployed build can be A/B-measured on a real phone:
 *
 *   #/viewer/<model-id>?bench=1&aa=1&dpr=1.5&env=1&glass=0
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
  /** Raw list of the flags that were set, for result records. */
  setKeys: string[];
}

const KNOWN_KEYS = ['bench', 'aa', 'dpr', 'env', 'envi', 'glass', 'prec'] as const;

function parseBool(v: string | null): boolean | null {
  if (v === null) return null;
  if (v === '1' || v === 'true' || v === 'on') return true;
  if (v === '0' || v === 'false' || v === 'off') return false;
  return null;
}

export function parseRenderFlags(hash: string): RenderFlags {
  const query = hash.includes('?') ? hash.slice(hash.indexOf('?') + 1) : '';
  const p = new URLSearchParams(query);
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
    setKeys: KNOWN_KEYS.filter((k) => p.has(k)).map((k) => `${k}=${p.get(k)}`),
  };
}

export function currentRenderFlags(): RenderFlags {
  return parseRenderFlags(typeof window === 'undefined' ? '' : window.location.hash);
}
