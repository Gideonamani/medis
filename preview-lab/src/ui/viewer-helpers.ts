import type { IpcFigureItem, IpcFigureV1 } from '../types/ipc.ts';
import type { AnimationClipInfo } from '../types/registry.ts';
import type { SelectionLevel } from '../types/scene-state.ts';

export type MotionRole = string;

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
  const basic = MOTION_LABELS.flatMap(([role, label]) => {
    const clip = animations.find((a) => a.role === role);
    return clip
      ? [{ role, label, clip: clip.reverseOf ?? clip.name, reversed: Boolean(clip.reverseOf) }]
      : [];
  });
  const flows: Record<string, string> = {
    'airflow-induction': 'Induction airflow', 'exhaust-flow': 'Exhaust flow',
    'airflow-four-stroke': 'Four-stroke gas exchange', 'valve-train': 'Valve train',
    'fuel-flow': 'Fuel flow', 'oil-flow': 'Oil flow', 'ignition-and-spark': 'Ignition and spark',
    'electrical-system': 'Starting and charging (legacy)', 'starting-system': 'Starting',
    'electrical-charging': 'Charging', 'cooling-airflow': 'Cooling airflow',
  };
  return [...basic, ...animations.filter(a => a.role === 'other' && Object.hasOwn(flows, a.name))
    .map(a => ({ role: a.name, label: flows[a.name], clip: a.name, reversed: false }))];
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

export interface SelectAllState {
  checked: boolean;
  indeterminate: boolean;
  visibleCount: number;
  hiddenCount: number;
  totalCount: number;
  label: string;
}

const LEVEL_PLURAL = {
  feature: 'features',
  part: 'parts',
  subassembly: 'assemblies',
  system: 'systems',
} as const;

/**
 * Computes tri-state checkbox state and label for the Parts / Assemblies / Systems
 * bulk visibility toggle, scoped to the currently listed (possibly filtered) items.
 */
export function selectAllState(options: {
  listedIds: readonly string[];
  isHidden: (id: string) => boolean;
  filtered: boolean;
  matchedGroups: number;
  level: SelectionLevel;
}): SelectAllState {
  const uniqueIds = Array.from(new Set(options.listedIds));
  const totalCount = uniqueIds.length;
  let hiddenCount = 0;
  for (const id of uniqueIds) {
    if (options.isHidden(id)) hiddenCount += 1;
  }
  const visibleCount = totalCount - hiddenCount;
  const checked = totalCount > 0 && hiddenCount === 0;
  const indeterminate = visibleCount > 0 && hiddenCount > 0;
  const plural = LEVEL_PLURAL[options.level];

  let label: string;
  if (options.filtered) {
    const base = `Show all matching (${options.matchedGroups.toLocaleString('en-US')})`;
    label = hiddenCount > 0 ? `${base} · ${hiddenCount.toLocaleString('en-US')} hidden` : base;
  } else if (hiddenCount > 0) {
    const hiddenText =
      options.level === 'part' || options.level === 'feature'
        ? `${hiddenCount.toLocaleString('en-US')} hidden`
        : `${hiddenCount.toLocaleString('en-US')} ${hiddenCount === 1 ? 'part' : 'parts'} hidden`;
    label = `All ${plural} (${hiddenText})`;
  } else {
    label = `All ${plural} (${options.matchedGroups.toLocaleString('en-US')})`;
  }

  return { checked, indeterminate, visibleCount, hiddenCount, totalCount, label };
}

export interface SelectionLevelLabels {
  /** The button that opens the sheet: bottom bar on a phone, toolbar on a computer. */
  toolbarLabel: string;
  /** The sheet's heading. */
  panelHeading: string;
  /** What the sheet's close button is called to a screen reader. */
  closeLabel: string;
}

const LEVEL_LABELS: Record<SelectionLevel, SelectionLevelLabels> = {
  feature: {
    toolbarLabel: 'Features',
    panelHeading: 'Feature Selection',
    closeLabel: 'Close feature selection',
  },
  part: {
    toolbarLabel: 'Parts',
    panelHeading: 'Part Selection',
    closeLabel: 'Close part selection',
  },
  subassembly: {
    toolbarLabel: 'Assemblies',
    panelHeading: 'Assembly Selection',
    closeLabel: 'Close assembly selection',
  },
  system: {
    toolbarLabel: 'Systems',
    panelHeading: 'System Selection',
    closeLabel: 'Close system selection',
  },
};

/** What the Parts button and sheet call themselves at each selection level. */
export function selectionLevelLabels(level: SelectionLevel): SelectionLevelLabels {
  return LEVEL_LABELS[level];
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
