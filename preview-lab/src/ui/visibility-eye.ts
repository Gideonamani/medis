// The eye on a group of parts: how much of the group shows, and what a press does.

import { icons } from './icons.ts';

export type Showing = 'all' | 'some' | 'none';

/** How much of a group is on screen. An empty group counts as shown, so its eye stays plain. */
export function showingState(ids: readonly string[], isHidden: (id: string) => boolean): Showing {
  if (!ids.length) return 'all';
  let hidden = 0;
  for (const id of ids) if (isHidden(id)) hidden += 1;
  return hidden === 0 ? 'all' : hidden === ids.length ? 'none' : 'some';
}

/** A press hides a group only when all of it shows. With some of it hidden it shows all of it. */
export function eyeAction(state: Showing): 'hide' | 'show' {
  return state === 'all' ? 'hide' : 'show';
}

export function eyeIcon(state: Showing, size = 20): string {
  return state === 'all' ? icons.eye(size) : state === 'some' ? icons.eyeHalf(size) : icons.eyeOff(size);
}

export function eyeLabel(state: Showing, name: string): string {
  if (state === 'all') return `Hide ${name}`;
  return state === 'some' ? `Show all of ${name}: some is hidden` : `Show ${name}`;
}

/** The words that say a group is not all on screen, for the line under its name. */
export function showingNote(state: Showing): string {
  return state === 'none' ? 'hidden' : state === 'some' ? 'partly shown' : '';
}
