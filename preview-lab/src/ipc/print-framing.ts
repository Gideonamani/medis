import type { IpcPrintCamera } from '../types/ipc.ts';

type Vec3 = [number, number, number];

/** Pixels of the view kept clear of parts on each side. */
export interface FramingInsets { top: number; right: number; bottom: number; left: number }

export interface FramingView {
  width: number;
  height: number;
  fovDeg: number;
  insets: FramingInsets;
  /** Also close in and centre, so the parts fill a small screen instead of keeping the space round the printed figure. */
  fill?: boolean;
}

/** Filling never closes in further than this share of the authored distance, so one small part keeps its scale. */
const CLOSEST = 0.4;

const sub = (a: Vec3, b: Vec3): Vec3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const dot = (a: Vec3, b: Vec3): number => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a: Vec3, b: Vec3): Vec3 => [
  a[1] * b[2] - a[2] * b[1],
  a[2] * b[0] - a[0] * b[2],
  a[0] * b[1] - a[1] * b[0],
];
const unit = (a: Vec3): Vec3 => {
  const length = Math.hypot(...a);
  return [a[0] / length, a[1] / length, a[2] / length];
};

/**
 * The figure's print camera, moved only as far as this screen needs to show every part.
 *
 * Figures are framed for a wide screen. Where every part already shows, that framing is returned unchanged. Otherwise
 * the view slides, or backs off and centres when the parts are wider or taller than the space. The direction never
 * changes, and backing off lengthens the distance (which the orthographic view follows) rather than the zoom, so a
 * shared link, which carries only position and target, opens the same view.
 *
 * `points` is flat x, y, z in world space.
 */
export function fitPrintCamera(camera: IpcPrintCamera, points: ArrayLike<number>, view: FramingView): IpcPrintCamera {
  const { width, height, insets } = view;
  // Clear space as fractions of the half view, from the centre.
  const left = -1 + (2 * insets.left) / width;
  const right = 1 - (2 * insets.right) / width;
  const bottom = -1 + (2 * insets.bottom) / height;
  const top = 1 - (2 * insets.top) / height;
  if (points.length < 3 || !(right > left) || !(top > bottom)) return camera;

  const back = sub(camera.pos, camera.target);
  const forward = unit([-back[0], -back[1], -back[2]]);
  const side = unit(cross(forward, camera.up));
  const up = cross(side, forward);
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  for (let i = 0; i + 2 < points.length; i += 3) {
    const p = sub([points[i], points[i + 1], points[i + 2]], camera.target);
    const x = dot(p, side);
    const y = dot(p, up);
    minX = Math.min(minX, x); maxX = Math.max(maxX, x);
    minY = Math.min(minY, y); maxY = Math.max(maxY, y);
  }

  const zoom = camera.zoom && camera.zoom > 0 ? camera.zoom : 1;
  let halfH = (Math.hypot(...back) * Math.tan((view.fovDeg * Math.PI) / 360)) / zoom;
  let halfW = (halfH * width) / height;
  const scale = Math.max(view.fill ? CLOSEST : 1, (maxX - minX) / (halfW * (right - left)), (maxY - minY) / (halfH * (top - bottom)));
  halfH *= scale;
  halfW *= scale;

  const slide = (min: number, max: number, half: number, low: number, high: number): number => {
    if (scale > 1 || view.fill) return (min + max) / 2 - (half * (low + high)) / 2;
    return Math.min(0, min - half * low) || Math.max(0, max - half * high);
  };
  const dx = slide(minX, maxX, halfW, left, right);
  const dy = slide(minY, maxY, halfH, bottom, top);
  if (scale === 1 && dx === 0 && dy === 0) return camera;

  const at = (i: 0 | 1 | 2): number => camera.target[i] + side[i] * dx + up[i] * dy;
  const target: Vec3 = [at(0), at(1), at(2)];
  return {
    ...camera,
    target,
    pos: [target[0] + back[0] * scale, target[1] + back[1] * scale, target[2] + back[2] * scale],
  };
}
