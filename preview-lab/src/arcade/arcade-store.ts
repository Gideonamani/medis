/** What the Arcade remembers on this device. Keys start with "medis" so "Clear saved data" removes them. */
import { EMPTY_STATS, type ArcadeStats } from './arcade-game.ts';

const STATS_KEY = 'medis.arcade';
const TIMED_KEY = 'medis.arcade-timed';
const MISSING_KEY = 'medis.arcade-missing';
const QUICK_KEY = 'medis.arcade-quick';

/** How Missing Parts looks and responds. The first value of each is the default. */
export const MISSING_CHOICES = {
  nameSize: ['small', 'large'],
  dragName: ['short', 'always', 'off'],
  vibration: ['both', 'right', 'off'],
} as const;
export type MissingOptions = { [K in keyof typeof MISSING_CHOICES]: (typeof MISSING_CHOICES)[K][number] };

export function missingOptions(): MissingOptions {
  let saved: Record<string, unknown> = {};
  try {
    saved = JSON.parse(localStorage.getItem(MISSING_KEY) ?? 'null') ?? {};
  } catch {
    // Storage may be unavailable or contain incomplete JSON.
  }
  return Object.fromEntries(
    Object.entries(MISSING_CHOICES).map(([key, values]) => [
      key,
      (values as readonly unknown[]).includes(saved[key]) ? saved[key] : values[0],
    ])
  ) as MissingOptions;
}

export function setMissingOptions(options: MissingOptions): void {
  try {
    localStorage.setItem(MISSING_KEY, JSON.stringify(options));
  } catch {
    // As below: the choice lasts until the page closes.
  }
}

/** The choices of time for a Quick Fire clue; 0 is no timer. The first is the default. */
export const QUICK_SECONDS: readonly number[] = [15, 25, 0];

let quick: number | null = null;

export function quickSeconds(): number {
  if (quick !== null) return quick;
  try {
    const saved = localStorage.getItem(QUICK_KEY);
    if (saved !== null && QUICK_SECONDS.includes(Number(saved))) return Number(saved);
  } catch {
    // As below.
  }
  return QUICK_SECONDS[0];
}

export function setQuickSeconds(seconds: number): void {
  quick = null;
  try {
    localStorage.setItem(QUICK_KEY, String(seconds));
  } catch {
    // Without storage the choice lasts until the page closes.
    quick = seconds;
  }
}

function isCount(value: unknown): value is number {
  return typeof value === 'number' && Number.isSafeInteger(value) && value >= 0;
}

function isDay(value: unknown): value is string {
  if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const date = new Date(value);
  return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === value;
}

export function loadStats(): ArcadeStats {
  const stats: ArcadeStats = { ...EMPTY_STATS, best: {} };
  try {
    const saved = JSON.parse(localStorage.getItem(STATS_KEY) ?? 'null');
    if (isCount(saved?.rounds)) stats.rounds = saved.rounds;
    // Keep the pair together: a date without a streak prevents a same-day restart.
    if (isDay(saved?.lastDay) && isCount(saved.streakDays) && saved.streakDays > 0) {
      stats.lastDay = saved.lastDay;
      stats.streakDays = saved.streakDays;
    }
    if (saved?.best && typeof saved.best === 'object' && !Array.isArray(saved.best)) {
      for (const [key, score] of Object.entries(saved.best)) {
        // Teardown order takes points away, so its best can be below zero.
        if (isCount(score) || (key.startsWith('teardown:') && Number.isSafeInteger(score))) stats.best[key] = score as number;
      }
    }
  } catch {
    // Storage may be unavailable or contain incomplete JSON.
  }
  return stats;
}

export function saveStats(stats: ArcadeStats): void {
  try {
    localStorage.setItem(STATS_KEY, JSON.stringify(stats));
  } catch {
    // Private browsing can refuse storage; the round still plays.
  }
}

export function timedRounds(): boolean {
  try {
    return localStorage.getItem(TIMED_KEY) !== 'off';
  } catch {
    return true;
  }
}

export function setTimedRounds(on: boolean): void {
  try {
    localStorage.setItem(TIMED_KEY, on ? 'on' : 'off');
  } catch {
    // As above.
  }
}
