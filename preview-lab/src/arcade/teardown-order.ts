/**
 * The rules of Teardown order, with no page or 3D code so they can be tested on their own.
 *
 * An activity is a JSON file in `activities/`: the pieces of one model, the way each comes off, and
 * what has to come off before it. There are two levels:
 *
 * - `manual`: the order and the reasons are written by hand from a manual, with its paragraphs.
 * - `practice`: made by `scripts/make-teardown.mjs` from the model's own shapes. A piece only waits
 *   for what is really in its way, so any order that works is right.
 *
 * Either way pieces that do not depend on each other can be moved in either order.
 */
import bendixS20 from './activities/bendix-s20-magneto.json' with { type: 'json' };
import o320Cylinder from './activities/o320-cylinder.json' with { type: 'json' };
import lw15472 from './activities/lycoming-lw15472-fuel-pump.json' with { type: 'json' };
import mz6222 from './activities/electro-mz-6222-starter.json' with { type: 'json' };
import planePower from './activities/plane-power-10-1051-alternator.json' with { type: 'json' };
import slick4250 from './activities/slick-4250-magneto.json' with { type: 'json' };
import slick4251 from './activities/slick-4251-magneto.json' with { type: 'json' };
import slick4373 from './activities/slick-4373-magneto.json' with { type: 'json' };

export type TeardownDirection = 'off' | 'on';
type Vector = readonly [number, number, number];

export interface TeardownPiece {
  id: string;
  name: string;
  /** The tile's text, when it says how many there are. */
  tile?: string;
  /** A pattern for the model's node names, or the names themselves, as three.js writes them. */
  match?: string;
  nodes?: readonly string[];
  /** The way it comes off, one straight move after another, in metres in the model's frame. */
  path: readonly Vector[];
  /** The manual's paragraph for taking it off and for fitting it. */
  para?: readonly string[];
  /** Said when it is taken off, and when it is fitted. */
  off?: string;
  on?: string;
  /** What must come off before it, and why. */
  offAfter: Readonly<Record<string, string>>;
  /** What must be fitted before it, and why. */
  onAfter: Readonly<Record<string, string>>;
}

export interface TeardownActivity {
  schema: 'medis.teardown-activity/v1';
  id: string;
  /** The model's id in the registry. */
  model: string;
  level: 'manual' | 'practice';
  title: string;
  /** The button on the model's page, when it is not the whole model that comes apart. */
  action?: string;
  summary: string;
  /** What is already done when it starts. */
  intro?: string;
  /** Where the order comes from, and what it is not for. */
  source: string;
  done: Readonly<Record<TeardownDirection, string>>;
  /** The clip whose first frame is the starting position; without one, the model as published. */
  restClip?: string;
  exposure?: number;
  /** Where to look from, in metres; or only the side to see the whole thing from. Without either, the model's own view. */
  view?: { at: Vector; from: Vector };
  side?: { azimuthDeg: number; elevationDeg: number };
  /** What stays put: a pattern for its node names, or the names. */
  base: string | readonly string[];
  /** In a good order for taking it apart. */
  pieces: readonly TeardownPiece[];
}

export const TEARDOWN_ACTIVITIES = [
  o320Cylinder, slick4251, slick4250, slick4373, bendixS20, planePower, mz6222, lw15472,
] as unknown as readonly TeardownActivity[];

export const TEARDOWN_LEVELS: Readonly<Record<TeardownActivity['level'], string>> = {
  manual: 'Manual order',
  practice: 'Practice',
};

export function findActivity(id: string | undefined): TeardownActivity | undefined {
  return TEARDOWN_ACTIVITIES.find((activity) => activity.id === id);
}

/** The activity a model's page offers, if it has one. */
export function activityOfModel(modelId: string): TeardownActivity | undefined {
  return TEARDOWN_ACTIVITIES.find((activity) => activity.model === modelId);
}

/** Says which piece a node belongs to, `base` for what stays put, or null for what is not in the game. */
export function nodeSorter(activity: TeardownActivity): (name: string) => string | null {
  const tests = [
    ...activity.pieces.map(({ id, match, nodes }) => ({ id, by: match ?? nodes ?? [] })),
    { id: 'base', by: activity.base },
  ].map(({ id, by }) => {
    if (typeof by === 'string') {
      const pattern = new RegExp(by, id === 'base' ? 'i' : '');
      return { id, has: (name: string) => pattern.test(name) };
    }
    const names = new Set(by);
    return { id, has: (name: string) => names.has(name) };
  });
  // The first piece to match has the node.
  return (name) => tests.find(({ has }) => has(name))?.id ?? null;
}

export const RIGHT_POINTS = 10;
export const WRONG_POINTS = 5;
export const HINT_POINTS = 5;
export const maxPoints = (activity: TeardownActivity) => activity.pieces.length * RIGHT_POINTS;

/** Where the best score of each direction is kept. The cylinder was there first, and keeps its short key. */
export const teardownBestKey = (activity: TeardownActivity, direction: TeardownDirection) =>
  activity.id === 'o320-cylinder' ? `teardown:${direction}` as const : `teardown:${activity.id}:${direction}` as const;

export interface TeardownMistake {
  piece: string;
  reason: string;
  times: number;
}

export class TeardownRound {
  readonly activity: TeardownActivity;
  readonly direction: TeardownDirection;
  readonly fitted: Set<string>;
  /** Right moves add, wrong ones take away, every time. It can go below zero. */
  score = 0;
  moves = 0;
  wrong = 0;
  hints = 0;
  readonly mistakes: TeardownMistake[] = [];
  private hinted: string | null = null;

  constructor(activity: TeardownActivity, direction: TeardownDirection) {
    this.activity = activity;
    this.direction = direction;
    this.fitted = new Set(direction === 'off' ? this.activity.pieces.map((piece) => piece.id) : []);
  }

  get done(): boolean {
    return this.moves === this.activity.pieces.length;
  }

  /** The pieces still to be moved, in the activity's order for taking apart. */
  get left(): TeardownPiece[] {
    return this.activity.pieces.filter((piece) => this.fitted.has(piece.id) === (this.direction === 'off'));
  }

  private rules(id: string): Readonly<Record<string, string>> {
    const piece = this.activity.pieces.find((candidate) => candidate.id === id)!;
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
