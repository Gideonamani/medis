/** What the Arcade remembers on this device. Keys start with "medis" so "Clear saved data" removes them. */
import { EMPTY_STATS, type ArcadeStats } from './arcade-game.ts';

const STATS_KEY = 'medis.arcade';
const TIMED_KEY = 'medis.arcade-timed';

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
        if (isCount(score)) stats.best[key] = score;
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
