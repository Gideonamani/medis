// The orientation marker: which way is up, left and forward, drawn from the camera's own view.

export type OrientationMarker = 'off' | 'axes' | 'aircraft';

type Vec = readonly [number, number, number];

/** The camera's right, up and viewing directions, in the model's coordinates. */
export interface ViewBasis {
  right: Vec;
  up: Vec;
  forward: Vec;
}

const dot = (a: Vec, b: Vec): number => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a: Vec, b: Vec): Vec => [
  a[1] * b[2] - a[2] * b[1],
  a[2] * b[0] - a[0] * b[2],
  a[0] * b[1] - a[1] * b[0],
];
const unit = (a: Vec): Vec => {
  const length = Math.hypot(...a) || 1;
  return [a[0] / length, a[1] / length, a[2] / length];
};

/** The basis of a camera at `position` looking at `target`, with the model's Y up. */
export function viewBasis(position: Vec, target: Vec): ViewBasis {
  const forward = unit([target[0] - position[0], target[1] - position[1], target[2] - position[2]]);
  const right = unit(cross(forward, [0, 1, 0]));
  return { right, up: cross(right, forward), forward };
}

/** An isometric look, for the pictures in the View panel. */
export const ISO_BASIS: ViewBasis = viewBasis([-1, 0.7, -1.1], [0, 0, 0]);

/** Aircraft directions in the model's coordinates (glTF Y-up, +X forward, -Z left). */
const AXES: Array<{ letter: string; direction: Vec; colour: string }> = [
  { letter: 'U', direction: [0, 1, 0], colour: '#3b9cff' },
  { letter: 'L', direction: [0, 0, -1], colour: '#4cc38a' },
  { letter: 'F', direction: [1, 0, 0], colour: '#ff7f50' },
];

const CENTRE = 24;
const REACH = 15;

const point = (basis: ViewBasis, p: Vec, scale: number): [number, number, number] => [
  CENTRE + dot(p, basis.right) * scale,
  CENTRE - dot(p, basis.up) * scale,
  dot(p, basis.forward),
];

const fixed = (n: number): string => n.toFixed(1);

/** Three axes, each with a lettered dot at its positive end; nearer ends are larger and brighter. */
function axesMarkup(basis: ViewBasis): string {
  const ends = AXES.flatMap((axis) => {
    const positive: Vec = [axis.direction[0], axis.direction[1], axis.direction[2]];
    const negative: Vec = [-positive[0], -positive[1], -positive[2]];
    return [
      { axis, sign: 1, at: point(basis, positive, REACH) },
      { axis, sign: -1, at: point(basis, negative, REACH) },
    ];
  });
  // Farthest first, so nearer dots are drawn over them.
  const ordered = [...ends].sort((a, b) => b.at[2] - a.at[2]);
  const lines = ends
    .map((end) => `<line x1="${CENTRE}" y1="${CENTRE}" x2="${fixed(end.at[0])}" y2="${fixed(end.at[1])}" stroke="${end.axis.colour}" stroke-opacity="${end.sign > 0 ? 0.7 : 0.3}"/>`)
    .join('');
  const dots = ordered
    .map((end) => {
      const [x, y, depth] = end.at;
      const near = (1 - depth) / 2;
      if (end.sign < 0) {
        return `<circle cx="${fixed(x)}" cy="${fixed(y)}" r="${fixed(1.6 + near)}" fill="${end.axis.colour}" fill-opacity="${fixed(0.35 + near * 0.3)}"/>`;
      }
      const r = 5.6 + near * 1.8;
      return `<circle cx="${fixed(x)}" cy="${fixed(y)}" r="${fixed(r)}" fill="${end.axis.colour}" fill-opacity="${fixed(0.8 + near * 0.2)}"/>`
        + `<text x="${fixed(x)}" y="${fixed(y + 3)}" text-anchor="middle" fill="#06202a" font-size="${fixed(r * 1.35)}" font-weight="700">${end.axis.letter}</text>`;
    })
    .join('');
  return `<g stroke-width="1.2" stroke-linecap="round">${lines}</g>${dots}`;
}

/** A small aircraft in model coordinates: parts to fill, and the lengthwise body. */
const AIRCRAFT = {
  surfaces: [
    // Wings, swept back; then the tailplane and the fin.
    [[5, 0, 0], [-3, 0, -16], [-8, 0, -16], [-5, 0, 0]],
    [[5, 0, 0], [-3, 0, 16], [-8, 0, 16], [-5, 0, 0]],
    [[-12, 0, 0], [-16, 0, -7], [-18, 0, -7], [-16, 0, 0]],
    [[-12, 0, 0], [-16, 0, 7], [-18, 0, 7], [-16, 0, 0]],
    [[-12, 0, 0], [-17, 8, 0], [-19, 8, 0], [-17, 0, 0]],
  ] as Vec[][],
  nose: [18, 0, 0] as Vec,
  tail: [-18, 0, 0] as Vec,
};

function aircraftMarkup(basis: ViewBasis): string {
  const scale = REACH * 1.2 / 20;
  const nose = point(basis, AIRCRAFT.nose, scale);
  const tail = point(basis, AIRCRAFT.tail, scale);
  const surfaces = AIRCRAFT.surfaces.map((polygon, index) => {
    const points = polygon.map((p) => point(basis, p, scale));
    return { points, depth: points.reduce((sum, p) => sum + p[2], 0) / points.length, fin: index === 4 };
  });
  const draw = (list: typeof surfaces) => list
    .sort((a, b) => b.depth - a.depth)
    .map((s) => `<polygon points="${s.points.map((p) => `${fixed(p[0])},${fixed(p[1])}`).join(' ')}" fill="${s.fin ? '#ff7f50' : 'currentColor'}" fill-opacity="${s.fin ? 0.9 : 0.75}"/>`)
    .join('');
  const body = `<line x1="${fixed(tail[0])}" y1="${fixed(tail[1])}" x2="${fixed(nose[0])}" y2="${fixed(nose[1])}" stroke="currentColor" stroke-width="3.6" stroke-linecap="round"/>`;
  const noseDot = `<circle cx="${fixed(nose[0])}" cy="${fixed(nose[1])}" r="2" fill="#ff7f50"/>`;
  // The body lies between the surfaces behind it and those in front.
  const bodyDepth = (nose[2] + tail[2]) / 2;
  return `${draw(surfaces.filter((s) => s.depth > bodyDepth))}${body}${draw(surfaces.filter((s) => s.depth <= bodyDepth))}${noseDot}`;
}

/** The inside of the marker's picture, for the way the camera is looking. */
export function markerMarkup(style: Exclude<OrientationMarker, 'off'>, basis: ViewBasis): string {
  return style === 'aircraft' ? aircraftMarkup(basis) : axesMarkup(basis);
}

export const MARKER_DESCRIPTION = 'Orientation: U is up, L is left, F is forward';
