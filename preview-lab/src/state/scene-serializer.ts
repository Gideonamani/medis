import type {
  ProjectionMode,
  SceneStateV1,
  SectionAxis,
  SelectionLevel,
} from '../types/scene-state.ts';

function roundSig(n: number, digits = 5): number {
  if (!Number.isFinite(n)) return 0;
  if (Math.abs(n) < 1e-7) return 0;
  return Number(n.toPrecision(digits));
}

function encodeBase64Url(text: string): string {
  const bytes = new TextEncoder().encode(text);
  let binary = '';
  for (let i = 0; i < bytes.length; i += 1) {
    binary += String.fromCharCode(bytes[i]);
  }
  return btoa(binary).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/g, '');
}

function decodeBase64Url(token: string): string | null {
  try {
    const normalized = token.replace(/-/g, '+').replace(/_/g, '/');
    const pad = normalized.length % 4 === 0 ? '' : '='.repeat(4 - (normalized.length % 4));
    const binary = atob(normalized + pad);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i += 1) {
      bytes[i] = binary.charCodeAt(i);
    }
    return new TextDecoder().decode(bytes);
  } catch {
    return null;
  }
}

/**
 * Serializes a `SceneStateV1` object into compact, deterministic URL query parameters.
 * Rounds camera coordinates to 5 significant digits (matching 4212PistonEngine `v=1` conventions).
 */
export function serializeSceneStateToParams(state: SceneStateV1): URLSearchParams {
  const params = new URLSearchParams();
  params.set('v', '1');
  if (state.rev) params.set('rev', state.rev);

  if (state.camera) {
    const p = state.camera.pos.map((v) => roundSig(v, 5)).join(',');
    const t = state.camera.target.map((v) => roundSig(v, 5)).join(',');
    params.set('cam', `${p}|${t}`);
    if (state.camera.projection && state.camera.projection !== 'perspective') {
      params.set('proj', state.camera.projection);
    }
  }

  if (state.selected) params.set('sel', state.selected);
  if (state.selectionLevel && state.selectionLevel !== 'part') {
    params.set('lvl', state.selectionLevel);
  }
  if (state.vizMode && state.vizMode !== 'solid') {
    params.set('viz', state.vizMode);
  }

  if (state.section && state.section.axis !== 'none') {
    const inv = state.section.inverted ? '1' : '0';
    params.set('sec', `${state.section.axis}:${roundSig(state.section.position, 4)}:${inv}`);
  }

  if (state.animation && state.animation.clip) {
    const play = state.animation.playing ? '1' : '0';
    const rev = state.animation.reversed ? '1' : '0';
    params.set(
      'anim',
      `${state.animation.clip}:${roundSig(state.animation.time, 4)}:${play}:${rev}`
    );
  }

  // Compact list encoding for hidden / translucent / isolated arrays.
  if (state.hidden && state.hidden.length > 0) {
    params.set('hid', encodeBase64Url(JSON.stringify(state.hidden)));
  }
  if (state.translucent && state.translucent.length > 0) {
    params.set('trn', encodeBase64Url(JSON.stringify(state.translucent)));
  }
  if (state.isolated && state.isolated.length > 0) {
    params.set('iso', encodeBase64Url(JSON.stringify(state.isolated)));
  }

  return params;
}

/**
 * Builds a complete shareable hash URL (`#/viewer/<modelId>?v=1&...`) safe for GitHub Pages subpaths.
 */
export function buildShareableUrl(state: SceneStateV1, baseHref: string): string {
  const url = new URL(baseHref);
  const params = serializeSceneStateToParams(state);
  url.search = '';
  url.hash = `#/viewer/${encodeURIComponent(state.model)}?${params.toString()}`;
  return url.toString();
}

function parseListParam(raw: string | null): string[] | undefined {
  if (!raw) return undefined;
  const decoded = decodeBase64Url(raw);
  if (decoded) {
    try {
      const parsed = JSON.parse(decoded);
      if (Array.isArray(parsed)) {
        return parsed.filter((x): x is string => typeof x === 'string' && x.length > 0);
      }
    } catch {
      // Fallback to comma-separated list below.
    }
  }
  const items = raw.split(',').map((s) => s.trim()).filter(Boolean);
  return items.length > 0 ? items : undefined;
}

/**
 * Deserializes URL query parameters back into a validated `SceneStateV1`.
 * Unknown or invalid fields are skipped gracefully so links stay resilient across model revisions.
 */
export function deserializeSceneStateFromParams(
  modelId: string,
  params: URLSearchParams
): SceneStateV1 | null {
  if (!modelId) return null;
  const version = params.get('v');
  if (version !== null && version !== '1') {
    return null;
  }

  const state: SceneStateV1 = {
    schema: 'medis.scene-state/v1',
    v: 1,
    model: modelId,
  };

  const rev = params.get('rev');
  if (rev) state.rev = rev;

  const camRaw = params.get('cam');
  if (camRaw) {
    const [posStr, tgtStr] = camRaw.split('|');
    const pos = posStr?.split(',').map(Number);
    const target = tgtStr?.split(',').map(Number);
    if (
      pos &&
      target &&
      pos.length === 3 &&
      target.length === 3 &&
      pos.every(Number.isFinite) &&
      target.every(Number.isFinite)
    ) {
      const projRaw = params.get('proj');
      const projection: ProjectionMode =
        projRaw === 'orthographic' ? 'orthographic' : 'perspective';
      state.camera = {
        pos: [pos[0], pos[1], pos[2]],
        target: [target[0], target[1], target[2]],
        projection,
      };
    }
  }

  const sel = params.get('sel');
  if (sel) state.selected = sel;

  const lvl = params.get('lvl');
  if (lvl === 'feature' || lvl === 'part' || lvl === 'subassembly' || lvl === 'system') {
    state.selectionLevel = lvl as SelectionLevel;
  }

  const viz = params.get('viz');
  if (viz === 'solid' || viz === 'xray' || viz === 'lines') {
    state.vizMode = viz;
  } else if (viz === 'wireframe') {
    state.vizMode = 'lines';
  }

  const secRaw = params.get('sec');
  if (secRaw) {
    const [axis, posNum, inv] = secRaw.split(':');
    const position = Number(posNum);
    if (
      (axis === 'x' || axis === 'y' || axis === 'z' || axis === 'none') &&
      Number.isFinite(position)
    ) {
      state.section = {
        axis: axis as SectionAxis,
        position: Math.max(-1, Math.min(1, position)),
        inverted: inv === '1',
      };
    }
  }

  const animRaw = params.get('anim');
  if (animRaw) {
    const [clip, timeStr, playStr, revStr] = animRaw.split(':');
    const time = Number(timeStr);
    if (clip && Number.isFinite(time)) {
      state.animation = {
        clip,
        time: Math.max(0, time),
        playing: playStr === '1',
        reversed: revStr === '1',
      };
    }
  }

  const hidden = parseListParam(params.get('hid'));
  if (hidden) state.hidden = hidden;

  const translucent = parseListParam(params.get('trn'));
  if (translucent) state.translucent = translucent;

  const isolated = parseListParam(params.get('iso'));
  if (isolated) state.isolated = isolated;

  return state;
}
