export type VisualizationMode = 'solid' | 'xray' | 'lines';

export type SelectionLevel = 'feature' | 'part' | 'subassembly' | 'system';

export type ProjectionMode = 'perspective' | 'orthographic';

export type SectionAxis = 'none' | 'x' | 'y' | 'z';

export interface SectionPlaneState {
  axis: SectionAxis;
  /** Normalized position in [-1, 1] across the model bounding box along the chosen axis. */
  position: number;
  inverted: boolean;
}

export interface AnimationPlaybackState {
  clip: string;
  /** Normalized progress in [0, 1] or seconds. */
  time: number;
  playing: boolean;
  reversed?: boolean;
}

/**
 * Versioned scene-state schema (`medis.scene-state/v1`), designed for shareable URLs
 * and forward compatibility with 4212PistonEngine `v=1` view-state links, interactive
 * IPC pages, and structured engineering lessons.
 */
export interface SceneStateV1 {
  schema: 'medis.scene-state/v1';
  v: 1;
  model: string;
  rev?: string;
  camera?: {
    pos: [number, number, number];
    target: [number, number, number];
    projection?: ProjectionMode;
    up?: [number, number, number];
    zoom?: number;
    aspect?: number;
  };
  selected?: string | null;
  selectionLevel?: SelectionLevel;
  hidden?: string[];
  translucent?: string[];
  isolated?: string[];
  /** Deferred URL bitsets; resolved only after the model hierarchy loads. */
  visibilityMasks?: Partial<Record<'hidden' | 'translucent' | 'isolated', string>>;
  visibilityWarning?: boolean;
  vizMode?: VisualizationMode;
  section?: SectionPlaneState;
  animation?: AnimationPlaybackState | null;
}
