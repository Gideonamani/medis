import type {
  ProjectionMode,
  SceneStateV1,
  SectionAxis,
  SelectionLevel,
} from '../types/scene-state.ts';

function roundSig(n: number, digits = 5): number {
  if (!Number.isFinite(n)) return 0;
  if (Math.abs(n) < (digits === 5 ? 1e-7 : 1e-14)) return 0;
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
export function serializeSceneStateToParams(state: SceneStateV1, partIds?: Iterable<string>): URLSearchParams {
  const params = new URLSearchParams();
  params.set('v', '1');
  if (state.rev) params.set('rev', state.rev);

  if (state.camera) {
    const digits = state.camera.up ? 12 : 5;
    const p = state.camera.pos.map((v) => roundSig(v, digits)).join(',');
    const t = state.camera.target.map((v) => roundSig(v, digits)).join(',');
    params.set('cam', `${p}|${t}`);
    if (state.camera.up) params.set('up', state.camera.up.map(v => roundSig(v, 12)).join(','));
    if (state.camera.zoom && state.camera.zoom > 0) params.set('z', String(roundSig(state.camera.zoom, 8)));
    if (state.camera.aspect && state.camera.aspect > 0) params.set('ar', String(roundSig(state.camera.aspect, 8)));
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
    // Rounding a paused clip time can advance the shared view to the next stage.
    const time = Number.isFinite(state.animation.time) ? state.animation.time : 0;
    params.set('anim', `${state.animation.clip}:${time}:${play}:${rev}`);
  }

  const index = partIds && state.rev ? visibilityIndex(partIds) : undefined;
  for (const [field, key] of visibilityFields) {
    const ids = state[field];
    // A parsed link can be forwarded before its catalogue loads. Keep the
    // original mask for validation on arrival unless the field was edited.
    const pending = state.visibilityMasks?.[field];
    if (ids === undefined && pending?.startsWith('b.')) {
      params.set(key, pending);
      continue;
    }
    if (ids?.length) {
      params.set(key, index && ids.every(id => index.ids.includes(id))
        ? encodeMask(ids, index) : encodeBase64Url(JSON.stringify(ids)));
    }
  }

  return params;
}

/**
 * Builds a complete shareable hash URL (`#/viewer/<modelId>?v=1&...`) safe for GitHub Pages subpaths.
 */
export function buildShareableUrl(state: SceneStateV1, baseHref: string, partIds?: Iterable<string>): string {
  const url = new URL(baseHref);
  const params = serializeSceneStateToParams(state, partIds);
  url.search = '';
  url.hash = `#/viewer/${encodeURIComponent(state.model)}?${params.toString()}`;
  return url.toString();
}

const visibilityFields = [
  ['hidden', 'hid'], ['translucent', 'trn'], ['isolated', 'iso'],
] as const;

// Include the sorted catalogue fingerprint as well as revision; never apply
// positional masks to a different list of part IDs.
function visibilityIndex(partIds: Iterable<string>) {
  const ids = [...new Set(partIds)].sort();
  let hash = 2166136261;
  for (const c of JSON.stringify(ids)) {
    hash = Math.imul(hash ^ c.charCodeAt(0), 16777619) >>> 0;
  }
  return { ids, fingerprint: hash.toString(16).padStart(8, '0') };
}

function encodeMask(selected: string[], index: ReturnType<typeof visibilityIndex>): string {
  const set = new Set(selected);
  const bytes = new Uint8Array(Math.ceil(index.ids.length / 8));
  index.ids.forEach((id, i) => { if (set.has(id)) bytes[i >> 3] |= 1 << (i % 8); });
  const binary = Array.from(bytes, b => String.fromCharCode(b)).join('');
  return 'b.' + index.fingerprint + '.' + btoa(binary).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/g, '');
}

export function resolveVisibilityMasks(state: SceneStateV1, partIds: Iterable<string>, revision?: string): SceneStateV1 {
  const result = { ...state };
  if (!state.visibilityMasks) return result;
  const index = visibilityIndex(partIds);
  for (const [field] of visibilityFields) {
    const mask = state.visibilityMasks[field];
    if (!mask || state[field] !== undefined) continue;
    try {
      const [tag, fingerprint, payload, extra] = mask.split('.');
      if (tag !== 'b' || extra !== undefined || !payload || !/^[A-Za-z0-9_-]+$/.test(payload)
          || !state.rev || state.rev !== revision || fingerprint !== index.fingerprint) throw new Error('catalogue mismatch');
      const bytes = atob(payload.replace(/-/g, '+').replace(/_/g, '/'));
      if (bytes.length !== Math.ceil(index.ids.length / 8)) throw new Error('truncated mask');
      const remainder = index.ids.length % 8;
      if (remainder && bytes.charCodeAt(bytes.length - 1) >> remainder) throw new Error('invalid padding');
      result[field] = index.ids.filter((_, i) => Boolean(bytes.charCodeAt(i >> 3) & (1 << (i % 8))));
    } catch {
      result.visibilityWarning = true;
    }
  }
  delete result.visibilityMasks;
  return result;
}

function cameraVector(raw: string | null): [number, number, number] | undefined {
  const fields = raw?.split(',');
  // Number('') is zero, so check for missing coordinates before converting.
  if (fields?.length !== 3 || fields.some(field => !field.trim())) return undefined;
  const values = fields.map(Number);
  if (values.every(Number.isFinite)) return [values[0], values[1], values[2]];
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
    const [posStr, tgtStr, extra] = camRaw.split('|');
    const pos = cameraVector(posStr);
    const target = cameraVector(tgtStr ?? null);
    if (extra === undefined && pos && target && pos.some((value, i) => value !== target[i])) {
      const projRaw = params.get('proj');
      const projection: ProjectionMode =
        projRaw === 'orthographic' ? 'orthographic' : 'perspective';
      state.camera = { pos, target, projection };
      const up = cameraVector(params.get('up'));
      if (up && Math.hypot(...up) > 0) state.camera.up = up;
      const zoom = Number(params.get('z'));
      if (Number.isFinite(zoom) && zoom > 0) state.camera.zoom = zoom;
      const aspect = Number(params.get('ar'));
      if (Number.isFinite(aspect) && aspect > 0) state.camera.aspect = aspect;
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

  for (const [field, key] of visibilityFields) {
    const raw = params.get(key);
    if (raw?.startsWith('b.')) {
      (state.visibilityMasks ??= {})[field] = raw;
    } else {
      const list = parseListParam(raw);
      if (list) state[field] = list;
    }
  }

  return state;
}
