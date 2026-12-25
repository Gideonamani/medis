import { figureTitle } from '../ipc/figure-title.ts';
import type { PreviewModelEntry } from '../types/registry.ts';
import { shortName } from './model-text.ts';

const SITE = 'MEDIS';

/** What the browser's tab, history and bookmarks call a page: the most particular words first, as tabs cut the end off. */
export const pageTitle = (...parts: string[]): string => (parts.length ? [...parts, SITE].join(' · ') : `${SITE} Preview Lab`);

/** "Lycoming O-320-D2J" → "O-320-D2J", as its parts catalogue calls it. */
export const engineName = (model: PreviewModelEntry): string => shortName(model).replace(/^Lycoming /, '');

export function figurePageTitle(model: PreviewModelEntry, title: string): string {
  const { name, figure } = figureTitle(title);
  return pageTitle(name, figure ? `${engineName(model)} ${figure}` : `${engineName(model)} parts catalogue`);
}

export function setPageTitle(...parts: string[]): void {
  document.title = pageTitle(...parts);
}
