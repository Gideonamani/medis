import type { IpcFigureItem, IpcFigureV1 } from '../types/ipc.ts';
import type { AnimationClipInfo } from '../types/registry.ts';

export type MotionRole = 'operating' | 'exploded' | 'reassembly';

export interface Motion {
  role: MotionRole;
  label: string;
  clip: string;
  reversed: boolean;
}

const MOTION_LABELS: Array<[MotionRole, string]> = [
  ['operating', 'Operating'],
  ['exploded', 'Exploded'],
  ['reassembly', 'Reassembly'],
];

/** The motions a model really has. A reassembly may be another clip played backwards. */
export function motionsFor(animations: readonly AnimationClipInfo[]): Motion[] {
  return MOTION_LABELS.flatMap(([role, label]) => {
    const clip = animations.find((a) => a.role === role);
    return clip
      ? [{ role, label, clip: clip.reverseOf ?? clip.name, reversed: Boolean(clip.reverseOf) }]
      : [];
  });
}

/** Scrubber position (0–1) for a clip time, and back. Reversed clips run from their end. */
export function clipProgress(time: number, duration: number, reversed: boolean): number {
  if (duration <= 0) return 0;
  const progress = Math.min(1, Math.max(0, time / duration));
  return reversed ? 1 - progress : progress;
}

export function clipTime(progress: number, duration: number, reversed: boolean): number {
  return (reversed ? 1 - progress : progress) * duration;
}

/** One line saying what is currently hidden. */
export function visibilityLabel(state: {
  hidden: number;
  translucent: number;
  isolated: number;
  lastAction: string;
}): string {
  const parts = (n: number) => `${n.toLocaleString('en-US')} ${n === 1 ? 'part' : 'parts'}`;
  if (state.isolated > 0) return `Showing only ${parts(state.isolated)}`;
  if (state.hidden > 0) {
    return state.lastAction.startsWith('Hide ')
      ? `${state.lastAction.slice(5)} hidden`
      : `${parts(state.hidden)} hidden`;
  }
  if (state.translucent > 0) return `${parts(state.translucent)} see-through`;
  return 'All parts shown';
}

/**
 * The catalogue row that describes a selection. It must list every selected part, so a group never
 * shows one of its parts' numbers as its own. The most specific such row wins.
 */
export function findCatalogueItem(
  figures: readonly IpcFigureV1[],
  partIds: readonly string[],
  normalise: (nodeId: string) => string
): { figureId: string; item: IpcFigureItem } | null {
  if (partIds.length === 0) return null;
  let best: { figureId: string; item: IpcFigureItem } | null = null;
  let bestScore = -Infinity;
  for (const figure of figures) {
    for (const item of figure.items) {
      if (!item.modeled) continue;
      const ids = new Set(item.glbNodeIds.flatMap((id) => [id, normalise(id)]));
      if (!partIds.every((id) => ids.has(id))) continue;
      const score = -item.glbNodeIds.length + (figure.viewType === 'combined' ? 0 : 0.5);
      if (score > bestScore) {
        bestScore = score;
        best = { figureId: figure.figureId, item };
      }
    }
  }
  return best;
}

const listRows = new WeakMap<Element, string[]>();

/**
 * Writes a long list's rows, touching only those that changed. Rebuilding all 1,033 rows of a large
 * model on every selection held the page for a fifth of a second.
 */
export function patchList(list: Element, rows: string[]): void {
  const drawn = listRows.get(list);
  if (drawn && drawn.length === rows.length && list.children.length === rows.length) {
    rows.forEach((row, i) => {
      if (row !== drawn[i]) list.children[i].outerHTML = row.trim();
    });
  } else {
    list.innerHTML = rows.join('');
  }
  listRows.set(list, rows);
}
