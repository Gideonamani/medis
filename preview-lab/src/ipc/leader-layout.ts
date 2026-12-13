export type PerimeterEdge = 'top' | 'right' | 'bottom' | 'left';

export interface LeaderAnchorInput {
  itemId: string;
  ax: number;
  ay: number;
  priority: number;
  isSelected: boolean;
}

export interface LeaderLayoutOutput {
  itemId: string;
  ax: number;
  ay: number;
  lx: number;
  ly: number;
  ex: number;
  ey: number;
  edge: PerimeterEdge;
  isSelected: boolean;
  /** Perimeter arc-length coordinate in [0, perimeterLength) for ordering verification. */
  s: number;
}

export interface PerimeterLayoutOptions {
  width: number;
  height: number;
  isCompact: boolean;
  minSpacingPx?: number;
}

/**
 * Maps a ray from (cx, cy) along direction (dx, dy) to its clockwise arc-length parameter
 * `s` in [0, 2*(W + H)) on the axis-aligned rectangle [left..right, top..bottom].
 * Clockwise order starts at top-left (left, top):
 *   top edge    : [0, W)
 *   right edge  : [W, W + H)
 *   bottom edge : [W + H, 2*W + H)
 *   left edge   : [2*W + H, 2*W + 2*H)
 */
export function perimeterParamFromRay(
  cx: number,
  cy: number,
  dx: number,
  dy: number,
  left: number,
  right: number,
  top: number,
  bottom: number
): number {
  const W = Math.max(1, right - left);
  const H = Math.max(1, bottom - top);

  const tx = dx > 1e-6 ? (right - cx) / dx : dx < -1e-6 ? (left - cx) / dx : Infinity;
  const ty = dy > 1e-6 ? (bottom - cy) / dy : dy < -1e-6 ? (top - cy) / dy : Infinity;
  const t = Math.min(tx, ty);
  const hx = cx + dx * t;
  const hy = cy + dy * t;

  if (ty <= tx) {
    if (dy < 0) {
      // Top edge: left -> right
      return Math.max(0, Math.min(W, hx - left));
    }
    // Bottom edge: right -> left
    return W + H + Math.max(0, Math.min(W, right - hx));
  }
  if (dx > 0) {
    // Right edge: top -> bottom
    return W + Math.max(0, Math.min(H, hy - top));
  }
  // Left edge: bottom -> top
  return 2 * W + H + Math.max(0, Math.min(H, bottom - hy));
}

export function perimeterPointAt(
  sRaw: number,
  left: number,
  right: number,
  top: number,
  bottom: number
): { x: number; y: number; edge: PerimeterEdge } {
  const W = Math.max(1, right - left);
  const H = Math.max(1, bottom - top);
  const L = 2 * (W + H);
  const s = ((sRaw % L) + L) % L;

  if (s < W) {
    return { x: left + s, y: top, edge: 'top' };
  }
  if (s < W + H) {
    return { x: right, y: top + (s - W), edge: 'right' };
  }
  if (s < 2 * W + H) {
    return { x: right - (s - W - H), y: bottom, edge: 'bottom' };
  }
  return { x: left, y: bottom - (s - 2 * W - H), edge: 'left' };
}

/**
 * Computes a systematic, non-intersecting full-perimeter angular ring layout for IPC
 * callout labels and elbow leader lines.
 *
 * Because anchors are sorted strictly by clockwise perimeter parameter around the assembly
 * centroid and spaced monotonically along the convex perimeter loop without swapping order,
 * consecutive rays never cross.
 */
export function computePerimeterLeaderLayout(
  anchors: LeaderAnchorInput[],
  options: PerimeterLayoutOptions
): LeaderLayoutOutput[] {
  const n = anchors.length;
  if (n === 0) return [];

  const { width, height, isCompact } = options;
  const safeLeft = isCompact ? 20 : 28;
  const safeRight = Math.max(safeLeft + 40, width - (isCompact ? 20 : 28));
  const safeTop = isCompact ? 92 : 62;
  const safeBottom = Math.max(safeTop + 40, height - (isCompact ? 68 : 76));

  let bMinX = Infinity;
  let bMaxX = -Infinity;
  let bMinY = Infinity;
  let bMaxY = -Infinity;
  for (const a of anchors) {
    if (a.ax < bMinX) bMinX = a.ax;
    if (a.ax > bMaxX) bMaxX = a.ax;
    if (a.ay < bMinY) bMinY = a.ay;
    if (a.ay > bMaxY) bMaxY = a.ay;
  }
  const cx = (bMinX + bMaxX) * 0.5;
  const cy = (bMinY + bMaxY) * 0.5;

  const padX = isCompact ? 34 : 68;
  const padY = isCompact ? 32 : 56;
  const left = Math.max(safeLeft, Math.min(cx - 48, bMinX - padX));
  const right = Math.min(safeRight, Math.max(cx + 48, bMaxX + padX));
  const top = Math.max(safeTop, Math.min(cy - 44, bMinY - padY));
  const bottom = Math.min(safeBottom, Math.max(cy + 44, bMaxY + padY));

  const W = Math.max(1, right - left);
  const H = Math.max(1, bottom - top);
  const L = 2 * (W + H);

  // 1. Project every anchor outward from centroid onto the perimeter loop parameter s in [0, L).
  const items = anchors.map((a, idx) => {
    let dx = a.ax - cx;
    let dy = a.ay - cy;
    if (Math.hypot(dx, dy) < 8) {
      const fallbackAngle = -Math.PI * 0.5 + (idx % 8) * (Math.PI * 0.25);
      dx = Math.cos(fallbackAngle);
      dy = Math.sin(fallbackAngle);
    }
    const rawS = perimeterParamFromRay(cx, cy, dx, dy, left, right, top, bottom);
    return { anchor: a, rawS, s: rawS };
  });

  // 2. Sort strictly clockwise by perimeter parameter -> preserves crossing-free topology.
  items.sort((a, b) => a.rawS - b.rawS);

  // 3. Enforce consistent circular spacing around [0, L) without ever swapping order.
  const desiredSpacing = options.minSpacingPx ?? (isCompact ? 28 : 34);
  const minGap = Math.min(desiredSpacing, L / Math.max(n, 1));

  // Unwrap into linear monotone array and relax gaps bidirectionally while pulling gently toward rawS.
  const sArr = items.map((it) => it.rawS);
  for (let iter = 0; iter < 16; iter += 1) {
    // Forward pass (including wrap-around gap between last and first)
    for (let i = 0; i < n; i += 1) {
      const next = (i + 1) % n;
      const gap = next === 0 ? sArr[0] + L - sArr[n - 1] : sArr[next] - sArr[i];
      if (gap < minGap) {
        const deficit = (minGap - gap) * 0.5;
        sArr[i] -= deficit;
        if (next === 0) {
          sArr[0] += deficit;
        } else {
          sArr[next] += deficit;
        }
      }
    }
    // Gentle spring back toward original ray projection to keep leader lines short & radial
    for (let i = 0; i < n; i += 1) {
      let delta = items[i].rawS - sArr[i];
      if (delta > L * 0.5) delta -= L;
      if (delta < -L * 0.5) delta += L;
      sArr[i] += delta * 0.08;
    }
  }

  // Final strict forward clamp so consecutive gaps are guaranteed >= minGap * 0.96
  for (let i = 1; i < n; i += 1) {
    if (sArr[i] - sArr[i - 1] < minGap * 0.96) {
      sArr[i] = sArr[i - 1] + minGap * 0.96;
    }
  }

  // 4. Convert perimeter parameters back to (lx, ly) + crisp IPC elbow point (ex, ey).
  const results: LeaderLayoutOutput[] = [];
  for (let i = 0; i < n; i += 1) {
    const a = items[i].anchor;
    const normS = ((sArr[i] % L) + L) % L;
    const pt = perimeterPointAt(normS, left, right, top, bottom);
    const dist = Math.hypot(pt.x - a.ax, pt.y - a.ay);
    let ex = pt.x;
    let ey = pt.y;
    if (dist > 26) {
      if (pt.edge === 'left') {
        ex = pt.x + 12;
        ey = pt.y;
      } else if (pt.edge === 'right') {
        ex = pt.x - 12;
        ey = pt.y;
      } else if (pt.edge === 'top') {
        ex = pt.x;
        ey = pt.y + 10;
      } else {
        ex = pt.x;
        ey = pt.y - 10;
      }
    }
    results.push({
      itemId: a.itemId,
      ax: a.ax,
      ay: a.ay,
      lx: pt.x,
      ly: pt.y,
      ex,
      ey,
      edge: pt.edge,
      isSelected: a.isSelected,
      s: normS,
    });
  }

  return results;
}
