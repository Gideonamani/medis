/** The feature sheets shipped with the viewer. A sheet belongs to particular parts of particular models. */
import crankshaft75008 from '../../registry/features/crankshaft-75008.json';
import type { FeatureSheet } from '../types/features.ts';

const SHEETS = [crankshaft75008] as unknown as FeatureSheet[];

export function featureSheetFor(modelId: string, partId: string): FeatureSheet | null {
  return (
    SHEETS.find((sheet) => sheet.appliesTo.some((a) => a.model === modelId && a.partId === partId)) ?? null
  );
}

/** The parts of a model that have a sheet. */
export function partsWithFeatures(modelId: string): Array<{ partId: string; sheet: FeatureSheet }> {
  return SHEETS.flatMap((sheet) =>
    sheet.appliesTo.filter((a) => a.model === modelId).map((a) => ({ partId: a.partId, sheet }))
  );
}
