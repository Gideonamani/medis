import type { IpcFigureItem, IpcFigureV1 } from '../types/ipc.ts';

/** Combined views repeat the single figures, so counts and searches use the single ones. */
export function singleFigures(figures: readonly IpcFigureV1[]): IpcFigureV1[] {
  return figures.filter((figure) => figure.viewType !== 'combined');
}

export function partNumberCount(figures: readonly IpcFigureV1[]): number {
  return new Set(singleFigures(figures).flatMap((f) => f.items.map((item) => item.partNumber))).size;
}

export interface PartMatch {
  figure: IpcFigureV1;
  item: IpcFigureItem;
}

/**
 * Finds catalogue rows by name or number. Every word must appear; a number also matches
 * with its dashes left out, as it is often typed ("lw12416").
 */
export function searchParts(figures: readonly IpcFigureV1[], query: string): PartMatch[] {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  if (words.length === 0) return [];
  const matches: PartMatch[] = [];
  for (const figure of singleFigures(figures)) {
    for (const item of figure.items) {
      const number = item.partNumber.toLowerCase();
      const text = `${number} ${number.replace(/-/g, '')} ${item.nomenclature.toLowerCase()}`;
      if (words.every((word) => text.includes(word))) matches.push({ figure, item });
    }
  }
  return matches;
}

export type FigureCoverage = 'full' | 'partial' | 'none';

/** How much of a figure's parts list has 3D geometry, counted by parts-list row. */
export function figureCoverage(figure: IpcFigureV1): {
  state: FigureCoverage;
  modeled: number;
  total: number;
} {
  const total = figure.items.length;
  // A row with occurrences nobody could place is not completely modeled.
  const modeled = figure.items.filter((item) => item.modeled && !item.unlocatedQty).length;
  const state = modeled === 0 ? 'none' : modeled === total ? 'full' : 'partial';
  return { state, modeled, total };
}
