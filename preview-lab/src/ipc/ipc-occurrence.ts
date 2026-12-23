import type { IpcFigureItem } from '../types/ipc.ts';

/**
 * Number of separate physical instances of a catalogued item that the viewer may step through.
 * Items catalogued as one assembly (`modeledOccurrences: 1`, e.g. the carburetor, Fig. 20-2) are
 * selected as a whole even when several GLB nodes draw them: no stepper, one row, one callout.
 */
export function getSteppableOccurrenceCount(
  item: Pick<IpcFigureItem, 'glbNodeIds' | 'modeledOccurrences' | 'offStationOccurrences'>
): number {
  const nodes = item.glbNodeIds.length;
  if (!item.offStationOccurrences && item.modeledOccurrences !== undefined && item.modeledOccurrences <= 1) return 1;
  return Math.max(1, nodes);
}

/**
 * Text for "how many of this row are drawn here", kept apart from the catalogue quantity.
 * Returns null when the view shows exactly the catalogued quantity (or the quantity is "AR").
 */
export function describeShownInView(
  item: Pick<IpcFigureItem, 'glbNodeIds' | 'modeledOccurrences' | 'offStationOccurrences' | 'qtyPerAssy'>
): string | null {
  const shown = getSteppableOccurrenceCount(item);
  if (typeof item.qtyPerAssy === 'number' && shown === item.qtyPerAssy) return null;
  return `${shown} shown in this view`;
}
