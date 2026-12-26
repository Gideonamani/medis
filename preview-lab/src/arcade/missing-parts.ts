import { ARCADE_PARTS, type ArcadePart } from './arcade-parts.ts';

export type MissingMode = 'missing-snap' | 'missing-recall';

// One answer per existing C172P mesh group, even for paired accessories.
const aliases: Record<string, string[]> = {
  starter: ['starter', 'starting motor'],
  alternator: [],
  magnetos: ['magneto', 'left magneto', 'right magneto', 'mags', 'mag'],
  carburetor: ['carburettor', 'carb'],
  'oil-cooler': [],
  'oil-filter': [],
  dipstick: ['dipstick', 'oil dipstick', 'oil filler', 'oil filler tube'],
  'vacuum-pump': ['suction pump', 'dry air pump', 'vac pump'],
  spinner: ['propeller spinner'],
  muffler: ['silencer', 'exhaust muffler'],
  battery: ['aircraft battery'],
  'air-filter': ['intake filter', 'induction air filter'],
  'fuel-strainer': ['gascolator'],
};
export const missingParts = ARCADE_PARTS.filter(part => Object.hasOwn(aliases, part.id));

/** Dragged one at a time, so each magneto has its own mount. Typing "magneto" still answers for both. */
const magneto = (side: 'left' | 'right'): ArcadePart => ({
  ...ARCADE_PARTS.find(part => part.id === 'magnetos')!,
  id: `magneto-${side}`,
  name: `${side === 'left' ? 'Left' : 'Right'} magneto`,
  match: new RegExp(`^Slick_(?:4251|4371)_${side}_`),
  job: 'One of two. Makes the spark for the spark plugs.',
});
export const snapParts: ArcadePart[] = missingParts.flatMap(part =>
  part.id === 'magnetos' ? [magneto('left'), magneto('right')]
    // Short enough for its tile.
    : part.id === 'dipstick' ? [{ ...part, name: 'Oil dipstick' }] : [part]);
const normal = (s: string) => s.toLowerCase().replace(/[^a-z0-9]/g, '');

// Permit one insertion, deletion, substitution or adjacent transposition on longer names.
function near(a: string, b: string): boolean {
  if (Math.min(a.length, b.length) < 5 || Math.abs(a.length - b.length) > 1) return false;
  if (a.length > b.length) return near(b, a);
  let i = 0;
  while (i < a.length && a[i] === b[i]) i++;
  if (a.length < b.length) return a.slice(i) === b.slice(i + 1);
  return a.slice(i + 1) === b.slice(i + 1) ||
    (a[i] === b[i+1] && a[i+1] === b[i] && a.slice(i+2) === b.slice(i+2));
}

export function identify(input: string): string | undefined {
  const word = normal(input);
  const possible = new Set<string>();
  for (const { id, name } of missingParts) {
    for (const answer of [name, ...aliases[id]].map(normal)) {
      if (word === answer) return id;
      if (near(word, answer)) possible.add(id);
    }
  }
  return possible.size === 1 ? [...possible][0] : undefined;
}

export class MissingRound {
  readonly remaining: Set<string>;
  readonly mode: MissingMode;
  readonly total: number;
  tries = 3;
  misses = 0;
  done = false;

  constructor(mode: MissingMode, ids: string[]) {
    this.mode = mode;
    this.remaining = new Set(ids);
    this.total = this.remaining.size;
    const known = mode === 'missing-snap' ? snapParts : missingParts;
    if (!this.total || this.total !== ids.length || ids.some(id => !known.some(p => p.id === id))) {
      throw new Error('Invalid missing-part targets');
    }
  }

  get score() { return this.total - this.remaining.size; }

  guess(input: string): string | undefined {
    if (this.done || this.mode !== 'missing-recall' || !input.trim()) return;
    const id = identify(input);
    if (id && this.remaining.has(id)) return this.credit(id);
    this.misses++;
    this.done = --this.tries === 0;
  }

  drop(id: string, distance: number, tolerance: number): string | undefined {
    if (this.done || this.mode !== 'missing-snap' || !this.remaining.has(id)) return;
    if (distance >= 0 && distance <= tolerance && Number.isFinite(tolerance)) return this.credit(id);
    this.misses++;
  }

  private credit(id: string) {
    this.remaining.delete(id);
    this.done = !this.remaining.size;
    return id;
  }
}
