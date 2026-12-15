/** What the Arcade remembers on this device. Keys start with "medis" so "Clear saved data" removes them. */
import { EMPTY_STATS, type ArcadeStats } from './arcade-game.ts';

const STATS_KEY = 'medis.arcade';
const TIMED_KEY = 'medis.arcade-timed';

export function loadStats(): ArcadeStats {
  try {
    const saved = JSON.parse(localStorage.getItem(STATS_KEY) ?? 'null') as Partial<ArcadeStats> | null;
    return { ...EMPTY_STATS, ...saved };
  } catch {
    return { ...EMPTY_STATS };
  }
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
