/** The rules of the Arcade games, with no page or 3D code so they can be tested on their own. */

export type ArcadeMode = 'find' | 'job' | 'internals' | 'teardown' | 'quick' | import('./missing-parts.ts').MissingMode;

export const ROUND_LENGTH = 10;
export const QUESTION_SECONDS = 30;
export const INTERNALS_QUESTION_SECONDS = 60;

export function questionSecondsForMode(mode: ArcadeMode): number {
  return mode === 'internals' ? INTERNALS_QUESTION_SECONDS : QUESTION_SECONDS;
}

/** `asking`: waiting for a tap. `correct` / `wrong`: just answered. `shown`: the answer was given away. */
export type RoundPhase = 'asking' | 'correct' | 'wrong' | 'shown' | 'done';

export class ArcadeRound {
  readonly mode: ArcadeMode;
  readonly targets: readonly string[];
  index = 0;
  score = 0;
  streak = 0;
  bestStreak = 0;
  phase: RoundPhase = 'asking';
  /** Parts not answered on the first try, in the order they were asked. */
  readonly review: string[] = [];

  constructor(mode: ArcadeMode, targets: readonly string[]) {
    this.mode = mode;
    this.targets = targets;
    if (targets.length === 0) this.phase = 'done';
  }

  get target(): string {
    return this.targets[Math.min(this.index, this.targets.length - 1)];
  }

  private get missed(): boolean {
    return this.review.includes(this.target);
  }

  /** `partId` is the part tapped, or null for something that is not in the game. */
  guess(partId: string | null): RoundPhase {
    if (this.phase !== 'asking') return this.phase;
    if (partId === this.target) {
      this.phase = 'correct';
      // Only a first-try answer counts.
      if (!this.missed) {
        this.score += 1;
        this.streak += 1;
        this.bestStreak = Math.max(this.bestStreak, this.streak);
      }
    } else {
      this.phase = 'wrong';
      this.miss();
    }
    return this.phase;
  }

  retry(): void {
    if (this.phase === 'wrong') this.phase = 'asking';
  }

  /** Gives the answer away: "Show me", or the clock running out. */
  reveal(): void {
    if (this.phase !== 'asking' && this.phase !== 'wrong') return;
    this.miss();
    this.phase = 'shown';
  }

  skip(): void {
    if (this.phase !== 'asking') return;
    this.miss();
    this.advance();
  }

  next(): void {
    if (this.phase === 'correct' || this.phase === 'shown') this.advance();
  }

  private miss(): void {
    if (!this.missed) this.review.push(this.target);
    this.streak = 0;
  }

  private advance(): void {
    this.index += 1;
    this.phase = this.index >= this.targets.length ? 'done' : 'asking';
  }
}

/** A random selection without repeats. */
export function pickTargets(ids: readonly string[], count: number, random: () => number = Math.random): string[] {
  const pool = [...ids];
  for (let i = pool.length - 1; i > 0; i -= 1) {
    const j = Math.floor(random() * (i + 1));
    [pool[i], pool[j]] = [pool[j], pool[i]];
  }
  return pool.slice(0, count);
}

export interface ArcadeStats {
  rounds: number;
  /** Keyed by Arcade mode, `quiz:<bank id>` for a quiz, or `teardown:off` and `teardown:on`. */
  best: Partial<Record<string, number>>;
  streakDays: number;
  /** The last day a round was finished, as YYYY-MM-DD in the player's own time. */
  lastDay: string;
}

export const EMPTY_STATS: ArcadeStats = { rounds: 0, best: {}, streakDays: 0, lastDay: '' };

export function dayKey(date: Date): string {
  const two = (value: number) => String(value).padStart(2, '0');
  return `${date.getFullYear()}-${two(date.getMonth() + 1)}-${two(date.getDate())}`;
}

function dayBefore(day: string): string {
  const [year, month, date] = day.split('-').map(Number);
  return new Date(Date.UTC(year, month - 1, date - 1)).toISOString().slice(0, 10);
}

/** Days in a row with a finished round; zero once a whole day has been missed. */
export function currentDayStreak(stats: ArcadeStats, today: string): number {
  return stats.lastDay === today || stats.lastDay === dayBefore(today) ? stats.streakDays : 0;
}

export function recordRound(stats: ArcadeStats, mode: ArcadeMode | `quiz:${string}` | `teardown:${string}`, score: number, today: string): ArcadeStats {
  const streak = currentDayStreak(stats, today);
  return {
    rounds: stats.rounds + 1,
    best: { ...stats.best, [mode]: Math.max(stats.best[mode] ?? score, score) },
    streakDays: stats.lastDay === today ? streak : streak + 1,
    lastDay: today,
  };
}

/** 102 → "1:42". */
export function formatClock(seconds: number): string {
  const whole = Math.max(0, Math.ceil(seconds));
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, '0')}`;
}
