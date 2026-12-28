/**
 * Where feature labels and their anchor dots go. Pure geometry: anchors are worked out in the part's
 * own coordinates, labels in the pixels of the stage.
 */
import { Vector3 } from 'three';
import type { FeaturePlace, FeatureRing, PartFeature, Vec3 } from '../types/features.ts';

export interface AnchorCandidate {
  /** Which place, and which spot of it. Stable from frame to frame. */
  key: string;
  point: Vector3;
  /** 1 looks straight at the camera, 0 is edge on, below 0 is turned away. */
  facing: number;
}

const vector = (v: Vec3) => new Vector3(v[0], v[1], v[2]);

/** A feature's places in the coordinates of a mesh whose foremost point is at X = `front`. */
export function placesInMesh(feature: Pick<PartFeature, 'places' | 'measuredFrom'>, front: number): FeaturePlace[] {
  if (feature.measuredFrom !== 'front') return feature.places;
  const placed = ([x, y, z]: Vec3): Vec3 => [front + x, y, z];
  return feature.places.map((place) =>
    place.ring
      ? { ring: { ...place.ring, center: placed(place.ring.center) } }
      : { points: place.points.map((spot) => ({ ...spot, at: placed(spot.at) })) }
  );
}

/** A unit vector from the ring's axis towards the eye: the side of a shaft that can be seen. */
function towardsEye(ring: FeatureRing, eye: Vector3): Vector3 {
  const axis = vector(ring.axis).normalize();
  const radial = eye.clone().sub(vector(ring.center));
  radial.addScaledVector(axis, -radial.dot(axis));
  if (radial.lengthSq() < 1e-12) {
    // Looking straight along the shaft: any side will do.
    radial.set(0, 0, 1).addScaledVector(axis, -axis.z);
    if (radial.lengthSq() < 1e-12) radial.set(0, 1, 0);
  }
  return radial.normalize();
}

/** Every spot a feature could be labelled at, as seen from `eye` (in the part's coordinates). */
export function anchorCandidates(places: FeaturePlace[], eye: Vector3): AnchorCandidate[] {
  const candidates: AnchorCandidate[] = [];
  places.forEach((place, i) => {
    if (place.ring) {
      const { ring } = place;
      const radial = towardsEye(ring, eye);
      const point = vector(ring.center).addScaledVector(radial, ring.radius);
      const normal = ring.normal ? vector(ring.normal).normalize() : radial;
      candidates.push({ key: `${i}`, point, facing: normal.dot(eye.clone().sub(point).normalize()) });
      return;
    }
    place.points.forEach((spot, j) => {
      const point = vector(spot.at);
      const facing = vector(spot.normal).normalize().dot(eye.clone().sub(point).normalize());
      candidates.push({ key: `${i}:${j}`, point, facing });
    });
  });
  return candidates;
}

/**
 * The spot to point the label at: one that faces the camera and is near it, clear of the other
 * labels' dots (`crowding`, 0 to 1). The last choice is kept while it is nearly as good, so a label
 * does not jump about as the part turns.
 */
export function pickAnchor(
  candidates: AnchorCandidate[],
  eye: Vector3,
  previous?: string,
  crowding: (candidate: AnchorCandidate) => number = () => 0
): AnchorCandidate | null {
  if (!candidates.length) return null;
  const distances = candidates.map((c) => c.point.distanceTo(eye));
  const nearest = Math.min(...distances);
  // Measured against how far apart the spots are, so spots all but equally near score alike.
  const low = candidates[0].point.clone();
  const high = low.clone();
  for (const c of candidates) {
    low.min(c.point);
    high.max(c.point);
  }
  const extent = low.distanceTo(high);
  const scores = candidates.map((c, i) => {
    const nearness = extent > 0 ? Math.max(0, 1 - (distances[i] - nearest) / extent) : 1;
    // Facing the camera matters most; among spots that do, the nearer one is less likely covered.
    return (c.facing > 0.15 ? 2 : 0) + c.facing + nearness - crowding(c);
  });
  const best = scores.indexOf(Math.max(...scores));
  const kept = candidates.findIndex((c) => c.key === previous);
  return kept >= 0 && scores[kept] >= scores[best] - 0.35 ? candidates[kept] : candidates[best];
}

/** The stretches of a ring on the side that faces the camera, as runs of points. */
export function visibleArcs(ring: FeatureRing, eye: Vector3, segments = 48): Vector3[][] {
  const axis = vector(ring.axis).normalize();
  const u = towardsEye(ring, eye);
  const v = new Vector3().crossVectors(axis, u);
  const face = ring.normal ? vector(ring.normal).normalize() : null;
  const runs: Vector3[][] = [];
  let run: Vector3[] = [];
  for (let i = 0; i <= segments; i += 1) {
    // Start at the far side, so the near arc comes out as one run.
    const angle = Math.PI + (i / segments) * Math.PI * 2;
    const radial = u.clone().multiplyScalar(Math.cos(angle)).addScaledVector(v, Math.sin(angle));
    const point = vector(ring.center).addScaledVector(radial, ring.radius);
    if ((face ?? radial).dot(eye.clone().sub(point)) > 0) {
      run.push(point);
    } else if (run.length) {
      runs.push(run);
      run = [];
    }
  }
  if (run.length) runs.push(run);
  return runs.filter((r) => r.length > 1);
}

export type LabelSide = 'left' | 'right';

export interface LabelRequest {
  id: string;
  /** The anchor the label points at. */
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface LabelArea {
  left: number;
  right: number;
  top: number;
  bottom: number;
  /** The right column starts lower than the left where the orientation triad sits. */
  rightTop?: number;
}

export interface PlacedLabel extends LabelRequest {
  side: LabelSide;
  /** The label's top left corner. */
  left: number;
  top: number;
}

const clamp = (value: number, min: number, max: number) => Math.min(Math.max(value, min), Math.max(min, max));

/** A label changes side only once its anchor is this far past the middle. */
const SIDE_HYSTERESIS = 32;

/**
 * Two columns, one each side of the part, in the order of their anchors so the leaders do not cross
 * much. `span` is how far the part reaches across the stage.
 */
export function layoutLabels(
  requests: LabelRequest[],
  area: LabelArea,
  span: { minX: number; maxX: number },
  previous: ReadonlyMap<string, LabelSide> = new Map(),
  gap = 6,
  margin = 20
): PlacedLabel[] {
  const middle = (span.minX + span.maxX) / 2;
  const columns: Record<LabelSide, LabelRequest[]> = { left: [], right: [] };
  for (const request of requests) {
    const last = previous.get(request.id);
    let side: LabelSide = last ?? (request.x < middle ? 'left' : 'right');
    if (last === 'left' && request.x > middle + SIDE_HYSTERESIS) side = 'right';
    if (last === 'right' && request.x < middle - SIDE_HYSTERESIS) side = 'left';
    columns[side].push(request);
  }

  // A side with no space beside the part would put its labels on top of it: use the other side.
  const widest = Math.max(0, ...requests.map((r) => r.width));
  const beside = { left: span.minX - margin - area.left, right: area.right - span.maxX - margin };
  for (const [open, blocked] of [['left', 'right'], ['right', 'left']] as const) {
    if (beside[blocked] < widest / 2 && beside[open] >= widest) columns[open].push(...columns[blocked].splice(0));
  }

  const rightTop = Math.max(area.top, area.rightTop ?? area.top);
  const height = Math.max(0, ...requests.map((r) => r.height));
  const room = (top: number) => Math.max(1, Math.floor((area.bottom - top + gap) / (height + gap)));
  const balance = (from: LabelSide, to: LabelSide, fits: number, spare: number) => {
    // Those nearest the middle lose least by crossing over.
    const spill = Math.min(columns[from].length - fits, spare - columns[to].length);
    if (spill <= 0) return;
    columns[from].sort((a, b) => Math.abs(b.x - middle) - Math.abs(a.x - middle));
    columns[to].push(...columns[from].splice(columns[from].length - spill, spill));
  };
  balance('left', 'right', room(area.top), room(rightTop));
  balance('right', 'left', room(rightTop), room(area.top));

  const placed: PlacedLabel[] = [];
  for (const side of ['left', 'right'] as const) {
    const column = [...columns[side]].sort((a, b) => a.y - b.y || a.id.localeCompare(b.id));
    if (!column.length) continue;
    const widest = Math.max(...column.map((r) => r.width));
    const inner =
      side === 'left'
        ? clamp(span.minX - margin, area.left + widest, area.right)
        : clamp(span.maxX + margin, area.left, area.right - widest);
    const top = side === 'left' ? area.top : rightTop;
    const tops = column.map((r) => r.y - r.height / 2);
    for (let i = 0; i < column.length; i += 1) {
      tops[i] = Math.max(tops[i], i ? tops[i - 1] + column[i - 1].height + gap : top);
    }
    for (let i = column.length - 1; i >= 0; i -= 1) {
      const limit = i === column.length - 1 ? area.bottom : tops[i + 1] - gap;
      tops[i] = Math.min(tops[i], limit - column[i].height);
    }
    column.forEach((request, i) => {
      // A column too long for the stage runs off the bottom rather than the top.
      tops[i] = Math.max(tops[i], i ? tops[i - 1] + column[i - 1].height + gap : top);
      placed.push({ ...request, side, left: side === 'left' ? inner - request.width : inner, top: tops[i] });
    });
  }
  return placed;
}
