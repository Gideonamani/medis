// Flow-helper metadata parsing and stage-emphasis rules for Preview Lab's medis-flow-ribbon-v2 shader.

export type FlowPattern = 'gas' | 'liquid' | 'electric' | 'helix' | 'plenum';

export interface FlowStyle {
  speed: number;
  density: number;
  pattern: FlowPattern;
  fresnel: number;
}

export const DEFAULT_FLOW_STYLE: FlowStyle = {
  speed: 0.75,
  density: 5.0,
  pattern: 'gas',
  fresnel: 0.45,
};

export const FLOW_PATTERN_CODE: Record<FlowPattern, number> = {
  gas: 0,
  liquid: 1,
  electric: 2,
  helix: 3,
  plenum: 4,
};

export const DIMMED_STAGE_EMPHASIS = 0.28;

const clamp = (v: number, lo: number, hi: number): number => Math.min(hi, Math.max(lo, v));

const isFlowPattern = (value: unknown): value is FlowPattern =>
  typeof value === 'string' && Object.hasOwn(FLOW_PATTERN_CODE, value);

/** Parse optional glTF `extras.flow_style` with safe bounds and defaults for legacy GLBs. */
export function parseFlowStyle(raw: unknown): FlowStyle {
  if (!raw || typeof raw !== 'object') return { ...DEFAULT_FLOW_STYLE };
  const obj = raw as Record<string, unknown>;
  const speed = typeof obj.speed === 'number' && Number.isFinite(obj.speed)
    ? clamp(obj.speed, 0.1, 4.0)
    : DEFAULT_FLOW_STYLE.speed;
  const density = typeof obj.density === 'number' && Number.isFinite(obj.density)
    ? clamp(obj.density, 0.5, 16.0)
    : DEFAULT_FLOW_STYLE.density;
  const pattern = isFlowPattern(obj.pattern) ? obj.pattern : DEFAULT_FLOW_STYLE.pattern;
  const fresnel = typeof obj.fresnel === 'number' && Number.isFinite(obj.fresnel)
    ? clamp(obj.fresnel, 0.0, 1.0)
    : DEFAULT_FLOW_STYLE.fresnel;
  return { speed, density, pattern, fresnel };
}

/** Parse optional glTF `extras.stage_indices` (0-based motion stage indices where this helper is active). */
export function parseStageIndices(raw: unknown): number[] | null {
  if (!Array.isArray(raw) || raw.length === 0) return null;
  const cleaned = [...new Set(
    raw.filter((v): v is number => typeof v === 'number' && Number.isInteger(v) && v >= 0)
  )].sort((a, b) => a - b);
  return cleaned.length > 0 ? cleaned : null;
}

/** Stable cache key for material deduplication across flow helpers sharing identical visual parameters. */
export function flowStyleKey(style: FlowStyle, stageIndices: readonly number[] | null): string {
  const stagePart = stageIndices ? stageIndices.join(',') : '*';
  return `${style.pattern}|${style.speed.toFixed(2)}|${style.density.toFixed(2)}|${style.fresnel.toFixed(2)}|s:${stagePart}`;
}

/** Target emphasis multiplier (1.0 active, `dimFactor` background) for a flow helper in a given stage. */
export function stageEmphasisTarget(
  stageIndices: readonly number[] | null,
  activeStage: number | null,
  clipHasStageTags: boolean,
  dimFactor = DIMMED_STAGE_EMPHASIS,
): number {
  if (!clipHasStageTags || activeStage === null || activeStage < 0 || stageIndices === null) {
    return 1.0;
  }
  return stageIndices.includes(activeStage) ? 1.0 : dimFactor;
}
