/**
 * The rules of Teardown order, with no page or 3D code so they can be tested on their own.
 *
 * One O-320-D2J cylinder comes off its crankcase piece by piece, or goes back on. The order is the
 * overhaul manual's for parallel-valve cylinders. Only what really stands in the way counts, so
 * pieces that do not depend on each other can be moved in either order. One rule is the manual's
 * choice, not geometry: the shroud tubes come off before the base nuts.
 *
 * Source: Lycoming 60294-7-13, register id lyc-60294-7, section 6. `para` gives the paragraph for
 * taking the piece off and for fitting it.
 */

export type TeardownDirection = 'off' | 'on';

export interface TeardownPiece {
  id: string;
  name: string;
  /** The tile's text, when it says how many there are. */
  tile?: string;
  /** Matches the model's node names, as three.js writes them. The first piece to match has the node. */
  match: RegExp;
  /** The way it comes off, in the model's frame: x forward, y up, z out along the cylinder. */
  axis: readonly [number, number, number];
  para: readonly [off: string, on: string];
  /** Said when it is taken off, and when it is fitted. */
  off: string;
  on: string;
  /** What must come off before it, and why. */
  offAfter: Readonly<Record<string, string>>;
  /** What must be fitted before it, and why. */
  onAfter: Readonly<Record<string, string>>;
}

const OUT = [0, 0, 1] as const;
const SIDEWAYS = [1, 0, 0] as const;

/** In the manual's order for taking the cylinder off. */
export const TEARDOWN_PIECES: readonly TeardownPiece[] = [
  {
    id: 'screws',
    name: 'Cover screws',
    tile: 'Cover screws ×6',
    match: /^Cylinder_1_·_cover_screw/,
    axis: OUT,
    para: ['6-10', '6-138'],
    off: 'Six screws hold the rocker cover.',
    on: 'The six screws hold the cover and squeeze its gasket.',
    offAfter: {},
    onAfter: { cover: 'The rocker cover is not on yet.' },
  },
  {
    id: 'cover',
    name: 'Rocker cover and gasket',
    match: /^Cylinder_1_·_rocker_cover/,
    axis: OUT,
    para: ['6-10', '6-138'],
    off: 'The rocker gear is open. The gasket comes off with it.',
    on: 'Gasket first, then the cover.',
    offAfter: { screws: 'The cover screws are still in.' },
    onAfter: { shaft: 'The rocker shaft is not in yet. The cover would shut it out.' },
  },
  {
    id: 'shaft',
    name: 'Rocker shaft',
    match: /^Cylinder_1_·_rocker_(shaft|thrust)/,
    axis: SIDEWAYS,
    para: ['6-11', '6-134'],
    off: 'The shaft slides out sideways and frees both rockers.',
    on: 'The shaft passes through both rockers and sticks out equally each side.',
    offAfter: { cover: 'The rocker cover is still on, over the shaft.' },
    onAfter: {
      rocker1: 'The intake rocker is not in place for the shaft to go through.',
      rocker2: 'The exhaust rocker is not in place for the shaft to go through.',
    },
  },
  {
    id: 'rocker1',
    name: 'Intake rocker',
    match: /^Cylinder_1_·_rocker(_arm_bushing)?_1$/,
    axis: OUT,
    para: ['6-11', '6-134'],
    off: 'It opens the intake valve. The two rockers are different, so keep them apart.',
    on: 'It sits between the push rod and the intake valve.',
    offAfter: { shaft: 'The rocker shaft still runs through it.' },
    onAfter: { rods: 'The push rods are not in yet.' },
  },
  {
    id: 'rocker2',
    name: 'Exhaust rocker',
    match: /^Cylinder_1_·_rocker(_arm_bushing)?_2$/,
    axis: OUT,
    para: ['6-11', '6-134'],
    off: 'It opens the exhaust valve.',
    on: 'It goes on after the exhaust valve cap.',
    offAfter: { shaft: 'The rocker shaft still runs through it.' },
    onAfter: {
      cap: 'The cap is not on the exhaust valve stem yet.',
      rods: 'The push rods are not in yet.',
    },
  },
  {
    id: 'cap',
    name: 'Exhaust valve cap',
    match: /^Cylinder_1_·_exhaust_rotator_cap/,
    axis: OUT,
    para: ['6-11', '6-134'],
    off: 'A small loose cap on the exhaust valve stem. Easy to lose.',
    on: 'The cap sits on the exhaust valve stem, under the rocker.',
    offAfter: { rocker2: 'The exhaust rocker is sitting on it.' },
    onAfter: { cylinder: 'There is no valve stem yet. The cylinder comes first.' },
  },
  {
    id: 'rods',
    name: 'Push rods',
    match: /^Cylinder_1_·_pushrod_\d$/,
    axis: OUT,
    para: ['6-11', '6-133'],
    off: 'They pull straight out through the shroud tubes.',
    on: 'They slide in through the shroud tubes, down to the tappets.',
    offAfter: {
      rocker1: 'The intake rocker is still over its push rod.',
      rocker2: 'The exhaust rocker is still over its push rod.',
    },
    onAfter: { tubes: 'The shroud tubes are not in yet.' },
  },
  {
    id: 'tubes',
    name: 'Shroud tubes',
    // The lockplate that holds the tubes comes off with them, with its spring and nut.
    match: /^Cylinder_1_·_(pushrod_shroud|shroud_\d_seal)|^Hw_cylinder-(shroud_spring|shroud_lockplate|lockplate_nut)__.*_cyl1_/,
    axis: OUT,
    para: ['6-11', '6-131'],
    off: 'They pull out through the cylinder head. Throw the old seals away.',
    on: 'They go in through the rocker box and seat in the crankcase, on new seals.',
    offAfter: { rods: 'The push rods are still inside the tubes.' },
    onAfter: { nuts: 'The cylinder is not held down yet. The base nuts come first.' },
  },
  {
    id: 'nuts',
    name: 'Base nuts',
    tile: 'Base nuts ×8',
    match: /^Hw_cylinder-(large|small)_base_nut__.*_cyl1_nut_/,
    axis: OUT,
    para: ['6-14', '6-126'],
    off: 'Eight hold-down nuts: four ½ inch and four ⅜ inch.',
    on: 'Eight hold-down nuts. The manual sets their tightening order and torque.',
    offAfter: { tubes: 'The manual clears the shroud tubes before the hold-down nuts.' },
    onAfter: { cylinder: 'The cylinder is not on yet.' },
  },
  {
    id: 'cylinder',
    name: 'Cylinder',
    // Everything else on the cylinder stays with it: valves, springs, guides, inserts, base seal.
    match: /^Cylinder_1_·_|^cyl-1-(intake|exhaust)-valve$|^Hw_cylinder-(plug|cover_insert|lockplate_stud)__.*_cyl1_/,
    axis: OUT,
    para: ['6-14', '6-124'],
    off: 'Pull it straight out, and hold the piston so it does not drop onto the case.',
    on: 'It slides over the piston and rings, with a new base seal.',
    offAfter: {
      nuts: 'The base nuts still hold it to the crankcase.',
      cap: 'The loose cap is still on the exhaust valve stem. It would fall off.',
    },
    onAfter: { plugs: 'The piston pin plugs are not in yet. You cannot reach them once the cylinder is on.' },
  },
  {
    id: 'plugs',
    name: 'Piston pin plugs',
    match: /^PistonRod_Cyl1__piston_pin_plug/,
    axis: SIDEWAYS,
    para: ['6-15', '6-123'],
    off: 'One soft plug at each end of the pin protects the cylinder wall.',
    on: 'One plug at each end of the pin.',
    offAfter: { cylinder: 'The cylinder still covers the piston.' },
    onAfter: { pin: 'The piston pin is not in yet.' },
  },
  {
    id: 'pin',
    name: 'Piston pin',
    match: /^PistonRod_Cyl1__piston_wrist_pin/,
    axis: SIDEWAYS,
    para: ['6-15', '6-123'],
    off: 'It joins the piston to the connecting rod.',
    on: 'A push fit by hand through the piston and rod.',
    offAfter: { plugs: 'The pin plugs are still in the ends.' },
    onAfter: { piston: 'The piston is not on the connecting rod yet.' },
  },
  {
    id: 'piston',
    name: 'Piston',
    match: /^cyl-1-piston$|^PistonRod_Cyl1__piston_ring/,
    axis: OUT,
    para: ['6-15', '6-123'],
    off: 'Last one. Support the connecting rod now, so it cannot hit the case.',
    on: 'It goes onto the connecting rod first, numbered side to the front.',
    offAfter: { pin: 'The piston pin still holds it to the connecting rod.' },
    onAfter: {},
  },
];

/** What stays put for the cylinder to come off: the case, the deck studs, the crankshaft, the rod and the tappets. */
export const TEARDOWN_BASE =
  /^Crankcase_|^crankshaft|^PistonRod_Cyl1__conrod|^Valvetrain__(tappet|hydraulic|pushrod_socket)|^Hw_case-(large_cylinder|small_cylinder|long_through|short_through)_stud__/i;

export function pieceOfNode(name: string): string | null {
  return TEARDOWN_PIECES.find((piece) => piece.match.test(name))?.id ?? null;
}

export const RIGHT_POINTS = 10;
export const WRONG_POINTS = 5;
export const HINT_POINTS = 5;
export const TEARDOWN_MAX = TEARDOWN_PIECES.length * RIGHT_POINTS;

/** Where the best score of each direction is kept. */
export const teardownBestKey = (direction: TeardownDirection) => `teardown:${direction}` as const;

export interface TeardownMistake {
  piece: string;
  reason: string;
  times: number;
}

export class TeardownRound {
  readonly direction: TeardownDirection;
  readonly fitted: Set<string>;
  /** Right moves add, wrong ones take away, every time. It can go below zero. */
  score = 0;
  moves = 0;
  wrong = 0;
  hints = 0;
  readonly mistakes: TeardownMistake[] = [];
  private hinted: string | null = null;

  constructor(direction: TeardownDirection) {
    this.direction = direction;
    this.fitted = new Set(direction === 'off' ? TEARDOWN_PIECES.map((piece) => piece.id) : []);
  }

  get done(): boolean {
    return this.moves === TEARDOWN_PIECES.length;
  }

  /** The pieces still to be moved, in the manual's order for taking apart. */
  get left(): TeardownPiece[] {
    return TEARDOWN_PIECES.filter((piece) => this.fitted.has(piece.id) === (this.direction === 'off'));
  }

  private rules(id: string): Readonly<Record<string, string>> {
    const piece = TEARDOWN_PIECES.find((candidate) => candidate.id === id)!;
    return this.direction === 'off' ? piece.offAfter : piece.onAfter;
  }

  /** The pieces that have to be moved before this one. */
  blockers(id: string): string[] {
    return Object.keys(this.rules(id)).filter((other) => this.fitted.has(other) === (this.direction === 'off'));
  }

  /** Counts a mistake if the piece cannot move yet, and gives the reason; null when it can. */
  refuse(id: string): string | null {
    const [blocker] = this.blockers(id);
    if (!blocker) return null;
    const reason = this.rules(id)[blocker];
    this.score -= WRONG_POINTS;
    this.wrong += 1;
    const same = this.mistakes.find((mistake) => mistake.piece === id && mistake.reason === reason);
    if (same) same.times += 1;
    else this.mistakes.push({ piece: id, reason, times: 1 });
    return reason;
  }

  /** Moves a piece that can move, and gives the points earned. */
  move(id: string): number {
    if (this.blockers(id).length > 0 || !this.left.some((piece) => piece.id === id)) return 0;
    const points = this.hinted === id ? RIGHT_POINTS - HINT_POINTS : RIGHT_POINTS;
    this.hinted = null;
    if (this.direction === 'off') this.fitted.delete(id);
    else this.fitted.add(id);
    this.score += points;
    this.moves += 1;
    return points;
  }

  /** A piece that can move now. Asking again before moving it costs nothing more. */
  hint(): TeardownPiece | null {
    const piece = this.left.find((candidate) => this.blockers(candidate.id).length === 0) ?? null;
    if (piece && this.hinted !== piece.id) {
      this.hinted = piece.id;
      this.hints += 1;
    }
    return piece;
  }
}
