/** A part's features (crankpins, journals, oil holes…), as written in registry/features/. */

export type FeatureKind = 'bearing-surface' | 'structure' | 'oil-passage' | 'mounting' | 'sealing';

export type Vec3 = [number, number, number];

/** A spot on the surface and the way it faces. */
export interface FeaturePoint {
  at: Vec3;
  normal: Vec3;
}

/**
 * A circle on a round surface. Without `normal` it goes round a shaft, facing outwards; with one it
 * lies on a flat face that faces that way.
 */
export interface FeatureRing {
  center: Vec3;
  axis: Vec3;
  radius: number;
  normal?: Vec3;
}

/** One occurrence of a feature, such as one of the four crankpins. */
export type FeaturePlace =
  | { ring: FeatureRing; points?: undefined }
  | { points: FeaturePoint[]; ring?: undefined };

export interface PartFeature {
  id: string;
  name: string;
  /** How many the part has, where that is a fact about the part. Equals the number of places. */
  count?: number;
  kind: FeatureKind;
  colour: string;
  /** Labelled when the part is first looked at; the rest are switched on from the list. */
  defaultVisible: boolean;
  description: string;
  howItWorks: string;
  /** Where the text was checked. `null`: general engineering knowledge, not yet checked. */
  source: string | null;
  /** `front`: X is counted from the foremost point of the mesh, for what moves with that end. */
  measuredFrom?: 'front';
  places: FeaturePlace[];
}

export interface FeatureSheet {
  schema: 'medis.part-features/v1';
  v: 1;
  id: string;
  title: string;
  /** The models and parts whose mesh coordinates the anchors are written in. */
  appliesTo: Array<{ model: string; partId: string }>;
  notes?: string;
  features: PartFeature[];
}
